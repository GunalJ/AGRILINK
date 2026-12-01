import React from 'react';

interface Props {
  level: string;
}

export const RiskBadge: React.FC<Props> = ({ level }) => {
  const norm = (level || '').toLowerCase();
  let cls = 'badge-info';
  if (['low', 'approved', 'paid', 'delivered', 'verified', 'normal'].includes(norm)) {
    cls = 'badge-low';
  } else if (['medium', 'warning', 'pending', 'escrow', 'partially_filled'].includes(norm)) {
    cls = 'badge-medium';
  } else if (['high', 'critical', 'rejected', 'anomaly', 'disputed'].includes(norm)) {
    cls = 'badge-high';
  }
  return <span className={`badge ${cls}`}>{level}</span>;
};
