import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';

interface Investigation {
  settlement_id?: string;
  investigation_id?: string;
  status?: string;
  difference?: number;
  confidence?: number | null;
  recommended_action?: string;
}

export const InvestigationsPage = () => {
  const navigate = useNavigate();
  const [investigations, setInvestigations] = useState<Investigation[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('/api/v1/finance/investigations')
      .then(r => r.json())
      .then(d => setInvestigations(Array.isArray(d) ? d : d.investigations ?? []))
      .catch(err => console.error('Failed to load investigations:', err))
      .finally(() => setLoading(false));
  }, []);

  const priorityFor = (inv: Investigation): { label: string; cls: string } => {
    const diff = Math.abs(inv.difference ?? 0) / 100;
    if (inv.status === 'unresolved' || diff >= 1000)
      return { label: 'HIGH', cls: 'bg-red-500/15 text-red-400 border-red-500/30' };
    if (diff > 0 && inv.status !== 'explained')
      return { label: 'MEDIUM', cls: 'bg-orange-500/15 text-orange-400 border-orange-500/30' };
    return { label: 'LOW', cls: 'bg-yellow-500/15 text-yellow-400 border-yellow-500/30' };
  };

  return (
    <div className="max-w-6xl">
      <h2 className="text-xl font-bold text-white mb-1">Investigations</h2>
      <p className="text-sm text-slate-400 mb-6">AI-analysed discrepancies between expected and actual settlements.</p>

      <div className="pf-card p-6 overflow-x-auto">
        {loading ? (
          <p className="text-slate-400 text-sm py-8 text-center">Loading investigations…</p>
        ) : investigations.length === 0 ? (
          <div className="py-12 text-center">
            <div className="w-14 h-14 mx-auto mb-4 rounded-full bg-green-500/10 flex items-center justify-center text-green-400 text-2xl">✓</div>
            <p className="text-slate-300 font-medium">No open investigations</p>
            <p className="text-slate-500 text-sm mt-1">All discrepancies are explained or reconciled.</p>
          </div>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-slate-400 border-b border-white/10">
                <th className="py-2 pr-4 font-medium">Investigation</th>
                <th className="py-2 pr-4 font-medium">Settlement</th>
                <th className="py-2 pr-4 font-medium">Difference</th>
                <th className="py-2 pr-4 font-medium">Confidence</th>
                <th className="py-2 pr-4 font-medium">Priority</th>
                <th className="py-2 font-medium"></th>
              </tr>
            </thead>
            <tbody>
              {investigations.map((inv, i) => {
                const id = inv.investigation_id ?? `INV-${1000 + i}`;
                const sid = inv.settlement_id ?? '';
                const p = priorityFor(inv);
                const conf = inv.confidence;
                return (
                  <tr key={id} className="border-b border-white/5 hover:bg-white/[0.03] transition-colors cursor-pointer"
                      onClick={() => sid && navigate(`/investigation/${sid}`)}>
                    <td className="py-3 pr-4 font-mono text-xs text-purple-300">{String(id).slice(0, 13)}</td>
                    <td className="py-3 pr-4 font-mono text-xs text-slate-300">{String(sid).slice(0, 13)}…</td>
                    <td className={`py-3 pr-4 ${inv.difference ? 'text-red-400' : 'text-green-400'}`}>
                      ₹{(Math.abs(inv.difference ?? 0) / 100).toLocaleString('en-IN')}
                    </td>
                    <td className="py-3 pr-4 text-slate-300">
                      {conf != null ? `${Math.round(conf * 100)}%` : '—'}
                    </td>
                    <td className="py-3 pr-4">
                      <span className={`px-2.5 py-1 rounded-full text-[10px] font-semibold border ${p.cls}`}>{p.label}</span>
                    </td>
                    <td className="py-3 text-right text-purple-400 text-xs font-medium whitespace-nowrap">
                      Investigate →
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};

export default InvestigationsPage;
