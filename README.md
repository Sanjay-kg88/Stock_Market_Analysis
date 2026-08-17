# QUANTUM - Volatility Driven AI Stock Market Analysis System

An intelligent, full-stack stock analysis platform combining real-time stock quotes, technical indicator logic, Machine Learning price forecasting (Random Forest), news sentiment analysis, India VIX correlation alert triggers, portfolio transaction managers, and an interactive AI Chat Assistant. Built as an MCA Final Year Project.

---

## 🛠️ Technology Stack

* **Frontend:** React.js, Vite, Tailwind CSS v3, Axios, React Router DOM, React Hook Form, Context API, React Icons, TradingView Lightweight Charts, Framer Motion.
* **Backend:** Python, Flask (Blueprint Architecture), PyMongo (MongoDB Integration), JWT Authentication, Flask Bcrypt, Flask CORS, python-dotenv.
* **Machine Learning:** Scikit-Learn (Random Forest Regressor), Pandas, NumPy, Joblib.
* **Data Sources:** Yahoo Finance (free live quotes & history), NewsAPI (fallback news feed), local NLTK VADER sentiment lexicons.

---

## 📁 Folder Structure

```text
Stock_Market_Analysis/
├── backend/
│   ├── requirements.txt            # Python backend dependencies
│   ├── .env                       # Backend secrets and DB URI configurations
│   └── server/
│       ├── app.py                  # Main Flask App entry point
│       ├── database/
│       │   └── mongodb.py          # MongoDB client connection helper
│       ├── ml/
│       │   ├── train_model.py      # ML data pipeline, features, Random Forest trainer
│       │   └── saved_models/       # Saved serialized model joblib files
│       ├── models/
│       │   ├── user.py             # User schema and hashing hooks
│       │   ├── portfolio.py        # Portfolio transaction schema
│       │   └── watchlist.py        # Watchlist schema
│       ├── routes/
│       │   ├── auth.py             # Login, registration, settings endpoints
│       │   ├── stocks.py           # Stock profile and live search
│       │   ├── history.py          # Historical data chart series
│       │   ├── indicators.py       # SMA, RSI, MACD, support/resistance pivots
│       │   ├── portfolio.py        # Portfolio holdings CRUD mapping
│       │   ├── watchlist.py        # Watchlist CRUD mapping
│       │   ├── prediction.py       # ML predicted results and recursive forecasts
│       │   ├── news.py             # Headlines and sentiment distributions
│       │   └── ai_assistant.py     # AI Chatbot assistant endpoints
│       └── services/
│           ├── auth_service.py     # JWT token decoding and verification rules
│           ├── stock_service.py    # Yahoo Finance integrations & mock fallbacks
│           ├── indicator_service.py# Technical indicator math calculations
│           ├── india_vix_service.py# India VIX triggers and correlations
│           ├── sentiment_service.py# NLP classification and keyword fallbacks
│           ├── news_service.py     # News aggregation pipelines
│           ├── portfolio_service.py# Trades consolidations & asset weight allocations
│           ├── watchlist_service.py# Watchlist monitoring
│           ├── prediction_service.py# Multi-day recursive forecasting loop
│           └── ai_assistant_service.py# Chat parsing and financial consensus reporting
└── frontend/
    ├── package.json                # Node dependencies
    ├── index.html                  # HTML entry with preconnected Google fonts
    ├── tailwind.config.js          # Theme design configurations
    ├── postcss.config.js           # PostCSS configuration
    ├── .env                        # Frontend environment endpoints
    └── src/
        ├── App.jsx                 # Context wrappers (Auth, Theme, Stock)
        ├── main.jsx                # Router mount
        ├── index.css               # Scrollbar and custom theme variables
        ├── context/
        │   ├── AuthContext.jsx     # User auth provider
        │   ├── ThemeContext.jsx    # Visual dark/light theme manager
        │   └── StockContext.jsx    # Active ticker data sync
        ├── utils/
        │   └── api.js              # Axios config and JWT header interceptor
        ├── services/
        │   ├── authService.js      # Auth API endpoints mapping
        │   ├── stockService.js     # Stock search and profile APIs
        │   ├── historyService.js   # Chart historical data APIs
        │   ├── portfolioService.js # Positions transactions APIs
        │   ├── watchlistService.js # Watchlist monitoring APIs
        │   ├── predictionService.js# ML prediction queries
        │   ├── indicatorService.js # Indicators calculations
        │   ├── dashboardService.js # Major indices and movers API
        │   ├── newsService.js      # Sentiment news headlines API
        │   └── aiAssistantService.js# Chatbot query APIs
        ├── routes/
        │   ├── ProtectedRoute.jsx  # Auth route guard
        │   └── AppRoutes.jsx       # Route mapper
        ├── layouts/
        │   ├── Navbar.jsx          # Autocomplete search bar header
        │   ├── Sidebar.jsx         # Sidebar navigation links
        │   ├── Footer.jsx          # Project metadata info
        │   └── Layout.jsx          # Consolidated screen grid wrapper
        └── pages/
            ├── Login/Login.jsx     # React Hook Form login screen
            ├── Register/Register.jsx# React Hook Form register screen
            ├── Dashboard/Dashboard.jsx# Indices overview, Movers, summaries
            ├── Stocks/Stocks.jsx   # Candlestick chart and indicators panels
            ├── Portfolio/Portfolio.jsx# Consolidated holdings and ROI progress trackers
            ├── Watchlist/Watchlist.jsx# Items listing and removals table
            ├── Prediction/Prediction.jsx# SVG line forecasting graph
            ├── News/News.jsx       # Sentiment distributions and news feeds
            ├── AIAssistant/AIAssistant.jsx# Chat balloons and parsed reporting
            └── Profile/Profile.jsx # Password and setting configurations
```

