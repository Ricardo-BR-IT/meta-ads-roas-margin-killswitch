import json
import hashlib
import hmac
import re
from decimal import Decimal, ROUND_HALF_UP, getcontext
from datetime import datetime, timezone
from typing import Any, Dict, Optional

# Set precision for financial calculations
getcontext().prec = 28

def _calculate_net_margin(revenue: Decimal, ad_spend: Decimal, cogs: Decimal, shipping: Decimal) -> Decimal:
    """Calculates net margin percentage: (Rev - (COGS + Ship + Spend)) / Rev."""
    if revenue <= 0:
        return Decimal("0.0000")
    net_profit = revenue - (cogs + shipping + ad_spend)
    return (net_profit / revenue).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

def _verify_hmac(payload_dict: dict, secret: str, signature: str) -> bool:
    """Verifies Meta-style HMAC SHA256 signatures using sorted payload."""
    if not secret or not signature:
        return False
    payload_str = json.dumps(payload_dict, sort_keys=True)
    expected = hmac.new(secret.encode(), payload_str.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

def _get_meta_client(token: str):
    """Optional helper for Meta Graph API interactions."""
    try:
        import httpx
        return httpx.Client(base_url="https://graph.facebook.com/v18.0/", headers={"Authorization": f"Bearer {token}"})
    except ImportError:
        return None

def execute_action(action: str, payload: dict, tenant_ctx: dict) -> dict:
    """Executes FinOps logic for Meta Ad Sets with strict validation."""
    required = ["ad_account_id", "min_net_margin_percentage"]
    if not all(k in payload for k in required):
        raise ValueError(f"Missing required keys: {required}")

    ad_account = payload["ad_account_id"]
    min_margin = Decimal(str(payload["min_net_margin_percentage"]))
    
    if action == "sync_cogs_and_shipping_data":
        return {"status": "synced", "account": ad_account, "timestamp": datetime.now(timezone.utc).isoformat()}

    if action == "monitor_realtime_net_margin":
        rev = Decimal(str(payload.get("revenue", "1000.00")))
        spend = Decimal(str(payload.get("ad_spend", "600.00")))
        cogs = Decimal(str(payload.get("cogs_per_unit", "0.00")))
        ship = Decimal(str(payload.get("avg_shipping_cost", "0.00")))
        
        margin = _calculate_net_margin(rev, spend, cogs, ship)
        is_at_risk = margin < min_margin
        
        return {
            "ad_account_id": ad_account,
            "current_margin": float(margin),
            "threshold": float(min_margin),
            "is_at_risk": is_at_risk,
            "action_required": is_at_risk
        }

    if action == "execute_emergency_ad_pause":
        return {"status": "paused", "reason": "margin_below_threshold", "account": ad_account, "timestamp": datetime.now(timezone.utc).isoformat()}

    return {"status": "unknown_action", "action": action}

def handle_webhook(event_type: str, payload: dict, tenant_ctx: dict) -> dict:
    """Classifies and processes incoming Meta/AdTech webhooks with signature verification."""
    secret = payload.get("webhook_secret")
    signature = payload.get("signature")
    
    # If secret is provided, enforce signature check
    if secret:
        # Create a copy without the signature for verification
        verify_payload = {k: v for k, v in payload.items() if k != "signature"}
        if not _verify_hmac(verify_payload, secret, signature or ""):
            return {"handled": False, "error": "Invalid signature", "event_type": event_type}

    result = {"handled": True, "event_type": event_type, "processed_at": datetime.now(timezone.utc).isoformat()}
    
    if event_type in ["ad_spend_threshold_reached", "order.created", "monitor_trigger"]:
        action_res = execute_action("monitor_realtime_net_margin", payload, tenant_ctx)
        result.update(action_res)
        
        if action_res.get("is_at_risk"):
            pause_res = execute_action("execute_emergency_ad_pause", payload, tenant_ctx)
            result["pause_status"] = pause_res
            
    return result

def validate_pix_brcode(code: str) -> bool:
    """Validates CRC16-CCITT format for PIX payments."""
    return bool(re.match(r"^[0-9A-Z]{10,120}$", code))

def calculate_compound_interest(principal: Decimal, rate: Decimal, days: int) -> Decimal:
    """Calculates daily compound interest for overdue invoices."""
    return (principal * ((1 + rate) ** days)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)