"""Minimal compatibility shim for the removed stdlib `cgi` module.

This provides a small `parse_header` implementation required by
`httpx` on Python 3.14 where the stdlib `cgi` was removed.

It intentionally implements only what's needed by `httpx` (parsing
the Content-Type header into a media type and parameters dict).
"""
from __future__ import annotations

import typing


def parse_header(value: typing.Union[str, bytes, None]) -> tuple[str, dict]:
    """Parse a Content-Type-like header into (main_value, params_dict).

    Examples:
        >>> parse_header('text/plain; charset="utf-8"')
        ('text/plain', {'charset': 'utf-8'})

    This is a lightweight implementation intended to be compatible with
    the usage in `httpx` where only the media type and the `charset`
    parameter are needed.
    """
    if value is None:
        return "", {}

    if isinstance(value, bytes):
        try:
            value = value.decode("latin-1")
        except Exception:
            value = value.decode("utf-8", errors="ignore")

    value = value.strip()
    if not value:
        return "", {}

    parts = [p.strip() for p in value.split(";") if p.strip()]
    main = parts[0].lower()
    params: dict = {}
    for param in parts[1:]:
        if "=" not in param:
            # Some headers may contain extension tokens without =, ignore them.
            continue
        k, v = param.split("=", 1)
        k = k.strip().lower()
        v = v.strip()
        if len(v) >= 2 and ((v[0] == v[-1]) and v[0] in ('"', "'")):
            v = v[1:-1]
        params[k] = v

    return main, params


__all__ = ["parse_header"]
