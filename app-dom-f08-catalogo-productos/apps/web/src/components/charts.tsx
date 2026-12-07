import type { ReactNode } from 'react';
import { ResponsiveContainer } from 'recharts';

export const PALETTE = [
  '#6366f1',
  '#14b8a6',
  '#f59e0b',
  '#ec4899',
  '#0ea5e9',
  '#8b5cf6',
  '#22c55e',
  '#f43f5e',
  '#64748b',
];
export const axis = { stroke: '#94a3b8', fontSize: 11, tickLine: false, axisLine: false } as const;
export const grid = { stroke: '#e2e8f0', strokeDasharray: '3 3', vertical: false } as const;
export const tooltip = {
  contentStyle: {
    borderRadius: 12,
    border: '1px solid #e2e8f0',
    boxShadow: '0 10px 30px -10px rgb(15 23 42 / .25)',
    fontSize: 12,
  },
  cursor: { fill: 'rgb(99 102 241 / 0.06)' },
} as const;

export function ChartBox({ height = 260, children }: { height?: number; children: ReactNode }) {
  return (
    <div style={{ height }} className="w-full">
      <ResponsiveContainer width="100%" height="100%">
        {children as React.ReactElement}
      </ResponsiveContainer>
    </div>
  );
}

export function Gradients() {
  return (
    <defs>
      {PALETTE.map((c, i) => (
        <linearGradient key={c} id={`g${i}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={c} stopOpacity={0.45} />
          <stop offset="100%" stopColor={c} stopOpacity={0.02} />
        </linearGradient>
      ))}
    </defs>
  );
}
