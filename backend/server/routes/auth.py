from flask import Blueprint, request, jsonify
from backend.server.services.auth_service import AuthService, token_required
from backend.server.models.user import User
from backend.server.database.mongodb import db
import bcrypt

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json() or {}
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')

    if not username or not email or not password:
        return jsonify({"error": "Missing required fields: username, email, password"}), 400

    result, status_code = AuthService.register_user(username, email, password)
    return jsonify(result), status_code

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    email = data.get('email')
    password = data.get('password')

    if not email or not password:
        return jsonify({"error": "Missing email or password"}), 400

    result, status_code = AuthService.login_user(email, password)
    return jsonify(result), status_code

@auth_bp.route('/me', methods=['GET'])
@token_required
def get_me(current_user):
    return jsonify({"user": User.serialize_user(current_user)}), 200

@auth_bp.route('/settings', methods=['PUT'])
@token_required
def update_settings(current_user):
    if db.users is None:
        return jsonify({"error": "Database is offline"}), 503
        
    data = request.get_json() or {}
    new_settings = data.get('settings', {})
    
    # Merge existing settings with new ones
    current_settings = current_user.get('settings', {})
    updated_settings = {**current_settings, **new_settings}
    
    db.users.update_one(
        {"_id": current_user["_id"]},
        {"$set": {"settings": updated_settings}}
    )
    
    return jsonify({
        "message": "Settings updated successfully",
        "settings": updated_settings
    }), 200

@auth_bp.route('/change-password', methods=['PUT'])
@token_required
def change_password(current_user):
    if db.users is None:
        return jsonify({"error": "Database is offline"}), 503

    data = request.get_json() or {}
    old_password = data.get('old_password')
    new_password = data.get('new_password')

    if not old_password or not new_password:
        return jsonify({"error": "Missing old_password or new_password"}), 400

    if not User.verify_password(old_password, current_user["password_hash"]):
        return jsonify({"error": "Incorrect current password"}), 401

    salt = bcrypt.gensalt(rounds=12)
    new_password_hash = bcrypt.hashpw(new_password.encode('utf-8'), salt).decode('utf-8')

    db.users.update_one(
        {"_id": current_user["_id"]},
        {"$set": {"password_hash": new_password_hash}}
    )

    return jsonify({"message": "Password changed successfully"}), 200
