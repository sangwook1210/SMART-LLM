```python
def break_vase_and_turn_on_tv():
    # Break a vase
    GoToObject('Vase')
    BreakObject('Vase')

    # Turn on the TV
    GoToObject('Television')
    SwitchOn('Television')

break_vase_and_turn_on_tv()
```