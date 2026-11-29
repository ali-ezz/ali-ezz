"""Draw one frame of the room into core.buf."""
import core
import room


def build():
    room.wall()
    room.ceiling()
    room.sky()
    room.pyramids()
    room.city()
    room.glass_reflections()
    room.window_frame()
    room.floor()
    room.baseboard()
    room.rug()
    room.FLOOR_SNAP = core.buf.copy()          # day: bare floor, for the sun patch
    room.sill()
    room.curtain()
    import objects
    objects.draw_all()

