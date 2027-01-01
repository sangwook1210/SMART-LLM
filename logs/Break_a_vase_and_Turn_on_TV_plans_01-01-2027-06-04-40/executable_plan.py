import math
import re
import shutil
import subprocess
import time
import threading
import sys
import cv2
import numpy as np
from ai2thor.controller import Controller
from scipy.spatial import distance
from typing import Tuple
from collections import deque
import random
import os
from glob import glob

SCRIPT_DIR = os.path.dirname(os.path.abspath(sys.argv[0]))

def closest_node(node, nodes, no_robot, clost_node_location):
    crps = []
    distances = distance.cdist([node], nodes)[0]
    dist_indices = np.argsort(np.array(distances))
    for i in range(no_robot):
        pos_index = dist_indices[(i * 5) + clost_node_location[i]]
        crps.append (nodes[pos_index])
    return crps

def distance_pts(p1: Tuple[float, float, float], p2: Tuple[float, float, float]):
    return ((p1[0] - p2[0]) ** 2 + (p1[2] - p2[2]) ** 2) ** 0.5

def generate_video():
    frame_rate = 5
    # input_path, prefix, char_id=0, image_synthesis=['normal'], frame_rate=5
    cur_path = SCRIPT_DIR + "/*/"
    for imgs_folder in glob(cur_path, recursive = False):
        view = imgs_folder.split('/')[-2]
        if not os.path.isdir(imgs_folder):
            print("The input path: {} you specified does not exist.".format(imgs_folder))
        else:
            command_set = ['ffmpeg', '-i',
                                '{}/img_%05d.png'.format(imgs_folder), 
                                '-framerate', str(frame_rate),
                                '-pix_fmt', 'yuv420p',
                                '{}/video_{}.mp4'.format(os.path.dirname(__file__), view)]
            subprocess.call(command_set)
        



robots = [{'name': 'robot1', 'skills': ['GoToObject', 'OpenObject', 'CloseObject', 'BreakObject', 'SliceObject', 'SwitchOn', 'SwitchOff', 'PickupObject', 'PutObject', 'DropHandObject', 'ThrowObject', 'PushObject', 'PullObject'], 'mass': 100}, {'name': 'robot2', 'skills': ['GoToObject', 'OpenObject', 'CloseObject', 'BreakObject', 'SliceObject', 'SwitchOn', 'SwitchOff', 'PickupObject', 'PutObject', 'DropHandObject', 'ThrowObject', 'PushObject', 'PullObject'], 'mass': 100}, {'name': 'robot3', 'skills': ['GoToObject', 'OpenObject', 'CloseObject', 'BreakObject', 'SliceObject', 'SwitchOn', 'SwitchOff', 'PickupObject', 'PutObject', 'DropHandObject', 'ThrowObject', 'PushObject', 'PullObject'], 'mass': 100}]

floor_no = 209


ground_truth = [{'name': 'Vase', 'contains': [], 'state': 'BROKEN'}, {'name': 'Television', 'contains': [], 'state': 'ON'}]
no_trans_gt = 0
max_trans = 1


total_exec = 0
success_exec = 0

c = Controller(
    width=500,
    height=500,
    renderDepthImage=False,
    renderNormalsImage=False,
    renderInstanceSegmentation=False,
    renderSemanticSegmentation=False
)
c.reset(
    scene="FloorPlan" + str(floor_no),
    width=500,
    height=500,
    renderDepthImage=False,
    renderNormalsImage=False,
    renderInstanceSegmentation=False,
    renderSemanticSegmentation=False
) 
no_robot = len(robots)

# initialize n agents into the scene
multi_agent_event = c.step(dict(
    action='Initialize',
    agentMode="default",
    snapGrid=False,
    gridSize=0.5,
    rotateStepDegrees=20,
    visibilityDistance=100,
    fieldOfView=90,
    agentCount=no_robot,
    renderDepthImage=False,
    renderInstanceSegmentation=False
    ))

# add a top view camera
event = c.step(action="GetMapViewCameraProperties")
event = c.step(action="AddThirdPartyCamera", **event.metadata["actionReturn"])

