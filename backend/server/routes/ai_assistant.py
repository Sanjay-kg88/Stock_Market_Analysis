from datetime import datetime
import os
from flask import Blueprint, request, jsonify
from backend.server.database.mongodb import db
from backend.server.ml.train_model import MODELS_DIR
from backend.server.services.ai_assistant_service import AIAssistantService
from backend.server.services.upstox_auth_service import UpstoxAuthService
from backend.server.services.upstox_ws_service import UpstoxWebSocketService

ai_assistant_bp = Blueprint("ai_assistant", __name__)


@ai_assistant_bp.route("/chat", methods=["POST"])
def chat():
    data = request.get_json() or {}
    message = data.get("message", "").strip()
    if not message:
        return jsonify({"error": "Message is required"}), 400
    try:
        response_text = AIAssistantService.get_response(message)
        return jsonify({"response": response_text}), 200
    except Exception as e:
        return jsonify({
            "error": f"AI service error: {str(e)[:200]}",
            "response": f"### Service Error\n\n`{str(e)[:150]}`",
        }), 500


@ai_assistant_bp.route("/health", methods=["GET"])
def health():
    services = {}
    try:
        if db.db is not None:
            db.db.command("ping")
            services["database"] = "online"
        else:
            services["database"] = "offline"
    except Exception as e:
        services["database"] = f"error: {str(e)[:60]}"

    auth = UpstoxAuthService.get_status()
    ws = UpstoxWebSocketService.get_status()
    services["market_data"] = f"online ({auth.get('status')})" if auth.get("authenticated") else auth.get("status", "disconnected")
    services["websocket_v3"] = ws.get("websocket_status", "DISCONNECTED")

    try:
        model_files = [f for f in os.listdir(MODELS_DIR) if f.endswith(".joblib")]
        services["ml_models"] = f"online ({len(model_files)} models cached)"
    except Exception as e:
        services["ml_models"] = f"error: {str(e)[:60]}"

    overall = "online" if auth.get("authenticated") and services["database"] == "online" else "degraded"
    return jsonify({
        "status": overall,
        "services": services,
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }), 200
