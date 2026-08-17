import React from 'react';
import { motion } from 'framer-motion';

const CorrelationHeatmap = ({ matrix = {}, rolling = [] }) => {
  const assets = ["INDIA_VIX", "NIFTY_50", "BANKNIFTY", "SENSEX", "FINNIFTY", "MIDCAP", "SMALLCAP"];

  // Color mapping function for correlation values (-1.0 to 1.0)
  const getCellColor = (val) => {
    if (val === undefined) return 'bg-brand-surface text-brand-muted';
    // Positive correlation (Blue)
    if (val > 0) {
      const opacity = Math.round(val * 10) * 10;
      if (opacity >= 80) return 'bg-blue-600/80 text-white';
      if (opacity >= 60) return 'bg-blue-600/60 text-slate-100';
      if (opacity >= 40) return 'bg-blue-600/40 text-slate-200';
      return 'bg-blue-600/20 text-slate-300';
    }
    // Negative correlation (Red)
    if (val < 0) {
      const abs = Math.abs(val);
      const opacity = Math.round(abs * 10) * 10;
      if (opacity >= 80) return 'bg-rose-600/80 text-white';
      if (opacity >= 60) return 'bg-rose-600/60 text-slate-100';
      if (opacity >= 40) return 'bg-rose-600/40 text-slate-200';
      return 'bg-rose-600/20 text-slate-300';
    }
    return 'bg-brand-surface text-brand-muted';
  };

  // Generate SVG path for rolling correlation line
  const generateRollingPath = () => {
    if (rolling.length === 0) return '';
    const width = 360;
    const height = 60;
    const padding = 5;
    
    const points = rolling.map((item, idx) => {
      const x = padding + (idx / (rolling.length - 1)) * (width - 2 * padding);
      // Map correlation -1.0 to 1.0 to height to padding
      // -1.0 is at top (high inverse), 1.0 at bottom? No, standard chart: 1.0 at top, -1.0 at bottom.
      // But VIX correlation is mostly negative, so mapping -1.0 near the top makes it easy to read.
      // Let's map -1.0 to height - padding (bearish zone) and 1.0 to padding (bullish zone).
      const y = height / 2 - (item.correlation * (height / 2 - padding));
      return { x, y };
    });
    
    return points.map(p => `${p.x},${p.y}`).join(' ');
  };

  const rollingPath = generateRollingPath();

  return (
    <div className="flex flex-col p-6 rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md shadow-lg h-full">
      <div className="flex justify-between items-center mb-4">
        <h3 className="text-xs font-bold tracking-wider text-brand-muted uppercase">Macro Volatility Correlation Matrix</h3>
        <span className="text-[9px] font-semibold text-brand-primary bg-brand-primary/10 px-2 py-0.5 rounded">Pearson (30D)</span>
      </div>

      {/* Grid Heatmap */}
      <div className="overflow-x-auto">
        <div className="min-w-[400px] space-y-1">
          {/* Header Row */}
          <div className="grid grid-cols-8 gap-1 text-[9px] font-bold text-brand-muted uppercase text-center pb-1">
            <div></div>
            {assets.map(a => (
              <div key={a} className="truncate" title={a.replace('_', ' ')}>{a.substring(0, 5)}</div>
            ))}
          </div>

          {/* Table Body */}
          {assets.map(rowAsset => (
            <div key={rowAsset} className="grid grid-cols-8 gap-1 items-center text-center">
              {/* Row Label */}
              <div className="text-[9px] font-bold text-brand-muted uppercase text-left truncate pr-1" title={rowAsset.replace('_', ' ')}>
                {rowAsset.substring(0, 5)}
              </div>
              
              {/* Heatmap cells */}
              {assets.map(colAsset => {
                const val = matrix[rowAsset] ? matrix[rowAsset][colAsset] : undefined;
                return (
                  <motion.div
                    key={colAsset}
                    className={`rounded p-1.5 text-[10px] font-extrabold transition-colors ${getCellColor(val)}`}
                    title={`${rowAsset} to ${colAsset}: ${val !== undefined ? val.toFixed(3) : 'N/A'}`}
                    whileHover={{ scale: 1.1, zIndex: 10 }}
                  >
                    {val !== undefined ? val.toFixed(2) : '-'}
                  </motion.div>
                );
              })}
            </div>
          ))}
        </div>
      </div>

      {/* Rolling Correlation Timeline Graph */}
      {rolling.length > 0 && (
        <div className="mt-5 border-t border-brand-border/40 pt-4">
          <div className="flex items-center justify-between text-[10px] mb-2">
            <span className="text-brand-muted font-bold">VIX vs NIFTY 50 Rolling Correlation</span>
            <span className="text-brand-danger font-extrabold">Avg: {matrix["INDIA_VIX"] ? matrix["INDIA_VIX"]["NIFTY_50"] : '-0.82'}</span>
          </div>
          
          <div className="h-16 w-full bg-brand-bg/50 rounded-lg border border-brand-border p-1 relative flex items-center justify-center">
            {/* Center line (0 correlation) */}
            <div className="absolute left-0 w-full h-[1px] bg-brand-border/30 top-1/2" />
            
            <svg className="w-full h-full overflow-visible">
              <polyline
                fill="none"
                stroke="#EF4444"
                strokeWidth="1.5"
                points={rollingPath}
              />
            </svg>
            
            <div className="absolute left-2 top-1 text-[8px] text-brand-muted">Positive</div>
            <div className="absolute left-2 bottom-1 text-[8px] text-brand-muted">Inverse</div>
          </div>
        </div>
      )}
    </div>
  );
};

export default CorrelationHeatmap;
