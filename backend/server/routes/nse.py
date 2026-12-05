"""
NSE Market Data Routes
======================
Dedicated Flask blueprint exposing NSE MCP data to the React frontend.

Endpoints:
  GET /api/nse/tools          Diagnostic: list discovered MCP tools
  GET /api/nse/status         NSE CM market status + index snapshots
  GET /api/nse/quote/<symbol> Real-time NSE quote for a stock symbol
  GET /api/nse/bhavcopy       End-of-day bhavcopy (optional ?date=YYYY-MM-DD)
"""

from flask import Blueprint, request, jsonify
from backend.server.services.nse_mcp_service import NseMcpService

nse_bp = Blueprint("nse", __name__)


@nse_bp.route("/tools", methods=["GET"])
def get_nse_tools():
    """
    Diagnostic endpoint that lists all tools available on both NSE MCP servers.
    Useful to verify the MCP connection is healthy and what tool names NSE exposes.
    """
    cmmkt_tools = NseMcpService.get_cmmkt_tools()
    bhavcopy_tools = NseMcpService.get_bhavcopy_tools()

    return jsonify({
        "cm_market_live": {
            "url": "https://mcp.nseindia.in/cmmkt/mcp",
            "connected": cmmkt_tools is not None,
            "tools": cmmkt_tools or [],
        },
        "bhavcopy": {
            "url": "https://mcp.nseindia.in/bhavcopy/cm/mcp",
            "connected": bhavcopy_tools is not None,
            "tools": bhavcopy_tools or [],
        }
    }), 200


@nse_bp.route("/status", methods=["GET"])
def get_market_status():
    """
    Returns the current NSE CM market status (open/closed) and a snapshot
    of key indices (NIFTY 50, NIFTY BANK, etc.) sourced from the NSE MCP server.
    """
    status = NseMcpService.get_market_status()
    if status is None:
        return jsonify({
            "connected": False,
            "message": "NSE MCP server is currently unreachable. Data will fall back to yfinance.",
            "is_open": None,
            "indices": []
        }), 200  # 200 not 503 — frontend handles gracefully

    return jsonify({
        "connected": True,
        "is_open": status.get("is_open"),
        "indices": status.get("indices", []),
        "source": "NSE_MCP"
    }), 200


@nse_bp.route("/quote/<symbol>", methods=["GET"])
def get_nse_quote(symbol: str):
    """
    Returns a real-time NSE quote for the given symbol.
    Symbol can be in yfinance format (RELIANCE.NS) or NSE format (RELIANCE).
    """
    if not symbol:
        return jsonify({"error": "Symbol is required"}), 400

    quote = NseMcpService.get_quote(symbol.upper().strip())

    if quote is None:
        return jsonify({
            "connected": False,
            "symbol": symbol.upper(),
            "message": "NSE MCP quote unavailable. Using yfinance fallback data."
        }), 200  # Non-fatal — frontend degrades gracefully

    return jsonify({
        "connected": True,
        **quote
    }), 200


@nse_bp.route("/bhavcopy", methods=["GET"])
def get_bhavcopy():
    """
    Returns the NSE CM Bhavcopy (end-of-day data).
    Optional query param: ?date=YYYY-MM-DD  (defaults to most recent available)
    Optional query param: ?symbol=RELIANCE  (filter to a single symbol)
    """
    trade_date = request.args.get("date", None)
    filter_symbol = request.args.get("symbol", None)

    bhavcopy = NseMcpService.get_bhavcopy(trade_date)

    if bhavcopy is None:
        return jsonify({
            "connected": False,
            "message": "NSE Bhavcopy MCP server is currently unreachable.",
            "records": []
        }), 200

    records = bhavcopy.get("records", [])

    # Optional symbol filter
    if filter_symbol:
        filter_sym = filter_symbol.upper().strip()
        # Strip .NS suffix if present
        filter_sym = filter_sym.replace(".NS", "").replace(".BO", "")
        records = [r for r in records if r.get("symbol", "").upper() == filter_sym]

    return jsonify({
        "connected": True,
        "trade_date": trade_date or "latest",
        "count": len(records),
        "records": records,
        "source": "NSE_MCP"
    }), 200
