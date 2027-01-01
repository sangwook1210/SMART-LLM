## Task decomposition

There is one subtask: move the Vase onto the Sofa.

| Subtask | Required skills | Object mass relevant to carrying | Dependency |
|---|---|---:|---|
| Go to the Vase, pick it up, go to the Sofa, and put it down | `GoToObject`, `PickupObject`, `PutObject` | Vase: **1.0** | Steps must be performed in sequence |

## Allocation

Both robots have all the required skills, but neither can carry the Vase alone: robot1’s capacity is **0.4** and robot2’s is **0.9**, both below the Vase’s mass of **1.0**. Allocate a **team of robot1 and robot2**; their combined capacity is **1.3**, which is sufficient. This is the smallest feasible team.

The Sofa’s mass (**103.99999237060547**) does not need to be carried or moved for this task, so it is not part of the carrying-capacity check.

## Execution order

Perform the single subtask sequentially: go to the Vase → pick it up → go to the Sofa → put the Vase on the Sofa. No independent subtasks are available to run in parallel.