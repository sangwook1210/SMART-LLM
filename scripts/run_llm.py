import copy
import glob
import json
import os
import argparse
from pathlib import Path
from datetime import datetime
import random
import subprocess
import time

from openai import OpenAI
import ai2thor.controller

import sys
sys.path.append(".")

import resources.actions as actions
import resources.robots as robots


client = None
LLM_METRICS = {
    "api_call_count": 0,
    "prompt_tokens": 0,
    "completion_tokens": 0,
    "total_tokens": 0,
    "api_call_seconds": 0.0,
}

def LM(prompt, gpt_version, max_tokens=128,
       temperature=0, stop=None, logprobs=1,
       frequency_penalty=0):

    request_start = time.perf_counter()
    response = client.chat.completions.create(
        model=gpt_version,
        messages=prompt,
        max_completion_tokens=max_tokens,
        reasoning_effort="none"
    )
    LLM_METRICS["api_call_count"] += 1
    LLM_METRICS["api_call_seconds"] += time.perf_counter() - request_start
    usage = getattr(response, "usage", None)
    if usage is not None:
        LLM_METRICS["prompt_tokens"] += int(getattr(usage, "prompt_tokens", 0) or 0)
        LLM_METRICS["completion_tokens"] += int(getattr(usage, "completion_tokens", 0) or 0)
        LLM_METRICS["total_tokens"] += int(getattr(usage, "total_tokens", 0) or 0)

    text = response.choices[0].message.content or ""

    if not text.strip():
        print("WARNING: Empty model response")
        print("Finish reason:", response.choices[0].finish_reason)
        print("Usage:", response.usage)

    return response, text.strip()


def set_api_key(openai_api_key):
    global client
    client = OpenAI(
        api_key=os.environ["OPENAI_API_KEY"]
    )

# Function returns object list with name and properties.
def convert_to_dict_objprop(objs, obj_mass):
    objs_dict = []
    for i, obj in enumerate(objs):
        obj_dict = {'name': obj , 'mass' : obj_mass[i]}
        # obj_dict = {'name': obj , 'mass' : 1.0}
        objs_dict.append(obj_dict)
    return objs_dict

