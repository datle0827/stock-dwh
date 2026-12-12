'use client';

import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Calendar, ChevronLeft, ChevronRight } from 'lucide-react';

export interface TimelineCandle {
  date: string;
  dateKey: number;
  close: number;
}

interface TimelineBrushProps {
  candles: TimelineCandle[];
  rangeIndices: [number, number];
  onChange: (next: [number, number]) => void;
  minWindow?: number;
}

function dateKeyToInputVal(dk?: number): string {
  if (!dk) return '';
  const s = String(dk);
  if (s.length !== 8) return '';
  return `${s.slice(0, 4)}-${s.slice(4, 6)}-${s.slice(6, 8)}`;
}

function inputValToDateKey(val: string): number | null {
  if (!val) return null;
  const cleaned = val.replace(/-/g, '');
  if (cleaned.length !== 8 || !/^\d{8}$/.test(cleaned)) return null;
  return parseInt(cleaned, 10);
}

function findNearestIndexByDateKey(candles: TimelineCandle[], targetDk: number, mode: 'start' | 'end'): number {
  const n = candles.length;
  if (n === 0) return 0;
  let lo = 0;
  let hi = n - 1;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (candles[mid].dateKey < targetDk) lo = mid + 1;
    else hi = mid;
  }
  if (mode === 'end' && candles[lo].dateKey > targetDk && lo > 0) {
    return lo - 1;
  }
  return lo;
}

const COMMIT_THROTTLE_MS = 85;

