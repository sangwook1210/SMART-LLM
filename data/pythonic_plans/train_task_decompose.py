# Task Description: Put an Egg in the Fridge, and place a pot containing Apple slices into the refrigerator.

# GENERAL TASK DECOMPOSITION 
# Decompose and parallelize subtasks where ever possible
# Independent subtasks:
# SubTask 1: Put an Egg in the Fridge. (Skills Required: GoToObject, PickupObject, OpenObject, PutObject, CloseObject)
# SubTask 2: Prepare Apple Slices. (Skills Required: GoToObject, PickupObject, SliceObject, PutObject)
# SubTask 3: Place the Pot with Apple Slices in the Fridge. (Skills Required: GoToObject, PickupObject, PutObject, OpenObject, CloseObject)
# We can parallelize SubTask 1 and SubTask 2 because they don't depend on each other.

# CODE
def put_egg_in_fridge():
    # 0: SubTask 1: Put an Egg in the Fridge
    # 1: Go to the Egg.
    GoToObject('Egg')
    # 2: Pick up the Egg.
    PickupObject('Egg')
    # 3: go to the Fridge.
    GoToObject('Fridge')
    # 4: Open the Fridge.
    OpenObject('Fridge')
    # 5: place the Egg inside the Fridge
    PutObject('Egg', 'Fridge')
    # 6: Close the Fridge.
    CloseObject('Fridge')

def prepare_apple_slices():
    # 0: SubTask 2: Prepare Apple Slices
    # 1: Go to the Knife.
    GoToObject('Knife')
    # 2: Pick up the Knife.
    PickupObject('Knife')
    # 3: Go to the Apple.
    GoToObject('Apple')
    # 4: Cut the Apple into slices.
    SliceObject('Apple')
    # 5: Go to the diningtable.
    GoToObject('DiningTable')
    # 6: Put the Knife on the diningtable.
    PutObject('Knife', 'DiningTable')

def place_pot_with_apple_slices():
    # 0: SubTask 3: Place the Pot with Apple Slices in the Fridge
    # 1: Go to the Apple slice.
    GoToObject('Apple')
    # 2: Pick up a slice of Apple.
    PickupObject('Apple')
    # 3: Go to the pot.
    GoToObject('Pot')
    # 4: Place the Apple slice in the pot.
    PutObject('Apple', 'Pot')
    # 5: Pick up the pot.
    PickupObject('Pot')
    # 6: Go to the refrigerator.
    GoToObject('Fridge')
    # 7: Open the Fridge, 
    OpenObject('Fridge')
    # 8: Put the pot in the refrigerator.
    PutObject('Pot', 'Fridge')
    # 9: Close the Fridge.
    CloseObject('Fridge')

# Parallelize SubTask 1 and SubTask 2
task1_thread = threading.Thread(target=put_egg_in_fridge)
task2_thread = threading.Thread(target=prepare_apple_slices)

# Start executing SubTask 1 and SubTask 2 in parallel
task1_thread.start()
task2_thread.start()

# Wait for both SubTask 1 and SubTask 2 to finish
task1_thread.join()
task2_thread.join()

# Execute SubTask 3 after SubTask 1 and SubTask 2 are complete
place_pot_with_apple_slices()

# Task Put an Egg in the Fridge, and place a pot containing Apple slices into the refrigerator is done





# Task Description: cook an egg then put it back inside the fridge and chill the bread from the counter then put it on the counter.

# GENERAL TASK DECOMPOSITION
# Decompose and parallelize subtasks where ever possible
# Independent subtasks:
# SubTask 1: Cook an Egg and put it back inside the Fridge. (Skills Required: GoToObject, PickupObject, OpenObject, PutObject, CloseObject, SwitchOn, SwitchOff)
# SubTask 2: Chill the bread from the counter then put it on the counter. (Skills Required: GoToObject, PickupObject, OpenObject, PutObject, CloseObject, )
# We can parallelize SubTask 1 and SubTask 2 because they don't depend on each other.

