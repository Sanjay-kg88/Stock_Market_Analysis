import React, { useState } from 'react';
import { useStock } from '../../context/StockContext';
import { addToWatchlist } from '../../services/watchlistService';
import { buyStock } from '../../services/portfolioService';
import TradingViewChart from '../../components/charts/TradingViewChart';
import {
  FiEye,
  FiPlusCircle,
  FiCheck,
  FiRefreshCw,
  FiClock,
  FiAlertTriangle,
} from 'react-icons/fi';

const TIMEFRAMES = ['1m', '5m', '10m', '15m', '30m', '1h', '1D', '1W', '1M', '3M', '6M', '1Y', '5Y', 'MAX'];

const Stocks = () => {
  const {
    symbol,
    profile,
    history,
    hasVolume,
    indicators,
    timeframe,
    loading,
    historyLoading,
    error,
    liveTick,
    selectTimeframe,
    refetch,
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
    if (profile?.live_price) {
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
        <span className="ml-3 text-sm font-semibold">Loading Upstox Market Data...</span>
      </div>
    );
  }

  const p = profile || {};
  const ind = indicators?.indicators || {};
  const levels = indicators?.levels || {};
  const pa = indicators?.price_action || {};
  const signal = indicators?.signal || { recommendation: 'HOLD', confidence: 0, reasons: [] };

  const hasLivePrice = p.live_price !== undefined && p.live_price !== null && p.live_price > 0;
  const sign = (p.price_change ?? 0) >= 0 ? '+' : '';
  const isBullish = (p.price_change ?? 0) >= 0;
  const dataStatus = p.data_status || (error ? 'API DISCONNECTED' : 'DATA UNAVAILABLE');

  const statusColor =
    dataStatus === 'LIVE'
      ? 'text-brand-success bg-brand-success/10 border-brand-success/30'
      : dataStatus === 'MARKET CLOSED' || dataStatus === 'MARKET_CLOSED'
      ? 'text-brand-warning bg-brand-warning/10 border-brand-warning/30'
      : 'text-brand-danger bg-brand-danger/10 border-brand-danger/30';

  return (
    <div className="space-y-6">
      {/* Top Header Section */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h2 className="text-2xl font-bold text-white">{p.trading_symbol || p.symbol || symbol}</h2>
            {p.exchange && (
              <span className="rounded bg-brand-active border border-brand-border px-2 py-0.5 text-[10px] font-bold text-brand-muted">
                {p.exchange}
              </span>
            )}
            {p.sector && (
              <span className="rounded bg-brand-active border border-brand-border px-2 py-0.5 text-[10px] text-brand-muted">
                {p.sector}
              </span>
            )}
            <span className={`rounded border px-2 py-0.5 text-[10px] font-black uppercase ${statusColor}`}>
              {dataStatus}
            </span>
          </div>
          <h1 className="text-xs font-semibold text-brand-muted mt-1">
            {p.name || symbol} {p.instrument_key ? `· ${p.instrument_key}` : ''} · Provider: {p.provider || 'Upstox'}
          </h1>
        </div>

        {/* Live quote & Actions */}
        <div className="flex flex-wrap items-center gap-4">
          <div className="text-right">
            <div className="flex items-center justify-end gap-2 mb-0.5">
              <p className="text-2xl font-bold text-white">
                {hasLivePrice ? `₹${Number(p.live_price).toLocaleString('en-IN', { minimumFractionDigits: 2 })}` : '—'}
              </p>
            </div>
            {hasLivePrice && (
              <span className={`text-xs font-semibold flex items-center justify-end gap-0.5 ${isBullish ? 'text-brand-success' : 'text-brand-danger'}`}>
                {sign}{Number(p.price_change ?? 0).toFixed(2)} ({sign}{Number(p.price_change_percent ?? 0).toFixed(2)}%)
              </span>
            )}
            {(p.exchange_timestamp || p.last_updated) && (
              <span className="text-[10px] text-brand-muted flex items-center justify-end gap-1 mt-0.5">
                <FiClock /> {new Date(p.exchange_timestamp || p.last_updated).toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' })} IST
              </span>
            )}
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={refetch}
              className="flex items-center gap-1.5 rounded-lg border border-brand-border bg-brand-surface px-3 py-2 text-xs font-bold text-brand-text hover:bg-brand-active transition-colors"
              title="Refresh Quote & Candles"
            >
              <FiRefreshCw />
            </button>
            <button
              onClick={handleAddWatchlist}
              className="flex items-center gap-2 rounded-lg border border-brand-border bg-brand-surface px-4 py-2 text-xs font-bold text-brand-text hover:bg-brand-active transition-colors"
            >
              {watchlistSuccess ? <FiCheck className="text-brand-success" /> : <FiEye />}
              {watchlistSuccess || 'Watchlist'}
            </button>
            <button
              onClick={handleBuyModalOpen}
              disabled={!hasLivePrice}
              className="flex items-center gap-2 rounded-lg bg-brand-primary px-4 py-2 text-xs font-bold text-white hover:bg-brand-primary/95 transition-colors disabled:opacity-40"
            >
              <FiPlusCircle />
              Buy / Position
            </button>
          </div>
        </div>
      </div>

      {/* Explicit Error / Setup Notice (never display fake prices) */}
      {(error || p.error) && (
        <div className="rounded-xl border border-brand-warning/40 bg-brand-warning/10 p-4 text-xs text-brand-warning flex items-start gap-3">
          <FiAlertTriangle className="text-lg shrink-0 mt-0.5" />
          <div>
            <p className="font-bold text-white">Market Data Notice ({dataStatus})</p>
            <p className="mt-0.5 text-brand-muted">{error || p.error}</p>
          </div>
        </div>
      )}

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
                  MA & BB Overlays
                </button>
              </div>

              {/* Timeframe Selectors */}
              <div className="flex flex-wrap gap-1 bg-brand-bg p-1 rounded-lg">
                {TIMEFRAMES.map((tf) => (
                  <button
                    key={tf}
                    onClick={() => selectTimeframe(tf)}
                    className={`rounded px-2 py-1 text-[10px] font-bold ${timeframe === tf ? 'bg-brand-active text-white' : 'text-brand-muted hover:text-brand-text'}`}
                  >
                    {tf}
                  </button>
                ))}
              </div>
            </div>

            {historyLoading ? (
              <div className="flex h-[400px] items-center justify-center text-brand-muted">
                <div className="h-6 w-6 animate-spin rounded-full border-2 border-brand-primary border-t-transparent"></div>
              </div>
            ) : (
              <TradingViewChart
                data={history}
                indicators={showSMA}
                type={chartType}
                hasVolume={hasVolume}
                timeframe={timeframe}
                liveTick={liveTick}
              />
            )}
          </div>

          {/* Session Metrics & Market Depth */}
          <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
            <h3 className="text-sm font-bold text-white mb-4">Session Quote & Exchange Details</h3>
            <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 md:grid-cols-3 text-xs">
              <div className="space-y-2">
                <h4 className="text-[10px] font-bold text-brand-primary uppercase tracking-wider border-b border-brand-border/40 pb-1">OHLCV Snapshot</h4>
                <div className="flex justify-between py-0.5"><span className="text-brand-muted">Open</span><span className="font-bold text-white">{p.open ? `₹${p.open.toLocaleString('en-IN')}` : '—'}</span></div>
                <div className="flex justify-between py-0.5"><span className="text-brand-muted">Day High</span><span className="font-bold text-white">{p.day_high ? `₹${p.day_high.toLocaleString('en-IN')}` : '—'}</span></div>
                <div className="flex justify-between py-0.5"><span className="text-brand-muted">Day Low</span><span className="font-bold text-white">{p.day_low ? `₹${p.day_low.toLocaleString('en-IN')}` : '—'}</span></div>
                <div className="flex justify-between py-0.5"><span className="text-brand-muted">Prev Close</span><span className="font-bold text-white">{p.previous_close ? `₹${p.previous_close.toLocaleString('en-IN')}` : '—'}</span></div>
                <div className="flex justify-between py-0.5"><span className="text-brand-muted">Volume</span><span className="font-bold text-white">{p.has_volume && p.volume !== null ? p.volume.toLocaleString('en-IN') : 'N/A'}</span></div>
              </div>

              <div className="space-y-2">
                <h4 className="text-[10px] font-bold text-brand-primary uppercase tracking-wider border-b border-brand-border/40 pb-1">Order Flow & Limits</h4>
                <div className="flex justify-between py-0.5"><span className="text-brand-muted">Avg Traded Price</span><span className="font-bold text-white">{p.average_price ? `₹${p.average_price}` : '—'}</span></div>
                <div className="flex justify-between py-0.5"><span className="text-brand-muted">Lower Circuit</span><span className="font-bold text-white">{p.lower_circuit_limit ? `₹${p.lower_circuit_limit}` : '—'}</span></div>
                <div className="flex justify-between py-0.5"><span className="text-brand-muted">Upper Circuit</span><span className="font-bold text-white">{p.upper_circuit_limit ? `₹${p.upper_circuit_limit}` : '—'}</span></div>
                <div className="flex justify-between py-0.5"><span className="text-brand-muted">Total Buy Qty</span><span className="font-bold text-brand-success">{p.total_buy_quantity ? p.total_buy_quantity.toLocaleString('en-IN') : '—'}</span></div>
                <div className="flex justify-between py-0.5"><span className="text-brand-muted">Total Sell Qty</span><span className="font-bold text-brand-danger">{p.total_sell_quantity ? p.total_sell_quantity.toLocaleString('en-IN') : '—'}</span></div>
              </div>

              <div className="space-y-2">
                <h4 className="text-[10px] font-bold text-brand-primary uppercase tracking-wider border-b border-brand-border/40 pb-1">Price Action</h4>
                <div className="flex justify-between py-0.5"><span className="text-brand-muted">Trend</span><span className="font-bold text-white">{pa.price_trend || '—'}</span></div>
                <div className="flex justify-between py-0.5"><span className="text-brand-muted">Breakout</span><span className="font-bold text-white">{pa.breakout_signal || '—'}</span></div>
                <div className="flex justify-between py-0.5"><span className="text-brand-muted">Gap</span><span className="font-bold text-white">{pa.gap_type ? `${pa.gap_type} (${pa.gap_percent}%)` : '—'}</span></div>
                <div className="flex justify-between py-0.5"><span className="text-brand-muted">Patterns</span><span className="font-bold text-white truncate max-w-[130px]">{pa.candlestick_patterns?.length ? pa.candlestick_patterns.join(', ') : 'None'}</span></div>
              </div>
            </div>

            {/* 5-Level Market Depth when available */}
            {p.depth && (p.depth.buy?.length > 0 || p.depth.sell?.length > 0) && (
              <div className="mt-6 pt-4 border-t border-brand-border/40">
                <h4 className="text-[10px] font-bold text-brand-primary uppercase tracking-wider mb-3">Market Depth (Top 5 Bid / Ask)</h4>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                  <div className="rounded-lg bg-brand-bg/50 p-3 border border-brand-border/30">
                    <div className="flex justify-between text-[10px] font-bold text-brand-success uppercase pb-1 border-b border-brand-border/30">
                      <span>Bid Price</span><span>Qty</span>
                    </div>
                    {p.depth.buy.map((b, i) => (
                      <div key={i} className="flex justify-between py-1">
                        <span className="text-brand-success font-semibold">₹{b.price}</span>
                        <span className="text-white">{b.quantity?.toLocaleString('en-IN')}</span>
                      </div>
                    ))}
                  </div>
                  <div className="rounded-lg bg-brand-bg/50 p-3 border border-brand-border/30">
                    <div className="flex justify-between text-[10px] font-bold text-brand-danger uppercase pb-1 border-b border-brand-border/30">
                      <span>Ask Price</span><span>Qty</span>
                    </div>
                    {p.depth.sell.map((s, i) => (
                      <div key={i} className="flex justify-between py-1">
                        <span className="text-brand-danger font-semibold">₹{s.price}</span>
                        <span className="text-white">{s.quantity?.toLocaleString('en-IN')}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Technical Indicators & Pivot Levels */}
        <div className="space-y-6">
          <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
            <div className="text-center pb-4 border-b border-brand-border/40">
              <span className="text-[10px] font-bold tracking-wider text-brand-muted uppercase">Technical Indicator Signal</span>
              <p className={`mt-2 text-2xl font-extrabold tracking-tight ${
                signal.recommendation?.includes('BUY') ? 'text-brand-success' :
                signal.recommendation?.includes('SELL') ? 'text-brand-danger' : 'text-brand-warning'
              }`}>
                {signal.recommendation}
              </p>
              <p className="text-xs font-semibold text-brand-muted mt-1">Rule Score: {signal.confidence}%</p>
            </div>

            <div className="grid grid-cols-2 gap-3 py-4 text-xs">
              <div className="rounded bg-brand-bg/50 p-2 border border-brand-border/20 col-span-2">
                <span className="text-[10px] text-brand-muted font-bold block uppercase">ATR Entry Band</span>
                <span className="font-bold text-white mt-0.5 block">{signal.entry_range || '—'}</span>
              </div>
              <div className="rounded bg-brand-bg/50 p-2 border border-brand-border/20">
                <span className="text-[10px] text-brand-muted font-bold block uppercase">Stop Loss</span>
                <span className="font-bold text-brand-danger mt-0.5 block">{signal.stop_loss ? `₹${signal.stop_loss}` : '—'}</span>
              </div>
              <div className="rounded bg-brand-bg/50 p-2 border border-brand-border/20">
                <span className="text-[10px] text-brand-muted font-bold block uppercase">Target 1</span>
                <span className="font-bold text-brand-success mt-0.5 block">{signal.target_1 ? `₹${signal.target_1}` : '—'}</span>
              </div>
            </div>

            <div className="border-t border-brand-border/40 pt-4 text-left space-y-2">
              <span className="text-[10px] font-bold text-brand-muted uppercase block">Technical Observations</span>
              {signal.reasons?.length ? signal.reasons.map((reason, idx) => (
                <div key={idx} className="flex items-start gap-2 text-[10px] text-brand-text leading-tight">
                  <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-brand-primary"></span>
                  <span>{reason}</span>
                </div>
              )) : <p className="text-[10px] text-brand-muted">Connect Upstox for live indicator computation.</p>}
            </div>
          </div>

          <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
            <h3 className="text-sm font-bold text-white mb-4">Technical Indicators Panel</h3>
            <div className="grid grid-cols-2 gap-x-4 gap-y-1.5 text-[11px]">
              {[
                ['RSI (14)', ind.RSI],
                ['Stoch K / D', ind.Stoch_K !== undefined && ind.Stoch_K !== null ? `${ind.Stoch_K} / ${ind.Stoch_D}` : null],
                ['MACD / Sig', ind.MACD !== undefined && ind.MACD !== null ? `${ind.MACD} / ${ind.MACD_Signal}` : null],
                ['ADX (14)', ind.ADX],
                ['Supertrend', ind.Supertrend ? `${ind.Supertrend} (${ind.Supertrend_Direction})` : null],
                ['CCI (20)', ind.CCI],
                ['Williams %R', ind.Williams_R],
                ['ROC (12)', ind.ROC !== null && ind.ROC !== undefined ? `${ind.ROC}%` : null],
                ['SMA 5 / 20', ind.SMA_5 && ind.SMA_20 ? `${ind.SMA_5} / ${ind.SMA_20}` : null],
                ['SMA 50 / 200', ind.SMA_50 && ind.SMA_200 ? `${ind.SMA_50} / ${ind.SMA_200}` : null],
                ['EMA 9 / 20', ind.EMA_9 && ind.EMA_20 ? `${ind.EMA_9} / ${ind.EMA_20}` : null],
                ['ATR (14)', ind.ATR],
                ['Hist. Vol (20)', ind.Historical_Volatility !== null && ind.Historical_Volatility !== undefined ? `${ind.Historical_Volatility}%` : null],
                ['RVOL', indicators?.has_volume ? ind.Relative_Volume : 'N/A'],
                ['VWAP', indicators?.has_volume ? ind.VWAP : 'N/A'],
                ['MFI (14)', indicators?.has_volume ? ind.MFI : 'N/A'],
              ].map(([label, val]) => (
                <div key={label} className="flex justify-between py-1 border-b border-brand-border/20">
                  <span className="text-brand-muted">{label}</span>
                  <span className="font-bold text-white">{val !== null && val !== undefined ? val : '—'}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
            <h3 className="text-sm font-bold text-white mb-4">Support & Resistance Pivots</h3>
            <div className="space-y-2 text-xs">
              <div className="flex justify-between py-1 border-b border-brand-border/30"><span className="text-brand-muted">Resistance 2 (R2)</span><span className="font-bold text-brand-danger">{levels.pivot_points?.R2 ? `₹${levels.pivot_points.R2}` : '—'}</span></div>
              <div className="flex justify-between py-1 border-b border-brand-border/30"><span className="text-brand-muted">Resistance 1 (R1)</span><span className="font-bold text-brand-danger">{levels.pivot_points?.R1 ? `₹${levels.pivot_points.R1}` : '—'}</span></div>
              <div className="flex justify-between py-1 border-b border-brand-border/30"><span className="text-brand-muted">Pivot Point (PP)</span><span className="font-bold text-white">{levels.pivot_points?.PP ? `₹${levels.pivot_points.PP}` : '—'}</span></div>
              <div className="flex justify-between py-1 border-b border-brand-border/30"><span className="text-brand-muted">Support 1 (S1)</span><span className="font-bold text-brand-success">{levels.pivot_points?.S1 ? `₹${levels.pivot_points.S1}` : '—'}</span></div>
              <div className="flex justify-between py-1"><span className="text-brand-muted">Support 2 (S2)</span><span className="font-bold text-brand-success">{levels.pivot_points?.S2 ? `₹${levels.pivot_points.S2}` : '—'}</span></div>
            </div>
          </div>
        </div>
      </div>

      {/* Buy Trade Dialog Modal */}
      {showBuyModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm px-4">
          <div className="w-full max-w-sm rounded-xl border border-brand-border bg-brand-surface p-6 shadow-2xl">
            <h3 className="text-sm font-bold text-white mb-4">Add Position: {symbol}</h3>
            {buySuccess && <div className="mb-4 rounded bg-brand-success/15 border border-brand-success p-3 text-center text-xs text-brand-success">{buySuccess}</div>}
            {buyError && <div className="mb-4 rounded bg-brand-danger/15 border border-brand-danger p-3 text-center text-xs text-brand-danger">{buyError}</div>}
            <form onSubmit={handleBuySubmit} className="space-y-4">
              <div>
                <label className="block text-[10px] font-semibold text-brand-muted mb-1 uppercase">Shares Quantity</label>
                <input type="number" step="any" value={shares} onChange={(e) => setShares(parseFloat(e.target.value) || 0)} className="w-full rounded bg-brand-bg border border-brand-border px-3 py-2 text-xs text-brand-text outline-none" required />
              </div>
              <div>
                <label className="block text-[10px] font-semibold text-brand-muted mb-1 uppercase">Purchase Price (₹)</label>
                <input type="number" step="any" value={buyPrice} onChange={(e) => setBuyPrice(parseFloat(e.target.value) || 0)} className="w-full rounded bg-brand-bg border border-brand-border px-3 py-2 text-xs text-brand-text outline-none" required />
              </div>
              <div className="flex gap-2 justify-end pt-2">
                <button type="button" onClick={() => setShowBuyModal(false)} className="rounded border border-brand-border px-4 py-2 text-xs text-brand-muted hover:text-brand-text">Cancel</button>
                <button type="submit" className="rounded bg-brand-primary px-4 py-2 text-xs font-bold text-white">Submit Trade</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default Stocks;
