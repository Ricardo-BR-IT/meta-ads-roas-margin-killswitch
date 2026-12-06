import pytest
import json
import hmac
import hashlib
from decimal import Decimal
from handler import execute_action, handle_webhook

@pytest.fixture
def base_payload():
    return {
        "ad_account_id": "act_123456789",
        "min_net_margin_percentage": 0.2,
        "cogs_per_unit": 45.5,
        "avg_shipping_cost": 12.0,
        "webhook_secret": "secret123"
    }

def test_sync_cogs_action(base_payload):
    """Test sync_cogs_and_shipping_data action invariants."""
    result = execute_action("sync_cogs_and_shipping_data", base_payload, {})
    assert result["status"] == "synced"
    assert result["account"] == "act_123456789"
    assert "timestamp" in result

def test_monitor_realtime_net_margin_logic(base_payload):
    """Test margin calculation logic with B2B edge cases."""
    # Revenue 100, Spend 30, COGS 10, Ship 10 = Profit 50, Margin 0.5
    payload = {**base_payload, "revenue": 100, "ad_spend": 30, "cogs_per_unit": 10, "avg_shipping_cost": 10}
    result = execute_action("monitor_realtime_net_margin", payload, {})
    
    assert result["current_margin"] == 0.5
    assert result["is_at_risk"] is False
    assert result["action_required"] is False

    # Revenue 100, Spend 90, COGS 0, Ship 0 = Profit 10, Margin 0.1 (Below 0.2 threshold)
    payload["ad_spend"] = 90
    result = execute_action("monitor_realtime_net_margin", payload, {})
    assert result["is_at_risk"] is True
    assert result["action_required"] is True

def test_handle_webhook_with_signature(base_payload):
    """Test webhook handling with HMAC signature verification."""
    payload = {**base_payload, "revenue": 500, "ad_spend": 450}
    payload_str = json.dumps({k: v for k, v in payload.items() if k != "signature"}, sort_keys=True)
    signature = hmac.new(b"secret123", payload_str.encode(), hashlib.sha256).hexdigest()
    payload["signature"] = signature
    
    result = handle_webhook("monitor_trigger", payload, {})
    assert result["handled"] is True
    assert result["is_at_risk"] is True
    assert "pause_status" in result
    assert result["pause_status"]["status"] == "paused"

def test_boundary_and_invalid_values():
    """Test resilience against zero values and missing keys."""
    # Test missing required keys
    with pytest.raises(ValueError, match="Missing required keys"):
        execute_action("monitor_realtime_net_margin", {"ad_account_id": "123"}, {})
    
    # Test zero revenue (should return 0 margin)
    payload = {"ad_account_id": "123", "min_net_margin_percentage": 0.1, "revenue": 0}
    result = execute_action("monitor_realtime_net_margin", payload, {})
    assert result["current_margin"] == 0.0
    
    # Test invalid signature
    bad_payload = {"webhook_secret": "secret", "signature": "wrong"}
    result = handle_webhook("order.created", bad_payload, {})
    assert result["handled"] is False
    assert result["error"] == "Invalid signature"

def test_emergency_pause_action(base_payload):
    """Test explicit emergency pause action."""
    result = execute_action("execute_emergency_ad_pause", base_payload, {})
    assert result["status"] == "paused"
    assert result["reason"] == "margin_below_threshold"
    assert result["account"] == "act_123456789"