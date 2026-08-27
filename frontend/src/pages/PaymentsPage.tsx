import React from 'react';

const TRANSACTIONS = [
  { orderId: 'ORD-59284', customer: 'Rahul Sharma', amount: 4999, status: 'RECONCILED', method: 'UPI', date: 'Jun 15, 2025' },
  { orderId: 'ORD-59285', customer: 'Priya Patel', amount: 2499, status: 'EXPLAINED', method: 'Card', date: 'Jun 14, 2025' },
  { orderId: 'ORD-59286', customer: 'Amit Singh', amount: 8999, status: 'INVESTIGATION', method: 'Net Banking', date: 'Jun 13, 2025' },
  { orderId: 'ORD-59287', customer: 'Neha Verma', amount: 1299, status: 'UNRESOLVED', method: 'UPI', date: 'Jun 12, 2025' },
  { orderId: 'ORD-59288', customer: 'Vikram Mehta', amount: 3499, status: 'RECONCILED', method: 'Wallet', date: 'Jun 12, 2025' },
  { orderId: 'ORD-59289', customer: 'Ananya Iyer', amount: 5999, status: 'RECONCILED', method: 'UPI', date: 'Jun 11, 2025' },
];

const PILL: Record<string, string> = {
  RECONCILED: 'bg-green-500/15 text-green-400 border-green-500/30',
  EXPLAINED: 'bg-blue-500/15 text-blue-400 border-blue-500/30',
  INVESTIGATION: 'bg-orange-500/15 text-orange-400 border-orange-500/30',
  UNRESOLVED: 'bg-red-500/15 text-red-400 border-red-500/30',
};

export const PaymentsPage = () => {
  return (
    <div className="max-w-6xl">
      <h2 className="text-xl font-bold text-white mb-1">Payments</h2>
      <p className="text-sm text-slate-400 mb-6">All payment transactions across your platform.</p>

      <div className="pf-card p-6 overflow-x-auto">
        <table className="w-full text-sm">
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
            {TRANSACTIONS.map(t => (
              <tr key={t.orderId} className="border-b border-white/5 hover:bg-white/[0.03] transition-colors">
                <td className="py-3 pr-4 font-mono text-xs text-purple-300">{t.orderId}</td>
                <td className="py-3 pr-4 text-slate-200">{t.customer}</td>
                <td className="py-3 pr-4 font-semibold text-white">₹{t.amount.toLocaleString('en-IN')}</td>
                <td className="py-3 pr-4">
                  <span className={`px-2.5 py-1 rounded-full text-[10px] font-semibold border ${PILL[t.status]}`}>
                    {t.status}
                  </span>
                </td>
                <td className="py-3 pr-4 text-slate-400">{t.method}</td>
                <td className="py-3 text-slate-500 text-xs">{t.date}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default PaymentsPage;
