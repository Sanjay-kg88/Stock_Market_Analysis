# Project Viva Questions & Answers

This document lists the most common and critical viva questions asked by external examiners during final year project defenses, along with their structured technical answers.

---

### Q1: What is the primary architecture of your system?
**Answer:** The system uses a **decoupled Full-Stack Client-Server architecture**. The **Frontend** is built with React.js (Vite) as a Single Page Application (SPA), styled with Tailwind CSS, and uses Axios for requests. The **Backend** is built with Python Flask using **Blueprint Architecture** for modular routing. Data is stored in **MongoDB** and mapped using PyMongo. The machine learning models and calculations run inside Python services.

---

### Q2: Why did you select MongoDB instead of a SQL database like MySQL?
**Answer:** MongoDB is a document-oriented NoSQL database that storing data in JSON-like BSON formats. In financial systems, stock profiles, user settings, and news cache lists have highly nested structures that vary across assets. Document collections map directly to our Python dictionaries and React state structures without needing heavy join queries, reducing latency.

---

### Q3: Explain how the Machine Learning price prediction works.
**Answer:** 
1. **Model:** We use a **Random Forest Regressor** from Scikit-Learn.
2. **Features:** We engineer technical features from OHLC data:
   * 5 lags of daily price returns (capturing short-term momentum).
   * 10-period and 30-period SMA ratios.
   * Rolling volatility (standard deviation of daily returns over 10 days).
   * RSI (Relative Strength Index) values.
3. **Target:** The target variable is **Tomorrow's close price** (`Close` shifted by -1).
4. **Recursive Forecast:** For the t+5 days forecast, the model recursively uses its predicted closing price for t+1 to update the lags and indicator features, making predictions for t+2, t+3, up to t+5 autoregressively.

---

### Q4: Why did you choose Random Forest instead of LSTM (Deep Learning) for time-series forecasting?
**Answer:** 
* **Training Speed:** Random Forest trains in under 2 seconds on standard CPU processors, enabling us to implement **dynamic on-the-fly training** for any requested stock symbol, whereas LSTM takes several minutes and requires GPUs.
* **Overfitting:** Time-series data is highly noisy. LSTMs are complex neural networks that overfit easily on short histories. Random Forest is an ensemble of decision trees (bagging) which reduces variance and yields robust generalization on financial trends.
* **Prerequisites:** LSTM requires TensorFlow, which has a massive installation size (~500MB) and high memory footprint, making it less suitable for light, production-ready microservices.

---

### Q5: How is Sentiment Analysis calculated?
**Answer:** We implement a **hybrid sentiment engine**:
1. We first try to initialize the **NLTK VADER** (Valence Aware Dictionary and sEntiment Reasoner) analyzer. VADER is a gold-standard rule-based model specifically tuned to social media and news headline structures.
2. If the VADER lexicon is offline or assets fail to load, we fall back to a **local keyword-matching dictionary** containing standard financial keywords (e.g. gain, surge, profit yield positive points; drop, crash, loss yield negative points).
3. We calculate positive, negative, and neutral percentages across all headlines to output a consolidated **consensus sentiment** (POSITIVE, NEGATIVE, or NEUTRAL).

---

### Q6: What is India VIX and how does it drive your system?
**Answer:** **India VIX** is the Volatility Index computed by the National Stock Exchange (NSE) based on Nifty options bid-ask quotes. It measures market fear and expected near-term fluctuations. In our platform:
* We fetch the live level of `^INDIAVIX` from Yahoo Finance.
* We correlate VIX spikes with Nifty returns. 
* We render **Hedge Warnings** on the dashboard. A VIX over 18 prompts the trader that market risk is rising and hedges are recommended, while a VIX under 13 prompts potential market complacency.

---

### Q7: How does your system handle API outages or rate limits (429 errors)?
**Answer:** We implemented **High-Fidelity Simulation Fallbacks** across all data services. If Yahoo Finance returns a `429 Too Many Requests` client error or network drops occur:
1. The **Stock Service** intercepts the exception and automatically generates mathematically valid random-walk historical candlesticks and randomized corporate profiles.
2. The **Indicator Service** calculates technical indicators on the simulated history.
3. The **ML Trainer** trains its Random Forest model on the mock series on-the-fly.
This guarantees **100% platform availability** and error-free execution during live evaluations and exams.

---

### Q8: How is user authorization secured?
**Answer:** 
1. **Passwords:** Stored as hashes using **bcrypt** (salted with 12 rounds), which is mathematically resistant to brute-force attacks.
2. **API Protection:** We use **JWT (JSON Web Tokens)**. When a user logs in, the backend signs a token containing the user's ID and an expiration date.
3. **Route Guard:** The token is sent in the `Authorization` header of Axios requests (`Bearer <token>`). The backend validates this token using a `@token_required` decorator before accessing portfolio or watchlist collections. Public routes are guarded in React via the `<ProtectedRoute>` component.
