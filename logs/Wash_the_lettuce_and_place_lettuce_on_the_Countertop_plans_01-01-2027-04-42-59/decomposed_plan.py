The final task is to wash the lettuce and place it on the countertop. Use `CleanObject` at the sink, then put the lettuce on the counter:

```python
GoToObject('Lettuce')
PickupObject('Lettuce')
GoToObject('Sink')
CleanObject('Lettuce')
GoToObject('CounterTop')
PutObject('Lettuce', 'CounterTop')
```