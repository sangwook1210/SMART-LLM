import threading

def put_watch_in_box(robot):
    GoToObject(robot, 'Watch')
    PickupObject(robot, 'Watch')
    GoToObject(robot, 'Box')
    PutObject(robot, 'Watch', 'Box')

def put_watering_can_on_coffee_table(robot):
    GoToObject(robot, 'WateringCan')
    PickupObject(robot, 'WateringCan')
    GoToObject(robot, 'CoffeeTable')
    PutObject(robot, 'WateringCan', 'CoffeeTable')

watch_thread = threading.Thread(target=put_watch_in_box, args=(robots[1],))
watering_can_thread = threading.Thread(target=put_watering_can_on_coffee_table, args=(robots[0],))

watch_thread.start()
watering_can_thread.start()

watch_thread.join()
watering_can_thread.join()