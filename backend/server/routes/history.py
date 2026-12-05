from flask import Blueprint, request, jsonify
from backend.server.services.stock_service import StockService

history_bp = Blueprint("history", __name__)


@history_bp.route("/<symbol>", methods=["GET"])
def get_history(symbol):
    if not symbol:
        return jsonify({"error": "Symbol is required"}), 400

    timeframe = request.args.get("timeframe", "1D").strip()
    result = StockService.get_stock_history(symbol.strip(), timeframe)

    if isinstance(result, dict) and "error" in result:
        err = str(result["error"]).lower()
        status = 404 if ("not found" in err or "no historical" in err) else 503
        return jsonify(result), status

    return jsonify(result), 200
