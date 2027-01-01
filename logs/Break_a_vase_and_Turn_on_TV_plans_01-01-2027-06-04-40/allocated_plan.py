## Task decomposition

| Subtask | Required skills | Object mass |
|---|---|---:|
| Break the vase | `GoToObject`, `BreakObject` | Vase: 1.0 |
| Turn on the television | `GoToObject`, `SwitchOn` | Television: 9.83 |

The subtasks are independent, so they **can be performed in parallel**.

## Allocation

All three robots have both required skills and a mass capacity of 100, so no teams are needed. The objects’ listed masses are within an individual robot’s capacity; moreover, neither action requires picking up the object.

- **Robot 1:** Go to the Vase and break it.
- **Robot 2:** Go to the Television and switch it on.
- **Robot 3:** Not needed.

This uses the minimum of **two robots** to carry out the independent subtasks in parallel.