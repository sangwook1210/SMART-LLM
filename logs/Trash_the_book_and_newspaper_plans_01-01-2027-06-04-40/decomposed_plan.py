```python
def trash_book_and_newspaper():
    # Pick up the book and dispose of it in the garbage can.
    GoToObject('Book')
    PickupObject('Book')
    GoToObject('GarbageCan')
    PutObject('Book', 'GarbageCan')

    # Pick up the newspaper and dispose of it in the garbage can.
    GoToObject('Newspaper')
    PickupObject('Newspaper')
    GoToObject('GarbageCan')
    PutObject('Newspaper', 'GarbageCan')

trash_book_and_newspaper()
```