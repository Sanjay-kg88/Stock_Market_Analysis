# Project Synopsis

**Project Title:** Web Information and Volatility Index Driven Stock Market Analysis System  
**Academic Year:** Final Year Project (MCA)  
**Industry Classification:** Fintech / Robo-Advisory / Machine Learning  

---

## 1. Introduction & Background
In financial markets, price movements are driven by a complex interplay of quantitative trends, macroeconomic risk indicators, and public sentiment. Standard trading platforms provide basic charts but fail to combine volatility metrics (like the India VIX), real-time news headlines, and predictive machine learning models into a single, cohesive analysis framework. 

This project implements **QUANTUM**, an intelligent trading analytics console that unifies real-time Yahoo Finance tracking, technical indicator overlays, Random Forest price forecasting, sentiment scoring, and India VIX analysis to provide a consolidated Buy/Hold/Sell advisor.

---

## 2. Objective
* To build a secure, Blueprint-modular Python Flask API server connected to MongoDB.
* To construct a high-performance React.js frontend themed as a premium dark Bloomberg-style console.
* To implement a Machine Learning pipeline to train and save Random Forest Regressors, yielding t+5 days recursive price forecasts.
* To perform real-time NLP sentiment analysis on news headlines to establish market breadth indicators.
* To correlate volatility trends (India VIX) with stock benchmarks to prompt hedge alerts.

---

## 3. Existing System vs. Proposed System

### Existing System Gaps:
* Basic indicators (RSI/MACD) are calculated in isolation without context from macroeconomic volatility.
* No machine learning forecasts are available for common retail traders to identify short-term trends.
* News headlines must be read manually, with no automated sentiment aggregation.
* High susceptibility to rate-limiting and connection outages on data scrapers.

### Proposed System Advantages (QUANTUM):
* **Consolidated Consensus:** Integrates indicators, ML price projections, VIX warnings, and news sentiment into a single advice score.
* **API Resilience:** Houses high-fidelity simulation walk generators that trigger automatically on API rate limits to maintain 100% platform availability.
* **ML Price Forecaster:** Implements chronological train-test splits on 5-year data to train Random Forest Regressors on-the-fly.
* **Interactive Dashboard:** Premium dark layout built on TradingView lightweight-charts and custom responsive SVG graphs.

---

## 4. Module Descriptions

1. **Authentication Module:** Secure registration, login, and preferences caching using JWT tokens and password hashing.
2. **Dashboard Module:** Global overview displaying index tickers (Nifty 50, Bank Nifty, Sensex, India VIX), top stock movers, and user portfolio summaries.
3. **Stock Analysis Module:** Search autocomplete, company profile, and TradingView candlestick charting with SMA overlays and pivot point calculations.
4. **Machine Learning Predictor:** Dynamic model building yielding confidence scores, recommendation directions (Buy/Hold/Sell), and t+5 days forecast lines.
5. **Sentiment News Portal:** Aggregates headlines, runs VADER classifications, and displays positive/negative ratio tracks.
6. **Robo-Advisor Chat Assistant:** NLP keyword scanner that processes stock queries ("Should I buy Reliance?") and explains technical indicators in Markdown.
7. **Portfolio Manager:** Holds transaction logs and plots sector weights and dynamic profit/loss returns.

---

## 5. System Requirements

### Software Requirements:
* **Operating System:** Windows 10/11 or Unix/Linux.
* **Python Runtime:** Python 3.10+ (Flask, Scikit-Learn, PyMongo, yfinance, NLTK).
* **Node Environment:** Node.js v18+ (React, Vite, Tailwind CSS, lightweight-charts).
* **Database:** MongoDB Community Server (v6.0+) or MongoDB Atlas cluster.

### Hardware Requirements (Recommended):
* **Processor:** Intel Core i5 / AMD Ryzen 5 or higher.
* **Memory:** 8 GB RAM (16 GB recommended for ML training).
* **Storage:** 512 GB Solid State Drive (SSD).
