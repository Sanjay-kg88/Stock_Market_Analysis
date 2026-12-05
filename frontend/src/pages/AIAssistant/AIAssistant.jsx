import React, { useState, useRef, useEffect, useCallback } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { sendChatMessage } from '../../services/aiAssistantService';
import api from '../../utils/api';
import { FiMessageSquare, FiSend, FiCpu, FiUser, FiAlertCircle, FiCheckCircle, FiAlertTriangle } from 'react-icons/fi';

/* ------------------------------------------------------------------ */
/* Status badge                                                          */
/* ------------------------------------------------------------------ */
const StatusBadge = ({ status }) => {
  const cfg = {
    online:   { color: 'text-brand-success',  dot: 'bg-brand-success',  label: 'All Systems Online' },
    degraded: { color: 'text-brand-warning',  dot: 'bg-brand-warning',  label: 'Partial Service (Degraded)' },
    offline:  { color: 'text-brand-danger',   dot: 'bg-brand-danger',   label: 'Service Offline' },
    checking: { color: 'text-brand-muted',    dot: 'bg-brand-muted',    label: 'Checking status…' },
  };
  const c = cfg[status] || cfg.checking;
  return (
    <span className={`text-[10px] font-semibold flex items-center gap-1 mt-1 ${c.color}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${c.dot} ${status === 'online' ? 'animate-pulse' : ''}`} />
      {c.label}
    </span>
  );
};

/* ------------------------------------------------------------------ */
/* Markdown renderer with VOLATIQ styles                                */
/* ------------------------------------------------------------------ */
const mdComponents = {
  h1: ({ node, ...props }) => <h1 className="text-base font-extrabold text-white mt-4 mb-2" {...props} />,
  h2: ({ node, ...props }) => <h2 className="text-sm font-bold text-white mt-3 mb-1.5" {...props} />,
  h3: ({ node, ...props }) => <h3 className="text-sm font-bold text-white mt-3 mb-1.5" {...props} />,
  h4: ({ node, ...props }) => <h4 className="text-xs font-bold text-brand-primary mt-2 mb-1" {...props} />,
  p:  ({ node, ...props }) => <p  className="text-xs text-brand-text leading-relaxed mb-1.5" {...props} />,
  strong: ({ node, ...props }) => <strong className="text-white font-bold" {...props} />,
  em:     ({ node, ...props }) => <em className="text-brand-muted italic" {...props} />,
  code: ({ node, inline, ...props }) =>
    inline
      ? <code className="bg-brand-bg/60 text-brand-primary px-1 py-0.5 rounded text-[11px] font-mono" {...props} />
      : <pre className="bg-brand-bg/60 text-brand-primary p-3 rounded-lg text-[11px] font-mono overflow-x-auto my-2"><code {...props} /></pre>,
  ul: ({ node, ...props }) => <ul className="list-disc ml-5 space-y-1 my-1.5 text-xs text-brand-text" {...props} />,
  ol: ({ node, ...props }) => <ol className="list-decimal ml-5 space-y-1 my-1.5 text-xs text-brand-text" {...props} />,
  li: ({ node, ...props }) => <li className="leading-relaxed" {...props} />,
  blockquote: ({ node, ...props }) => (
    <blockquote className="border-l-4 border-brand-primary/60 pl-3 my-2 text-xs text-brand-muted italic" {...props} />
  ),
  hr: () => <hr className="border-brand-border/40 my-3" />,
  table: ({ node, ...props }) => (
    <div className="overflow-x-auto my-3">
      <table className="w-full text-left text-xs border border-brand-border bg-brand-bg/50 rounded-lg overflow-hidden" {...props} />
    </div>
  ),
  thead: ({ node, ...props }) => <thead className="bg-brand-surface/60" {...props} />,
  th:    ({ node, ...props }) => <th className="px-3 py-2 font-bold text-[10px] text-brand-muted uppercase border-b border-brand-border/40" {...props} />,
  td:    ({ node, ...props }) => <td className="px-3 py-2 text-xs text-brand-text border-b border-brand-border/20" {...props} />,
  tr:    ({ node, ...props }) => <tr className="hover:bg-brand-active/10 transition-colors" {...props} />,
};

