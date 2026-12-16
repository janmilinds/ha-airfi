"""Which Modbus registers each Airfi register map version provides."""

type MapVersion = tuple[int, int, int]

REGISTER_LENGTHS_BY_MAP_VERSION: tuple[tuple[MapVersion, tuple[int, int]], ...] = (
    ((3, 4, 0), (50, 68)),
    ((2, 9, 0), (47, 65)),
    ((2, 8, 0), (44, 63)),
    ((2, 7, 0), (42, 59)),
    ((2, 5, 0), (40, 58)),
    ((2, 3, 0), (40, 55)),
    ((2, 1, 0), (40, 51)),
    ((2, 0, 0), (40, 34)),
)


INPUT_REGISTERS_FILLED_FROM_MAP: dict[int, MapVersion] = {
    11: (2, 4, 0),
    12: (2, 4, 0),
    21: (3, 0, 0),
    22: (3, 0, 0),
}
"""Input registers older maps have but leave at 0, with the first map that fills them."""


def register_lengths(map_version: MapVersion) -> tuple[int, int]:
    """Return the input and holding register counts of a unit on this register map.

    A version between two known maps gets the lengths of the nearest lower one: reading a
    register the unit lacks fails the whole read, so the lengths are never guessed upwards.
    A version below the oldest known map gets the oldest map's lengths.
    """
    for min_version, lengths in REGISTER_LENGTHS_BY_MAP_VERSION:
        if map_version >= min_version:
            return lengths
    return REGISTER_LENGTHS_BY_MAP_VERSION[-1][1]


__all__ = ["INPUT_REGISTERS_FILLED_FROM_MAP", "REGISTER_LENGTHS_BY_MAP_VERSION", "MapVersion", "register_lengths"]
