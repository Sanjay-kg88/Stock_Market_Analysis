import os
import sys
from flask import Flask, jsonify
from flask_cors import CORS

# Add root folder to sys.path so module imports resolve cleanly
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from backend.server.database.mongodb import db
from backend.server.utils.config import Config

# Import blueprints
from backend.server.routes.auth import auth_bp
from backend.server.routes.stocks import stocks_bp
from backend.server.routes.history import history_bp
from backend.server.routes.portfolio import portfolio_bp
from backend.server.routes.watchlist import watchlist_bp
from backend.server.routes.prediction import prediction_bp
from backend.server.routes.news import news_bp
from backend.server.routes.dashboard import dashboard_bp
from backend.server.routes.ai_assistant import ai_assistant_bp
from backend.server.routes.indicators import indicators_bp
from backend.server.routes.nse import nse_bp
from backend.server.routes.market import market_bp
from backend.server.routes.ml import ml_bp

from backend.server.services.instrument_service import InstrumentService
from backend.server.services.news_service import NewsService
from backend.server.services.prediction_scheduler import PredictionScheduler
from backend.server.services.prediction_service import PredictionService
from backend.server.services.upstox_auth_service import UpstoxAuthService
from backend.server.services.upstox_client_service import UpstoxClientService
from backend.server.services.upstox_ws_service import UpstoxWebSocketService

app = Flask(__name__)

# Configure CORS to allow access from local Vite frontend
CORS(app, resources={r"/api/*": {"origins": "*"}})

# Register Blueprints
app.register_blueprint(auth_bp, url_prefix="/api/auth")
app.register_blueprint(stocks_bp, url_prefix="/api/stocks")
app.register_blueprint(history_bp, url_prefix="/api/history")
app.register_blueprint(portfolio_bp, url_prefix="/api/portfolio")
app.register_blueprint(watchlist_bp, url_prefix="/api/watchlist")
app.register_blueprint(prediction_bp, url_prefix="/api/prediction")
app.register_blueprint(news_bp, url_prefix="/api/news")
app.register_blueprint(dashboard_bp, url_prefix="/api/dashboard")
app.register_blueprint(ai_assistant_bp, url_prefix="/api/ai-assistant")
app.register_blueprint(indicators_bp, url_prefix="/api/indicators")
app.register_blueprint(nse_bp, url_prefix="/api/nse")
app.register_blueprint(market_bp, url_prefix="/api/market")
app.register_blueprint(ml_bp, url_prefix="/api/ml")


def _on_upstox_activated():
    """Activation workflow: clear outdated caches, load instruments, start WS V3 & ML scheduler."""
    UpstoxClientService.clear_cache()
    PredictionService.invalidate_cache()
    NewsService.invalidate_cache()
    UpstoxWebSocketService.clear_quotes()
    InstrumentService.ensure_loaded()
    if os.getenv("QUANTUM_DISABLE_BG_THREADS", "0") != "1":
        UpstoxWebSocketService.restart()
        PredictionScheduler.start()


UpstoxAuthService.register_activation_callback(_on_upstox_activated)


@app.route("/health", methods=["GET"])
def health_check():
    auth = UpstoxAuthService.get_status()
    ws = UpstoxWebSocketService.get_status()
    return jsonify({
        "status": "healthy",
        "database": "online" if db.db is not None else "offline",
        "upstox_status": auth.get("status"),
        "upstox_authenticated": auth.get("authenticated"),
        "websocket_status": ws.get("websocket_status"),
    }), 200


# Establish DB connection and validate Upstox credentials on startup
with app.app_context():
    db.connect()
    InstrumentService.ensure_loaded()
    if os.getenv("QUANTUM_DISABLE_BG_THREADS", "0") != "1":
        UpstoxAuthService.validate_and_activate()
        PredictionScheduler.start()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=Config.PORT, debug=True, use_reloader=False)
