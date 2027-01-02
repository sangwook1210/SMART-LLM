def place_laptop_on_bed():
    robot = robots[0]
    GoToObject(robot, 'Laptop')
    PickupObject(robot, 'Laptop')
    GoToObject(robot, 'Bed')
    PutObject(robot, 'Laptop', 'Bed')

place_laptop_on_bed()