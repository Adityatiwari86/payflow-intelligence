import React, { useState, useEffect, useMemo } from 'react';
import { useSearchParams, useNavigate, useLocation } from 'react-router-dom';

interface Intent {
  [key: string]: string | number | boolean | null;
}

interface Product {
  id: string;
  name: string;
  price: number;
  rating: number;
  category: string;
  wireless: boolean;
  gaming: number;
  mic: number;
  battery: number;
  image: string;
}

const PRODUCTS: Product[] = [
  {
    id: 'prod-001',
    name: 'Wireless Gaming Headphones',
    price: 4800,
    rating: 4.5,
    category: 'headphones',
    wireless: true,
    gaming: 5,
    mic: 5,
    battery: 4,
    image: '🎧',
  },
  {
    id: 'prod-004',
    name: 'Sports Headphones',
    price: 2500,
    rating: 4.3,
    category: 'headphones',
    wireless: false,
    gaming: 3,
    mic: 4,
    battery: 5,
    image: '🎧',
  },
  {
    id: 'prod-002',
    name: 'Bluetooth Headset',
    price: 3500,
    rating: 4.2,
    category: 'headphones',
    wireless: true,
    gaming: 4,
    mic: 4,
    battery: 4,
    image: '🎧',
  },
  {
    id: 'prod-005',
    name: 'Noise Canceling Headphones',
    price: 8500,
    rating: 4.6,
    category: 'headphones',
    wireless: true,
    gaming: 4,
    mic: 5,
    battery: 5,
    image: '🎧',
  },
];

const FIELD_LABELS: Record<string, string> = {
  category: 'Category',
  budget: 'Budget',
  gaming: 'Gaming',
  office_calls: 'Office Calls',
  microphone: 'Microphone',
  wireless: 'Wireless',
  battery: 'Battery',
  brand_preference: 'Brand',
};

const FIELD_ORDER = [
  'category',
  'budget',
  'gaming',
  'office_calls',
  'microphone',
  'wireless',
  'battery',
  'brand_preference',
];

const HIGHLIGHT: Record<string, string> = {
  budget: 'purple',
  wireless: 'green',
  gaming: 'orange',
  office_calls: 'blue',
};

function formatValue(key: string, value: string | number | boolean | null): string {
  if (value === null || value === undefined || value === '') return '';
  if (key === 'budget') return `₹${Number(value).toLocaleString('en-IN')}`;
  if (key === 'wireless') return value === 'yes' ? 'Yes' : String(value);
  if (key === 'brand_preference') return String(value);
  return String(value);
}

// Score a product against the extracted intent. Only fields the user
// actually mentioned influence the score, so recommendations react to the
// real query rather than static data.
function scoreProduct(p: Product, intent: Intent | null): number {
  if (!intent) return Math.round(p.rating * 10);
  let score = 50;
  if (intent.category) {
    score += p.category === intent.category ? 30 : -40;
  }
  if (intent.budget) {
    score += p.price <= Number(intent.budget) ? 15 : -30;
  }
  if (intent.wireless === 'yes') score += p.wireless ? 15 : -10;
  if (intent.gaming === 'high' && p.gaming >= 4) score += 15;
  if (intent.microphone === 'high' && p.mic >= 4) score += 10;
  if (intent.office_calls === 'high' && p.mic >= 4) score += 10;
  if (intent.battery === 'very_high' && p.battery >= 4) score += 10;
  return Math.max(5, Math.min(99, Math.round(score)));
}

