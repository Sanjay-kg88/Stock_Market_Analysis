from flask import Blueprint, request, jsonify
from backend.server.services.news_service import NewsService

news_bp = Blueprint("news", __name__)


@news_bp.route("/market", methods=["GET"])
def get_market_news():
    query = request.args.get("q", "stock market")
    force_refresh = request.args.get("refresh", "false").lower() == "true"
    if request.args.get("detailed", "false").lower() == "true":
        return jsonify(NewsService.get_market_news_detailed(query, force_refresh=force_refresh)), 200
    results = NewsService.get_market_news(query, force_refresh=force_refresh)
    return jsonify(results), 200


@news_bp.route("/company/<symbol>", methods=["GET"])
def get_company_news(symbol):
    if not symbol:
        return jsonify({"error": "Symbol parameter is required"}), 400
    force_refresh = request.args.get("refresh", "false").lower() == "true"
    results = NewsService.get_company_news(symbol.upper().strip(), force_refresh=force_refresh)
    return jsonify(results), 200


@news_bp.route("/sentiment", methods=["GET"])
def get_news_sentiment():
    symbol = request.args.get("symbol")
    query = request.args.get("q", "stock market")
    force_refresh = request.args.get("refresh", "false").lower() == "true"
    if symbol:
        return jsonify(NewsService.get_company_news(symbol.strip(), force_refresh=force_refresh)), 200
    return jsonify(NewsService.get_market_news_detailed(query, force_refresh=force_refresh)), 200
