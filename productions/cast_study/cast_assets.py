"""Pinned local actor builds. A version argument selects a uniform rebuild."""


def assets(version=None):
    return {
        name: f"cast_study/{slot}_{name}/{version or selected}/{name}"
        for slot, name, selected in [
            ("010", "shah", "v002"),
            ("020", "red", "v002"),
            ("030", "blue", "v002"),
            ("040", "green", "v001"),
        ]
    }
