"""Update Connection Status: whether an uplink touches the device's connection."""

import asyncio

from .test_power_on import make_app

UPLINK = type("Event", (), {
    "channel": type("Channel", (), {"name": "on_dm_event"})(),
    "message": type("Message", (), {"data": {"position": {"lat": -27.5, "long": 152.3, "alt": 90}}})(),
})()


class FakeApi:
    def __init__(self):
        self.writes = []

    async def update_channel_aggregate(self, channel_name, data, **kwargs):
        self.writes.append(channel_name)

    async def create_message(self, channel_name, data):
        self.writes.append(channel_name)


def handle_uplink(**config):
    app = make_app(**config)
    app.api = FakeApi()
    app.agent_id = 42
    app._connection_config = {"offline_after": 3600}
    pings = []

    async def ping_connection(**kwargs):
        pings.append(kwargs)

    app.ping_connection = ping_connection
    asyncio.run(app.on_message_create(UPLINK))
    return app, pings


def test_an_uplink_marks_the_device_online_by_default():
    # What it has always done, so installs that predate the setting are unchanged.
    _, pings = handle_uplink()
    assert len(pings) == 1


def test_connection_is_left_alone_when_turned_off():
    # On a Doovit that owns its own connection, the tracker still gives the
    # location but never touches doover_connection.
    app, pings = handle_uplink(update_connection_status=False, offline_after_minutes=1500)
    assert pings == []
    assert "doover_connection" not in app.api.writes
    assert app.api.writes.count("location") == 2
