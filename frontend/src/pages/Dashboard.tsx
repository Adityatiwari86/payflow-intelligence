import React from 'react';
import { useNavigate } from 'react-router-dom';

const KPIS = [
  { title: 'Total Transactions', value: '12,482', trend: '↑ 18.6%', icon: 'M9 12h6m-6 4h6M7 4h10a2 2 0 012 2v14l-3-2-2 2-2-2-2 2-2-2-3 2V6a2 2 0 012-2z', color: '#8B5CF6' },
  { title: 'Total Payments', value: '₹8,76,45,231', trend: '↑ 22.1%', icon: 'M3 10h18M7 15h1m4 0h1m-7 4h12a3 3 0 003-3V8a3 3 0 00-3-3H6a3 3 0 00-3 3v8a3 3 0 003 3z', color: '#3B82F6' },
  { title: 'Settled Amount', value: '₹8,31,12,190', trend: '↑ 20.4%', icon: 'M3 21h18M5 21V7l7-4 7 4v14M9 21v-6h6v6', color: '#14B8A6' },
  { title: 'Reconciliation Rate', value: '96.45%', trend: '↑ 3.2%', icon: 'M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z', color: '#22C55E' },
];

const DONUT_SEGMENTS = [
  { label: 'Reconciled', pct: 78.9, color: '#22C55E' },
  { label: 'Explained', pct: 10.1, color: '#3B82F6' },
  { label: 'Investigation Required', pct: 6.0, color: '#F59E0B' },
  { label: 'Unresolved', pct: 5.0, color: '#EF4444' },
];

const LINE_POINTS = [42, 58, 50, 72, 65, 88, 76, 95, 84, 100, 92, 110];

const QUICK_ACTIONS = [
  { label: 'Reconcile Transactions', path: '/reconciliation', icon: '✓' },
  { label: 'Investigate Discrepancies', path: '/investigations', icon: '🔍' },
  { label: 'Download Settlement Report', path: '/finance', icon: '⬇' },
  { label: 'View Unresolved Cases', path: '/investigations', icon: '!' },
];

const GLANCE = [
  { label: "Today's Collections", value: '₹24,75,690', trend: '↑ 12.4%', up: true },
  { label: "Today's Settlements", value: '₹23,40,220', trend: '↑ 10.8%', up: true },
  { label: 'Pending Refunds', value: '₹1,25,430', trend: '↑ 4.6%', up: false },
];