# get reachabel positions
reachable_positions_ = c.step(action="GetReachablePositions").metadata["actionReturn"]
reachable_positions = positions_tuple = [(p["x"], p["y"], p["z"]) for p in reachable_positions_]

# randomize postions of the agents
for i in range (no_robot):
    init_pos = random.choice(reachable_positions_)
    c.step(dict(action="Teleport", position=init_pos, agentId=i))
    
objs = list([obj["objectId"] for obj in c.last_event.metadata["objects"]])

print("\n========== OBJECT INFORMATION ==========")

for obj in c.last_event.metadata["objects"]:
    if obj["objectType"] in ["Knife", "Tomato", "Apple"]:
        print(
            "Type:", obj["objectType"],
            "| ID:", obj["objectId"],
            "| Position:", obj["position"],
            "| isPickedUp:", obj.get("isPickedUp"),
            "| isSliced:", obj.get("isSliced")
        )

print("========================================\n")
# print (objs)
    
# x = c.step(dict(action="RemoveFromScene", objectId='Lettuce|+01.11|+00.83|-01.43'))
#c.step({"action":"InitialRandomSpawn", "excludedReceptacles":["Microwave", "Pan", "Chair", "Plate", "Fridge", "Cabinet", "Drawer", "GarbageCan"]})
# c.step({"action":"InitialRandomSpawn", "excludedReceptacles":["Cabinet", "Drawer", "GarbageCan"]})

# A single worker owns all Controller.step() calls, as required by AI2-THOR.
# Plan threads enqueue commands without waiting. The worker serializes simulator
# steps, while commands from different agent IDs can interleave in one scene.
action_queue = []
action_condition = threading.Condition()
task_over = False
recp_id = None


def submit_action(action):
    """Queue one simulator action and wait for its completed result."""
    done = threading.Event()
    item = dict(action)
    item["_done"] = done
    item["_error"] = None

    with action_condition:
        if task_over:
            raise RuntimeError("Cannot submit an action after execution has stopped.")
        action_queue.append(item)
        action_condition.notify()

    if not done.wait(timeout=180):
        raise TimeoutError(
            f"Timed out waiting for action completion: "
            f"{item.get('action')} (agent {item.get('agent_id')})"
        )

    if item["_error"] is not None:
        raise RuntimeError(
            f"Action failed: {item.get('action')}: {item['_error']}"
        ) from item["_error"]

    return item.get("_event")


# Diagnostics: measure every Controller.step() executed by the action worker.
# Images are saved once per N processed action-queue items (not per internal c.step).
IMAGE_SAVE_EVERY = 3
STEP_TIME_STATS = {}


def timed_controller_step(action_name, **kwargs):
    """Run one Controller.step(), log its duration, and record heading changes."""
    agent_id = kwargs.get("agentId")
    before_rotation = None

    if agent_id is not None:
        try:
            before_rotation = (
                c.last_event.events[agent_id]
                .metadata["agent"]["rotation"]["y"]
            )
        except (AttributeError, IndexError, KeyError, TypeError):
            pass

    start_time = time.perf_counter()
    event = c.step(**kwargs)
    elapsed = time.perf_counter() - start_time

    STEP_TIME_STATS.setdefault(action_name, []).append(elapsed)
    print(
        f"[STEP TIME] action={action_name}, agent={agent_id}, "
        f"elapsed={elapsed:.4f}s"
    )

    if agent_id is not None and action_name in ("RotateLeft", "RotateRight"):
        try:
            after_rotation = (
                event.events[agent_id]
                .metadata["agent"]["rotation"]["y"]
            )
            print(
                f"[ROTATION] agent={agent_id}, action={action_name}, "
                f"before={before_rotation:.1f}, after={after_rotation:.1f}, "
                f"requested={kwargs.get('degrees', 0):.1f}"
            )
        except (AttributeError, IndexError, KeyError, TypeError):
            print(f"[ROTATION] agent={agent_id}, after-rotation unavailable")

    return event


