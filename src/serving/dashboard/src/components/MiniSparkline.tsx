'use client';

import React, { useId, useState } from 'react';

interface SparkPoint {
  value: number;
  label?: string;
}

interface MiniSparklineProps {
  points: SparkPoint[];
  stroke: string;
  height?: number;
  unit?: string;
  name?: string;
}

export default function MiniSparkline({
  points,
  stroke,
  height = 36,
  unit = '',
  name = '',
}: MiniSparklineProps) {
  const gradId = useId();
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  const valid = points.filter((p) => Number.isFinite(p.value));
  if (valid.length < 2) {
    return (
      <div
        style={{ height }}
        className="w-full flex items-center justify-center text-[10px] text-gray-300 font-mono"
      >
        —
      </div>
    );
  }

  const w = 180;
  const h = height;
  const padY = 4;
  const padX = 2;

  const vals = valid.map((p) => p.value);
  const minVal = Math.min(...vals);
  const maxVal = Math.max(...vals);
  const span = maxVal - minVal || 1;

  const coords = valid.map((p, idx) => {
    const x = padX + (idx / (valid.length - 1)) * (w - padX * 2);
    const y = padY + (1 - (p.value - minVal) / span) * (h - padY * 2);
    return { x, y, ...p };
  });

  const linePath = coords
    .map((c, i) => `${i === 0 ? 'M' : 'L'}${c.x.toFixed(1)},${c.y.toFixed(1)}`)
    .join(' ');
  const areaPath = `${linePath} L${coords[coords.length - 1].x.toFixed(1)},${h} L${coords[0].x.toFixed(1)},${h} Z`;

  const active = hoverIdx !== null ? coords[hoverIdx] : null;

  return (
    <div
      className="relative w-full select-none"
      style={{ height }}
      onMouseLeave={() => setHoverIdx(null)}
      onMouseMove={(e) => {
        const rect = e.currentTarget.getBoundingClientRect();
        if (rect.width <= 0) return;
        const rel = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
        setHoverIdx(Math.round(rel * (coords.length - 1)));
      }}
    >
      <svg
        viewBox={`0 0 ${w} ${h}`}
        preserveAspectRatio="none"
        className="w-full h-full block overflow-visible"
        aria-hidden="true"
      >
        <defs>
          <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={stroke} stopOpacity="0.18" />
            <stop offset="100%" stopColor={stroke} stopOpacity="0.0" />
          </linearGradient>
        </defs>
        <path d={areaPath} fill={`url(#${gradId})`} />
        <path
          d={linePath}
          fill="none"
          stroke={stroke}
          strokeWidth="1.6"
          strokeLinecap="round"
          strokeLinejoin="round"
          vectorEffect="non-scaling-stroke"
        />
        {active && (
          <line
            x1={active.x}
            y1={0}
            x2={active.x}
            y2={h}
            stroke="#94a3b8"
            strokeWidth="1"
            strokeDasharray="2 2"
            vectorEffect="non-scaling-stroke"
          />
        )}
      </svg>
      {active && (
        <div className="pointer-events-none absolute -top-7 left-1/2 -translate-x-1/2 whitespace-nowrap bg-gray-900 text-white text-[10px] font-mono px-1.5 py-0.5 rounded shadow-sm z-20">
          {active.label ? `${active.label}: ` : name ? `${name}: ` : ''}
          {active.value.toLocaleString('vi-VN', { maximumFractionDigits: 2 })}
          {unit}
        </div>
      )}
    </div>
  );
}
