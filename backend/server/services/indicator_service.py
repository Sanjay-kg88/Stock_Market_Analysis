import pandas as pd
import numpy as np
from backend.server.services.stock_service import StockService

class IndicatorService:
    @staticmethod
    def calculate_indicators(symbol, history_data=None):
        """
        Calculates indicators for a given stock.
        Can receive history_data directly as a list of dicts, or fetch it.
        """
        try:
            if history_data is None:
                # Fetch 6 months of daily data using StockService
                history_res = StockService.get_stock_history(symbol, "6M")
                
                # Convert list of dicts to DataFrame
                df = pd.DataFrame(history_res["data"])
                if df.empty:
                    return {"error": f"No data found to compute indicators for {symbol}"}, 404
                
                df = df.rename(columns={
                    'open': 'Open', 'high': 'High', 'low': 'Low', 
                    'close': 'Close', 'volume': 'Volume', 'time': 'Date'
                })
                df.set_index('Date', inplace=True)
            else:
                # Convert list of dicts to DataFrame
                df = pd.DataFrame(history_data)
                if df.empty:
                    return {"error": "History data list is empty"}, 400
                # Map fields to yfinance style if necessary
                if 'open' in df.columns:
                    df = df.rename(columns={
                        'open': 'Open', 'high': 'High', 'low': 'Low', 
                        'close': 'Close', 'volume': 'Volume', 'time': 'Date'
                    })
                if 'Date' in df.columns:
                    df.set_index('Date', inplace=True)
            
            # 1. Simple Moving Averages
            df['SMA_20'] = df['Close'].rolling(window=20).mean()
            df['SMA_50'] = df['Close'].rolling(window=50).mean()
            df['SMA_100'] = df['Close'].rolling(window=100).mean()
            df['SMA_200'] = df['Close'].rolling(window=200).mean()
            
            # 2. Exponential Moving Averages
            df['EMA_12'] = df['Close'].ewm(span=12, adjust=False).mean()
            df['EMA_26'] = df['Close'].ewm(span=26, adjust=False).mean()
            df['EMA_20'] = df['Close'].ewm(span=20, adjust=False).mean()
            df['EMA_50'] = df['Close'].ewm(span=50, adjust=False).mean()
            df['EMA_200'] = df['Close'].ewm(span=200, adjust=False).mean()
            
            # 3. Relative Strength Index (RSI - 14)
            delta = df['Close'].diff()
            gain = delta.clip(lower=0)
            loss = -delta.clip(upper=0)
            avg_gain = gain.rolling(window=14).mean()
            avg_loss = loss.rolling(window=14).mean()
            rs = avg_gain / (avg_loss + 1e-10)
            df['RSI'] = 100 - (100 / (1 + rs))

            # Stochastic RSI
            rsi_min = df['RSI'].rolling(window=14).min()
            rsi_max = df['RSI'].rolling(window=14).max()
            df['Stoch_RSI'] = (df['RSI'] - rsi_min) / (rsi_max - rsi_min + 1e-10)
            
            # 4. MACD (Moving Average Convergence Divergence)
            df['MACD'] = df['EMA_12'] - df['EMA_26']
            df['MACD_Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
            df['MACD_Hist'] = df['MACD'] - df['MACD_Signal']
            
            # 5. Bollinger Bands (20 period, 2 std dev)
            df['BB_Middle'] = df['Close'].rolling(window=20).mean()
            df['BB_Std'] = df['Close'].rolling(window=20).std()
            df['BB_Upper'] = df['BB_Middle'] + (2 * df['BB_Std'])
            df['BB_Lower'] = df['BB_Middle'] - (2 * df['BB_Std'])
            
            # 6. VWAP (Volume Weighted Average Price)
            typical_price = (df['High'] + df['Low'] + df['Close']) / 3.0
            tp_volume = typical_price * df['Volume']
            df['VWAP'] = tp_volume.cumsum() / (df['Volume'].cumsum() + 1e-10)
            
            # 7. ATR (Average True Range)
            high_low = df['High'] - df['Low']
            high_close_prev = (df['High'] - df['Close'].shift(1)).abs()
            low_close_prev = (df['Low'] - df['Close'].shift(1)).abs()
            tr = pd.concat([high_low, high_close_prev, low_close_prev], axis=1).max(axis=1)
            df['ATR'] = tr.rolling(window=14).mean()
            
            # 8. ADX (Average Directional Index)
            up_move = df['High'] - df['High'].shift(1)
            down_move = df['Low'].shift(1) - df['Low']
            
            pos_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
            neg_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)
            
            tr_smoothed = tr.rolling(window=14).mean()
            pos_di = 100 * (pd.Series(pos_dm, index=df.index).rolling(window=14).mean() / (tr_smoothed + 1e-10))
            neg_di = 100 * (pd.Series(neg_dm, index=df.index).rolling(window=14).mean() / (tr_smoothed + 1e-10))
            
            dx = 100 * (pos_di - neg_di).abs() / (pos_di + neg_di + 1e-10)
            df['ADX'] = dx.rolling(window=14).mean()
            
            # 9. CCI (Commodity Channel Index)
            tp = (df['High'] + df['Low'] + df['Close']) / 3.0
            tp_sma = tp.rolling(window=20).mean()
            tp_mad = tp.rolling(window=20).apply(lambda x: np.abs(x - x.mean()).mean(), raw=True)
            df['CCI'] = (tp - tp_sma) / (0.015 * tp_mad + 1e-10)
            
            # 10. ROC (Rate of Change)
            df['ROC'] = 100 * (df['Close'] - df['Close'].shift(12)) / (df['Close'].shift(12) + 1e-10)
            
            # 11. OBV (On-Balance Volume)
            df['OBV'] = (np.sign(df['Close'].diff()) * df['Volume']).fillna(0).cumsum()
            
            # 12. CMF (Chaikin Money Flow)
            mf_multiplier = ((df['Close'] - df['Low']) - (df['High'] - df['Close'])) / (df['High'] - df['Low'] + 1e-10)
            mf_volume = mf_multiplier * df['Volume']
            df['CMF'] = mf_volume.rolling(window=20).sum() / (df['Volume'].rolling(window=20).sum() + 1e-10)
            
            # 13. MFI (Money Flow Index)
            tp_diff = tp.diff()
            pos_mf = np.where(tp_diff > 0, tp * df['Volume'], 0.0)
            neg_mf = np.where(tp_diff < 0, tp * df['Volume'], 0.0)
            
            pos_mf_sum = pd.Series(pos_mf, index=df.index).rolling(window=14).sum()
            neg_mf_sum = pd.Series(neg_mf, index=df.index).rolling(window=14).sum()
            
            m_ratio = pos_mf_sum / (neg_mf_sum + 1e-10)
            df['MFI'] = 100 - (100 / (1 + m_ratio))
            
            # 14. Williams %R
            high_14 = df['High'].rolling(window=14).max()
            low_14 = df['Low'].rolling(window=14).min()
            df['Williams_R'] = -100 * (high_14 - df['Close']) / (high_14 - low_14 + 1e-10)
            
            # 15. Momentum
            df['Momentum'] = df['Close'] - df['Close'].shift(10)
            
            # 16. Ichimoku
            df['Ichimoku_Conv'] = (df['High'].rolling(window=9).max() + df['Low'].rolling(window=9).min()) / 2.0
            df['Ichimoku_Base'] = (df['High'].rolling(window=26).max() + df['Low'].rolling(window=26).min()) / 2.0

            # 17. Support and Resistance Levels (using high/low of last 30 periods)
            recent_data = df.tail(30)
            max_high = float(recent_data['High'].max())
            min_low = float(recent_data['Low'].min())
            
            # Pivot points calculation (Standard)
            last_row = df.iloc[-1]
            p_high = float(last_row['High'])
            p_low = float(last_row['Low'])
            p_close = float(last_row['Close'])
            
            pivot = (p_high + p_low + p_close) / 3.0
            r1 = (2.0 * pivot) - p_low
            s1 = (2.0 * pivot) - p_high
            r2 = pivot + (p_high - p_low)
            s2 = pivot - (p_high - p_low)
            
            # 18. Fibonacci Retracement Levels
            total_high = float(df['High'].max())
            total_low = float(df['Low'].min())
            diff = total_high - total_low
            
            fib_levels = {
                "0%": round(total_low, 2),
                "23.6%": round(total_low + 0.236 * diff, 2),
                "38.2%": round(total_low + 0.382 * diff, 2),
                "50.0%": round(total_low + 0.500 * diff, 2),
                "61.8%": round(total_low + 0.618 * diff, 2),
                "78.6%": round(total_low + 0.786 * diff, 2),
                "100%": round(total_high, 2)
            }
            
            # Extract last values for indicators
            last_val = df.iloc[-1]
            close_price = last_val['Close']
            
            # 19. Consolidated Buy/Sell Signal Generation
            signals = []
            buy_score = 0
            sell_score = 0
            
            # RSI Analysis
            current_rsi = last_val['RSI']
            if not np.isnan(current_rsi):
                if current_rsi < 30:
                    signals.append("RSI is Oversold (<30) - Bullish reversal potential")
                    buy_score += 2
                elif current_rsi > 70:
                    signals.append("RSI is Overbought (>70) - Bearish reversal potential")
                    sell_score += 2
                elif current_rsi < 45:
                    signals.append("RSI is moderately low - Mild bullish momentum")
                    buy_score += 0.5
                elif current_rsi > 55:
                    signals.append("RSI is moderately high - Mild bearish momentum")
                    sell_score += 0.5
                    
            # MACD Analysis
            macd = last_val['MACD']
            signal = last_val['MACD_Signal']
            if not (np.isnan(macd) or np.isnan(signal)):
                if macd > signal:
                    signals.append("MACD Line is above Signal Line - Bullish crossover momentum")
                    buy_score += 1.5
                else:
                    signals.append("MACD Line is below Signal Line - Bearish crossover momentum")
                    sell_score += 1.5
                    
            # Bollinger Bands Analysis
            bb_upper = last_val['BB_Upper']
            bb_lower = last_val['BB_Lower']
            if not (np.isnan(bb_upper) or np.isnan(bb_lower)):
                if close_price <= bb_lower:
                    signals.append("Price touches lower Bollinger Band - Potential bounce/oversold")
                    buy_score += 1.5
                elif close_price >= bb_upper:
                    signals.append("Price touches upper Bollinger Band - Potential pullback/overbought")
                    sell_score += 1.5

            # CMF Analysis
            cmf = last_val['CMF']
            if not np.isnan(cmf):
                if cmf > 0.1:
                    signals.append("CMF indicates solid institutional accumulation flows")
                    buy_score += 1.0
                elif cmf < -0.1:
                    signals.append("CMF indicates institutional distribution pressure")
                    sell_score += 1.0
                    
            # Moving Averages Crossover
            sma_20 = last_val['SMA_20']
            sma_50 = last_val['SMA_50']
            if not (np.isnan(sma_20) or np.isnan(sma_50)):
                if sma_20 > sma_50:
                    signals.append("Short-term SMA (20) is above Medium-term SMA (50) - Bullish crossover")
                    buy_score += 1.0
                else:
                    signals.append("Short-term SMA (20) is below Medium-term SMA (50) - Bearish crossover")
                    sell_score += 1.0

            # ADX Volatility Strength
            adx = last_val['ADX']
            if not np.isnan(adx):
                if adx > 25:
                    signals.append(f"ADX strength indicates a strong prevailing trend ({adx:.1f})")
                else:
                    signals.append(f"ADX indicates range-bound consolidation ({adx:.1f})")

            # Final Action Recommendation
            total_points = buy_score + sell_score
            if total_points == 0:
                recommendation = "HOLD"
                confidence = 50.0
            else:
                buy_ratio = buy_score / total_points
                if buy_ratio >= 0.80:
                    recommendation = "STRONG BUY"
                    confidence = round(buy_ratio * 100, 1)
                elif buy_ratio >= 0.60:
                    recommendation = "BUY"
                    confidence = round(buy_ratio * 100, 1)
                elif buy_ratio <= 0.20:
                    recommendation = "STRONG SELL"
                    confidence = round((1 - buy_ratio) * 100, 1)
                elif buy_ratio <= 0.40:
                    recommendation = "SELL"
                    confidence = round((1 - buy_ratio) * 100, 1)
                else:
                    recommendation = "HOLD"
                    confidence = round((1 - abs(buy_ratio - 0.5)) * 100, 1)

            # Targets & Ranges using ATR (fallback ATR to 2% of price if NaN)
            atr_val = last_val['ATR'] if not np.isnan(last_val['ATR']) else (close_price * 0.02)
            
            entry_low = round(close_price * 0.985, 2)
            entry_high = round(close_price * 1.01, 2)
            
            if "BUY" in recommendation:
                stop_loss = round(close_price - (2.0 * atr_val), 2)
                target_1 = round(close_price + (2.0 * atr_val), 2)
                target_2 = round(close_price + (4.0 * atr_val), 2)
                expected_return = round(((target_2 - close_price) / close_price) * 100, 1)
            elif "SELL" in recommendation:
                stop_loss = round(close_price + (2.0 * atr_val), 2)
                target_1 = round(close_price - (2.0 * atr_val), 2)
                target_2 = round(close_price - (4.0 * atr_val), 2)
                expected_return = round(((close_price - target_2) / close_price) * 100, 1)
            else:
                stop_loss = round(close_price - (1.5 * atr_val), 2)
                target_1 = round(close_price + (1.5 * atr_val), 2)
                target_2 = round(close_price + (3.0 * atr_val), 2)
                expected_return = round(((target_1 - close_price) / close_price) * 100, 1)

            # Package output indicators for latest day
            indicator_summary = {
                "close_price": round(float(close_price), 2),
                "indicators": {
                    "SMA_20": round(float(last_val['SMA_20']), 2) if not np.isnan(last_val['SMA_20']) else None,
                    "SMA_50": round(float(last_val['SMA_50']), 2) if not np.isnan(last_val['SMA_50']) else None,
                    "SMA_100": round(float(last_val['SMA_100']), 2) if not np.isnan(last_val['SMA_100']) else None,
                    "SMA_200": round(float(last_val['SMA_200']), 2) if not np.isnan(last_val['SMA_200']) else None,
                    "EMA_20": round(float(last_val['EMA_20']), 2) if not np.isnan(last_val['EMA_20']) else None,
                    "EMA_50": round(float(last_val['EMA_50']), 2) if not np.isnan(last_val['EMA_50']) else None,
                    "EMA_200": round(float(last_val['EMA_200']), 2) if not np.isnan(last_val['EMA_200']) else None,
                    "RSI": round(float(last_val['RSI']), 2) if not np.isnan(last_val['RSI']) else None,
                    "Stoch_RSI": round(float(last_val['Stoch_RSI']), 2) if not np.isnan(last_val['Stoch_RSI']) else None,
                    "MACD": round(float(last_val['MACD']), 2) if not np.isnan(last_val['MACD']) else None,
                    "MACD_Signal": round(float(last_val['MACD_Signal']), 2) if not np.isnan(last_val['MACD_Signal']) else None,
                    "MACD_Hist": round(float(last_val['MACD_Hist']), 2) if not np.isnan(last_val['MACD_Hist']) else None,
                    "BB_Upper": round(float(last_val['BB_Upper']), 2) if not np.isnan(last_val['BB_Upper']) else None,
                    "BB_Middle": round(float(last_val['BB_Middle']), 2) if not np.isnan(last_val['BB_Middle']) else None,
                    "BB_Lower": round(float(last_val['BB_Lower']), 2) if not np.isnan(last_val['BB_Lower']) else None,
                    "VWAP": round(float(last_val['VWAP']), 2) if not np.isnan(last_val['VWAP']) else None,
                    "ADX": round(float(last_val['ADX']), 2) if not np.isnan(last_val['ADX']) else None,
                    "ATR": round(float(last_val['ATR']), 2) if not np.isnan(last_val['ATR']) else None,
                    "CCI": round(float(last_val['CCI']), 2) if not np.isnan(last_val['CCI']) else None,
                    "ROC": round(float(last_val['ROC']), 2) if not np.isnan(last_val['ROC']) else None,
                    "OBV": round(float(last_val['OBV']), 2) if not np.isnan(last_val['OBV']) else None,
                    "CMF": round(float(last_val['CMF']), 2) if not np.isnan(last_val['CMF']) else None,
                    "MFI": round(float(last_val['MFI']), 2) if not np.isnan(last_val['MFI']) else None,
                    "Williams_R": round(float(last_val['Williams_R']), 2) if not np.isnan(last_val['Williams_R']) else None,
                    "Momentum": round(float(last_val['Momentum']), 2) if not np.isnan(last_val['Momentum']) else None,
                    "Ichimoku_Conv": round(float(last_val['Ichimoku_Conv']), 2) if not np.isnan(last_val['Ichimoku_Conv']) else None,
                    "Ichimoku_Base": round(float(last_val['Ichimoku_Base']), 2) if not np.isnan(last_val['Ichimoku_Base']) else None
                },
                "levels": {
                    "support_30d": round(min_low, 2),
                    "resistance_30d": round(max_high, 2),
                    "pivot_points": {
                        "PP": round(pivot, 2),
                        "R1": round(r1, 2),
                        "S1": round(s1, 2),
                        "R2": round(r2, 2),
                        "S2": round(s2, 2)
                    },
                    "fibonacci_retracement": fib_levels
                },
                "signal": {
                    "recommendation": recommendation,
                    "confidence": confidence,
                    "entry_range": f"₹{entry_low} - ₹{entry_high}",
                    "stop_loss": stop_loss,
                    "target_1": target_1,
                    "target_2": target_2,
                    "expected_return": expected_return,
                    "reasons": signals
                }
            }
            
            return indicator_summary
            
        except Exception as e:
            return {"error": f"Failed to calculate indicators for {symbol}: {str(e)}"}, 500
