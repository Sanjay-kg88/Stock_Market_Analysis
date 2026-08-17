from flask import Blueprint, request, jsonify
from backend.server.services.auth_service import token_required
from backend.server.services.portfolio_service import PortfolioService

portfolio_bp = Blueprint('portfolio', __name__)

@portfolio_bp.route('/summary', methods=['GET'])
@token_required
def get_summary(current_user):
    user_id = current_user["_id"]
    results = PortfolioService.get_portfolio_summary(user_id)
    
    if isinstance(results, dict) and "error" in results:
        return jsonify(results), 503
        
    return jsonify(results), 200

@portfolio_bp.route('/buy', methods=['POST'])
@token_required
def buy_stock(current_user):
    user_id = current_user["_id"]
    data = request.get_json() or {}
    
    symbol = data.get('symbol')
    shares = data.get('shares')
    buy_price = data.get('buy_price')
    purchase_date = data.get('purchase_date') # ISO string format optional
    
    if not symbol or shares is None or buy_price is None:
        return jsonify({"error": "Missing required fields: symbol, shares, buy_price"}), 400
        
    result, status = PortfolioService.add_transaction(user_id, symbol, shares, buy_price, purchase_date)
    return jsonify(result), status

@portfolio_bp.route('/sell', methods=['POST'])
@token_required
def sell_stock(current_user):
    user_id = current_user["_id"]
    data = request.get_json() or {}
    
    symbol = data.get('symbol')
    shares = data.get('shares')
    
    if not symbol or shares is None:
        return jsonify({"error": "Missing required fields: symbol, shares"}), 400
        
    result, status = PortfolioService.sell_holding(user_id, symbol, shares)
    return jsonify(result), status

@portfolio_bp.route('/delete/<symbol>', methods=['DELETE'])
@token_required
def delete_stock_transactions(current_user, symbol):
    user_id = current_user["_id"]
    if not symbol:
        return jsonify({"error": "Symbol parameter is required"}), 400
        
    result, status = PortfolioService.delete_all_transactions(user_id, symbol)
    return jsonify(result), status
