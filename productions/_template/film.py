"""Copy this directory to a new name before creating any media."""

from typing import ClassVar

from automation.production import Production


class Story(Production):
    # Source frames at 30 fps, end exclusive. Order defines the edit.
    cuts: ClassVar[dict[str, tuple[int, int]]] = {"010_speaker": (0, 90)}
    hold = 4


film = Story(__file__)
if __name__ == "__main__":
    film.cli()
