import json
from datetime import datetime, timezone

# Generated SMART-LLM plans may start independent subtask threads. Wait for
# those producer threads first; otherwise the executor could stop while a
# robot is still navigating or before a later action is submitted.
current_thread = threading.current_thread()
for plan_thread in threading.enumerate():
    if plan_thread is current_thread or plan_thread is actions_thread:
        continue
    if plan_thread.is_alive():
        print(f"[SHUTDOWN] Waiting for plan thread: {plan_thread.name}")
        plan_thread.join()

# No plan thread can enqueue more work now. The executor drains the remaining
# queue before exiting because exec_actions() exits only when both the queue
# is empty and task_over is True.
with action_condition:
    task_over = True
    action_condition.notify_all()

actions_thread.join()

if total_exec > 0:
    exec = float(success_exec) / float(total_exec)
else:
    exec = 0.0
    print("WARNING: No executable actions were recorded.")

# Final scene-state diagnostics (includes Vase/Apple and TV states).
print_object_information("FINAL OBJECT INFORMATION")
print (ground_truth)
objs = list([obj for obj in c.last_event.metadata["objects"]])

gcr_tasks = 0.0
gcr_complete = 0.0
for obj_gt in ground_truth:
    obj_name = obj_gt['name']
    state = obj_gt['state']
    contains = obj_gt['contains']
    gcr_tasks += 1
    for obj in objs:
        # if obj_name in obj["name"]:
        #     print (obj)
        if state == 'SLICED':
            if obj_name in obj["name"] and obj["isSliced"]:
                gcr_complete += 1 
                
        if state == 'OFF':
            if obj_name in obj["name"] and not obj["isToggled"]:
                gcr_complete += 1 
        
        if state == 'ON':
            if obj_name in obj["name"] and obj["isToggled"]:
                gcr_complete += 1 
        
        if state == 'HOT':
            # print (obj)
            if obj_name in obj["name"] and obj["temperature"] == 'Hot':
                gcr_complete += 1 
                
        if state == 'COOKED':
            if obj_name in obj["name"] and obj["isCooked"]:
                gcr_complete += 1 
                
        if state == 'OPENED':
            if obj_name in obj["name"] and obj["isOpen"]:
                gcr_complete += 1 
                
        if state == 'CLOSED':
            if obj_name in obj["name"] and not obj["isOpen"]:
                gcr_complete += 1 
                
        if state == 'PICKED':
            if obj_name in obj["name"] and obj["isPickedUp"]:
                gcr_complete += 1 
        
        if len(contains) != 0 and obj_name in obj["name"]:
            print (contains, obj_name, obj["name"])   
            for rec in contains:
                if obj['receptacleObjectIds'] is not None:
                    for r in obj['receptacleObjectIds']:
                        print (rec, r)
                        if rec in r:
                            print (rec, r)
                            gcr_complete += 1 
                    
            
             
sr = 0
tc = 0
if gcr_tasks == 0:
    gcr = 1
else:
    gcr = gcr_complete / gcr_tasks

if gcr == 1.0:
    tc = 1 
    
max_trans += 1
no_trans_gt += 1
print (no_trans_gt, max_trans, no_trans)
if max_trans == no_trans_gt and no_trans_gt == no_trans:
    ru = 1
elif max_trans == no_trans_gt:
    ru = 0
else:
    ru =  (max_trans - no_trans) / (max_trans - no_trans_gt)

if tc == 1 and ru == 1:
    sr = 1

print (f"SR:{sr}, TC:{tc}, GCR:{gcr}, Exec:{exec}, RU:{ru}")

# Persist execution metrics separately from LLM planning metrics.
run_elapsed_seconds = time.perf_counter() - RUN_START_TIME
controller_step_count = sum(len(values) for values in STEP_TIME_STATS.values())
controller_step_seconds = sum(sum(values) for values in STEP_TIME_STATS.values())
step_timing_summary = {
    action_name: {
        "count": len(values),
        "total_seconds": sum(values),
        "average_seconds": (sum(values) / len(values)) if values else 0.0,
        "max_seconds": max(values) if values else 0.0,
    }
    for action_name, values in STEP_TIME_STATS.items()
}
execution_metrics = {
    "system": "SMART-LLM",
    "task": os.path.basename(SCRIPT_DIR).rsplit("_plans_", 1)[0],
    "floor_plan": floor_no,
    "robot_count": no_robot,
    "run_started_at_utc": datetime.fromtimestamp(
        time.time() - run_elapsed_seconds, timezone.utc
    ).isoformat(),
    "run_finished_at_utc": datetime.now(timezone.utc).isoformat(),
    "execution_wall_time_seconds": run_elapsed_seconds,
    "plan_action_count": PLAN_ACTION_COUNT,
    "controller_step_count": controller_step_count,
    "controller_step_total_seconds": controller_step_seconds,
    "object_interaction_attempts": total_exec,
    "object_interaction_successes": success_exec,
    "execution_action_success_rate": exec,
    "success_rate": sr,
    "task_completion": tc,
    "goal_condition_rate": gcr,
    "goal_conditions_completed": gcr_complete,
    "goal_conditions_total": gcr_tasks,
    "robot_utilization": ru,
    "transition_count": no_trans,
    "transition_ground_truth": no_trans_gt,
    "transition_max": max_trans,
    "frame_count": FRAME_COUNTER,
    "controller_step_timing_by_action": step_timing_summary,
    "metric_notes": {
        "execution_action_success_rate": "Successful object-interaction actions divided by attempted object-interaction actions; excludes navigation primitives.",
        "execution_wall_time_seconds": "Measured from executable-plan module startup, including AI2-THOR setup and task execution, but excluding video encoding performed after this metric is written.",
        "controller_step_total_seconds": "Sum of durations measured around Controller.step calls; concurrent wall time is not additive to total run wall time.",
        "robot_utilization": "Existing SMART-LLM RU calculation, preserved without changing its definition.",
    },
}
metrics_path = os.path.join(SCRIPT_DIR, "execution_metrics.json")
with open(metrics_path, "w", encoding="utf-8") as metrics_file:
    json.dump(execution_metrics, metrics_file, ensure_ascii=False, indent=2)
print(f"[METRICS SAVED] {metrics_path}")

generate_video()