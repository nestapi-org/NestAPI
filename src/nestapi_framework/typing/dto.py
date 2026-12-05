from __future__ import annotations

from pydantic import BaseModel, ConfigDict


def to_camel(field_name: str) -> str:
    """Convert a `snake_case` field name into `camelCase` for JSON serialization."""
    parts = field_name.split("_")
    return parts[0] + "".join(word.capitalize() for word in parts[1:] if word)


class BaseDTO(BaseModel):
    """Strict Pydantic v2 DTO with camelCase JSON aliasing and no extra fields."""

    model_config = ConfigDict(
        strict=True,
        extra="forbid",
        from_attributes=True,
        populate_by_name=True,
        str_strip_whitespace=True,
        alias_generator=to_camel,
    )


class ImmutableDTO(BaseDTO):
    """Frozen, immutable strict DTO for value objects and read models."""

    model_config = ConfigDict(
        frozen=True,
        strict=True,
        extra="forbid",
        from_attributes=True,
        populate_by_name=True,
        str_strip_whitespace=True,
        alias_generator=to_camel,
    )
