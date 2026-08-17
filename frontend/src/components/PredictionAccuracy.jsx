import React from 'react';
import { motion } from 'framer-motion';

const PredictionAccuracy = ({ mae = 0.25, rmse = 0.32, accuracy = 94.20, rating = 'EXCELLENT' }) => {
  return (
    <div className="flex flex-col p-6 rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md shadow-lg h-full justify-between">
      <div>
        <h3 className="text-xs font-bold tracking-wider text-brand-muted uppercase mb-4">ML Volatility Model Performance</h3>
        
        <div className="flex items-baseline justify-between mb-4">
          <span className="text-3xl font-black text-white">{accuracy.toFixed(1)}%</span>
          <span className="text-[9px] font-black uppercase text-brand-success bg-brand-success/10 px-2 py-0.5 rounded tracking-wider">
            {rating}
          </span>
        </div>

        <div className="space-y-2 text-xs">
          <div className="flex justify-between items-center py-1 border-b border-brand-border/30">
            <span className="text-brand-muted">Mean Absolute Error (MAE)</span>
            <span className="font-bold text-white">{mae.toFixed(3)}</span>
          </div>
          <div className="flex justify-between items-center py-1 border-b border-brand-border/30">
            <span className="text-brand-muted">Root Mean Squared Error (RMSE)</span>
            <span className="font-bold text-white">{rmse.toFixed(3)}</span>
          </div>
          <div className="flex justify-between items-center py-1">
            <span className="text-brand-muted">Predictive Confidence Bound</span>
            <span className="font-bold text-brand-primary">95% Interval</span>
          </div>
        </div>
      </div>

      <div className="text-[9px] text-brand-muted leading-tight border-t border-brand-border/40 pt-3 mt-4">
        Accuracy calculated recursively over the past 30 testing validation instances.
      </div>
    </div>
  );
};

export default PredictionAccuracy;
