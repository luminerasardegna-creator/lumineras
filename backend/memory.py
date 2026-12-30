"""Gives back to the system the memory used to draw pictures. The server has 512 MB in all.

glibc keeps a separate heap for each thread, and a picture drawn in one of them left tens of MB there for good: after some
dozens of covers the server ran out of memory and restarted (30 December 2026)."""
import ctypes

_M_ARENA_MAX = -8     # malloc.h

try:
    _libc = ctypes.CDLL("libc.so.6")
    _trim = _libc.malloc_trim
except (OSError, AttributeError):     # not glibc (macOS, Alpine)
    _libc = _trim = None


def share_heaps(n: int = 2) -> None:
    """At most n heaps for all the threads. To be called before the threads start."""
    if _libc:
        _libc.mallopt(_M_ARENA_MAX, n)


def release() -> None:
    if _trim:
        _trim(0)