def exec_actions():
    global total_exec, success_exec

    # Recreate image folders for this run.
    cur_path = SCRIPT_DIR + "/*/"
    for folder in glob(cur_path, recursive=True):
        shutil.rmtree(folder)

    for i in range(no_robot):
        os.makedirs(os.path.join(SCRIPT_DIR, f"agent_{i+1}"), exist_ok=True)
    os.makedirs(os.path.join(SCRIPT_DIR, "top_view"), exist_ok=True)

    img_counter = 0
    action_count = 0

    while True:
        with action_condition:
            action_condition.wait_for(
                lambda: len(action_queue) > 0 or task_over
            )
            if not action_queue and task_over:
                break
            act = action_queue.pop(0)

        multi_agent_event = None
        try:
            action_name = act["action"]
            agent_id = act.get("agent_id")

            if action_name == "ObjectNavExpertAction":
                before = c.last_event.events[agent_id].metadata["agent"]["position"]
                nav_event = timed_controller_step(
                    "ObjectNavExpertAction",
                    action="ObjectNavExpertAction",
                    position=act["position"],
                    agentId=agent_id
                )
                # MultiAgentEvent.metadata generally exposes the primary
                # event; read the action return from the requested agent.
                agent_event = nav_event.events[agent_id]
                next_action = agent_event.metadata.get("actionReturn")

                if next_action is not None:
                    multi_agent_event = timed_controller_step(
                        next_action,
                        action=next_action,
                        agentId=agent_id,
                        forceAction=True
                    )
                else:
                    multi_agent_event = nav_event

                after = c.last_event.events[agent_id].metadata["agent"]["position"]
                success = multi_agent_event.events[agent_id].metadata.get(
                    "lastActionSuccess"
                )
                print(
                    f"[NAV STEP] agent={agent_id}, next={next_action}, "
                    f"success={success}, before={before}, after={after}"
                )

            elif action_name == "MoveAhead":
                multi_agent_event = timed_controller_step("MoveAhead", action="MoveAhead", agentId=agent_id)
            elif action_name == "MoveBack":
                multi_agent_event = timed_controller_step("MoveBack", action="MoveBack", agentId=agent_id)
            elif action_name == "RotateLeft":
                multi_agent_event = timed_controller_step(
                    "RotateLeft",
                    action="RotateLeft",
                    degrees=act["degrees"],
                    agentId=agent_id
                )
            elif action_name == "RotateRight":
                multi_agent_event = timed_controller_step(
                    "RotateRight",
                    action="RotateRight",
                    degrees=act["degrees"],
                    agentId=agent_id
                )

            elif action_name in {
                "PickupObject", "PutObject", "ToggleObjectOn", "ToggleObjectOff",
                "OpenObject", "CloseObject", "SliceObject", "BreakObject",
                "CleanObject", "ThrowObject"
            }:
                total_exec += 1
                kwargs = {"action": action_name, "agentId": agent_id}
                if "objectId" in act:
                    kwargs["objectId"] = act["objectId"]
                if action_name == "ThrowObject":
                    kwargs["moveMagnitude"] = 7
                # Keep the original connector's forceAction behavior for parity.
                kwargs["forceAction"] = True
                multi_agent_event = timed_controller_step(action_name, **kwargs)

                agent_meta = multi_agent_event.events[agent_id].metadata
                succeeded = bool(agent_meta.get("lastActionSuccess", False))
                if succeeded:
                    success_exec += 1

                print(
                    f"[ACTION RESULT] action={action_name}, agent={agent_id}, "
                    f"object={act.get('objectId')}, success={succeeded}, "
                    f"error={agent_meta.get('errorMessage', '')}"
                )

                if action_name == "PickupObject":
                    inventory = agent_meta.get(
                        "inventoryObjects",
                        agent_meta.get("agent", {}).get("inventoryObjects", [])
                    )
                    print("[INVENTORY]", inventory)

                if action_name == "SliceObject":
                    sliced = [
                        obj for obj in agent_meta.get("objects", [])
                        if obj.get("objectType") == "Tomato"
                        and obj.get("isSliced")
                    ]
                    print("[SLICED TOMATO OBJECTS]", len(sliced))

            elif action_name == "Done":
                multi_agent_event = timed_controller_step("Done", action="Done")
            else:
                raise ValueError(f"Unsupported action: {action_name}")

            # Save every N processed queue items; always preserve the Done state.
            if multi_agent_event is not None:
                action_count += 1
                should_save_frame = (
                    action_count % IMAGE_SAVE_EVERY == 0
                    or action_name == "Done"
                )

                if should_save_frame:
                    for i, event in enumerate(multi_agent_event.events):
                        filename = os.path.join(
                            SCRIPT_DIR, f"agent_{i+1}",
                            f"img_{img_counter:05d}.png"
                        )
                        cv2.imwrite(filename, event.cv2img)

                    frames = c.last_event.events[0].third_party_camera_frames
                    if frames:
                        top_view_rgb = cv2.cvtColor(frames[-1], cv2.COLOR_BGR2RGB)
                        filename = os.path.join(
                            SCRIPT_DIR, "top_view", f"img_{img_counter:05d}.png"
                        )
                        cv2.imwrite(filename, top_view_rgb)

                    img_counter += 1

            act["_event"] = multi_agent_event

        except Exception as exc:
            act["_error"] = exc
            print(f"[ACTION ERROR] {act.get('action')}: {exc}")

        finally:
            # Wake the plan thread that submitted this action, even if the
            # controller step raised an exception.
            if "_done" in act:
                act["_done"].set()

    print("\n========== CONTROLLER.STEP TIMING SUMMARY ==========")
    for action_name, durations in sorted(STEP_TIME_STATS.items()):
        total = sum(durations)
        average = total / len(durations)
        print(
            f"[STEP SUMMARY] action={action_name}, count={len(durations)}, "
            f"total={total:.4f}s, avg={average:.4f}s, "
            f"max={max(durations):.4f}s"
        )
    print("====================================================\n")



