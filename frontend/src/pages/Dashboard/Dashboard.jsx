import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { getMarketOverview, getVixAnalytics } from '../../services/dashboardService';
import { getPortfolioSummary } from '../../services/portfolioService';
import { getWatchlist } from '../../services/watchlistService';
import { useStock } from '../../context/StockContext';
import {
  FiTrendingUp,
  FiTrendingDown,
  FiBriefcase,
  FiEye,
  FiCpu,
  FiArrowUpRight,
  FiArrowDownRight,
  FiClock,
  FiAlertTriangle,
  FiRefreshCw,
} from 'react-icons/fi';
import { motion, AnimatePresence } from 'framer-motion';

import VolatilityGauge from '../../components/VolatilityGauge';
import FearGreedMeter from '../../components/FearGreedMeter';
import CorrelationHeatmap from '../../components/CorrelationHeatmap';
import VIXForecastChart from '../../components/VIXForecastChart';
import OptionsAnalytics from '../../components/OptionsAnalytics';
import SectorHeatmap from '../../components/SectorHeatmap';
import RiskMeter from '../../components/RiskMeter';
import AIRecommendationCard from '../../components/AIRecommendationCard';
import MarketBreadth from '../../components/MarketBreadth';

const Dashboard = () => {
  const { selectStock, liveQuotes } = useStock();
  const navigate = useNavigate();

  const [activeTab, setActiveTab] = useState('vix-intelligence');
  const [market, setMarket] = useState(null);
  const [portfolio, setPortfolio] = useState(null);
  const [watchlist, setWatchlist] = useState([]);
  const [vixDetails, setVixDetails] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadDashboardData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [marketData, portfolioData, watchlistData, vixData] = await Promise.all([
        getMarketOverview().catch(() => null),
        getPortfolioSummary().catch(() => null),
        getWatchlist().catch(() => []),
        getVixAnalytics().catch(() => null),
      ]);

      setMarket(marketData);
      if (portfolioData && !portfolioData.error) setPortfolio(portfolioData);
      setWatchlist(Array.isArray(watchlistData) ? watchlistData : []);
      setVixDetails(vixData);
    } catch (err) {
      console.error('Failed to load dashboard data:', err);
      setError('Failed to refresh volatility dashboard. Check server connection.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboardData();
  }, []);

  const handleStockClick = (symbol) => {
    selectStock(symbol);
    navigate('/stocks');
  };

  if (loading) {
    return (
      <div className="flex h-[calc(100vh-10rem)] items-center justify-center text-brand-muted">
        <div className="flex flex-col items-center gap-3">
          <div className="h-8 w-8 animate-spin rounded-full border-2 border-brand-primary border-t-transparent"></div>
          <span className="text-sm font-semibold tracking-wider uppercase text-brand-muted">Connecting Upstox Volatility Terminal...</span>
        </div>
      </div>
    );
  }

  const indices = market?.indices || {};
  const vixInfo = vixDetails?.vix_details || {};
  const fg = vixDetails?.fear_greed || { score: null, label: 'UNAVAILABLE' };
  const risk = vixDetails?.risk_engine || null;
  const volComp = vixDetails?.volatility_comparison || null;
  const spike = vixDetails?.spike_detection || null;
  const dataStatus = market?.data_status || vixDetails?.data_status || 'API_DISCONNECTED';

  // Overlay live WebSocket tick on India VIX if available
  const liveVixTick = liveQuotes['NSE_INDEX|India VIX'];
  const vixVal = liveVixTick?.live_price > 0 ? liveVixTick.live_price : vixInfo.value;
  const vixChange = liveVixTick?.price_change ?? vixInfo.change;
  const vixChangePct = liveVixTick?.price_change_percent ?? vixInfo.change_percent;

  return (
    <div className="space-y-6">
      {/* Top Banner and Terminal Navigation */}
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between border-b border-brand-border/60 pb-5">
        <div>
          <div className="flex items-center gap-2">
            <span className={`flex h-2 w-2 rounded-full ${market?.authenticated ? 'bg-brand-success animate-ping' : 'bg-brand-warning'}`}></span>
            <h2 className="text-xl font-black tracking-tight text-white uppercase">VOLATIQ Volatility Terminal</h2>
            <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-brand-primary/15 text-brand-primary uppercase">
              {dataStatus}
            </span>
          </div>
          <p className="text-xs text-brand-muted mt-0.5">India VIX Intelligence Dashboard &amp; Upstox Live Market Console</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex bg-brand-bg/80 p-1 rounded-xl border border-brand-border max-w-fit">
            {[
              ['vix-intelligence', 'VIX Intelligence'],
              ['options-hedging', 'Options & Hedging'],
              ['market-macro', 'Market & Macro'],
            ].map(([id, label]) => (
              <button
                key={id}
                onClick={() => setActiveTab(id)}
                className={`rounded-lg px-4 py-2 text-xs font-black uppercase tracking-wider transition-all duration-200 ${
                  activeTab === id ? 'bg-brand-active text-white shadow-md' : 'text-brand-muted hover:text-white'
                }`}
              >
                {label}
              </button>
            ))}
          </div>
          <button
            onClick={loadDashboardData}
            className="rounded-lg border border-brand-border bg-brand-surface p-2.5 text-brand-muted hover:text-white"
            title="Refresh Dashboard"
          >
            <FiRefreshCw className="text-xs" />
          </button>
        </div>
      </div>

      {(error || market?.error || vixDetails?.error) && (
        <div className="rounded-xl bg-brand-warning/10 border border-brand-warning/40 p-3.5 text-xs text-brand-warning flex items-center gap-2.5">
          <FiAlertTriangle className="text-lg shrink-0" />
          <span>{error || market?.error || vixDetails?.error}</span>
        </div>
      )}

      {/* AI Market Consensus Global Ticker Bar */}
      <div className="rounded-xl border border-brand-border bg-brand-surface/40 backdrop-blur-md p-4 flex items-start gap-4">
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-primary/10 text-brand-primary shrink-0 text-lg">
          <FiCpu />
        </div>
        <div className="text-xs leading-relaxed text-brand-text">
          <span className="font-extrabold text-white uppercase block mb-0.5">Market Volatility &amp; Sentiment Summary</span>
          News sentiment: <strong>{market?.market_sentiment?.overall_sentiment || 'UNAVAILABLE'}</strong>
          {market?.market_sentiment?.sample_size > 0 && (
            <> (Positive: {market.market_sentiment.positive_percent}%, Negative: {market.market_sentiment.negative_percent}%)</>
          )}
          . India VIX: <strong>{vixVal !== null && vixVal !== undefined ? vixVal.toFixed(2) : 'Unavailable'}</strong>
          {vixChange !== null && vixChange !== undefined ? ` (${vixChange >= 0 ? '+' : ''}${Number(vixChange).toFixed(2)})` : ''}.{' '}
          <span className="text-brand-warning font-semibold">{vixInfo.description}</span>
        </div>
      </div>

      <AnimatePresence mode="wait">
        <motion.div
          key={activeTab}
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -12 }}
          transition={{ duration: 0.2 }}
        >
          {/* TAB 1: VIX INTELLIGENCE CENTER */}
          {activeTab === 'vix-intelligence' && (
            <div className="space-y-6">
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md p-6 flex flex-col justify-between shadow-lg">
                  <div>
                    <span className="text-[10px] font-bold text-brand-muted uppercase tracking-wider block">Live India VIX Metrics</span>
                    <div className="flex items-baseline justify-between mt-2">
                      <p className="text-4xl font-black text-white">{vixVal !== null && vixVal !== undefined ? Number(vixVal).toFixed(2) : '—'}</p>
                      {vixChange !== null && vixChange !== undefined && (
                        <span className={`text-xs font-extrabold ${vixChange >= 0 ? 'text-brand-danger' : 'text-brand-success'}`}>
                          {vixChange >= 0 ? '+' : ''}{Number(vixChange).toFixed(2)} ({Number(vixChangePct ?? 0).toFixed(2)}%)
                        </span>
                      )}
                    </div>

                    <div className="grid grid-cols-2 gap-4 mt-5 border-t border-brand-border/30 pt-4 text-xs">
                      <div><span className="text-brand-muted block">Open</span><span className="font-extrabold text-white">{vixInfo.open !== null && vixInfo.open !== undefined ? Number(vixInfo.open).toFixed(2) : '—'}</span></div>
                      <div><span className="text-brand-muted block">Prev Close</span><span className="font-extrabold text-white">{vixInfo.prev_close !== null && vixInfo.prev_close !== undefined ? Number(vixInfo.prev_close).toFixed(2) : '—'}</span></div>
                      <div><span className="text-brand-muted block">Daily Range</span><span className="font-extrabold text-white">{vixInfo.low && vixInfo.high ? `${Number(vixInfo.low).toFixed(2)} - ${Number(vixInfo.high).toFixed(2)}` : '—'}</span></div>
                      <div><span className="text-brand-muted block">52W Range</span><span className="font-extrabold text-white">{vixInfo.low_52w && vixInfo.high_52w ? `${Number(vixInfo.low_52w).toFixed(2)} - ${Number(vixInfo.high_52w).toFixed(2)}` : '—'}</span></div>
                    </div>

                    {/* Implied vs Realized HV & Spike Alert */}
                    {volComp && (
                      <div className="mt-4 pt-3 border-t border-brand-border/30 text-[11px] space-y-1">
                        <div className="flex justify-between">
                          <span className="text-brand-muted">NIFTY Realized HV (20D)</span>
                          <span className="font-bold text-white">{volComp.realized_historical_vol_20d !== null ? `${volComp.realized_historical_vol_20d}%` : '—'}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-brand-muted">IV - RV Spread</span>
                          <span className="font-bold text-brand-primary">{volComp.iv_rv_spread !== null ? `${volComp.iv_rv_spread > 0 ? '+' : ''}${volComp.iv_rv_spread}` : '—'}</span>
                        </div>
                        {spike && (
                          <div className={`text-[10px] font-bold pt-1 ${spike.spike_detected ? 'text-brand-danger' : 'text-brand-success'}`}>
                            {spike.message} (z={spike.z_score})
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                  <div className="text-[9px] text-brand-muted leading-tight border-t border-brand-border/30 pt-3 mt-4 flex items-center gap-1.5">
                    <FiClock />
                    <span>Updated: {vixInfo.timestamp ? new Date(vixInfo.timestamp).toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' }) : '—'} · Upstox</span>
                  </div>
                </div>

                <VolatilityGauge value={vixVal} status={vixInfo.status || 'UNAVAILABLE'} description={vixInfo.description} />
                <FearGreedMeter score={fg.score} label={fg.label} />
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="lg:col-span-2">
                  <VIXForecastChart history={vixDetails?.history || []} intraday={vixDetails?.intraday || []} />
                </div>
                <CorrelationHeatmap matrix={vixDetails?.correlations?.matrix || {}} rolling={vixDetails?.correlations?.rolling || []} />
              </div>

              <div className="rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md p-6 shadow-lg">
                <h3 className="text-xs font-bold tracking-wider text-brand-muted uppercase mb-4">Historical Volatility Crisis Benchmarks</h3>
                <div className="overflow-x-auto">
                  <table className="min-w-full text-xs text-left">
                    <thead>
                      <tr className="border-b border-brand-border/60 text-brand-muted font-bold">
                        <th className="py-2 pr-4 uppercase">Crisis Event</th>
                        <th className="py-2 px-4 uppercase text-center">Peak VIX</th>
                        <th className="py-2 px-4 uppercase">Regime</th>
                        <th className="py-2 px-4 uppercase text-center">Recovery (Days)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-brand-border/30">
                      {(vixDetails?.volatility_timeline || []).map((t, idx) => (
                        <tr key={idx} className="hover:bg-brand-bg/20">
                          <td className="py-2.5 pr-4 font-bold text-white">{t.event}</td>
                          <td className="py-2.5 px-4 font-black text-brand-danger text-center">{Number(t.vix_peak).toFixed(2)}</td>
                          <td className="py-2.5 px-4 font-medium text-brand-muted">{t.status}</td>
                          <td className="py-2.5 px-4 font-bold text-brand-primary text-center">{t.recovery_days}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* TAB 2: OPTIONS & HEDGING ENGINE */}
          {activeTab === 'options-hedging' && (
            <div className="space-y-6">
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="lg:col-span-2">
                  <OptionsAnalytics data={vixDetails?.options_analytics} />
                </div>
                <RiskMeter
                  score={risk?.score}
                  level={risk?.level || 'UNAVAILABLE'}
                  drawdown={risk?.stress_test_drawdown}
                />
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="lg:col-span-2">
                  <AIRecommendationCard strategies={vixDetails?.hedging_engine || []} />
                </div>
                <CorrelationHeatmap matrix={vixDetails?.correlations?.matrix || {}} rolling={vixDetails?.correlations?.rolling || []} />
              </div>
            </div>
          )}

          {/* TAB 3: MARKET & MACRO DASHBOARD */}
          {activeTab === 'market-macro' && (
            <div className="space-y-6">
              <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
                {Object.entries(indices).map(([key, item]) => {
                  const liveTick = liveQuotes[item.instrument_key];
                  const val = liveTick?.live_price > 0 ? liveTick.live_price : item.value;
                  const chg = liveTick?.price_change ?? item.change;
                  const pct = liveTick?.price_change_percent ?? item.change_percent;
                  const isUp = (chg ?? 0) >= 0;
                  return (
                    <div
                      key={key}
                      onClick={() => handleStockClick(item.instrument_key)}
                      className="rounded-xl border border-brand-border bg-brand-surface p-4 shadow hover:border-brand-primary/50 cursor-pointer transition-colors"
                    >
                      <div className="flex items-center justify-between mb-0.5">
                        <span className="text-[9px] font-bold text-brand-muted uppercase truncate">{item.name}</span>
                        <span className="text-[8px] font-black text-brand-primary bg-brand-primary/10 px-1 rounded uppercase">Upstox</span>
                      </div>
                      <p className="mt-1 text-base font-extrabold text-white truncate">
                        {val !== null && val !== undefined ? Number(val).toLocaleString('en-IN', { minimumFractionDigits: 2 }) : '—'}
                      </p>
                      {pct !== null && pct !== undefined && (
                        <div className={`mt-1 flex items-center gap-0.5 text-[10px] font-bold ${isUp ? 'text-brand-success' : 'text-brand-danger'}`}>
                          {isUp ? <FiArrowUpRight /> : <FiArrowDownRight />}
                          <span>{Number(pct).toFixed(2)}%</span>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>

              <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
                <MarketBreadth advances={market?.breadth?.advances ?? 0} declines={market?.breadth?.declines ?? 0} />
                <div className="lg:col-span-2">
                  <SectorHeatmap sectors={vixDetails?.sector_heatmap || []} />
                </div>
              </div>

              <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                <div className="rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md p-6 shadow-lg">
                  <div className="flex items-center gap-2 text-xs font-bold text-white mb-4 uppercase tracking-wider">
                    <FiTrendingUp className="text-brand-success text-base" /> Top Gainers (NSE)
                  </div>
                  <div className="divide-y divide-brand-border/40">
                    {market?.gainers?.length ? market.gainers.map((stock) => (
                      <div key={stock.symbol} onClick={() => handleStockClick(stock.symbol)} className="flex items-center justify-between py-2 hover:bg-brand-active/20 px-1 rounded cursor-pointer text-xs">
                        <div>
                          <h4 className="font-bold text-white">{stock.symbol}</h4>
                          <span className="text-[10px] text-brand-muted">{stock.name}</span>
                        </div>
                        <div className="text-right">
                          <p className="font-bold text-white">₹{Number(stock.price).toLocaleString('en-IN')}</p>
                          <span className="text-[10px] font-semibold text-brand-success flex items-center justify-end gap-0.5">
                            <FiArrowUpRight /> {Number(stock.change_percent).toFixed(2)}%
                          </span>
                        </div>
                      </div>
                    )) : <p className="text-xs text-brand-muted py-4 text-center">Connect Upstox to load live NSE gainers.</p>}
                  </div>
                </div>

                <div className="rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md p-6 shadow-lg">
                  <div className="flex items-center gap-2 text-xs font-bold text-white mb-4 uppercase tracking-wider">
                    <FiTrendingDown className="text-brand-danger text-base" /> Top Losers (NSE)
                  </div>
                  <div className="divide-y divide-brand-border/40">
                    {market?.losers?.length ? market.losers.map((stock) => (
                      <div key={stock.symbol} onClick={() => handleStockClick(stock.symbol)} className="flex items-center justify-between py-2 hover:bg-brand-active/20 px-1 rounded cursor-pointer text-xs">
                        <div>
                          <h4 className="font-bold text-white">{stock.symbol}</h4>
                          <span className="text-[10px] text-brand-muted">{stock.name}</span>
                        </div>
                        <div className="text-right">
                          <p className="font-bold text-white">₹{Number(stock.price).toLocaleString('en-IN')}</p>
                          <span className="text-[10px] font-semibold text-brand-danger flex items-center justify-end gap-0.5">
                            <FiArrowDownRight /> {Number(stock.change_percent).toFixed(2)}%
                          </span>
                        </div>
                      </div>
                    )) : <p className="text-xs text-brand-muted py-4 text-center">Connect Upstox to load live NSE losers.</p>}
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
                <div className="rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md p-6 shadow-lg">
                  <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-2 text-xs font-bold text-white uppercase tracking-wider">
                      <FiBriefcase className="text-brand-primary text-base" /> My Portfolio Holdings
                    </div>
                    <button onClick={() => navigate('/portfolio')} className="text-[10px] font-semibold text-brand-primary hover:underline">Terminal View</button>
                  </div>
                  {portfolio ? (
                    <div className="grid grid-cols-2 gap-4 text-xs">
                      <div className="rounded-lg bg-brand-bg/50 p-2.5"><span className="text-[9px] text-brand-muted uppercase font-bold">Invested</span><p className="font-extrabold text-white mt-0.5">₹{portfolio.total_investment?.toLocaleString('en-IN')}</p></div>
                      <div className="rounded-lg bg-brand-bg/50 p-2.5"><span className="text-[9px] text-brand-muted uppercase font-bold">Current Value</span><p className="font-extrabold text-white mt-0.5">₹{portfolio.current_value?.toLocaleString('en-IN')}</p></div>
                      <div className="rounded-lg bg-brand-bg/50 p-2.5"><span className="text-[9px] text-brand-muted uppercase font-bold">Net P&amp;L</span><p className={`font-extrabold mt-0.5 ${portfolio.total_profit >= 0 ? 'text-brand-success' : 'text-brand-danger'}`}>₹{portfolio.total_profit?.toLocaleString('en-IN')}</p></div>
                      <div className="rounded-lg bg-brand-bg/50 p-2.5"><span className="text-[9px] text-brand-muted uppercase font-bold">ROI</span><p className={`font-extrabold mt-0.5 ${portfolio.roi_percent >= 0 ? 'text-brand-success' : 'text-brand-danger'}`}>{portfolio.roi_percent?.toFixed(2)}%</p></div>
                    </div>
                  ) : (
                    <div className="text-center py-6 text-xs text-brand-muted">No active holdings registered.</div>
                  )}
                </div>

                <div className="rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md p-6 shadow-lg">
                  <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-2 text-xs font-bold text-white uppercase tracking-wider">
                      <FiEye className="text-brand-primary text-base" /> Watchlist Monitor
                    </div>
                    <button onClick={() => navigate('/watchlist')} className="text-[10px] font-semibold text-brand-primary hover:underline">Manage Monitor</button>
                  </div>
                  {watchlist.length > 0 ? (
                    <div className="max-h-[140px] overflow-y-auto space-y-2 text-xs">
                      {watchlist.slice(0, 4).map((item) => (
                        <div key={item.symbol} onClick={() => handleStockClick(item.symbol)} className="flex items-center justify-between p-2.5 rounded bg-brand-bg/40 hover:bg-brand-active/30 cursor-pointer">
                          <span className="font-bold text-white">{item.symbol}</span>
                          <div className="flex items-center gap-4">
                            <span className="font-bold text-white">{item.current_price ? `₹${item.current_price.toLocaleString('en-IN')}` : '—'}</span>
                            <span className={`font-bold ${(item.change_percent ?? 0) >= 0 ? 'text-brand-success' : 'text-brand-danger'}`}>
                              {item.change_percent !== null && item.change_percent !== undefined ? `${item.change_percent >= 0 ? '+' : ''}${item.change_percent.toFixed(2)}%` : '—'}
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-center py-6 text-xs text-brand-muted">Watchlist is empty.</div>
                  )}
                </div>
              </div>
            </div>
          )}
        </motion.div>
      </AnimatePresence>
    </div>
  );
};

export default Dashboard;
