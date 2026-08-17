import jwt
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify
from backend.server.database.mongodb import db
from backend.server.models.user import User
from backend.server.utils.config import Config

class AuthService:
    @staticmethod
    def generate_token(user_id):
        try:
            payload = {
                'exp': datetime.utcnow() + timedelta(days=Config.JWT_EXPIRY_DAYS),
                'iat': datetime.utcnow(),
                'sub': str(user_id)
            }
            return jwt.encode(
                payload,
                Config.JWT_SECRET_KEY,
                algorithm='HS256'
            )
        except Exception as e:
            return str(e)

    @staticmethod
    def decode_token(token):
        try:
            payload = jwt.decode(token, Config.JWT_SECRET_KEY, algorithms=['HS256'])
            return payload['sub']
        except jwt.ExpiredSignatureError:
            return 'Signature expired. Please log in again.'
        except jwt.InvalidTokenError:
            return 'Invalid token. Please log in again.'

    @staticmethod
    def register_user(username, email, password):
        if db.users is None:
            return {"error": "Database is offline. Registration unavailable."}, 503
            
        # Check if user already exists
        if db.users.find_one({"email": email.strip().lower()}):
            return {"error": "Email already registered"}, 400
        if db.users.find_one({"username": username.strip()}):
            return {"error": "Username already exists"}, 400

        # Create user document
        user_doc = User.create_user_document(username, email, password)
        result = db.users.insert_one(user_doc)
        
        # Fetch created user
        new_user = db.users.find_one({"_id": result.inserted_id})
        token = AuthService.generate_token(new_user["_id"])
        
        return {
            "message": "User registered successfully",
            "token": token,
            "user": User.serialize_user(new_user)
        }, 201

    @staticmethod
    def login_user(email, password):
        if db.users is None:
            return {"error": "Database is offline. Login unavailable."}, 503

        # Find user by email
        user_doc = db.users.find_one({"email": email.strip().lower()})
        if not user_doc:
            return {"error": "Invalid email or password"}, 401
            
        # Verify password
        if not User.verify_password(password, user_doc["password_hash"]):
            return {"error": "Invalid email or password"}, 401
            
        token = AuthService.generate_token(user_doc["_id"])
        
        return {
            "message": "Login successful",
            "token": token,
            "user": User.serialize_user(user_doc)
        }, 200

# Decorator to protect routes
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        # Check Authorization header
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                token = auth_header.split(" ")[1] # Bearer <token>
            except IndexError:
                return jsonify({"error": "Bearer token malformed"}), 401

        if not token:
            return jsonify({"error": "Token is missing"}), 401

        user_id = AuthService.decode_token(token)
        if isinstance(user_id, str) and ('expired' in user_id or 'Invalid' in user_id):
            return jsonify({"error": user_id}), 401

        # Check user exists
        if db.users is None:
            return jsonify({"error": "Database is offline"}), 503
            
        from bson import ObjectId
        current_user = db.users.find_one({"_id": ObjectId(user_id)})
        if not current_user:
            return jsonify({"error": "User not found"}), 401

        return f(current_user, *args, **kwargs)
        
    return decorated
