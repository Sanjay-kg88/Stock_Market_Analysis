from flask import Blueprint, request, jsonify
from backend.server.services.stock_service import StockService

stocks_bp = Blueprint('stocks', __name__)

@stocks_bp.route('/search', methods=['GET'])
def search_stocks():
    query = request.args.get('q', '')
    results = StockService.search_stocks(query)
    return jsonify(results), 200

@stocks_bp.route('/profile/<symbol>', methods=['GET'])
def get_profile(symbol):
    if not symbol:
        return jsonify({"error": "Symbol is required"}), 400
    
    result = StockService.get_stock_profile(symbol.upper().strip())
    
    if isinstance(result, dict) and "error" in result:
        return jsonify(result), 404
        
    return jsonify(result), 200
