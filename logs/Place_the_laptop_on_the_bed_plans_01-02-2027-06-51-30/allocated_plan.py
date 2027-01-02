## Task allocation

**SubTask 1: Place the Laptop on the Bed**  
Required skills: `GoToObject`, `PickupObject`, `PutObject`  
Sequence: **Sequential** — the robot must reach and pick up the laptop before going to the bed and placing it.

| Action | Assigned robot |
|---|---|
| `GoToObject('Laptop')` | robot1 |
| `PickupObject('Laptop')` | robot1 |
| `GoToObject('Bed')` | robot1 |
| `PutObject('Laptop', 'Bed')` | robot1 |

Robot1 is the best feasible choice and keeps the allocation to the minimum of **one robot**. It has all required skills, and its mass capacity (5) exceeds the laptop’s mass (2.3). Robots 2 and 3 also have the required skills, but their capacities (0.4 and 0.08) are insufficient to pick up the laptop. No team is needed.

The bed’s listed mass is about 30, but this task places the laptop **on** the bed; it does not require picking up or moving the bed. Thus the bed’s mass does not determine feasibility. Both objects are present in the environment list, and the planned actions are covered.