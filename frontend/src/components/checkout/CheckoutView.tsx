import React, { useState } from 'react';
import { useParams, useLocation, useNavigate } from 'react-router-dom';

interface TimelineEvent {
  event_type: string;
  description?: string;
  trace_id?: string;
}

interface SimResult {
  payment_id: string;
  status: string;
  timeline_events?: TimelineEvent[];
  simulation_data?: Record<string, unknown>;
}

const inr = (paise: number) => '₹' + (paise / 100).toLocaleString('en-IN');

export const CheckoutView = () => {
  const { orderId, paymentId } = useParams<{ orderId: string; paymentId: string }>();
  const location = useLocation();
  const navigate = useNavigate();
  const amount = (location.state as { amount?: number })?.amount ?? 0;
  const [method, setMethod] = useState('upi');
  const [phase, setPhase] = useState<'idle' | 'processing' | 'done'>('idle');
  const [result, setResult] = useState<SimResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const pay = async () => {
    setPhase('processing');
    setError(null);
    try {
      const url = `/api/v1/simulate?order_id=${orderId}&amount=${amount}&customer_id=cust-001&payment_method=${method}`;
      const res = await fetch(url, { method: 'POST' });
      const data = await res.json();
      if (res.ok) {
        setResult(data);
        setPhase('done');
      } else {
        setError(data.detail || 'Payment failed');
        setPhase('idle');
      }
    } catch (err) {
      console.error('Simulation error:', err);
      setError('Payment simulation failed.');
      setPhase('idle');
    }
  };

  return (
    <div className="max-w-lg mx-auto">
      <h2 className="text-xl font-bold text-white mb-1">Checkout</h2>
      <p className="text-sm text-slate-400 mb-6">Order <span className="font-mono text-purple-300">{String(orderId).slice(0, 13)}…</span></p>

      {/* Amount card */}
      <div className="pf-card p-6 mb-5">
        <p className="text-xs text-slate-400 uppercase tracking-wider">Amount Payable</p>
        <p className="text-3xl font-bold text-white mt-1">{inr(amount)}</p>
        <div className="mt-4">
          <label className="text-xs text-slate-400 block mb-1.5">Payment Method</label>
          <select value={method} onChange={e => setMethod(e.target.value)} disabled={phase === 'processing'} className="pf-input w-full px-3 py-2 text-sm">
            <option value="upi">UPI</option>
            <option value="credit_card">Credit Card</option>
            <option value="debit_card">Debit Card</option>
            <option value="net_banking">Net Banking</option>
            <option value="wallet">Wallet</option>
          </select>
        </div>

        {phase === 'idle' && (
          <button onClick={pay} className="pf-btn-primary w-full py-2.5 text-sm mt-5">Pay {inr(amount)}</button>
        )}
        {phase === 'processing' && (
          <div className="mt-5 flex items-center gap-3 justify-center py-2">
            <span className="w-4 h-4 border-2 border-purple-500 border-t-transparent rounded-full animate-spin" />
            <span className="text-sm text-purple-300 animate-pulse">Processing payment…</span>
          </div>
        )}
        {error && <p className="text-red-400 text-xs mt-3">{error}</p>}
      </div>

      {/* Success - spec §23 */}
      {phase === 'done' && result && (
        <>
          <div className="pf-card p-6 mb-5 border-green-500/30" style={{ boxShadow: '0 0 24px rgba(34,197,94,0.10)' }}>
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-full bg-green-500/15 flex items-center justify-center text-green-400 text-lg">✓</div>
              <div>
                <p className="font-semibold text-white">Payment Successful</p>
                <p className="text-xs text-slate-400">{inr(amount)} · via {method.replace('_', ' ')}</p>
              </div>
              <span className="ml-auto pf-pill pf-pill-green">SUCCESS</span>
            </div>
            <p className="text-[11px] text-slate-500 font-mono mt-3">PAY …{result.payment_id.slice(-8)} · traceable end-to-end</p>
          </div>

          {/* Timeline */}
          {result.timeline_events && result.timeline_events.length > 0 && (
            <div className="pf-card p-6 mb-5">
              <h3 className="text-sm font-semibold text-white mb-3">Transaction Timeline</h3>
              <div className="space-y-2.5">
                {result.timeline_events.map((ev, i) => (
                  <div key={i} className="flex items-start gap-2.5">
                    <span className="w-1.5 h-1.5 rounded-full bg-purple-400 mt-1.5 shrink-0" />
                    <div>
                      <p className="text-xs text-slate-200">{ev.description || ev.event_type}</p>
                      {ev.trace_id && <p className="text-[9px] text-slate-600 font-mono">{ev.trace_id.slice(0, 18)}…</p>}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="grid grid-cols-2 gap-3">
            <button onClick={() => navigate('/finance')} className="pf-card p-3 text-xs text-center text-slate-300 hover:text-white hover:border-purple-500/40 transition-colors">
              View Finance →
            </button>
            <button onClick={() => navigate('/dashboard')} className="pf-card p-3 text-xs text-center text-slate-300 hover:text-white hover:border-purple-500/40 transition-colors">
              Dashboard →
            </button>
          </div>
        </>
      )}
    </div>
  );
};