/* ------------------------------------------------------------------ */
/* Quick-prompt buttons                                                  */
/* ------------------------------------------------------------------ */
const QUICK_PROMPTS = [
  'Should I buy Reliance?',
  'Analyze INFY',
  'Compare TCS and Infosys',
  'Summarize today\'s market',
  'Explain RSI',
  'Analyze NIFTY 50',
  'Today\'s volatility',
  'What is India VIX?',
  'Show top performing stocks',
  'Analyze my portfolio',
];

/* ------------------------------------------------------------------ */
/* Welcome message                                                       */
/* ------------------------------------------------------------------ */
const WELCOME_TEXT = `### Welcome to VOLATIQ AI Analyst!

I am your intelligent stock robo-advisor for Indian markets (NSE/BSE). I can query real-time quotes, analyze technical indicators, run ML predictions, check news sentiment, and explain India VIX correlations.

#### Try asking me:
- *"Should I buy Reliance?"*
- *"Analyze INFY"*
- *"Compare TCS and Infosys"*
- *"Summarize today's market"*
- *"Explain RSI"*
`;

/* ------------------------------------------------------------------ */
/* Main Component                                                        */
/* ------------------------------------------------------------------ */
const AIAssistant = () => {
  const [messages, setMessages] = useState([
    { sender: 'assistant', text: WELCOME_TEXT }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [systemStatus, setSystemStatus] = useState('checking');
  const messagesEndRef = useRef(null);

  /* Scroll to bottom on new message */
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  /* Poll health endpoint on mount (once) */
  useEffect(() => {
    let mounted = true;
    const checkHealth = async () => {
      try {
        const res = await api.get('/ai-assistant/health');
        if (!mounted) return;
        const s = res.data?.status;
        setSystemStatus(s === 'online' ? 'online' : s === 'degraded' ? 'degraded' : 'offline');
      } catch {
        if (mounted) setSystemStatus('offline');
      }
    };
    checkHealth();
    // Re-check every 60 seconds
    const timer = setInterval(checkHealth, 60000);
    return () => { mounted = false; clearInterval(timer); };
  }, []);

  /* Send message */
  const handleSend = useCallback(async (messageText) => {
    const text = messageText.trim();
    if (!text || loading) return;

    setMessages(prev => [...prev, { sender: 'user', text }]);
    setInput('');
    setLoading(true);

    try {
      const result = await sendChatMessage(text);
      const responseText = result?.response || result?.error || 'No response received.';
      setMessages(prev => [...prev, { sender: 'assistant', text: responseText }]);
    } catch (err) {
      const errDetail = err?.response?.data?.error
        || err?.response?.data?.response
        || err?.message
        || 'Unknown error';

      let userMessage = `### ⚠️ Request Failed\n\n`;
      if (err?.response?.status === 503 || errDetail.toLowerCase().includes('offline')) {
        userMessage += `The backend service is currently **offline** or unreachable.\n\nPlease ensure the Python Flask server is running on port 5000.`;
      } else if (err?.response?.status === 500) {
        userMessage += `The AI engine encountered an internal error:\n\n\`${errDetail.slice(0, 200)}\`\n\nTry a simpler query or select a different stock symbol.`;
      } else if (err?.response?.status === 429) {
        userMessage += `**Rate limit reached.** The market data provider is temporarily throttled. Please wait a moment and try again.`;
      } else {
        userMessage += `Could not complete your request. Details:\n\n\`${errDetail.slice(0, 200)}\``;
      }

      setMessages(prev => [...prev, { sender: 'assistant', text: userMessage }]);
    } finally {
      setLoading(false);
    }
  }, [loading]);

  const handleFormSubmit = (e) => {
    e.preventDefault();
    handleSend(input);
  };

  return (
    <div className="flex flex-col h-[calc(100vh-10rem)] border border-brand-border bg-brand-surface rounded-xl overflow-hidden">

      {/* Header */}
      <div className="flex items-center gap-2.5 px-6 py-4 bg-brand-bg/40 border-b border-brand-border">
        <FiCpu className="text-brand-primary text-xl shrink-0" />
        <div className="flex-1 min-w-0">
          <h3 className="text-sm font-bold text-white leading-none">VOLATIQ AI Analyst</h3>
          <StatusBadge status={systemStatus} />
        </div>
        <div className="text-[10px] text-brand-muted text-right hidden sm:block">
          <span className="font-semibold text-brand-text">Indian Markets</span><br />
          NSE / BSE / India VIX
        </div>
      </div>

      {/* Message feed */}
      <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-4">
        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`flex items-start gap-3 ${msg.sender === 'user'
              ? 'ml-auto flex-row-reverse max-w-[85%] sm:max-w-[75%]'
              : 'mr-auto max-w-[90%] sm:max-w-[80%]'}`}
          >
            {/* Avatar */}
            <div className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-sm font-bold border ${
              msg.sender === 'user'
                ? 'bg-brand-active border-brand-border text-brand-primary'
                : 'bg-brand-primary/10 border-brand-primary/30 text-brand-primary'
            }`}>
              {msg.sender === 'user' ? <FiUser /> : <FiCpu />}
            </div>

            {/* Bubble */}
            <div className={`rounded-xl px-4 py-3 shadow leading-relaxed ${
              msg.sender === 'user'
                ? 'bg-brand-primary text-white text-xs font-medium rounded-tr-none'
                : 'bg-brand-bg/70 border border-brand-border rounded-tl-none'
            }`}>
              {msg.sender === 'user'
                ? <span className="text-xs">{msg.text}</span>
                : (
                  <div className="prose-volatiq text-xs">
                    <ReactMarkdown
                      remarkPlugins={[remarkGfm]}
                      components={mdComponents}
                    >
                      {msg.text}
                    </ReactMarkdown>
                  </div>
                )
              }
            </div>
          </div>
        ))}

        {/* Typing indicator */}
        {loading && (
          <div className="flex items-start gap-3 mr-auto max-w-[80%]">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-primary/10 border border-brand-primary/30 text-brand-primary">
              <FiCpu />
            </div>
            <div className="rounded-xl px-4 py-3 bg-brand-bg/70 border border-brand-border rounded-tl-none flex items-center gap-1.5">
              <span className="h-1.5 w-1.5 bg-brand-muted rounded-full animate-bounce" />
              <span className="h-1.5 w-1.5 bg-brand-muted rounded-full animate-bounce [animation-delay:0.2s]" />
              <span className="h-1.5 w-1.5 bg-brand-muted rounded-full animate-bounce [animation-delay:0.4s]" />
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Quick prompts */}
      <div className="px-4 sm:px-6 py-2.5 bg-brand-bg/25 border-t border-brand-border/40 flex flex-wrap gap-2">
        {QUICK_PROMPTS.map((p) => (
          <button
            key={p}
            disabled={loading}
            onClick={() => handleSend(p)}
            className="text-[10px] font-semibold text-brand-muted bg-brand-surface border border-brand-border
              hover:bg-brand-active hover:text-brand-text px-2.5 py-1 rounded transition-colors disabled:opacity-40"
          >
            {p}
          </button>
        ))}
      </div>

      {/* Input */}
      <div className="p-4 bg-brand-bg/40 border-t border-brand-border">
        <form onSubmit={handleFormSubmit} className="flex gap-2">
          <input
            type="text"
            disabled={loading}
            placeholder="Ask about stocks, indicators, India VIX, your portfolio…"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            className="flex-1 rounded-lg border border-brand-border bg-brand-bg px-4 py-2.5 text-xs
              text-brand-text outline-none focus:border-brand-primary transition-colors disabled:opacity-50"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="flex h-10 w-10 items-center justify-center rounded-lg bg-brand-primary text-white
              hover:bg-brand-primary/90 transition-colors disabled:opacity-40"
          >
            <FiSend />
          </button>
        </form>
        {systemStatus === 'offline' && (
          <p className="text-[10px] text-brand-danger mt-1.5 flex items-center gap-1">
            <FiAlertCircle className="shrink-0" />
            Backend offline — start the Flask server on port 5000.
          </p>
        )}
      </div>
    </div>
  );
};

export default AIAssistant;
