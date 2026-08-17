import sys
import os
from flask import Flask, jsonify
from flask_cors import CORS

# Add root folder to sys.path so we can import modules correctly
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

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

app = Flask(__name__)

# Configure CORS to allow access from local Vite frontend
CORS(app, resources={r"/api/*": {"origins": "*"}})

# Register Blueprints
app.register_blueprint(auth_bp, url_prefix='/api/auth')
app.register_blueprint(stocks_bp, url_prefix='/api/stocks')
app.register_blueprint(history_bp, url_prefix='/api/history')
app.register_blueprint(portfolio_bp, url_prefix='/api/portfolio')
app.register_blueprint(watchlist_bp, url_prefix='/api/watchlist')
app.register_blueprint(prediction_bp, url_prefix='/api/prediction')
app.register_blueprint(news_bp, url_prefix='/api/news')
app.register_blueprint(dashboard_bp, url_prefix='/api/dashboard')
app.register_blueprint(ai_assistant_bp, url_prefix='/api/ai-assistant')
app.register_blueprint(indicators_bp, url_prefix='/api/indicators')

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        "status": "healthy",
        "database": "online" if db.db is not None else "offline"
    }), 200

# Establish DB connection prior to running server
with app.app_context():
    db.connect()

if __name__ == '__main__':
    # Run the server on configured PORT
    app.run(host='0.0.0.0', port=Config.PORT, debug=True)
