def turn_on_light(robot):
    GoToObject(robot, 'LightSwitch')
    SwitchOn(robot, 'LightSwitch')

def open_book(robot):
    GoToObject(robot, 'Book')
    OpenObject(robot, 'Book')

turn_on_light(robots[2])
open_book(robots[1])