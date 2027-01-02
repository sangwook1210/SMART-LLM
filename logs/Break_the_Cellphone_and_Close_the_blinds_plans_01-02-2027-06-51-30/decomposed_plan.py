# GENERAL TASK DECOMPOSITION
# Independent subtasks:
# SubTask 1: Break the CellPhone. (Skills Required: GoToObject, BreakObject)
# SubTask 2: Close the Blinds. (Skills Required: GoToObject, CloseObject)
# The subtasks are independent and may be executed in parallel.

# CODE
def break_cellphone():
    GoToObject('CellPhone')
    BreakObject('CellPhone')

def close_blinds():
    GoToObject('Blinds')
    CloseObject('Blinds')

# Verify: CellPhone and Blinds are in the supplied object list, and
# BreakObject, GoToObject, and CloseObject are in the action/API list.