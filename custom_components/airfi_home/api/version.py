"""Decode the version numbers the unit reports in its registers."""


def version_tuple(register_value: int) -> tuple[int, int, int]:
    """Convert a Modbus register value to a semantic version tuple.

    Airfi encodes versions as up to 3-digit integers where each digit
    maps to a version component: ``270`` → ``(2, 7, 0)``.  Values with
    fewer than 3 digits are zero-padded on the right (``15`` → ``(1, 5, 0)``).
    Only the first 3 digits are used; values ≥ 1000 are truncated.

    A two-digit part cannot be told apart from a higher version. According to the unit's firmware, not yet seen on a
    unit, the value is major * 100 + minor * 10 + patch: 4.3.10 would arrive as ``440`` and read ``(4, 4, 0)``, and an
    update from it to 4.4.0 would go unnoticed.
    """
    digits = str(max(0, register_value))[:3]
    parts = [int(d) for d in digits]
    while len(parts) < 3:
        parts.append(0)
    return parts[0], parts[1], parts[2]


def version_string(register_value: int) -> str:
    """Convert a Modbus register value to a version string.

    Example: 270 -> "2.7.0"
    """
    major, minor, patch = version_tuple(register_value)
    return f"{major}.{minor}.{patch}"
