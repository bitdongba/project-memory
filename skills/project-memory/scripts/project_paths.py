"""Common lexical checks for portable, project-relative CLI paths."""

from pathlib import PurePosixPath, PureWindowsPath


def is_portable_relative_path(value: str) -> bool:
    """Callers must still check filesystem boundaries and file types."""
    try:
        value.encode("utf-8", errors="strict")
    except UnicodeEncodeError:
        return False
    path = PurePosixPath(value)
    return (
        bool(value)
        and value == value.strip()
        and not any(ord(char) < 32 or ord(char) == 127 for char in value)
        and "\\" not in value
        and not value.startswith(("/", "~"))
        and not PureWindowsPath(value).drive
        and value == path.as_posix()
        and bool(path.parts)
        and ".." not in path.parts
    )
