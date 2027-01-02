# GENERAL TASK DECOMPOSITION

**SubTask 1: Place the Laptop on the Bed.**  
Skills Required: `GoToObject`, `PickupObject`, `PutObject`

# CODE

```python
def place_laptop_on_bed():
    GoToObject('Laptop')
    PickupObject('Laptop')
    GoToObject('Bed')
    PutObject('Laptop', 'Bed')

place_laptop_on_bed()
```

Both `Laptop` and `Bed` are present in the supplied object list, and each action is in the provided API.