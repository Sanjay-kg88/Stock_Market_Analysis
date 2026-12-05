import re
from flask import Blueprint, jsonify, request
from backend.server.services.prediction_service import PredictionService

prediction_bp = Blueprint("prediction", __name__)

_VALID_SYMBOL_RE = re.compile(
    r"^[\^]?[A-Z0-9&\-\.\s\|]{1,40}$",
    re.IGNORECASE,
)


@prediction_bp.route("/<symbol>", methods=["GET"])
def get_prediction(symbol):
    if not symbol:
        return jsonify({"error": "Symbol is required"}), 400

    sym = symbol.strip()
    if not _VALID_SYMBOL_RE.match(sym):
        return jsonify({"error": f"'{sym}' is not a valid stock or index symbol."}), 400

    force = request.args.get("refresh", "false").lower() == "true"
    horizon = request.args.get("horizon_minutes", type=int)

    results = PredictionService.get_prediction(sym, force_refresh=force, horizon_minutes=horizon)
    if isinstance(results, dict) and "error" in results:
        err_lower = str(results["error"]).lower()
        status_code = 400 if ("not found" in err_lower or "resolved" in err_lower or "insufficient" in err_lower) else 503
        return jsonify(results), status_code

    return jsonify(results), 200