actions_thread = threading.Thread(
    target=exec_actions,
    name="AI2THOR-ActionExecutor",
    daemon=False
)
actions_thread.start()

def GoToObject(robots, dest_obj):
    global recp_id
    
    # check if robots is a list
    
    if not isinstance(robots, list):
        # convert robot to a list
        robots = [robots]
    no_agents = len (robots)
    # robots distance to the goal 
    dist_goals = [10.0] * len(robots)
    prev_dist_goals = [10.0] * len(robots)
    count_since_update = [0] * len(robots)
    clost_node_location = [0] * len(robots)
    
    # list of objects in the scene and their centers
    objs = list([obj["objectId"] for obj in c.last_event.metadata["objects"]])
    objs_center = list([obj["axisAlignedBoundingBox"]["center"] for obj in c.last_event.metadata["objects"]])
    if "|" in dest_obj:
        # obj alredy given
        dest_obj_id = dest_obj
        pos_arr = dest_obj_id.split("|")
        dest_obj_center = {'x': float(pos_arr[1]), 'y': float(pos_arr[2]), 'z': float(pos_arr[3])}
    else:
        for idx, obj in enumerate(objs):
            
            match = re.match(dest_obj, obj)
            if match is not None:
                dest_obj_id = obj
                dest_obj_center = objs_center[idx]
                if dest_obj_center != {'x': 0.0, 'y': 0.0, 'z': 0.0}:
                    break # find the first instance
        
    print ("Going to ", dest_obj_id, dest_obj_center)
        
    dest_obj_pos = [dest_obj_center['x'], dest_obj_center['y'], dest_obj_center['z']] 
    
    # closest reachable position for each robot
    # all robots cannot reach the same spot 
    # differt close points needs to be found for each robot
    crp = closest_node(dest_obj_pos, reachable_positions, no_agents, clost_node_location)
    
    goal_thresh = 0.25
    max_navigation_steps = 300
    navigation_steps = 0

    # Continue until every robot passed to this function is within threshold.
    while any(d > goal_thresh for d in dist_goals):
        for ia, robot in enumerate(robots):
            if dist_goals[ia] <= goal_thresh:
                continue

            robot_name = robot['name']
            agent_id = int(robot_name[-1]) - 1

            # Read the latest state published by the single Controller worker.
            metadata = c.last_event.events[agent_id].metadata
            position = metadata["agent"]["position"]
            location = [position["x"], position["y"], position["z"]]
            prev_dist_goals[ia] = dist_goals[ia]
            dist_goals[ia] = distance_pts(location, crp[ia])

            if abs(dist_goals[ia] - prev_dist_goals[ia]) < 0.02:
                count_since_update[ia] += 1
            else:
                count_since_update[ia] = 0

            if count_since_update[ia] >= 8:
                clost_node_location[ia] += 1
                count_since_update[ia] = 0
                # closest_node uses ranked reachable positions; cap the offset
                # to avoid indexing beyond the candidate list.
                max_offset = max(0, len(reachable_positions) - (ia * 5) - 1)
                clost_node_location[ia] = min(
                    clost_node_location[ia], max_offset
                )
                crp = closest_node(
                    dest_obj_pos, reachable_positions, no_agents,
                    clost_node_location
                )
                print(
                    f"[NAV RETARGET] robot={robot_name}, "
                    f"new_goal={crp[ia]}"
                )

            # Wait for this navigation step to finish before checking progress
            # or deciding whether the target is blocked. Controller.step is
            # serialized by the worker; plan threads still interleave requests
            # from different agents through the shared FIFO queue.
            submit_action({
                'action': 'ObjectNavExpertAction',
                'position': {
                    'x': crp[ia][0],
                    'y': crp[ia][1],
                    'z': crp[ia][2]
                },
                'agent_id': agent_id
            })

            navigation_steps += 1
            if navigation_steps >= max_navigation_steps:
                raise RuntimeError(
                    f"Navigation exceeded {max_navigation_steps} steps "
                    f"while approaching {dest_obj_id}. "
                    f"Distances: {dist_goals}"
                )

    # Align each participating robot with the target after navigation.
    for robot in robots:
        agent_id = int(robot['name'][-1]) - 1
        metadata = c.last_event.events[agent_id].metadata
        robot_location = {
            "x": metadata["agent"]["position"]["x"],
            "y": metadata["agent"]["position"]["y"],
            "z": metadata["agent"]["position"]["z"],
            "rotation": metadata["agent"]["rotation"]["y"],
            "horizon": metadata["agent"]["cameraHorizon"]
        }

        robot_object_vec = np.array([
            dest_obj_pos[0] - robot_location['x'],
            dest_obj_pos[2] - robot_location['z']
        ], dtype=float)

        if np.linalg.norm(robot_object_vec) > 1e-8:
            y_axis = np.array([0.0, 1.0])
            unit_y = y_axis / np.linalg.norm(y_axis)
            unit_vector = robot_object_vec / np.linalg.norm(robot_object_vec)

            angle = math.atan2(
                np.linalg.det([unit_vector, unit_y]),
                np.dot(unit_vector, unit_y)
            )
            angle = (360 * angle / (2 * np.pi) + 360) % 360
            rot_angle = (angle - robot_location['rotation'] + 180) % 360 - 180

            if abs(rot_angle) > 1.0:
                if rot_angle > 0:
                    submit_action({
                        'action': 'RotateRight',
                        'degrees': abs(rot_angle),
                        'agent_id': agent_id
                    })
                else:
                    submit_action({
                        'action': 'RotateLeft',
                        'degrees': abs(rot_angle),
                        'agent_id': agent_id
                    })

    print ("Reached: ", dest_obj)
    if dest_obj == "Cabinet" or dest_obj == "Fridge" or dest_obj == "CounterTop":
        recp_id = dest_obj_id
    
