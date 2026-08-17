from flask import Blueprint, jsonify
from backend.server.services.prediction_service import PredictionService

prediction_bp = Blueprint('prediction', __name__)

@prediction_bp.route('/<symbol>', methods=['GET'])
def get_prediction(symbol):
    if not symbol:
        return jsonify({"error": "Symbol is required"}), 400
        
    results = PredictionService.get_prediction(symbol.upper().strip())
    
    if isinstance(results, dict) and "error" in results:
        status_code = 500
        if "not found" in results["error"].lower() or "insufficient" in results["error"].lower():
            status_code = 400
        return jsonify(results), status_code
        
    return jsonify(results), 200
