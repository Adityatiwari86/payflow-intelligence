import React, { useState, useEffect } from 'react';

interface ReconciliationStatus {
  status: string;
}

interface Settlement {
  settlement_id: string;
  expected_amount: number;
  reconciliation?: ReconciliationStatus;
}

export const FinanceDashboard = () => {
  const [settlements, setSettlements] = useState<Settlement[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('/api/v1/finance/settlements')
      .then(r => r.json())
      .then(setSettlements)
      .catch(err => console.error('Failed to load settlements:', err))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="min-h-[200px] flex items-center justify-center text-slate-400">Loading...</div>;

  const reconciled = settlements.filter(s => s.reconciliation?.status === 'RECONCILED').length;
  const unresolved = settlements.filter(s => s.reconciliation?.status === 'UNRESOLVED').length;

  const statusMap: Record<string, string> = {
    RECONCILED: 'Reconciled',
    UNRESOLVED: 'Unresolved',
    EXPLAINED: 'Explained',
    INVESTIGATION_REQUIRED: 'Investigation Required',
  };

  return (
    <div className="py-20">
      <h2 className="text-2xl font-bold mb-6">Finance Dashboard</h2>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
        <div className="p-4 bg-[#0F151C] rounded-xl border border-[rgba(255,255,255,0.08)]">
          <p className="text-slate-400 text-sm">Total Settlements</p>
          <p className="text-3xl font-bold">{settlements.length}</p>
        </div>
        <div className="p-4 bg-[#0F151C] rounded-xl border border-[rgba(255,255,255,0.08)]">
          <p className="text-slate-400 text-sm">Reconciled</p>
          <p className="text-3xl font-bold text-green-500">{reconciled}</p>
        </div>
        <div className="p-4 bg-[#0F151C] rounded-xl border border-[rgba(255,255,255,0.08)]">
          <p className="text-slate-400 text-sm">Unresolved</p>
          <p className="text-3xl font-bold text-red-500">{unresolved}</p>
        </div>
      </div>

      <h3 className="font-bold mb-4 text-lg">Settlement List</h3>
      {settlements.length === 0 ? (
        <p className="text-slate-500">No settlements found</p>
      ) : (
        <div className="space-y-3">
          {settlements.map(s => (
            <div key={s.settlement_id} className="p-4 bg-[#0F151C] rounded-xl border border-[rgba(255,255,255,0.08)] hover:bg-[#131D2D] transition-colors">
              <p className="font-bold">₹{s.expected_amount / 100}</p>
              <p className="text-sm text-slate-400">
                Status: {s.reconciliation?.status ? statusMap[s.reconciliation?.status] || s.reconciliation?.status : ''}
              </p>
              <button
                className="mt-2 text-purple-400 hover:underline text-sm"
                onClick={() => window.location.href = `/investigation/${s.settlement_id}`}
              >
                View Details
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};