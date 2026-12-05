import React, { useState, useEffect, useCallback } from 'react';
import { getMarketNewsDetailed, getCompanyNews } from '../../services/newsService';
import { searchStocks } from '../../services/stockService';
import { useStock } from '../../context/StockContext';
import {
  FiSearch,
  FiThumbsUp,
  FiThumbsDown,
  FiAlertTriangle,
  FiRefreshCw,
  FiClock,
  FiExternalLink,
} from 'react-icons/fi';

const QUICK_STOCKS = [
  { label: 'RELIANCE', symbol: 'RELIANCE.NS' },
  { label: 'TCS', symbol: 'TCS.NS' },
  { label: 'INFOSYS', symbol: 'INFY.NS' },
  { label: 'HDFC BANK', symbol: 'HDFCBANK.NS' },
  { label: 'ICICI BANK', symbol: 'ICICIBANK.NS' },
  { label: 'SBI', symbol: 'SBIN.NS' },
];

const REFRESH_INTERVAL_MS = 120000; // 2 minutes

const formatPublishedTimestamp = (isoStr) => {
  if (!isoStr) return 'Timestamp unavailable';
  const dt = new Date(isoStr);
  if (Number.isNaN(dt.getTime())) return 'Timestamp unavailable';
  return dt.toLocaleString('en-IN', {
    timeZone: 'Asia/Kolkata',
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hour12: true,
  });
};

