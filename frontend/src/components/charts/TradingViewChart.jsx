import React, { useEffect, useRef } from 'react';
import { createChart, ColorType } from 'lightweight-charts';
import { useTheme } from '../../context/ThemeContext';

const TradingViewChart = ({ data, indicators, type = 'candlestick' }) => {
  const chartContainerRef = useRef(null);
  const chartRef = useRef(null);
  const { isDark } = useTheme();

  useEffect(() => {
    if (!chartContainerRef.current || !data || data.length === 0) return;

    // Reset container contents
    chartContainerRef.current.innerHTML = '';

    // Create base chart object
    const chart = createChart(chartContainerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: isDark ? '#0F1524' : '#FFFFFF' },
        textColor: isDark ? '#94A3B8' : '#334155',
      },
      grid: {
        vertLines: { color: isDark ? '#1E293B' : '#E2E8F0' },
        horzLines: { color: isDark ? '#1E293B' : '#E2E8F0' },
      },
      crosshair: {
        mode: 1, // Magnet mode
      },
      rightPriceScale: {
        borderColor: isDark ? '#1E293B' : '#E2E8F0',
      },
      timeScale: {
        borderColor: isDark ? '#1E293B' : '#E2E8F0',
      },
      width: chartContainerRef.current.clientWidth,
      height: 400,
    });

    chartRef.current = chart;

    // Sort data chronologically
    const sortedData = [...data].sort((a, b) => {
      const timeA = typeof a.time === 'string' ? new Date(a.time).getTime() : a.time;
      const timeB = typeof b.time === 'string' ? new Date(b.time).getTime() : b.time;
      return timeA - timeB;
    });

    // Format times: convert intraday datetime strings to Unix timestamps in seconds
    const formattedData = sortedData.map(d => {
      let formattedTime = d.time;
      if (typeof d.time === 'string') {
        if (d.time.includes(' ') || d.time.includes(':') || d.time.includes('T')) {
          const parsed = Math.floor(new Date(d.time).getTime() / 1000);
          if (!isNaN(parsed)) {
            formattedTime = parsed;
          }
        }
      }
      return { ...d, time: formattedTime };
    });

    // 1. Render primary series (candlestick or line/area)
    let primarySeries;
    if (type === 'line') {
      primarySeries = chart.addLineSeries({
        color: '#3B82F6',
        lineWidth: 2,
      });
      primarySeries.setData(formattedData.map(d => ({ time: d.time, value: d.close })));
    } else {
      primarySeries = chart.addCandlestickSeries({
        upColor: '#10B981',
        downColor: '#EF4444',
        borderDownColor: '#EF4444',
        borderUpColor: '#10B981',
        wickDownColor: '#EF4444',
        wickUpColor: '#10B981',
      });
      primarySeries.setData(formattedData);
    }

    // 2. Volume Series overlay (at bottom 20% of scale)
    const volumeSeries = chart.addHistogramSeries({
      color: '#26a69a',
      priceFormat: { type: 'volume' },
      priceScaleId: '', // Overlay at bottom
    });
    volumeSeries.priceScale().applyOptions({
      scaleMargins: {
        top: 0.8,
        bottom: 0,
      },
    });
    volumeSeries.setData(formattedData.map(d => ({
      time: d.time,
      value: d.volume || 0,
      color: (d.close >= d.open) ? '#10B981' : '#EF4444'
    })));

    // 3. Render Technical Indicator overlays if requested
    if (indicators) {
      const dates = formattedData.map(d => d.time);
      const closes = formattedData.map(d => d.close);
      
      // Calculate 20-period SMA line dynamically
      const smaPeriod = 20;
      if (closes.length >= smaPeriod) {
        const smaData = [];
        for (let i = 0; i < closes.length; i++) {
          if (i < smaPeriod - 1) continue;
          const sum = closes.slice(i - smaPeriod + 1, i + 1).reduce((a, b) => a + b, 0);
          smaData.push({ time: dates[i], value: sum / smaPeriod });
        }
        const smaSeries = chart.addLineSeries({
          color: '#EAB308',
          lineWidth: 1.5,
          title: 'SMA 20',
        });
        smaSeries.setData(smaData);
      }
      
      // Calculate 50-period SMA line dynamically
      const smaPeriod50 = 50;
      if (closes.length >= smaPeriod50) {
        const smaData50 = [];
        for (let i = 0; i < closes.length; i++) {
          if (i < smaPeriod50 - 1) continue;
          const sum = closes.slice(i - smaPeriod50 + 1, i + 1).reduce((a, b) => a + b, 0);
          smaData50.push({ time: dates[i], value: sum / smaPeriod50 });
        }
        const smaSeries50 = chart.addLineSeries({
          color: '#EC4899',
          lineWidth: 1.5,
          title: 'SMA 50',
        });
        smaSeries50.setData(smaData50);
      }

      // Calculate Bollinger Bands overlay
      if (closes.length >= 20) {
        const bbUpperData = [];
        const bbLowerData = [];
        for (let i = 0; i < closes.length; i++) {
          if (i < 19) continue;
          const slice = closes.slice(i - 19, i + 1);
          const mean = slice.reduce((a, b) => a + b, 0) / 20;
          const variance = slice.reduce((a, b) => a + Math.pow(b - mean, 2), 0) / 20;
          const stddev = Math.sqrt(variance);
          
          bbUpperData.push({ time: dates[i], value: mean + 2 * stddev });
          bbLowerData.push({ time: dates[i], value: mean - 2 * stddev });
        }
        
        const bbuSeries = chart.addLineSeries({ color: '#EF4444', lineWidth: 1, title: 'BB Upper' });
        const bblSeries = chart.addLineSeries({ color: '#EF4444', lineWidth: 1, title: 'BB Lower' });
        
        bbuSeries.setData(bbUpperData);
        bblSeries.setData(bbLowerData);
      }

      // Calculate VWAP overlay
      const vwapData = [];
      let cumVolume = 0;
      let cumTypicalVolume = 0;
      for (let i = 0; i < formattedData.length; i++) {
        const d = formattedData[i];
        const typicalPrice = ((d.high || d.close) + (d.low || d.close) + d.close) / 3;
        const vol = d.volume || 1;
        cumVolume += vol;
        cumTypicalVolume += typicalPrice * vol;
        vwapData.push({ time: d.time, value: cumTypicalVolume / cumVolume });
      }
      const vwapSeries = chart.addLineSeries({ color: '#38BDF8', lineWidth: 1.5, title: 'VWAP' });
      vwapSeries.setData(vwapData);
    }

    // Fit content to screen
    chart.timeScale().fitContent();

    // Responsiveness handler
    const handleResize = () => {
      if (chartRef.current && chartContainerRef.current) {
        chartRef.current.applyOptions({
          width: chartContainerRef.current.clientWidth,
        });
      }
    };
    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      chart.remove();
    };
  }, [data, isDark, type, indicators]);

  return <div ref={chartContainerRef} className="w-full rounded-xl overflow-hidden" />;
};

export default TradingViewChart;