# CODE
def cook_egg_and_put_in_fridge():
    # 0: SubTask 1: Cook an Egg and put it back inside the Fridge
    # 1: go to the fridge
    GoToObject('Egg')
    # 2: pick up the egg
    PickupObject('Egg')
    # 3: walk towards the microwave
    GoToObject('Microwave')
    # 4: open the microwave door
    OpenObject('Microwave')
    # 5: Put the Egg inside the Microwave
    PutObject('Egg', 'Microwave')
    # 6: Close the Microwave
    CloseObject('Microwave')
    # 7: Switch on Microwave
    SwitchOn('Microwave')
    # 8: Wait for a while to let the egg cook.
    time.sleep(5)
    # 9: Switch off Microwave
    SwitchOff('Microwave')
    # 10: Open the Microwave door
    OpenObject('Microwave')
    # 11: Take the Egg out
    PickupObject('Egg')
    # 12: Close the Microwave
    CloseObject('Microwave')
    # 11: Go to the Fridge
    GoToObject('Fridge')
    # 12: Open the Fridge
    OpenObject('Fridge')
    # 13: Put the Egg inside to cool it
    PutObject('Egg', 'Fridge')
    # 14: Close the Fridge
    CloseObject('Fridge')

def chill_bread_and_put_on_counter():
    # 0: SubTask 2: Chill the bread from the counter then put it on the counter
    # 1: Go to the Bread
    GoToObject('Bread')
    # 2: Grab the bread
    PickupObject('Bread')
    # 3: Go to Fridge.
    GoToObject('Fridge')
    # 4: Open Fridge
    OpenObject('Fridge')
    # 5: Put Bread in Fridge
    PutObject('Bread', 'Fridge')
    # 6: Close Fridge
    CloseObject('Fridge')
    # 7: Wait for a while to let the bread c0ol.
    time.sleep(5)
    # 8: Open Fridge
    OpenObject('Fridge')
    # 9: Take bread out
    PickupObject('Bread')
    # 10: Close Fridge
    CloseObject('Fridge')
    # 11: Go to the counter.
    GoToObject('Countertop')
    # 12: Put the bread on the counter.
    PutObject('Bread', 'CounterTop')

# Parallelize SubTask 1 and SubTask 2
task1_thread = threading.Thread(target=cook_egg_and_put_in_fridge)
task2_thread = threading.Thread(target=chill_bread_and_put_on_counter)

# Start executing SubTask 1 and SubTask 2 in parallel
task1_thread.start()
task2_thread.start()

# Wait for both SubTask 1 and SubTask 2 to finish
task1_thread.join()
task2_thread.join()

# Task cook an egg then put it back inside the fridge and chill the bread from the counter then put it on the counter is done





# Task Description: Make a sandwich with sliced lettuce, sliced tomato, sliced bread and serve it on a washed plate.

# GENERAL TASK DECOMPOSITION
# Decompose and parallelize subtasks where ever possible
# Independent subtasks:
# SubTask 1: Slice the Lettuce, Tomato, and Bread. (Skills Required: GoToObject, PickupObject, SliceObject, PutObject)
# SubTask 2: Wash the Plate. (Skills Required: GoToObject, PickupObject, PutObject, SwitchOn, SwitchOff)
# SubTask 3: Assemble the Sandwich. (Skills Required: GoToObject, PickupObject, PutObject)
# We can parallelize SubTask 1 and SubTask 2 because they don't depend on each other.

# CODE
def slice_ingredients():
    # 0: SubTask 1: Slice the Lettuce, Tomato, and Bread
    # 1: Go to the Knife.
    GoToObject('Knife')
    # 2: Pick up the Knife.
    PickupObject('Knife')
    # 3: Go to the Lettuce.
    GoToObject('Lettuce')
    # 4: Slice the Lettuce.
    SliceObject('Lettuce')
    # 5: Go to the Tomato.
    GoToObject('Tomato')
    # 6: Slice the Tomato.
    SliceObject('Tomato')
    # 7: Go to the Bread.
    GoToObject('Bread')
    # 8: Slice the Bread.
    SliceObject('Bread')
    # 9: Go to the countertop.
    GoToObject('CounterTop')
    # 10: Put the Knife back on the CounterTop.
    PutObject('Knife', 'CounterTop')

def wash_plate():
    # 0: SubTask 2: Wash the Plate
    # 1: Go to the Plate.
    GoToObject('Plate')
    # 2: Pick up the Plate.
    PickupObject('Plate')
    # 3: Go to the Sink.
    GoToObject('Sink')
    # 4: Put the plate inside the sink
    PutObject('Plate', 'Sink')
    # 5: Switch on the Faucet to clean the Plate
    SwitchOn('Faucet')
    # 6: Wait for a while to let the plate clean.
    time.sleep(5)
    # 7: Switch off the Faucet
    SwitchOff('Faucet')
    # 8: Pick up the clean Plate.
    PickupObject('Plate')
    # 9: Go to the CounterTop.
    GoToObject('CounterTop')
    # 10: Place the Plate on the CounterTop
    PutObject('Plate', 'CounterTop')

