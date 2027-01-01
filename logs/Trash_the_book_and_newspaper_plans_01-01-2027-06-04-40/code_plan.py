def dispose_book(robot):
    GoToObject(robot, 'Book')
    PickupObject(robot, 'Book')
    GoToObject(robot, 'GarbageCan')
    PutObject(robot, 'Book', 'GarbageCan')


def dispose_newspaper(robot):
    GoToObject(robot, 'Newspaper')
    PickupObject(robot, 'Newspaper')
    GoToObject(robot, 'GarbageCan')
    PutObject(robot, 'Newspaper', 'GarbageCan')


book_thread = threading.Thread(target=dispose_book, args=(robots[1],))
newspaper_thread = threading.Thread(target=dispose_newspaper, args=(robots[3],))

book_thread.start()
newspaper_thread.start()

book_thread.join()
newspaper_thread.join()