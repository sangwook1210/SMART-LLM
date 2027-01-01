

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
pending_navigation_agents = set()


def submit_action(action):
    """Queue an action asynchronously (matching the original SMART-LLM API)."""
    item = dict(action)
    with action_condition:
        if task_over:
            raise RuntimeError("Cannot submit an action after execution has stopped.")
        action_queue.append(item)
        action_condition.notify()
    return item


def navigation_pending(agent_id):
    """Whether an ObjectNav request for this agent is queued or executing."""
    with action_condition:
        return agent_id in pending_navigation_agents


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
            if act.get("action") == "ObjectNavExpertAction":
                with action_condition:
                    pending_navigation_agents.discard(act.get("agent_id"))
                    action_condition.notify_all()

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

            # Do not flood the queue when Controller.step is slow (e.g. Colab
            # CPU/llvmpipe). Keep at most one navigation request per agent in
            # flight. Different agents still enqueue independently.
            if navigation_pending(agent_id):
                time.sleep(0.1)
                continue

            with action_condition:
                if agent_id not in pending_navigation_agents:
                    pending_navigation_agents.add(agent_id)
                    action_queue.append({
                        'action': 'ObjectNavExpertAction',
                        'position': {
                            'x': crp[ia][0],
                            'y': crp[ia][1],
                            'z': crp[ia][2]
                        },
                        'agent_id': agent_id
                    })
                    action_condition.notify()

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