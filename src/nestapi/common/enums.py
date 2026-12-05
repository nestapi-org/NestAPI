from __future__ import annotations

from enum import StrEnum


class Scope(StrEnum):
    """Lifetime scope for injectable providers."""

    SINGLETON = "SINGLETON"
    REQUEST = "REQUEST"
    TRANSIENT = "TRANSIENT"


class HttpMethod(StrEnum):
    """Supported HTTP methods for controller route handlers."""

    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"
    OPTIONS = "OPTIONS"
    HEAD = "HEAD"
