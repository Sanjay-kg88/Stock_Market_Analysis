import os
import pandas as pd
import numpy as np
import joblib
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_percentage_error
from backend.server.services.stock_service import StockService

# Define directory for saved models
MODELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "saved_models")
os.makedirs(MODELS_DIR, exist_ok=True)

def engineer_features(df):
    """
    Creates technical features from standard OHLC history.
    """
    df = df.copy()
    
    # 1. Price Returns & Lags
    df['returns'] = df['Close'].pct_change()
    df['lag_1'] = df['returns'].shift(1)
    df['lag_2'] = df['returns'].shift(2)
    df['lag_3'] = df['returns'].shift(3)
    df['lag_4'] = df['returns'].shift(4)
    df['lag_5'] = df['returns'].shift(5)
    
    # 2. Moving Average Ratios
    df['SMA_10'] = df['Close'].rolling(window=10).mean()
    df['SMA_30'] = df['Close'].rolling(window=30).mean()
    df['SMA_ratio_10_30'] = df['SMA_10'] / (df['SMA_30'] + 1e-10)
    df['close_to_sma10'] = df['Close'] / (df['SMA_10'] + 1e-10)
    
    # 3. Volatility (rolling std dev of returns over 10 days)
    df['volatility_10'] = df['returns'].rolling(window=10).std()
    
    # 4. Momentum (RSI estimate)
    delta = df['Close'].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(window=14).mean()
    avg_loss = loss.rolling(window=14).mean()
    rs = avg_gain / (avg_loss + 1e-10)
    df['RSI_14'] = 100 - (100 / (1 + rs))
    
    # Target: Tomorrow's close price
    df['target'] = df['Close'].shift(-1)
    
    # Drop rows with NaNs (which arise due to lags and shift)
    df = df.dropna()
    return df

def train_stock_model(symbol):
    """
    Fetches 5 years of stock data, engineers features, trains model,
    saves it to disk, and returns evaluation metrics.
    """
    print(f"Starting ML training for {symbol}...")
    try:
        # Fetch history via stock_service (which handles fallback generation automatically!)
        history_res = StockService.get_stock_history(symbol, "5Y")
        
        # Convert list of dicts to DataFrame
        df = pd.DataFrame(history_res["data"])
        if df.empty:
            raise ValueError("No historical series fetched to train model.")
            
        df = df.rename(columns={
            'open': 'Open', 'high': 'High', 'low': 'Low', 
            'close': 'Close', 'volume': 'Volume', 'time': 'Date'
        })
        
        # Engineer features
        data_feeds = engineer_features(df)
        if len(data_feeds) < 40:
            raise ValueError("Insufficient features generated due to limited dates.")
            
        # Define features and target
        feature_cols = [
            'lag_1', 'lag_2', 'lag_3', 'lag_4', 'lag_5', 
            'SMA_ratio_10_30', 'close_to_sma10', 'volatility_10', 'RSI_14'
        ]
        
        X = data_feeds[feature_cols]
        y = data_feeds['target']
        
        # Train-Test Split (Chronological split is better for time-series)
        split_idx = int(len(data_feeds) * 0.8)
        X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
        y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]
        
        # Model definition
        model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
        model.fit(X_train, y_train)
        
        # Evaluate
        predictions = model.predict(X_test)
        mape = mean_absolute_percentage_error(y_test, predictions)
        r2 = model.score(X_test, y_test)
        
        # Retrain on full data to capture latest trends
        model.fit(X, y)
        
        # Save model details
        model_filename = os.path.join(MODELS_DIR, f"{symbol.upper()}_rf_model.joblib")
        metadata = {
            "symbol": symbol.upper(),
            "feature_columns": feature_cols,
            "mape": float(mape),
            "r2": float(r2),
            "trained_at": pd.Timestamp.now().isoformat(),
            "last_close": float(df['Close'].iloc[-1])
        }
        
        # Save model & metadata
        joblib.dump({"model": model, "metadata": metadata}, model_filename)
        print(f"Model saved successfully for {symbol} to {model_filename}. MAPE: {mape:.4f}")
        return metadata
        
    except Exception as e:
        print(f"Error training model for {symbol}: {str(e)}")
        raise e

if __name__ == "__main__":
    train_stock_model("RELIANCE.NS")