const News = () => {
  const { symbol, selectStock } = useStock();

  const [news, setNews] = useState([]);
  const [sentiment, setSentiment] = useState(null);
  const [newsStatus, setNewsStatus] = useState(null);
  const [lastUpdated, setLastUpdated] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState(null);

  const [filterSymbol, setFilterSymbol] = useState(true);
  const [query, setQuery] = useState('');
  const [instQuery, setInstQuery] = useState('');
  const [instResults, setInstResults] = useState([]);

  const loadNewsFeed = useCallback(async (forceRefresh = false) => {
    if (forceRefresh) setRefreshing(true);
    else setLoading(true);
    setError(null);
    try {
      const res = filterSymbol && symbol
        ? await getCompanyNews(symbol, forceRefresh)
        : await getMarketNewsDetailed(query || 'stock market', forceRefresh);

      setNews(res?.news || []);
      setSentiment(res?.sentiment_summary || null);
      setNewsStatus({
        available: res?.available,
        status: res?.status,
        error: res?.error,
        provider: res?.provider || 'Upstox',
        outdated_count: res?.outdated_count ?? res?.sentiment_summary?.outdated_count ?? 0,
      });
      setLastUpdated(res?.last_updated || new Date().toISOString());
    } catch (err) {
      console.error(err);
      setError(err?.response?.data?.error || 'Failed to fetch Upstox news and NLTK VADER sentiment.');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [filterSymbol, symbol, query]);

  useEffect(() => {
    loadNewsFeed(false);
  }, [filterSymbol, symbol]);

  // Automatic 2-minute refresh interval
  useEffect(() => {
    const timer = setInterval(() => {
      loadNewsFeed(true);
    }, REFRESH_INTERVAL_MS);
    return () => clearInterval(timer);
  }, [loadNewsFeed]);

  // Dynamic instrument search dropdown
  useEffect(() => {
    if (!instQuery.trim()) {
      setInstResults([]);
      return;
    }
    const t = setTimeout(async () => {
      try {
        const res = await searchStocks(instQuery);
        setInstResults(res || []);
      } catch {
        setInstResults([]);
      }
    }, 250);
    return () => clearTimeout(t);
  }, [instQuery]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    setFilterSymbol(false);
    loadNewsFeed(false);
  };

  const handleSelectInstrument = (sym) => {
    setFilterSymbol(true);
    selectStock(sym);
    setInstQuery('');
    setInstResults([]);
  };

  if (loading && news.length === 0) {
    return (
      <div className="flex h-[calc(100vh-10rem)] items-center justify-center text-brand-muted">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-brand-primary border-t-transparent"></div>
        <span className="ml-3 text-sm font-semibold">Fetching Upstox News &amp; Analyzing with NLTK VADER...</span>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header Controls */}
      <div className="flex flex-col gap-4 xl:flex-row xl:items-center xl:justify-between">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white">Upstox News &amp; Sentiment</h2>
          <p className="text-xs text-brand-muted flex flex-wrap items-center gap-2 mt-0.5">
            <span>Official Upstox News V2 feed analyzed with NLTK VADER · Auto-refreshes every 2 minutes</span>
            {lastUpdated && (
              <span className="inline-flex items-center gap-1 text-[11px] text-brand-primary font-semibold">
                <FiClock /> Updated {new Date(lastUpdated).toLocaleTimeString('en-IN', { timeZone: 'Asia/Kolkata' })} IST
              </span>
            )}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {/* Dynamic Instrument Picker */}
          <div className="relative w-56">
            <div className="flex items-center rounded-lg border border-brand-border bg-brand-surface px-3 py-1.5">
              <FiSearch className="text-brand-muted mr-2 text-xs" />
              <input
                type="text"
                placeholder="Select stock (e.g. Reliance, TCS)..."
                value={instQuery}
                onChange={(e) => setInstQuery(e.target.value)}
                className="w-full bg-transparent text-xs text-white placeholder-brand-muted outline-none"
              />
            </div>
            {instResults.length > 0 && (
              <ul className="absolute top-9 left-0 z-50 max-h-60 w-full overflow-y-auto rounded-lg border border-brand-border bg-brand-surface py-1 shadow-2xl">
                {instResults.map((item) => (
                  <li
                    key={item.instrument_key || item.symbol}
                    onClick={() => handleSelectInstrument(item.symbol)}
                    className="flex items-center justify-between px-3 py-2 text-xs hover:bg-brand-active cursor-pointer"
                  >
                    <span className="font-bold text-white">{item.trading_symbol || item.symbol}</span>
                    <span className="text-[10px] text-brand-muted truncate max-w-[110px]">{item.name}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <button
            onClick={() => setFilterSymbol(!filterSymbol)}
            className={`rounded-lg px-3.5 py-2 text-xs font-bold border transition-colors ${
              filterSymbol ? 'border-brand-primary text-brand-primary bg-brand-primary/10' : 'border-brand-border text-brand-muted hover:text-brand-text'
            }`}
          >
            {filterSymbol ? `Focus: ${symbol}` : 'Focus: Indian Market'}
          </button>

          <form onSubmit={handleSearchSubmit} className="flex items-center gap-1">
            <input
              type="text"
              placeholder="Filter keyword (RBI, bank...)"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="rounded-lg border border-brand-border bg-brand-surface px-3 py-1.5 text-xs text-brand-text outline-none focus:border-brand-primary w-44"
            />
            <button type="submit" title="Search market news" className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-primary text-white hover:bg-brand-primary/95">
              <FiSearch />
            </button>
          </form>

          <button
            onClick={() => loadNewsFeed(true)}
            disabled={refreshing || loading}
            className="flex items-center gap-1.5 rounded-lg border border-brand-border bg-brand-surface px-3 py-1.5 text-xs font-bold text-white hover:bg-brand-active disabled:opacity-50"
          >
            <FiRefreshCw className={refreshing ? 'animate-spin' : ''} />
            Refresh
          </button>
        </div>
      </div>

      {/* Quick Instrument Pills */}
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-[10px] font-bold uppercase text-brand-muted">Instrument Feed:</span>
        <button
          onClick={() => setFilterSymbol(false)}
          className={`rounded-full px-3 py-1 text-[11px] font-bold border transition-colors ${
            !filterSymbol
              ? 'border-brand-primary bg-brand-primary/15 text-brand-primary'
              : 'border-brand-border bg-brand-surface text-brand-muted hover:text-white'
          }`}
        >
          Indian Market Basket
        </button>
        {QUICK_STOCKS.map((q) => (
          <button
            key={q.symbol}
            onClick={() => handleSelectInstrument(q.symbol)}
            className={`rounded-full px-3 py-1 text-[11px] font-bold border transition-colors ${
              filterSymbol && symbol === q.symbol
                ? 'border-brand-primary bg-brand-primary/15 text-brand-primary'
                : 'border-brand-border bg-brand-surface text-brand-muted hover:text-white'
            }`}
          >
            {q.label}
          </button>
        ))}
      </div>

      {(error || (newsStatus && !newsStatus.available)) && (
        <div className="rounded-xl bg-brand-warning/10 border border-brand-warning/40 p-4 text-xs text-brand-warning flex items-start gap-2.5">
          <FiAlertTriangle className="text-base shrink-0 mt-0.5" />
          <div>
            <p className="font-bold text-white">Upstox News Unavailable ({newsStatus?.status || 'ERROR'})</p>
            <p className="text-brand-muted mt-0.5">{error || newsStatus?.error}</p>
          </div>
        </div>
      )}

      {newsStatus?.outdated_count > 0 && (
        <div className="rounded-xl bg-brand-warning/10 border border-brand-warning/30 px-4 py-2.5 text-[11px] text-brand-warning flex items-center gap-2">
          <FiAlertTriangle className="shrink-0" />
          <span>
            Detected {newsStatus.outdated_count} outdated article(s) older than 7 days; excluded from active ML &amp; VADER sentiment scoring.
          </span>
        </div>
      )}

      {sentiment && (
        <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
            <h3 className="text-sm font-bold text-white">
              VADER Sentiment Distribution ({sentiment.sample_size || 0} active articles{filterSymbol && symbol ? ` · ${symbol}` : ''})
            </h3>
            <span className="text-[10px] font-bold text-brand-muted uppercase">
              Source: Upstox News V2 · Engine: {sentiment.engine || 'NLTK_VADER'}
            </span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6 items-center">
            <div className="text-center md:border-r border-brand-border/60 pr-4">
              <span className="text-[10px] text-brand-muted uppercase font-bold tracking-wider">Overall Sentiment</span>
              <p className={`text-2xl font-extrabold mt-1.5 ${
                sentiment.overall_sentiment === 'POSITIVE' ? 'text-brand-success' :
                sentiment.overall_sentiment === 'NEGATIVE' ? 'text-brand-danger' : 'text-brand-warning'
              }`}>
                {sentiment.overall_sentiment}
              </p>
              <span className="text-[10px] text-brand-muted">Weighted Score: {sentiment.sentiment_score ?? 0}</span>
            </div>

            <div className="md:col-span-3 space-y-3">
              <div>
                <div className="flex justify-between text-xs font-semibold mb-1">
                  <span className="text-brand-success flex items-center gap-1"><FiThumbsUp /> Positive ({sentiment.positive_count ?? 0})</span>
                  <span className="text-brand-success">{sentiment.positive_percent ?? 0}%</span>
                </div>
                <div className="w-full bg-brand-bg rounded-full h-2">
                  <div className="bg-brand-success h-2 rounded-full" style={{ width: `${sentiment.positive_percent ?? 0}%` }}></div>
                </div>
              </div>
              <div>
                <div className="flex justify-between text-xs font-semibold mb-1">
                  <span className="text-brand-danger flex items-center gap-1"><FiThumbsDown /> Negative ({sentiment.negative_count ?? 0})</span>
                  <span className="text-brand-danger">{sentiment.negative_percent ?? 0}%</span>
                </div>
                <div className="w-full bg-brand-bg rounded-full h-2">
                  <div className="bg-brand-danger h-2 rounded-full" style={{ width: `${sentiment.negative_percent ?? 0}%` }}></div>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
        {news.length > 0 ? news.map((item, idx) => {
          const label = item.sentiment?.label || 'NEUTRAL';
          const freshStatus = item.freshness_status || 'RECENT';
          return (
            <div key={item.url || idx} className="flex flex-col justify-between rounded-xl border border-brand-border bg-brand-surface overflow-hidden hover:border-brand-primary/50 transition-all">
              <div>
                {item.image && (
                  <img
                    src={item.image}
                    alt={item.title}
                    className="h-36 w-full object-cover border-b border-brand-border/40"
                    onError={(e) => { e.currentTarget.style.display = 'none'; }}
                  />
                )}
                <div className="p-5">
                  <div className="flex flex-wrap items-center justify-between gap-1.5 mb-3">
                    <div className="flex items-center gap-1.5">
                      <span className="text-[10px] font-bold text-brand-muted uppercase bg-brand-bg border border-brand-border px-2 py-0.5 rounded">
                        {item.source || 'Upstox News'}
                      </span>
                      <span className={`text-[9px] font-bold px-1.5 py-0.5 rounded uppercase ${
                        item.is_outdated
                          ? 'bg-brand-danger/15 text-brand-danger'
                          : freshStatus === 'FRESH'
                          ? 'bg-brand-primary/15 text-brand-primary'
                          : 'bg-brand-bg text-brand-muted'
                      }`}>
                        {item.age_label || freshStatus}
                      </span>
                    </div>
                    <span className={`text-[9px] font-bold px-2 py-0.5 rounded uppercase ${
                      label === 'POSITIVE' ? 'bg-brand-success/20 text-brand-success' :
                      label === 'NEGATIVE' ? 'bg-brand-danger/20 text-brand-danger' : 'bg-brand-warning/20 text-brand-warning'
                    }`}>
                      {label} ({item.sentiment?.compound ?? 0})
                    </span>
                  </div>
                  <h4 className="text-xs font-bold text-white line-clamp-2 leading-relaxed mb-2">{item.title}</h4>
                  <p className="text-[11px] text-brand-muted line-clamp-3 leading-relaxed">
                    {item.summary || 'Open the full Upstox article for complete coverage.'}
                  </p>
                </div>
              </div>
              <div className="flex items-center justify-between border-t border-brand-border/40 px-5 py-3 text-[10px] text-brand-muted">
                <span>{formatPublishedTimestamp(item.published_ist || item.time)}</span>
                {item.url && (
                  <a
                    href={item.url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 font-bold text-brand-primary hover:underline shrink-0"
                  >
                    Read Article <FiExternalLink />
                  </a>
                )}
              </div>
            </div>
          );
        }) : (
          <div className="col-span-full text-center py-12 text-xs text-brand-muted rounded-xl border border-brand-border bg-brand-surface">
            No recent Upstox News articles found for {filterSymbol ? symbol : (query || 'the selected filter')}. Try another instrument such as RELIANCE, TCS, or INFY.
          </div>
        )}
      </div>
    </div>
  );
};

export default News;
