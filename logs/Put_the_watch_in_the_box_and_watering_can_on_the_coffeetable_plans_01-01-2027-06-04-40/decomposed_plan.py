```python
# Put the watch in the box, then place the watering can on the coffee table.
def put_watch_in_box_and_watering_can_on_coffee_table():
    GoToObject('Watch')
    PickupObject('Watch')
    GoToObject('Box')
    PutObject('Watch', 'Box')

    GoToObject('WateringCan')
    PickupObject('WateringCan')
    GoToObject('CoffeeTable')
    PutObject('WateringCan', 'CoffeeTable')

put_watch_in_box_and_watering_can_on_coffee_table()
```