"""Tests mit einer nachgebauten Station."""
import asyncio
from datetime import timedelta

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.ws980wifi import protocol
from custom_components.ws980wifi.const import DOMAIN

# Echte Antwort der Station vom 04.12.2026
REAL = bytes.fromhex(
    "ffff0b0050040100ed02005b03004904005b05005b063007590828430928430a00740b00000c0000"
    "0e000000001000000000110000002412000000001300001c3a140000bb6015000000001600021700adb5"
)


def patched(changes):
    d = bytearray(REAL)
    for offset, raw in changes.items():
        d[offset : offset + len(raw)] = raw
    d[81] = sum(d[2:81]) & 0xFF
    return bytes(d)


@pytest.fixture(autouse=True)
def _setup(enable_custom_integrations, socket_enabled, monkeypatch):
    monkeypatch.setattr(protocol, "RETRY_DELAY", 0)
    monkeypatch.setattr(protocol, "ATTEMPT_TIMEOUT", 0.3)


class Station:
    def __init__(self):
        self.answers = [REAL]
        self.split = False
        self.count = 0

    async def handle(self, reader, writer):
        await reader.readexactly(8)
        a = self.answers[min(self.count, len(self.answers) - 1)]
        self.count += 1
        if a is None:
            await asyncio.sleep(1)
        elif self.split:
            writer.write(a[:30]); await writer.drain()
            await asyncio.sleep(0.05)
            writer.write(a[30:])
        else:
            writer.write(a)
        writer.close()


@pytest.fixture
async def station():
    s = Station()
    server = await asyncio.start_server(s.handle, "127.0.0.1", 0)
    s.port = server.sockets[0].getsockname()[1]
    yield s
    server.close()


async def setup(hass, station):
    entry = MockConfigEntry(
        domain=DOMAIN, title="WS980WiFi", data={"host": "127.0.0.1", "port": station.port}
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def state(hass, entry, key):
    eid = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_{key}")
    return hass.states.get(eid).state


async def refresh(hass, entry):
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()


def test_parse_real():
    v = protocol.parse(REAL)
    assert v["inside_temperature"] == 23.7 and v["outside_temperature"] == 9.1
    assert v["outside_humidity"] == 89 and v["pressure_relative"] == 1030.7
    assert v["rain_day"] == 0 and v["rain_week"] == 3.6 and v["rain_total"] == 4796.8
    assert v["light"] == 0 and v["uv_index"] == 0
    assert None not in v.values()


def test_parse_negative_and_missing():
    v = protocol.parse(patched({10: b"\xff\xff", 13: b"\xff\xce", 7: b"\x7f\xff", 24: b"\xff", 35: b"\xff\xff"}))
    assert v["outside_temperature"] == -0.1 and v["dew_point"] == -5.0
    assert v["inside_temperature"] is None and v["outside_humidity"] is None and v["wind_speed"] is None


def test_parse_rejects_bad():
    bad = bytearray(REAL); bad[49] = 0x50
    for d in (bytes(bad), REAL[:50], b"\x00" * 82):
        with pytest.raises(protocol.WS980Error):
            protocol.parse(d)


async def test_setup_all_sensors_zero_is_zero(hass, station):
    station.split = True
    entry = await setup(hass, station)
    assert entry.state is ConfigEntryState.LOADED
    assert len(hass.states.async_all("sensor")) == 21
    for s in hass.states.async_all("sensor"):
        assert s.state not in ("unknown", "unavailable"), s.entity_id
    assert float(state(hass, entry, "rain_day")) == 0
    assert float(state(hass, entry, "light")) == 0
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_bad_checksum_retried_then_unavailable_then_back(hass, station):
    entry = await setup(hass, station)
    bad = bytearray(REAL); bad[49] = 0x50
    station.count = 0; station.answers = [bytes(bad), REAL]
    await refresh(hass, entry)
    assert float(state(hass, entry, "rain_day")) == 0
    station.count = 0; station.answers = [bytes(bad)]
    await refresh(hass, entry)
    assert station.count == 3
    assert state(hass, entry, "rain_day") == "unavailable"
    station.answers = [patched({46: b"\x00\x00\x00\x24"})]
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=70))
    await asyncio.sleep(0.2); await hass.async_block_till_done()
    assert float(state(hass, entry, "rain_day")) == 3.6


async def test_silent_station_does_not_block(hass, station):
    entry = await setup(hass, station)
    station.answers = [None]
    task = asyncio.create_task(entry.runtime_data.async_refresh())
    longest, last = 0, asyncio.get_running_loop().time()
    while not task.done():
        await asyncio.sleep(0.01)
        now = asyncio.get_running_loop().time(); longest = max(longest, now - last); last = now
    assert longest < 0.1
    assert state(hass, entry, "rain_day") == "unavailable"
    await hass.config_entries.async_unload(entry.entry_id)
    await asyncio.sleep(1.1)  # nachgebaute Station auslaufen lassen


async def test_flow(hass, station):
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert r["type"] == "form"
    station.answers = [b"x" * 82]
    data = {"host": "127.0.0.1", "port": station.port}
    r = await hass.config_entries.flow.async_configure(r["flow_id"], data)
    assert r["errors"] == {"base": "cannot_connect"}
    station.answers = [REAL]
    r = await hass.config_entries.flow.async_configure(r["flow_id"], data)
    assert r["type"] == "create_entry"
    await hass.async_block_till_done()
    r2 = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    r2 = await hass.config_entries.flow.async_configure(r2["flow_id"], data)
    assert r2["reason"] == "already_configured"
    r3 = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "reconfigure", "entry_id": r["result"].entry_id}
    )
    r3 = await hass.config_entries.flow.async_configure(r3["flow_id"], data)
    assert r3["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
