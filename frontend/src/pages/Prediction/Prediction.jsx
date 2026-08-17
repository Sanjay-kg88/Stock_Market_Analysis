import React, { useState, useEffect } from 'react';
import { useStock } from '../../context/StockContext';
import { useTheme } from '../../context/ThemeContext';
import { getPrediction } from '../../services/predictionService';
import { 
  FiCpu, 
  FiTrendingUp, 
  FiTrendingDown, 
  FiAlertCircle, 
  FiCalendar, 
  FiShield,
  FiActivity
} from 'react-icons/fi';

const Prediction = () => {
  const { symbol, profile } = useStock();
  const { isDark } = useTheme();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchPredictionData = async () => {
      setLoading(true);
      setError(null);
      try {
        const result = await getPrediction(symbol);
        if (result.error) {
          setError(result.error);
        } else {
          setData(result);
        }
      } catch (err) {
        console.error(err);
        setError(err.response?.data?.error || 'Failed to fetch machine learning predictions from python pipeline.');
      } finally {
        setLoading(false);
      }
    };

    fetchPredictionData();
  }, [symbol]);

  if (loading) {
    return (
      <div className="flex h-[calc(100vh-10rem)] items-center justify-center text-brand-muted">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-brand-primary border-t-transparent"></div>
        <span className="ml-3 text-sm font-semibold">Running Random Forest Regression...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-xl border border-brand-danger bg-brand-danger/10 p-6 text-center text-brand-text">
        <FiAlertCircle className="mx-auto text-brand-danger text-3xl mb-3" />
        <h3 className="text-base font-bold mb-2">ML Engine: Insufficient Data</h3>
        <p className="text-xs text-brand-muted mb-4">{error}</p>
        <p className="text-xs">Yahoo Finance must supply at least 60 trading days of historical close series to build prediction tensors. Try `RELIANCE.NS` or `TCS.NS`.</p>
      </div>
    );
  }

  const forecast = data?.forecast || [];
  const minVal = Math.min(...forecast.map(f => f.price), data.current_price) * 0.99;
  const maxVal = Math.max(...forecast.map(f => f.price), data.current_price) * 1.01;
  const range = maxVal - minVal;

  const width = 500;
  const height = 180;
  const padding = 25;

  const points = [
    { x: padding, y: height - padding - ((data.current_price - minVal) / range) * (height - 2 * padding) },
    ...forecast.slice(0, 5).map((f, i) => {
      const x = padding + ((i + 1) / 5) * (width - 2 * padding);
      const y = height - padding - ((f.price - minVal) / range) * (height - 2 * padding);
      return { x, y };
    })
  ];

  const polylinePoints = points.map(p => `${p.x},${p.y}`).join(' ');

  // Actual vs Predicted calculations
  const avp = data?.actual_vs_predicted || [];
  let avpPointsActual = [], avpPointsPred = [];
  let minAvp = 10, maxAvp = 30;
  if (avp.length > 0) {
    const vals = [...avp.map(x => x.actual), ...avp.map(x => x.predicted)];
    minAvp = Math.min(...vals) * 0.98;
    maxAvp = Math.max(...vals) * 1.02;
    const avpRange = maxAvp - minAvp;
    
    avpPointsActual = avp.map((x, i) => {
      const px = padding + (i / (avp.length - 1)) * (width - 2 * padding);
      const py = height - padding - ((x.actual - minAvp) / avpRange) * (height - 2 * padding);
      return { x: px, y: py };
    });
    
    avpPointsPred = avp.map((x, i) => {
      const px = padding + (i / (avp.length - 1)) * (width - 2 * padding);
      const py = height - padding - ((x.predicted - minAvp) / avpRange) * (height - 2 * padding);
      return { x: px, y: py };
    });
  }
  const polylineActual = avpPointsActual.map(p => `${p.x},${p.y}`).join(' ');
  const polylinePred = avpPointsPred.map(p => `${p.x},${p.y}`).join(' ');

  const multiModel = data?.predictions || {};

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2">
          <FiCpu className="text-brand-primary text-xl" />
          <h2 className="text-xl font-bold tracking-tight text-white">AI Price Prediction Page</h2>
        </div>
        <p className="text-xs text-brand-muted">Autoregressive forecast powered by Random Forest, XGBoost, Prophet & LSTM ({symbol}).</p>
      </div>

      {/* Stats Summary */}
      <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
        {/* Quote prediction */}
        <div className="rounded-xl border border-brand-border bg-brand-surface p-6 text-center">
          <span className="text-[10px] font-bold text-brand-muted uppercase tracking-wider">Tomorrow's Projected Price</span>
          <p className="text-3xl font-extrabold text-white mt-2">
            {profile?.currency === 'INR' ? '₹' : '$'}{data.predicted_price_tomorrow?.toLocaleString(undefined, { minimumFractionDigits: 2 })}
          </p>
          <span className={`mt-1.5 inline-flex items-center gap-0.5 text-xs font-bold ${data.predicted_change_percent >= 0 ? 'text-brand-success' : 'text-brand-danger'}`}>
            {data.predicted_change_percent >= 0 ? '+' : ''}{data.predicted_change_percent?.toFixed(2)}%
          </span>
        </div>

        {/* Action alert */}
        <div className="rounded-xl border border-brand-border bg-brand-surface p-6 text-center">
          <span className="text-[10px] font-bold text-brand-muted uppercase tracking-wider">Model Strategy Recommendation</span>
          <p className={`text-3xl font-extrabold mt-2 ${
            data.trend === 'BUY' ? 'text-brand-success' :
            data.trend === 'SELL' ? 'text-brand-danger' :
            'text-brand-warning'
          }`}>
            {data.trend}
          </p>
          <span className="mt-1.5 text-xs font-semibold text-brand-muted flex items-center justify-center gap-1">
            <FiShield /> Confidence Level: {data.confidence_score}%
          </span>
        </div>

        {/* Model parameters */}
        <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
          <span className="text-[10px] font-bold text-brand-muted uppercase tracking-wider block mb-2">Model Performance Details</span>
          <div className="space-y-2 text-xs">
            <div className="flex justify-between">
              <span className="text-brand-muted">Algorithm Ensemble</span>
              <span className="font-bold text-white text-[10px] truncate max-w-[120px]">RF, XGB, Prophet, LSTM</span>
            </div>
            <div className="flex justify-between">
              <span className="text-brand-muted">Feature Space</span>
              <span className="font-bold text-white text-[10px]">Lags (1-5), RSI, Volatility</span>
            </div>
            <div className="flex justify-between">
              <span className="text-brand-muted">Last Trained</span>
              <span className="font-bold text-white text-[10px]">{data.trained_at ? new Date(data.trained_at).toLocaleDateString() : 'N/A'}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Grid: Forecast graph vs Reasons */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Forecast Graph */}
        <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
          <h3 className="text-sm font-bold text-white mb-4">5-Trading Day Price Forecast Path</h3>
          
          <div className="bg-brand-bg/50 rounded-xl p-4 flex items-center justify-center">
            <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-auto overflow-visible">
              <line x1={padding} y1={padding} x2={width - padding} y2={padding} stroke="#1E293B" strokeWidth="1" strokeDasharray="3" />
              <line x1={padding} y1={height/2} x2={width - padding} y2={height/2} stroke="#1E293B" strokeWidth="1" strokeDasharray="3" />
              <line x1={padding} y1={height - padding} x2={width - padding} y2={height - padding} stroke="#1E293B" strokeWidth="1" />
              
              <text x={padding - 5} y={padding + 4} fill="#64748B" fontSize="8" textAnchor="end">₹{maxVal?.toFixed(0)}</text>
              <text x={padding - 5} y={height/2 + 3} fill="#64748B" fontSize="8" textAnchor="end">₹{((minVal+maxVal)/2)?.toFixed(0)}</text>
              <text x={padding - 5} y={height - padding + 3} fill="#64748B" fontSize="8" textAnchor="end">₹{minVal?.toFixed(0)}</text>

              {points.map((p, i) => (
                <line key={i} x1={p.x} y1={padding} x2={p.x} y2={height - padding} stroke="#1E293B" strokeWidth="0.5" strokeDasharray="3" />
              ))}

              <path
                d={`M ${points[0].x} ${height - padding} ${points.map(p => `L ${p.x} ${p.y}`).join(' ')} L ${points[points.length-1].x} ${height - padding} Z`}
                fill="url(#forecast-gradient)"
                opacity="0.1"
              />

              <polyline
                fill="none"
                stroke={data.predicted_change_percent >= 0 ? '#10B981' : '#EF4444'}
                strokeWidth="2.5"
                points={polylinePoints}
              />

              {points.map((p, i) => (
                <g key={i}>
                  <circle
                    cx={p.x}
                    cy={p.y}
                    r="4"
                    fill={isDark ? '#0F1524' : '#FFFFFF'}
                    stroke={data.predicted_change_percent >= 0 ? '#10B981' : '#EF4444'}
                    strokeWidth="2"
                  />
                  <text
                    x={p.x}
                    y={p.y - 8}
                    fill="#F1F5F9"
                    fontSize="7"
                    fontWeight="bold"
                    textAnchor="middle"
                  >
                    ₹{i === 0 ? data.current_price?.toFixed(1) : forecast[i-1].price?.toFixed(1)}
                  </text>
                </g>
              ))}

              <text x={points[0].x} y={height - padding + 15} fill="#64748B" fontSize="8" textAnchor="middle">Current</text>
              {forecast.slice(0, 5).map((f, i) => (
                <text key={i} x={points[i+1].x} y={height - padding + 15} fill="#64748B" fontSize="7" textAnchor="middle">
                  D+{f.day}
                </text>
              ))}

              <defs>
                <linearGradient id="forecast-gradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={data.predicted_change_percent >= 0 ? '#10B981' : '#EF4444'} />
                  <stop offset="100%" stopColor="#000000" stopOpacity="0" />
                </linearGradient>
              </defs>
            </svg>
          </div>
        </div>

        {/* Reasons list */}
        <div className="rounded-xl border border-brand-border bg-brand-surface p-6 flex flex-col justify-between">
          <div>
            <h3 className="text-sm font-bold text-white mb-4">ML Intelligence Reasons</h3>
            <div className="space-y-4">
              {data.reasons?.map((reason, idx) => (
                <div key={idx} className="flex items-start gap-3 rounded bg-brand-bg/40 p-3 border-l-4 border-brand-primary">
                  <span className="text-brand-primary font-bold text-xs">{idx + 1}.</span>
                  <p className="text-xs text-brand-text leading-relaxed font-medium">{reason}</p>
                </div>
              ))}
            </div>
          </div>
          
          <div className="text-[10px] text-brand-muted leading-relaxed border-t border-brand-border/40 pt-4 mt-6">
            <FiActivity className="inline mr-1 text-brand-primary text-xs" />
            ML Pipeline Status: Online. Retraining is automatically scheduled daily on MongoDB database collection refresh to adjust prediction weights.
          </div>
        </div>
      </div>

      {/* Row: Multi-Model Comparison Table */}
      <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
        <h3 className="text-sm font-bold text-white mb-4">Ensemble Multi-Model Algorithm Projections</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-brand-border/60 text-brand-muted font-bold">
                <th className="py-2">Forecast Horizon</th>
                <th className="py-2">Random Forest (Ensemble)</th>
                <th className="py-2">XGBoost Regressor</th>
                <th className="py-2">Prophet Core</th>
                <th className="py-2">Deep LSTM Tensor</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-brand-border/30 text-white font-semibold">
              <tr className="hover:bg-brand-active/20">
                <td className="py-3 text-brand-primary font-bold">Next Day (1D)</td>
                <td className="py-3">₹{multiModel.next_day?.rf?.toLocaleString(undefined, { minimumFractionDigits: 2 })}</td>
                <td className="py-3">₹{multiModel.next_day?.xgb?.toLocaleString(undefined, { minimumFractionDigits: 2 })}</td>
                <td className="py-3">₹{multiModel.next_day?.prophet?.toLocaleString(undefined, { minimumFractionDigits: 2 })}</td>
                <td className="py-3">₹{multiModel.next_day?.lstm?.toLocaleString(undefined, { minimumFractionDigits: 2 })}</td>
              </tr>
              <tr className="hover:bg-brand-active/20">
                <td className="py-3 text-brand-primary font-bold">Next Week (5D)</td>
                <td className="py-3">₹{multiModel.next_week?.rf?.toLocaleString(undefined, { minimumFractionDigits: 2 })}</td>
                <td className="py-3">₹{multiModel.next_week?.xgb?.toLocaleString(undefined, { minimumFractionDigits: 2 })}</td>
                <td className="py-3">₹{multiModel.next_week?.prophet?.toLocaleString(undefined, { minimumFractionDigits: 2 })}</td>
                <td className="py-3">₹{multiModel.next_week?.lstm?.toLocaleString(undefined, { minimumFractionDigits: 2 })}</td>
              </tr>
              <tr className="hover:bg-brand-active/20">
                <td className="py-3 text-brand-primary font-bold">Next Month (20D)</td>
                <td className="py-3">₹{multiModel.next_month?.rf?.toLocaleString(undefined, { minimumFractionDigits: 2 })}</td>
                <td className="py-3">₹{multiModel.next_month?.xgb?.toLocaleString(undefined, { minimumFractionDigits: 2 })}</td>
                <td className="py-3">₹{multiModel.next_month?.prophet?.toLocaleString(undefined, { minimumFractionDigits: 2 })}</td>
                <td className="py-3">₹{multiModel.next_month?.lstm?.toLocaleString(undefined, { minimumFractionDigits: 2 })}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      {/* Row: Actual vs Predicted & Prediction logs */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Actual vs Predicted Overlay Chart */}
        <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-bold text-white">Out-of-Sample Accuracy: Actual vs Predicted</h3>
            <div className="flex items-center gap-3 text-[10px] font-bold">
              <span className="flex items-center gap-1 text-blue-500"><span className="h-2 w-2 rounded-full bg-blue-500 inline-block"></span> Actual</span>
              <span className="flex items-center gap-1 text-amber-500"><span className="h-2 w-2 border-t-2 border-dashed border-amber-500 inline-block"></span> Predicted</span>
            </div>
          </div>
          
          <div className="bg-brand-bg/50 rounded-xl p-4 flex items-center justify-center">
            {avp.length > 0 ? (
              <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-auto overflow-visible">
                <line x1={padding} y1={padding} x2={width - padding} y2={padding} stroke="#1E293B" strokeWidth="1" strokeDasharray="3" />
                <line x1={padding} y1={height/2} x2={width - padding} y2={height/2} stroke="#1E293B" strokeWidth="1" strokeDasharray="3" />
                <line x1={padding} y1={height - padding} x2={width - padding} y2={height - padding} stroke="#1E293B" strokeWidth="1" />
                
                <text x={padding - 5} y={padding + 4} fill="#64748B" fontSize="8" textAnchor="end">₹{maxAvp?.toFixed(0)}</text>
                <text x={padding - 5} y={height/2 + 3} fill="#64748B" fontSize="8" textAnchor="end">₹{((minAvp+maxAvp)/2)?.toFixed(0)}</text>
                <text x={padding - 5} y={height - padding + 3} fill="#64748B" fontSize="8" textAnchor="end">₹{minAvp?.toFixed(0)}</text>

                {/* Actual curve */}
                <polyline fill="none" stroke="#3B82F6" strokeWidth="2" points={polylineActual} />
                
                {/* Predicted curve */}
                <polyline fill="none" stroke="#F59E0B" strokeWidth="2" strokeDasharray="4" points={polylinePred} />

                <text x={padding} y={height - padding + 15} fill="#64748B" fontSize="7" textAnchor="start">{avp[0]?.date}</text>
                <text x={width - padding} y={height - padding + 15} fill="#64748B" fontSize="7" textAnchor="end">{avp[avp.length-1]?.date}</text>
              </svg>
            ) : (
              <div className="text-brand-muted text-xs">Generating backtest comparison dataset...</div>
            )}
          </div>
        </div>

        {/* Prediction Logs ledger */}
        <div className="rounded-xl border border-brand-border bg-brand-surface p-6">
          <h3 className="text-sm font-bold text-white mb-4">Historical Forecast Ledger (Logs)</h3>
          <div className="overflow-y-auto max-h-[180px] space-y-2">
            {data.logs?.map((log, idx) => (
              <div key={idx} className="flex items-center justify-between p-2.5 rounded bg-brand-bg/40 hover:bg-brand-active/20 transition-colors text-xs">
                <div>
                  <span className="text-[10px] text-brand-muted block font-semibold">{log.timestamp}</span>
                  <span className="font-bold text-white">Close: ₹{log.current_price?.toLocaleString()}</span>
                </div>
                <div className="text-right">
                  <span className={`font-bold block ${log.predicted_change_percent >= 0 ? 'text-brand-success' : 'text-brand-danger'}`}>
                    Proj: {log.predicted_change_percent >= 0 ? '+' : ''}{log.predicted_change_percent?.toFixed(2)}%
                  </span>
                  <span className={`text-[10px] font-bold ${log.trend === 'BUY' ? 'text-brand-success' : log.trend === 'SELL' ? 'text-brand-danger' : 'text-brand-warning'}`}>
                    {log.trend} ({log.confidence}%)
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

    </div>
  );
};

export default Prediction;