export const Dashboard = () => {
  const navigate = useNavigate();

  let accum = 0;
  const gradient = DONUT_SEGMENTS.map(s => {
    const start = accum;
    accum += s.pct;
    return `${s.color} ${start}% ${accum}%`;
  }).join(', ');

  const max = Math.max(...LINE_POINTS);
  const pts = LINE_POINTS.map((v, i) => `${(i / (LINE_POINTS.length - 1)) * 300},${120 - (v / max) * 100}`).join(' ');
  const areaPts = `0,120 ${pts} 300,120`;

  return (
    <div className="grid grid-cols-1 xl:grid-cols-[minmax(0,1fr)_290px] gap-5 items-start">
      {/* ===== MAIN COLUMN ===== */}
      <div className="space-y-5 min-w-0">
        {/* Header */}
        <div className="flex items-center justify-between flex-wrap gap-3">
          <div>
            <h2 className="text-xl font-bold text-white">Finance Overview</h2>
            <p className="text-sm text-slate-400">Real-time overview of your business and financial health.</p>
          </div>
          <div className="flex gap-2">
            <select className="pf-input py-2 text-xs">
              <option>Date Range</option><option>Last 7 days</option><option>Last 30 days</option>
            </select>
            <button className="pf-btn-primary text-xs px-4">Export ▼</button>
          </div>
        </div>

        {/* KPI Cards - spec §11 */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {KPIS.map(k => (
            <div key={k.title} className="pf-card p-4 hover:-translate-y-0.5 transition-transform cursor-pointer">
              <div className="w-9 h-9 rounded-lg flex items-center justify-center mb-3"
                   style={{ background: `${k.color}22`, color: k.color }}>
                <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" d={k.icon} /></svg>
              </div>
              <p className="text-[11px] font-medium text-slate-400 uppercase tracking-wider">{k.title}</p>
              <p className="text-xl font-bold text-white mt-1 tabular-nums">{k.value}</p>
              <p className="text-xs text-green-400 mt-1">{k.trend} <span className="text-slate-500">vs previous period</span></p>
            </div>
          ))}
        </div>

        {/* Charts row - spec §15, §16 */}
        <div className="grid grid-cols-1 lg:grid-cols-[340px_1fr] gap-5">
          {/* Donut */}
          <div className="pf-card p-5">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-semibold text-white">Reconciliation Status</h3>
              <button onClick={() => navigate('/reconciliation')} className="text-[11px] text-purple-400 hover:underline">View All →</button>
            </div>
            <div className="relative w-40 h-40 mx-auto my-4">
              <div className="w-full h-full rounded-full transition-all duration-700"
                   style={{ background: `conic-gradient(${gradient})` }} />
              <div className="absolute inset-[24%] rounded-full bg-[#101827] flex flex-col items-center justify-center">
                <span className="text-lg font-bold text-white">96.4%</span>
                <span className="text-[9px] text-slate-500 uppercase tracking-wide">Rate</span>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-x-3 gap-y-1.5 mt-3">
              {DONUT_SEGMENTS.map(s => (
                <div key={s.label} className="flex items-center gap-1.5 text-[11px]">
                  <span className="w-2 h-2 rounded-full shrink-0" style={{ background: s.color }} />
                  <span className="text-slate-400 truncate">{s.label}</span>
                  <span className="ml-auto font-semibold text-white">{s.pct}%</span>
                </div>
              ))}
            </div>
          </div>

          {/* Line chart */}
          <div className="pf-card p-5">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-semibold text-white">Transactions Over Time</h3>
              <select className="pf-input py-1 text-[11px]"><option>Daily</option><option>Weekly</option></select>
            </div>
            <svg viewBox="0 0 300 130" className="w-full h-44" preserveAspectRatio="none">
              <defs>
                <linearGradient id="lineFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#8B5CF6" stopOpacity="0.35" />
                  <stop offset="100%" stopColor="#8B5CF6" stopOpacity="0" />
                </linearGradient>
              </defs>
              {[30, 60, 90].map(y => <line key={y} x1="0" y1={y} x2="300" y2={y} stroke="rgba(255,255,255,0.05)" strokeWidth="1" />)}
              <polygon points={areaPts} fill="url(#lineFill)" />
              <polyline points={pts} fill="none" stroke="#8B5CF6" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
              {LINE_POINTS.map((v, i) => (
                <circle key={i} cx={(i / (LINE_POINTS.length - 1)) * 300} cy={120 - (v / max) * 100} r={i === LINE_POINTS.length - 1 ? 4 : 2.5}
                        fill={i === LINE_POINTS.length - 1 ? '#C4B5FD' : '#8B5CF6'} />
              ))}
            </svg>
            <div className="flex justify-between text-[10px] text-slate-500 mt-2">
              {['Jun 4', 'Jun 6', 'Jun 8', 'Jun 10', 'Jun 12', 'Jun 14'].map(d => <span key={d}>{d}</span>)}
            </div>
          </div>
        </div>

        {/* Recent Transactions - spec §17 */}
        <div className="pf-card p-5 overflow-x-auto">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-semibold text-white">Recent Transactions</h3>
            <button onClick={() => navigate('/payments')} className="text-[11px] text-purple-400 hover:underline">View All →</button>
          </div>
          <table className="w-full text-sm min-w-[560px]">
            <thead>
              <tr className="text-left text-slate-400 border-b border-white/10">
                <th className="py-2 pr-4 font-medium">Order ID</th>
                <th className="py-2 pr-4 font-medium">Customer</th>
                <th className="py-2 pr-4 font-medium">Amount</th>
                <th className="py-2 pr-4 font-medium">Status</th>
                <th className="py-2 pr-4 font-medium">Method</th>
                <th className="py-2 font-medium">Date</th>
              </tr>
            </thead>
            <tbody>
              {[
                ['ORD-59284', 'Rahul Sharma', 4999, 'RECONCILED', 'UPI', 'Jun 15, 2025'],
                ['ORD-59285', 'Priya Patel', 2499, 'EXPLAINED', 'Card', 'Jun 14, 2025'],
                ['ORD-59286', 'Amit Singh', 8999, 'INVESTIGATION', 'Net Banking', 'Jun 13, 2025'],
                ['ORD-59287', 'Neha Verma', 1299, 'UNRESOLVED', 'UPI', 'Jun 12, 2025'],
              ].map(([oid, cust, amt, st, m, d]) => (
                <tr key={String(oid)} className="border-b border-white/5 hover:bg-white/[0.03] transition-colors">
                  <td className="py-2.5 pr-4 font-mono text-xs text-purple-300">{oid}</td>
                  <td className="py-2.5 pr-4 text-slate-200">{cust}</td>
                  <td className="py-2.5 pr-4 font-semibold text-white">₹{Number(amt).toLocaleString('en-IN')}</td>
                  <td className="py-2.5 pr-4">
                    <StatusPill status={String(st)} />
                  </td>
                  <td className="py-2.5 pr-4 text-slate-400">{m}</td>
                  <td className="py-2.5 text-slate-500 text-xs">{d}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Unresolved Investigations - spec §18 */}
        <div className="pf-card p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-semibold text-white">Unresolved Investigations</h3>
            <button onClick={() => navigate('/investigations')} className="text-[11px] text-purple-400 hover:underline">View All →</button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {[
              { id: 'INV-10052', oid: 'ORD-59112', diff: '₹1,500', date: 'Jun 15, 2025', p: 'HIGH', c: 'bg-red-500/15 text-red-400 border-red-500/30' },
              { id: 'INV-10053', oid: 'ORD-59115', diff: '₹800', date: 'Jun 14, 2025', p: 'MEDIUM', c: 'bg-orange-500/15 text-orange-400 border-orange-500/30' },
            ].map(inv => (
              <div key={inv.id} onClick={() => navigate('/investigations')}
                   className="bg-white/[0.02] border border-white/10 rounded-lg p-4 hover:border-purple-500/40 cursor-pointer transition-colors">
                <div className="flex items-start justify-between">
                  <div>
                    <p className="font-mono text-xs text-purple-300">{inv.id}</p>
                    <p className="text-xs text-slate-400 mt-0.5">Order {inv.oid}</p>
                  </div>
                  <span className={`px-2 py-0.5 rounded-full text-[9px] font-bold border ${inv.c}`}>{inv.p}</span>
                </div>
                <div className="flex items-baseline justify-between mt-3">
                  <span className="text-lg font-bold text-red-400">{inv.diff}</span>
                  <span className="text-[10px] text-slate-500">Detected {inv.date}</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* End-to-End Journey - spec §19 */}
        <div className="pf-card p-5">
          <h3 className="text-sm font-semibold text-white">End-to-End Journey <span className="text-slate-500 font-normal">(Sample)</span></h3>
          <p className="text-xs text-slate-500 mb-4">From Customer Intent to Financial Truth</p>
          <div className="flex items-stretch gap-2 overflow-x-auto pb-1">
            {['Customer Intent', 'Product Recommended', 'Order Placed', 'Payment Successful', 'Settlement', 'Reconciled', 'AI Explanation'].map((stage, i) => (
              <React.Fragment key={stage}>
                {i > 0 && <div className="self-center text-purple-500 shrink-0">→</div>}
                <div className={`shrink-0 rounded-lg p-3 text-center border min-w-[110px] ${i === 6 ? 'bg-purple-600/15 border-purple-500/40' : i === 5 ? 'bg-green-600/10 border-green-500/30' : 'bg-white/[0.03] border-white/10'}`}>
                  <p className="text-[10px] text-slate-400 leading-tight">{stage}</p>
                  {i >= 5 && <p className="text-[9px] mt-1 font-semibold" style={{ color: i === 6 ? '#C4B5FD' : '#4ADE80' }}>✓ Done</p>}
                </div>
              </React.Fragment>
            ))}
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mt-4">
            <JourneyDetail title="Customer Intent" body='"I need wireless headphones under ₹5,000 for gaming and office calls."' accent="#8B5CF6" />
            <JourneyDetail title="Recommended · Order · Payment" body="Wireless Headphones ₹2,499 · ORD-59283 · PAY-88321 ✓ Successful" accent="#3B82F6" />
            <JourneyDetail title="AI Explanation" body="All amounts matched and reconciled successfully." accent="#22C55E" />
          </div>
        </div>
      </div>

      {/* ===== RIGHT INTELLIGENCE RAIL - spec §12, §13, §14 ===== */}
      <aside className="space-y-5 xl:sticky xl:top-20">
        {/* AI Insights */}
        <div className="pf-card p-5 border-orange-500/25" style={{ boxShadow: '0 0 24px rgba(245,158,11,0.08)' }}>
          <div className="flex items-center gap-2 mb-3">
            <span className="w-6 h-6 rounded-lg bg-orange-500/20 flex items-center justify-center text-orange-400 text-xs">✦</span>
            <h3 className="text-sm font-semibold text-white">AI Insights</h3>
          </div>
          <p className="text-sm font-semibold text-orange-400">5 discrepancies detected</p>
          <p className="text-xs text-slate-400 mt-1 mb-3">2 require your attention.</p>
          <button onClick={() => navigate('/investigations')} className="w-full pf-btn-primary text-xs py-2">Review Now →</button>
        </div>

        {/* Top Insight */}
        <div className="pf-card p-5">
          <h3 className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider mb-2">Top Insight</h3>
          <p className="text-sm text-slate-200 leading-relaxed">
            <span className="font-bold text-white">₹1,48,750</span> in settlements are pending due to missing tax records.
          </p>
          <button onClick={() => navigate('/finance')} className="text-[11px] text-purple-400 hover:underline mt-3">View affected →</button>
        </div>

        {/* Quick Actions - spec §13 */}
        <div className="pf-card p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Quick Actions</h3>
          <div className="divide-y divide-white/5">
            {QUICK_ACTIONS.map(a => (
              <button key={a.label} onClick={() => navigate(a.path)}
                      className="w-full flex items-center gap-3 py-2.5 text-left group">
                <span className="w-7 h-7 rounded-md bg-purple-600/15 text-purple-300 text-xs flex items-center justify-center shrink-0">{a.icon}</span>
                <span className="text-xs text-slate-300 group-hover:text-white transition-colors flex-1">{a.label}</span>
                <span className="text-slate-600 group-hover:text-purple-400 transition-colors">›</span>
              </button>
            ))}
          </div>
        </div>

        {/* At a Glance - spec §14 */}
        <div className="pf-card p-5">
          <h3 className="text-sm font-semibold text-white mb-3">At a Glance</h3>
          <div className="space-y-3">
            {GLANCE.map(g => (
              <div key={g.label} className="flex items-center justify-between">
                <span className="text-xs text-slate-400">{g.label}</span>
                <div className="text-right">
                  <p className="text-sm font-bold text-white">{g.value}</p>
                  <p className={`text-[10px] ${g.up ? 'text-green-400' : 'text-red-400'}`}>{g.trend}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </aside>
    </div>
  );
};

const StatusPill: React.FC<{ status: string }> = ({ status }) => {
  const map: Record<string, string> = {
    RECONCILED: 'bg-green-500/15 text-green-400 border-green-500/30',
    EXPLAINED: 'bg-blue-500/15 text-blue-400 border-blue-500/30',
    INVESTIGATION: 'bg-orange-500/15 text-orange-400 border-orange-500/30',
    UNRESOLVED: 'bg-red-500/15 text-red-400 border-red-500/30',
  };
  return <span className={`px-2.5 py-1 rounded-full text-[10px] font-semibold border ${map[status] ?? ''}`}>{status}</span>;
};

const JourneyDetail: React.FC<{ title: string; body: string; accent: string }> = ({ title, body, accent }) => (
  <div className="bg-white/[0.02] border border-white/10 rounded-lg p-3.5">
    <p className="text-[11px] font-semibold mb-1" style={{ color: accent }}>{title}</p>
    <p className="text-xs text-slate-400 leading-relaxed">{body}</p>
  </div>
);

export default Dashboard;
