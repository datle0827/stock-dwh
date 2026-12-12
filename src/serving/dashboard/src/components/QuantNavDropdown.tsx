'use client';

import React, { useState, useRef, useEffect } from 'react';
import Link from 'next/link';
import { SlidersHorizontal, ChevronDown, LineChart, Grid3X3, Radar, Check } from 'lucide-react';

export type QuantTabId = 'backtest' | 'matrix' | 'screener';

const QUANT_MENU_ITEMS: {
  id: QuantTabId;
  label: string;
  desc: string;
  Icon: React.ComponentType<{ className?: string }>;
}[] = [
  {
    id: 'backtest',
    label: 'Biểu đồ & Kiểm định',
    desc: 'Kiểm thử cổ phiếu & tùy chỉnh tham số',
    Icon: LineChart,
  },
  {
    id: 'matrix',
    label: 'Ma trận đối đầu',
    desc: 'So sánh 5 chỉ báo kỹ thuật trên rổ cổ phiếu',
    Icon: Grid3X3,
  },
  {
    id: 'screener',
    label: 'Quét tín hiệu',
    desc: 'Lọc điểm Mua / Bán & đồng thuận',
    Icon: Radar,
  },
];

interface QuantNavDropdownProps {
  isActivePage?: boolean;
  activeTab?: QuantTabId;
  onSelectTab?: (tab: QuantTabId) => void;
}

export default function QuantNavDropdown({
  isActivePage = false,
  activeTab,
  onSelectTab,
}: QuantNavDropdownProps) {
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!open) return;
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpen(false);
    };
    document.addEventListener('mousedown', handleClickOutside);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [open]);

  return (
    <div ref={containerRef} className="relative">
      <button
        type="button"
        aria-expanded={open}
        aria-haspopup="menu"
        onClick={() => setOpen((v) => !v)}
        className={`py-5 border-b-2 transition-colors flex items-center gap-1.5 whitespace-nowrap cursor-pointer focus:outline-none ${
          isActivePage
            ? 'text-blue-600 border-blue-600 font-semibold'
            : 'text-gray-500 hover:text-gray-900 border-transparent font-medium'
        }`}
      >
        <SlidersHorizontal className={`w-4 h-4 ${isActivePage ? 'text-blue-600' : 'text-gray-400'}`} />
        <span>Chỉ báo Kỹ thuật</span>
        <ChevronDown
          className={`w-3.5 h-3.5 transition-transform duration-150 ${
            open ? 'rotate-180' : ''
          } ${isActivePage ? 'text-blue-600' : 'text-gray-400'}`}
        />
      </button>

      {open && (
        <div
          role="menu"
          aria-label="Menu Chỉ báo Kỹ thuật"
          className="absolute right-0 xl:left-0 xl:right-auto top-full mt-1 w-64 bg-white border border-gray-200 rounded-xl shadow-lg py-1.5 z-50"
        >
          {QUANT_MENU_ITEMS.map(({ id, label, desc, Icon }) => {
            const isCurrent = isActivePage && activeTab === id;
            const itemClass = `w-full px-3.5 py-2.5 text-left flex items-start gap-2.5 transition-colors cursor-pointer ${
              isCurrent
                ? 'bg-blue-50/80 text-blue-700'
                : 'text-gray-700 hover:bg-gray-50 hover:text-gray-900'
            }`;

            const inner = (
              <>
                <Icon className={`w-4 h-4 mt-0.5 shrink-0 ${isCurrent ? 'text-blue-600' : 'text-gray-400'}`} />
                <div className="min-w-0 flex-1">
                  <div className={`text-[13px] leading-snug ${isCurrent ? 'font-semibold text-blue-700' : 'font-medium text-gray-800'}`}>
                    {label}
                  </div>
                  <div className="text-[11px] text-gray-500 leading-snug mt-0.5">
                    {desc}
                  </div>
                </div>
                {isCurrent && <Check className="w-3.5 h-3.5 text-blue-600 mt-1 shrink-0" />}
              </>
            );

            if (onSelectTab) {
              return (
                <button
                  key={id}
                  type="button"
                  role="menuitem"
                  onClick={() => {
                    onSelectTab(id);
                    setOpen(false);
                  }}
                  className={itemClass}
                >
                  {inner}
                </button>
              );
            }

            return (
              <Link
                key={id}
                href={`/quant?tab=${id}`}
                role="menuitem"
                onClick={() => setOpen(false)}
                className={itemClass}
              >
                {inner}
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}
