import React, { useState } from 'react';

const VIXForecastChart = ({ history = [], intraday = [] }) => {
  const [mode, setMode] = useState(intraday.length > 0 ? 'intraday' : 'historical');
  const [hoveredIdx, setHoveredIdx] = useState(null);

  const series = mode === 'intraday' && intraday.length > 0 ? intraday : history.slice(-60);
  const width = 500;
  const height = 180;
  const padding = 24;

  if (!series || series.length === 0) {
    return (
      <div className="flex flex-col p-6 rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md shadow-lg h-full">
        <div className="flex justify-between items-center mb-4">
          <h3 className="text-xs font-bold tracking-wider text-brand-muted uppercase">India VIX Trend Chart</h3>
        </div>
        <div className="flex-1 flex items-center justify-center bg-brand-bg/40 rounded-xl border border-brand-border text-xs text-brand-muted min-h-[180px]">
          Historical and intraday India VIX candles will appear once Upstox is connected.
        </div>
      </div>
    );
  }

  const vals = series.map((p) => Number(p.value));
  const minVal = Math.min(...vals) - 0.5;
  const maxVal = Math.max(...vals) + 0.5;
  const valRange = Math.max(maxVal - minVal, 0.1);

  const coords = series.map((p, idx) => ({
    x: padding + (idx / Math.max(series.length - 1, 1)) * (width - 2 * padding),
    y: height - padding - ((Number(p.value) - minVal) / valRange) * (height - 2 * padding),
    ...p,
  }));

  const pointsStr = coords.map((c) => `${c.x},${c.y}`).join(' ');

  return (
    <div className="flex flex-col p-6 rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md shadow-lg h-full">
      <div className="flex justify-between items-center mb-4">
        <div>
          <h3 className="text-xs font-bold tracking-wider text-brand-muted uppercase">India VIX Trajectory (Upstox)</h3>
          <p className="text-[10px] text-brand-muted mt-0.5">Actual Exchange Implied Volatility Candles</p>
        </div>

        <div className="flex gap-1 bg-brand-bg p-1 rounded-lg text-[10px] font-bold">
          <button
            onClick={() => setMode('intraday')}
            disabled={intraday.length === 0}
            className={`px-2.5 py-1 rounded ${mode === 'intraday' ? 'bg-brand-primary text-white' : 'text-brand-muted'} disabled:opacity-40`}
          >
            Intraday
          </button>
          <button
            onClick={() => setMode('historical')}
            disabled={history.length === 0}
            className={`px-2.5 py-1 rounded ${mode === 'historical' ? 'bg-brand-primary text-white' : 'text-brand-muted'} disabled:opacity-40`}
          >
            Historical
          </button>
        </div>
      </div>

      <div className="relative w-full h-[190px] bg-brand-bg/40 rounded-xl border border-brand-border p-2">
        <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-full overflow-visible">
          <line x1={padding} y1={padding} x2={width - padding} y2={padding} stroke="#1E293B" strokeWidth="1" strokeDasharray="3" />
          <line x1={padding} y1={height / 2} x2={width - padding} y2={height / 2} stroke="#1E293B" strokeWidth="1" strokeDasharray="3" />
          <line x1={padding} y1={height - padding} x2={width - padding} y2={height - padding} stroke="#1E293B" strokeWidth="1" />

          <text x={padding - 4} y={padding + 4} fill="#64748B" fontSize="8" textAnchor="end">{maxVal.toFixed(1)}</text>
          <text x={padding - 4} y={height - padding + 3} fill="#64748B" fontSize="8" textAnchor="end">{minVal.toFixed(1)}</text>

          <polyline fill="none" stroke="#F59E0B" strokeWidth="2.2" points={pointsStr} />

          {coords.map((c, idx) => (
            <circle
              key={idx}
              cx={c.x}
              cy={c.y}
              r={hoveredIdx === idx ? 4.5 : 1.8}
              fill="#F59E0B"
              className="cursor-pointer"
              onMouseEnter={() => setHoveredIdx(idx)}
              onMouseLeave={() => setHoveredIdx(null)}
            />
          ))}
        </svg>

        {hoveredIdx !== null && coords[hoveredIdx] && (
          <div className="absolute top-3 right-3 bg-brand-surface border border-brand-border p-2 rounded-lg shadow-xl text-[10px] text-white">
            <div className="text-brand-muted">{coords[hoveredIdx].time}</div>
            <div className="font-bold text-brand-warning">VIX: {Number(coords[hoveredIdx].value).toFixed(2)}</div>
          </div>
        )}
      </div>
    </div>
  );
};

export default VIXForecastChart;
