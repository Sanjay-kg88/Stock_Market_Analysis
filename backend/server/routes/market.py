import json
import queue
import time
from flask import Blueprint, Response, jsonify, request, stream_with_context
from backend.server.services.dashboard_service import DashboardService
from backend.server.services.fno_service import FnoService
from backend.server.services.india_vix_service import IndiaVixService
from backend.server.services.instrument_service import InstrumentService
from backend.server.services.news_service import NewsService
from backend.server.services.prediction_scheduler import PredictionScheduler
from backend.server.services.prediction_service import PredictionService
from backend.server.services.stock_service import StockService
from backend.server.services.upstox_auth_service import UpstoxAuthService
from backend.server.services.upstox_client_service import UpstoxClientService
from backend.server.services.upstox_ws_service import UpstoxWebSocketService
from backend.server.utils.config import Config

market_bp = Blueprint("market", __name__)


@market_bp.route("/overview", methods=["GET"])
def market_overview():
    return jsonify(DashboardService.get_market_overview()), 200


@market_bp.route("/indices", methods=["GET"])
def market_indices():
    overview = DashboardService.get_market_overview()
    return jsonify({
        "provider": "Upstox",
        "data_status": overview.get("data_status"),
        "indices": overview.get("indices", {}),
        "all_supported_indices": InstrumentService.get_all_indices(),
        "last_updated": overview.get("last_updated"),
        "error": overview.get("error"),
    }), 200


@market_bp.route("/india-vix", methods=["GET"])
def india_vix():
    mode = request.args.get("mode", "full").lower()
    if mode == "summary":
        return jsonify(IndiaVixService.get_vix_data()), 200
    return jsonify(IndiaVixService.get_vix_full_analytics()), 200


@market_bp.route("/quotes", methods=["GET", "POST"])
def market_quotes():
    if request.method == "POST":
        body = request.get_json() or {}
        symbols = body.get("symbols") or body.get("instrument_keys") or []
    else:
        raw = request.args.get("symbols") or request.args.get("instrument_key") or "RELIANCE.NS,TCS.NS"
        symbols = [s.strip() for s in raw.split(",") if s.strip()]
    return jsonify(StockService.get_batch_quotes(symbols)), 200


@market_bp.route("/stocks", methods=["GET"])
def list_stocks():
    q = request.args.get("q", "")
    segment = request.args.get("segment")
    limit = min(100, int(request.args.get("limit", 30)))
    return jsonify({
        "provider": "Upstox",
        "master": InstrumentService.get_stats(),
        "results": StockService.search_stocks(query=q, segment=segment, limit=limit),
    }), 200


@market_bp.route("/search", methods=["GET"])
def search_market():
    q = request.args.get("q", "")
    segment = request.args.get("segment")
    limit = min(50, int(request.args.get("limit", 25)))
    return jsonify(StockService.search_stocks(query=q, segment=segment, limit=limit)), 200


@market_bp.route("/historical", methods=["GET"])
def market_historical():
    symbol = request.args.get("symbol", "RELIANCE.NS")
    timeframe = request.args.get("timeframe", "6M")
    res = StockService.get_stock_history(symbol, timeframe)
    status_code = 200 if not res.get("error") else (404 if "not found" in str(res.get("error", "")).lower() else 503)
    return jsonify(res), status_code


@market_bp.route("/intraday", methods=["GET"])
def market_intraday():
    symbol = request.args.get("symbol", "RELIANCE.NS")
    timeframe = request.args.get("timeframe", "5m")
    if timeframe.upper() in ("1M_DAILY", "3M", "6M", "1Y", "3Y", "5Y", "MAX"):
        timeframe = "5m"
    res = StockService.get_stock_history(symbol, timeframe)
    status_code = 200 if not res.get("error") else 503
    return jsonify(res), status_code


@market_bp.route("/futures", methods=["GET"])
def market_futures():
    underlying = request.args.get("underlying")
    limit = min(50, int(request.args.get("limit", 20)))
    return jsonify(FnoService.get_futures(underlying=underlying, limit=limit)), 200


