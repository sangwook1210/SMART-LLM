## Task allocation

The subtasks are independent and should be executed **in parallel**. The minimum number of robots needed is **two**, since no single robot has both `BreakObject` and `CloseObject`.

| Subtask | Required skills | Allocation | Object mass | Feasibility |
|---|---|---|---:|---|
| 1. Break the CellPhone | `GoToObject`, `BreakObject` | **Robot 2** performs both actions | 0.16 | Feasible: Robot 2 has both skills; its mass capacity is 100. |
| 2. Close the Blinds | `GoToObject`, `CloseObject` | **Robot 1** performs both actions | 0.0 | Feasible: Robot 1 has both skills; its listed mass capacity is 100. |

Robot 3 is not needed. No lifting or pickup action is specified, so object mass is not a limiting factor for these subtasks. The supplied data lists Robot 1’s and Robot 3’s capacity as `mass: 100`, while Robot 2’s is listed as `mass_capacity: 100`; each is treated as a capacity of 100 for this allocation.