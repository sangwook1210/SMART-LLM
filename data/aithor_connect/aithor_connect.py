

# Use the original 500x500 rendering resolution for faster simulation and video processing.
# Resolution changes image sampling/detail, not the agent's physical field of view.
RENDER_WIDTH = 500
RENDER_HEIGHT = 500

total_exec = 0
success_exec = 0
PLAN_ACTION_COUNT = 0
RUN_START_TIME = time.perf_counter()

c = Controller(
    width=RENDER_WIDTH,
    height=RENDER_HEIGHT,
    renderDepthImage=False,
    renderNormalsImage=False,
    renderInstanceSegmentation=False,
    renderSemanticSegmentation=False
)
c.reset(
    scene="FloorPlan" + str(floor_no),
    width=RENDER_WIDTH,
    height=RENDER_HEIGHT,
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

def get_scene_objects(event=None):
    """Return scene object metadata from a multi-agent event."""
    event = event or c.last_event
    try:
        return event.events[0].metadata.get("objects", [])
    except (AttributeError, IndexError, TypeError):
        return event.metadata.get("objects", [])

def print_object_information(title="OBJECT INFORMATION", object_types=None):
    """Print useful object states; object_types=None prints every scene object."""
    print(f"\\n========== {title} ==========")
    for obj in get_scene_objects():
        if object_types is not None and obj.get("objectType") not in object_types:
            continue
        print(
            "Type:", obj.get("objectType"),
            "| ID:", obj.get("objectId"),
            "| Position:", obj.get("position"),
            "| isBroken:", obj.get("isBroken"),
            "| isToggled:", obj.get("isToggled"),
            "| isPickedUp:", obj.get("isPickedUp"),
            "| isSliced:", obj.get("isSliced"),
            "| isOpen:", obj.get("isOpen"),
            "| isDirty:", obj.get("isDirty")
        )
    print("========================================\\n")


# Find LightSwitch objects
light_switches = [
    obj for obj in c.last_event.metadata["objects"]
    if obj.get("objectType") == "LightSwitch"
]

# Set initial state to OFF
for light_switch in light_switches:
    if light_switch.get("isToggled", False):
        event = c.step({
            "action": "ToggleObjectOff",
            "objectId": light_switch["objectId"],
            "forceAction": True,
            "agentId": 0
        })

        print(
            "[INITIALIZATION]",
            "success =", event.metadata.get("lastActionSuccess"),
            "error =", event.metadata.get("errorMessage")
        )

# Verify
for obj in c.last_event.metadata["objects"]:
    if obj.get("objectType") == "LightSwitch":
        print(
            "[VERIFY]",
            obj["objectId"],
            "isToggled =", obj.get("isToggled")
        )

# Find Blinds objects
blinds_objects = [
    obj for obj in c.last_event.metadata["objects"]
    if obj.get("objectType") == "Blinds"
]

# Set initial state to OPEN
for blinds in blinds_objects:
    if not blinds.get("isOpen", False):
        if not blinds.get("openable", False):
            print("[SKIP] Object is not openable:", blinds["objectId"])
            continue

        event = c.step({
            "action": "OpenObject",
            "objectId": blinds["objectId"],
            "openness": 1.0,
            "forceAction": True,
            "agentId": 0
        })

        print(
            "[INITIALIZATION]",
            "success =", event.metadata.get("lastActionSuccess"),
            "error =", event.metadata.get("errorMessage")
        )

# Verify
for obj in c.last_event.metadata["objects"]:
    if obj.get("objectType") == "Blinds":
        print(
            "[VERIFY]",
            obj["objectId"],
            "isOpen =", obj.get("isOpen"),
            "openness =", obj.get("openness")
        )

print_object_information()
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


# Match the original SMART-LLM capture density: save every simulator step.
# This includes both ObjectNavExpertAction and the primitive action it returns.
FRAME_COUNTER = 0
STEP_TIME_STATS = {}


def timed_controller_step(action_name, **kwargs):
    """Run one Controller.step(), save every resulting frame, and log timing."""
    global FRAME_COUNTER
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

    # Save every Controller.step() result, not merely every queued plan action.
    # Save all agents' views and the top-view frame to keep the video smooth.
    if hasattr(event, "events"):
        for i, agent_event in enumerate(event.events):
            folder = os.path.join(SCRIPT_DIR, f"agent_{i+1}")
            os.makedirs(folder, exist_ok=True)
            filename = os.path.join(folder, f"img_{FRAME_COUNTER:05d}.png")
            cv2.imwrite(filename, agent_event.cv2img)

        try:
            frames = event.events[0].third_party_camera_frames
            if frames:
                top_view = cv2.cvtColor(frames[-1], cv2.COLOR_BGR2RGB)
                folder = os.path.join(SCRIPT_DIR, "top_view")
                os.makedirs(folder, exist_ok=True)
                filename = os.path.join(folder, f"img_{FRAME_COUNTER:05d}.png")
                cv2.imwrite(filename, top_view)
        except (AttributeError, IndexError, TypeError):
            pass

        FRAME_COUNTER += 1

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
    global total_exec, success_exec, FRAME_COUNTER, PLAN_ACTION_COUNT
    FRAME_COUNTER = 0

    # Recreate image folders for this run.
    cur_path = SCRIPT_DIR + "/*/"
    for folder in glob(cur_path, recursive=True):
        shutil.rmtree(folder)

    for i in range(no_robot):
        os.makedirs(os.path.join(SCRIPT_DIR, f"agent_{i+1}"), exist_ok=True)
    os.makedirs(os.path.join(SCRIPT_DIR, "top_view"), exist_ok=True)

    img_counter = 0
    action_count = 0

    OBJECT_INTERACTION_ACTIONS = {
        "PickupObject", "PutObject", "ToggleObjectOn", "ToggleObjectOff",
        "OpenObject", "CloseObject", "SliceObject", "BreakObject",
        "CleanObject", "ThrowObject"
    }

    def get_agent_target(agent_id, object_id):
        agent_event = c.last_event.events[agent_id]
        objects = agent_event.metadata.get("objects", [])
        return agent_event, next(
            (obj for obj in objects if obj.get("objectId") == object_id),
            None
        )

    def ensure_target_visible(agent_id, object_id, action_name):
        """Do not allow object interaction until its target is visible."""
        agent_event, target = get_agent_target(agent_id, object_id)
        if target is None:
            raise RuntimeError(
                f"[VISIBILITY BLOCK] {action_name}: objectId not found: {object_id}"
            )
        if target.get("visible") is True:
            return

        target_pos = target.get("axisAlignedBoundingBox", {}).get(
            "center", target.get("position", {})
        )
        if not all(k in target_pos for k in ("x", "z")):
            raise RuntimeError(
                f"[VISIBILITY BLOCK] Cannot determine target position: {object_id}"
            )

        print(
            f"[VISIBILITY RETRY] action={action_name}, agent={agent_id}, "
            f"object={object_id}, initial_visible={target.get('visible')}, "
            f"distance={target.get('distance')}"
        )

        # Candidate positions are reachable floor positions near the target.
        current_pos = agent_event.metadata["agent"]["position"]
        current_xz = (current_pos["x"], current_pos["z"])
        candidates = []
        for pos in reachable_positions_:
            dx = pos["x"] - target_pos["x"]
            dz = pos["z"] - target_pos["z"]
            d_target = math.sqrt(dx * dx + dz * dz)
            if 0.40 <= d_target <= 1.25:
                d_current = math.sqrt(
                    (pos["x"] - current_xz[0]) ** 2
                    + (pos["z"] - current_xz[1]) ** 2
                )
                # Skip the current grid cell; recovery must try a new position.
                if d_current >= 0.15:
                    candidates.append((d_current, pos))
        candidates.sort(key=lambda item: item[0])

        # Try a small number of nearby reachable positions, nearest first.
        # At each position, face the target and sweep camera pitch.
        tried_positions = 0
        for _, pos in candidates:
            if tried_positions >= 8:
                break
            tried_positions += 1

            before_meta = c.last_event.events[agent_id].metadata
            before_agent = before_meta["agent"]
            rotation = before_agent["rotation"]
            horizon = float(before_agent.get("cameraHorizon", 0.0))

            teleport_event = timed_controller_step(
                "Teleport",
                action="Teleport",
                position={"x": pos["x"], "y": pos["y"], "z": pos["z"]},
                rotation=rotation,
                horizon=horizon,
                agentId=agent_id
            )
            tele_meta = teleport_event.events[agent_id].metadata
            if not tele_meta.get("lastActionSuccess", False):
                continue

            # Compute yaw toward the object's horizontal position.
            agent_pos = tele_meta["agent"]["position"]
            dx = target_pos["x"] - agent_pos["x"]
            dz = target_pos["z"] - agent_pos["z"]
            if math.hypot(dx, dz) > 1e-6:
                desired_yaw = (math.degrees(math.atan2(dx, dz)) + 360.0) % 360.0
                current_yaw = float(tele_meta["agent"]["rotation"]["y"])
                delta_yaw = (desired_yaw - current_yaw + 180.0) % 360.0 - 180.0
                if abs(delta_yaw) > 1.0:
                    turn_action = "RotateRight" if delta_yaw > 0 else "RotateLeft"
                    timed_controller_step(
                        turn_action,
                        action=turn_action,
                        degrees=abs(delta_yaw),
                        agentId=agent_id
                    )

            # Try current pitch, then progressively lower and raise the camera.
            latest_agent = c.last_event.events[agent_id].metadata["agent"]
            current_horizon = float(latest_agent.get("cameraHorizon", 0.0))
            desired_horizons = [
                current_horizon,
                min(current_horizon + 15.0, 60.0),
                min(current_horizon + 30.0, 60.0),
                max(current_horizon - 15.0, -30.0),
                max(current_horizon - 30.0, -30.0)
            ]
            seen_horizons = set()
            for desired_horizon in desired_horizons:
                desired_horizon = round(desired_horizon, 1)
                if desired_horizon in seen_horizons:
                    continue
                seen_horizons.add(desired_horizon)

                current_meta = c.last_event.events[agent_id].metadata
                current_agent = current_meta["agent"]
                now_horizon = float(current_agent.get("cameraHorizon", 0.0))
                pitch_delta = desired_horizon - now_horizon
                if abs(pitch_delta) > 1.0:
                    pitch_action = "LookDown" if pitch_delta > 0 else "LookUp"
                    pitch_event = timed_controller_step(
                        pitch_action,
                        action=pitch_action,
                        degrees=abs(pitch_delta),
                        agentId=agent_id
                    )
                    if not pitch_event.events[agent_id].metadata.get(
                        "lastActionSuccess", False
                    ):
                        continue

                _, refreshed_target = get_agent_target(agent_id, object_id)
                if refreshed_target and refreshed_target.get("visible") is True:
                    print(
                        f"[VISIBILITY RECOVERED] action={action_name}, "
                        f"agent={agent_id}, object={object_id}, "
                        f"distance={refreshed_target.get('distance')}, "
                        f"cameraHorizon="
                        f"{c.last_event.events[agent_id].metadata['agent'].get('cameraHorizon')}"
                    )
                    return

        # Hard stop: never send the interaction while visible=False.
        _, final_target = get_agent_target(agent_id, object_id)
        raise RuntimeError(
            f"[VISIBILITY BLOCK] Refusing {action_name}: "
            f"{object_id} is still not visible after {tried_positions} "
            f"nearby-position attempts. "
            f"visible={final_target.get('visible') if final_target else None}, "
            f"distance={final_target.get('distance') if final_target else None}"
        )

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
                    # Execute the expert's primitive action normally.
                    # forceAction=True bypasses collision/interaction checks and
                    # can make navigation appear successful without valid contact.
                    multi_agent_event = timed_controller_step(
                        next_action,
                        action=next_action,
                        agentId=agent_id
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
            elif action_name in {"LookUp", "LookDown"}:
                multi_agent_event = timed_controller_step(
                    action_name,
                    action=action_name,
                    degrees=act.get("degrees", 15),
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

                # Every object interaction is gated by the acting agent's
                # current per-agent visibility metadata.
                target_id = act.get("objectId")
                if action_name in OBJECT_INTERACTION_ACTIONS:
                    if not target_id:
                        raise RuntimeError(
                            f"[VISIBILITY BLOCK] {action_name} has no objectId."
                        )
                    ensure_target_visible(agent_id, target_id, action_name)

                # Do not bypass AI2-THOR's distance/visibility checks.
                # A successful action should represent a physically valid interaction.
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

                if action_name == "BreakObject":
                    target_id = act.get("objectId")
                    scene_objects = get_scene_objects(multi_agent_event)
                    target = next(
                        (obj for obj in scene_objects
                         if obj.get("objectId") == target_id),
                        None
                    )
                    golden_apples = [
                        obj for obj in scene_objects
                        if obj.get("objectType") == "Apple"
                        or "GoldenApple" in obj.get("objectType", "")
                        or "GoldenApple" in obj.get("objectId", "")
                    ]
                    print(
                        "[BREAK VERIFY] target_id=", target_id,
                        "| target_type=", target.get("objectType") if target else None,
                        "| target_isBroken=", target.get("isBroken") if target else None
                    )
                    for apple in golden_apples:
                        print(
                            "[GOLDEN APPLE STATE]",
                            apple.get("objectId"),
                            "| isBroken=", apple.get("isBroken"),
                            "| position=", apple.get("position")
                        )
                    print_object_information(
                        "OBJECT INFORMATION AFTER BREAK",
                        {"Vase", "Apple", "GoldenApple"}
                    )

                if action_name == "ToggleObjectOn":
                    target_id = act.get("objectId")
                    scene_objects = get_scene_objects(multi_agent_event)
                    target = next(
                        (obj for obj in scene_objects
                         if obj.get("objectId") == target_id),
                        None
                    )
                    print(
                        "[TOGGLE VERIFY] target_id=", target_id,
                        "| target_type=", target.get("objectType") if target else None,
                        "| isToggled=", target.get("isToggled") if target else None
                    )

            elif action_name == "Done":
                multi_agent_event = timed_controller_step("Done", action="Done")
            else:
                raise ValueError(f"Unsupported action: {action_name}")

            # Frames are captured inside timed_controller_step(), once per
            # actual Controller.step() (including navigation primitives).
            if multi_agent_event is not None:
                action_count += 1
                PLAN_ACTION_COUNT += 1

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

    # Avoid repeating navigation when generated code already called GoToObject
    # immediately before a skill wrapper such as BreakObject or SwitchOn.
    all_near = True
    for robot in robots:
        agent_id = int(robot['name'][-1]) - 1
        agent_pos = c.last_event.events[agent_id].metadata["agent"]["position"]
        if distance_pts(
            [agent_pos["x"], agent_pos["y"], agent_pos["z"]],
            dest_obj_pos
        ) > 1.0:
            all_near = False
            break
    if all_near:
        print(f"[NAV SKIP] already near {dest_obj_id}")
        return

    # closest reachable position for each robot
    # all robots cannot reach the same spot 
    # differt close points needs to be found for each robot
    crp = closest_node(dest_obj_pos, reachable_positions, no_agents, clost_node_location)
    
    goal_thresh = 0.25
    max_navigation_steps = 80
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
                    f"agent_id={agent_id}, "
                    f"current_position={location}, "
                    f"new_goal={crp[ia]}, "
                    f"distance_to_goal={dist_goals[ia]:.3f}"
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
         
def find_scene_object_id(object_type_or_id):
    """Resolve an exact objectId or the first object of the requested objectType."""
    scene_objects = get_scene_objects()
    # An exact objectId is always preferred.
    for obj in scene_objects:
        if obj.get("objectId") == object_type_or_id:
            return obj["objectId"]
    # Match objectType exactly (not a loose regex prefix).
    matches = [
        obj for obj in scene_objects
        if obj.get("objectType") == object_type_or_id
    ]
    if not matches:
        # Backward-compatible fallback for callers that pass a regex/prefix.
        matches = [
            obj for obj in scene_objects
            if re.match(str(object_type_or_id), obj.get("objectId", ""))
        ]
    if not matches:
        raise ValueError(f"Object not found in scene: {object_type_or_id}")
    return matches[0]["objectId"]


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
        sw_obj_id = find_scene_object_id(sw_obj)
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
    """Break the requested object instance without hard-coding a scene ID.

    A generic object type (for example, "Vase") resolves to the first matching
    instance in the current scene. A full AI2-THOR objectId remains supported
    when a generated plan explicitly identifies one.
    """
    robot_name = robot['name']
    agent_id = int(robot_name[-1]) - 1
    sw_obj_id = find_scene_object_id(sw_obj)

    # GoToObject is idempotent: if the plan already navigated to this object,
    # it verifies proximity and returns without repeating the full navigation.
    GoToObject(robot, sw_obj_id)

    # Print a focused diagnostic immediately before submitting BreakObject.
    scene_objects = get_scene_objects()
    target = next(
        (obj for obj in scene_objects if obj.get("objectId") == sw_obj_id),
        None
    )
    agent_meta = c.last_event.events[agent_id].metadata
    agent_position = agent_meta.get("agent", {}).get("position", {})
    target_position = target.get("position", {}) if target else {}
    print(
        f"[BREAK PRE-ACTION] robot={robot_name}, agent_id={agent_id}, "
        f"target_id={sw_obj_id}, "
        f"target_type={target.get('objectType') if target else None}, "
        f"target_position={target_position}, "
        f"agent_position={agent_position}, "
        f"visible={target.get('visible') if target else None}, "
        f"distance={target.get('distance') if target else None}, "
        f"isBroken={target.get('isBroken') if target else None}"
    )
    print_object_information(
        "OBJECT INFORMATION IMMEDIATELY BEFORE BREAK",
        {"Vase", "Apple", "GoldenApple"}
    )

    submit_action({
        'action': 'BreakObject',
        'objectId': sw_obj_id,
        'agent_id': agent_id
    })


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