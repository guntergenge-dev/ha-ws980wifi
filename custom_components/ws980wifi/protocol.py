"""Abfrage der WS980WiFi ueber TCP, ohne Abhaengigkeit von Home Assistant."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass

REQUEST = bytes.fromhex("FFFF0B0006040419")
RESPONSE_HEADER = bytes.fromhex("FFFF0B005004")
RESPONSE_LENGTH = 82

ATTEMPTS = 3
ATTEMPT_TIMEOUT = 5
RETRY_DELAY = 1


class WS980Error(Exception):
    """Die Station ist nicht erreichbar oder liefert ungueltige Daten."""


@dataclass(frozen=True)
class Field:
    """Lage eines Messwerts in der Antwort."""

    offset: int
    length: int
    divisor: int = 1
    signed: bool = False
    # Rohwerte, mit denen die Station "kein Messwert" meldet. 0 gehoert nie dazu.
    missing: frozenset[int] = frozenset()


_TEMP = {"length": 2, "divisor": 10, "signed": True, "missing": frozenset({0x7FFF})}
_WORD = {"length": 2, "divisor": 10, "missing": frozenset({0x7FFF, 0xFFFF})}
_WIND = {"length": 2, "divisor": 10, "missing": frozenset({0x0FFF, 0x7FFF, 0xFFFF})}
_LONG = {"length": 4, "divisor": 10, "missing": frozenset({0x00FFFFFF, 0xFFFFFFFF})}
_BYTE = {"length": 1, "missing": frozenset({0xFF})}

FIELDS: dict[str, Field] = {
    "inside_temperature": Field(7, **_TEMP),
    "outside_temperature": Field(10, **_TEMP),
    "dew_point": Field(13, **_TEMP),
    "wind_chill": Field(16, **_TEMP),
    "heat_index": Field(19, **_TEMP),
    "inside_humidity": Field(22, **_BYTE),
    "outside_humidity": Field(24, **_BYTE),
    "pressure_absolute": Field(26, **_WORD),
    "pressure_relative": Field(29, **_WORD),
    "wind_direction": Field(32, 2, missing=frozenset({0x0FFF, 0x7FFF, 0xFFFF})),
    "wind_speed": Field(35, **_WIND),
    "wind_gust": Field(38, **_WIND),
    "rain_rate": Field(41, **_LONG),
    "rain_day": Field(46, **_LONG),
    "rain_week": Field(51, **_LONG),
    "rain_month": Field(56, **_LONG),
    "rain_year": Field(61, **_LONG),
    "rain_total": Field(66, **_LONG),
    "light": Field(71, **_LONG),
    "uv_radiation": Field(76, 2, 10, missing=frozenset({0xFFFF})),
    "uv_index": Field(79, **_BYTE),
}


def parse(data: bytes) -> dict[str, float | int | None]:
    """Antwort pruefen und in Messwerte umrechnen."""
    if len(data) != RESPONSE_LENGTH:
        raise WS980Error(f"Antwort hat {len(data)} statt {RESPONSE_LENGTH} Byte")
    if not data.startswith(RESPONSE_HEADER):
        raise WS980Error(f"Unerwarteter Anfang der Antwort: {data[:6].hex()}")
    if sum(data[2:81]) & 0xFF != data[81]:
        raise WS980Error("Pruefsumme stimmt nicht")

    values: dict[str, float | int | None] = {}
    for key, field in FIELDS.items():
        raw_bytes = data[field.offset : field.offset + field.length]
        if int.from_bytes(raw_bytes, "big") in field.missing:
            values[key] = None
            continue
        raw = int.from_bytes(raw_bytes, "big", signed=field.signed)
        values[key] = raw if field.divisor == 1 else raw / field.divisor
    return values


async def _fetch_once(host: str, port: int) -> bytes:
    reader, writer = await asyncio.open_connection(host, port)
    try:
        writer.write(REQUEST)
        await writer.drain()
        return await reader.readexactly(RESPONSE_LENGTH)
    finally:
        writer.close()


async def fetch(host: str, port: int) -> dict[str, float | int | None]:
    """Aktuelle Werte lesen, bei Fehlern mit kurzer Pause wiederholen."""
    error: Exception | None = None
    for attempt in range(ATTEMPTS):
        if attempt:
            await asyncio.sleep(RETRY_DELAY)
        try:
            async with asyncio.timeout(ATTEMPT_TIMEOUT):
                data = await _fetch_once(host, port)
            return parse(data)
        except (OSError, EOFError, WS980Error) as err:  # TimeoutError ist ein OSError
            error = err
    raise WS980Error(
        f"Keine gueltigen Daten von {host}:{port}: {str(error) or type(error).__name__}"
    ) from error
