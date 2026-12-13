"""Literal selection over a finite immutable profile snapshot; no filesystem I/O."""
from dataclasses import dataclass


def _path(value):
    if (type(value) is not str or not value.startswith('/')
            or '\x00' in value or any(part in ('', '.', '..') for part in value[1:].split('/'))):
        raise ValueError('expected canonical absolute POSIX path token')
    return value


@dataclass(frozen=True)
class Profile:
    path: str
    mtime: int
    readable: bool = True


def _admit(snapshot):
    if type(snapshot) is not tuple:
        raise ValueError('expected immutable snapshot tuple')
    admitted = {}
    for entry in snapshot:
        if type(entry) is not Profile:
            raise ValueError('invalid profile')
        _path(entry.path)
        if type(entry.mtime) is not int or type(entry.readable) is not bool:
            raise ValueError('invalid profile metadata')
        if entry.path in admitted:
            raise ValueError('duplicate profile identity')
        admitted[entry.path] = entry
    return admitted


def select_explicit(path, snapshot):
    """Return only the requested readable path, or refuse without fallback."""
    _path(path)
    entry = _admit(snapshot).get(path)
    if entry is None:
        raise FileNotFoundError(path)
    if not entry.readable:
        raise PermissionError(path)
    return entry.path


def select_automatic(snapshot):
    """Separate illustrative newest-readable policy, with lexical tie-break."""
    candidates = [entry for entry in _admit(snapshot).values() if entry.readable]
    if not candidates:
        raise FileNotFoundError('no readable profile')
    return min(candidates, key=lambda entry: (-entry.mtime, entry.path)).path
