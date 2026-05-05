"""
SCRUM-49 – Handshake feature tests
Covers: utilities.py (build_handshake_message, DEFAULT_COMMANDS constants)
        ws_client.py (WebSocketManager.send_handshake, _on_open auto-handshake)
"""

import json
import pytest
from unittest.mock import MagicMock, patch

from utilities import (
    build_handshake_message,
    DEFAULT_COMMANDS,
    DEFAULT_DEVICE_ID,
    DEFAULT_FIRMWARE_VERSION,
    DEFAULT_CAPABILITIES,
)
from ws_client import WebSocketManager


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_manager():
    """Return a WebSocketManager backed by a no-op mock logger."""
    logger = MagicMock()
    return WebSocketManager(logger)


# ---------------------------------------------------------------------------
# utilities.py – build_handshake_message
# ---------------------------------------------------------------------------

def test_build_handshake_message_valid():
    result = build_handshake_message("dev-42", "2.3.1", ["telemetry"])
    assert result == {
        "type": "handshake",
        "deviceId": "dev-42",
        "firmwareVersion": "2.3.1",
        "capabilities": ["telemetry"],
    }


def test_build_handshake_message_empty_device_id():
    with pytest.raises(ValueError):
        build_handshake_message("", "1.0.0", ["telemetry"])


def test_build_handshake_message_none_device_id():
    with pytest.raises(ValueError):
        build_handshake_message(None, "1.0.0", ["telemetry"])


def test_build_handshake_message_invalid_capabilities_string():
    with pytest.raises(ValueError):
        build_handshake_message("dev-1", "1.0.0", "telemetry")


def test_build_handshake_message_invalid_capabilities_none():
    with pytest.raises(ValueError):
        build_handshake_message("dev-1", "1.0.0", None)


def test_build_handshake_message_empty_capabilities_list():
    result = build_handshake_message("dev-1", "1.0.0", [])
    assert result["type"] == "handshake"
    assert result["capabilities"] == []


def test_build_handshake_message_capabilities_is_copy():
    """Mutating the returned capabilities list must not affect the original."""
    caps = ["telemetry"]
    result = build_handshake_message("dev-1", "1.0.0", caps)
    result["capabilities"].append("extra")
    assert caps == ["telemetry"]


# ---------------------------------------------------------------------------
# utilities.py – DEFAULT_COMMANDS list
# ---------------------------------------------------------------------------

def test_handshake_in_default_commands():
    names = [cmd["name"] for cmd in DEFAULT_COMMANDS]
    assert "Handshake" in names


def test_handshake_default_payload_schema():
    cmd = next(c for c in DEFAULT_COMMANDS if c["name"] == "Handshake")
    payload = cmd["payload"]
    assert payload["type"] == "handshake"
    assert "deviceId" in payload
    assert "firmwareVersion" in payload
    assert isinstance(payload["capabilities"], list)


# ---------------------------------------------------------------------------
# Acceptance-criteria checks (AC-7) – pre-existing commands unchanged
# ---------------------------------------------------------------------------

def test_ac7_subscribe_command_unchanged():
    names = [cmd["name"] for cmd in DEFAULT_COMMANDS]
    assert "Subscribe" in names


def test_ac7_ping_command_unchanged():
    names = [cmd["name"] for cmd in DEFAULT_COMMANDS]
    assert "Ping" in names


# ---------------------------------------------------------------------------
# ws_client.py – send_handshake
# ---------------------------------------------------------------------------

def test_send_handshake_success():
    manager = _make_manager()
    manager.connected = True
    manager.ws_app = MagicMock()

    result = manager.send_handshake(
        DEFAULT_DEVICE_ID, DEFAULT_FIRMWARE_VERSION, list(DEFAULT_CAPABILITIES)
    )

    assert result is True
    manager.ws_app.send.assert_called_once()
    sent_payload = json.loads(manager.ws_app.send.call_args[0][0])
    assert sent_payload == {
        "type": "handshake",
        "deviceId": DEFAULT_DEVICE_ID,
        "firmwareVersion": DEFAULT_FIRMWARE_VERSION,
        "capabilities": list(DEFAULT_CAPABILITIES),
    }


