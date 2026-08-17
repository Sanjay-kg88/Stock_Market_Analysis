import React, { useState, useEffect } from 'react';
import { getMarketNews, getCompanyNews } from '../../services/newsService';
import { useStock } from '../../context/StockContext';
import { 
  FiBookOpen, 
  FiSearch, 
  FiThumbsUp, 
  FiThumbsDown, 
  FiTrendingUp,
  FiActivity
} from 'react-icons/fi';

const News = () => {
  const { symbol } = useStock();

  const [news, setNews] = useState([]);
  const [sentiment, setSentiment] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  const [filterSymbol, setFilterSymbol] = useState(false);
  const [query, setQuery] = useState('');

  const loadNewsFeed = async () => {
    setLoading(true);
    setError(null);
    try {
      if (filterSymbol && symbol) {
        const res = await getCompanyNews(symbol);
        setNews(res.news || []);
        setSentiment(res.sentiment_summary || null);
      } else {
        const items = await getMarketNews(query || 'stock market');
        setNews(items || []);
        
        // Calculate dynamic sentiment distributions
        const headlines = items.map(i => i.title).filter(Boolean);
        let pos = 0, neg = 0, neu = 0;
        headlines.forEach(h => {
          const l = h.toLowerCase();
          const positive = ["buy", "bullish", "profit", "surge", "gain", "rise", "growth", "high", "outperform", "beat"];
          const negative = ["sell", "bearish", "loss", "drop", "slide", "panic", "plummet", "fall", "miss", "crash"];
          let pMatch = positive.some(w => l.includes(w));
          let nMatch = negative.some(w => l.includes(w));
          if (pMatch && !nMatch) pos++;
          else if (nMatch && !pMatch) neg++;
          else neu++;
        });
        const total = headlines.length || 1;
        setSentiment({
          overall_sentiment: pos > neg ? 'POSITIVE' : neg > pos ? 'NEGATIVE' : 'NEUTRAL',
          positive_percent: parseFloat(((pos / total) * 100).toFixed(1)),
          negative_percent: parseFloat(((neg / total) * 100).toFixed(1)),
          neutral_percent: parseFloat(((neu / total) * 100).toFixed(1))
        });
      }
    } catch (err) {
      console.error(err);
      setError('Failed to query headlines feed.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadNewsFeed();
  }, [filterSymbol, symbol]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    setFilterSymbol(false);
    loadNewsFeed();
  };

  if (loading && news.length === 0) {
    return (
      <div className="flex h-[calc(100vh-10rem)] items-center justify-center text-brand-muted">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-brand-primary border-t-transparent"></div>
        <span className="ml-3 text-sm font-semibold">Analyzing Market Sentiment...</span>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header Controls */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white">Sentiment & News</h2>
          <p className="text-xs text-brand-muted">Financial coverage parsed with rule-based NLP sentiment scoring.</p>
        </div>

        {/* Filters */}
        <div className="flex flex-wrap items-center gap-3">
          <button
            onClick={() => setFilterSymbol(!filterSymbol)}
            className={`rounded-lg px-4 py-2 text-xs font-bold border transition-colors ${
              filterSymbol 
                ? 'border-brand-primary text-brand-primary bg-brand-primary/10' 
                : 'border-brand-border text-brand-muted hover:text-brand-text'
            }`}
          >
            {filterSymbol ? `Focus: ${symbol}` : `Focus: General Market`}
          </button>
          
          <form onSubmit={handleSearchSubmit} className="flex items-center gap-1">
            <input
              type="text"
              placeholder="Search keyword..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="rounded-lg border border-brand-border bg-brand-surface px-3 py-1.5 text-xs text-brand-text outline-none focus:border-brand-primary"
            />
            <button
              type="submit"
              className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-primary text-white hover:bg-brand-primary/95"
            >
              <FiSearch />
            </button>
          </form>
        </div>
      </div>

      {error && (
        <div className="rounded-lg bg-brand-danger/10 border border-brand-danger p-3 text-xs text-brand-danger">
          {error}
        </div>
      )}

      {/* Sentiment consensus metrics */}
      {sentiment && (
        <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
          <h3 className="text-sm font-bold text-white mb-4">Sentiment Distribution Overview</h3>
          
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6 items-center">
            {/* Status card */}
            <div className="text-center md:border-r border-brand-border/60 pr-4">
              <span className="text-[10px] text-brand-muted uppercase font-bold tracking-wider">Overall Sentiment</span>
              <p className={`text-2xl font-extrabold mt-1.5 ${
                sentiment.overall_sentiment === 'POSITIVE' ? 'text-brand-success' :
                sentiment.overall_sentiment === 'NEGATIVE' ? 'text-brand-danger' :
                'text-brand-warning'
              }`}>
                {sentiment.overall_sentiment}
              </p>
            </div>

            {/* Progress tracks */}
            <div className="md:col-span-3 space-y-3">
              <div>
                <div className="flex justify-between text-xs font-semibold mb-1">
                  <span className="text-brand-success flex items-center gap-1"><FiThumbsUp /> Positive Headlines</span>
                  <span className="text-brand-success">{sentiment.positive_percent}%</span>
                </div>
                <div className="w-full bg-brand-bg rounded-full h-2">
                  <div className="bg-brand-success h-2 rounded-full" style={{ width: `${sentiment.positive_percent}%` }}></div>
                </div>
              </div>

              <div>
                <div className="flex justify-between text-xs font-semibold mb-1">
                  <span className="text-brand-danger flex items-center gap-1"><FiThumbsDown /> Negative Headlines</span>
                  <span className="text-brand-danger">{sentiment.negative_percent}%</span>
                </div>
                <div className="w-full bg-brand-bg rounded-full h-2">
                  <div className="bg-brand-danger h-2 rounded-full" style={{ width: `${sentiment.negative_percent}%` }}></div>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* News Feed Grid */}
      <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
        {news.length > 0 ? (
          news.map((item, idx) => {
            const label = item.sentiment?.label || 'NEUTRAL';
            return (
              <div 
                key={idx}
                className="flex flex-col justify-between rounded-xl border border-brand-border bg-brand-surface p-5 hover:border-brand-primary/50 hover:shadow-xl transition-all"
              >
                <div>
                  {/* Source and Sentiment Badge */}
                  <div className="flex items-center justify-between mb-3">
                    <span className="text-[10px] font-bold text-brand-muted uppercase bg-brand-bg border border-brand-border px-2 py-0.5 rounded">
                      {item.source}
                    </span>
                    <span className={`text-[9px] font-bold px-2 py-0.5 rounded uppercase ${
                      label === 'POSITIVE' ? 'bg-brand-success/20 text-brand-success' :
                      label === 'NEGATIVE' ? 'bg-brand-danger/20 text-brand-danger' :
                      'bg-brand-warning/20 text-brand-warning'
                    }`}>
                      {label}
                    </span>
                  </div>

                  {/* Headline Title */}
                  <h4 className="text-xs font-bold text-white line-clamp-2 leading-relaxed mb-2">
                    {item.title}
                  </h4>

                  {/* Headline Summary */}
                  <p className="text-[11px] text-brand-muted line-clamp-3 leading-relaxed mb-4">
                    {item.summary || 'Click below to review the coverage details.'}
                  </p>
                </div>

                <div className="flex items-center justify-between border-t border-brand-border/40 pt-3 text-[9px] text-brand-muted">
                  <span>{item.time ? new Date(item.time).toLocaleDateString() : 'Today'}</span>
                  <a 
                    href={item.url} 
                    target="_blank" 
                    rel="noreferrer" 
                    className="font-bold text-brand-primary hover:underline"
                  >
                    Read Article
                  </a>
                </div>
              </div>
            );
          })
        ) : (
          <div className="col-span-full text-center py-12 text-xs text-brand-muted">
            No headlines matches. Try another keyword query.
          </div>
        )}
      </div>
    </div>
  );
};

export default News;