const TimelineBrush = React.memo(function TimelineBrush({
  candles,
  rangeIndices,
  onChange,
  minWindow = 20,
}: TimelineBrushProps) {
  const total = candles.length;
  const maxIdx = Math.max(1, total - 1);
  const effectiveMin = Math.min(minWindow, Math.max(1, total - 1));

  // Local high-FPS draft range used exclusively during pointer drag so the brush
  // tracks the mouse at 60-120fps without waiting for Recharts SVG reconciliation.
  const [draftRange, setDraftRange] = useState<[number, number] | null>(null);
  const [dragMode, setDragMode] = useState<'pan' | 'left' | 'right' | null>(null);

  const trackRef = useRef<HTMLDivElement | null>(null);
  const rafRef = useRef<number | null>(null);
  const throttleTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const lastCommitTsRef = useRef<number>(0);
  const latestNextRef = useRef<[number, number] | null>(null);
  const pendingPointerXRef = useRef<number>(0);

  const dragRef = useRef<{
    mode: 'pan' | 'left' | 'right';
    startX: number;
    initStart: number;
    initEnd: number;
    trackWidth: number;
  } | null>(null);

  useEffect(() => {
    return () => {
      if (rafRef.current !== null) cancelAnimationFrame(rafRef.current);
      if (throttleTimerRef.current !== null) clearTimeout(throttleTimerRef.current);
    };
  }, []);

  const activeRange = draftRange ?? rangeIndices;
  const startIdx = Math.max(0, Math.min(activeRange[0], total - 1));
  const endIdx = Math.max(startIdx, Math.min(activeRange[1], total - 1));
  const windowCount = endIdx - startIdx + 1;

  // Downsampled price preview path for the brush background (memoized once per ticker)
  const { bgPath, bgArea, yearTicks } = useMemo(() => {
    if (total < 2) {
      return { bgPath: '', bgArea: '', yearTicks: [] as Array<{ label: string; pct: number }> };
    }
    const maxPts = 180;
    const step = Math.max(1, Math.floor(total / maxPts));
    const sampled: Array<{ idx: number; val: number }> = [];
    for (let i = 0; i < total; i += step) {
      sampled.push({ idx: i, val: Number(candles[i].close || 0) });
    }
    if (sampled[sampled.length - 1]?.idx !== total - 1) {
      sampled.push({ idx: total - 1, val: Number(candles[total - 1].close || 0) });
    }

    let minV = Infinity;
    let maxV = -Infinity;
    for (const pt of sampled) {
      if (pt.val < minV) minV = pt.val;
      if (pt.val > maxV) maxV = pt.val;
    }
    const span = maxV - minV || 1;
    const w = 1000;
    const h = 48;
    const padY = 5;

    const coords = sampled.map((pt) => {
      const x = (pt.idx / maxIdx) * w;
      const y = h - padY - ((pt.val - minV) / span) * (h - padY * 2);
      return [x, y] as const;
    });

    const line = coords
      .map(([x, y], i) => `${i === 0 ? 'M' : 'L'}${x.toFixed(1)},${y.toFixed(1)}`)
      .join(' ');
    const area = `${line} L${w},${h} L0,${h} Z`;

    const yearFirstIdx: Array<{ year: number; idx: number }> = [];
    let lastYear = -1;
    for (let i = 0; i < total; i++) {
      const yr = Math.floor(candles[i].dateKey / 10000);
      if (yr !== lastYear) {
        yearFirstIdx.push({ year: yr, idx: i });
        lastYear = yr;
      }
    }
    const tickStride = Math.max(1, Math.ceil(yearFirstIdx.length / 7));
    const ticks: Array<{ label: string; pct: number }> = [];
    for (let i = 0; i < yearFirstIdx.length; i += tickStride) {
      const pct = (yearFirstIdx[i].idx / maxIdx) * 100;
      if (pct >= 2 && pct <= 96) {
        ticks.push({ label: String(yearFirstIdx[i].year), pct });
      }
    }

    return { bgPath: line, bgArea: area, yearTicks: ticks };
  }, [candles, total, maxIdx]);

  if (total === 0) return null;

  const leftPct = (startIdx / maxIdx) * 100;
  const rightPct = (endIdx / maxIdx) * 100;
  const widthPct = Math.max(0.8, rightPct - leftPct);

  const scheduleThrottledCommit = (next: [number, number]) => {
    latestNextRef.current = next;
    const now = performance.now();
    const elapsed = now - lastCommitTsRef.current;
    if (elapsed >= COMMIT_THROTTLE_MS) {
      lastCommitTsRef.current = now;
      if (throttleTimerRef.current !== null) {
        clearTimeout(throttleTimerRef.current);
        throttleTimerRef.current = null;
      }
      onChange(next);
    } else if (throttleTimerRef.current === null) {
      throttleTimerRef.current = setTimeout(() => {
        throttleTimerRef.current = null;
        lastCommitTsRef.current = performance.now();
        if (latestNextRef.current) {
          onChange(latestNextRef.current);
        }
      }, COMMIT_THROTTLE_MS - elapsed);
    }
  };

  const computeNextFromClientX = (clientX: number): [number, number] | null => {
    const d = dragRef.current;
    if (!d) return null;
    const dx = clientX - d.startX;
    const deltaIdx = Math.round((dx / d.trackWidth) * maxIdx);

    if (d.mode === 'pan') {
      const len = d.initEnd - d.initStart;
      const nextStart = Math.max(0, Math.min(total - 1 - len, d.initStart + deltaIdx));
      return [nextStart, nextStart + len];
    }
    if (d.mode === 'left') {
      const nextStart = Math.max(0, Math.min(d.initEnd - effectiveMin, d.initStart + deltaIdx));
      return [nextStart, d.initEnd];
    }
    const nextEnd = Math.min(total - 1, Math.max(d.initStart + effectiveMin, d.initEnd + deltaIdx));
    return [d.initStart, nextEnd];
  };

  const beginDrag = (mode: 'pan' | 'left' | 'right', e: React.PointerEvent) => {
    e.stopPropagation();
    const rect = trackRef.current?.getBoundingClientRect();
    if (!rect || rect.width <= 0) return;
    (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
    dragRef.current = {
      mode,
      startX: e.clientX,
      initStart: startIdx,
      initEnd: endIdx,
      trackWidth: rect.width,
    };
    latestNextRef.current = [startIdx, endIdx];
    setDraftRange([startIdx, endIdx]);
    setDragMode(mode);
  };

  const handleTrackPointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    const rect = trackRef.current?.getBoundingClientRect();
    if (!rect || rect.width <= 0) return;
    const rel = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
    const clickIdx = Math.round(rel * maxIdx);
    const curLen = endIdx - startIdx;
    let nextStart = Math.round(clickIdx - curLen / 2);
    nextStart = Math.max(0, Math.min(total - 1 - curLen, nextStart));
    const nextEnd = Math.min(total - 1, nextStart + curLen);
    const jumped: [number, number] = [nextStart, nextEnd];

    e.currentTarget.setPointerCapture(e.pointerId);
    dragRef.current = {
      mode: 'pan',
      startX: e.clientX,
      initStart: nextStart,
      initEnd: nextEnd,
      trackWidth: rect.width,
    };
    latestNextRef.current = jumped;
    setDraftRange(jumped);
    setDragMode('pan');
    scheduleThrottledCommit(jumped);
  };

  const handlePointerMove = (e: React.PointerEvent) => {
    if (!dragRef.current) return;
    pendingPointerXRef.current = e.clientX;
    if (rafRef.current !== null) return;
    rafRef.current = requestAnimationFrame(() => {
      rafRef.current = null;
      const next = computeNextFromClientX(pendingPointerXRef.current);
      if (!next) return;
      const prev = latestNextRef.current;
      if (prev && prev[0] === next[0] && prev[1] === next[1]) return;
      setDraftRange(next);
      scheduleThrottledCommit(next);
    });
  };

  const endDrag = () => {
    if (!dragRef.current) return;
    if (rafRef.current !== null) {
      cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
    }
    if (throttleTimerRef.current !== null) {
      clearTimeout(throttleTimerRef.current);
      throttleTimerRef.current = null;
    }
    const finalRange = latestNextRef.current;
    dragRef.current = null;
    setDragMode(null);
    setDraftRange(null);
    if (finalRange) {
      onChange(finalRange);
    }
  };

  const applyPreset = (yearsOrAll: number | 'all') => {
    if (yearsOrAll === 'all') {
      onChange([0, total - 1]);
      return;
    }
    const sessions = Math.max(effectiveMin, Math.round(yearsOrAll * 250));
    const anchorEnd = total - 1 - endIdx < 15 ? total - 1 : endIdx;
    const nextStart = Math.max(0, anchorEnd - sessions + 1);
    const nextEnd = Math.min(total - 1, Math.max(anchorEnd, nextStart + sessions - 1));
    onChange([nextStart, nextEnd]);
  };

  const panBy = (direction: -1 | 1) => {
    const len = endIdx - startIdx;
    const step = Math.max(20, Math.round(len * 0.5));
    if (direction < 0) {
      const nextStart = Math.max(0, startIdx - step);
      onChange([nextStart, Math.min(total - 1, nextStart + len)]);
    } else {
      const nextEnd = Math.min(total - 1, endIdx + step);
      onChange([Math.max(0, nextEnd - len), nextEnd]);
    }
  };

  const minDateInput = dateKeyToInputVal(candles[0]?.dateKey);
  const maxDateInput = dateKeyToInputVal(candles[total - 1]?.dateKey);
  const startDateInput = dateKeyToInputVal(candles[startIdx]?.dateKey);
  const endDateInput = dateKeyToInputVal(candles[endIdx]?.dateKey);

  const handleStartDateInput = (e: React.ChangeEvent<HTMLInputElement>) => {
    const dk = inputValToDateKey(e.target.value);
    if (!dk) return;
    const idx = findNearestIndexByDateKey(candles, dk, 'start');
    const clamped = Math.max(0, Math.min(endIdx - effectiveMin, idx));
    onChange([clamped, endIdx]);
  };

  const handleEndDateInput = (e: React.ChangeEvent<HTMLInputElement>) => {
    const dk = inputValToDateKey(e.target.value);
    if (!dk) return;
    const idx = findNearestIndexByDateKey(candles, dk, 'end');
    const clamped = Math.min(total - 1, Math.max(startIdx + effectiveMin, idx));
    onChange([startIdx, clamped]);
  };

  const presets: Array<{ label: string; val: number | 'all' }> = [
    { label: '3 Tháng', val: 0.25 },
    { label: '6 Tháng', val: 0.5 },
    { label: '1 Năm', val: 1 },
    { label: '3 Năm', val: 3 },
    { label: '5 Năm', val: 5 },
    { label: 'Toàn Bộ', val: 'all' },
  ];

  const isAtStart = startIdx === 0;
  const isAtEnd = endIdx === total - 1;

  return (
    <div className="bg-gray-50/80 p-4 rounded-xl border border-gray-200 space-y-3 select-none">
      {/* Row 1: Direct Date Pickers + Quick Presets */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <div className="w-7 h-7 rounded-lg bg-blue-50 border border-blue-200/80 flex items-center justify-center text-blue-600 shrink-0">
            <Calendar className="w-3.5 h-3.5" />
          </div>
          <div className="flex items-center gap-1.5">
            <input
              type="date"
              aria-label="Ngày bắt đầu"
              min={minDateInput}
              max={endDateInput}
              value={startDateInput}
              onChange={handleStartDateInput}
              className="font-mono text-xs font-medium text-gray-800 bg-white px-2 py-1 rounded-lg border border-gray-200 focus:outline-none focus:border-blue-500 cursor-pointer"
            />
            <span className="text-gray-400">→</span>
            <input
              type="date"
              aria-label="Ngày kết thúc"
              min={startDateInput}
              max={maxDateInput}
              value={endDateInput}
              onChange={handleEndDateInput}
              className="font-mono text-xs font-medium text-blue-700 bg-white px-2 py-1 rounded-lg border border-blue-200 focus:outline-none focus:border-blue-500 cursor-pointer"
            />
          </div>
          <span className="text-[11px] text-gray-500 font-mono">
            {windowCount.toLocaleString('vi-VN')} phiên (~{(windowCount / 250).toFixed(1)} năm)
          </span>
        </div>

        {/* Preset Duration Buttons */}
        <div className="flex flex-wrap items-center gap-1 bg-white p-0.5 rounded-lg border border-gray-200 self-start lg:self-auto">
          {presets.map((p) => {
            const targetLen = p.val === 'all' ? total : Math.round(Number(p.val) * 250);
            const isActive =
              p.val === 'all'
                ? startIdx === 0 && endIdx === total - 1
                : Math.abs(windowCount - targetLen) < 15;
            return (
              <button
                key={p.label}
                type="button"
                onClick={() => applyPreset(p.val)}
                className={`px-2.5 py-1 text-xs font-medium rounded-md transition-colors cursor-pointer ${
                  isActive
                    ? 'bg-blue-600 text-white font-semibold'
                    : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
                }`}
              >
                {p.label}
              </button>
            );
          })}
        </div>
      </div>

      {/* Row 2: Ultra-Smooth Interactive Draggable Price-Preview Brush */}
      <div className="space-y-1 pt-1">
        <div
          ref={trackRef}
          onPointerDown={handleTrackPointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={endDrag}
          onPointerCancel={endDrag}
          onDoubleClick={() => onChange([0, total - 1])}
          className="relative h-14 bg-white rounded-lg border border-gray-200 overflow-visible cursor-pointer touch-none"
        >
          {/* Floating live readout while dragging */}
          {dragMode && (
            <div
              className="absolute -top-7 z-30 -translate-x-1/2 px-2 py-0.5 rounded bg-gray-900 text-white text-[10px] font-mono whitespace-nowrap pointer-events-none shadow-sm"
              style={{ left: `${Math.min(88, Math.max(12, leftPct + widthPct / 2))}%` }}
            >
              {candles[startIdx]?.date} → {candles[endIdx]?.date}
            </div>
          )}

          {/* Full-history background sparkline */}
          <div className="absolute inset-0 rounded-lg overflow-hidden pointer-events-none">
            <svg viewBox="0 0 1000 48" preserveAspectRatio="none" className="w-full h-full">
              {bgArea && <path d={bgArea} fill="#e2e8f0" fillOpacity={0.35} />}
              {bgPath && (
                <path
                  d={bgPath}
                  fill="none"
                  stroke="#94a3b8"
                  strokeWidth={1.3}
                  vectorEffect="non-scaling-stroke"
                />
              )}
            </svg>

            {/* Dimmed unselected masks */}
            <div
              className="absolute top-0 bottom-0 left-0 bg-gray-100/75"
              style={{ width: `${leftPct}%` }}
            />
            <div
              className="absolute top-0 bottom-0 right-0 bg-gray-100/75"
              style={{ width: `${Math.max(0, 100 - rightPct)}%` }}
            />
          </div>

          {/* Active Draggable Window (pan region) */}
          <div
            onPointerDown={(e) => beginDrag('pan', e)}
            onPointerMove={handlePointerMove}
            onPointerUp={endDrag}
            onPointerCancel={endDrag}
            title="Giữ và kéo sang trái/phải để trượt khung thời gian"
            className={`absolute top-0 bottom-0 z-10 border-y-2 border-blue-600 bg-blue-600/12 ${
              dragMode === 'pan' ? 'cursor-grabbing bg-blue-600/20' : 'cursor-grab hover:bg-blue-600/16'
            }`}
            style={{
              left: `${leftPct}%`,
              width: `${widthPct}%`,
              minWidth: '14px',
            }}
          >
            {/* Top drag pill (makes even narrow 3-month windows effortless to grab and pan) */}
            <div className="absolute -top-2 left-1/2 -translate-x-1/2 h-3.5 px-2 rounded-full bg-blue-600 flex items-center justify-center gap-0.5 shadow-xs">
              <span className="w-0.5 h-1.5 rounded-full bg-white/90" />
              <span className="w-0.5 h-1.5 rounded-full bg-white/90" />
              <span className="w-0.5 h-1.5 rounded-full bg-white/90" />
            </div>
          </div>

          {/* Left Resize Handle (offset outward so it never blocks panning on narrow windows) */}
          <div
            onPointerDown={(e) => beginDrag('left', e)}
            onPointerMove={handlePointerMove}
            onPointerUp={endDrag}
            onPointerCancel={endDrag}
            title="Kéo để thay đổi ngày bắt đầu"
            className="absolute top-0 bottom-0 z-20 w-5 -translate-x-[75%] flex items-center justify-center cursor-ew-resize group"
            style={{ left: `${leftPct}%` }}
          >
            <div
              className={`w-2.5 h-8 rounded-full border flex items-center justify-center shadow-xs ${
                dragMode === 'left'
                  ? 'bg-blue-600 border-blue-700'
                  : 'bg-white border-blue-600 group-hover:bg-blue-50'
              }`}
            >
              <span
                className={`w-0.5 h-3.5 rounded-full ${
                  dragMode === 'left' ? 'bg-white' : 'bg-blue-600'
                }`}
              />
            </div>
          </div>

          {/* Right Resize Handle (offset outward so it never blocks panning on narrow windows) */}
          <div
            onPointerDown={(e) => beginDrag('right', e)}
            onPointerMove={handlePointerMove}
            onPointerUp={endDrag}
            onPointerCancel={endDrag}
            title="Kéo để thay đổi ngày kết thúc"
            className="absolute top-0 bottom-0 z-20 w-5 -translate-x-[25%] flex items-center justify-center cursor-ew-resize group"
            style={{ left: `${rightPct}%` }}
          >
            <div
              className={`w-2.5 h-8 rounded-full border flex items-center justify-center shadow-xs ${
                dragMode === 'right'
                  ? 'bg-blue-600 border-blue-700'
                  : 'bg-white border-blue-600 group-hover:bg-blue-50'
              }`}
            >
              <span
                className={`w-0.5 h-3.5 rounded-full ${
                  dragMode === 'right' ? 'bg-white' : 'bg-blue-600'
                }`}
              />
            </div>
          </div>
        </div>

        {/* Year Axis Ticks */}
        <div className="relative h-4 text-[10px] font-mono text-gray-400">
          {yearTicks.map((t) => (
            <span
              key={t.label}
              className="absolute -translate-x-1/2"
              style={{ left: `${t.pct}%` }}
            >
              {t.label}
            </span>
          ))}
        </div>
      </div>

      {/* Row 3: Step Pan Buttons & Hint */}
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            disabled={isAtStart}
            onClick={() => panBy(-1)}
            className="px-2.5 py-1 bg-white hover:bg-gray-100 disabled:opacity-40 disabled:pointer-events-none border border-gray-200 rounded-lg text-gray-700 font-medium transition-colors inline-flex items-center gap-1 cursor-pointer"
            title="Trượt khung thời gian lùi về quá khứ"
          >
            <ChevronLeft className="w-3.5 h-3.5" />
            <span>Lùi kỳ</span>
          </button>
          <button
            type="button"
            disabled={isAtEnd}
            onClick={() => panBy(1)}
            className="px-2.5 py-1 bg-white hover:bg-gray-100 disabled:opacity-40 disabled:pointer-events-none border border-gray-200 rounded-lg text-gray-700 font-medium transition-colors inline-flex items-center gap-1 cursor-pointer"
            title="Trượt khung thời gian tiến về hiện tại"
          >
            <span>Tiến kỳ</span>
            <ChevronRight className="w-3.5 h-3.5" />
          </button>
        </div>

        <span className="hidden md:inline text-[11px] text-gray-400">
          Kéo vùng xanh để trượt · Kéo 2 chốt trái/phải để phóng to/thu nhỏ · Nhấp đúp để xem toàn bộ
        </span>

        <button
          type="button"
          disabled={isAtEnd}
          onClick={() => {
            const len = endIdx - startIdx;
            onChange([Math.max(0, total - 1 - len), total - 1]);
          }}
          className="px-2.5 py-1 bg-blue-50 hover:bg-blue-100 disabled:opacity-40 disabled:pointer-events-none text-blue-700 border border-blue-200 rounded-lg font-medium transition-colors cursor-pointer"
          title="Đưa khung nhìn về phiên giao dịch mới nhất"
        >
          Về mới nhất →
        </button>
      </div>
    </div>
  );
});

export default TimelineBrush;
