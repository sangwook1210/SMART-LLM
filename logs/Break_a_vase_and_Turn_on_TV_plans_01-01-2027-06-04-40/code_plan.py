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