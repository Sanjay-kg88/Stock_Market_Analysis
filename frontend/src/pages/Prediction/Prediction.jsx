import React, { useState, useEffect, useCallback } from 'react';
import { useStock } from '../../context/StockContext';
import {
  getPrediction,
  refreshPrediction,
  trainPredictionModel,
  getMlSettings,
  updateMlSettings,
} from '../../services/predictionService';
import { searchStocks } from '../../services/stockService';
import TradingViewChart from '../../components/charts/TradingViewChart';
import {
  FiCpu,
  FiRefreshCw,
  FiSearch,
  FiClock,
  FiAlertCircle,
  FiCheckCircle,
  FiXCircle,
  FiActivity,
  FiSliders,
} from 'react-icons/fi';

const QUICK_SYMBOLS = [
  { label: 'RELIANCE', symbol: 'RELIANCE.NS' },
  { label: 'TCS', symbol: 'TCS.NS' },
  { label: 'INFY', symbol: 'INFY.NS' },
  { label: 'NIFTY 50', symbol: '^NSEI' },
  { label: 'BANK NIFTY', symbol: '^NSEBANK' },
  { label: 'SENSEX', symbol: '^BSESN' },
];

const formatCountdown = (sec) => {
  const s = Math.max(0, Number(sec || 0));
  const m = Math.floor(s / 60);
  const r = s % 60;
  return `${String(m).padStart(2, '0')}:${String(r).padStart(2, '0')}`;
};

