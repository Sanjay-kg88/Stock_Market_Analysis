from flask import Blueprint, request, jsonify
from backend.server.services.stock_service import StockService

stocks_bp = Blueprint("stocks", __name__)


@stocks_bp.route("/search", methods=["GET"])
def search_stocks():
    query = request.args.get("q", "")
    segment = request.args.get("segment")
    limit = min(50, int(request.args.get("limit", 25)))
    results = StockService.search_stocks(query, segment=segment, limit=limit)
    return jsonify(results), 200


@stocks_bp.route("/profile/<symbol>", methods=["GET"])
def get_profile(symbol):
    if not symbol:
        return jsonify({"error": "Symbol is required"}), 400

    result = StockService.get_stock_profile(symbol.strip())
    if isinstance(result, dict) and "error" in result:
        status = 404 if "not found" in str(result["error"]).lower() else 503
        return jsonify(result), status

    return jsonify(result), 200