def PickupObject(robots, pick_obj):
    if not isinstance(robots, list):
        # convert robot to a list
        robots = [robots]
    no_agents = len (robots)
    # robots distance to the goal 
    for idx in range(no_agents):
        robot = robots[idx]
        print ("PIcking: ", pick_obj)
        robot_name = robot['name']
        agent_id = int(robot_name[-1]) - 1
        # list of objects in the scene and their centers
        objs = list([obj["objectId"] for obj in c.last_event.metadata["objects"]])
        objs_center = list([obj["axisAlignedBoundingBox"]["center"] for obj in c.last_event.metadata["objects"]])
        
        for idx, obj in enumerate(objs):
            match = re.match(pick_obj, obj)
            if match is not None:
                pick_obj_id = obj
                dest_obj_center = objs_center[idx]
                if dest_obj_center != {'x': 0.0, 'y': 0.0, 'z': 0.0}:
                    break # find the first instance
        # GoToObject(robot, pick_obj_id)
        # time.sleep(1)
        print ("Picking Up ", pick_obj_id, dest_obj_center)
        submit_action({'action':'PickupObject', 'objectId':pick_obj_id, 'agent_id':agent_id})
    
def PutObject(robot, put_obj, recp):
    robot_name = robot['name']
    agent_id = int(robot_name[-1]) - 1
    objs = list(set([obj["objectId"] for obj in c.last_event.metadata["objects"]]))
    objs_center = list([obj["axisAlignedBoundingBox"]["center"] for obj in c.last_event.metadata["objects"]])
    objs_dists = list([obj["distance"] for obj in c.last_event.metadata["objects"]])

    metadata = c.last_event.events[agent_id].metadata
    robot_location = [metadata["agent"]["position"]["x"], metadata["agent"]["position"]["y"], metadata["agent"]["position"]["z"]]
    dist_to_recp = 9999999 # distance b/w robot and the recp obj
    for idx, obj in enumerate(objs):
        match = re.match(recp, obj)
        if match is not None:
            dist = objs_dists[idx]
            if dist < dist_to_recp:
                recp_obj_id = obj
                dest_obj_center = objs_center[idx]
                dist_to_recp = dist
                
    
    global recp_id         
    # if recp_id is not None:
    #     recp_obj_id = recp_id
    # GoToObject(robot, recp_obj_id)
    # time.sleep(1)
    submit_action({'action':'PutObject', 'objectId':recp_obj_id, 'agent_id':agent_id})
         
