import threading


def break_cellphone(robot):
    GoToObject(robot, 'CellPhone')
    BreakObject(robot, 'CellPhone')


def close_blinds(robot):
    GoToObject(robot, 'Blinds')
    CloseObject(robot, 'Blinds')


task1_thread = threading.Thread(target=break_cellphone, args=(robots[1],))
task2_thread = threading.Thread(target=close_blinds, args=(robots[0],))

task1_thread.start()
task2_thread.start()

task1_thread.join()
task2_thread.join()