import React, { useEffect, useRef } from 'react';
import { createChart, ColorType } from 'lightweight-charts';
import { useTheme } from '../../context/ThemeContext';

const formatIstTime = (timeVal, isIntraday) => {
  if (typeof timeVal === 'string') return timeVal;
  const dt = new Date(timeVal * 1000);
  return new Intl.DateTimeFormat('en-IN', {
    timeZone: 'Asia/Kolkata',
    month: 'short',
    day: '2-digit',
    ...(isIntraday ? { hour: '2-digit', minute: '2-digit', hour12: false } : { year: 'numeric' }),
  }).format(dt);
};

const TradingViewChart = ({
  data = [],
  indicators = false,
  type = 'candlestick',
  hasVolume = true,
  timeframe = '1D',
  liveTick = null,
}) => {
  const chartContainerRef = useRef(null);
  const chartRef = useRef(null);
  const primarySeriesRef = useRef(null);
  const lastCandleRef = useRef(null);
  const { isDark } = useTheme();

  const isIntraday = ['1m', '5m', '10m', '15m', '30m', '1h', '1D', '1W'].includes(timeframe);

  useEffect(() => {
    if (!chartContainerRef.current || !data || data.length === 0) return;

    chartContainerRef.current.innerHTML = '';

    const chart = createChart(chartContainerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: isDark ? '#0F1524' : '#FFFFFF' },
        textColor: isDark ? '#94A3B8' : '#334155',
      },
      grid: {
        vertLines: { color: isDark ? '#1E293B' : '#E2E8F0' },
        horzLines: { color: isDark ? '#1E293B' : '#E2E8F0' },
      },
      crosshair: { mode: 1 },
      localization: {
        timeFormatter: (time) => formatIstTime(time, isIntraday),
      },
      rightPriceScale: {
        borderColor: isDark ? '#1E293B' : '#E2E8F0',
      },
      timeScale: {
        borderColor: isDark ? '#1E293B' : '#E2E8F0',
        timeVisible: isIntraday,
        secondsVisible: false,
        tickMarkFormatter: (time) => formatIstTime(time, isIntraday),
      },
      width: chartContainerRef.current.clientWidth,
      height: 400,
    });

    chartRef.current = chart;

    // Normalize, deduplicate, and sort strictly ascending by Unix epoch seconds
    const dedupMap = new Map();
    for (const d of data) {
      let t = d.time;
      if (typeof t === 'string') {
        const parsed = Math.floor(new Date(t).getTime() / 1000);
        if (!isNaN(parsed)) t = parsed;
      }
      if (typeof t !== 'number' || isNaN(t)) continue;
      dedupMap.set(t, {
        time: t,
        open: Number(d.open),
        high: Number(d.high),
        low: Number(d.low),
        close: Number(d.close),
        volume: d.volume !== null && d.volume !== undefined ? Number(d.volume) : null,
      });
    }

    const formattedData = Array.from(dedupMap.values()).sort((a, b) => a.time - b.time);
    if (formattedData.length === 0) return () => chart.remove();

    lastCandleRef.current = formattedData[formattedData.length - 1];

    // 1. Primary series (Candlestick or Line)
    let primarySeries;
    if (type === 'line') {
      primarySeries = chart.addLineSeries({
        color: '#3B82F6',
        lineWidth: 2,
      });
      primarySeries.setData(formattedData.map((d) => ({ time: d.time, value: d.close })));
    } else {
      primarySeries = chart.addCandlestickSeries({
        upColor: '#10B981',
        downColor: '#EF4444',
        borderDownColor: '#EF4444',
        borderUpColor: '#10B981',
        wickDownColor: '#EF4444',
        wickUpColor: '#10B981',
      });
      primarySeries.setData(formattedData.map(({ time, open, high, low, close }) => ({ time, open, high, low, close })));
    }
    primarySeriesRef.current = primarySeries;

    // 2. Volume Histogram ONLY when instrument has valid volume
    const validVolPresent = hasVolume && formattedData.some((d) => d.volume !== null && d.volume > 0);
    if (validVolPresent) {
      const volumeSeries = chart.addHistogramSeries({
        color: '#26a69a',
        priceFormat: { type: 'volume' },
        priceScaleId: '',
      });
      volumeSeries.priceScale().applyOptions({
        scaleMargins: { top: 0.8, bottom: 0 },
      });
      volumeSeries.setData(
        formattedData.map((d) => ({
          time: d.time,
          value: d.volume || 0,
          color: d.close >= d.open ? 'rgba(16, 185, 129, 0.5)' : 'rgba(239, 68, 68, 0.5)',
        }))
      );
    }

    // 3. Technical Indicator Overlays
    if (indicators) {
      const dates = formattedData.map((d) => d.time);
      const closes = formattedData.map((d) => d.close);

      const addSma = (period, color, title) => {
        if (closes.length < period) return;
        const pts = [];
        for (let i = period - 1; i < closes.length; i++) {
          const sum = closes.slice(i - period + 1, i + 1).reduce((a, b) => a + b, 0);
          pts.push({ time: dates[i], value: sum / period });
        }
        const s = chart.addLineSeries({ color, lineWidth: 1.5, title });
        s.setData(pts);
      };

      addSma(20, '#EAB308', 'SMA 20');
      addSma(50, '#EC4899', 'SMA 50');

      if (closes.length >= 20) {
        const bbUpper = [];
        const bbLower = [];
        for (let i = 19; i < closes.length; i++) {
          const slice = closes.slice(i - 19, i + 1);
          const mean = slice.reduce((a, b) => a + b, 0) / 20;
          const variance = slice.reduce((a, b) => a + Math.pow(b - mean, 2), 0) / 20;
          const stddev = Math.sqrt(variance);
          bbUpper.push({ time: dates[i], value: mean + 2 * stddev });
          bbLower.push({ time: dates[i], value: mean - 2 * stddev });
        }
        chart.addLineSeries({ color: '#EF4444', lineWidth: 1, title: 'BB Upper' }).setData(bbUpper);
        chart.addLineSeries({ color: '#EF4444', lineWidth: 1, title: 'BB Lower' }).setData(bbLower);
      }

      if (validVolPresent) {
        const vwapData = [];
        let cumVol = 0;
        let cumTpVol = 0;
        for (const d of formattedData) {
          const tp = (d.high + d.low + d.close) / 3;
          const v = d.volume || 0;
          if (v > 0) {
            cumVol += v;
            cumTpVol += tp * v;
            vwapData.push({ time: d.time, value: cumTpVol / cumVol });
          }
        }
        if (vwapData.length > 0) {
          chart.addLineSeries({ color: '#38BDF8', lineWidth: 1.5, title: 'VWAP' }).setData(vwapData);
        }
      }
    }

    chart.timeScale().fitContent();

    const handleResize = () => {
      if (chartRef.current && chartContainerRef.current) {
        chartRef.current.applyOptions({ width: chartContainerRef.current.clientWidth });
      }
    };
    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      primarySeriesRef.current = null;
      chart.remove();
    };
  }, [data, isDark, type, indicators, hasVolume, isIntraday]);

  // Apply real-time WebSocket tick onto latest bar
  useEffect(() => {
    if (!liveTick || !primarySeriesRef.current || !lastCandleRef.current) return;
    const price = Number(liveTick.live_price);
    if (!price || isNaN(price)) return;

    const last = lastCandleRef.current;
    const updated = {
      time: last.time,
      open: last.open,
      high: Math.max(last.high, price),
      low: Math.min(last.low, price),
      close: price,
    };
    lastCandleRef.current = updated;

    try {
      if (type === 'line') {
        primarySeriesRef.current.update({ time: updated.time, value: price });
      } else {
        primarySeriesRef.current.update(updated);
      }
    } catch {
      // ignore if chart series was reset
    }
  }, [liveTick, type]);

  if (!data || data.length === 0) {
    return (
      <div className="flex h-[400px] items-center justify-center rounded-xl border border-brand-border/40 bg-brand-bg/40 text-xs text-brand-muted">
        No candle data available for selected timeframe.
      </div>
    );
  }

  return <div ref={chartContainerRef} className="w-full rounded-xl overflow-hidden" />;
};

export default TradingViewChart;
