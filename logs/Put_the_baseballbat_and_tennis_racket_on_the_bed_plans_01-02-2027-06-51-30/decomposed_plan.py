# GENERAL TASK DECOMPOSITION

SubTask 1: Put the BaseballBat on the Bed.  
Skills Required: GoToObject, PickupObject, PutObject

SubTask 2: Put the TennisRacket on the Bed.  
Skills Required: GoToObject, PickupObject, PutObject

The subtasks can be performed sequentially to avoid conflicts over the robot’s hand.

# CODE

```python
def put_baseball_bat_on_bed():
    GoToObject('BaseballBat')
    PickupObject('BaseballBat')
    GoToObject('Bed')
    PutObject('BaseballBat', 'Bed')

def put_tennis_racket_on_bed():
    GoToObject('TennisRacket')
    PickupObject('TennisRacket')
    GoToObject('Bed')
    PutObject('TennisRacket', 'Bed')

put_baseball_bat_on_bed()
put_tennis_racket_on_bed()
```