import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { getPortfolioSummary, sellStock, deleteStockTransactions, buyStock } from '../../services/portfolioService';
import { useStock } from '../../context/StockContext';
import { 
  FiBriefcase, 
  FiPlus, 
  FiTrash2, 
  FiDollarSign, 
  FiPercent, 
  FiTrendingUp, 
  FiTrendingDown,
  FiMinusCircle
} from 'react-icons/fi';

const Portfolio = () => {
  const { selectStock } = useStock();
  const navigate = useNavigate();

  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  // Transaction Modals
  const [showBuyModal, setShowBuyModal] = useState(false);
  const [showSellModal, setShowSellModal] = useState(false);
  const [selectedHolding, setSelectedHolding] = useState(null);
  
  // Form fields
  const [symbolField, setSymbolField] = useState('');
  const [sharesField, setSharesField] = useState(10);
  const [priceField, setPriceField] = useState(100);
  
  const [actionSuccess, setActionSuccess] = useState('');
  const [actionError, setActionError] = useState('');

  const loadPortfolioData = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getPortfolioSummary();
      if (data.error) {
        setError(data.error);
      } else {
        setSummary(data);
      }
    } catch (err) {
      console.error(err);
      setError('Failed to fetch portfolio database.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPortfolioData();
  }, []);

  const handleStockClick = (symbol) => {
    selectStock(symbol);
    navigate('/stocks');
  };

  const handleBuySubmit = async (e) => {
    e.preventDefault();
    setActionError('');
    setActionSuccess('');
    try {
      await buyStock(symbolField, sharesField, priceField);
      setActionSuccess('Buy transaction saved successfully!');
      setTimeout(() => {
        setShowBuyModal(false);
        setSymbolField('');
        setActionSuccess('');
        loadPortfolioData();
      }, 1500);
    } catch (err) {
      setActionError(err.response?.data?.error || 'Failed to register buy trade.');
    }
  };

  const handleSellSubmit = async (e) => {
    e.preventDefault();
    setActionError('');
    setActionSuccess('');
    try {
      await sellStock(selectedHolding.symbol, sharesField);
      setActionSuccess(`Sold ${sharesField} shares of ${selectedHolding.symbol}!`);
      setTimeout(() => {
        setShowSellModal(false);
        setActionSuccess('');
        loadPortfolioData();
      }, 1500);
    } catch (err) {
      setActionError(err.response?.data?.error || 'Failed to sell shares.');
    }
  };

  const handleDeleteAll = async (symbol) => {
    if (window.confirm(`Delete all transaction logs for ${symbol}? This action cannot be undone.`)) {
      try {
        await deleteStockTransactions(symbol);
        loadPortfolioData();
      } catch (err) {
        console.error(err);
      }
    }
  };

  const openSellModal = (holding) => {
    setSelectedHolding(holding);
    setSharesField(holding.shares);
    setActionError('');
    setActionSuccess('');
    setShowSellModal(true);
  };

  if (loading && !summary) {
    return (
      <div className="flex h-[calc(100vh-10rem)] items-center justify-center text-brand-muted">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-brand-primary border-t-transparent"></div>
        <span className="ml-3 text-sm font-semibold">Consolidating Trade Records...</span>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white">My Portfolio</h2>
          <p className="text-xs text-brand-muted">Aggregate purchase values, dynamic gains, and sector allocations.</p>
        </div>
        <button
          onClick={() => {
            setSymbolField('');
            setSharesField(10);
            setPriceField(100);
            setActionError('');
            setActionSuccess('');
            setShowBuyModal(true);
          }}
          className="flex items-center gap-2 rounded-lg bg-brand-primary px-4 py-2 text-xs font-bold text-white hover:bg-brand-primary/95 transition-colors"
        >
          <FiPlus />
          Add Buy Trade
        </button>
      </div>

      {error && (
        <div className="rounded-lg bg-brand-danger/10 border border-brand-danger p-3 text-xs text-brand-danger">
          {error}
        </div>
      )}

      {summary?.data_note && (
        <div className="rounded-lg bg-brand-warning/10 border border-brand-warning/40 p-3 text-xs text-brand-warning flex items-start gap-2">
          <span className="shrink-0 mt-0.5">⚠</span>
          <span>{summary.data_note}</span>
        </div>
      )}

      {summary && (
        <>
          {/* Key Metrics */}
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-5">
            <div className="rounded-xl border border-brand-border bg-brand-surface p-4">
              <span className="text-[10px] text-brand-muted uppercase font-bold">Invested capital</span>
              <p className="text-lg font-bold text-white mt-1">₹{summary.total_investment?.toLocaleString()}</p>
            </div>
            <div className="rounded-xl border border-brand-border bg-brand-surface p-4">
              <span className="text-[10px] text-brand-muted uppercase font-bold">Current valuation</span>
              <p className="text-lg font-bold text-white mt-1">₹{summary.current_value?.toLocaleString()}</p>
            </div>
            <div className="rounded-xl border border-brand-border bg-brand-surface p-4">
              <span className="text-[10px] text-brand-muted uppercase font-bold">Absolute Return</span>
              <p className={`text-lg font-bold mt-1 ${summary.total_profit >= 0 ? 'text-brand-success' : 'text-brand-danger'}`}>
                {summary.total_profit >= 0 ? '+' : ''}₹{Math.abs(summary.total_profit ?? 0).toLocaleString('en-IN', {minimumFractionDigits: 2})}
              </p>
            </div>
            <div className="rounded-xl border border-brand-border bg-brand-surface p-4">
              <span className="text-[10px] text-brand-muted uppercase font-bold">Today's P&L</span>
              <p className={`text-lg font-bold mt-1 ${summary.today_profit >= 0 ? 'text-brand-success' : 'text-brand-danger'}`}>
                {summary.today_profit >= 0 ? '+' : ''}₹{Math.abs(summary.today_profit ?? 0).toLocaleString('en-IN', {minimumFractionDigits: 2})}
              </p>
            </div>
            <div className="rounded-xl border border-brand-border bg-brand-surface p-4">
              <span className="text-[10px] text-brand-muted uppercase font-bold">Overall ROI</span>
              <p className={`text-lg font-bold mt-1 ${summary.roi_percent >= 0 ? 'text-brand-success' : 'text-brand-danger'}`}>
                {summary.roi_percent?.toFixed(2)}%
              </p>
            </div>
          </div>

          {/* Historical Performance Curve */}
          <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
            <h3 className="text-sm font-bold text-white mb-4">Portfolio Valuation Trend (7-Day Curve)</h3>
            <div className="bg-brand-bg/50 rounded-xl p-4 flex items-center justify-center">
              {summary.history && summary.history.length > 0 ? (
                (() => {
                  const width = 500;
                  const height = 180;
                  const padding = 25;
                  const vals = summary.history.map(h => h.valuation);
                  const minHist = Math.min(...vals) * 0.98;
                  const maxHist = Math.max(...vals) * 1.02;
                  const range = maxHist - minHist;
                  const points = summary.history.map((h, i) => {
                    const x = padding + (i / (summary.history.length - 1)) * (width - 2 * padding);
                    const y = height - padding - ((h.valuation - minHist) / (range || 1)) * (height - 2 * padding);
                    return { x, y };
                  });
                  const polylinePoints = points.map(p => `${p.x},${p.y}`).join(' ');

                  return (
                    <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-auto overflow-visible">
                      <line x1={padding} y1={padding} x2={width - padding} y2={padding} stroke="#1E293B" strokeWidth="1" strokeDasharray="3" />
                      <line x1={padding} y1={height/2} x2={width - padding} y2={height/2} stroke="#1E293B" strokeWidth="1" strokeDasharray="3" />
                      <line x1={padding} y1={height - padding} x2={width - padding} y2={height - padding} stroke="#1E293B" strokeWidth="1" />
                      
                      <text x={padding - 5} y={padding + 4} fill="#64748B" fontSize="8" textAnchor="end">₹{maxHist?.toFixed(0)}</text>
                      <text x={padding - 5} y={height/2 + 3} fill="#64748B" fontSize="8" textAnchor="end">₹{((minHist+maxHist)/2)?.toFixed(0)}</text>
                      <text x={padding - 5} y={height - padding + 3} fill="#64748B" fontSize="8" textAnchor="end">₹{minHist?.toFixed(0)}</text>

                      <path
                        d={`M ${points[0].x} ${height - padding} ${points.map(p => `L ${p.x} ${p.y}`).join(' ')} L ${points[points.length-1].x} ${height - padding} Z`}
                        fill="url(#portfolio-gradient)"
                        opacity="0.1"
                      />

                      <polyline
                        fill="none"
                        stroke="#10B981"
                        strokeWidth="2.5"
                        points={polylinePoints}
                      />

                      {points.map((p, i) => (
                        <circle
                          key={i}
                          cx={p.x}
                          cy={p.y}
                          r="3"
                          fill="#0F1524"
                          stroke="#10B981"
                          strokeWidth="2"
                        />
                      ))}

                      <text x={points[0].x} y={height - padding + 15} fill="#64748B" fontSize="7" textAnchor="middle">{summary.history[0]?.date}</text>
                      <text x={width - padding} y={height - padding + 15} fill="#64748B" fontSize="7" textAnchor="middle">{summary.history[summary.history.length-1]?.date}</text>

                      <defs>
                        <linearGradient id="portfolio-gradient" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="0%" stopColor="#10B981" />
                          <stop offset="100%" stopColor="#000000" stopOpacity="0" />
                        </linearGradient>
                      </defs>
                    </svg>
                  );
                })()
              ) : (
                <div className="text-xs text-brand-muted">Calculating P/L backtest graph...</div>
              )}
            </div>
          </div>

          {/* Allocation & Sector Distributions */}
          <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
            {/* Cash vs Stock allocations */}
            <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
              <h3 className="text-sm font-bold text-white mb-4">Cash vs Equity Allocation</h3>
              <div className="space-y-4 text-xs font-semibold">
                <div className="flex justify-between">
                  <span className="text-brand-muted">Equity Portfolio Value</span>
                  <span className="text-white">₹{summary.current_value?.toLocaleString()} ({summary.asset_allocation?.stocks}%)</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-brand-muted">Cash Reserves</span>
                  <span className="text-brand-muted">₹{summary.asset_allocation?.cash_value?.toLocaleString()} ({summary.asset_allocation?.cash}%)</span>
                </div>
                <div className="h-2 w-full bg-brand-bg rounded-full overflow-hidden flex">
                  <div className="h-full bg-brand-success" style={{ width: `${summary.asset_allocation?.stocks}%` }} />
                  <div className="h-full bg-brand-primary" style={{ width: `${summary.asset_allocation?.cash}%` }} />
                </div>
                <div className="flex justify-between text-[10px] text-brand-muted border-t border-brand-border/40 pt-3 mt-4">
                  <span className="flex items-center gap-1"><span className="h-2 w-2 rounded bg-brand-success inline-block"></span> Stocks</span>
                  <span className="flex items-center gap-1"><span className="h-2 w-2 rounded bg-brand-primary inline-block"></span> Cash</span>
                </div>
              </div>
            </div>

            {/* Sector allocation */}
            <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
              <h3 className="text-sm font-bold text-white mb-4">Sector Distribution</h3>
              {Object.keys(summary.sector_allocation).length > 0 ? (
                <div className="space-y-4">
                  {Object.entries(summary.sector_allocation).map(([sector, pct]) => (
                    <div key={sector}>
                      <div className="flex justify-between text-xs font-semibold mb-1">
                        <span className="text-brand-muted">{sector}</span>
                        <span className="text-brand-primary">{pct}%</span>
                      </div>
                      <div className="w-full bg-brand-bg rounded-full h-2 overflow-hidden">
                        <div className="bg-brand-primary h-2 rounded-full" style={{ width: `${pct}%` }}></div>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-brand-muted py-4 text-center">No sector metrics. Purchase shares to analyze.</p>
              )}
            </div>

            {/* Asset weights */}
            <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
              <h3 className="text-sm font-bold text-white mb-4">Stock Allocations</h3>
              {Object.keys(summary.stock_allocation).length > 0 ? (
                <div className="space-y-4">
                  {Object.entries(summary.stock_allocation).map(([stock, pct]) => (
                    <div key={stock}>
                      <div className="flex justify-between text-xs font-semibold mb-1">
                        <span className="text-brand-muted">{stock}</span>
                        <span className="text-brand-success">{pct}%</span>
                      </div>
                      <div className="w-full bg-brand-bg rounded-full h-2 overflow-hidden">
                        <div className="bg-brand-success h-2 rounded-full" style={{ width: `${pct}%` }}></div>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-brand-muted py-4 text-center">No assets held.</p>
              )}
            </div>
          </div>

          {/* Holdings table */}
          <div className="rounded-xl border border-brand-border bg-brand-surface p-6 overflow-hidden">
            <h3 className="text-sm font-bold text-white mb-4">Consolidated Positions</h3>
            
            {summary.holdings.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs border-collapse">
                  <thead>
                    <tr className="border-b border-brand-border text-brand-muted uppercase font-bold text-[10px]">
                      <th className="py-3 px-2">Ticker</th>
                      <th className="py-3 px-2">Shares</th>
                      <th className="py-3 px-2">Avg Buy</th>
                      <th className="py-3 px-2">Price / Source</th>
                      <th className="py-3 px-2">Invested</th>
                      <th className="py-3 px-2">Current Value</th>
                      <th className="py-3 px-2">Net Return</th>
                      <th className="py-3 px-2">ROI %</th>
                      <th className="py-3 px-2 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-brand-border/40">
                    {summary.holdings.map((h) => (
                      <tr key={h.symbol} className="hover:bg-brand-active/20 transition-colors">
                        <td 
                          onClick={() => handleStockClick(h.symbol)}
                          className="py-3.5 px-2 font-bold text-brand-primary cursor-pointer hover:underline"
                        >
                          {h.symbol}
                        </td>
                        <td className="py-3.5 px-2 text-white">{h.shares}</td>
                        <td className="py-3.5 px-2 text-white">₹{h.avg_buy_price?.toLocaleString('en-IN', {minimumFractionDigits: 2})}</td>
                        <td className="py-3.5 px-2">
                          <div className="text-white font-medium">₹{h.current_price?.toLocaleString('en-IN', {minimumFractionDigits: 2})}</div>
                          <span className={`text-[9px] font-bold px-1 py-0.5 rounded ${
                            h.price_source === 'Live' ? 'text-brand-success bg-brand-success/10' :
                            h.price_source === 'Delayed' ? 'text-brand-warning bg-brand-warning/10' :
                            'text-brand-danger bg-brand-danger/10'
                          }`}>{h.price_source || 'Unknown'}</span>
                        </td>
                        <td className="py-3.5 px-2 text-white">₹{h.total_cost?.toLocaleString('en-IN', {minimumFractionDigits: 2})}</td>
                        <td className="py-3.5 px-2 text-white">₹{h.current_value?.toLocaleString('en-IN', {minimumFractionDigits: 2})}</td>
                        <td className={`py-3.5 px-2 font-semibold ${h.profit >= 0 ? 'text-brand-success' : 'text-brand-danger'}`}>
                          {h.profit >= 0 ? '+' : ''}₹{Math.abs(h.profit ?? 0).toLocaleString('en-IN', {minimumFractionDigits: 2})}
                        </td>
                        <td className={`py-3.5 px-2 font-bold ${h.roi_percent >= 0 ? 'text-brand-success' : 'text-brand-danger'}`}>
                          {h.roi_percent >= 0 ? '+' : ''}{h.roi_percent?.toFixed(2)}%
                        </td>
                        <td className="py-3.5 px-2 text-right space-x-2">
                          <button
                            onClick={() => openSellModal(h)}
                            className="text-[10px] font-bold text-white bg-brand-warning/20 border border-brand-warning/30 px-2 py-1 rounded hover:bg-brand-warning/30 transition-colors"
                            title="Register Sale"
                          >
                            Sell
                          </button>
                          <button
                            onClick={() => handleDeleteAll(h.symbol)}
                            className="text-[10px] font-bold text-brand-danger hover:bg-brand-danger/10 p-1.5 rounded transition-colors inline-flex items-center"
                            title="Clear logs"
                          >
                            <FiTrash2 />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-xs text-brand-muted text-center py-6">No holdings registered.</p>
            )}
          </div>
        </>
      )}

      {/* Buy Trade Dialog */}
      {showBuyModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm px-4">
          <div className="w-full max-w-sm rounded-xl border border-brand-border bg-brand-surface p-6 shadow-2xl">
            <h3 className="text-sm font-bold text-white mb-4">Add Position (Buy)</h3>
            
            {actionSuccess && (
              <div className="mb-4 rounded bg-brand-success/15 border border-brand-success p-3 text-center text-xs text-brand-success">
                {actionSuccess}
              </div>
            )}
            {actionError && (
              <div className="mb-4 rounded bg-brand-danger/15 border border-brand-danger p-3 text-center text-xs text-brand-danger">
                {actionError}
              </div>
            )}

            <form onSubmit={handleBuySubmit} className="space-y-4">
              <div>
                <label className="block text-[10px] font-semibold text-brand-muted mb-1 uppercase">Ticker Symbol</label>
                <input
                  type="text"
                  placeholder="e.g. INFY.NS, RELIANCE.NS, TATAMOTORS.NS"
                  value={symbolField}
                  onChange={(e) => setSymbolField(e.target.value.toUpperCase())}
                  className="w-full rounded bg-brand-bg border border-brand-border px-3 py-2 text-xs text-brand-text outline-none focus:border-brand-primary"
                  required
                />
                <p className="text-[9px] text-brand-muted mt-1">Use full NSE ticker with <code className="text-brand-primary">.NS</code> suffix for live prices (e.g. INFY.NS).</p>
              </div>

              <div>
                <label className="block text-[10px] font-semibold text-brand-muted mb-1 uppercase">Shares Quantity</label>
                <input
                  type="number"
                  step="any"
                  value={sharesField}
                  onChange={(e) => setSharesField(parseFloat(e.target.value) || 0)}
                  className="w-full rounded bg-brand-bg border border-brand-border px-3 py-2 text-xs text-brand-text outline-none focus:border-brand-primary"
                  required
                />
              </div>

              <div>
                <label className="block text-[10px] font-semibold text-brand-muted mb-1 uppercase">Buy price (₹)</label>
                <input
                  type="number"
                  step="any"
                  value={priceField}
                  onChange={(e) => setPriceField(parseFloat(e.target.value) || 0)}
                  className="w-full rounded bg-brand-bg border border-brand-border px-3 py-2 text-xs text-brand-text outline-none focus:border-brand-primary"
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
                  Confirm buy
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Sell Trade Dialog */}
      {showSellModal && selectedHolding && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm px-4">
          <div className="w-full max-w-sm rounded-xl border border-brand-border bg-brand-surface p-6 shadow-2xl">
            <h3 className="text-sm font-bold text-white mb-2">Sell Position: {selectedHolding.symbol}</h3>
            <p className="text-[10px] text-brand-muted mb-4">Active shares: {selectedHolding.shares}</p>
            
            {actionSuccess && (
              <div className="mb-4 rounded bg-brand-success/15 border border-brand-success p-3 text-center text-xs text-brand-success">
                {actionSuccess}
              </div>
            )}
            {actionError && (
              <div className="mb-4 rounded bg-brand-danger/15 border border-brand-danger p-3 text-center text-xs text-brand-danger">
                {actionError}
              </div>
            )}

            <form onSubmit={handleSellSubmit} className="space-y-4">
              <div>
                <label className="block text-[10px] font-semibold text-brand-muted mb-1 uppercase">Shares to Sell</label>
                <input
                  type="number"
                  step="any"
                  max={selectedHolding.shares}
                  value={sharesField}
                  onChange={(e) => setSharesField(parseFloat(e.target.value) || 0)}
                  className="w-full rounded bg-brand-bg border border-brand-border px-3 py-2 text-xs text-brand-text outline-none focus:border-brand-primary"
                  required
                />
              </div>

              <div className="flex gap-2 justify-end pt-2">
                <button
                  type="button"
                  onClick={() => setShowSellModal(false)}
                  className="rounded border border-brand-border bg-transparent px-4 py-2 text-xs text-brand-muted hover:text-brand-text hover:bg-brand-active"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="rounded bg-brand-primary px-4 py-2 text-xs font-bold text-white hover:bg-brand-primary/95"
                >
                  Confirm Sale
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default Portfolio;
