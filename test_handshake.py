#!/usr/bin/env python3
"""
Test suite for handshake message functionality (SCRUM-50)
Tests validation, creation, and response handling
"""

import json
from utilities import HandshakeValidator, HandshakeHandler, AppLogger


class MockLogger:
    """Mock logger for testing"""
    def __init__(self):
        self.messages = []
    
    def log(self, message: str) -> None:
        self.messages.append(message)
        print(f"[LOG] {message}")


def test_handshake_validator():
    """Test HandshakeValidator with various payloads"""
    print("\n" + "="*60)
    print("TEST: HandshakeValidator")
    print("="*60)
    
    validator = HandshakeValidator()
    
    # Test valid handshake
    valid_payload = {
        "action": "handshake",
        "deviceId": "device-001",
        "firmwareVersion": "1.0.0",
        "capabilities": ["telemetry", "commands"]
    }
    is_valid, error = validator.validate(valid_payload)
    print(f"✓ Valid handshake: {is_valid}")
    assert is_valid, f"Valid payload should pass: {error}"
    
    # Test missing action
    invalid_payload_1 = valid_payload.copy()
    del invalid_payload_1["action"]
    is_valid, error = validator.validate(invalid_payload_1)
    print(f"✓ Missing action: {not is_valid} (error: {error})")
    assert not is_valid, "Missing action should fail"
    
    # Test wrong action
    invalid_payload_2 = valid_payload.copy()
    invalid_payload_2["action"] = "ping"
    is_valid, error = validator.validate(invalid_payload_2)
    print(f"✓ Wrong action: {not is_valid} (error: {error})")
    assert not is_valid, "Wrong action should fail"
    
    # Test invalid deviceId
    invalid_payload_3 = valid_payload.copy()
    invalid_payload_3["deviceId"] = "device@invalid#"
    is_valid, error = validator.validate(invalid_payload_3)
    print(f"✓ Invalid deviceId: {not is_valid} (error: {error})")
    assert not is_valid, "Invalid deviceId should fail"
    
    # Test invalid version
    invalid_payload_4 = valid_payload.copy()
    invalid_payload_4["firmwareVersion"] = "1.0"
    is_valid, error = validator.validate(invalid_payload_4)
    print(f"✓ Invalid version format: {not is_valid} (error: {error})")
    assert not is_valid, "Invalid version should fail"
    
    # Test empty capabilities
    invalid_payload_5 = valid_payload.copy()
    invalid_payload_5["capabilities"] = []
    is_valid, error = validator.validate(invalid_payload_5)
    print(f"✓ Empty capabilities: {not is_valid} (error: {error})")
    assert not is_valid, "Empty capabilities should fail"
    
    # Test non-string capabilities
    invalid_payload_6 = valid_payload.copy()
    invalid_payload_6["capabilities"] = ["telemetry", 123]
    is_valid, error = validator.validate(invalid_payload_6)
    print(f"✓ Non-string capability: {not is_valid} (error: {error})")
    assert not is_valid, "Non-string capability should fail"
    
    print("\n✓ HandshakeValidator tests passed!")


def test_handshake_handler():
    """Test HandshakeHandler message creation and response handling"""
    print("\n" + "="*60)
    print("TEST: HandshakeHandler")
    print("="*60)
    
    logger = MockLogger()
    handler = HandshakeHandler(logger)
    
    # Test message creation
    msg = handler.create_handshake_message(
        device_id="device-123",
        firmware_version="2.1.0",
        capabilities=["telemetry", "commands", "ota"]
    )
    print(f"✓ Created handshake message: {json.dumps(msg, indent=2)}")
    assert msg is not None
    assert msg["deviceId"] == "device-123"
    assert msg["firmwareVersion"] == "2.1.0"
    assert len(msg["capabilities"]) == 3
    
    # Test default capabilities
    msg2 = handler.create_handshake_message(
        device_id="device-456",
        firmware_version="1.0.0"
    )
    print(f"✓ Created handshake with defaults: capabilities={msg2['capabilities']}")
    assert msg2["capabilities"] == ["telemetry", "commands"]
    
    # Test invalid input handling
    msg3 = handler.create_handshake_message(
        device_id="invalid@device",
        firmware_version="1.0"
    )
    print(f"✓ Rejected invalid message: {msg3 is None}")
    assert msg3 is None
    
    # Test response handling
    print("\nTesting handshake responses:")
    
    response_accepted = {
        "action": "handshake_response",
        "status": "accepted",
        "serverId": "server-001",
        "message": "Device registered"
    }
    handler.handle_handshake_response(response_accepted)
    print(f"✓ Processed accepted response")
    assert handler.last_handshake_response["status"] == "accepted"
    
    response_rejected = {
        "action": "handshake_response",
        "status": "rejected",
        "message": "Unsupported firmware version"
    }
    handler.handle_handshake_response(response_rejected)
    print(f"✓ Processed rejected response")
    assert handler.last_handshake_response["status"] == "rejected"
    
    print("\n✓ HandshakeHandler tests passed!")


def test_default_commands():
    """Test handshake in DEFAULT_COMMANDS"""
    print("\n" + "="*60)
    print("TEST: DEFAULT_COMMANDS")
    print("="*60)
    
    from utilities import DEFAULT_COMMANDS
    
    # Find handshake command
    handshake_cmd = None
    for cmd in DEFAULT_COMMANDS:
        if cmd["name"] == "Handshake":
            handshake_cmd = cmd
            break
    
    assert handshake_cmd is not None, "Handshake command not in DEFAULT_COMMANDS"
    print(f"✓ Handshake command found in DEFAULT_COMMANDS at index 0")
    print(f"  Payload: {json.dumps(handshake_cmd['payload'], indent=4)}")
    
    payload = handshake_cmd["payload"]
    assert payload["action"] == "handshake"
    assert "deviceId" in payload
    assert "firmwareVersion" in payload
    assert "capabilities" in payload
    
    print("\n✓ DEFAULT_COMMANDS test passed!")


def test_handshake_config():
    """Test HANDSHAKE_CONFIG constant"""
    print("\n" + "="*60)
    print("TEST: HANDSHAKE_CONFIG")
    print("="*60)
    
    from utilities import HANDSHAKE_CONFIG
    
    print(f"✓ HANDSHAKE_CONFIG: {json.dumps(HANDSHAKE_CONFIG, indent=2)}")
    
    assert HANDSHAKE_CONFIG["enabled"] is True
    assert HANDSHAKE_CONFIG["auto_trigger_on_connect"] is True
    assert HANDSHAKE_CONFIG["device_id"] == "device-001"
    assert HANDSHAKE_CONFIG["firmware_version"] == "1.0.0"
    assert isinstance(HANDSHAKE_CONFIG["capabilities"], list)
    
    print("\n✓ HANDSHAKE_CONFIG test passed!")


def run_all_tests():
    """Run all tests"""
    print("\n" + "="*60)
    print("SCRUM-50: Handshake Message Implementation Tests")
    print("="*60)
    
    try:
        test_handshake_validator()
        test_handshake_handler()
        test_default_commands()
        test_handshake_config()
        
        print("\n" + "="*60)
        print("✓ ALL TESTS PASSED!")
        print("="*60)
        return True
    except AssertionError as e:
        print(f"\n✗ TEST FAILED: {e}")
        return False
    except Exception as e:
        print(f"\n✗ UNEXPECTED ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