def SwitchOn(robot, sw_obj):
    print ("Switching On: ", sw_obj)
    robot_name = robot['name']
    agent_id = int(robot_name[-1]) - 1
    objs = list(set([obj["objectId"] for obj in c.last_event.metadata["objects"]]))
    
    # turn on all stove burner
    if sw_obj == "StoveKnob":
        for obj in objs:
            match = re.match(sw_obj, obj)
            if match is not None:
                sw_obj_id = obj
                GoToObject(robot, sw_obj_id)
                # time.sleep(1)
                submit_action({'action':'ToggleObjectOn', 'objectId':sw_obj_id, 'agent_id':agent_id})
    
    # all objects apart from Stove Burner
    else:
        for obj in objs:
            match = re.match(sw_obj, obj)
            if match is not None:
                sw_obj_id = obj
                break # find the first instance
        GoToObject(robot, sw_obj_id)
        submit_action({'action':'ToggleObjectOn', 'objectId':sw_obj_id, 'agent_id':agent_id})

        
def SwitchOff(robot, sw_obj):
    print ("Switching Off: ", sw_obj)
    robot_name = robot['name']
    agent_id = int(robot_name[-1]) - 1
    objs = list(set([obj["objectId"] for obj in c.last_event.metadata["objects"]]))
    
    # turn on all stove burner
    if sw_obj == "StoveKnob":
        for obj in objs:
            match = re.match(sw_obj, obj)
            if match is not None:
                sw_obj_id = obj
                submit_action({'action':'ToggleObjectOff', 'objectId':sw_obj_id, 'agent_id':agent_id})
    
    # all objects apart from Stove Burner
    else:
        for obj in objs:
            match = re.match(sw_obj, obj)
            if match is not None:
                sw_obj_id = obj
                break # find the first instance
        GoToObject(robot, sw_obj_id)
        submit_action({'action':'ToggleObjectOff', 'objectId':sw_obj_id, 'agent_id':agent_id})

    