---

## 📈 System Architectural Diagrams

### 1. High-Level Architecture Diagram
```mermaid
graph TD
    User([Trader / User]) -->|Interacts| UI[React.js Frontend]
    UI -->|HTTP Requests| API_Gateway[Flask REST API Server]
    
    subgraph Backend [Flask Blueprint Architecture]
        API_Gateway --> Auth[Auth Controller]
        API_Gateway --> Stocks[Stock Controller]
        API_Gateway --> ML[Prediction Controller]
        API_Gateway --> Chat[Chat Controller]
        
        Auth --> AuthService[Auth Service]
        Stocks --> StockService[Stock Service]
        Stocks --> IndicatorService[Indicator Service]
        Stocks --> VixService[India VIX Service]
        ML --> PredictionService[Prediction Service]
        Chat --> AssistantService[AI Assistant Service]
    end
    
    subgraph Data & ML Layers
        StockService -->|Queries| YF[Yahoo Finance API]
        StockService -->|Fail-safe| MockDB[Fallback Mock Generator]
        PredictionService -->|Loads| RF[Saved Random Forest Model]
        AuthService -->|Saves/Reads| Mongo[(MongoDB database)]
    end
```

### 2. Conceptual Database Entity-Relationship (ER) Diagram
```mermaid
erDiagram
    users {
        ObjectId id PK
        string username
        string email
        string password_hash
        datetime created_at
        object settings
    }
    portfolio {
        ObjectId id PK
        ObjectId user_id FK
        string symbol
        double shares
        double buy_price
        string sector
        datetime purchase_date
    }
    watchlist {
        ObjectId id PK
        ObjectId user_id FK
        string symbol
        datetime added_at
    }
    predictions {
        ObjectId id PK
        string symbol
        double predicted_price
        string trend
        double confidence
        datetime trained_at
    }
    users ||--o{ portfolio : owns
    users ||--o{ watchlist : tracks
```

### 3. Use Case Diagram
```mermaid
leftToRightDirection
actor Trader as User
actor API as "Yahoo Finance"

rectangle System {
    usecase "Register & Login" as UC1
    usecase "Search Ticker" as UC2
    usecase "View Technical Indicators" as UC3
    usecase "Trade Stock (Buy/Sell)" as UC4
    usecase "View ML 5-Day Forecast" as UC5
    usecase "Read Sentiments & News" as UC6
    usecase "Chat with AI Robo-Advisor" as UC7
}

User --> UC1
User --> UC2
User --> UC3
User --> UC4
User --> UC5
User --> UC6
User --> UC7

UC2 --> API
UC3 --> API
UC5 --> API
UC6 --> API
```

