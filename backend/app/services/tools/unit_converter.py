from __future__ import annotations

import re
from typing import Optional

from app.services.tools.types import ToolResult


_UNIT_ALIASES = {
    # length
    "m": "m",
    "meter": "m",
    "meters": "m",
    "cm": "cm",
    "centimeter": "cm",
    "centimeters": "cm",
    "mm": "mm",
    "in": "in",
    "inch": "in",
    "inches": "in",
    "ft": "ft",
    "foot": "ft",
    "feet": "ft",
    # mass
    "kg": "kg",
    "kilogram": "kg",
    "kilograms": "kg",
    "lb": "lb",
    "lbs": "lb",
    "pound": "lb",
    "pounds": "lb",
    # temp
    "c": "c",
    "°c": "c",
    "celsius": "c",
    "f": "f",
    "°f": "f",
    "fahrenheit": "f",
}


def _norm_unit(u: str) -> str:
    return _UNIT_ALIASES.get((u or "").strip().lower(), (u or "").strip().lower())


def _convert_length(value: float, from_u: str, to_u: str) -> Optional[float]:
    # base: meters
    to_m = {"mm": 0.001, "cm": 0.01, "m": 1.0, "in": 0.0254, "ft": 0.3048}
    if from_u not in to_m or to_u not in to_m:
        return None
    meters = value * to_m[from_u]
    return meters / to_m[to_u]


def _convert_mass(value: float, from_u: str, to_u: str) -> Optional[float]:
    # base: kg
    to_kg = {"kg": 1.0, "lb": 0.45359237}
    if from_u not in to_kg or to_u not in to_kg:
        return None
    kg = value * to_kg[from_u]
    return kg / to_kg[to_u]


def _convert_temp(value: float, from_u: str, to_u: str) -> Optional[float]:
    if from_u == to_u:
        return value
    if from_u == "c" and to_u == "f":
        return value * 9.0 / 5.0 + 32.0
    if from_u == "f" and to_u == "c":
        return (value - 32.0) * 5.0 / 9.0
    return None


_CONVERT_RE = re.compile(
    r"(?i)\b(?:convert\s+)?(?P<value>-?\d+(?:\.\d+)?)\s*(?P<from>[a-zA-Z°]+)\s*(?:to|in)\s*(?P<to>[a-zA-Z°]+)\b"
)


def unit_converter_tool(user_text: str) -> Optional[ToolResult]:
    """
    Detect simple unit conversion requests and return the converted value.
    Examples:
      - "convert 10 ft to m"
      - "72 F to C"
      - "2.5 kg to lb"
    """
    m = _CONVERT_RE.search(user_text or "")
    if not m:
        return None

    value = float(m.group("value"))
    from_u = _norm_unit(m.group("from"))
    to_u = _norm_unit(m.group("to"))

    out = _convert_length(value, from_u, to_u)
    if out is None:
        out = _convert_mass(value, from_u, to_u)
    if out is None:
        out = _convert_temp(value, from_u, to_u)
    if out is None:
        return ToolResult(
            tool="unit_converter",
            used=True,
            summary=f"unit_converter: unsupported conversion {value:g} {from_u} -> {to_u}",
            data={"value": value, "from": from_u, "to": to_u, "supported": False},
        )

    # Pretty formatting: keep it readable without too many digits.
    out_str = f"{out:.6g}"
    return ToolResult(
        tool="unit_converter",
        used=True,
        summary=f"unit_converter: {value:g} {from_u} = {out_str} {to_u}",
        data={"value": value, "from": from_u, "to": to_u, "result": out},
    )

