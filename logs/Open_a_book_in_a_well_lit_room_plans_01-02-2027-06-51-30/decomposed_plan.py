# GENERAL TASK DECOMPOSITION

SubTask 1: Turn on the LightSwitch to make the room well lit.  
SubTask 2: Open the Book after the LightSwitch is on.  
SubTask 2 depends on SubTask 1.

# CODE

```python
def open_book_in_well_lit_room():
    GoToObject('LightSwitch')
    SwitchOn('LightSwitch')

    GoToObject('Book')
    OpenObject('Book')

open_book_in_well_lit_room()
```