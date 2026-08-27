import React, { useState, useEffect } from 'react';
import { Box, Text } from '@chakra-ui/react';
import { useParams } from 'react-router-dom';

interface Evidence {
  item: string;
  amount: number;
  trace: string;
}

interface Investigation {
  status: string;
  explanation: string;
  evidence: Evidence[];
  recommended_action: string;
  confidence: number;
}

export const InvestigationUI = () => {
  const { settlementId } = useParams<{ settlementId: string }>();
  const [investigation, setInvestigation] = useState<Investigation | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('/api/v1/finance/investigations', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ settlement_id: settlementId })
    })
      .then(r => r.json())
      .then(setInvestigation)
      .catch(err => console.error('Investigation failed:', err))
      .finally(() => setLoading(false));
  }, [settlementId]);

  if (loading) return <div>Loading investigation...</div>;

  const statusInfo: Record<string, { color: string; label: string }> = {
    explained: { color: 'green', label: 'Explained' },
    unresolved: { color: 'red', label: 'Unresolved' },
    investigating: { color: 'orange', label: 'AI Analyzing' },
  };

  if (!investigation) return <div>No investigation found</div>;

  const statusColor = statusInfo[investigation.status]?.color || 'gray';
  const statusLabel = statusInfo[investigation.status]?.label || investigation.status;

  return (
    <div className="py-20 max-w-2xl mx-auto">
      <h2 className="font-bold text-xl mb-2">Investigation: {investigation.status}</h2>
      <span
        style={{
          display: 'inline-block',
          padding: '4px 8px',
          borderRadius: '4px',
          fontSize: '0.875rem',
          fontWeight: '500',
          backgroundColor: statusColor === 'green' ? '#dcfce7' : statusColor === 'red' ? '#fee2e2' : '#ffedd5',
          color: statusColor === 'green' ? '#166534' : statusColor === 'red' ? '#991b1b' : '#9a3412',
        }}
      >
        {statusLabel}
      </span>

      <details className="mt-4 border border-gray-200 rounded p-4">
        <summary className="font-bold cursor-pointer">Explanation</summary>
        <p className="mt-2">{investigation.explanation}</p>
      </details>

      {investigation.evidence && investigation.evidence.length > 0 && (
        <details className="mt-4 border border-gray-200 rounded p-4">
          <summary className="font-bold cursor-pointer">Evidence ({investigation.evidence.length} items)</summary>
          <div className="mt-2 space-y-2">
            {investigation.evidence.map((e, i) => (
              <div key={i} className="mb-2">
                <p className="font-bold">{e.item}:</p>
                <p>₹{e.amount / 100} (trace: {e.trace})</p>
              </div>
            ))}
          </div>
        </details>
      )}

      <div className="mt-4">
        <p className="font-bold">Recommended Action:</p>
        <p className="font-bold text-blue-600">{investigation.recommended_action}</p>
      </div>

      <div className="mt-4">
        <p className="font-bold">Confidence: {investigation.confidence}</p>
      </div>
    </div>
  );
};