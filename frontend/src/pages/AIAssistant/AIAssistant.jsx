import React, { useState, useRef, useEffect } from 'react';
import { sendChatMessage } from '../../services/aiAssistantService';
import { FiMessageSquare, FiSend, FiCpu, FiUser } from 'react-icons/fi';

const AIAssistant = () => {
  const [messages, setMessages] = useState([
    {
      sender: 'assistant',
      text: `### Welcome to Quantum AI Assistant!

I am your stock market assistant. I can query real-time quotes, technical indicators, news sentiment, VIX correlations, and predict future price movements.

#### **Try asking me:**
- "Should I buy Reliance?"
- "Analyze INFY"
- "Compare TCS and Infosys"
- "Summarize today's market"
- "Explain RSI"
`
    }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);

  // Scroll to bottom on updates
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const handleSend = async (messageText) => {
    if (!messageText.trim()) return;

    // Add User Message
    const userMsg = { sender: 'user', text: messageText };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const result = await sendChatMessage(messageText);
      const assistantMsg = { sender: 'assistant', text: result.response };
      setMessages(prev => [...prev, assistantMsg]);
    } catch (err) {
      console.error(err);
      const errorMsg = { sender: 'assistant', text: 'Error: Failed to process request with AI engine.' };
      setMessages(prev => [...prev, errorMsg]);
    } finally {
      setLoading(false);
    }
  };

  const handleFormSubmit = (e) => {
    e.preventDefault();
    handleSend(input);
  };

  // Safe custom Markdown formatter to convert headers, lists, tables, and bold tags into styled HTML
  const formatMarkdown = (text) => {
    if (!text) return '';
    let html = text;

    // Headings
    html = html.replace(/^### (.*$)/gim, '<h3 class="text-sm font-bold text-white mt-4 mb-2">$1</h3>');
    html = html.replace(/^#### (.*$)/gim, '<h4 class="text-xs font-bold text-brand-primary mt-3 mb-1.5">$1</h4>');

    // Bold
    html = html.replace(/\*\*(.*?)\*\*/g, '<strong class="text-white font-bold">$1</strong>');
    html = html.replace(/\*(.*?)\*/g, '<em class="text-brand-muted">$1</em>');

    // Lists
    html = html.replace(/^\- (.*$)/gim, '<li class="ml-4 list-disc text-xs text-brand-text mb-1">$1</li>');
    html = html.replace(/^  \- (.*$)/gim, '<li class="ml-8 list-circle text-xs text-brand-muted mb-1">$1</li>');

    // Tables
    const lines = html.split('\n');
    let inTable = false;
    let tableHtml = '';
    
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i].trim();
      if (line.startsWith('|') && line.endsWith('|')) {
        if (!inTable) {
          inTable = true;
          tableHtml += '<div class="overflow-x-auto my-3"><table class="w-full text-left text-xs border border-brand-border bg-brand-bg/50 rounded-lg overflow-hidden">';
        }
        
        const cols = line.split('|').map(c => c.trim()).filter((_, idx, arr) => idx > 0 && idx < arr.length - 1);
        const isHeader = lines[i+1]?.includes('---');
        const isDivider = line.includes('---');
        
        if (isDivider) continue;
        
        tableHtml += '<tr class="border-b border-brand-border/40">';
        cols.forEach(col => {
          if (isHeader) {
            tableHtml += `<th class="px-3 py-2 font-bold text-[10px] text-brand-muted bg-brand-surface/40 uppercase">${col}</th>`;
          } else {
            tableHtml += `<td class="px-3 py-2 text-xs text-brand-text">${col}</td>`;
          }
        });
        tableHtml += '</tr>';
      } else {
        if (inTable) {
          inTable = false;
          tableHtml += '</table></div>';
          lines[i] = tableHtml + lines[i];
          tableHtml = '';
        }
      }
    }
    html = lines.join('\n');

    return <div dangerouslySetInnerHTML={{ __html: html }} className="space-y-1.5" />;
  };

  const quickPrompts = [
    "Should I buy Reliance?",
    "Analyze INFY",
    "Compare TCS and Infosys",
    "Summarize today's market",
    "Explain RSI"
  ];

  return (
    <div className="flex flex-col h-[calc(100vh-10rem)] border border-brand-border bg-brand-surface rounded-xl overflow-hidden">
      {/* Header Banner */}
      <div className="flex items-center gap-2.5 px-6 py-4 bg-brand-bg/40 border-b border-brand-border">
        <FiCpu className="text-brand-primary text-xl" />
        <div>
          <h3 className="text-sm font-bold text-white leading-none">Robo-Advisor Assistant</h3>
          <span className="text-[10px] text-brand-success font-semibold flex items-center gap-1 mt-1">
            <span className="h-1.5 w-1.5 rounded-full bg-brand-success animate-pulse"></span>
            System Online: Python ML & Sentiment Models Connected
          </span>
        </div>
      </div>

      {/* Message Feed */}
      <div className="flex-1 overflow-y-auto p-6 space-y-4">
        {messages.map((msg, idx) => (
          <div 
            key={idx} 
            className={`flex items-start gap-3 max-w-[80%] ${msg.sender === 'user' ? 'ml-auto flex-row-reverse' : 'mr-auto'}`}
          >
            {/* Avatar */}
            <div className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-sm font-bold border ${
              msg.sender === 'user' 
                ? 'bg-brand-active border-brand-border text-brand-primary' 
                : 'bg-brand-primary/10 border-brand-primary/30 text-brand-primary'
            }`}>
              {msg.sender === 'user' ? <FiUser /> : <FiCpu />}
            </div>
            
            {/* Balloon */}
            <div className={`rounded-xl px-4 py-3 text-xs leading-relaxed shadow ${
              msg.sender === 'user' 
                ? 'bg-brand-primary text-white font-medium rounded-tr-none' 
                : 'bg-brand-bg/70 border border-brand-border rounded-tl-none text-brand-text'
            }`}>
              {msg.sender === 'user' ? msg.text : formatMarkdown(msg.text)}
            </div>
          </div>
        ))}
        {loading && (
          <div className="flex items-start gap-3 mr-auto max-w-[80%]">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-primary/10 border border-brand-primary/30 text-brand-primary">
              <FiCpu />
            </div>
            <div className="rounded-xl px-4 py-3 bg-brand-bg/70 border border-brand-border rounded-tl-none text-brand-muted text-xs flex items-center gap-1.5">
              <span className="h-1.5 w-1.5 bg-brand-muted rounded-full animate-bounce"></span>
              <span className="h-1.5 w-1.5 bg-brand-muted rounded-full animate-bounce [animation-delay:0.2s]"></span>
              <span className="h-1.5 w-1.5 bg-brand-muted rounded-full animate-bounce [animation-delay:0.4s]"></span>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Quick helper list */}
      <div className="px-6 py-2.5 bg-brand-bg/25 border-t border-brand-border/40 flex flex-wrap gap-2">
        {quickPrompts.map((p) => (
          <button
            key={p}
            disabled={loading}
            onClick={() => handleSend(p)}
            className="text-[10px] font-semibold text-brand-muted bg-brand-surface border border-brand-border hover:bg-brand-active hover:text-brand-text px-2.5 py-1 rounded transition-colors"
          >
            {p}
          </button>
        ))}
      </div>

      {/* Input Form */}
      <div className="p-4 bg-brand-bg/40 border-t border-brand-border">
        <form onSubmit={handleFormSubmit} className="flex gap-2">
          <input
            type="text"
            disabled={loading}
            placeholder="Ask about specific stock signals, explain indicators, or check market volatility..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            className="flex-1 rounded-lg border border-brand-border bg-brand-bg px-4 py-2.5 text-xs text-brand-text outline-none focus:border-brand-primary transition-colors disabled:opacity-50"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="flex h-10 w-10 items-center justify-center rounded-lg bg-brand-primary text-white hover:bg-brand-primary/95 transition-colors disabled:opacity-50"
          >
            <FiSend />
          </button>
        </form>
      </div>
    </div>
  );
};

export default AIAssistant;