@market_bp.route("/expiries", methods=["GET"])
def market_expiries():
    underlying = request.args.get("underlying", "NIFTY")
    return jsonify(FnoService.get_expiries(underlying=underlying)), 200


@market_bp.route("/option-chain", methods=["GET"])
def market_option_chain():
    underlying = request.args.get("underlying", "NIFTY")
    expiry = request.args.get("expiry") or request.args.get("expiry_date")
    window = int(request.args.get("window", 12))
    return jsonify(FnoService.get_option_chain(underlying=underlying, expiry_date=expiry, strike_window=window)), 200


@market_bp.route("/status", methods=["GET"])
def market_status():
    auth = UpstoxAuthService.get_status()
    ws = UpstoxWebSocketService.get_status()
    return jsonify({
        "provider": "Upstox",
        "data_status": auth.get("status"),
        "authenticated": auth.get("authenticated"),
        "market_open": auth.get("market_open"),
        "market_phase": auth.get("market_phase"),
        "websocket": ws,
        "error": auth.get("error"),
    }), 200


@market_bp.route("/connection", methods=["GET"])
def market_connection():
    auth = UpstoxAuthService.get_status()
    ws = UpstoxWebSocketService.get_status()
    return jsonify({
        "provider": "Upstox",
        "credentials": Config.get_safe_status(),
        "auth": auth,
        "websocket": ws,
        "instruments": InstrumentService.get_stats(),
        "scheduler": PredictionScheduler.get_status(),
    }), 200


@market_bp.route("/reload-config", methods=["POST"])
def reload_config():
    """
    Reload backend/.env credentials, validate Upstox authentication,
    invalidate old caches, refresh instrument master, and activate WebSocket + ML.
    """
    UpstoxClientService.clear_cache()
    PredictionService.invalidate_cache()
    NewsService.invalidate_cache()
    UpstoxWebSocketService.clear_quotes()

    auth = UpstoxAuthService.validate_and_activate(force_reload_env=True)
    ws = UpstoxWebSocketService.get_status()
    return jsonify({
        "reloaded": True,
        "provider": "Upstox",
        "credentials": Config.get_safe_status(),
        "auth": auth,
        "websocket": ws,
    }), 200


@market_bp.route("/subscribe", methods=["POST"])
def subscribe_instruments():
    body = request.get_json() or {}
    symbols = body.get("symbols") or []
    mode = body.get("mode", "full")
    keys = []
    for s in symbols:
        k = InstrumentService.resolve_instrument_key(s)
        if k:
            keys.append(k)
    res = UpstoxWebSocketService.subscribe(keys, mode=mode)
    return jsonify({"keys": keys, **res}), 200


@market_bp.route("/unsubscribe", methods=["POST"])
def unsubscribe_instruments():
    body = request.get_json() or {}
    symbols = body.get("symbols") or []
    keys = [k for s in symbols if (k := InstrumentService.resolve_instrument_key(s))]
    res = UpstoxWebSocketService.unsubscribe(keys)
    return jsonify({"keys": keys, **res}), 200


@market_bp.route("/stream", methods=["GET"])
def stream_market_events():
    """Server-Sent Events (SSE) endpoint pushing live WebSocket V3 ticks & status to React."""

    def event_stream():
        q = UpstoxWebSocketService.register_sse_listener()
        try:
            # Send initial status snapshot immediately
            init_payload = {
                "event": "status",
                "data": {
                    "auth": UpstoxAuthService.get_status(check_env_reload=False),
                    "websocket": UpstoxWebSocketService.get_status(),
                },
            }
            yield f"data: {json.dumps(init_payload)}\n\n"
            while True:
                try:
                    msg = q.get(timeout=15)
                    yield f"data: {json.dumps(msg)}\n\n"
                except queue.Empty:
                    yield f": keepalive {int(time.time())}\n\n"
        except GeneratorExit:
            pass
        finally:
            UpstoxWebSocketService.unregister_sse_listener(q)

    return Response(
        stream_with_context(event_stream()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