def get_ai2_thor_objects(floor_plan_id):
    # connector to ai2thor to get object list
    controller = ai2thor.controller.Controller(scene="FloorPlan"+str(floor_plan_id))
    obj = list([obj["objectType"] for obj in controller.last_event.metadata["objects"]])
    obj_mass = list([obj["mass"] for obj in controller.last_event.metadata["objects"]])
    controller.stop()
    obj = convert_to_dict_objprop(obj, obj_mass)
    return obj

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--floor-plan", type=int, required=True)
    parser.add_argument("--openai-api-key-file", type=str, default="api_key")
    parser.add_argument("--gpt-version", type=str, default="gpt-6-luna", 
                        choices=['gpt-6-luna'])
    
    parser.add_argument("--prompt-decompse-set", type=str, default="train_task_decompose", 
                        choices=['train_task_decompose'])
    
    parser.add_argument("--prompt-allocation-set", type=str, default="train_task_allocation", 
                        choices=['train_task_allocation'])
    
    parser.add_argument("--test-set", type=str, default="final_test", 
                        choices=['final_test'])
    
    parser.add_argument("--log-results", type=bool, default=True)
    
    args = parser.parse_args()

    set_api_key(args.openai_api_key_file)
    
    if not os.path.isdir(f"./logs/"):
        os.makedirs(f"./logs/")
        
    # read the tasks        
    test_tasks = []
    robots_test_tasks = []  
    gt_test_tasks = []    
    trans_cnt_tasks = []
    max_trans_cnt_tasks = []  
    with open (f"./data/{args.test_set}/FloorPlan{args.floor_plan}.json", "r") as f:
        for line in f.readlines():
            data = json.loads(line)
            values = list(data.values())

            test_tasks.append(values[0])
            robots_test_tasks.append(values[1])

            # Optional evaluation fields
            gt_test_tasks.append(values[2] if len(values) > 2 else [])
            trans_cnt_tasks.append(values[3] if len(values) > 3 else 0)
            max_trans_cnt_tasks.append(values[4] if len(values) > 4 else 0)

                    
    print(f"\n----Test set tasks----\n{test_tasks}\nTotal: {len(test_tasks)} tasks\n")
    # prepare list of robots for the tasks
    available_robots = []
    for robots_list in robots_test_tasks:
        task_robots = []
        for i, r_id in enumerate(robots_list):
            rob = robots.robots [r_id-1]
            # rename the robot
            rob['name'] = 'robot' + str(i+1)
            task_robots.append(rob)
        available_robots.append(task_robots)
        
    
    ######## Train Task Decomposition ########
        
    # prepare train decompostion demonstration for ai2thor samples
    prompt = f"from skills import " + actions.ai2thor_actions
    prompt += f"\nimport time"
    prompt += f"\nimport threading"
    objects_ai = f"\n\nobjects = {get_ai2_thor_objects(args.floor_plan)}"
    prompt += objects_ai
    
    # read input train prompts
    decompose_prompt_file = open(os.getcwd() + "/data/pythonic_plans/" + args.prompt_decompse_set + ".py", "r")
    decompose_prompt = decompose_prompt_file.read()
    decompose_prompt_file.close()
    
    prompt += "\n\n" + decompose_prompt
    
    print ("Generating Decompsed Plans...")

    planning_start = time.perf_counter()
    decomposition_start = time.perf_counter()
    decomposed_plan = []
    decomposition_metrics_by_task = []
    for task in test_tasks:
        task_start = time.perf_counter()
        usage_before = dict(LLM_METRICS)
        curr_prompt =  f"{prompt}\n\n# Task Description: {task}"
        
        if "gpt" not in args.gpt_version:
            # older gpt versions
            _, text = LM(curr_prompt, args.gpt_version, max_tokens=1000, stop=["def"], frequency_penalty=0.15)
        else:            
            messages = [{"role": "user", "content": curr_prompt}]
            _, text = LM(messages,args.gpt_version, max_tokens=1300, frequency_penalty=0.0)

        decomposed_plan.append(text)
        decomposition_metrics_by_task.append({
            "time_seconds": time.perf_counter() - task_start,
            "api_call_count": LLM_METRICS["api_call_count"] - usage_before["api_call_count"],
            "prompt_tokens": LLM_METRICS["prompt_tokens"] - usage_before["prompt_tokens"],
            "completion_tokens": LLM_METRICS["completion_tokens"] - usage_before["completion_tokens"],
            "total_tokens": LLM_METRICS["total_tokens"] - usage_before["total_tokens"],
            "api_call_seconds": LLM_METRICS["api_call_seconds"] - usage_before["api_call_seconds"],
        })

    decomposition_seconds = time.perf_counter() - decomposition_start
    allocation_start = time.perf_counter()
    print ("Generating Allocation Solution...")

    ######## Train Task Allocation - SOLUTION ########
    prompt = f"from skills import " + actions.ai2thor_actions
    prompt += f"\nimport time"
    prompt += f"\nimport threading"
    
    prompt_file = os.getcwd() + "/data/pythonic_plans/" + args.prompt_allocation_set + "_solution.py"
    allocated_prompt_file = open(prompt_file, "r")
    allocated_prompt = allocated_prompt_file.read()
    allocated_prompt_file.close()
    
    prompt += "\n\n" + allocated_prompt + "\n\n"
    
    allocated_plan = []
    allocation_metrics_by_task = []
    for i, plan in enumerate(decomposed_plan):
        task_start = time.perf_counter()
        usage_before = dict(LLM_METRICS)
        no_robot  = len(available_robots[i])
        curr_prompt = prompt + plan
        curr_prompt += f"\n# TASK ALLOCATION"
        curr_prompt += f"\n# Scenario: There are {no_robot} robots available, The task should be performed using the minimum number of robots necessary. Robots should be assigned to subtasks that match its skills and mass capacity. Using your reasoning come up with a solution to satisfy all contraints."
        curr_prompt += f"\n\nrobots = {available_robots[i]}"
        curr_prompt += f"\n{objects_ai}"
        curr_prompt += f"\n\n# IMPORTANT: The AI should ensure that the robots assigned to the tasks have all the necessary skills to perform the tasks. IMPORTANT: Determine whether the subtasks must be performed sequentially or in parallel, or a combination of both and allocate robots based on availablitiy. "
        curr_prompt += f"\n# SOLUTION  \n"

        if "gpt" not in args.gpt_version:
            # older versions of GPT
            _, text = LM(curr_prompt, args.gpt_version, max_tokens=1000, stop=["def"], frequency_penalty=0.65)
        
        elif "gpt-3.5" in args.gpt_version:
            # gpt 3.5 and its variants
            messages = [{"role": "user", "content": curr_prompt}]
            _, text = LM(messages, args.gpt_version, max_tokens=1500, frequency_penalty=0.35)
        
        else:          
            # gpt 4.0
            messages = [{"role": "system", "content": "You are a Robot Task Allocation Expert. Determine whether the subtasks must be performed sequentially or in parallel, or a combination of both based on your reasoning. In the case of Task Allocation based on Robot Skills alone - First check if robot teams are required. Then Ensure that robot skills or robot team skills match the required skills for the subtask when allocating. Make sure that condition is met. In the case of Task Allocation based on Mass alone - First check if robot teams are required. Then Ensure that robot mass capacity or robot team combined mass capacity is greater than or equal to the mass for the object when allocating. Make sure that condition is met. In both the Task Task Allocation based on Mass alone and Task Allocation based on Skill alone, if there are multiple options for allocation, pick the best available option by reasoning to the best of your ability."},{"role": "system", "content": "You are a Robot Task Allocation Expert"},{"role": "user", "content": curr_prompt}]
            _, text = LM(messages, args.gpt_version, max_tokens=400, frequency_penalty=0.69)

        allocated_plan.append(text)
        allocation_metrics_by_task.append({
            "time_seconds": time.perf_counter() - task_start,
            "api_call_count": LLM_METRICS["api_call_count"] - usage_before["api_call_count"],
            "prompt_tokens": LLM_METRICS["prompt_tokens"] - usage_before["prompt_tokens"],
            "completion_tokens": LLM_METRICS["completion_tokens"] - usage_before["completion_tokens"],
            "total_tokens": LLM_METRICS["total_tokens"] - usage_before["total_tokens"],
            "api_call_seconds": LLM_METRICS["api_call_seconds"] - usage_before["api_call_seconds"],
        })

    allocation_seconds = time.perf_counter() - allocation_start
    code_generation_start = time.perf_counter()
    print ("Generating Allocated Code...")
    
    ######## Train Task Allocation - CODE Solution ########

    prompt = f"from skills import " + actions.ai2thor_actions
    prompt += f"\nimport time"
    prompt += f"\nimport threading"
    prompt += objects_ai
    
    code_plan = []
    code_generation_metrics_by_task = []

    prompt_file1 = os.getcwd() + "/data/pythonic_plans/" + args.prompt_allocation_set + "_code.py"
    code_prompt_file = open(prompt_file1, "r")
    code_prompt = code_prompt_file.read()
    code_prompt_file.close()
    
    prompt += "\n\n" + code_prompt + "\n\n"

    for i, (plan, solution) in enumerate(zip(decomposed_plan,allocated_plan)):
        task_start = time.perf_counter()
        usage_before = dict(LLM_METRICS)
        curr_prompt = prompt + plan
        curr_prompt += f"\n# TASK ALLOCATION"
        curr_prompt += f"\n\nrobots = {available_robots[i]}"
        curr_prompt += solution
        curr_prompt += f"\n# CODE Solution  \n"
        
        if "gpt" not in args.gpt_version:
            # older versions of GPT
            _, text = LM(curr_prompt, args.gpt_version, max_tokens=1000, stop=["def"], frequency_penalty=0.30)
        else:            
            # using variants of gpt 4 or 3.5
            messages = [
                {
                    "role": "system",
                    "content": (
                        "You are a Python code generator. "
                        "Return ONLY executable Python source code. "
                        "Do not include explanations, natural language, "
                        "or Markdown code fences."
                        "Important instructions for code generation: "

                        "1. Do NOT import GoToObject, PickupObject, SliceObject,"
                        "or any other robot action functions from a module named 'skills'."

                        "2. All required robot action functions are already defined"
                        "in the execution environment. You can call them directly."

                        "3. The variable `robots` is a list of robot dictionaries."
                        "Each robot dictionary contains information such as"
                        "its name, skills, and mass."

                        "4. When selecting a robot, use the robot dictionary itself."
                        "For example:"
                            "robot = robots[0]"

                        "Do NOT use:"
                            "robot = robots[0]['name']"

                        "5. Pass the robot dictionary directly to robot action functions."

                        "6. Generate executable Python code only."
                        "Do NOT include explanations, Markdown code fences,"
                        "or any text outside the Python code."

                        "7. Preserve the execution order and dependencies stated"
                        "in the task-allocation solution."

                        "8. If the allocation solution identifies independent"
                        "subtasks that can run in parallel, execute them using"
                        "separate threading.Thread instances. Start all independent"
                        "threads before joining them. Do not serialize independent"
                        "subtasks into one sequential function."

                        "9. If a subtask depends on another subtask, preserve that"
                        "dependency and execute it only after its prerequisite"
                        "has completed. Use thread.join() when a later step must"
                        "wait for a parallel subtask."
                    )
                },
                {
                    "role": "user",
                    "content": curr_prompt
                }
            ]
            _, text = LM(
                messages,
                args.gpt_version,
                max_tokens=1400,
                frequency_penalty=0.4
            )

        code_plan.append(text)
        code_generation_metrics_by_task.append({
            "time_seconds": time.perf_counter() - task_start,
            "api_call_count": LLM_METRICS["api_call_count"] - usage_before["api_call_count"],
            "prompt_tokens": LLM_METRICS["prompt_tokens"] - usage_before["prompt_tokens"],
            "completion_tokens": LLM_METRICS["completion_tokens"] - usage_before["completion_tokens"],
            "total_tokens": LLM_METRICS["total_tokens"] - usage_before["total_tokens"],
            "api_call_seconds": LLM_METRICS["api_call_seconds"] - usage_before["api_call_seconds"],
        })

    code_generation_seconds = time.perf_counter() - code_generation_start
    planning_seconds = time.perf_counter() - planning_start

    # save generated plan
    exec_folders = []
    if args.log_results:
        line = {}
        now = datetime.now() # current date and time
        date_time = now.strftime("%m-%d-%Y-%H-%M-%S")
        
        for idx, task in enumerate(test_tasks):
            task_name = "{fxn}".format(fxn = '_'.join(task.split(' ')))
            task_name = task_name.replace('\n','')
            folder_name = f"{task_name}_plans_{date_time}"
            exec_folders.append(folder_name)
            
            os.mkdir("./logs/"+folder_name)
     
            with open(f"./logs/{folder_name}/log.txt", 'w') as f:
                f.write(task)
                f.write(f"\n\nGPT Version: {args.gpt_version}")
                f.write(f"\n\nFloor Plan: {args.floor_plan}")
                f.write(f"\n{objects_ai}")
                f.write(f"\nrobots = {available_robots[idx]}")
                f.write(f"\nground_truth = {gt_test_tasks[idx]}")
                f.write(f"\ntrans = {trans_cnt_tasks[idx]}")
                f.write(f"\nmax_trans = {max_trans_cnt_tasks[idx]}")

            with open(f"./logs/{folder_name}/decomposed_plan.py", 'w') as d:
                d.write(decomposed_plan[idx])
                
            with open(f"./logs/{folder_name}/allocated_plan.py", 'w') as a:
                a.write(allocated_plan[idx])
                
            with open(f"./logs/{folder_name}/code_plan.py", 'w') as x:
                x.write(code_plan[idx])

            generation_metrics = {
                "system": "SMART-LLM",
                "task": task,
                "floor_plan": args.floor_plan,
                "model": args.gpt_version,
                "robot_count": len(available_robots[idx]),
                "planning_time_seconds": (
                    decomposition_metrics_by_task[idx]["time_seconds"]
                    + allocation_metrics_by_task[idx]["time_seconds"]
                    + code_generation_metrics_by_task[idx]["time_seconds"]
                ),
                "decomposition_time_seconds": decomposition_metrics_by_task[idx]["time_seconds"],
                "allocation_time_seconds": allocation_metrics_by_task[idx]["time_seconds"],
                "code_generation_time_seconds": code_generation_metrics_by_task[idx]["time_seconds"],
                "llm_api": {
                    "api_call_count": (decomposition_metrics_by_task[idx]["api_call_count"]
                        + allocation_metrics_by_task[idx]["api_call_count"]
                        + code_generation_metrics_by_task[idx]["api_call_count"]),
                    "prompt_tokens": (decomposition_metrics_by_task[idx]["prompt_tokens"]
                        + allocation_metrics_by_task[idx]["prompt_tokens"]
                        + code_generation_metrics_by_task[idx]["prompt_tokens"]),
                    "completion_tokens": (decomposition_metrics_by_task[idx]["completion_tokens"]
                        + allocation_metrics_by_task[idx]["completion_tokens"]
                        + code_generation_metrics_by_task[idx]["completion_tokens"]),
                    "total_tokens": (decomposition_metrics_by_task[idx]["total_tokens"]
                        + allocation_metrics_by_task[idx]["total_tokens"]
                        + code_generation_metrics_by_task[idx]["total_tokens"]),
                    "api_call_seconds": (decomposition_metrics_by_task[idx]["api_call_seconds"]
                        + allocation_metrics_by_task[idx]["api_call_seconds"]
                        + code_generation_metrics_by_task[idx]["api_call_seconds"]),
                },
                "measurement_note": "Planning/API measurements only; simulator execution is recorded separately in execution_metrics.json.",
            }
            with open(f"./logs/{folder_name}/generation_metrics.json", "w", encoding="utf-8") as metrics_file:
                json.dump(generation_metrics, metrics_file, ensure_ascii=False, indent=2)
            