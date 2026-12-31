## Task decomposition

This is one task: **slice the Tomato**.

| Step | Action | Required skill | Object mass |
|---|---|---|---:|
| 1 | Go to the Knife | `GoToObject` | — |
| 2 | Pick up the Knife | `PickupObject` | Knife: **0.18** |
| 3 | Go to the Tomato | `GoToObject` | — |
| 4 | Slice the Tomato | `SliceObject` | Tomato: **0.12** |

These actions must be performed **sequentially**: the robot must reach and pick up the knife before using it to slice the tomato.

## Allocation

All three robots have `GoToObject`, `PickupObject`, and `SliceObject`, and each has mass capacity **100**. A single robot can therefore perform the task; no team is needed. Both the knife and tomato are within that capacity.

To use the minimum number of robots, assign the entire task to **robot1**. Robots 2 and 3 are not needed.