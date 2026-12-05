import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { getWatchlist, removeFromWatchlist, addToWatchlist, updateWatchlist } from '../../services/watchlistService';
import { useStock } from '../../context/StockContext';
import { 
  FiEye, 
  FiTrash2, 
  FiPlus, 
  FiArrowUpRight, 
  FiArrowDownRight,
  FiTrendingUp,
  FiEdit2,
  FiSave,
  FiX,
  FiAlertTriangle,
  FiCheckCircle
} from 'react-icons/fi';

const Watchlist = () => {
  const { selectStock } = useStock();
  const navigate = useNavigate();

  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  // Search state to add new symbol
  const [newSymbol, setNewSymbol] = useState('');
  const [searchError, setSearchError] = useState('');
  const [searchSuccess, setSearchSuccess] = useState('');
  const [sortBy, setSortBy] = useState('symbol'); // symbol, change

  // Inline editing state
  const [editingSymbol, setEditingSymbol] = useState(null);
  const [editTarget, setEditTarget] = useState('');
  const [editStopLoss, setEditStopLoss] = useState('');
  const [editNotes, setEditNotes] = useState('');
  const [saveLoading, setSaveLoading] = useState(false);

  const loadWatchlist = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getWatchlist();
      if (data.error) {
        setError(data.error);
      } else {
        setItems(data);
      }
    } catch (err) {
      console.error(err);
      setError('Failed to load watchlist data.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadWatchlist();
  }, []);

  const handleRemove = async (symbol) => {
    try {
      await removeFromWatchlist(symbol);
      setItems(items.filter(item => item.symbol !== symbol));
    } catch (err) {
      console.error('Failed to remove item', err);
    }
  };

  const handleAdd = async (e) => {
    e.preventDefault();
    setSearchError('');
    setSearchSuccess('');
    if (!newSymbol.trim()) return;
    
    try {
      const res = await addToWatchlist(newSymbol);
      if (res.error) {
        setSearchError(res.error);
      } else {
        setSearchSuccess(`Added ${newSymbol} successfully!`);
        setNewSymbol('');
        loadWatchlist();
        setTimeout(() => setSearchSuccess(''), 2000);
      }
    } catch (err) {
      setSearchError(err.response?.data?.error || 'Ticker symbol not found.');
    }
  };

  const startEditing = (item) => {
    setEditingSymbol(item.symbol);
    setEditTarget(item.target_price !== null ? item.target_price.toString() : '');
    setEditStopLoss(item.stop_loss !== null ? item.stop_loss.toString() : '');
    setEditNotes(item.notes || '');
  };

  const handleSaveEdit = async (symbol) => {
    setSaveLoading(true);
    try {
      const targetVal = editTarget.trim() !== '' ? parseFloat(editTarget) : null;
      const stopLossVal = editStopLoss.trim() !== '' ? parseFloat(editStopLoss) : null;
      
      await updateWatchlist(symbol, {
        target_price: targetVal,
        stop_loss: stopLossVal,
        notes: editNotes
      });
      
      setEditingSymbol(null);
      // Reload to recalculate target alerts
      await loadWatchlist();
    } catch (err) {
      console.error('Failed to update watchlist item', err);
      setError('Failed to update target price or stop-loss limits.');
    } finally {
      setSaveLoading(false);
    }
  };

  const handleStockClick = (symbol) => {
    selectStock(symbol);
    navigate('/stocks');
  };

  const sortedItems = [...items].sort((a, b) => {
    if (sortBy === 'symbol') {
      return a.symbol.localeCompare(b.symbol);
    } else if (sortBy === 'change') {
      return b.change_percent - a.change_percent;
    }
    return 0;
  });

  if (loading && items.length === 0) {
    return (
      <div className="flex h-[calc(100vh-10rem)] items-center justify-center text-brand-muted">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-brand-primary border-t-transparent"></div>
        <span className="ml-3 text-sm font-semibold">Loading Monitor Targets...</span>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header & Quick Add */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white">Watchlist Monitor</h2>
          <p className="text-xs text-brand-muted">Real-time alerts, custom target levels, and stop-loss highlights.</p>
        </div>

        {/* Add Ticker Form */}
        <form onSubmit={handleAdd} className="flex items-center gap-2">
          <input
            type="text"
            placeholder="Add ticker (e.g. INFY.NS)"
            value={newSymbol}
            onChange={(e) => setNewSymbol(e.target.value.toUpperCase())}
            className="rounded-lg border border-brand-border bg-brand-surface px-3 py-1.5 text-xs text-brand-text outline-none focus:border-brand-primary uppercase"
          />
          <button
            type="submit"
            className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-primary text-white hover:bg-brand-primary/95"
          >
            <FiPlus />
          </button>
        </form>
      </div>

      {searchError && (
        <div className="rounded-lg bg-brand-danger/10 border border-brand-danger p-2 text-center text-xs text-brand-danger">
          {searchError}
        </div>
      )}
      {searchSuccess && (
        <div className="rounded-lg bg-brand-success/10 border border-brand-success p-2 text-center text-xs text-brand-success">
          {searchSuccess}
        </div>
      )}

      {/* Sorting Control */}
      <div className="flex items-center justify-between text-xs border-b border-brand-border pb-3">
        <div className="flex items-center gap-2">
          <span className="text-brand-muted font-semibold">Sort By:</span>
          <button
            onClick={() => setSortBy('symbol')}
            className={`px-3 py-1 rounded font-bold ${sortBy === 'symbol' ? 'bg-brand-active text-white' : 'text-brand-muted hover:text-brand-text'}`}
          >
            Symbol
          </button>
          <button
            onClick={() => setSortBy('change')}
            className={`px-3 py-1 rounded font-bold ${sortBy === 'change' ? 'bg-brand-active text-white' : 'text-brand-muted hover:text-brand-text'}`}
          >
            % Gain/Loss
          </button>
        </div>
        <span className="text-brand-muted font-medium">Tracking {items.length} stocks</span>
      </div>

      {error && (
        <div className="rounded-lg bg-brand-danger/10 border border-brand-danger p-3 text-xs text-brand-danger">
          {error}
        </div>
      )}

      {/* Watchlist table */}
      <div className="rounded-xl border border-brand-border bg-brand-surface p-6 overflow-hidden">
        {sortedItems.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-brand-border text-brand-muted uppercase font-bold text-[10px]">
                  <th className="py-3 px-2">Ticker</th>
                  <th className="py-3 px-2">Name</th>
                  <th className="py-3 px-2">Current Price</th>
                  <th className="py-3 px-2">Target Price</th>
                  <th className="py-3 px-2">Stop Loss</th>
                  <th className="py-3 px-2">Notes</th>
                  <th className="py-3 px-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-brand-border/40">
                {sortedItems.map((item) => {
                  const isBullish = item.change_percent >= 0;
                  const isEditing = editingSymbol === item.symbol;
                  
                  // Row highlight conditional styles
                  let rowBgClass = "hover:bg-brand-active/10 transition-colors";
                  if (item.target_reached) {
                    rowBgClass = "bg-brand-success/5 border-l-4 border-brand-success hover:bg-brand-success/10 transition-colors";
                  } else if (item.stop_loss_triggered) {
                    rowBgClass = "bg-brand-danger/5 border-l-4 border-brand-danger hover:bg-brand-danger/10 transition-colors";
                  }

                  return (
                    <React.Fragment key={item.symbol}>
                      <tr className={rowBgClass}>
                        <td 
                          onClick={() => handleStockClick(item.symbol)}
                          className="py-4 px-2 font-bold text-brand-primary cursor-pointer hover:underline"
                        >
                          {item.symbol}
                        </td>
                        <td className="py-4 px-2 text-white font-medium max-w-[150px] truncate">{item.name}</td>
                        <td className="py-4 px-2">
                          <p className="text-white font-bold">{item.current_price ? `₹${item.current_price.toLocaleString('en-IN')}` : '—'}</p>
                          <div className="flex items-center gap-1 mt-0.5">
                            {item.change_percent !== null && item.change_percent !== undefined ? (
                              <span className={`text-[10px] font-bold ${isBullish ? 'text-brand-success' : 'text-brand-danger'}`}>
                                {item.change_percent >= 0 ? '+' : ''}{item.change_percent.toFixed(2)}%
                              </span>
                            ) : (
                              <span className="text-[10px] text-brand-muted">{item.data_status || 'UNAVAILABLE'}</span>
                            )}
                            <span className="text-[8px] font-black text-brand-primary bg-brand-primary/10 px-1 rounded uppercase">Upstox</span>
                          </div>
                        </td>
                        <td className="py-4 px-2">
                          {item.target_reached ? (
                            <span className="inline-flex items-center gap-1 rounded bg-brand-success/10 border border-brand-success/30 px-1.5 py-0.5 text-[10px] font-bold text-brand-success">
                              <FiCheckCircle /> ₹{item.target_price}
                            </span>
                          ) : (
                            <span className="font-bold text-white">{item.target_price ? `₹${item.target_price}` : '--'}</span>
                          )}
                        </td>
                        <td className="py-4 px-2">
                          {item.stop_loss_triggered ? (
                            <span className="inline-flex items-center gap-1 rounded bg-brand-danger/10 border border-brand-danger/30 px-1.5 py-0.5 text-[10px] font-bold text-brand-danger">
                              <FiAlertTriangle /> ₹{item.stop_loss}
                            </span>
                          ) : (
                            <span className="font-bold text-white">{item.stop_loss ? `₹${item.stop_loss}` : '--'}</span>
                          )}
                        </td>
                        <td className="py-4 px-2 text-brand-muted max-w-[180px] truncate" title={item.notes}>
                          {item.notes || '--'}
                        </td>
                        <td className="py-4 px-2 text-right space-x-2">
                          <button
                            onClick={() => handleStockClick(item.symbol)}
                            className="text-[10px] font-bold text-brand-primary bg-brand-primary/10 border border-brand-primary/20 px-2 py-1.5 rounded hover:bg-brand-primary/20 transition-all inline-flex items-center gap-1"
                          >
                            <FiEye /> Analyze
                          </button>
                          <button
                            onClick={() => startEditing(item)}
                            className="text-[10px] font-bold text-brand-text bg-brand-surface border border-brand-border p-2 rounded hover:bg-brand-active transition-all"
                            title="Edit Targets & Notes"
                          >
                            <FiEdit2 />
                          </button>
                          <button
                            onClick={() => handleRemove(item.symbol)}
                            className="text-[10px] font-bold text-brand-danger bg-brand-danger/10 border border-brand-danger/20 p-2 rounded hover:bg-brand-danger/20 transition-all"
                          >
                            <FiTrash2 />
                          </button>
                        </td>
                      </tr>
                      
                      {/* Inline edit drawer */}
                      {isEditing && (
                        <tr className="bg-brand-bg/50">
                          <td colSpan="7" className="p-4 border-b border-brand-border/40">
                            <div className="grid grid-cols-1 gap-4 sm:grid-cols-4 items-end">
                              <div>
                                <label className="text-[10px] font-bold text-brand-muted uppercase block mb-1">Target Price (₹)</label>
                                <input
                                  type="number"
                                  placeholder="e.g. 1500"
                                  value={editTarget}
                                  onChange={(e) => setEditTarget(e.target.value)}
                                  className="w-full rounded border border-brand-border bg-brand-surface p-2 text-xs text-brand-text outline-none focus:border-brand-primary"
                                />
                              </div>
                              <div>
                                <label className="text-[10px] font-bold text-brand-muted uppercase block mb-1">Stop Loss Price (₹)</label>
                                <input
                                  type="number"
                                  placeholder="e.g. 1200"
                                  value={editStopLoss}
                                  onChange={(e) => setEditStopLoss(e.target.value)}
                                  className="w-full rounded border border-brand-border bg-brand-surface p-2 text-xs text-brand-text outline-none focus:border-brand-primary"
                                />
                              </div>
                              <div className="sm:col-span-2">
                                <label className="text-[10px] font-bold text-brand-muted uppercase block mb-1">Custom Notes</label>
                                <input
                                  type="text"
                                  placeholder="Why are you monitoring this stock?"
                                  value={editNotes}
                                  onChange={(e) => setEditNotes(e.target.value)}
                                  className="w-full rounded border border-brand-border bg-brand-surface p-2 text-xs text-brand-text outline-none focus:border-brand-primary"
                                />
                              </div>
                            </div>
                            <div className="flex items-center justify-end gap-2 mt-4 pt-3 border-t border-brand-border/20">
                              <button
                                onClick={() => setEditingSymbol(null)}
                                className="flex items-center gap-1 rounded bg-brand-surface border border-brand-border px-3 py-1.5 text-[10px] font-bold text-brand-text hover:bg-brand-active transition-all"
                              >
                                <FiX /> Cancel
                              </button>
                              <button
                                onClick={() => handleSaveEdit(item.symbol)}
                                disabled={saveLoading}
                                className="flex items-center gap-1 rounded bg-brand-primary px-3 py-1.5 text-[10px] font-bold text-white hover:bg-brand-primary/95 transition-all"
                              >
                                <FiSave /> {saveLoading ? 'Saving...' : 'Save Targets'}
                              </button>
                            </div>
                          </td>
                        </tr>
                      )}
                    </React.Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="text-center py-12 space-y-3">
            <FiTrendingUp className="mx-auto text-brand-muted text-4xl" />
            <h4 className="font-bold text-white text-sm">Watchlist is Empty</h4>
            <p className="text-xs text-brand-muted max-w-sm mx-auto">
              You aren't tracking any stocks. Enter a valid ticker (e.g. `INFY.NS` or `TSLA`) in the search bar above to begin monitoring.
            </p>
          </div>
        )}
      </div>
    </div>
  );
};

export default Watchlist;
