def wash_and_place_lettuce(robot_list):
    robot = robot_list[1]
    GoToObject(robot, 'Lettuce')
    PickupObject(robot, 'Lettuce')
    GoToObject(robot, 'Sink')
    CleanObject(robot, 'Lettuce')
    GoToObject(robot, 'CounterTop')
    PutObject(robot, 'Lettuce', 'CounterTop')

if any('CleanObject' in robot.get('skills', []) for robot in robots):
    wash_and_place_lettuce(robots)