def test_send_handshake_disconnected():
    manager = _make_manager()
    # connected=False and ws_app=None by default

    result = manager.send_handshake(
        DEFAULT_DEVICE_ID, DEFAULT_FIRMWARE_VERSION, list(DEFAULT_CAPABILITIES)
    )

    assert result is False


def test_send_handshake_disconnected_no_exception():
    """send_handshake must never raise when the socket is not connected."""
    manager = _make_manager()
    try:
        manager.send_handshake(
            DEFAULT_DEVICE_ID, DEFAULT_FIRMWARE_VERSION, list(DEFAULT_CAPABILITIES)
        )
    except Exception as exc:
        pytest.fail(f"send_handshake raised unexpectedly when disconnected: {exc}")


def test_send_handshake_sets_done_flag():
    manager = _make_manager()
    manager.connected = True
    manager.ws_app = MagicMock()

    assert manager.handshake_done is False
    manager.send_handshake(
        DEFAULT_DEVICE_ID, DEFAULT_FIRMWARE_VERSION, list(DEFAULT_CAPABILITIES)
    )
    assert manager.handshake_done is True


def test_send_handshake_invalid_device_id_returns_false():
    """Invalid payload must return False, not raise."""
    manager = _make_manager()
    manager.connected = True
    manager.ws_app = MagicMock()

    result = manager.send_handshake("", DEFAULT_FIRMWARE_VERSION, list(DEFAULT_CAPABILITIES))

    assert result is False
    manager.ws_app.send.assert_not_called()


def test_send_handshake_invalid_capabilities_returns_false():
    """Non-list capabilities must return False, not raise."""
    manager = _make_manager()
    manager.connected = True
    manager.ws_app = MagicMock()

    result = manager.send_handshake(DEFAULT_DEVICE_ID, DEFAULT_FIRMWARE_VERSION, "not-a-list")

    assert result is False
    manager.ws_app.send.assert_not_called()


# ---------------------------------------------------------------------------
# ws_client.py – _on_open auto-handshake
# ---------------------------------------------------------------------------

def test_auto_handshake_on_open():
    """_on_open must call send_handshake exactly once."""
    manager = _make_manager()

    with patch.object(manager, "send_handshake", return_value=True) as mock_send:
        manager._on_open(MagicMock())

    mock_send.assert_called_once()


def test_auto_handshake_on_open_uses_auto_payload():
    """_on_open must forward custom auto_handshake_payload values to send_handshake."""
    manager = _make_manager()
    manager.auto_handshake_payload = {
        "deviceId": "custom-dev",
        "firmwareVersion": "9.9.9",
        "capabilities": ["custom-cap"],
    }

    with patch.object(manager, "send_handshake", return_value=True) as mock_send:
        manager._on_open(MagicMock())

    mock_send.assert_called_once_with("custom-dev", "9.9.9", ["custom-cap"])


def test_auto_handshake_on_open_uses_defaults_when_no_payload():
    """_on_open must fall back to DEFAULT_* values when auto_handshake_payload is None."""
    manager = _make_manager()
    manager.auto_handshake_payload = None

    with patch.object(manager, "send_handshake", return_value=True) as mock_send:
        manager._on_open(MagicMock())

    mock_send.assert_called_once_with(
        DEFAULT_DEVICE_ID,
        DEFAULT_FIRMWARE_VERSION,
        list(DEFAULT_CAPABILITIES),
    )


def test_auto_handshake_on_open_sets_connected():
    """_on_open must mark the manager as connected."""
    manager = _make_manager()

    with patch.object(manager, "send_handshake", return_value=True):
        manager._on_open(MagicMock())

    assert manager.connected is True
