## Allocation

The subtasks must be performed **sequentially**: the book is opened only after the LightSwitch is on.

| Subtask | Required skills | Assignment | Object mass / capacity | Status |
|---|---|---|---|---|
| 1. Turn on the LightSwitch | `GoToObject`, `SwitchOn` | The robot listed as `robot3` has both skills. | LightSwitch: 0.0; robot capacity: 100 | Feasible |
| 2. Open the Book after the LightSwitch is on | `GoToObject`, `OpenObject` | The second robot entry (listed as `robot1`) has both skills. Start after Subtask 1 completes. | Book: 0.5; robot capacity: 100 | Feasible |

No team is needed: each subtask has an individual robot with all its required skills, and the relevant object masses are within the assigned robots’ capacities. Use **two robots**, the minimum needed to execute the dependent subtasks with distinct robots available; Subtask 2 must wait for Subtask 1.

**Plan coverage note:** The supplied code’s action sequence is the source of truth. It also requires `GoToObject('Book')` before opening the book; assign that action to the second robot, which has `GoToObject`. The robot data contains two entries both named `robot1`; the second entry is identified above by its position in the list to avoid ambiguity.