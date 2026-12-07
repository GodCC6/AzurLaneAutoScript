import unittest
from types import SimpleNamespace
from unittest.mock import patch

from module.device.connection import Connection
from module.map.map_grids import SelectedGrids


class Device:
    def __init__(self, serial, status):
        self.serial = serial
        self.status = status


class FakeAdbClient:
    def __init__(self):
        self.connects = []

    def connect(self, serial):
        self.connects.append(serial)
        return f'connected to {serial}'


def connection(states):
    conn = Connection.__new__(Connection)
    conn.config = SimpleNamespace(DEVICE_OVER_HTTP=False)
    conn.serial = '127.0.0.1:5555'
    conn.adb_client = FakeAdbClient()
    conn.release_resource = lambda: None
    conn.list_device = lambda: states.pop(0) if states else SelectedGrids(
        [Device('127.0.0.1:5555', 'device')])
    return conn


class TestAdbWaitOnline(unittest.TestCase):
    """2026-12-01/03: `device offline` was true for ~30s; the retry gave up after 5 quick attempts.
    The recovery is bounded and only ever reconnects the configured target, never the shared server."""

    def test_a_temporarily_offline_tcp_serial_is_reconnected(self):
        conn = connection([
            SelectedGrids([Device('127.0.0.1:5555', 'offline')]),
            SelectedGrids([Device('127.0.0.1:5555', 'device')]),
        ])

        with patch('module.device.connection.time.sleep', lambda seconds: None):
            ok = conn.adb_wait_online(timeout=10, interval=0)

        self.assertTrue(ok)
        self.assertEqual(conn.serial, '127.0.0.1:5555')
        self.assertEqual(conn.adb_client.connects, ['127.0.0.1:5555'])

    def test_the_paired_serial_is_used_when_the_enumeration_moves(self):
        conn = connection([
            SelectedGrids([Device('127.0.0.1:5555', 'offline')]),
            SelectedGrids([Device('127.0.0.1:5555', 'offline'), Device('emulator-5554', 'device')]),
        ])

        with patch('module.device.connection.time.sleep', lambda seconds: None):
            ok = conn.adb_wait_online(timeout=10, interval=0)

        self.assertTrue(ok)
        self.assertEqual(conn.serial, 'emulator-5554')
        self.assertEqual(conn.adb_client.connects, ['127.0.0.1:5555'])

    def test_a_device_that_never_returns_stops_at_the_bound(self):
        conn = connection([SelectedGrids([Device('127.0.0.1:5555', 'offline')]) for _ in range(100)])

        with patch('module.device.connection.time.sleep', lambda seconds: None):
            ok = conn.adb_wait_online(timeout=0, interval=0)

        self.assertFalse(ok)
        self.assertEqual(conn.serial, '127.0.0.1:5555')


if __name__ == '__main__':
    unittest.main()