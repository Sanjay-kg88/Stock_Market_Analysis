from flask import Blueprint, jsonify, request
from backend.server.services.indicator_service import IndicatorService

indicators_bp = Blueprint("indicators", __name__)


@indicators_bp.route("/<symbol>", methods=["GET"])
def get_indicators(symbol):
    if not symbol:
        return jsonify({"error": "Symbol is required"}), 400

    timeframe = request.args.get("timeframe", "6M").strip()
    result = IndicatorService.calculate_indicators(symbol.strip(), timeframe=timeframe)

    if isinstance(result, dict) and "error" in result:
        err_lower = str(result["error"]).lower()
        status = 404 if ("no data" in err_lower or "not found" in err_lower) else 503
        return jsonify(result), status

    return jsonify(result), 200
