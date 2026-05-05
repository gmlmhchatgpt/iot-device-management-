from datetime import datetime
import re


DEFAULT_COMMANDS = [
    {
        "name": "Handshake",
        "payload": {
            "action": "handshake",
            "deviceId": "device-001",
            "firmwareVersion": "1.0.0",
            "capabilities": ["telemetry", "commands", "firmware_update"],
        },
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


class HandshakeValidator:
    """Validates handshake messages according to specification."""
    
    REQUIRED_FIELDS = {"action", "deviceId", "firmwareVersion", "capabilities"}
    DEVICE_ID_PATTERN = re.compile(r"^[a-zA-Z0-9\-_.]+$")
    VERSION_PATTERN = re.compile(r"^\d+\.\d+\.\d+$")
    
    @staticmethod
    def validate(payload: dict) -> tuple[bool, str]:
        """
        Validate a handshake message payload.
        
        Returns:
            Tuple of (is_valid: bool, error_message: str)
        """
        if not isinstance(payload, dict):
            return False, "Payload must be a dictionary"
        
        # Check required fields
        missing_fields = HandshakeValidator.REQUIRED_FIELDS - set(payload.keys())
        if missing_fields:
            return False, f"Missing required fields: {', '.join(missing_fields)}"
        
        # Validate action field
        if payload.get("action") != "handshake":
            return False, f"Invalid action: expected 'handshake', got '{payload.get('action')}'"
        
        # Validate deviceId
        device_id = payload.get("deviceId")
        if not isinstance(device_id, str) or not device_id:
            return False, "deviceId must be a non-empty string"
        if not HandshakeValidator.DEVICE_ID_PATTERN.match(device_id):
            return False, "deviceId must contain only alphanumeric characters, hyphens, underscores, and dots"
        
        # Validate firmwareVersion
        firmware_version = payload.get("firmwareVersion")
        if not isinstance(firmware_version, str) or not firmware_version:
            return False, "firmwareVersion must be a non-empty string"
        if not HandshakeValidator.VERSION_PATTERN.match(firmware_version):
            return False, "firmwareVersion must follow semantic versioning (e.g., 1.0.0)"
        
        # Validate capabilities
        capabilities = payload.get("capabilities")
        if not isinstance(capabilities, list):
            return False, "capabilities must be a list"
        if not capabilities:
            return False, "capabilities list must not be empty"
        if not all(isinstance(cap, str) for cap in capabilities):
            return False, "All capability entries must be strings"
        
        return True, ""


class HandshakeHandler:
    """Handles handshake message creation, validation, and send/receive."""
    
    def __init__(self, logger):
        self.logger = logger
        self.validator = HandshakeValidator()
        self.last_handshake_sent = None
        self.last_handshake_response = None
    
    def create_handshake_message(
        self,
        device_id: str,
        firmware_version: str,
        capabilities: list = None,
    ) -> dict:
        """
        Create a handshake message with the given parameters.
        
        Args:
            device_id: Device identifier
            firmware_version: Firmware version in semantic format (e.g., 1.0.0)
            capabilities: List of device capabilities (default: ["telemetry", "commands"])
        
        Returns:
            Handshake payload dictionary
        """
        if capabilities is None:
            capabilities = ["telemetry", "commands"]
        
        handshake_msg = {
            "action": "handshake",
            "deviceId": device_id,
            "firmwareVersion": firmware_version,
            "capabilities": capabilities,
        }
        
        # Validate before returning
        is_valid, error_msg = self.validator.validate(handshake_msg)
        if not is_valid:
            self.logger.log(f"Handshake validation failed: {error_msg}")
            return None
        
        self.last_handshake_sent = handshake_msg
        return handshake_msg
    
    def handle_handshake_response(self, response: dict) -> None:
        """
        Handle a handshake response from the server.
        
        Args:
            response: Server response dictionary
        """
        if not isinstance(response, dict):
            self.logger.log(f"Invalid handshake response format: expected dict, got {type(response)}")
            return
        
        status = response.get("status", "unknown")
        message = response.get("message", "")
        server_id = response.get("serverId", "unknown")
        
        self.last_handshake_response = response
        
        if status == "accepted":
            self.logger.log(f"Handshake accepted by server {server_id}. {message}")
        elif status == "rejected":
            self.logger.log(f"Handshake rejected by server. Reason: {message}")
        else:
            self.logger.log(f"Handshake response received: status={status}, message={message}")


class AppLogger:
    def __init__(self, callback) -> None:
        self.callback = callback

    def log(self, message: str) -> None:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.callback(f"[{timestamp}] {message}\n")


# Handshake configuration defaults
HANDSHAKE_CONFIG = {
    "enabled": True,
    "auto_trigger_on_connect": True,
    "device_id": "device-001",
    "firmware_version": "1.0.0",
    "capabilities": ["telemetry", "commands", "firmware_update"],
}