def assemble_sandwich():
    # 0: SubTask 3: Assemble the Sandwich
    # 1: Go to the Bread slice.
    GoToObject('Bread')
    # 2: Pick up the Bread slice.
    PickupObject('Bread')
    # 3: Go to the Plate.
    GoToObject('Plate')
    # 4: Place a slice of Bread on the Plate
    PutObject('Bread', 'Plate')
    # 5: Go to the Lettuce.
    GoToObject('Lettuce')
    # 6: Pick up the Lettuce.
    PickupObject('Lettuce')
    # 7: Go to the Plate.
    GoToObject('Plate')
    # 8: Place a slice of Lettuce on the Plate
    PutObject('Lettuce', 'Plate')
    # 9: Go to the Tomato.
    GoToObject('Tomato')
    # 10: Pick up the Tomato.
    PickupObject('Tomato')
    # 11: Go to the Plate.
    GoToObject('Plate')
    # 12: Place a slice of Tomato on the Plate
    PutObject('Tomato', 'Plate')
    # 13: Go to another Bread slice.
    GoToObject('Bread')
    # 14: Pick up the Bread slice.
    PickupObject('Bread')
    # 15: Go to the Plate.
    GoToObject('Plate')
    # 17: Place another slice of Bread on top of the Plate.
    PutObject('Bread', 'Plate')

# Parallelize SubTask 1 and SubTask 2
task1_thread = threading.Thread(target=slice_ingredients)
task2_thread = threading.Thread(target=wash_plate)

# Start executing SubTask 1 and SubTask 2 in parallel
task1_thread.start()
task2_thread.start()

# Wait for both SubTask 1 and SubTask 2 to finish
task1_thread.join()
task2_thread.join()

# Execute SubTask 3 after SubTask 1 and SubTask 2 are complete
assemble_sandwich()

# Task Make a sandwich with sliced lettuce, sliced tomato, sliced bread and serve it on a washed plate is done





# Task Description: fry the potato 

# GENERAL TASK DECOMPOSITION
# Decompose and parallelize subtasks where ever possible
# Independent subtasks:
# SubTask 1: Prepare the Potato. (Skills Required: GoToObject, PickupObject, SliceObject, PutObject)
# SubTask 2: Fry the Potato. (Skills Required: GoToObject, PickupObject, PutObject, SwitchOn, SwitchOff, )
# We can execute SubTask 1 first and then SubTask 2, since they cannot be parallized. 

# CODE
def prepare_potato():
    # 0: SubTask 1: Prepare the Potato
    # 1: Go to the Knife.
    GoToObject('Knife')
    # 2: Pick up the Knife.
    PickupObject('Knife')
    # 3: Go to the Potato.
    GoToObject('Potato')
    # 4: Slice the Potato.
    SliceObject('Potato')
    # 5: Go to the countertop.
    GoToObject('CounterTop')
    # 6: Put the Knife back on the CounterTop.
    PutObject('Knife', 'CounterTop')

def fry_potato():
    # 0: SubTask 2: Fry the Potato
    # 1: Go to the sliced Potato.
    GoToObject('Potato')
    # 2: Pick up the sliced Potato.
    PickupObject('Potato')
    # 3: Go to the Pan.
    GoToObject('Pan')
    # 4: Put the sliced Potato in the Pan.
    PutObject('Potato', 'Pan')
    # 5: Pick up the pan with potato in it.
    PickupObject('Pan')
    # 6: Go to the StoveBurner.
    GoToObject('StoveBurner')
    # 7: Put the Pan on the stove burner.
    PutObject('Pan', 'StoveBurner')
    # 7: Switch on the StoveKnob.
    SwitchOn('StoveKnob')
    # 7: Wait for a while to let the Potato fry.
    time.sleep(5)
    # 8: Switch off the StoveKnob.
    SwitchOff('StoveKnob')
    # 9: Go to the Potato.
    GoToObject('Potato')
    # 10: Pick up the Potato.
    PickupObject('Potato')
    # 11: Go to the Plate.
    GoToObject('Plate')
    # 12: Put the fried Potato on the Plate.
    PutObject('Potato', 'Plate')

