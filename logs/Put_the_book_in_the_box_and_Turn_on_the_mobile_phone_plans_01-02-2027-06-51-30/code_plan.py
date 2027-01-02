import threading

def put_book_in_box(robot):
    GoToObject(robot, 'Book')
    PickupObject(robot, 'Book')
    GoToObject(robot, 'Box')
    PutObject(robot, 'Book', 'Box')

def turn_on_cellphone(robot):
    GoToObject(robot, 'CellPhone')
    PickupObject(robot, 'CellPhone')
    SwitchOn(robot, 'CellPhone')

task1_thread = threading.Thread(target=put_book_in_box, args=(robots[0],))
task2_thread = threading.Thread(target=turn_on_cellphone, args=(robots[1],))

task1_thread.start()
task2_thread.start()

task1_thread.join()
task2_thread.join()