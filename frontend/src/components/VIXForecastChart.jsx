import React, { useState } from 'react';
import { motion } from 'framer-motion';

const VIXForecastChart = ({ history = [], forecast = [] }) => {
  const [hoveredIdx, setHoveredIdx] = useState(null);

  // Chart parameters
  const width = 500;
  const height = 180;
  const padding = 20;

  // Combine actual and predicted points to construct min/max scales
  const histPoints = history.slice(-20); // Last 20 days
  const allVals = [
    ...histPoints.map(h => h.value),
    ...forecast.map(f => f.predicted),
    ...forecast.map(f => f.lower_bound),
    ...forecast.map(f => f.upper_bound)
  ];
  
  const minVal = Math.min(...allVals) - 1.0;
  const maxVal = Math.max(...allVals) + 1.0;
  const valRange = maxVal - minVal;

  // Coordinate mapping function
  const getCoords = (val, idx, total) => {
    const x = padding + (idx / (total - 1)) * (width - 2 * padding);
    const y = height - padding - ((val - minVal) / valRange) * (height - 2 * padding);
    return { x, y };
  };

  // 1. Plot historical path
  const histCoords = histPoints.map((h, idx) => getCoords(h.value, idx, histPoints.length + forecast.length));
  const histPath = histCoords.length > 0 ? `M ${histCoords[0].x} ${histCoords[0].y} ` + histCoords.map(p => `L ${p.x} ${p.y}`).join(' ') : '';

  // 2. Plot predicted center path (starts at the last historical point)
  const lastHistCoord = histCoords[histCoords.length - 1];
  const fcCoords = forecast.map((f, idx) => getCoords(f.predicted, histPoints.length + idx, histPoints.length + forecast.length));
  
  const fcPath = lastHistCoord && fcCoords.length > 0 
    ? `M ${lastHistCoord.x} ${lastHistCoord.y} ` + fcCoords.map(p => `L ${p.x} ${p.y}`).join(' ') 
    : '';

  // 3. Plot confidence interval area shaded polygon
  // Bounds start at last historical coordinate
  const upperCoords = forecast.map((f, idx) => getCoords(f.upper_bound, histPoints.length + idx, histPoints.length + forecast.length));
  const lowerCoords = forecast.map((f, idx) => getCoords(f.lower_bound, histPoints.length + idx, histPoints.length + forecast.length));
  
  let areaPath = '';
  if (lastHistCoord && upperCoords.length > 0 && lowerCoords.length > 0) {
    const forward = upperCoords.map(p => `L ${p.x} ${p.y}`).join(' ');
    const backward = [...lowerCoords].reverse().map(p => `L ${p.x} ${p.y}`).join(' ');
    areaPath = `M ${lastHistCoord.x} ${lastHistCoord.y} ${forward} L ${lowerCoords[lowerCoords.length-1].x} ${lowerCoords[lowerCoords.length-1].y} ${backward} Z`;
  }

  // Handle hover points
  const allPoints = [
    ...histPoints.map((h, i) => ({ type: 'actual', date: h.time, value: h.value, label: 'Actual VIX' })),
    ...forecast.map((f, i) => ({ type: 'forecast', date: f.period, value: f.predicted, lower: f.lower_bound, upper: f.upper_bound, conf: f.confidence, label: 'AI Forecast' }))
  ];

  return (
    <div className="flex flex-col p-6 rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md shadow-lg h-full">
      <div className="flex justify-between items-center mb-4">
        <div>
          <h3 className="text-xs font-bold tracking-wider text-brand-muted uppercase">AI Volatility forecasting (90D)</h3>
          <p className="text-[10px] text-brand-muted mt-0.5">Ensemble recursive prediction interval model</p>
        </div>
        
        {/* Model tags */}
        <div className="flex gap-1.5 text-[9px] font-semibold">
          <span className="text-brand-success bg-brand-success/10 px-2 py-0.5 rounded">Prophet</span>
          <span className="text-brand-primary bg-brand-primary/10 px-2 py-0.5 rounded">LSTM</span>
          <span className="text-brand-warning bg-brand-warning/10 px-2 py-0.5 rounded">GARCH</span>
        </div>
      </div>

      {/* SVG Canvas Area */}
      <div className="relative w-full h-[180px] bg-brand-bg/40 rounded-xl border border-brand-border p-2">
        <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-full overflow-visible">
          {/* Shaded confidence interval region */}
          {areaPath && (
            <path
              d={areaPath}
              fill="url(#forecast-glow)"
              opacity="0.12"
            />
          )}

          {/* Gradients */}
          <defs>
            <linearGradient id="forecast-glow" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#3B82F6" stopOpacity="0" />
              <stop offset="50%" stopColor="#3B82F6" stopOpacity="0.4" />
              <stop offset="100%" stopColor="#F59E0B" stopOpacity="0.8" />
            </linearGradient>
          </defs>

          {/* Horizontal grid lines */}
          <line x1={padding} y1={padding} x2={width - padding} y2={padding} stroke="#1E293B" strokeWidth="1" strokeDasharray="3" />
          <line x1={padding} y1={height/2} x2={width - padding} y2={height/2} stroke="#1E293B" strokeWidth="1" strokeDasharray="3" />
          <line x1={padding} y1={height - padding} x2={width - padding} y2={height - padding} stroke="#1E293B" strokeWidth="1" />

          {/* Historical Path Line */}
          {histPath && (
            <polyline
              fill="none"
              stroke="#94A3B8"
              strokeWidth="2"
              points={histCoords.map(p => `${p.x},${p.y}`).join(' ')}
            />
          )}

          {/* Forecast Path Line */}
          {fcPath && (
            <polyline
              fill="none"
              stroke="#F59E0B"
              strokeWidth="2.5"
              strokeDasharray="4"
              points={lastHistCoord ? `${lastHistCoord.x},${lastHistCoord.y} ` + fcCoords.map(p => `${p.x},${p.y}`).join(' ') : ''}
            />
          )}

          {/* Forecast separator line */}
          {lastHistCoord && (
            <line
              x1={lastHistCoord.x}
              y1={padding}
              x2={lastHistCoord.x}
              y2={height - padding}
              stroke="#3B82F6"
              strokeWidth="1.5"
              strokeDasharray="2"
            />
          )}

          {/* Timeline text labels */}
          <text x={padding} y={height - padding + 15} fill="#64748B" fontSize="8" textAnchor="start">Historical 20D</text>
          {lastHistCoord && (
            <text x={lastHistCoord.x + 8} y={height - padding + 15} fill="#F59E0B" fontSize="8" textAnchor="start">AI Forecast Zone</text>
          )}

          {/* Interactive hover circles */}
          {allPoints.map((p, idx) => {
            const coord = idx < histPoints.length ? histCoords[idx] : fcCoords[idx - histPoints.length];
            if (!coord) return null;
            return (
              <circle
                key={idx}
                cx={coord.x}
                cy={coord.y}
                r={hoveredIdx === idx ? 5 : 2}
                fill={p.type === 'actual' ? '#94A3B8' : '#F59E0B'}
                className="cursor-pointer transition-all duration-150"
                onMouseEnter={() => setHoveredIdx(idx)}
                onMouseLeave={() => setHoveredIdx(null)}
              />
            );
          })}
        </svg>

        {/* Hover info tooltip */}
        {hoveredIdx !== null && allPoints[hoveredIdx] && (
          <div className="absolute top-4 right-4 bg-brand-surface border border-brand-border p-2.5 rounded-lg shadow-2xl text-[10px] leading-normal z-50 text-brand-text max-w-[160px]">
            <div className="font-bold text-white mb-0.5">{allPoints[hoveredIdx].label}</div>
            <div>Date/Period: <span className="font-bold text-slate-100">{allPoints[hoveredIdx].date}</span></div>
            <div>Predicted VIX: <span className="font-bold text-brand-warning">{allPoints[hoveredIdx].value.toFixed(2)}</span></div>
            {allPoints[hoveredIdx].type === 'forecast' && (
              <>
                <div className="border-t border-brand-border/40 my-1 pt-1">
                  Range: <span className="font-bold text-slate-300">[{allPoints[hoveredIdx].lower}-{allPoints[hoveredIdx].upper}]</span>
                </div>
                <div>Confidence: <span className="font-bold text-brand-success">{allPoints[hoveredIdx].conf}%</span></div>
              </>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default VIXForecastChart;