# Execute SubTask 1
prepare_potato()

# Execute SubTask 2
fry_potato()

# Task fry the potato is done




# Task Description: Put apple in the fridge 

# GENERAL TASK DECOMPOSITION
# Decompose and parallelize subtasks where ever possible
# Independent subtasks:
# SubTask 1: Put apple in the fridge. (Skills Required: GoToObject, PickupObject, OpenObject, PutObject, CloseObject)
# We can execute SubTask 1.

# CODE
def put_apple_in_fridge():
    # 0: SubTask 1: Put apple in the fridge
    # 1: Go to the Apple.
    GoToObject('Apple')
    # 2: Pick up the Apple.
    PickupObject('Apple')
    # 3: Go to the Fridge.
    GoToObject('Fridge')
    # 4: Open the Fridge.
    OpenObject('Fridge')
    # 5: Put Apple in the Fridge
    PutObject('Apple', 'Fridge')
    # 6: Close Fridge
    CloseObject('Fridge')

# Execute SubTask 1
put_apple_in_fridge()

# Task put apple in the fridge is done


# ============================================================
# IMPORTANT: Environment-aware task decomposition rules
# ============================================================
# 1. Ground all actions in the available environment objects.
#    Use only objects that exist in the provided `objects` list.
#    Do not invent objects or substitute an object with another
#    object merely because they have similar functions.
#
# 2. Interpret task descriptions according to the actual goal.
#    Map natural-language requirements (for example, "well-lit room",
#    "dark room", or "turn on the lights") to the appropriate
#    available object and action in the environment.
#
# 3. When the task requires a well-lit room:
#    If `LightSwitch` exists in the available objects list and the
#    task does not explicitly request a different light source,
#    use GoToObject('LightSwitch') followed by
#    SwitchOn('LightSwitch') to satisfy the lighting requirement.
#    Do not substitute `DeskLamp` or another light source unless
#    the task explicitly requests that object or the environment's
#    goal specification requires it.
#
# 4. Do not add unnecessary actions.
#    Include only actions that are required to achieve the task.
#    Do not use PickupObject when the target object can be
#    manipulated directly without being picked up.
#
# 5. Ensure that every action contributes to the final goal.
#    The generated plan must satisfy every condition described
#    in the task. Do not replace an explicitly required object
#    or state with a semantically similar alternative.
#
# 6. Before generating the final decomposition, verify that:
#    - every referenced object exists in the available objects list;
#    - every selected action is supported by the environment;
#    - the sequence of actions can achieve the requested goal;
#    - no unnecessary action has been included.
#
# 7. Preserve dependencies between actions.
#    Actions that depend on an earlier action must be executed
#    sequentially. Independent subtasks may be parallelized only
#    when doing so does not introduce object or robot conflicts.


