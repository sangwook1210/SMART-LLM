## Task allocation

The two subtasks are independent, so they can run **in parallel**. One robot cannot execute both simultaneously; use two robots to honor the parallel plan. No robot teams are needed.

| Subtask | Required skills | Allocation and action responsibility | Mass check |
|---|---|---|---|
| Put the Book in the Box | `GoToObject`, `PickupObject`, `PutObject` | **robot1** performs the full sequence: go to Book → pick up Book → go to Box → put Book in Box. | Book: 0.5; Box: 0.3. Both are within robot1’s capacity of 100. |
| Turn on the CellPhone | `GoToObject`, `PickupObject`, `SwitchOn` | **robot2** performs the full sequence: go to CellPhone → pick it up → switch it on. | CellPhone: 0.16, within robot2’s capacity of 100. |

Both robots have every skill required for their assigned subtask. The specified objects are present in the environment list. Start both subtasks at the same time; no ordering dependency exists between them.