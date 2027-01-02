### Allocation

Both robots have the required skills: `GoToObject`, `PickupObject`, and `PutObject`. Each object to be picked up is also within either robot’s mass capacity of 100:

| Subtask | Object mass | Assignment |
|---|---:|---|
| Put the BaseballBat on the Bed | 0.9 | Robot 1 |
| Put the TennisRacket on the Bed | 0.31 | Robot 1 |

Use **one robot**, the minimum required. Although the subtasks involve different objects, the decomposition specifies sequential execution to avoid conflicts over the robot’s hand, so Robot 1 completes the BaseballBat task first and then the TennisRacket task. Robot 2 is not needed. The Bed’s mass is 30, but it is a placement destination, not an object being picked up in either subtask.