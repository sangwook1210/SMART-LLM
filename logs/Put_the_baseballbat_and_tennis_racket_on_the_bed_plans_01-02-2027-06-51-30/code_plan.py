def put_baseball_bat_on_bed(robot):
    GoToObject(robot, 'BaseballBat')
    PickupObject(robot, 'BaseballBat')
    GoToObject(robot, 'Bed')
    PutObject(robot, 'BaseballBat', 'Bed')


def put_tennis_racket_on_bed(robot):
    GoToObject(robot, 'TennisRacket')
    PickupObject(robot, 'TennisRacket')
    GoToObject(robot, 'Bed')
    PutObject(robot, 'TennisRacket', 'Bed')


robot = robots[0]
put_baseball_bat_on_bed(robot)
put_tennis_racket_on_bed(robot)