import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { getMarketOverview, getVixAnalytics } from '../../services/dashboardService';
import { getPortfolioSummary } from '../../services/portfolioService';
import { getWatchlist } from '../../services/watchlistService';
import { useStock } from '../../context/StockContext';
import { 
  FiTrendingUp, 
  FiTrendingDown, 
  FiActivity, 
  FiBriefcase, 
  FiEye, 
  FiCpu,
  FiArrowUpRight,
  FiArrowDownRight,
  FiClock,
  FiAlertTriangle
} from 'react-icons/fi';
import { motion, AnimatePresence } from 'framer-motion';

// Import our new VIX Analytics Widgets
import VolatilityGauge from '../../components/VolatilityGauge';
import FearGreedMeter from '../../components/FearGreedMeter';
import CorrelationHeatmap from '../../components/CorrelationHeatmap';
import VIXForecastChart from '../../components/VIXForecastChart';
import OptionsAnalytics from '../../components/OptionsAnalytics';
import SectorHeatmap from '../../components/SectorHeatmap';
import RiskMeter from '../../components/RiskMeter';
import PredictionAccuracy from '../../components/PredictionAccuracy';
import VolatilityCalendar from '../../components/VolatilityCalendar';
import AIRecommendationCard from '../../components/AIRecommendationCard';
import MarketBreadth from '../../components/MarketBreadth';

