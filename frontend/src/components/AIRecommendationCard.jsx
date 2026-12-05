import React from 'react';
import { motion } from 'framer-motion';
import { FiAlertCircle, FiAward } from 'react-icons/fi';

const AIRecommendationCard = ({ strategies = [] }) => {
  return (
    <div className="flex flex-col p-6 rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md shadow-lg h-full">
      <h3 className="text-xs font-bold tracking-wider text-brand-muted uppercase mb-4">VIX-Regime Option Hedging Reference</h3>

      {strategies.length === 0 ? (
        <div className="flex-1 flex items-center justify-center text-xs text-brand-muted py-6">
          Connect Upstox for live India VIX regime hedging guidance.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4">
          {strategies.map((strat, idx) => (
            <motion.div
              key={strat.name}
              className="p-3.5 rounded-xl border border-brand-border bg-brand-bg/50 hover:bg-brand-surface/30 transition-all flex flex-col justify-between"
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.25, delay: idx * 0.06 }}
            >
              <div className="flex justify-between items-start">
                <div>
                  <h4 className="text-sm font-black text-white">{strat.name}</h4>
                  <p className="text-[10px] text-brand-muted mt-0.5">{strat.condition}</p>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4 mt-3 pt-2.5 border-t border-brand-border/30 text-[10px]">
                <div className="flex items-center gap-1">
                  <FiAlertCircle className="text-brand-danger" />
                  <span className="text-brand-muted">Risk: <strong className="text-white font-bold">{strat.risk}</strong></span>
                </div>
                <div className="flex items-center gap-1">
                  <FiAward className="text-brand-success" />
                  <span className="text-brand-muted">Profile: <strong className="text-white font-bold">{strat.reward}</strong></span>
                </div>
              </div>
            </motion.div>
          ))}
        </div>
      )}
    </div>
  );
};

export default AIRecommendationCard;
