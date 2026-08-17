from flask import Blueprint, jsonify
from backend.server.services.indicator_service import IndicatorService

indicators_bp = Blueprint('indicators', __name__)

@indicators_bp.route('/<symbol>', methods=['GET'])
def get_indicators(symbol):
    if not symbol:
        return jsonify({"error": "Symbol is required"}), 400
        
    result = IndicatorService.calculate_indicators(symbol.upper().strip())
    
    if isinstance(result, dict) and "error" in result:
        # Determine appropriate status code
        status = 500
        if "No data" in result["error"] or "not found" in result["error"].lower():
            status = 404
        return jsonify(result), status
        
    return jsonify(result), 200