const Dashboard = () => {
  const { selectStock } = useStock();
  const navigate = useNavigate();

  const [activeTab, setActiveTab] = useState('vix-intelligence'); // 'vix-intelligence', 'options-hedging', 'market-macro'
  const [market, setMarket] = useState(null);
  const [portfolio, setPortfolio] = useState(null);
  const [watchlist, setWatchlist] = useState([]);
  const [vixDetails, setVixDetails] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const loadDashboardData = async () => {
      setLoading(true);
      setError(null);
      try {
        const [marketData, portfolioData, watchlistData, vixData] = await Promise.all([
          getMarketOverview().catch(() => null),
          getPortfolioSummary().catch(() => null),
          getWatchlist().catch(() => []),
          getVixAnalytics().catch(() => null)
        ]);

        setMarket(marketData);
        if (portfolioData && !portfolioData.error) setPortfolio(portfolioData);
        setWatchlist(watchlistData || []);
        setVixDetails(vixData);
      } catch (err) {
        console.error('Failed to load dashboard data:', err);
        setError('Failed to refresh volatility dashboard. Check server connection.');
      } finally {
        setLoading(false);
      }
    };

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
          <span className="text-sm font-semibold tracking-wider uppercase text-brand-muted">Booting Volatility Terminal...</span>
        </div>
      </div>
    );
  }

  const indices = market?.indices || {};
  const vixInfo = vixDetails?.vix_details || {};
  const fg = vixDetails?.fear_greed || { score: 50, label: 'NEUTRAL' };
  const risk = vixDetails?.risk_engine || { score: 45, level: 'MEDIUM', beta_average: 1.08, stress_test_drawdown: '-8.5%' };

  return (
    <div className="space-y-6">
      {/* Top Banner and Terminal Navigation */}
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between border-b border-brand-border/60 pb-5">
        <div>
          <div className="flex items-center gap-2">
            <span className="flex h-2 w-2 rounded-full bg-brand-success animate-ping"></span>
            <h2 className="text-xl font-black tracking-tight text-white uppercase">VOLATIQ Volatility Terminal</h2>
          </div>
          <p className="text-xs text-brand-muted mt-0.5">India VIX Intelligence Dashboard & Options Risk Management Console</p>
        </div>
        
        {/* Terminal Tab Switcher */}
        <div className="flex bg-brand-bg/80 p-1 rounded-xl border border-brand-border max-w-fit">
          <button
            onClick={() => setActiveTab('vix-intelligence')}
            className={`rounded-lg px-4 py-2 text-xs font-black uppercase tracking-wider transition-all duration-200 ${
              activeTab === 'vix-intelligence' 
                ? 'bg-brand-active text-white shadow-md' 
                : 'text-brand-muted hover:text-white'
            }`}
          >
            VIX Intelligence
          </button>
          <button
            onClick={() => setActiveTab('options-hedging')}
            className={`rounded-lg px-4 py-2 text-xs font-black uppercase tracking-wider transition-all duration-200 ${
              activeTab === 'options-hedging' 
                ? 'bg-brand-active text-white shadow-md' 
                : 'text-brand-muted hover:text-white'
            }`}
          >
            Options & Hedging
          </button>
          <button
            onClick={() => setActiveTab('market-macro')}
            className={`rounded-lg px-4 py-2 text-xs font-black uppercase tracking-wider transition-all duration-200 ${
              activeTab === 'market-macro' 
                ? 'bg-brand-active text-white shadow-md' 
                : 'text-brand-muted hover:text-white'
            }`}
          >
            Market & Macro
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-xl bg-brand-danger/10 border border-brand-danger p-3 text-xs text-brand-danger flex items-center gap-2">
          <FiAlertTriangle className="text-lg" />
          <span>{error}</span>
        </div>
      )}

      {/* AI Market Consensus Global Ticker Bar */}
      <div className="rounded-xl border border-brand-border bg-brand-surface/40 backdrop-blur-md p-4 flex items-start gap-4">
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-primary/10 text-brand-primary shrink-0 text-lg">
          <FiCpu />
        </div>
        <div className="text-xs leading-relaxed text-brand-text">
          <span className="font-extrabold text-white uppercase block mb-0.5">AI Volatility Consensus</span>
          Market sentiment metrics are **{market?.market_sentiment?.overall_sentiment || 'NEUTRAL'}** 
          (Positive: {market?.market_sentiment?.positive_percent}%, Negative: {market?.market_sentiment?.negative_percent}%). 
          India VIX current index value is **{vixInfo.value?.toFixed(2)}** ({vixInfo.change >= 0 ? '+' : ''}{vixInfo.change?.toFixed(2)}%). 
          Analysis recommendation: <span className="text-brand-warning font-bold">"{vixInfo.description}"</span>
        </div>
      </div>

      {/* Render Active Tab Screen with animations */}
      <AnimatePresence mode="wait">
        <motion.div
          key={activeTab}
          initial={{ opacity: 0, y: 15 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -15 }}
          transition={{ duration: 0.25 }}
        >
          {/* TAB 1: VIX INTELLIGENCE CENTER */}
          {activeTab === 'vix-intelligence' && (
            <div className="space-y-6">
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {/* Live Volatility Stats Card */}
                <div className="rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md p-6 flex flex-col justify-between shadow-lg">
                  <div>
                    <span className="text-[10px] font-bold text-brand-muted uppercase tracking-wider block">Live India VIX Metrics</span>
                    <div className="flex items-baseline justify-between mt-2">
                      <p className="text-4xl font-black text-white">{(vixInfo.value || 14.25).toFixed(2)}</p>
                      <span className={`text-xs font-extrabold ${vixInfo.change >= 0 ? 'text-brand-danger' : 'text-brand-success'}`}>
                        {vixInfo.change >= 0 ? '+' : ''}{vixInfo.change?.toFixed(2)} ({vixInfo.change_percent?.toFixed(2)}%)
                      </span>
                    </div>

                    <div className="grid grid-cols-2 gap-4 mt-5 border-t border-brand-border/30 pt-4 text-xs">
                      <div>
                        <span className="text-brand-muted block">Open</span>
                        <span className="font-extrabold text-white">{vixInfo.open?.toFixed(2)}</span>
                      </div>
                      <div>
                        <span className="text-brand-muted block">Prev Close</span>
                        <span className="font-extrabold text-white">{vixInfo.prev_close?.toFixed(2)}</span>
                      </div>
                      <div>
                        <span className="text-brand-muted block">Daily Range</span>
                        <span className="font-extrabold text-white">{vixInfo.low?.toFixed(2)} - {vixInfo.high?.toFixed(2)}</span>
                      </div>
                      <div>
                        <span className="text-brand-muted block">52W Range</span>
                        <span className="font-extrabold text-white">{vixInfo.low_52w?.toFixed(2)} - {vixInfo.high_52w?.toFixed(2)}</span>
                      </div>
                    </div>
                  </div>
                  <div className="text-[9px] text-brand-muted leading-tight border-t border-brand-border/30 pt-3 mt-5 flex items-center gap-1.5">
                    <FiClock />
                    <span>Last Update: {vixInfo.timestamp} | NSE Live Feed</span>
                  </div>
                </div>

                {/* VIX Intensity Circular Gauge */}
                <VolatilityGauge 
                  value={vixInfo.value} 
                  status={vixInfo.status} 
                  description={vixInfo.description} 
                />

                {/* Speedometer Fear & Greed Gauge */}
                <FearGreedMeter 
                  score={fg.score} 
                  label={fg.label} 
                />
              </div>

              {/* Forecasting and Event Calendar */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="lg:col-span-2">
                  <VIXForecastChart 
                    history={vixDetails?.history || []} 
                    forecast={vixDetails?.vix_forecast || []} 
                  />
                </div>
                <div>
                  <VolatilityCalendar events={vixDetails?.event_calendar || []} />
                </div>
              </div>

              {/* Crisis Timelines and Accuracy Metrics */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {/* crisis comparisons */}
                <div className="rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md p-6 lg:col-span-2 shadow-lg">
                  <h3 className="text-xs font-bold tracking-wider text-brand-muted uppercase mb-4">Volatility Crisis Benchmark Timeline</h3>
                  <div className="overflow-x-auto">
                    <table className="min-w-full text-xs text-left">
                      <thead>
                        <tr className="border-b border-brand-border/60 text-brand-muted font-bold">
                          <th className="py-2 pr-4 uppercase">Crisis Event</th>
                          <th className="py-2 px-4 uppercase text-center">Peak VIX</th>
                          <th className="py-2 px-4 uppercase">Status</th>
                          <th className="py-2 px-4 uppercase text-center">Recovery (Days)</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-brand-border/30">
                        {vixDetails?.volatility_timeline?.map((t, idx) => (
                          <tr key={idx} className="hover:bg-brand-bg/20">
                            <td className="py-2.5 pr-4 font-bold text-white">{t.event}</td>
                            <td className="py-2.5 px-4 font-black text-brand-danger text-center">{t.vix_peak?.toFixed(2)}</td>
                            <td className="py-2.5 px-4 font-medium text-brand-muted">{t.status}</td>
                            <td className="py-2.5 px-4 font-bold text-brand-primary text-center">{t.recovery_days}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>

                {/* Model accuracy stats */}
                <PredictionAccuracy 
                  mae={vixDetails?.prediction_accuracy?.mae} 
                  rmse={vixDetails?.prediction_accuracy?.rmse} 
                  accuracy={vixDetails?.prediction_accuracy?.accuracy_percent} 
                  rating={vixDetails?.prediction_accuracy?.performance_rating} 
                />
              </div>
            </div>
          )}

          {/* TAB 2: OPTIONS & HEDGING ENGINE */}
          {activeTab === 'options-hedging' && (
            <div className="space-y-6">
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {/* Options statistics and PCR */}
                <div className="lg:col-span-2">
                  <OptionsAnalytics data={vixDetails?.options_analytics} />
                </div>
                {/* Risk engine */}
                <RiskMeter 
                  score={risk.score} 
                  level={risk.level} 
                  beta={risk.beta_average} 
                  drawdown={risk.stress_test_drawdown} 
                />
              </div>

              {/* Hedging strategy advisor */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="lg:col-span-2">
                  <AIRecommendationCard strategies={vixDetails?.hedging_engine || []} />
                </div>
                {/* Multi-asset correlations */}
                <CorrelationHeatmap 
                  matrix={vixDetails?.correlations?.matrix || {}} 
                  rolling={vixDetails?.correlations?.rolling || []} 
                />
              </div>
            </div>
          )}

          {/* TAB 3: MARKET & MACRO DASHBOARD */}
          {activeTab === 'market-macro' && (
            <div className="space-y-6">
              {/* 12 index grid metrics */}
              <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
                {[
                  { key: "NIFTY_50", label: "Nifty 50", prefix: "₹" },
                  { key: "BANK_NIFTY", label: "Bank Nifty", prefix: "₹" },
                  { key: "SENSEX", label: "Sensex", prefix: "₹" },
                  { key: "FIN_NIFTY", label: "Fin Nifty", prefix: "₹" },
                  { key: "MIDCAP", label: "Midcap Index", prefix: "₹" },
                  { key: "SMALLCAP", label: "Smallcap Index", prefix: "₹" },
                  { key: "INDIA_VIX", label: "India VIX", prefix: "" },
                  { key: "USD_INR", label: "USD/INR", prefix: "₹" },
                  { key: "GOLD", label: "Gold Futures", prefix: "$" },
                  { key: "SILVER", label: "Silver Futures", prefix: "$" },
                  { key: "BITCOIN", label: "Bitcoin USD", prefix: "$" },
                  { key: "CRUDE_OIL", label: "Crude Oil", prefix: "$" }
                ].map((asset) => {
                  const item = indices[asset.key] || { value: 0, change: 0, change_percent: 0 };
                  const isUp = item.change >= 0;
                  return (
                    <div key={asset.key} className="rounded-xl border border-brand-border bg-brand-surface p-4 shadow">
                      <span className="text-[9px] font-bold text-brand-muted uppercase block truncate">{asset.label}</span>
                      <p className="mt-1 text-base font-extrabold text-white truncate">
                        {asset.prefix}{item.value?.toLocaleString(undefined, { minimumFractionDigits: 2 })}
                      </p>
                      <div className={`mt-1 flex items-center gap-0.5 text-[10px] font-bold ${isUp ? 'text-brand-success' : 'text-brand-danger'}`}>
                        {isUp ? <FiArrowUpRight /> : <FiArrowDownRight />}
                        <span>{item.change_percent?.toFixed(2)}%</span>
                      </div>
                    </div>
                  );
                })}
              </div>

              {/* Breadth, sector heatmaps and flows */}
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
                <MarketBreadth 
                  advances={market?.breadth?.advances} 
                  declines={market?.breadth?.declines} 
                />

                <div className="lg:col-span-2">
                  <SectorHeatmap sectors={vixDetails?.sector_heatmap || []} />
                </div>
              </div>

              {/* FII / DII flows and movers */}
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
                {/* Institutional flows */}
                <div className="rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md p-6 flex flex-col justify-between shadow-lg">
                  <div>
                    <h3 className="text-xs font-bold tracking-wider text-brand-muted uppercase mb-4">Institutional Net Flows (FII/DII)</h3>
                    <div className="space-y-3.5 text-xs">
                      <div className="flex justify-between py-1.5 border-b border-brand-border/30">
                        <span className="text-brand-muted">FII Net Action</span>
                        <span className={`font-black ${market?.fii_dii?.fii?.net >= 0 ? 'text-brand-success' : 'text-brand-danger'}`}>
                          {market?.fii_dii?.fii?.net >= 0 ? '+' : ''}₹{market?.fii_dii?.fii?.net?.toLocaleString()} Cr
                        </span>
                      </div>
                      <div className="flex justify-between py-1.5">
                        <span className="text-brand-muted">DII Net Action</span>
                        <span className={`font-black ${market?.fii_dii?.dii?.net >= 0 ? 'text-brand-success' : 'text-brand-danger'}`}>
                          {market?.fii_dii?.dii?.net >= 0 ? '+' : ''}₹{market?.fii_dii?.dii?.net?.toLocaleString()} Cr
                        </span>
                      </div>
                    </div>
                  </div>
                  <p className="text-[9px] text-brand-muted leading-tight border-t border-brand-border/30 pt-3 mt-5">
                    Flow parameters updated daily following exchange trading activity reconciliations.
                  </p>
                </div>

                {/* Movers tables */}
                <div className="rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md p-6 shadow-lg">
                  <div className="flex items-center gap-2 text-xs font-bold text-white mb-4 uppercase tracking-wider">
                    <FiTrendingUp className="text-brand-success text-base" />
                    Top Gainers
                  </div>
                  <div className="divide-y divide-brand-border/40">
                    {market?.gainers?.slice(0, 3).map((stock) => (
                      <div 
                        key={stock.symbol} 
                        onClick={() => handleStockClick(stock.symbol)}
                        className="flex items-center justify-between py-2 hover:bg-brand-active/20 px-1 rounded cursor-pointer transition-colors text-xs"
                      >
                        <div>
                          <h4 className="font-bold text-white">{stock.symbol}</h4>
                          <span className="text-[10px] text-brand-muted">{stock.name}</span>
                        </div>
                        <div className="text-right">
                          <p className="font-bold text-white">₹{stock.price?.toLocaleString()}</p>
                          <span className="text-[10px] font-semibold text-brand-success flex items-center justify-end gap-0.5">
                            <FiArrowUpRight /> {stock.change_percent?.toFixed(2)}%
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md p-6 shadow-lg">
                  <div className="flex items-center gap-2 text-xs font-bold text-white mb-4 uppercase tracking-wider">
                    <FiTrendingDown className="text-brand-danger text-base" />
                    Top Losers
                  </div>
                  <div className="divide-y divide-brand-border/40">
                    {market?.losers?.slice(0, 3).map((stock) => (
                      <div 
                        key={stock.symbol} 
                        onClick={() => handleStockClick(stock.symbol)}
                        className="flex items-center justify-between py-2 hover:bg-brand-active/20 px-1 rounded cursor-pointer transition-colors text-xs"
                      >
                        <div>
                          <h4 className="font-bold text-white">{stock.symbol}</h4>
                          <span className="text-[10px] text-brand-muted">{stock.name}</span>
                        </div>
                        <div className="text-right">
                          <p className="font-bold text-white">₹{stock.price?.toLocaleString()}</p>
                          <span className="text-[10px] font-semibold text-brand-danger flex items-center justify-end gap-0.5">
                            <FiArrowDownRight /> {stock.change_percent?.toFixed(2)}%
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {/* Portfolio Summary and watchlists */}
              <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
                <div className="rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md p-6 shadow-lg">
                  <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-2 text-xs font-bold text-white uppercase tracking-wider">
                      <FiBriefcase className="text-brand-primary text-base" />
                      My Portfolio holdings
                    </div>
                    <button onClick={() => navigate('/portfolio')} className="text-[10px] font-semibold text-brand-primary hover:underline">
                      Terminal View
                    </button>
                  </div>
                  
                  {portfolio ? (
                    <div className="grid grid-cols-2 gap-4 text-xs">
                      <div className="rounded-lg bg-brand-bg/50 p-2.5">
                        <span className="text-[9px] text-brand-muted uppercase font-bold">Invested Value</span>
                        <p className="font-extrabold text-white mt-0.5">₹{portfolio.total_investment?.toLocaleString()}</p>
                      </div>
                      <div className="rounded-lg bg-brand-bg/50 p-2.5">
                        <span className="text-[9px] text-brand-muted uppercase font-bold">Current Valuation</span>
                        <p className="font-extrabold text-white mt-0.5">₹{portfolio.current_value?.toLocaleString()}</p>
                      </div>
                      <div className="rounded-lg bg-brand-bg/50 p-2.5">
                        <span className="text-[9px] text-brand-muted uppercase font-bold">Net P&L</span>
                        <p className={`font-extrabold mt-0.5 ${portfolio.total_profit >= 0 ? 'text-brand-success' : 'text-brand-danger'}`}>
                          ₹{portfolio.total_profit?.toLocaleString()}
                        </p>
                      </div>
                      <div className="rounded-lg bg-brand-bg/50 p-2.5">
                        <span className="text-[9px] text-brand-muted uppercase font-bold">ROI Ratio</span>
                        <p className={`font-extrabold mt-0.5 ${portfolio.roi_percent >= 0 ? 'text-brand-success' : 'text-brand-danger'}`}>
                          {portfolio.roi_percent?.toFixed(2)}%
                        </p>
                      </div>
                    </div>
                  ) : (
                    <div className="text-center py-6 text-xs text-brand-muted">
                      No active holdings. Register trades on the portfolio screen to begin tracking.
                    </div>
                  )}
                </div>

                <div className="rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md p-6 shadow-lg">
                  <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-2 text-xs font-bold text-white uppercase tracking-wider">
                      <FiEye className="text-brand-primary text-base" />
                      Watchlist Monitor
                    </div>
                    <button onClick={() => navigate('/watchlist')} className="text-[10px] font-semibold text-brand-primary hover:underline">
                      Manage Monitor
                    </button>
                  </div>

                  {watchlist.length > 0 ? (
                    <div className="max-h-[140px] overflow-y-auto space-y-2 text-xs">
                      {watchlist.slice(0, 3).map((item) => (
                        <div 
                          key={item.symbol} 
                          onClick={() => handleStockClick(item.symbol)}
                          className="flex items-center justify-between p-2.5 rounded bg-brand-bg/40 hover:bg-brand-active/30 cursor-pointer transition-colors"
                        >
                          <span className="font-bold text-white">{item.symbol}</span>
                          <div className="flex items-center gap-4">
                            <span className="font-bold text-white">₹{item.current_price?.toLocaleString()}</span>
                            <span className={`font-bold ${item.change_percent >= 0 ? 'text-brand-success' : 'text-brand-danger'}`}>
                              {item.change_percent >= 0 ? '+' : ''}{item.change_percent?.toFixed(2)}%
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-center py-6 text-xs text-brand-muted">
                      Your watchlist is currently empty. Use the search to monitor tickers.
                    </div>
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