export const CommercePage = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const location = useLocation();
  const state = (location.state as { query?: string; intent?: Intent } | null) || null;

  const [query, setQuery] = useState(state?.query || searchParams.get('q') || '');
  const [intent, setIntent] = useState<Intent | null>(state?.intent || null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [cartStatus, setCartStatus] = useState<Record<string, string>>({});

  const addToCart = async (product: Product) => {
    setCartStatus(s => ({ ...s, [product.id]: 'Adding…' }));
    try {
      // Get (or auto-create) the customer's active cart, then add the product
      const cartRes = await fetch('/api/v1/cart/cust-001');
      const cart = await cartRes.json();
      await fetch(`/api/v1/cart/${cart.cart_id}/items?product_id=${product.id}&quantity=1`, {
        method: 'POST',
      });
      setCartStatus(s => ({ ...s, [product.id]: 'Added ✓' }));
      setTimeout(() => navigate('/cart'), 600);
    } catch (err) {
      console.error('Add to cart failed:', err);
      setCartStatus(s => ({ ...s, [product.id]: 'Failed ✗' }));
    }
  };

  const extractIntent = async (q: string) => {
    if (!q.trim()) return;
    setLoading(true);
    setError(null);
    console.log('USER QUERY:', q);
    try {
      const res = await fetch('/api/v1/ai/extract-intent', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: q }),
      });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const data = await res.json();
      console.log('INTENT API RESPONSE:', data);
      const extracted: Intent = data.intent ?? {};
      console.log('FINAL INTENT STATE:', extracted);
      // Source of truth is the backend response — no fallback to fake data.
      setIntent(extracted);
    } catch (err) {
      console.error('Intent extraction failed:', err);
      setError('Could not extract intent from your query. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    // Prefer the intent passed from Home via navigation state.
    if (state?.intent) {
      setIntent(state.intent);
      if (state.query) setQuery(state.query);
      return;
    }
    // Fallback: extract from the query param (e.g. on refresh / direct open).
    const q = searchParams.get('q');
    if (q) {
      setQuery(q);
      extractIntent(q);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleSearch = () => {
    if (query.trim()) extractIntent(query);
  };

  const ranked = useMemo(() => {
    const withScore = PRODUCTS.map(p => ({ ...p, match: scoreProduct(p, intent) }));
    withScore.sort((a, b) => b.match - a.match);
    return withScore;
  }, [intent]);

  // When the intent specifies a category, only show products that match it.
  const categoryHasMatches = intent?.category
    ? PRODUCTS.some(p => p.category === intent!.category)
    : true;

  return (
    <div className="py-8 px-6 max-w-6xl mx-auto">
      <h2 className="text-2xl font-bold mb-6">Commerce</h2>

      {/* AI Search Interface - spec §29 */}
      <div className="bg-[#0F151C] rounded-xl border border-[rgba(255,255,255,0.08)] p-6 mb-6">
        <div className="flex items-center gap-2 mb-3">
          <span className="w-6 h-6 rounded-lg bg-purple-600/30 flex items-center justify-center text-purple-300 text-xs">✦</span>
          <h3 className="text-lg font-semibold">What are you looking for?</h3>
        </div>
        <p className="text-slate-400 text-sm mb-4 italic">
          "{query}"
        </p>
        <div className="flex gap-2">
          <input
            type="text"
            value={query}
            onChange={e => setQuery(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && handleSearch()}
            placeholder="I need wireless headphones under ₹5,000 for gaming and office calls."
            className="flex-1 bg-[#131D2D] border border-[rgba(255,255,255,0.08)] rounded-xl px-4 py-2.5 text-sm text-slate-200 outline-none focus:border-purple-500/60 placeholder-slate-500"
          />
          <button
            onClick={handleSearch}
            disabled={loading}
            className="bg-purple-600 text-white rounded-xl px-6 py-2.5 text-sm font-medium hover:bg-purple-500 transition-all disabled:opacity-50"
          >
            {loading ? 'Searching...' : 'Ask PayFlow'}
          </button>
        </div>
        {error && (
          <div className="mt-4 flex items-center justify-between gap-3 bg-red-500/10 border border-red-500/30 rounded-xl px-4 py-3">
            <span className="text-sm text-red-300">{error}</span>
            <button
              onClick={handleSearch}
              className="px-3 py-1.5 text-xs font-medium bg-red-500/20 text-red-200 rounded-lg hover:bg-red-500/30 transition-colors"
            >
              Retry
            </button>
          </div>
        )}
      </div>

      {/* Current Intent Panel - spec §29 (only fields the backend returns) */}
      {intent && (
        <div className="bg-[#0F151C] rounded-xl border border-[rgba(255,255,255,0.08)] p-6 mb-6">
          <h3 className="text-lg font-semibold mb-4">Current Intent</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {FIELD_ORDER.filter(
              k => intent[k] !== undefined && intent[k] !== null && intent[k] !== ''
            ).map(k => (
              <IntentTag
                key={k}
                label={FIELD_LABELS[k]}
                value={formatValue(k, intent[k])}
                highlight={HIGHLIGHT[k]}
              />
            ))}
          </div>
        </div>
      )}

      {/* Product Recommendations - spec §30 (ranked by extracted intent) */}
      <h3 className="text-lg font-semibold mb-4">Recommended for you</h3>
      {!categoryHasMatches ? (
        <div className="bg-[#0F151C] rounded-xl border border-[rgba(255,255,255,0.08)] p-6 text-slate-400 text-sm">
          No products in the catalog match the category{' '}
          <span className="text-purple-300 font-medium">{String(intent?.category)}</span>.
          Try a headphones, speakers, keyboards, mice, monitors or laptops query.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {ranked.map((product) => (
            <div
              key={product.id}
              className="bg-[#0F151C] rounded-xl border border-[rgba(255,255,255,0.08)] p-5 hover:bg-[#131D2D] transition-all hover:shadow-lg hover:shadow-purple-500/10"
            >
              <div className="w-full h-32 rounded-lg bg-[#131D2D] flex items-center justify-center text-5xl mb-4">
                {product.image}
              </div>
              <h4 className="font-semibold text-white mb-1">{product.name}</h4>
              <p className="text-lg font-bold text-purple-400 mb-2">₹{product.price.toLocaleString('en-IN')}</p>
              <div className="flex items-center gap-2 mb-3">
                <span className="text-yellow-400 text-sm">★</span>
                <span className="text-sm text-slate-300">{product.rating}</span>
                <span className="ml-auto text-xs px-2 py-0.5 rounded-full bg-green-500/20 text-green-400">
                  {product.match}% Match
                </span>
              </div>
              <div className="space-y-1 mb-4 text-xs">
                <RatingRow label="Gaming" value={product.gaming} />
                <RatingRow label="Mic" value={product.mic} />
                <RatingRow label="Battery" value={product.battery} />
              </div>
              <div className="grid grid-cols-2 gap-2">
                <button className="px-3 py-2 text-xs font-medium bg-[#131D2D] text-white rounded-lg hover:bg-[#1a2533] transition-colors">
                  Compare
                </button>
                <button
                  onClick={() => addToCart(product)}
                  disabled={cartStatus[product.id] === 'Adding…'}
                  className="px-3 py-2 text-xs font-medium bg-purple-600 text-white rounded-lg hover:bg-purple-500 transition-colors disabled:opacity-60"
                >
                  {cartStatus[product.id] ?? 'Add to Cart'}
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Dynamic Intent Interaction - spec §31 */}
      <div className="bg-[#0F151C] rounded-xl border border-[rgba(255,255,255,0.08)] p-6 mt-6">
        <h3 className="text-lg font-semibold mb-3">Try Dynamic Intent Update</h3>
        <p className="text-slate-400 text-sm mb-4">
          Tell PayFlow to update your preferences:
        </p>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => extractIntent('wireless headphones under 5000 for gaming, battery is more important')}
            className="px-4 py-2 text-sm bg-purple-600/20 text-purple-300 border border-purple-500/30 rounded-lg hover:bg-purple-600/30 transition-colors"
          >
            "Battery is more important"
          </button>
          <button
            onClick={() => extractIntent('office headphones under 3000 with a good microphone')}
            className="px-4 py-2 text-sm bg-purple-600/20 text-purple-300 border border-purple-500/30 rounded-lg hover:bg-purple-600/30 transition-colors"
          >
            "Office + microphone"
          </button>
        </div>
      </div>
    </div>
  );
};

const IntentTag: React.FC<{ label: string; value: string; highlight?: string }> = ({ label, value, highlight }) => {
  const colorClass = highlight === 'purple' ? 'text-purple-400'
    : highlight === 'green' ? 'text-green-400'
    : highlight === 'blue' ? 'text-blue-400'
    : highlight === 'orange' ? 'text-orange-400'
    : 'text-slate-300';

  return (
    <div className="bg-[#131D2D] rounded-lg p-3">
      <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">{label}</p>
      <p className={`text-sm font-semibold ${colorClass}`}>{value}</p>
    </div>
  );
};

const RatingRow: React.FC<{ label: string; value: number }> = ({ label, value }) => (
  <div className="flex items-center justify-between">
    <span className="text-slate-400">{label}</span>
    <span className="text-yellow-400">
      {Array.from({ length: 5 }, (_, i) => (
        <span key={i}>{i < value ? '★' : '☆'}</span>
      ))}
    </span>
  </div>
);

export default CommercePage;
