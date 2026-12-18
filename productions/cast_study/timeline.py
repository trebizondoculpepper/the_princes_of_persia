"""Seconds in Video Assist 0012 and frame counts at 24 fps."""

LINES = {
    "shah": (22.25, 210),
    "red": (58.5, 198),
    "blue": (76.125, 156),
    "green": (100.25, 384),
}
REACTIONS = {"red": (134.0, 84), "blue": (148.25, 84), "green": (165.0, 84)}
TRIM = {"shah": 18, "red": 10, "blue": 8, "green": 9}
WIDE_END = TRIM["shah"] + 60  # 2.5 seconds at 24 fps
