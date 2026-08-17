import React, { useState } from 'react';
import { useStock } from '../../context/StockContext';
import { addToWatchlist } from '../../services/watchlistService';
import { buyStock } from '../../services/portfolioService';
import TradingViewChart from '../../components/charts/TradingViewChart';
import { 
  FiEye, 
  FiPlusCircle, 
  FiTrendingUp, 
  FiTrendingDown, 
  FiActivity, 
  FiCheck,
  FiBookOpen
} from 'react-icons/fi';

const Stocks = () => {
  const { 
    symbol, 
    profile, 
    history, 
    indicators, 
    prediction, 
    timeframe, 
    loading, 
    historyLoading, 
    error, 
    selectTimeframe 
  } = useStock();

  const [chartType, setChartType] = useState('candlestick');
  const [showSMA, setShowSMA] = useState(false);
  const [watchlistSuccess, setWatchlistSuccess] = useState('');
  
  // Buy stock modal state
  const [showBuyModal, setShowBuyModal] = useState(false);
  const [shares, setShares] = useState(10);
  const [buyPrice, setBuyPrice] = useState(0);
  const [buySuccess, setBuySuccess] = useState('');
  const [buyError, setBuyError] = useState('');

  const handleAddWatchlist = async () => {
    setWatchlistSuccess('');
    try {
      await addToWatchlist(symbol);
      setWatchlistSuccess('Added to watchlist!');
      setTimeout(() => setWatchlistSuccess(''), 2000);
    } catch (err) {
      console.error(err);
    }
  };

  const handleBuyModalOpen = () => {
    if (profile) {
      setBuyPrice(profile.live_price);
    }
    setBuySuccess('');
    setBuyError('');
    setShowBuyModal(true);
  };

  const handleBuySubmit = async (e) => {
    e.preventDefault();
    setBuyError('');
    setBuySuccess('');
    try {
      await buyStock(symbol, shares, buyPrice);
      setBuySuccess(`Successfully bought ${shares} shares of ${symbol}!`);
      setTimeout(() => {
        setShowBuyModal(false);
        setBuySuccess('');
      }, 2000);
    } catch (err) {
      setBuyError(err.response?.data?.error || 'Failed to submit buy trade.');
    }
  };

  if (loading && !profile) {
    return (
      <div className="flex h-[calc(100vh-10rem)] items-center justify-center text-brand-muted">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-brand-primary border-t-transparent"></div>
        <span className="ml-3 text-sm font-semibold">Loading Ticker Analytics...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-xl border border-brand-danger bg-brand-danger/10 p-6 text-center text-brand-text">
        <h3 className="text-base font-bold mb-2">Ticker Analysis Offline</h3>
        <p className="text-xs text-brand-muted mb-4">{error}</p>
        <p className="text-xs">Use the global search bar in the header to find another ticker symbol (e.g. `TCS.NS`, `INFY.NS`, `AAPL`).</p>
      </div>
    );
  }

  const p = profile || {};
  const ind = indicators?.indicators || {};
  const levels = indicators?.levels || {};
  const signal = indicators?.signal || { recommendation: 'HOLD', confidence: 50.0, reasons: [] };

  const sign = p.price_change >= 0 ? '+' : '';
  const isBullish = p.price_change >= 0;

  return (
    <div className="space-y-6">
      {/* Top Header Section */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-3">
            <h2 className="text-2xl font-bold text-white">{p.symbol}</h2>
            <span className="rounded bg-brand-active border border-brand-border px-2.5 py-0.5 text-xs text-brand-muted">
              {p.sector}
            </span>
          </div>
          <h1 className="text-xs font-semibold text-brand-muted mt-1">{p.name}</h1>
        </div>

        {/* Live quote & Actions */}
        <div className="flex flex-wrap items-center gap-4">
          <div className="text-right">
            <p className="text-2xl font-bold text-white">
              {p.currency === 'INR' ? '₹' : '$'}{p.live_price?.toLocaleString(undefined, { minimumFractionDigits: 2 })}
            </p>
            <span className={`text-xs font-semibold flex items-center justify-end gap-0.5 ${isBullish ? 'text-brand-success' : 'text-brand-danger'}`}>
              {sign}{p.price_change?.toFixed(2)} ({sign}{p.price_change_percent?.toFixed(2)}%)
            </span>
          </div>
          
          <div className="flex items-center gap-2">
            <button
              onClick={handleAddWatchlist}
              className="flex items-center gap-2 rounded-lg border border-brand-border bg-brand-surface px-4 py-2 text-xs font-bold text-brand-text hover:bg-brand-active transition-colors"
            >
              {watchlistSuccess ? <FiCheck className="text-brand-success" /> : <FiEye />}
              {watchlistSuccess || 'Watchlist'}
            </button>
            <button
              onClick={handleBuyModalOpen}
              className="flex items-center gap-2 rounded-lg bg-brand-primary px-4 py-2 text-xs font-bold text-white hover:bg-brand-primary/95 transition-colors"
            >
              <FiPlusCircle />
              Buy / Position
            </button>
          </div>
        </div>
      </div>

      {/* Main Grid: Chart vs Indicators summary */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Interactive Chart Container */}
        <div className="lg:col-span-2 space-y-4">
          <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
            <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
              {/* Chart Controls */}
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setChartType('candlestick')}
                  className={`rounded-lg px-3 py-1.5 text-xs font-bold ${chartType === 'candlestick' ? 'bg-brand-primary text-white' : 'bg-brand-bg text-brand-muted hover:text-brand-text'}`}
                >
                  Candles
                </button>
                <button
                  onClick={() => setChartType('line')}
                  className={`rounded-lg px-3 py-1.5 text-xs font-bold ${chartType === 'line' ? 'bg-brand-primary text-white' : 'bg-brand-bg text-brand-muted hover:text-brand-text'}`}
                >
                  Line
                </button>
                <button
                  onClick={() => setShowSMA(!showSMA)}
                  className={`rounded-lg px-3 py-1.5 text-xs font-bold border ${showSMA ? 'border-brand-primary text-brand-primary bg-brand-primary/10' : 'border-brand-border text-brand-muted hover:text-brand-text'}`}
                >
                  MA Overlays
                </button>
              </div>

              {/* Timeframe Selectors */}
              <div className="flex flex-wrap gap-1 bg-brand-bg p-1 rounded-lg">
                {['1D', '1W', '1M', '3M', '6M', '1Y', '5Y', 'MAX'].map((tf) => (
                  <button
                    key={tf}
                    onClick={() => selectTimeframe(tf)}
                    className={`rounded px-2.5 py-1 text-[10px] font-bold ${timeframe === tf ? 'bg-brand-active text-white' : 'text-brand-muted hover:text-brand-text'}`}
                  >
                    {tf}
                  </button>
                ))}
              </div>
            </div>

            {/* Render chart */}
            {historyLoading ? (
              <div className="flex h-[400px] items-center justify-center text-brand-muted">
                <div className="h-6 w-6 animate-spin rounded-full border-2 border-brand-primary border-t-transparent"></div>
              </div>
            ) : (
              <TradingViewChart data={history} indicators={showSMA} type={chartType} />
            )}
          </div>

          {/* Profile Description */}
          <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
            <div className="flex items-center gap-2 text-sm font-bold text-white mb-3">
              <FiBookOpen className="text-brand-primary" />
              Company Business Summary
            </div>
            <p className="text-xs text-brand-muted leading-relaxed whitespace-pre-line">
              {p.summary}
            </p>
          </div>

          {/* Key Stock Statistics & Profile */}
          <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
            <h3 className="text-sm font-bold text-white mb-4">Key Statistics & Company Profile</h3>
            <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 md:grid-cols-3 text-xs">
              
              {/* Session Metrics */}
              <div className="space-y-2">
                <h4 className="text-[10px] font-bold text-brand-primary uppercase tracking-wider border-b border-brand-border/40 pb-1">Session Data</h4>
                <div className="flex justify-between py-0.5">
                  <span className="text-brand-muted">Open</span>
                  <span className="font-bold text-white">{p.currency === 'INR' ? '₹' : '$'}{p.open?.toLocaleString() || 'N/A'}</span>
                </div>
                <div className="flex justify-between py-0.5">
                  <span className="text-brand-muted">Day High</span>
                  <span className="font-bold text-white">{p.currency === 'INR' ? '₹' : '$'}{p.day_high?.toLocaleString() || 'N/A'}</span>
                </div>
                <div className="flex justify-between py-0.5">
                  <span className="text-brand-muted">Day Low</span>
                  <span className="font-bold text-white">{p.currency === 'INR' ? '₹' : '$'}{p.day_low?.toLocaleString() || 'N/A'}</span>
                </div>
                <div className="flex justify-between py-0.5">
                  <span className="text-brand-muted">Previous Close</span>
                  <span className="font-bold text-white">{p.currency === 'INR' ? '₹' : '$'}{p.previous_close?.toLocaleString() || 'N/A'}</span>
                </div>
                <div className="flex justify-between py-0.5">
                  <span className="text-brand-muted">Volume</span>
                  <span className="font-bold text-white">{p.volume?.toLocaleString() || 'N/A'}</span>
                </div>
              </div>

              {/* Fundamentals & Valuation */}
              <div className="space-y-2">
                <h4 className="text-[10px] font-bold text-brand-primary uppercase tracking-wider border-b border-brand-border/40 pb-1">Fundamentals</h4>
                <div className="flex justify-between py-0.5">
                  <span className="text-brand-muted">Market Cap</span>
                  <span className="font-bold text-white">{p.currency === 'INR' ? '₹' : '$'}{p.market_cap?.toLocaleString() || 'N/A'}</span>
                </div>
                <div className="flex justify-between py-0.5">
                  <span className="text-brand-muted">P/E Ratio</span>
                  <span className="font-bold text-white">{p.pe_ratio || 'N/A'}</span>
                </div>
                <div className="flex justify-between py-0.5">
                  <span className="text-brand-muted">EPS</span>
                  <span className="font-bold text-white">{p.currency === 'INR' ? '₹' : '$'}{p.eps || 'N/A'}</span>
                </div>
                <div className="flex justify-between py-0.5">
                  <span className="text-brand-muted">Book Value</span>
                  <span className="font-bold text-white">{p.currency === 'INR' ? '₹' : '$'}{p.book_value || 'N/A'}</span>
                </div>
                <div className="flex justify-between py-0.5">
                  <span className="text-brand-muted">Beta</span>
                  <span className="font-bold text-white">{p.beta || 'N/A'}</span>
                </div>
              </div>

              {/* Company Info */}
              <div className="space-y-2">
                <h4 className="text-[10px] font-bold text-brand-primary uppercase tracking-wider border-b border-brand-border/40 pb-1">Corporate Profile</h4>
                <div className="flex justify-between py-0.5">
                  <span className="text-brand-muted">CEO</span>
                  <span className="font-bold text-white">{p.ceo || 'N/A'}</span>
                </div>
                <div className="flex justify-between py-0.5">
                  <span className="text-brand-muted">Headquarters</span>
                  <span className="font-bold text-white truncate max-w-[130px]" title={p.headquarters}>{p.headquarters || 'N/A'}</span>
                </div>
                <div className="flex justify-between py-0.5">
                  <span className="text-brand-muted">Exchange</span>
                  <span className="font-bold text-white">{p.exchange || 'N/A'}</span>
                </div>
                <div className="flex justify-between py-0.5">
                  <span className="text-brand-muted">Dividend Yield</span>
                  <span className="font-bold text-white">{(p.dividend_yield * 100)?.toFixed(2)}%</span>
                </div>
                <div className="flex justify-between py-0.5">
                  <span className="text-brand-muted">Website</span>
                  <span className="font-bold text-white">
                    {p.website ? (
                      <a href={p.website} target="_blank" rel="noreferrer" className="text-brand-primary hover:underline truncate max-w-[130px] block">
                        {p.website.replace('https://', '').replace('http://', '').replace('www.', '')}
                      </a>
                    ) : 'N/A'}
                  </span>
                </div>
              </div>

            </div>
          </div>
        </div>

        {/* Technical consensus summary */}
        <div className="space-y-6">
          {/* Signal Indicator Box */}
          <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
            <div className="text-center pb-4 border-b border-brand-border/40">
              <span className="text-[10px] font-bold tracking-wider text-brand-muted uppercase">Consensus Recommendation Engine</span>
              <p className={`mt-2 text-2xl font-extrabold tracking-tight ${
                signal.recommendation?.includes('BUY') ? 'text-brand-success' :
                signal.recommendation?.includes('SELL') ? 'text-brand-danger' :
                'text-brand-warning'
              }`}>
                {signal.recommendation}
              </p>
              <p className="text-xs font-semibold text-brand-muted mt-1">Confidence Factor: {signal.confidence}%</p>
            </div>

            {/* Trading Parameters Grid */}
            <div className="grid grid-cols-2 gap-3 py-4 text-xs">
              <div className="rounded bg-brand-bg/50 p-2 border border-brand-border/20 col-span-2">
                <span className="text-[10px] text-brand-muted font-bold block uppercase">Recommended Entry Range</span>
                <span className="font-bold text-white mt-0.5 block">{signal.entry_range || 'N/A'}</span>
              </div>
              <div className="rounded bg-brand-bg/50 p-2 border border-brand-border/20">
                <span className="text-[10px] text-brand-muted font-bold block uppercase">Stop Loss</span>
                <span className="font-bold text-brand-danger mt-0.5 block">₹{signal.stop_loss || 'N/A'}</span>
              </div>
              <div className="rounded bg-brand-bg/50 p-2 border border-brand-border/20">
                <span className="text-[10px] text-brand-muted font-bold block uppercase">Expected Return</span>
                <span className="font-bold text-brand-success mt-0.5 block">+{signal.expected_return || 0}%</span>
              </div>
              <div className="rounded bg-brand-bg/50 p-2 border border-brand-border/20">
                <span className="text-[10px] text-brand-muted font-bold block uppercase">Target 1</span>
                <span className="font-bold text-brand-success mt-0.5 block">₹{signal.target_1 || 'N/A'}</span>
              </div>
              <div className="rounded bg-brand-bg/50 p-2 border border-brand-border/20">
                <span className="text-[10px] text-brand-muted font-bold block uppercase">Target 2</span>
                <span className="font-bold text-brand-success mt-0.5 block">₹{signal.target_2 || 'N/A'}</span>
              </div>
            </div>

            <div className="border-t border-brand-border/40 pt-4 text-left space-y-2">
              <span className="text-[10px] font-bold text-brand-muted uppercase block">Engine Reasoning Analysis</span>
              {signal.reasons?.map((reason, idx) => (
                <div key={idx} className="flex items-start gap-2 text-[10px] text-brand-text leading-tight">
                  <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-brand-primary"></span>
                  <span>{reason}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Key Indicators Board */}
          <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
            <h3 className="text-sm font-bold text-white mb-4">Technical Indicators Panel</h3>
            <div className="grid grid-cols-2 gap-x-4 gap-y-2 text-[11px]">
              
              {/* Oscillators */}
              <div className="space-y-2 col-span-2 border-b border-brand-border/40 pb-2 mb-1">
                <span className="text-[10px] font-bold text-brand-primary uppercase tracking-wider block">Oscillators & Momentum</span>
                <div className="grid grid-cols-2 gap-x-4 gap-y-1">
                  <div className="flex justify-between py-0.5 border-b border-brand-border/20">
                    <span className="text-brand-muted">RSI (14)</span>
                    <span className="font-bold text-white">{ind.RSI || 'N/A'}</span>
                  </div>
                  <div className="flex justify-between py-0.5 border-b border-brand-border/20">
                    <span className="text-brand-muted">Stoch RSI</span>
                    <span className="font-bold text-white">{ind.Stoch_RSI?.toFixed(3) || 'N/A'}</span>
                  </div>
                  <div className="flex justify-between py-0.5 border-b border-brand-border/20">
                    <span className="text-brand-muted">MACD Line</span>
                    <span className="font-bold text-white">{ind.MACD || 'N/A'}</span>
                  </div>
                  <div className="flex justify-between py-0.5 border-b border-brand-border/20">
                    <span className="text-brand-muted">MACD Signal</span>
                    <span className="font-bold text-white">{ind.MACD_Signal || 'N/A'}</span>
                  </div>
                  <div className="flex justify-between py-0.5 border-b border-brand-border/20">
                    <span className="text-brand-muted">CCI (20)</span>
                    <span className="font-bold text-white">{ind.CCI?.toFixed(2) || 'N/A'}</span>
                  </div>
                  <div className="flex justify-between py-0.5 border-b border-brand-border/20">
                    <span className="text-brand-muted">MFI (14)</span>
                    <span className="font-bold text-white">{ind.MFI?.toFixed(2) || 'N/A'}</span>
                  </div>
                  <div className="flex justify-between py-0.5">
                    <span className="text-brand-muted">Williams %R</span>
                    <span className="font-bold text-white">{ind.Williams_R?.toFixed(2) || 'N/A'}</span>
                  </div>
                  <div className="flex justify-between py-0.5">
                    <span className="text-brand-muted">ROC (12)</span>
                    <span className="font-bold text-white">{ind.ROC?.toFixed(2)}%</span>
                  </div>
                </div>
              </div>

              {/* Trend & Averages */}
              <div className="space-y-2">
                <span className="text-[10px] font-bold text-brand-primary uppercase tracking-wider block">Moving Averages</span>
                <div className="space-y-1">
                  <div className="flex justify-between py-0.5 border-b border-brand-border/20">
                    <span className="text-brand-muted">SMA 20</span>
                    <span className="font-bold text-white">₹{ind.SMA_20 || 'N/A'}</span>
                  </div>
                  <div className="flex justify-between py-0.5 border-b border-brand-border/20">
                    <span className="text-brand-muted">SMA 50</span>
                    <span className="font-bold text-white">₹{ind.SMA_50 || 'N/A'}</span>
                  </div>
                  <div className="flex justify-between py-0.5 border-b border-brand-border/20">
                    <span className="text-brand-muted">SMA 100</span>
                    <span className="font-bold text-white">₹{ind.SMA_100 || 'N/A'}</span>
                  </div>
                  <div className="flex justify-between py-0.5 border-b border-brand-border/20">
                    <span className="text-brand-muted">SMA 200</span>
                    <span className="font-bold text-white">₹{ind.SMA_200 || 'N/A'}</span>
                  </div>
                  <div className="flex justify-between py-0.5 border-b border-brand-border/20">
                    <span className="text-brand-muted">EMA 20</span>
                    <span className="font-bold text-white">₹{ind.EMA_20 || 'N/A'}</span>
                  </div>
                  <div className="flex justify-between py-0.5 border-b border-brand-border/20">
                    <span className="text-brand-muted">EMA 50</span>
                    <span className="font-bold text-white">₹{ind.EMA_50 || 'N/A'}</span>
                  </div>
                  <div className="flex justify-between py-0.5">
                    <span className="text-brand-muted">EMA 200</span>
                    <span className="font-bold text-white">₹{ind.EMA_200 || 'N/A'}</span>
                  </div>
                </div>
              </div>

              {/* Volatility & Flow */}
              <div className="space-y-2">
                <span className="text-[10px] font-bold text-brand-primary uppercase tracking-wider block">Trend Strength & Vol</span>
                <div className="space-y-1">
                  <div className="flex justify-between py-0.5 border-b border-brand-border/20">
                    <span className="text-brand-muted">ADX (14)</span>
                    <span className="font-bold text-white">{ind.ADX?.toFixed(2) || 'N/A'}</span>
                  </div>
                  <div className="flex justify-between py-0.5 border-b border-brand-border/20">
                    <span className="text-brand-muted">ATR (14)</span>
                    <span className="font-bold text-white">₹{ind.ATR?.toFixed(2) || 'N/A'}</span>
                  </div>
                  <div className="flex justify-between py-0.5 border-b border-brand-border/20">
                    <span className="text-brand-muted">CMF (20)</span>
                    <span className="font-bold text-white">{ind.CMF?.toFixed(3) || 'N/A'}</span>
                  </div>
                  <div className="flex justify-between py-0.5 border-b border-brand-border/20">
                    <span className="text-brand-muted">VWAP</span>
                    <span className="font-bold text-white">₹{ind.VWAP || 'N/A'}</span>
                  </div>
                  <div className="flex justify-between py-0.5 border-b border-brand-border/20">
                    <span className="text-brand-muted">BB Upper</span>
                    <span className="font-bold text-white">₹{ind.BB_Upper || 'N/A'}</span>
                  </div>
                  <div className="flex justify-between py-0.5 border-b border-brand-border/20">
                    <span className="text-brand-muted">BB Lower</span>
                    <span className="font-bold text-white">₹{ind.BB_Lower || 'N/A'}</span>
                  </div>
                  <div className="flex justify-between py-0.5">
                    <span className="text-brand-muted">Ichimoku Conversion</span>
                    <span className="font-bold text-white">₹{ind.Ichimoku_Conv?.toFixed(2) || 'N/A'}</span>
                  </div>
                </div>
              </div>

            </div>
          </div>

          {/* Support & Resistance pivots */}
          <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
            <h3 className="text-sm font-bold text-white mb-4">Key Support / Resistance Pivot Points</h3>
            <div className="space-y-3">
              <div className="flex items-center justify-between text-xs py-1 border-b border-brand-border/40">
                <span className="text-brand-muted">Resistance 2 (R2)</span>
                <span className="font-bold text-brand-danger">₹{levels.pivot_points?.R2 || 'N/A'}</span>
              </div>
              <div className="flex items-center justify-between text-xs py-1 border-b border-brand-border/40">
                <span className="text-brand-muted">Resistance 1 (R1)</span>
                <span className="font-bold text-brand-danger">₹{levels.pivot_points?.R1 || 'N/A'}</span>
              </div>
              <div className="flex items-center justify-between text-xs py-1 border-b border-brand-border/40">
                <span className="text-brand-muted">Pivot Point (PP)</span>
                <span className="font-bold text-white">₹{levels.pivot_points?.PP || 'N/A'}</span>
              </div>
              <div className="flex items-center justify-between text-xs py-1 border-b border-brand-border/40">
                <span className="text-brand-muted">Support 1 (S1)</span>
                <span className="font-bold text-brand-success">₹{levels.pivot_points?.S1 || 'N/A'}</span>
              </div>
              <div className="flex items-center justify-between text-xs py-1">
                <span className="text-brand-muted">Support 2 (S2)</span>
                <span className="font-bold text-brand-success">₹{levels.pivot_points?.S2 || 'N/A'}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Buy Trade Dialog Modal */}
      {showBuyModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm px-4">
          <div className="w-full max-w-sm rounded-xl border border-brand-border bg-brand-surface p-6 shadow-2xl">
            <h3 className="text-sm font-bold text-white mb-4">Add Position: {symbol}</h3>
            
            {buySuccess && (
              <div className="mb-4 rounded bg-brand-success/15 border border-brand-success p-3 text-center text-xs text-brand-success">
                {buySuccess}
              </div>
            )}
            {buyError && (
              <div className="mb-4 rounded bg-brand-danger/15 border border-brand-danger p-3 text-center text-xs text-brand-danger">
                {buyError}
              </div>
            )}

            <form onSubmit={handleBuySubmit} className="space-y-4">
              <div>
                <label className="block text-[10px] font-semibold text-brand-muted mb-1 uppercase">Shares Quantity</label>
                <input
                  type="number"
                  step="any"
                  value={shares}
                  onChange={(e) => setShares(parseFloat(e.target.value) || 0)}
                  className="w-full rounded bg-brand-bg border border-brand-border px-3 py-2 text-xs text-brand-text outline-none"
                  required
                />
              </div>

              <div>
                <label className="block text-[10px] font-semibold text-brand-muted mb-1 uppercase">Purchase Price (₹)</label>
                <input
                  type="number"
                  step="any"
                  value={buyPrice}
                  onChange={(e) => setBuyPrice(parseFloat(e.target.value) || 0)}
                  className="w-full rounded bg-brand-bg border border-brand-border px-3 py-2 text-xs text-brand-text outline-none"
                  required
                />
              </div>

              <div className="flex gap-2 justify-end pt-2">
                <button
                  type="button"
                  onClick={() => setShowBuyModal(false)}
                  className="rounded border border-brand-border bg-transparent px-4 py-2 text-xs text-brand-muted hover:text-brand-text hover:bg-brand-active"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="rounded bg-brand-primary px-4 py-2 text-xs font-bold text-white hover:bg-brand-primary/95"
                >
                  Submit Trade
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default Stocks;
