from flask import Blueprint, request, jsonify
from backend.server.services.auth_service import token_required
from backend.server.services.watchlist_service import WatchlistService

watchlist_bp = Blueprint('watchlist', __name__)

@watchlist_bp.route('', methods=['GET'])
@token_required
def get_watchlist(current_user):
    user_id = current_user["_id"]
    results = WatchlistService.get_watchlist_items(user_id)
    return jsonify(results), 200

@watchlist_bp.route('/add', methods=['POST'])
@token_required
def add_to_watchlist(current_user):
    user_id = current_user["_id"]
    data = request.get_json() or {}
    symbol = data.get('symbol')
    target_price = data.get('target_price')
    stop_loss = data.get('stop_loss')
    notes = data.get('notes', '')
    
    if not symbol:
        return jsonify({"error": "Symbol is required"}), 400
        
    result, status = WatchlistService.add_to_watchlist(user_id, symbol, target_price, stop_loss, notes)
    return jsonify(result), status

@watchlist_bp.route('/update/<symbol>', methods=['PUT'])
@token_required
def update_watchlist(current_user, symbol):
    user_id = current_user["_id"]
    if not symbol:
        return jsonify({"error": "Symbol is required"}), 400
        
    data = request.get_json() or {}
    target_price = data.get('target_price')
    stop_loss = data.get('stop_loss')
    notes = data.get('notes')
    
    result, status = WatchlistService.update_watchlist_item(user_id, symbol, target_price, stop_loss, notes)
    return jsonify(result), status

@watchlist_bp.route('/remove/<symbol>', methods=['DELETE'])
@token_required
def remove_from_watchlist(current_user, symbol):
    user_id = current_user["_id"]
    if not symbol:
        return jsonify({"error": "Symbol parameter is required"}), 400
        
    result, status = WatchlistService.remove_from_watchlist(user_id, symbol)
    return jsonify(result), status
