import threading
import time
from datetime import datetime, timezone, timedelta
from typing import Dict, Optional
import requests
from backend.server.utils.config import Config

IST = timezone(timedelta(hours=5, minutes=30))


class UpstoxAuthService:
    """
    Manages Upstox credential loading, validation, token-expiry handling,
    and automatic activation when backend/.env is updated.
    NEVER logs or exposes raw API keys, secrets, or tokens.
    """

    _lock = threading.Lock()
    _state = {
        "authenticated": False,
        "status": "CREDENTIALS_MISSING",  # LIVE | MARKET_CLOSED | TOKEN_EXPIRED | API_DISCONNECTED | CREDENTIALS_MISSING | INVALID_TOKEN | ERROR
        "token_type": None,
        "last_validated_at": None,
        "market_open": None,
        "market_phase": None,
        "error": "Upstox credentials not yet configured in backend/.env.",
    }
    _on_activate_callbacks = []

    @classmethod
    def register_activation_callback(cls, cb):
        if cb not in cls._on_activate_callbacks:
            cls._on_activate_callbacks.append(cb)

    @classmethod
    def is_market_hours_ist(cls, now_ist: Optional[datetime] = None) -> bool:
        now = now_ist or datetime.now(IST)
        if now.weekday() >= 5:
            return False
        minutes = now.hour * 60 + now.minute
        # NSE continuous equity trading hours: 09:15 to 15:30 IST (pre-open starts 09:00)
        return (9 * 60 + 15) <= minutes <= (15 * 60 + 30)

    @classmethod
    def validate_and_activate(cls, force_reload_env: bool = False) -> Dict:
        """
        1. Reload .env if requested or changed on disk.
        2. Check credentials presence.
        3. Validate token against Upstox REST API (/v2/market/status/NSE).
        4. Trigger activation callbacks (invalidate caches, connect WS, enable ML) on activation.
        """
        env_changed = Config.has_env_changed()
        if force_reload_env or env_changed:
            Config.reload()

        token, token_type = Config.get_active_upstox_token()
        if not token:
            with cls._lock:
                cls._state.update({
                    "authenticated": False,
                    "status": "CREDENTIALS_MISSING",
                    "token_type": None,
                    "last_validated_at": datetime.now(IST).isoformat(),
                    "error": "Upstox token not configured. Add UPSTOX_ACCESS_TOKEN or UPSTOX_ANALYTICS_TOKEN in backend/.env.",
                })
                return dict(cls._state)

        headers = {
            "Accept": "application/json",
            "Authorization": f"Bearer {token}",
        }

        was_authenticated = cls._state.get("authenticated", False)

        try:
            resp = requests.get(
                f"{Config.UPSTOX_BASE_URL}/v2/market/status/NSE",
                headers=headers,
                timeout=8,
            )

            if resp.status_code == 200:
                payload = resp.json()
                data = payload.get("data", {}) if isinstance(payload, dict) else {}
                raw_status = str(data.get("status", "")).upper()
                is_open = "OPEN" in raw_status and "CLOSE" not in raw_status
                if raw_status == "":
                    is_open = cls.is_market_hours_ist()

                with cls._lock:
                    cls._state.update({
                        "authenticated": True,
                        "status": "LIVE" if is_open else "MARKET_CLOSED",
                        "token_type": token_type,
                        "last_validated_at": datetime.now(IST).isoformat(),
                        "market_open": is_open,
                        "market_phase": raw_status or ("NORMAL_OPEN" if is_open else "CLOSED"),
                        "error": None,
                    })

                if not was_authenticated or force_reload_env or env_changed:
                    cls._run_activation_callbacks()

                return dict(cls._state)

            elif resp.status_code in (401, 403):
                err_code = ""
                try:
                    errs = resp.json().get("errors", [])
                    if errs:
                        err_code = errs[0].get("errorCode", "")
                except Exception:
                    pass
                status_label = "TOKEN_EXPIRED" if "100050" in err_code or resp.status_code == 401 else "INVALID_TOKEN"
                with cls._lock:
                    cls._state.update({
                        "authenticated": False,
                        "status": status_label,
                        "token_type": token_type,
                        "last_validated_at": datetime.now(IST).isoformat(),
                        "error": "Upstox token is expired or unauthorized. Please update backend/.env with a fresh token.",
                    })
                return dict(cls._state)

            else:
                with cls._lock:
                    cls._state.update({
                        "authenticated": False,
                        "status": "API_DISCONNECTED",
                        "token_type": token_type,
                        "last_validated_at": datetime.now(IST).isoformat(),
                        "error": f"Upstox status check returned HTTP {resp.status_code}.",
                    })
                return dict(cls._state)

        except requests.exceptions.RequestException as exc:
            with cls._lock:
                cls._state.update({
                    "authenticated": False,
                    "status": "API_DISCONNECTED",
                    "token_type": token_type,
                    "last_validated_at": datetime.now(IST).isoformat(),
                    "error": f"Network error reaching Upstox API: {type(exc).__name__}",
                })
            return dict(cls._state)

    @classmethod
    def _run_activation_callbacks(cls):
        for cb in list(cls._on_activate_callbacks):
            try:
                cb()
            except Exception as e:
                print(f"[UpstoxAuth] Activation callback error: {e}")

    @classmethod
    def mark_token_expired(cls, message: str = "Upstox token expired or rejected (401)."):
        with cls._lock:
            cls._state.update({
                "authenticated": False,
                "status": "TOKEN_EXPIRED",
                "last_validated_at": datetime.now(IST).isoformat(),
                "error": message,
            })

    @classmethod
    def get_status(cls, check_env_reload: bool = True) -> Dict:
        if check_env_reload and Config.has_env_changed():
            return cls.validate_and_activate(force_reload_env=True)
        with cls._lock:
            return dict(cls._state)

    @classmethod
    def get_auth_headers(cls) -> Optional[Dict[str, str]]:
        if Config.has_env_changed():
            cls.validate_and_activate(force_reload_env=True)
        token, _ = Config.get_active_upstox_token()
        if not token:
            return None
        return {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        }

    @classmethod
    def get_analytics_auth_headers(cls) -> Optional[Dict[str, str]]:
        """
        Return Bearer headers preferring UPSTOX_ANALYTICS_TOKEN from backend/.env
        for read/analytics endpoints such as GET /v2/news.
        """
        if Config.has_env_changed():
            Config.reload()
        token = (Config.UPSTOX_ANALYTICS_TOKEN or Config.UPSTOX_ACCESS_TOKEN or "").strip()
        if not token:
            return None
        return {
            "Accept": "application/json",
            "Authorization": f"Bearer {token}",
        }
