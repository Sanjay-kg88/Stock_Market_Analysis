from flask import Blueprint, request, jsonify
from backend.server.services.news_service import NewsService

news_bp = Blueprint('news', __name__)

@news_bp.route('/market', methods=['GET'])
def get_market_news():
    query = request.args.get('q', 'stock market')
    results = NewsService.get_market_news(query)
    return jsonify(results), 200

@news_bp.route('/company/<symbol>', methods=['GET'])
def get_company_news(symbol):
    if not symbol:
        return jsonify({"error": "Symbol parameter is required"}), 400
        
    results = NewsService.get_company_news(symbol.upper().strip())
    return jsonify(results), 200