# ============================================================
# CRITICAL: Decomposition must not fail because of robot skills
# Targeted rules for tasks such as:
# "Open a book in a well lit room"
# ============================================================
#
# A. Separate ACTION AVAILABILITY from ROBOT CAPABILITY.
#
# 1. The action names listed in the prompt prefix after
#    `from skills import` describe the available action API.
#    They are not a list of skills owned by one particular robot.
#
# 2. If an action name is present in that action/API list, treat it
#    as an available action for task decomposition. For example,
#    `GoToObject`, `OpenObject`, and `SwitchOn` are available when
#    they appear in that list.
#
# 3. Do NOT say that an action is "not imported", "not available",
#    or that the task cannot be decomposed merely because you have
#    not been given the robot list or because no single robot is
#    known to possess every required skill.
#
# 4. The decomposition input contains the task description, the
#    environment object list, and the action/API vocabulary. It may
#    not contain the available robot list. Therefore, do not try to
#    decide which robot can execute each action at this stage.
#
# 5. Robot-specific skill feasibility, robot identity, mass capacity,
#    and assignment are the responsibility of the TASK ALLOCATION
#    stage. Decomposition must identify the actions and skills needed
#    to achieve the goal, even when those skills may be distributed
#    across different robots.
#
# B. Extract the complete goal before planning.
#
# 6. Read the task description and identify every required final
#    object condition. A task containing two conditions must produce
#    subtasks for both conditions.
#
# 7. For "Open a book in a well lit room", interpret the requirements
#    as:
#      - Book must reach the OPENED state.
#      - The room lighting requirement must be satisfied.
#
# 8. When `Book` and `LightSwitch` both exist in the supplied object
#    list, use those exact environment names. Do not claim either
#    object is missing.
#
# 9. When the task asks for a well-lit room and `LightSwitch` exists,
#    use `SwitchOn('LightSwitch')` to satisfy the lighting condition,
#    unless the task explicitly specifies another light source or
#    the task/environment information clearly requires a different one.
#
# C. Construct the decomposition from the available action vocabulary.
#
# 10. For the book-opening requirement, use the available navigation
#     and opening actions:
#       GoToObject('Book')
#       OpenObject('Book')
#
# 11. For the lighting requirement, use the available navigation and
#     switch action:
#       GoToObject('LightSwitch')
#       SwitchOn('LightSwitch')
#
# 12. Do not add `PickupObject('Book')` unless the task, environment
#     rules, or supplied examples establish that pickup is necessary.
#     Opening the book is the requested state change; do not introduce
#     an unrelated manipulation step.
#
# 13. The book-opening subtask and lighting subtask are independent
#     at the goal level. They may be listed as independent subtasks.
#     Do not invent a dependency between them. The later allocation
#     stage decides whether the available robots can execute them
#     concurrently or must serialize them.
#
# D. Required output and self-check.
#
# 14. Always return a concrete GENERAL TASK DECOMPOSITION when the
#     requested objects exist and the required action names are in
#     the supplied action/API vocabulary. Do not replace the plan
#     with a natural-language refusal or an empty response.
#
# 15. Follow the same structure used by the examples:
#       # GENERAL TASK DECOMPOSITION
#       # Independent subtasks:
#       # SubTask 1: ...
#       # SubTask 2: ...
#       # CODE
#       def ...():
#           ...
#
# 16. At the end, verify each requirement separately:
#       - Is every goal condition represented by at least one subtask?
#       - Does every referenced object exist in `objects`?
#       - Is every action name present in the supplied action/API list?
#       - Have robot assignment and robot-specific feasibility been
#         left for the allocation stage?
#       - Have unnecessary actions and unsupported assumptions been
#         avoided?
#
# 17. If a required object is genuinely absent, identify only that
#     object as unavailable and still decompose any other achievable
#     parts of the task. Do not incorrectly report an action as
#     unavailable when it appears in the action/API vocabulary.
#
# ============================================================
# TARGETED EXAMPLE: Open a book in a well lit room
# ============================================================
#
# Given:
#   Task Description: Open a book in a well lit room
#   Available objects include: Book, LightSwitch
#   Available action/API names include:
#   GoToObject, OpenObject, SwitchOn
#
# Expected decomposition:
#
# GENERAL TASK DECOMPOSITION
# Independent subtasks:
# SubTask 1: Open the Book.
#   (Skills Required: GoToObject, OpenObject)
# SubTask 2: Turn on the LightSwitch.
#   (Skills Required: GoToObject, SwitchOn)
# The two subtasks are independent at the goal level.
#
# CODE
# def open_book():
#     GoToObject('Book')
#     OpenObject('Book')
#
# def turn_on_light():
#     GoToObject('LightSwitch')
#     SwitchOn('LightSwitch')
#
# Do not copy this example blindly when the supplied object list or
# task description differs. Match the current task and environment.

# ============================================================
# IMPORTANT: Environmental precondition and task dependency
# ============================================================
#
# 1. Do not determine task dependencies solely by checking
#    whether their final goal states are independent.
#
# 2. Consider the environmental conditions required when
#    an action is performed, not only the final goal states.
#
# 3. If a task description specifies a condition that must
#    be satisfied before another action is performed,
#    represent that condition as a prerequisite subtask.
#
# 4. For the task "Open a book in a well lit room":
#    - Turn on the LightSwitch first.
#    - Open the Book only after the LightSwitch has been
#      successfully turned on.
#
# 5. The required dependency is:
#    SubTask 1: Turn on the LightSwitch.
#    SubTask 2: Open the Book.
#    SubTask 2 depends on SubTask 1.
#
# 6. Do not classify these subtasks as independent or
#    parallelizable.
#
# 7. Preserve this dependency in the allocation and
#    code generation stages.
#
# 8. Do not start the book-opening action in parallel
#    with the lighting action.