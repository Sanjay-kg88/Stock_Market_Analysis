from flask import Blueprint, request, jsonify
from backend.server.services.stock_service import StockService

history_bp = Blueprint('history', __name__)

@history_bp.route('/<symbol>', methods=['GET'])
def get_history(symbol):
    if not symbol:
        return jsonify({"error": "Symbol is required"}), 400
        
    timeframe = request.args.get('timeframe', '1D').upper().strip()
    
    result = StockService.get_stock_history(symbol.upper().strip(), timeframe)
    
    if isinstance(result, dict) and "error" in result:
        status = 500
        if "not found" in result["error"].lower() or "No historical" in result["error"]:
            status = 404
        return jsonify(result), status
        
    return jsonify(result), 200
