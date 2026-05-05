from datetime import datetime


DEFAULT_DEVICE_ID = "device-001"
DEFAULT_FIRMWARE_VERSION = "1.0.0"
DEFAULT_CAPABILITIES = ["telemetry", "alerts"]


def build_handshake_message(device_id, firmware_version, capabilities):
    if not device_id:
        raise ValueError("Handshake deviceId cannot be empty.")
    if capabilities is None or not isinstance(capabilities, list):
        raise ValueError("Handshake capabilities must be a list.")

    return {
        "type": "handshake",
        "deviceId": device_id,
        "firmwareVersion": firmware_version,
        "capabilities": list(capabilities),
    }


DEFAULT_COMMANDS = [
    {
        "name": "Handshake",
        "payload": build_handshake_message(
            DEFAULT_DEVICE_ID,
            DEFAULT_FIRMWARE_VERSION,
            DEFAULT_CAPABILITIES,
        ),
    },
    {
        "name": "Ping",
        "payload": {
            "action": "ping",
            "timestamp": "2026-03-27T12:00:00Z",
        },
    },
    {
        "name": "Login",
        "payload": {
            "action": "login",
            "username": "demo_user",
            "token": "replace-me",
        },
    },
    {
        "name": "Subscribe",
        "payload": {
            "action": "subscribe",
            "channel": "events",
        },
    },
    {
        "name": "Echo",
        "payload": {
            "action": "echo",
            "message": "hello from tkinter client",
        },
    },
    {
        "name": "HTTP POST sample",
        "payload": {
            "method": "POST",
            "path": "/api/commands",
            "headers": {
                "Content-Type": "application/json",
            },
            "body": {
                "action": "status",
            },
            "timeout": 10,
        },
    },
]


class AppLogger:
    def __init__(self, callback) -> None:
        self.callback = callback

    def log(self, message: str) -> None:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.callback(f"[{timestamp}] {message}\n")