def OpenObject(robot, sw_obj):
    robot_name = robot['name']
    agent_id = int(robot_name[-1]) - 1
    objs = list(set([obj["objectId"] for obj in c.last_event.metadata["objects"]]))
    
    for obj in objs:
        match = re.match(sw_obj, obj)
        if match is not None:
            sw_obj_id = obj
            break # find the first instance
        
    global recp_id
    if recp_id is not None:
        sw_obj_id = recp_id
    
    GoToObject(robot, sw_obj_id)
    submit_action({'action':'OpenObject', 'objectId':sw_obj_id, 'agent_id':agent_id})
    
def CloseObject(robot, sw_obj):
    robot_name = robot['name']
    agent_id = int(robot_name[-1]) - 1
    objs = list(set([obj["objectId"] for obj in c.last_event.metadata["objects"]]))
    
    for obj in objs:
        match = re.match(sw_obj, obj)
        if match is not None:
            sw_obj_id = obj
            break # find the first instance
        
    global recp_id
    if recp_id is not None:
        sw_obj_id = recp_id
        
    GoToObject(robot, sw_obj_id)
    
    submit_action({'action':'CloseObject', 'objectId':sw_obj_id, 'agent_id':agent_id}) 
    
    if recp_id is not None:
        recp_id = None
    
def BreakObject(robot, sw_obj):
    robot_name = robot['name']
    agent_id = int(robot_name[-1]) - 1
    objs = list(set([obj["objectId"] for obj in c.last_event.metadata["objects"]]))
    
    for obj in objs:
        match = re.match(sw_obj, obj)
        if match is not None:
            sw_obj_id = obj
            break # find the first instance
    GoToObject(robot, sw_obj_id)
    submit_action({'action':'BreakObject', 'objectId':sw_obj_id, 'agent_id':agent_id}) 
    
def SliceObject(robot, sw_obj):
    print ("Slicing: ", sw_obj)
    robot_name = robot['name']
    agent_id = int(robot_name[-1]) - 1
    objs = list(set([obj["objectId"] for obj in c.last_event.metadata["objects"]]))
    
    for obj in objs:
        match = re.match(sw_obj, obj)
        if match is not None:
            sw_obj_id = obj
            break # find the first instance
    GoToObject(robot, sw_obj_id)
    submit_action({'action':'SliceObject', 'objectId':sw_obj_id, 'agent_id':agent_id})      
    
def CleanObject(robot, sw_obj):
    robot_name = robot['name']
    agent_id = int(robot_name[-1]) - 1
    objs = list(set([obj["objectId"] for obj in c.last_event.metadata["objects"]]))

    for obj in objs:
        match = re.match(sw_obj, obj)
        if match is not None:
            sw_obj_id = obj
            break # find the first instance
    GoToObject(robot, sw_obj_id)
    submit_action({'action':'CleanObject', 'objectId':sw_obj_id, 'agent_id':agent_id}) 
    
def ThrowObject(robot, sw_obj):
    robot_name = robot['name']
    agent_id = int(robot_name[-1]) - 1
    objs = list(set([obj["objectId"] for obj in c.last_event.metadata["objects"]]))

    for obj in objs:
        match = re.match(sw_obj, obj)
        if match is not None:
            sw_obj_id = obj
            break # find the first instance
    
    submit_action({'action':'ThrowObject', 'objectId':sw_obj_id, 'agent_id':agent_id}) 
    time.sleep(1)
def break_vase(robot):
    GoToObject(robot, 'Vase')
    BreakObject(robot, 'Vase')


def turn_on_television(robot):
    GoToObject(robot, 'Television')
    SwitchOn(robot, 'Television')


task1_thread = threading.Thread(target=break_vase, args=(robots[0],))
task2_thread = threading.Thread(target=turn_on_television, args=(robots[1],))

task1_thread.start()
task2_thread.start()

task1_thread.join()
task2_thread.join()
no_trans = 1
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

generate_video()