const Prediction = () => {
  const { symbol, selectStock, history, hasVolume, timeframe, selectTimeframe, liveTick } = useStock();

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [training, setTraining] = useState(false);
  const [error, setError] = useState(null);

  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);

  const [intervalMin, setIntervalMin] = useState(15);
  const [countdownSec, setCountdownSec] = useState(900);

  const loadPrediction = useCallback(async (sym, forceRefresh = false) => {
    if (forceRefresh) setRefreshing(true);
    else setLoading(true);
    setError(null);
    // Clear previous stock's prediction immediately so stale data never flashes
    if (!forceRefresh) setData(null);

    try {
      const result = forceRefresh ? await refreshPrediction(sym) : await getPrediction(sym);
      if (result && result.error) {
        setError(result.error);
        setData(null);
      } else {
        setData(result);
        if (result?.scheduler?.interval_minutes) setIntervalMin(result.scheduler.interval_minutes);
        if (result?.scheduler?.seconds_until_next !== undefined) {
          setCountdownSec(result.scheduler.seconds_until_next);
        } else {
          setCountdownSec((result?.scheduler?.interval_minutes || 15) * 60);
        }
      }
    } catch (err) {
      setError(err?.response?.data?.error || err?.message || 'Failed to run ML prediction.');
      setData(null);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadPrediction(symbol, false);
  }, [symbol, loadPrediction]);

  useEffect(() => {
    getMlSettings()
      .then((s) => {
        if (s?.interval_minutes) setIntervalMin(s.interval_minutes);
        if (s?.seconds_until_next !== undefined) setCountdownSec(s.seconds_until_next);
      })
      .catch(() => {});
  }, []);

  // Live countdown timer + automatic prediction trigger when timer hits 0
  useEffect(() => {
    const timer = setInterval(() => {
      setCountdownSec((prev) => {
        if (prev <= 1) {
          loadPrediction(symbol, true);
          return intervalMin * 60;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, [symbol, intervalMin, loadPrediction]);

  // Dynamic stock search inside ML dashboard
  useEffect(() => {
    if (!searchQuery.trim()) {
      setSearchResults([]);
      return;
    }
    const t = setTimeout(async () => {
      try {
        const res = await searchStocks(searchQuery);
        setSearchResults(res || []);
      } catch {
        setSearchResults([]);
      }
    }, 250);
    return () => clearTimeout(t);
  }, [searchQuery]);

  const handleIntervalChange = async (newMin) => {
    try {
      const updated = await updateMlSettings({ interval_minutes: newMin });
      setIntervalMin(updated.interval_minutes || newMin);
      setCountdownSec(updated.seconds_until_next ?? newMin * 60);
    } catch (err) {
      console.error(err);
    }
  };

  const handleTrainModel = async () => {
    setTraining(true);
    setError(null);
    try {
      await trainPredictionModel(symbol, data?.prediction_horizon_minutes || 15);
      await loadPrediction(symbol, true);
    } catch (err) {
      setError(err?.response?.data?.error || 'Model training failed.');
    } finally {
      setTraining(false);
    }
  };

  const probs = data?.probabilities || { BUY: 0, SELL: 0, HOLD: 0 };
  const explanation = data?.explanation || {};
  const factors = explanation?.factors || [];
  const topSupporting = explanation?.top_supporting_factors || [];
  const topOpposing = explanation?.top_opposing_factors || [];
  const metrics = data?.metrics || {};
  const backtest = metrics?.backtest || {};
  const fiEntries = Object.entries(data?.feature_importances || {})
    .map(([k, v]) => ({ key: k, val: Number(v) || 0 }))
    .sort((a, b) => b.val - a.val)
    .slice(0, 8);
  const maxFi = Math.max(...fiEntries.map((e) => e.val), 0.001);

  const predLabel = data?.display_prediction || data?.prediction || 'HOLD / WAIT';
  const predColor =
    data?.prediction === 'BUY'
      ? 'text-brand-success'
      : data?.prediction === 'SELL'
      ? 'text-brand-danger'
      : 'text-brand-warning';

  return (
    <div className="space-y-6">
      {/* Top Bar: Title + Dynamic Stock Search + Controls */}
      <div className="flex flex-col gap-4 xl:flex-row xl:items-center xl:justify-between border-b border-brand-border/60 pb-4">
        <div>
          <div className="flex items-center gap-2">
            <FiCpu className="text-brand-primary text-xl" />
            <h2 className="text-xl font-bold tracking-tight text-white">Explainable ML Prediction Terminal</h2>
          </div>
          <p className="text-xs text-brand-muted mt-1">
            Calibrated 3-class Random Forest (BUY / SELL / HOLD) + SHAP TreeExplainer + India VIX + VADER News Sentiment
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {/* Dynamic Stock Search */}
          <div className="relative w-64">
            <div className="flex items-center rounded-lg border border-brand-border bg-brand-surface px-3 py-1.5">
              <FiSearch className="text-brand-muted mr-2 text-xs" />
              <input
                type="text"
                placeholder="Select stock or index..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full bg-transparent text-xs text-white placeholder-brand-muted outline-none"
              />
            </div>
            {searchResults.length > 0 && (
              <ul className="absolute top-10 left-0 z-50 max-h-64 w-full overflow-y-auto rounded-lg border border-brand-border bg-brand-surface py-1 shadow-2xl">
                {searchResults.map((item) => (
                  <li
                    key={item.instrument_key || item.symbol}
                    onClick={() => {
                      selectStock(item.symbol);
                      setSearchQuery('');
                      setSearchResults([]);
                    }}
                    className="flex items-center justify-between px-3 py-2 text-xs hover:bg-brand-active cursor-pointer"
                  >
                    <span className="font-bold text-white">{item.trading_symbol || item.symbol}</span>
                    <span className="text-[10px] text-brand-muted truncate max-w-[110px]">{item.name}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {/* 10m / 15m Auto-Refresh Toggle */}
          <div className="flex items-center gap-1 rounded-lg border border-brand-border bg-brand-surface p-1 text-[10px] font-bold">
            <span className="text-brand-muted px-2 flex items-center gap-1"><FiSliders /> Auto:</span>
            {[10, 15].map((m) => (
              <button
                key={m}
                onClick={() => handleIntervalChange(m)}
                className={`rounded px-2.5 py-1 ${intervalMin === m ? 'bg-brand-primary text-white' : 'text-brand-muted hover:text-white'}`}
              >
                {m}m
              </button>
            ))}
          </div>

          <button
            onClick={() => loadPrediction(symbol, true)}
            disabled={refreshing || loading}
            className="flex items-center gap-1.5 rounded-lg bg-brand-primary px-3.5 py-2 text-xs font-bold text-white hover:bg-brand-primary/90 disabled:opacity-50"
          >
            <FiRefreshCw className={refreshing ? 'animate-spin' : ''} />
            Refresh Prediction
          </button>

          <button
            onClick={handleTrainModel}
            disabled={training || loading}
            className="rounded-lg border border-brand-border bg-brand-surface px-3 py-2 text-xs font-bold text-brand-text hover:bg-brand-active disabled:opacity-50"
          >
            {training ? 'Training...' : 'Retrain Model'}
          </button>
        </div>
      </div>

      {/* Quick Select Pills */}
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-[10px] font-bold uppercase text-brand-muted">Quick Select:</span>
        {QUICK_SYMBOLS.map((q) => (
          <button
            key={q.symbol}
            onClick={() => selectStock(q.symbol)}
            className={`rounded-full px-3 py-1 text-[11px] font-bold border transition-colors ${
              symbol === q.symbol
                ? 'border-brand-primary bg-brand-primary/15 text-brand-primary'
                : 'border-brand-border bg-brand-surface text-brand-muted hover:text-white'
            }`}
          >
            {q.label}
          </button>
        ))}
      </div>

      {/* Loading / Error */}
      {loading && (
        <div className="flex h-64 items-center justify-center gap-3 rounded-xl border border-brand-border bg-brand-surface text-brand-muted">
          <div className="h-7 w-7 animate-spin rounded-full border-2 border-brand-primary border-t-transparent" />
          <span className="text-sm font-semibold">Running Calibrated Random Forest & SHAP for {symbol}...</span>
        </div>
      )}

      {!loading && error && (
        <div className="rounded-xl border border-brand-danger/50 bg-brand-danger/10 p-6 text-center">
          <FiAlertCircle className="mx-auto text-brand-danger text-3xl mb-2" />
          <h3 className="text-sm font-bold text-white mb-1">Prediction Unavailable for {symbol}</h3>
          <p className="text-xs text-brand-muted max-w-xl mx-auto">{error}</p>
        </div>
      )}

      {/* Main 12-Column Grid: Left (8 cols) Prediction & Charts | Right (4 cols) Explainable AI Panel */}
      {!loading && data && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12 items-start">
          {/* LEFT 8 COLUMNS */}
          <div className="lg:col-span-8 space-y-6">
            {/* BUY / SELL / HOLD Probabilities Hero */}
            <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-center">
                {/* Selected Stock & Signal */}
                <div className="border-b md:border-b-0 md:border-r border-brand-border/40 pb-4 md:pb-0 md:pr-4">
                  <span className="text-[10px] font-bold uppercase text-brand-muted block">Selected Stock</span>
                  <h3 className="text-lg font-extrabold text-white mt-0.5">{data.trading_symbol || data.symbol}</h3>
                  <p className="text-xs text-brand-muted truncate">{data.name}</p>
                  <p className="text-xl font-black text-white mt-2">
                    ₹{Number(data.current_price).toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                    <span className={`ml-2 text-xs font-bold ${(data.price_change ?? 0) >= 0 ? 'text-brand-success' : 'text-brand-danger'}`}>
                      {(data.price_change_percent ?? 0) >= 0 ? '+' : ''}{Number(data.price_change_percent ?? 0).toFixed(2)}%
                    </span>
                  </p>
                  <div className="mt-3">
                    <span className="text-[10px] font-bold uppercase text-brand-muted block">Prediction</span>
                    <span className={`text-3xl font-black tracking-tight ${predColor}`}>{predLabel}</span>
                  </div>
                </div>

                {/* Probability Bars (Total 100%) */}
                <div className="space-y-3">
                  <div>
                    <div className="flex justify-between text-xs font-bold mb-1">
                      <span className="text-brand-success">BUY Probability</span>
                      <span className="text-white">{probs.BUY}%</span>
                    </div>
                    <div className="h-2.5 w-full rounded-full bg-brand-bg overflow-hidden">
                      <div className="h-full bg-brand-success transition-all duration-500" style={{ width: `${probs.BUY}%` }} />
                    </div>
                  </div>
                  <div>
                    <div className="flex justify-between text-xs font-bold mb-1">
                      <span className="text-brand-danger">SELL Probability</span>
                      <span className="text-white">{probs.SELL}%</span>
                    </div>
                    <div className="h-2.5 w-full rounded-full bg-brand-bg overflow-hidden">
                      <div className="h-full bg-brand-danger transition-all duration-500" style={{ width: `${probs.SELL}%` }} />
                    </div>
                  </div>
                  <div>
                    <div className="flex justify-between text-xs font-bold mb-1">
                      <span className="text-brand-warning">HOLD Probability</span>
                      <span className="text-white">{probs.HOLD}%</span>
                    </div>
                    <div className="h-2.5 w-full rounded-full bg-brand-bg overflow-hidden">
                      <div className="h-full bg-brand-warning transition-all duration-500" style={{ width: `${probs.HOLD}%` }} />
                    </div>
                  </div>
                  <p className="text-[10px] text-brand-muted">
                    Probabilities calibrated &amp; sum to {(probs.BUY + probs.SELL + probs.HOLD).toFixed(1)}%.
                  </p>
                </div>

                {/* Metadata & Countdown */}
                <div className="space-y-2 text-xs bg-brand-bg/50 rounded-xl p-4 border border-brand-border/40">
                  <div className="flex justify-between">
                    <span className="text-brand-muted">Horizon</span>
                    <span className="font-bold text-white">Next {data.prediction_horizon_minutes} Mins</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-brand-muted">Model</span>
                    <span className="font-bold text-white">{data.model || 'Random Forest'}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-brand-muted">Data Status</span>
                    <span className={`font-black uppercase ${data.data_status === 'LIVE' ? 'text-brand-success' : 'text-brand-warning'}`}>
                      {data.data_status}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-brand-muted">Last Prediction</span>
                    <span className="font-bold text-white">
                      {data.last_prediction_at ? new Date(data.last_prediction_at).toLocaleTimeString('en-IN', { timeZone: 'Asia/Kolkata' }) : '—'}
                    </span>
                  </div>
                  <div className="flex justify-between border-t border-brand-border/40 pt-2">
                    <span className="text-brand-muted flex items-center gap-1"><FiClock /> Next Prediction</span>
                    <span className="font-mono font-black text-brand-primary">{formatCountdown(countdownSec)}</span>
                  </div>
                </div>
              </div>
              <p className="text-[10px] text-brand-muted mt-4 pt-3 border-t border-brand-border/30">
                {data.disclaimer}
              </p>
            </div>

            {/* Live Candlestick Chart */}
            <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
                <h3 className="text-sm font-bold text-white">Live Price Chart ({symbol})</h3>
                <div className="flex flex-wrap gap-1 bg-brand-bg p-1 rounded-lg">
                  {['5m', '15m', '30m', '1h', '1D', '1M', '6M'].map((tf) => (
                    <button
                      key={tf}
                      onClick={() => selectTimeframe(tf)}
                      className={`rounded px-2 py-1 text-[10px] font-bold ${timeframe === tf ? 'bg-brand-active text-white' : 'text-brand-muted hover:text-white'}`}
                    >
                      {tf}
                    </button>
                  ))}
                </div>
              </div>
              <TradingViewChart
                data={history}
                indicators={true}
                type="candlestick"
                hasVolume={hasVolume}
                timeframe={timeframe}
                liveTick={liveTick}
              />
            </div>

            {/* Out-of-Sample Validation Metrics + News Sentiment */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="text-sm font-bold text-white">Out-of-Sample Model Validation</h3>
                  <span className="text-[9px] font-bold text-brand-primary bg-brand-primary/10 px-2 py-0.5 rounded uppercase">
                    {data.model_version || 'RF v2'}
                  </span>
                </div>
                <div className="space-y-2 text-xs">
                  <div className="flex justify-between"><span className="text-brand-muted">Test Accuracy</span><span className="font-bold text-white">{metrics.accuracy ?? '—'}%</span></div>
                  <div className="flex justify-between"><span className="text-brand-muted">Balanced Accuracy</span><span className="font-bold text-white">{metrics.balanced_accuracy ?? '—'}%</span></div>
                  <div className="flex justify-between"><span className="text-brand-muted">Precision / Recall / F1</span><span className="font-bold text-white">{metrics.precision_macro ?? '—'}% / {metrics.recall_macro ?? '—'}% / {metrics.f1_macro ?? '—'}%</span></div>
                  <div className="flex justify-between"><span className="text-brand-muted">Multiclass Brier Score</span><span className="font-bold text-white">{metrics.brier_score ?? '—'}</span></div>
                  <div className="flex justify-between"><span className="text-brand-muted">Walk-Forward Accuracy</span><span className="font-bold text-white">{metrics.walk_forward_accuracy ?? '—'}%</span></div>
                  <div className="flex justify-between border-t border-brand-border/40 pt-2">
                    <span className="text-brand-muted">Backtest Net Return (after 5bps cost)</span>
                    <span className={`font-bold ${(backtest.net_return_pct ?? 0) >= 0 ? 'text-brand-success' : 'text-brand-danger'}`}>
                      {backtest.net_return_pct !== undefined ? `${backtest.net_return_pct}%` : '—'}
                    </span>
                  </div>
                  <div className="flex justify-between"><span className="text-brand-muted">Buy &amp; Hold Benchmark</span><span className="font-bold text-white">{backtest.buy_hold_return_pct !== undefined ? `${backtest.buy_hold_return_pct}%` : '—'}</span></div>
                  <div className="flex justify-between"><span className="text-brand-muted">Max Drawdown</span><span className="font-bold text-brand-danger">{backtest.max_drawdown_pct !== undefined ? `${backtest.max_drawdown_pct}%` : '—'}</span></div>
                </div>
              </div>

              <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="text-sm font-bold text-white">News Sentiment Summary</h3>
                  <span className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase ${
                    data.news_sentiment?.available ? 'bg-brand-success/10 text-brand-success' : 'bg-brand-warning/10 text-brand-warning'
                  }`}>
                    {data.news_sentiment?.available ? data.news_sentiment.overall_sentiment : 'UNAVAILABLE'}
                  </span>
                </div>
                {data.news_sentiment?.available ? (
                  <div className="space-y-3 text-xs">
                    <div className="grid grid-cols-3 gap-2 text-center">
                      <div className="rounded bg-brand-bg/50 p-2"><span className="text-[10px] text-brand-muted block">Positive</span><span className="font-bold text-brand-success">{data.news_sentiment.positive_count}</span></div>
                      <div className="rounded bg-brand-bg/50 p-2"><span className="text-[10px] text-brand-muted block">Neutral</span><span className="font-bold text-brand-warning">{data.news_sentiment.neutral_count}</span></div>
                      <div className="rounded bg-brand-bg/50 p-2"><span className="text-[10px] text-brand-muted block">Negative</span><span className="font-bold text-brand-danger">{data.news_sentiment.negative_count}</span></div>
                    </div>
                    <div className="space-y-1.5 max-h-36 overflow-y-auto">
                      {(data.news_sentiment.articles || []).map((art, i) => (
                        <a key={i} href={art.url} target="_blank" rel="noreferrer" className="block text-[11px] text-brand-text hover:text-brand-primary truncate">
                          • {art.title}
                        </a>
                      ))}
                    </div>
                  </div>
                ) : (
                  <p className="text-xs text-brand-muted">{data.news_sentiment?.error || 'Upstox News unavailable for this instrument. Ensure UPSTOX_ANALYTICS_TOKEN is valid in backend/.env.'}</p>
                )}
              </div>
            </div>

            {/* Feature Importance + Prediction History */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
                <h3 className="text-sm font-bold text-white mb-4">Global Model Feature Importance</h3>
                <div className="space-y-2">
                  {fiEntries.map(({ key, val }) => (
                    <div key={key} className="flex items-center gap-2 text-[11px]">
                      <span className="text-brand-muted w-32 truncate font-mono">{key}</span>
                      <div className="flex-1 bg-brand-bg rounded-full h-2 overflow-hidden">
                        <div className="h-2 rounded-full bg-brand-primary" style={{ width: `${(val / maxFi) * 100}%` }} />
                      </div>
                      <span className="text-white font-bold w-11 text-right">{(val * 100).toFixed(1)}%</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
                <h3 className="text-sm font-bold text-white mb-4">Prediction History ({symbol})</h3>
                {data.logs?.length > 0 ? (
                  <div className="overflow-y-auto max-h-56 space-y-2 pr-1 text-xs">
                    {data.logs.map((log, i) => (
                      <div key={i} className="flex items-center justify-between rounded bg-brand-bg/50 p-2.5">
                        <div>
                          <span className="text-[10px] text-brand-muted block">{log.timestamp ? new Date(log.timestamp).toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' }) : '—'}</span>
                          <span className="font-bold text-white">₹{Number(log.current_price || 0).toLocaleString('en-IN')}</span>
                        </div>
                        <div className="text-right">
                          <span className={`font-black block ${log.prediction === 'BUY' ? 'text-brand-success' : log.prediction === 'SELL' ? 'text-brand-danger' : 'text-brand-warning'}`}>
                            {log.prediction}
                          </span>
                          <span className="text-[10px] text-brand-muted">
                            B:{log.probabilities?.BUY}% S:{log.probabilities?.SELL}% H:{log.probabilities?.HOLD}%
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs text-brand-muted text-center py-8">Prediction history will populate in MongoDB after inference runs.</p>
                )}
              </div>
            </div>
          </div>

          {/* RIGHT 4 COLUMNS: EXPLAINABLE AI PANEL */}
          <div className="lg:col-span-4 space-y-4 lg:sticky lg:top-20">
            <div className="rounded-xl border border-brand-primary/30 bg-brand-surface p-5 shadow-xl">
              <div className="flex items-center justify-between border-b border-brand-border/50 pb-3 mb-4">
                <div>
                  <h3 className="text-sm font-black uppercase tracking-wider text-white">WHY THIS PREDICTION?</h3>
                  <span className="text-[10px] font-semibold text-brand-primary">{explanation.method || 'SHAP TreeExplainer'}</span>
                </div>
                <FiActivity className="text-brand-primary text-lg" />
              </div>

              {/* Top Supporting & Opposing Pills */}
              <div className="grid grid-cols-1 gap-3 mb-4">
                <div className="rounded-lg bg-brand-success/10 border border-brand-success/30 p-3">
                  <span className="text-[10px] font-black uppercase text-brand-success flex items-center gap-1 mb-1.5">
                    <FiCheckCircle /> Top Supporting Factors
                  </span>
                  {topSupporting.length > 0 ? topSupporting.slice(0, 3).map((f) => (
                    <div key={f.factor} className="flex justify-between text-[11px] py-0.5 text-white">
                      <span className="truncate pr-2">{f.factor}</span>
                      <span className="font-bold text-brand-success">{f.contribution_percent}%</span>
                    </div>
                  )) : <span className="text-[10px] text-brand-muted">None dominant</span>}
                </div>

                <div className="rounded-lg bg-brand-danger/10 border border-brand-danger/30 p-3">
                  <span className="text-[10px] font-black uppercase text-brand-danger flex items-center gap-1 mb-1.5">
                    <FiXCircle /> Top Opposing Factors
                  </span>
                  {topOpposing.length > 0 ? topOpposing.slice(0, 3).map((f) => (
                    <div key={f.factor} className="flex justify-between text-[11px] py-0.5 text-white">
                      <span className="truncate pr-2">{f.factor}</span>
                      <span className="font-bold text-brand-danger">{f.contribution_percent}%</span>
                    </div>
                  )) : <span className="text-[10px] text-brand-muted">No strong opposing factors</span>}
                </div>
              </div>

              {/* Full Factor-by-Factor SHAP Attribution Breakdown */}
              <div className="space-y-2.5 max-h-[560px] overflow-y-auto pr-1">
                {factors.map((f) => (
                  <div key={f.factor} className="rounded-lg border border-brand-border/50 bg-brand-bg/50 p-3 text-xs">
                    <div className="flex items-center justify-between mb-1">
                      <span className="font-extrabold text-white">{f.factor}</span>
                      <span className={`text-[9px] font-black px-1.5 py-0.5 rounded uppercase ${
                        f.supports_prediction ? 'bg-brand-success/15 text-brand-success' : 'bg-brand-danger/15 text-brand-danger'
                      }`}>
                        {f.impact} ({f.contribution_percent}%)
                      </span>
                    </div>
                    <div className="flex justify-between text-[11px]">
                      <span className="text-brand-muted">Value: <strong className="text-brand-text">{f.current_value}</strong></span>
                      <span className="text-brand-muted">Signal: <strong className="text-white">{f.signal}</strong></span>
                    </div>
                  </div>
                ))}
              </div>

              {explanation.normalization_note && (
                <p className="text-[9px] text-brand-muted leading-snug mt-3 pt-3 border-t border-brand-border/40">
                  {explanation.normalization_note}
                </p>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Prediction;
