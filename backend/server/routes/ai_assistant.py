from flask import Blueprint, request, jsonify
from backend.server.services.ai_assistant_service import AIAssistantService

ai_assistant_bp = Blueprint('ai_assistant', __name__)

@ai_assistant_bp.route('/chat', methods=['POST'])
def chat():
    data = request.get_json() or {}
    message = data.get('message', '')
    
    if not message:
        return jsonify({"error": "Message is required"}), 400
        
    response_text = AIAssistantService.get_response(message)
    return jsonify({"response": response_text}), 200
