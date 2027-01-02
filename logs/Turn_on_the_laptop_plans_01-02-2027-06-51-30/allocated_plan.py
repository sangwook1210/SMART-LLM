### Task allocation

**Subtask 1: Turn on the Laptop**
- **Required skills:** `GoToObject`, `SwitchOn`
- **Object mass:** Laptop = **2.3**
- **Available robot:** robot3; skills include both required skills, and its mass capacity is **100**, so the mass requirement is satisfied.
- **Assignment:** robot3 performs both actions:
  1. `GoToObject('Laptop')`
  2. `SwitchOn('Laptop')`

There is only one subtask, so it is performed on its own; its actions must occur sequentially (`GoToObject` before `SwitchOn`). The subtask is feasible, and no team is required.