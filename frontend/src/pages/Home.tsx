import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';

interface Intent {
  [key: string]: string | number | boolean | null;
}

export const Home = () => {
  const navigate = useNavigate();
  const [query, setQuery] = useState('');
  const [intent, setIntent] = useState<Intent | null>(null);
  const [loading, setLoading] = useState(false);

  const extractIntent = async () => {
    if (!query.trim()) return;
    setLoading(true);
    try {
      const res = await fetch('/api/v1/ai/extract-intent', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query })
      });
      const data = await res.json();
      const extracted = data.intent ?? {};
      setIntent(extracted);
      // Navigate to commerce, persisting the extracted intent so the
      // Commerce page uses it instead of resetting to defaults.
      navigate('/commerce?q=' + encodeURIComponent(query), {
        state: { query, intent: extracted },
      });
    } catch (err) {
      console.error('Intent extraction failed:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="py-20 max-w-2xl mx-auto">
      <h2 className="text-2xl font-bold mb-10">PayFlow Intelligence</h2>
      <div className="mb-6">
        <div className="bg-[#131D2D] rounded-full p-3 mb-4 relative">
          <input
            type="text"
            placeholder="Type your intent (e.g., wireless headphones under ₹5,000 for gaming)"
            value={query}
            onChange={e => setQuery(e.target.value)}
            className="w-full bg-[#101827] border border-[rgba(255,255,255,0.08)] rounded-xl px-4 py-2.5 text-sm text-slate-200 outline-none focus:border-purple-500/60 placeholder-slate-500"
          />
          <button
            type="button"
            onClick={extractIntent}
            className="absolute right-3 top-1/2 -translate-y-1/2 bg-purple-600 text-white rounded-lg px-4 py-1 text-sm font-medium hover:opacity-90 transition-opacity"
          >
            Ask PayFlow
          </button>
        </div>
        <button onClick={extractIntent} className="w-full py-2.5 bg-purple-600 text-white rounded-xl text-sm font-medium hover:bg-purple-500 transition-all focus:outline-none focus:ring-2 focus:ring-purple-500/60 disabled:opacity-50">
          Search Products
        </button>
      </div>

      {loading && <p className="text-purple-400 text-sm mb-4">Searching...</p>}

      {intent && (
        <div className="mt-8 p-4 bg-[#0F151C] rounded-xl border border-[rgba(255,255,255,0.08)]">
          <h3 className="text-lg font-semibold mb-3">Extracted Intent</h3>
          <div className="space-y-2 text-sm">
            {Object.entries(intent).map(([key, value]) => (
              <div key={key} className="flex items-center gap-2">
                <span className="font-medium text-slate-300">{key}: </span>
                <span className="text-white">{String(value)}</span>
              </div>
            ))}
          </div>
          <p className="mt-3 text-sm text-purple-400">
            Showing results for{' '}
            <span className="font-medium text-white">{query}</span>
          </p>
        </div>
      )}

      {!intent && (
        <p className="mt-12 text-slate-500 text-center">
          Start by typing a natural language intent
        </p>
      )}
    </div>
  );
};