### 4. Interactive Data Flow Sequence Diagram
```mermaid
sequenceDiagram
    autonumber
    actor User as Trader
    participant UI as React Frontend
    participant Route as Flask Router
    participant Service as Stock/Indicator Service
    participant YF as Yahoo Finance API

    User->>UI: Input Ticker Search (e.g. RELIANCE.NS)
    UI->>Route: GET /api/stocks/profile/RELIANCE.NS
    Route->>Service: Query profile & history details
    alt Web API operational
        Service->>YF: Fetch profile quotes & 60d daily bars
        YF-->>Service: Return price series
    else API Throttled (429 Error)
        Service-->>Service: Trigger fail-safe mock walk generator
    end
    Service->>Route: Return compiled datasets
    Route-->>UI: Serve JSON payload
    UI->>User: Render candlestick graphs, RSI alerts & MACD crossover badges
```

---

## 🛠️ Installation & Setup Guide

### Prerequisites
1. **Python 3.10+** installed.
2. **Node.js v18+** installed.
3. **MongoDB** instance running locally (`mongodb://localhost:27017`) or a MongoDB Atlas connection.

### Step 1: Clone the Repository & Configure Environment
1. Navigate to the project root directory.
2. Configure environment variables in `backend/.env`:
   ```env
   PORT=5000
   MONGO_URI=mongodb://localhost:27017/stock_market_platform
   JWT_SECRET_KEY=quantum_trading_terminal_jwt_secret_key_192837465
   JWT_EXPIRY_DAYS=7
   NEWS_API_KEY=
   ```
3. Configure environment variables in `frontend/.env`:
   ```env
   VITE_API_URL=http://localhost:5000/api
   ```

### Step 2: Set Up Backend Services
1. Open a terminal and navigate to the backend folder:
   ```bash
   cd backend
   ```
2. Create and activate a Python virtual environment:
   ```bash
   python -m venv venv
   # On Windows (PowerShell):
   .\venv\Scripts\Activate.ps1
   # On macOS/Linux:
   source venv/bin/activate
   ```
3. Install backend packages:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the development server:
   ```bash
   python server/app.py
   ```
   *The backend server will launch at `http://localhost:5000`.*

### Step 3: Set Up Frontend React App
1. Open a new terminal and navigate to the frontend folder:
   ```bash
   cd frontend
   ```
2. Install npm node packages:
   ```bash
   npm install
   ```
3. Run the development Vite server:
   ```bash
   npm run dev
   ```
   *The frontend platform will load at `http://localhost:5173`.*

---

## 📜 API Documentation

### Authentication (`/api/auth`)
* `POST /register`: Registers a user credentials. Body: `{"username", "email", "password"}`.
* `POST /login`: Validates credentials, issues JWT. Body: `{"email", "password"}`.
* `GET /me`: Fetches profile of the active token user. Requires Authorization Header.
* `PUT /settings`: Updates visual preferences (theme, currency). Body: `{"settings": {...}}`.
* `PUT /change-password`: Updates password. Body: `{"old_password", "new_password"}`.

### Market & Stock Data (`/api/stocks`, `/api/history`, `/api/indicators`)
* `GET /stocks/search?q=<query>`: Filters ticker symbols list.
* `GET /stocks/profile/<symbol>`: Returns profile and live quotes summary.
* `GET /history/<symbol>?timeframe=<TF>`: Serves daily/intraday OHLC chart series.
* `GET /indicators/<symbol>`: Computes SMA, RSI, MACD convergence and pivot point support/resistance channels.

### Trading Portfolio (`/api/portfolio`)
* `GET /portfolio/summary`: Compiles trades, live ROI values, and asset distributions.
* `POST /portfolio/buy`: Registers a purchase transaction. Body: `{"symbol", "shares", "buy_price"}`.
* `POST /portfolio/sell`: Registers a sale transaction. Body: `{"symbol", "shares"}`.

### AI Predictions & Chat Assistant (`/api/prediction`, `/api/ai-assistant`)
* `GET /prediction/<symbol>`: Loads Random Forest model outputs and recursive 5-day forecasts.
* `POST /ai-assistant/chat`: Interacts with robo-advisor agent. Body: `{"message": "Should I buy Reliance?"}`.
