import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';

interface CartItem {
  product_id: string;
  product_name: string;
  quantity: number;
  price: number;
}

interface Cart {
  cart_id: string;
  items: CartItem[];
  totals: { subtotal: number; discount: number; total: number };
}

export const CartSummary = ({ customerId }: { customerId: string }) => {
  const navigate = useNavigate();
  const [cart, setCart] = useState<Cart | null>(null);
  const [loading, setLoading] = useState(true);
  const [checkingOut, setCheckingOut] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadCart = () => {
    setLoading(true);
    fetch('/api/v1/cart/' + customerId)
      .then(r => r.json())
      .then(setCart)
      .catch(err => console.error('Failed to load cart:', err))
      .finally(() => setLoading(false));
  };

  useEffect(loadCart, [customerId]);

  if (loading) return <div className="pf-card p-10 text-center text-slate-400 text-sm">Loading cart…</div>;

  if (!cart || !cart.items.length) {
    return (
      <div className="pf-card p-12 text-center">
        <div className="w-14 h-14 mx-auto mb-4 rounded-full bg-white/5 flex items-center justify-center text-2xl">🛒</div>
        <p className="text-slate-300 font-medium">Your cart is empty</p>
        <button onClick={() => navigate('/commerce')} className="pf-btn-primary text-xs px-5 py-2 mt-4">
          Browse Products →
        </button>
      </div>
    );
  }

  const handleCheckout = async () => {
    setCheckingOut(true);
    setError(null);
    try {
      const res = await fetch('/api/v1/checkout', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ cart_id: cart.cart_id, payment_method: 'upi' })
      });
      const data = await res.json();
      if (data.order_id) {
        navigate('/checkout/' + data.order_id + '/' + data.payment_id, { state: { amount: data.total_amount } });
      } else {
        setError(data.detail || 'Checkout failed');
      }
    } catch (err) {
      console.error('Checkout error:', err);
      setError('Checkout failed. Please try again.');
    } finally {
      setCheckingOut(false);
    }
  };

  return (
    <div className="pf-card p-6">
      <h3 className="text-sm font-semibold text-white mb-4">Cart Summary</h3>
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-slate-400 border-b border-white/10">
            <th className="py-2 font-medium">Product</th>
            <th className="py-2 font-medium">Qty</th>
            <th className="py-2 text-right font-medium">Price</th>
            <th className="py-2 text-right font-medium">Subtotal</th>
          </tr>
        </thead>
        <tbody>
          {cart.items.map(item => (
            <tr key={item.product_id} className="border-b border-white/5">
              <td className="py-3 text-slate-200">{item.product_name}</td>
              <td className="py-3 text-slate-400">{item.quantity}</td>
              <td className="py-3 text-right text-slate-300">₹{(item.price / 100).toLocaleString('en-IN')}</td>
              <td className="py-3 text-right font-semibold text-white">₹{((item.price * item.quantity) / 100).toLocaleString('en-IN')}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="mt-4 pt-4 border-t border-white/10 space-y-1.5 text-sm">
        <div className="flex justify-between text-slate-400"><span>Subtotal</span><span>₹{(cart.totals.subtotal / 100).toLocaleString('en-IN')}</span></div>
        <div className="flex justify-between text-green-400"><span>Discount</span><span>-₹{(cart.totals.discount / 100).toLocaleString('en-IN')}</span></div>
        <div className="flex justify-between text-white font-bold text-base pt-1"><span>Total</span><span>₹{(cart.totals.total / 100).toLocaleString('en-IN')}</span></div>
      </div>
      {error && <p className="text-red-400 text-xs mt-3">{error}</p>}
      <button
        onClick={handleCheckout}
        disabled={checkingOut}
        className="pf-btn-primary w-full py-2.5 text-sm mt-5 disabled:opacity-60"
      >
        {checkingOut ? 'Processing…' : 'Proceed to Checkout →'}
      </button>
    </div>
  );
};
