from flask import Blueprint, jsonify
from backend.server.services.auth_service import token_required
from backend.server.services.dashboard_service import DashboardService
from backend.server.services.india_vix_service import IndiaVixService

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/overview', methods=['GET'])
def get_overview():
    results = DashboardService.get_market_overview()
    return jsonify(results), 200

@dashboard_bp.route('/vix', methods=['GET'])
def get_vix_analytics():
    results = IndiaVixService.get_vix_full_analytics()
    return jsonify(results), 200

@dashboard_bp.route('/notifications', methods=['GET'])
@token_required
def get_notifications(current_user):
    user_id = current_user["_id"]
    results = DashboardService.get_system_notifications(user_id)
    return jsonify(results), 200
