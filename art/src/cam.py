"""One camera for the room. Calibrated from the desk: front feet on row 476,
front top edge on row 330 (75 cm), vanishing point = window horizon."""
import math
import room

F = 500.0                                   # focal length in px
DESK_H = 75.0
Z_DESK = F * DESK_H / (476 - 330)           # depth of the desk front (cm)
EYE = (476 - room.VP[1]) * Z_DESK / F       # eye height (cm)


def P(X, Y, Z):
    """World (cm: X right, Y up from the floor, Z away from the eye) -> screen."""
    return room.VP[0] + F * X / Z, room.VP[1] + F * (EYE - Y) / Z


def norm(v):
    l = math.sqrt(sum(a * a for a in v))
    return tuple(a / l for a in v)


# lights (directions point TOWARD the light)
LAMP_W = ((178 - room.VP[0]) * 285 / F, EYE - (258 - room.VP[1]) * 285 / F, 285.0)
MOON_DIR = norm((0.05, 0.98, 0.15))   # high moon, slightly to the right
