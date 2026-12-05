import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from backend.server.services.upstox_auth_service import UpstoxAuthService
from backend.server.utils.config import Config

IST = timezone(timedelta(hours=5, minutes=30))


class PredictionScheduler:
    """
    Automatic live ML inference scheduler (10 or 15 minute intervals).
    - Separates live inference from full model retraining.
    - Prevents overlapping prediction cycles with a non-blocking run lock.
    - Pauses intraday prediction cycles when the market is closed or data is stale.
    - Tracks active symbol, interval, last run time, and next scheduled run time for UI countdown.
    """

    _lock = threading.Lock()
    _run_lock = threading.Lock()
    _thread: Optional[threading.Thread] = None
    _running = False
    _enabled = True

    _interval_minutes: int = max(10, min(15, Config.ML_PREDICTION_INTERVAL_MINUTES))
    _horizon_minutes: int = Config.ML_PREDICTION_HORIZON_MINUTES
    _active_symbol: str = "RELIANCE.NS"
    _watched_symbols: List[str] = ["RELIANCE.NS", "TCS.NS", "INFY.NS", "^NSEI", "^NSEBANK"]

    _last_run_at: Optional[datetime] = None
    _next_run_at: Optional[datetime] = None
    _status: str = "IDLE"  # IDLE | RUNNING | PAUSED_MARKET_CLOSED | PAUSED_DISCONNECTED | PAUSED_STALE_DATA
    _last_error: Optional[str] = None

    @classmethod
    def start(cls):
        with cls._lock:
            if cls._running:
                return
            cls._running = True
            cls._next_run_at = datetime.now(IST) + timedelta(minutes=cls._interval_minutes)
            cls._thread = threading.Thread(target=cls._loop, daemon=True, name="MLPredictionScheduler")
            cls._thread.start()

    @classmethod
    def stop(cls):
        with cls._lock:
            cls._running = False

    @classmethod
    def set_active_symbol(cls, symbol: str):
        if symbol:
            with cls._lock:
                cls._active_symbol = symbol.upper().strip()
                if cls._active_symbol not in cls._watched_symbols:
                    cls._watched_symbols.append(cls._active_symbol)

    @classmethod
    def update_settings(cls, interval_minutes: Optional[int] = None, horizon_minutes: Optional[int] = None, enabled: Optional[bool] = None) -> Dict[str, Any]:
        with cls._lock:
            if interval_minutes is not None:
                val = int(interval_minutes)
                if val not in (10, 15):
                    raise ValueError("Prediction interval must be 10 or 15 minutes.")
                cls._interval_minutes = val
                cls._next_run_at = datetime.now(IST) + timedelta(minutes=cls._interval_minutes)
            if horizon_minutes is not None:
                h = int(horizon_minutes)
                if h < 5 or h > 1440:
                    raise ValueError("Prediction horizon must be between 5 and 1440 minutes.")
                cls._horizon_minutes = h
            if enabled is not None:
                cls._enabled = bool(enabled)
        return cls.get_status()

    @classmethod
    def get_status(cls) -> Dict[str, Any]:
        with cls._lock:
            now = datetime.now(IST)
            seconds_remaining = 0
            if cls._next_run_at and cls._enabled:
                seconds_remaining = max(0, int((cls._next_run_at - now).total_seconds()))
            return {
                "enabled": cls._enabled,
                "status": cls._status,
                "interval_minutes": cls._interval_minutes,
                "horizon_minutes": cls._horizon_minutes,
                "active_symbol": cls._active_symbol,
                "last_prediction_at": cls._last_run_at.isoformat() if cls._last_run_at else None,
                "next_prediction_at": cls._next_run_at.isoformat() if cls._next_run_at else None,
                "seconds_until_next": seconds_remaining,
                "last_error": cls._last_error,
            }

    @classmethod
    def run_cycle_now(cls, symbol: Optional[str] = None, force: bool = False) -> Optional[Dict[str, Any]]:
        """Execute one non-overlapping prediction cycle for the active (or specified) symbol."""
        if not cls._run_lock.acquire(blocking=False):
            return {"skipped": True, "reason": "Prediction cycle already in progress."}

        try:
            auth = UpstoxAuthService.get_status()
            if not auth.get("authenticated"):
                with cls._lock:
                    cls._status = "PAUSED_DISCONNECTED"
                    cls._last_error = auth.get("error")
                return None

            if not force and auth.get("market_open") is False:
                with cls._lock:
                    cls._status = "PAUSED_MARKET_CLOSED"
                    cls._last_error = "Market closed — intraday auto-prediction paused."
                return None

            from backend.server.services.prediction_service import PredictionService
            target_sym = (symbol or cls._active_symbol).upper().strip()
            with cls._lock:
                cls._status = "RUNNING"

            result = PredictionService.get_prediction(target_sym, force_refresh=True, horizon_minutes=cls._horizon_minutes)
            now = datetime.now(IST)
            with cls._lock:
                cls._last_run_at = now
                cls._next_run_at = now + timedelta(minutes=cls._interval_minutes)
                if isinstance(result, dict) and result.get("data_status") == "STALE DATA":
                    cls._status = "PAUSED_STALE_DATA"
                elif isinstance(result, dict) and "error" in result:
                    cls._status = "ERROR"
                    cls._last_error = result.get("error")
                else:
                    cls._status = "ACTIVE"
                    cls._last_error = None
            return result
        finally:
            cls._run_lock.release()

    @classmethod
    def _loop(cls):
        while cls._running:
            try:
                now = datetime.now(IST)
                with cls._lock:
                    enabled = cls._enabled
                    next_run = cls._next_run_at
                    interval = cls._interval_minutes
                if enabled and next_run and now >= next_run:
                    cls.run_cycle_now(force=False)
                    with cls._lock:
                        cls._next_run_at = datetime.now(IST) + timedelta(minutes=interval)
                elif not enabled:
                    with cls._lock:
                        cls._status = "PAUSED_USER"
            except Exception as e:
                with cls._lock:
                    cls._last_error = str(e)
            time.sleep(5)
