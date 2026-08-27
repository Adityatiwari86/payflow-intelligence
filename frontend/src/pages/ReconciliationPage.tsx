import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';

interface Settlement {
  settlement_id: string;
  payment_id?: string;
  expected_amount: number;
  actual_amount?: number;
  reconciliation?: { status: string };
}

const STATUS_STYLES: Record<string, string> = {
  RECONCILED: 'bg-green-500/15 text-green-400 border-green-500/30',
  EXPLAINED: 'bg-blue-500/15 text-blue-400 border-blue-500/30',
  INVESTIGATION_REQUIRED: 'bg-orange-500/15 text-orange-400 border-orange-500/30',
  UNRESOLVED: 'bg-red-500/15 text-red-400 border-red-500/30',
};

export const ReconciliationPage = () => {
  const navigate = useNavigate();
  const [settlements, setSettlements] = useState<Settlement[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('/api/v1/finance/settlements')
      .then(r => r.json())
      .then(d => setSettlements(d.settlements ?? d ?? []))
      .catch(err => console.error('Failed to load settlements:', err))
      .finally(() => setLoading(false));
  }, []);

  const counts = settlements.reduce((acc: Record<string, number>, s) => {
    const st = s.reconciliation?.status ?? 'UNKNOWN';
    acc[st] = (acc[st] ?? 0) + 1;
    return acc;
  }, {});

  const total = settlements.length || 1;
  const seg = [
    { label: 'Reconciled', value: counts.RECONCILED ?? 0, color: '#22C55E' },
    { label: 'Explained', value: counts.EXPLAINED ?? 0, color: '#3B82F6' },
    { label: 'Investigation', value: counts.INVESTIGATION_REQUIRED ?? 0, color: '#F59E0B' },
    { label: 'Unresolved', value: counts.UNRESOLVED ?? 0, color: '#EF4444' },
  ];

  let accum = 0;
  const gradient = seg
    .filter(s => s.value > 0)
    .map(s => {
      const start = (accum / total) * 360;
      accum += s.value;
      const end = (accum / total) * 360;
      return `${s.color} ${start}deg ${end}deg`;
    })
    .join(', ');

  return (
    <div className="max-w-6xl">
      <h2 className="text-xl font-bold text-white mb-1">Reconciliation</h2>
      <p className="text-sm text-slate-400 mb-6">Settlement vs expected amounts across all payments.</p>

      <div className="grid grid-cols-1 lg:grid-cols-[320px_1fr] gap-5 items-start">
        {/* Donut */}
        <div className="pf-card p-6">
          <h3 className="text-sm font-semibold text-white mb-4">Status Breakdown</h3>
          <div className="relative w-44 h-44 mx-auto mb-5">
            <div
              className="w-full h-full rounded-full"
              style={{ background: `conic-gradient(${gradient || '#1E293B 0deg 360deg'})` }}
            />
            <div className="absolute inset-[26%] rounded-full bg-[#101827] flex flex-col items-center justify-center">
              <span className="text-2xl font-bold text-white">{settlements.length}</span>
              <span className="text-[10px] text-slate-500 uppercase tracking-wide">Total</span>
            </div>
          </div>
          <div className="space-y-2">
            {seg.map(s => (
              <div key={s.label} className="flex items-center justify-between text-xs">
                <span className="flex items-center gap-2 text-slate-300">
                  <span className="w-2.5 h-2.5 rounded-full" style={{ background: s.color }} />
                  {s.label}
                </span>
                <span className="font-semibold text-white">{s.value}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Table */}
        <div className="pf-card p-6 overflow-x-auto">
          <h3 className="text-sm font-semibold text-white mb-4">Settlements</h3>
          {loading ? (
            <p className="text-slate-400 text-sm py-8 text-center">Loading settlements…</p>
          ) : settlements.length === 0 ? (
            <p className="text-slate-500 text-sm py-8 text-center">No settlements found</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-slate-400 border-b border-white/10">
                  <th className="py-2 pr-4 font-medium">Settlement ID</th>
                  <th className="py-2 pr-4 font-medium">Expected</th>
                  <th className="py-2 pr-4 font-medium">Actual</th>
                  <th className="py-2 pr-4 font-medium">Difference</th>
                  <th className="py-2 font-medium">Status</th>
                </tr>
              </thead>
              <tbody>
                {settlements.map((s: any) => {
                  const actual = s.actual_amount ?? s.expected_amount;
                  const diff = s.expected_amount - actual;
                  const st = s.reconciliation?.status ?? 'UNKNOWN';
                  const clickable = st !== 'RECONCILED';
                  return (
                    <tr
                      key={s.settlement_id}
                      className={`border-b border-white/5 transition-colors ${clickable ? 'cursor-pointer hover:bg-white/[0.03]' : ''}`}
                      onClick={() => clickable && navigate(`/investigation/${s.settlement_id}`)}
                    >
                      <td className="py-3 pr-4 font-mono text-xs text-purple-300">{String(s.settlement_id).slice(0, 13)}…</td>
                      <td className="py-3 pr-4 text-slate-200">₹{(s.expected_amount / 100).toLocaleString('en-IN')}</td>
                      <td className="py-3 pr-4 text-slate-200">₹{(actual / 100).toLocaleString('en-IN')}</td>
                      <td className={`py-3 pr-4 ${diff === 0 ? 'text-green-400' : 'text-red-400'}`}>
                        ₹{(Math.abs(diff) / 100).toLocaleString('en-IN')}
                      </td>
                      <td className="py-3">
                        <span className={`px-2.5 py-1 rounded-full text-[10px] font-semibold border ${STATUS_STYLES[st] ?? 'bg-slate-500/15 text-slate-400 border-slate-500/30'}`}>
                          {st.replace('_', ' ')}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  );
};

export default ReconciliationPage;
