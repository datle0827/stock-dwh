"use client";

import React, { useState, useEffect, useCallback, useTransition, useRef } from 'react';
import Link from 'next/link';
import QuantNavDropdown from '../../components/QuantNavDropdown';
import {
  Search,
  Newspaper,
  BookOpen,
  Calendar,
  ExternalLink,
  ArrowRight,
  ArrowLeft,
  ChevronLeft,
  ChevronRight,
  ChevronsLeft,
  ChevronsRight,
  X,
  BarChart2,
  Filter,
  RefreshCw,
  Tag,
  Building2,
  TrendingUp,
  Layers,
  Check,
  FileText,
  FileDown,
  Eye,
  ShieldCheck,
  FolderOpen,
  Download,
  SlidersHorizontal,
  FileCheck,
  Archive,
  Globe,
  TrendingDown,
  Minus,
  Activity
} from 'lucide-react';

// ── TYPES ───────────────────────────────────────────────────────────────────

export interface PriceImpactTimelinePoint {
  date_key: number;
  date: string;
  full_date: string;
  close: number;
  volume: number;
  offset: number;
  change_pct: number;
  is_event: boolean;
}

export interface TickerPriceImpact {
  ticker: string;
  base_price: number;
  base_date: number;
  t0_price: number;
  t0_date: number;
  chg_t0: number;
  chg_t1?: number | null;
  chg_t3?: number | null;
  chg_t5?: number | null;
  vol_t0: number;
  vol_surge: number;
  verdict: string;
  tone: 'bullish_strong' | 'bullish' | 'bearish_strong' | 'bearish' | 'neutral';
  timeline?: PriceImpactTimelinePoint[];
}

interface NewsItem {
  id: string;
  title: string;
  summary: string;
  source: string;
  raw_source: string;
  url: string;
  published_at: string;
  image_url: string;
  category: string;
  tickers: string[];
  raw_file_path?: string;
  full_text?: string;
  price_impacts?: Record<string, TickerPriceImpact>;
}

interface DocumentItem {
  id: string;
  ticker: string;
  title: string;
  source: string;
  category: string;
  info_type: string;
  doc_type: string;
  doc_type_label: string;
  fiscal_year: number | null;
  fiscal_period: string;
  fiscal_period_label: string;
  is_consolidated: boolean;
  is_audited: boolean;
  published_at: string;
  url: string;
  payload_path?: string;
}

const splitTextIntoParagraphs = (text?: string): string[] => {
  if (!text) return [];
  if (text.includes('\n')) {
    const lines = text.split(/\n+/).map(p => p.trim()).filter(p => p.length > 0);
    if (lines.length > 1) return lines;
  }
  // Do not split decimal/thousand separators like "1.000"
  const sentences = text.match(/(?:[^.!?]|(?<=\d)\.(?=\d)|[!?](?!\s|$)|\.(?!\s|$))+[.!?]*(?:\s+|$)/g) || [text];
  const paragraphs: string[] = [];
  let current = '';

  for (const s of sentences) {
    const trimmed = s.trim();
    if (!trimmed) continue;
    if ((current + ' ' + trimmed).length > 350 && current.length > 120) {
      paragraphs.push(current.trim());
      current = trimmed;
    } else {
      current += (current ? ' ' : '') + trimmed;
    }
  }
  if (current.trim()) {
    paragraphs.push(current.trim());
  }
  return paragraphs.length > 0 ? paragraphs : [text];
};

const getDocFileInfo = (url?: string) => {
  if (!url) return { ext: 'PDF', isPdf: true, isArchive: false, isOffice: false, badgeClass: 'bg-red-50 text-red-700 border-red-200', label: 'PDF' };
  const cleanUrl = url.split('?')[0].toLowerCase();
  if (cleanUrl.endsWith('.zip') || cleanUrl.endsWith('.rar') || cleanUrl.endsWith('.7z')) {
    const ext = cleanUrl.endsWith('.rar') ? 'RAR' : 'ZIP';
    return {
      ext,
      isPdf: false,
      isArchive: true,
      isOffice: false,
      badgeClass: 'bg-amber-50 text-amber-700 border-amber-200',
      label: ext === 'RAR' ? 'TỆP NÉN RAR' : 'TỆP NÉN ZIP'
    };
  }
  if (cleanUrl.endsWith('.doc') || cleanUrl.endsWith('.docx')) {
    return {
      ext: 'DOC',
      isPdf: false,
      isArchive: false,
      isOffice: true,
      badgeClass: 'bg-blue-50 text-blue-700 border-blue-200',
      label: 'WORD DOC'
    };
  }
  if (cleanUrl.endsWith('.xls') || cleanUrl.endsWith('.xlsx')) {
    return {
      ext: 'EXCEL',
      isPdf: false,
      isArchive: false,
      isOffice: true,
      badgeClass: 'bg-emerald-50 text-emerald-700 border-emerald-200',
      label: 'EXCEL'
    };
  }
  return {
    ext: 'PDF',
    isPdf: true,
    isArchive: false,
    isOffice: false,
    badgeClass: 'bg-red-50 text-red-700 border-red-200',
    label: 'PDF'
  };
};

const cleanNewsText = (text?: string): string => {
  if (!text) return '';
  let t = text.replace(/^[A-Z0-9&/,\s]+:\s*Giá hiện tại\s*Thay đổi\s*Xem hồ sơ doanh nghiệp\s*/i, '');
  t = t.replace(/^(?:TIN MỚI|TIN NHANH|TIN VẮN|TIN NÓNG)\s*[-:–•]?\s*/i, '');
  t = t.replace(/(?:^|\s)[^\s|]+(?:\s+[^\s|]+){0,3}\s*\|\s*\d{2}[-/]\d{2}[-/]\d{4}(?:\s*-\s*\d{1,2}:\d{2}(?:\s*[AP]M)?)?\s*\|\s*[^|]{2,40}?\s*Chia sẻ\s*/gi, ' ');
  t = t.replace(/\bNgày(?:\s+\d{1,2}){5,31}\s+Tháng\b[\s\S]*$/i, '');
  return t.replace(/\s+/g, ' ').trim();
};

const isRecentNews = (publishedAtStr?: string): boolean => {
  if (!publishedAtStr) return false;
  try {
    const pubTime = new Date(publishedAtStr).getTime();
    if (isNaN(pubTime)) return false;
    const diffDays = (Date.now() - pubTime) / (1000 * 60 * 60 * 24);
    return diffDays >= 0 && diffDays <= 14;
  } catch {
    return false;
  }
};

const getArticleFormattedContent = (title?: string, summary?: string, fullText?: string) => {
  const t = cleanNewsText(title || '').trim();
  const s = cleanNewsText(summary || '').trim();
  let body = cleanNewsText(fullText || '').trim();

  if (!body) {
    return { sapo: s, paragraphs: [] };
  }

  // 1. Bỏ tiêu đề bị lặp ở đầu nội dung (nếu có)
  if (t && body.toLowerCase().startsWith(t.toLowerCase())) {
    body = body.slice(t.length).trim();
  }

  // 2. Tách sapo (đoạn dẫn dắt/tóm tắt)
  let sapo = s;
  if (s && body) {
    const sNorm = s.toLowerCase().replace(/['"“”«»\s]+/g, ' ').trim();
    const bNorm = body.toLowerCase().replace(/['"“”«»\s]+/g, ' ').trim();
    
    // Nếu body và s hoàn toàn giống nhau hoặc body chỉ là một phần lặp lại của s
    if (sNorm === bNorm || sNorm.includes(bNorm)) {
      sapo = s;
      body = '';
    } else if (bNorm.startsWith(sNorm)) {
      sapo = s;
      body = body.slice(s.length).replace(/^[:\s\-–—]+/, '').trim();
    }
  }

  // 3. Tách các đoạn văn còn lại
  const rawParas = splitTextIntoParagraphs(body);
  const paragraphs = rawParas.map(p => cleanNewsText(p)).filter(p => {
    const pt = p.trim().toLowerCase();
    return pt !== t.toLowerCase() && pt !== s.toLowerCase() && pt.length > 0;
  });

  return { sapo, paragraphs };
};

interface PaginationData {
  page: number;
  pageSize: number;
  totalItems: number;
  totalPages: number;
}

interface SourceItem {
  name: string;
  count: number;
}

interface TopTickerItem {
  ticker: string;
  count: number;
}

interface DocTypeItem {
  code: string;
  label: string;
  count: number;
}

interface YearItem {
  year: number;
  count: number;
}

interface PeriodItem {
  code: string;
  label: string;
  count: number;
}

// Sentiment detection helper based on Vietnamese stock keywords
const detectSentiment = (title: string, summary: string): { label: string; badge: string } => {
  const text = (title + ' ' + summary).toLowerCase();
  const posKeywords = ['lãi', 'tăng trưởng', 'kỷ lục', 'vượt kế hoạch', 'bứt phá', 'khởi sắc', 'cổ tức tiền mặt', 'mua ròng', 'tích cực', 'tăng mạnh'];
  const negKeywords = ['lỗ', 'giảm', 'lao dốc', 'thua lỗ', 'sụt giảm', 'khó khăn', 'bán ròng', 'cảnh báo', 'vi phạm', 'đình chỉ', 'hủy niêm yết'];

  let posScore = 0;
  let negScore = 0;
  posKeywords.forEach(k => { if (text.includes(k)) posScore++; });
  negKeywords.forEach(k => { if (text.includes(k)) negScore++; });

  if (posScore > negScore) {
    return { label: 'Tích cực', badge: 'bg-emerald-50 text-emerald-700 border-emerald-200' };
  } else if (negScore > posScore) {
    return { label: 'Thận trọng', badge: 'bg-rose-50 text-rose-700 border-rose-200' };
  }
  return { label: 'Trung lập', badge: 'bg-gray-50 text-gray-600 border-gray-200' };
};

// ── SOURCE LOGO COMPONENT (DÙNG ẢNH LOGO THẬT) ─────────────────────────────
const SourceLogo = ({ source, className = '' }: { source?: string; className?: string }) => {
  const s = (source || '').trim().toLowerCase();

  if (s.includes('cafef')) {
    return (
      <div className={`inline-flex items-center justify-center bg-white/95 backdrop-blur-md px-2 py-0.5 rounded-lg shadow-sm border border-gray-200/90 h-7 select-none ${className}`}>
        <img
          src="/logos/cafef.png"
          alt="CafeF"
          className="h-4 w-auto object-contain"
        />
      </div>
    );
  }

  if (s.includes('vietstock')) {
    return (
      <div className={`inline-flex items-center justify-center bg-white/95 backdrop-blur-md px-2 py-0.5 rounded-lg shadow-sm border border-gray-200/90 h-7 select-none ${className}`}>
        <img
          src="/logos/vietstock.png"
          alt="Vietstock"
          className="h-4.5 w-auto object-contain"
        />
      </div>
    );
  }

  if (s.includes('vnexpress') || s.includes('vne')) {
    return (
      <div className={`inline-flex items-center justify-center bg-white/95 backdrop-blur-md px-2 py-0.5 rounded-lg shadow-sm border border-gray-200/90 h-7 select-none ${className}`}>
        <img
          src="/logos/vnexpress.svg"
          alt="VnExpress"
          className="h-3.5 w-auto object-contain"
        />
      </div>
    );
  }

  return (
    <div className={`inline-flex items-center gap-1.5 bg-slate-900 text-white px-2.5 py-1 rounded-lg shadow-sm border border-slate-700 text-[11px] font-bold h-7 select-none ${className}`}>
      <Globe className="w-3.5 h-3.5 text-blue-400" />
      <span>{source || 'TIN TỨC'}</span>
    </div>
  );
};

const formatNewsDate = (dateStr?: string) => {
  if (!dateStr) return '';
  try {
    const d = new Date(dateStr);
    if (isNaN(d.getTime())) return String(dateStr).slice(0, 10);
    return `${String(d.getDate()).padStart(2, '0')}/${String(d.getMonth() + 1).padStart(2, '0')}/${d.getFullYear()}`;
  } catch {
    return String(dateStr).slice(0, 10);
  }
};

// ── TICKER PRICE IMPACT HOVER CHIP & FLOATING ANALYSIS CARD ────────────────
const TickerImpactHoverChip = ({
  ticker,
  impact,
  publishedAt,
  isModalLink = false,
}: {
  ticker: string;
  impact?: TickerPriceImpact;
  publishedAt?: string;
  isModalLink?: boolean;
}) => {
  const [isOpen, setIsOpen] = useState(false);
  const timeoutRef = useRef<NodeJS.Timeout | null>(null);

  const handleMouseEnter = () => {
    if (timeoutRef.current) clearTimeout(timeoutRef.current);
    setIsOpen(true);
  };

  const handleMouseLeave = () => {
    timeoutRef.current = setTimeout(() => {
      setIsOpen(false);
    }, 220);
  };

  const chg = impact ? (impact.chg_t3 ?? impact.chg_t0) : null;
  const isPos = chg !== null && chg > 0;
  const isNeg = chg !== null && chg < 0;

  // Tọa độ biểu đồ SVG mini
  const timeline = impact?.timeline || [];
  let minPct = 0;
  let maxPct = 0;
  if (timeline.length > 0) {
    minPct = Math.min(...timeline.map((p) => p.change_pct));
    maxPct = Math.max(...timeline.map((p) => p.change_pct));
  }
  const padPct = Math.max(1.8, (maxPct - minPct) * 0.2);
  const yMin = Math.min(0, minPct - padPct);
  const yMax = Math.max(0, maxPct + padPct);
  const yRange = yMax - yMin || 1;

  const svgW = 360;
  const svgH = 115;
  const padL = 38;
  const padR = 25;
  const padT = 16;
  const padB = 24;
  const plotW = svgW - padL - padR;
  const plotH = svgH - padT - padB;

  const points = timeline.map((pt, idx) => {
    const x = padL + (timeline.length > 1 ? (idx / (timeline.length - 1)) * plotW : plotW / 2);
    const y = padT + plotH - ((pt.change_pct - yMin) / yRange) * plotH;
    return { ...pt, x, y };
  });

  const polylineStr = points.map((p) => `${p.x},${p.y}`).join(' ');
  const zeroY = padT + plotH - ((0 - yMin) / yRange) * plotH;

  let areaPath = '';
  if (points.length > 0) {
    const firstX = points[0].x;
    const lastX = points[points.length - 1].x;
    areaPath =
      `M ${points[0].x},${points[0].y} ` +
      points.slice(1).map((p) => `L ${p.x},${p.y}`).join(' ') +
      ` L ${lastX},${zeroY} L ${firstX},${zeroY} Z`;
  }

  const strokeColor = isPos ? '#10b981' : isNeg ? '#f43f5e' : '#3b82f6';
  const fillColor = isPos ? '#10b981' : isNeg ? '#f43f5e' : '#3b82f6';

  return (
    <div
      className="relative inline-block"
      onMouseEnter={handleMouseEnter}
      onMouseLeave={handleMouseLeave}
      onClick={(e) => e.stopPropagation()}
    >
      {/* Trigger Pill (Gộp mã cổ phiếu & biến động giá vào 1 khung duy nhất) */}
      {isModalLink ? (
        <Link
          href={`/?ticker=${ticker}`}
          className={`text-xs font-bold px-2.5 py-1 rounded-lg transition-colors inline-flex items-center gap-1.5 shadow-2xs border ${
            isPos
              ? 'bg-emerald-50 text-emerald-800 border-emerald-200 hover:bg-emerald-100'
              : isNeg
              ? 'bg-rose-50 text-rose-800 border-rose-200 hover:bg-rose-100'
              : 'bg-blue-50 text-blue-700 border-blue-200 hover:bg-blue-100'
          }`}
        >
          <span>#{ticker}</span>
          {chg !== null && (
            <span className={`text-[10px] font-black ${isPos ? 'text-emerald-700' : isNeg ? 'text-rose-700' : 'text-gray-600'}`}>
              {isPos ? '▲ +' : isNeg ? '▼ ' : '• '}{Math.abs(chg)}%
            </span>
          )}
          <TrendingUp className="w-3 h-3 opacity-70" />
        </Link>
      ) : (
        <div className="inline-flex items-center cursor-pointer select-none">
          <span
            className={`font-bold px-2 py-0.5 rounded text-[10px] border transition-colors inline-flex items-center gap-1.5 shadow-2xs ${
              isPos
                ? 'bg-emerald-50 text-emerald-800 border-emerald-200 hover:bg-emerald-100'
                : isNeg
                ? 'bg-rose-50 text-rose-800 border-rose-200 hover:bg-rose-100'
                : 'bg-blue-50 text-blue-700 border-blue-200 hover:bg-blue-100'
            }`}
          >
            <span>#{ticker}</span>
            {chg !== null && (
              <span className={`font-black ${isPos ? 'text-emerald-700' : isNeg ? 'text-rose-700' : 'text-gray-600'}`}>
                {isPos ? '▲ +' : isNeg ? '▼ ' : '• '}{Math.abs(chg)}%
              </span>
            )}
            <TrendingUp className="w-2.5 h-2.5 opacity-60" />
          </span>
        </div>
      )}

      {/* Floating Price Impact Analysis Card on Hover */}
      {isOpen && (
        <div
          className="absolute z-50 bottom-full left-0 mb-2 w-84 sm:w-96 bg-white/98 backdrop-blur-md rounded-2xl shadow-2xl border border-gray-200 p-4 text-xs space-y-3 pointer-events-auto transition-all animate-in fade-in zoom-in-95 duration-150"
          style={{ minWidth: '350px', maxWidth: '420px' }}
          onMouseEnter={handleMouseEnter}
          onMouseLeave={handleMouseLeave}
          onClick={(e) => e.stopPropagation()}
        >
          {/* Header */}
          <div className="flex items-center justify-between border-b border-gray-100 pb-2.5">
            <div className="flex items-center gap-2">
              <span className="text-sm font-black text-blue-700 bg-blue-50 px-2.5 py-0.5 rounded-lg border border-blue-200">
                #{ticker}
              </span>
              <div>
                <div className="font-bold text-gray-900 text-xs flex items-center gap-1">
                  <Activity className="w-3.5 h-3.5 text-blue-600" />
                  <span>Phản ứng thị giá quanh tin</span>
                </div>
                <div className="text-[10px] text-gray-400">
                  {publishedAt ? `Ngày ra tin: ${formatNewsDate(publishedAt)}` : 'Dữ liệu giao dịch thực tế'}
                </div>
              </div>
            </div>

            {impact?.vol_surge && impact.vol_surge > 1.2 && (
              <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-50 text-amber-800 border border-amber-200 shadow-2xs">
                Vol {impact.vol_surge}x
              </span>
            )}
          </div>

          {/* Verdict Banner */}
          {impact ? (
            <>
              <div
                className={`p-2.5 rounded-xl border flex items-center justify-between gap-2 text-[11px] shadow-2xs ${
                  impact.tone?.includes('bullish')
                    ? 'bg-emerald-50/90 border-emerald-200 text-emerald-950'
                    : impact.tone?.includes('bearish')
                    ? 'bg-rose-50/90 border-rose-200 text-rose-950'
                    : 'bg-gray-50 border-gray-200 text-gray-900'
                }`}
              >
                <span className="font-bold flex items-center gap-1.5">
                  {impact.tone?.includes('bullish') ? (
                    <TrendingUp className="w-3.5 h-3.5 text-emerald-600 shrink-0" />
                  ) : impact.tone?.includes('bearish') ? (
                    <TrendingDown className="w-3.5 h-3.5 text-rose-600 shrink-0" />
                  ) : (
                    <Activity className="w-3.5 h-3.5 text-gray-500 shrink-0" />
                  )}
                  <span>{impact.verdict || 'Biến động bình thường'}</span>
                </span>
              </div>

              {/* 4 Metric Cards */}
              <div className="grid grid-cols-4 gap-1.5 text-center">
                <div className="p-2 bg-gray-50/90 border border-gray-200/80 rounded-xl">
                  <div className="text-[9px] text-gray-500 font-medium">T-1 (Gốc)</div>
                  <div className="text-[11px] font-black text-gray-900 mt-0.5">
                    {impact.base_price?.toLocaleString('vi-VN')}
                  </div>
                  <div className="text-[8px] text-gray-400">Tham chiếu</div>
                </div>

                <div className="p-2 bg-gray-50/90 border border-gray-200/80 rounded-xl">
                  <div className="text-[9px] text-gray-500 font-medium">T0 (Ra tin)</div>
                  <div
                    className={`text-[11px] font-black mt-0.5 ${
                      impact.chg_t0 > 0 ? 'text-emerald-600' : impact.chg_t0 < 0 ? 'text-rose-600' : 'text-gray-800'
                    }`}
                  >
                    {impact.chg_t0 > 0 ? '▲ +' : impact.chg_t0 < 0 ? '▼ ' : ''}{impact.chg_t0}%
                  </div>
                  <div className="text-[8px] text-gray-400">Phiên T0</div>
                </div>

                <div className="p-2 bg-gray-50/90 border border-gray-200/80 rounded-xl">
                  <div className="text-[9px] text-gray-500 font-medium">T+3 (Hàng về)</div>
                  <div
                    className={`text-[11px] font-black mt-0.5 ${
                      impact.chg_t3 !== undefined && impact.chg_t3 !== null
                        ? impact.chg_t3 > 0
                          ? 'text-emerald-600'
                          : impact.chg_t3 < 0
                          ? 'text-rose-600'
                          : 'text-gray-800'
                        : 'text-gray-400'
                    }`}
                  >
                    {impact.chg_t3 !== undefined && impact.chg_t3 !== null
                      ? `${impact.chg_t3 > 0 ? '+' : ''}${impact.chg_t3}%`
                      : '—'}
                  </div>
                  <div className="text-[8px] text-gray-400">Chu kỳ T+3</div>
                </div>

                <div className="p-2 bg-gray-50/90 border border-gray-200/80 rounded-xl">
                  <div className="text-[9px] text-gray-500 font-medium">T+5 (1 tuần)</div>
                  <div
                    className={`text-[11px] font-black mt-0.5 ${
                      impact.chg_t5 !== undefined && impact.chg_t5 !== null
                        ? impact.chg_t5 > 0
                          ? 'text-emerald-600'
                          : impact.chg_t5 < 0
                          ? 'text-rose-600'
                          : 'text-gray-800'
                        : 'text-gray-400'
                    }`}
                  >
                    {impact.chg_t5 !== undefined && impact.chg_t5 !== null
                      ? `${impact.chg_t5 > 0 ? '+' : ''}${impact.chg_t5}%`
                      : '—'}
                  </div>
                  <div className="text-[8px] text-gray-400">Hiệu ứng tuần</div>
                </div>
              </div>

              {/* SVG Timeline Sparkline Chart */}
              {timeline.length > 0 && (
                <div className="bg-gray-50/80 rounded-xl p-2.5 border border-gray-200/80 space-y-1">
                  <div className="flex items-center justify-between text-[10px] text-gray-500 mb-1">
                    <span className="font-semibold text-gray-700 flex items-center gap-1">
                      <TrendingUp className="w-3 h-3 text-blue-600" />
                      Đường diễn biến giá ({timeline.length} phiên)
                    </span>
                    <span className="text-[9px] text-blue-600 font-bold bg-blue-50 px-1.5 py-0.5 rounded border border-blue-200">
                      Phiên T0
                    </span>
                  </div>

                  <svg viewBox={`0 0 ${svgW} ${svgH}`} className="w-full h-24 select-none">
                    <defs>
                      <linearGradient id={`sparkGrad-${ticker}`} x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stopColor={fillColor} stopOpacity="0.25" />
                        <stop offset="100%" stopColor={fillColor} stopOpacity="0.0" />
                      </linearGradient>
                    </defs>

                    {/* Zero Reference line */}
                    <line
                      x1={padL}
                      y1={zeroY}
                      x2={svgW - padR}
                      y2={zeroY}
                      stroke="#94a3b8"
                      strokeWidth="1"
                      strokeDasharray="3 3"
                    />
                    <text x={padL - 4} y={zeroY + 3} textAnchor="end" fontSize="8" fill="#64748b" fontWeight="bold">
                      0%
                    </text>

                    {/* Shaded Area */}
                    {areaPath && <path d={areaPath} fill={`url(#sparkGrad-${ticker})`} />}

                    {/* Event T0 indicator */}
                    {points.map((p) => {
                      if (!p.is_event) return null;
                      return (
                        <g key={`evt-${p.date_key}`}>
                          <line
                            x1={p.x}
                            y1={padT}
                            x2={p.x}
                            y2={svgH - padB}
                            stroke="#2563eb"
                            strokeWidth="1.5"
                            strokeDasharray="2 2"
                          />
                          <circle cx={p.x} cy={p.y} r={4.5} fill="#2563eb" stroke="#fff" strokeWidth={2} />
                        </g>
                      );
                    })}

                    {/* Line Chart */}
                    <polyline
                      fill="none"
                      stroke={strokeColor}
                      strokeWidth="2.2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      points={polylineStr}
                    />

                    {/* Node points */}
                    {points.map((p) => (
                      <g key={`pt-${p.date_key}`}>
                        <circle
                          cx={p.x}
                          cy={p.y}
                          r={p.is_event ? 4 : 2.5}
                          fill={p.is_event ? '#2563eb' : strokeColor}
                          stroke="#ffffff"
                          strokeWidth={1}
                        />
                        <text
                          x={p.x}
                          y={svgH - 8}
                          textAnchor="middle"
                          fontSize="8"
                          fontWeight={p.is_event ? 'bold' : 'normal'}
                          fill={p.is_event ? '#1d4ed8' : '#64748b'}
                        >
                          {p.offset === 0 ? 'T0' : p.offset > 0 ? `+${p.offset}` : `${p.offset}`}
                        </text>
                      </g>
                    ))}
                  </svg>
                </div>
              )}
            </>
          ) : (
            <div className="py-4 text-center text-gray-400 text-xs">
              Đang phân tích tác động giá mã #{ticker}...
            </div>
          )}

          {/* Action Link Footer */}
          <div className="pt-2 border-t border-gray-100 flex items-center justify-between">
            <Link
              href={`/?ticker=${ticker}`}
              className="text-[11px] font-bold text-blue-600 hover:text-blue-800 flex items-center gap-1 transition"
            >
              <span>Xem phân tích kỹ thuật #{ticker}</span>
              <ExternalLink className="w-3 h-3" />
            </Link>
          </div>
        </div>
      )}
    </div>
  );
};

export default function NewsSearchPage() {
  // Mode: 'news' (Tin tức thị trường) hoặc 'document' (Tài liệu & Báo cáo PDF)
  const [searchMode, setSearchMode] = useState<'news' | 'document'>('news');

  // News state
  const [news, setNews] = useState<NewsItem[]>([]);
  const [sources, setSources] = useState<SourceItem[]>([]);

  // Documents state
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [docTypes, setDocTypes] = useState<DocTypeItem[]>([]);
  const [availableYears, setAvailableYears] = useState<YearItem[]>([]);
  const [availablePeriods, setAvailablePeriods] = useState<PeriodItem[]>([]);

  // Common pagination & ticker
  const [pagination, setPagination] = useState<PaginationData>({
    page: 1,
    pageSize: 12,
    totalItems: 0,
    totalPages: 1
  });
  const [topTickers, setTopTickers] = useState<TopTickerItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [fetchError, setFetchError] = useState<string | null>(null);

  // Common filters state (cố định 12 mục / trang)
  const [searchQuery, setSearchQuery] = useState('');
  const [appliedSearch, setAppliedSearch] = useState('');
  const [selectedTicker, setSelectedTicker] = useState('ALL');
  const [sortOrder, setSortOrder] = useState<'newest' | 'oldest'>('newest');
  const [currentPage, setCurrentPage] = useState(1);

  // News specific filters
  const [selectedSource, setSelectedSource] = useState('ALL');
  const [selectedInfoType, setSelectedInfoType] = useState('ALL');
  const [selectedDays, setSelectedDays] = useState('ALL');

  // Document specific filters
  const [selectedDocType, setSelectedDocType] = useState('ALL');
  const [selectedYear, setSelectedYear] = useState('ALL');
  const [selectedPeriod, setSelectedPeriod] = useState('ALL');
  const [isAuditedFilter, setIsAuditedFilter] = useState<'ALL' | 'true' | 'false'>('ALL');
  const [isConsolidatedFilter, setIsConsolidatedFilter] = useState<'ALL' | 'true' | 'false'>('ALL');

  // Modals state
  const [selectedArticle, setSelectedArticle] = useState<NewsItem | null>(null);
  const [selectedDoc, setSelectedDoc] = useState<DocumentItem | null>(null);
  const [modalLoading, setModalLoading] = useState(false);
  const [activeImpactTicker, setActiveImpactTicker] = useState<string | null>(null);
  const [urlInitialized, setUrlInitialized] = useState(false);

  // Sync URL query params (?ticker=FPT&mode=document) on mount
  useEffect(() => {
    if (typeof window !== 'undefined') {
      const urlParams = new URLSearchParams(window.location.search);
      const urlTicker = urlParams.get('ticker') || urlParams.get('symbol');
      const urlMode = urlParams.get('mode');
      if (urlTicker) setSelectedTicker(urlTicker.toUpperCase());
      if (urlMode === 'document' || urlMode === 'news') setSearchMode(urlMode);
    }
    setUrlInitialized(true);
  }, []);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setSelectedArticle(null);
        setSelectedDoc(null);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, []);

  // ── DATA FETCHING ─────────────────────────────────────────────────────────

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        type: searchMode,
        page: currentPage.toString(),
        pageSize: '12',
        ticker: selectedTicker || 'ALL',
        sort: sortOrder,
        q: appliedSearch,
      });

      if (searchMode === 'news') {
        params.append('source', selectedSource || 'ALL');
        params.append('infoType', selectedInfoType || 'ALL');
        params.append('days', selectedDays || 'ALL');
      } else {
        params.append('docType', selectedDocType || 'ALL');
        params.append('year', selectedYear || 'ALL');
        params.append('period', selectedPeriod || 'ALL');
        params.append('isAudited', isAuditedFilter);
        params.append('isConsolidated', isConsolidatedFilter);
      }

      setFetchError(null);
      const res = await fetch(`/api/news?${params.toString()}`);
      if (!res.ok) {
        throw new Error(`Máy chủ phản hồi mã lỗi ${res.status}. Vui lòng thử lại.`);
      }
      const data = await res.json();

      if (data && !data.error) {
        if (searchMode === 'news') {
          setNews(data.items || []);
          setSources(data.sources || []);
        } else {
          setDocuments(data.items || []);
          setDocTypes(data.docTypes || []);
          setAvailableYears(data.years || []);
          setAvailablePeriods(data.periods || []);
        }

        if (data.pagination) {
          setPagination(data.pagination);
        }
        if (data.topTickers) {
          setTopTickers(data.topTickers);
        }
        setFetchError(null);
      } else {
        setFetchError(data.error || 'Không thể tải dữ liệu.');
      }
    } catch (err: any) {
      console.error('Lỗi tải dữ liệu tra cứu:', err);
      setFetchError(err.message || 'Không thể kết nối đến máy chủ.');
    } finally {
      setLoading(false);
    }
  }, [
    searchMode,
    currentPage,
    selectedTicker,
    sortOrder,
    appliedSearch,
    selectedSource,
    selectedInfoType,
    selectedDays,
    selectedDocType,
    selectedYear,
    selectedPeriod,
    isAuditedFilter,
    isConsolidatedFilter,
  ]);

  useEffect(() => {
    if (!urlInitialized) return;
    fetchData();
  }, [fetchData, urlInitialized]);

  // Handle Tab Switch
  const handleTabSwitch = (mode: 'news' | 'document') => {
    setSearchMode(mode);
    setCurrentPage(1);
    setSearchQuery('');
    setAppliedSearch('');
  };

  // Handle search submit
  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setAppliedSearch(searchQuery.trim());
    setCurrentPage(1);
  };

  // Handle clear search
  const handleClearSearch = () => {
    setSearchQuery('');
    setAppliedSearch('');
    setCurrentPage(1);
  };

  // Handle Select Ticker
  const handleSelectTicker = (ticker: string) => {
    setSelectedTicker(ticker);
    setCurrentPage(1);
  };

  // Open Full Article Modal
  const handleOpenArticle = async (article: NewsItem) => {
    setSelectedArticle(article);
    if (article.tickers && article.tickers.length > 0) {
      setActiveImpactTicker(article.tickers[0]);
    } else {
      setActiveImpactTicker(null);
    }
    setModalLoading(true);
    try {
      const res = await fetch(`/api/news?type=news&id=${article.id}`);
      const data = await res.json();
      if (data && !data.error) {
        setSelectedArticle(data);
        if (data.tickers && data.tickers.length > 0) {
          setActiveImpactTicker((prev) => (prev && data.tickers.includes(prev) ? prev : data.tickers[0]));
        }
      }
    } catch (err) {
      console.error('Lỗi tải bài viết chi tiết:', err);
    } finally {
      setModalLoading(false);
    }
  };

  // Format date helper
  const formatDate = (dateStr: string) => {
    if (!dateStr) return '';
    try {
      const d = new Date(dateStr);
      if (isNaN(d.getTime())) return dateStr;
      return d.toLocaleDateString('vi-VN', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
      });
    } catch {
      return dateStr;
    }
  };

  // Badge Color for Doc Types
  const getDocTypeBadgeStyle = (code: string) => {
    switch (code) {
      case 'BCTC':
        return 'bg-emerald-50 text-emerald-700 border-emerald-200';
      case 'NQ_HDQT':
        return 'bg-purple-50 text-purple-700 border-purple-200';
      case 'BCTN':
        return 'bg-blue-50 text-blue-700 border-blue-200';
      case 'BCTHQT':
        return 'bg-amber-50 text-amber-700 border-amber-200';
      case 'GIAI_TRINH':
        return 'bg-cyan-50 text-cyan-700 border-cyan-200';
      case 'NQ_DHDCD':
        return 'bg-indigo-50 text-indigo-700 border-indigo-200';
      default:
        return 'bg-gray-50 text-gray-700 border-gray-200';
    }
  };

  // Pagination helper
  const getPageNumbers = () => {
    const total = pagination.totalPages;
    const cur = pagination.page;
    const pages = [];
    if (total <= 7) {
      for (let i = 1; i <= total; i++) pages.push(i);
    } else {
      pages.push(1);
      if (cur > 3) pages.push('...');
      const start = Math.max(2, cur - 1);
      const end = Math.min(total - 1, cur + 1);
      for (let i = start; i <= end; i++) {
        if (!pages.includes(i)) pages.push(i);
      }
      if (cur < total - 2) pages.push('...');
      if (!pages.includes(total)) pages.push(total);
    }
    return pages;
  };

  return (
    <div className="min-h-screen bg-[#f8fafc] text-gray-800 font-sans pb-20 selection:bg-blue-100 selection:text-blue-900">

      {/* 1. TOP HEADER NAVIGATION */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-40 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 h-16 flex items-center justify-between">
          <div className="flex items-center gap-6 lg:gap-8">
            <Link href="/" className="flex items-center gap-2.5 group shrink-0">
              <div className="w-9 h-9 rounded-xl bg-blue-600 flex items-center justify-center shadow-sm group-hover:scale-105 transition-transform">
                <BarChart2 className="text-white w-5 h-5" />
              </div>
              <span className="font-extrabold text-gray-900 text-lg tracking-tight hidden sm:inline whitespace-nowrap">
                Stock <span className="text-blue-600">Discovery</span>
              </span>
            </Link>

            <nav className="hidden md:flex items-center gap-5 text-sm">
              <Link
                href="/"
                className="text-gray-500 hover:text-gray-900 border-b-2 border-transparent py-5 transition-colors flex items-center gap-1.5 font-medium whitespace-nowrap"
              >
                <BarChart2 className="w-4 h-4 text-gray-400" />
                <span>Phân tích Doanh nghiệp & BCTC</span>
              </Link>
              <Link
                href="/news"
                className="text-blue-600 border-b-2 border-blue-600 py-5 font-semibold flex items-center gap-1.5 whitespace-nowrap"
              >
                <Search className="w-4 h-4" />
                <span>Tra cứu Tin tức & Tài liệu</span>
              </Link>
              <QuantNavDropdown />
            </nav>
          </div>
        </div>
      </header>

      {/* 2. HERO SECTION & MODE TABS */}
      <section className="bg-white border-b border-gray-200/80 py-5">
        <div className="max-w-7xl mx-auto px-4">
          <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
            <div>
              <h1 className="text-2xl font-bold text-gray-900 tracking-tight">
                Tra cứu tin tức &amp; tài liệu
              </h1>
            </div>

            {/* MAIN MODE TABS (Tin tức vs Báo cáo tài chính PDF) */}
            <div className="flex items-center bg-gray-100 p-1 rounded-2xl border border-gray-200 self-start md:self-auto shadow-inner">
              <button
                type="button"
                onClick={() => handleTabSwitch('news')}
                className={`flex items-center gap-2 px-5 py-2 rounded-xl text-xs sm:text-sm font-bold transition-all cursor-pointer focus:outline-none ${searchMode === 'news'
                  ? 'bg-white text-blue-600 shadow-sm border border-gray-200'
                  : 'text-gray-600 hover:text-gray-900'
                  }`}
              >
                <Newspaper className="w-4 h-4" />
                <span>Tin tức &amp; Sự kiện thị trường</span>
              </button>

              <button
                type="button"
                onClick={() => handleTabSwitch('document')}
                className={`flex items-center gap-2 px-5 py-2 rounded-xl text-xs sm:text-sm font-bold transition-all cursor-pointer focus:outline-none ${searchMode === 'document'
                  ? 'bg-white text-emerald-600 shadow-sm border border-gray-200'
                  : 'text-gray-600 hover:text-gray-900'
                  }`}
              >
                <FileText className="w-4 h-4 text-emerald-600" />
                <span>Tài liệu &amp; Báo cáo PDF</span>
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* 3. FILTER TOOLBAR */}
      <div className="max-w-7xl mx-auto px-4 mt-6">
        <div className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm space-y-4">

          {/* Row 1: Search, Ticker & Contextual Filters */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-3">
            {/* Search Box */}
            <form onSubmit={handleSearchSubmit} className="lg:col-span-4 relative">
              <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-gray-400" />
              <input
                type="text"
                placeholder={
                  searchMode === 'news'
                    ? 'Tìm theo từ khóa trong tin tức...'
                    : 'Tìm tiêu đề tài liệu, nghị quyết, BCTC...'
                }
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-10 pr-20 py-2.5 bg-gray-50/70 border border-gray-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-all placeholder:text-gray-400"
              />
              <div className="absolute right-2 top-1/2 -translate-y-1/2 flex items-center gap-1">
                {searchQuery && (
                  <button
                    type="button"
                    onClick={handleClearSearch}
                    className="p-1 text-gray-400 hover:text-gray-600 rounded"
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                )}
                <button
                  type="submit"
                  className="px-3 py-1 bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold rounded-lg shadow-sm transition-colors"
                >
                  Tìm
                </button>
              </div>
            </form>

            {/* Ticker Input / Filter */}
            <div className="lg:col-span-2 flex items-center gap-2">
              <span className="text-xs font-semibold text-gray-500 shrink-0">Mã:</span>
              <div className="relative w-full">
                <input
                  type="text"
                  placeholder="Tất cả (VD: FPT)"
                  value={selectedTicker === 'ALL' ? '' : selectedTicker}
                  onChange={(e) => setSelectedTicker(e.target.value.toUpperCase())}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') setCurrentPage(1);
                  }}
                  className="w-full px-3 py-2.5 bg-gray-50/70 border border-gray-200 rounded-xl text-sm font-bold uppercase focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-all placeholder:font-normal placeholder:normal-case placeholder:text-gray-400"
                />
                {selectedTicker !== 'ALL' && (
                  <button
                    onClick={() => {
                      setSelectedTicker('ALL');
                      setCurrentPage(1);
                    }}
                    className="absolute right-2.5 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600 p-1"
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
            </div>

            {/* Category, Source, Time Range & Sort Filters */}
            <div className="lg:col-span-6 flex flex-wrap sm:flex-nowrap items-center gap-2 justify-end">
              {searchMode === 'news' && (
                <>
                  <select
                    aria-label="Chuyên mục tin tức"
                    value={selectedInfoType}
                    onChange={(e) => {
                      setSelectedInfoType(e.target.value);
                      setCurrentPage(1);
                    }}
                    className="px-3 py-2.5 bg-gray-50/70 border border-gray-200 rounded-xl text-xs font-medium text-gray-700 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                  >
                    <option value="ALL">Tất cả chủ đề</option>
                    <option value="TIN_THI_TRUONG">Tin thị trường</option>
                    <option value="TIN_DOANH_NGHIEP">Tin doanh nghiệp</option>
                    <option value="TIN_VI_MO">Tin vĩ mô</option>
                    <option value="TIN_CO_TUC">Cổ tức &amp; Phát hành</option>
                    <option value="TIN_QUAN_TRI">Quản trị &amp; Giao dịch</option>
                  </select>

                  <select
                    aria-label="Nguồn tin"
                    value={selectedSource}
                    onChange={(e) => {
                      setSelectedSource(e.target.value);
                      setCurrentPage(1);
                    }}
                    className="px-3 py-2.5 bg-gray-50/70 border border-gray-200 rounded-xl text-xs font-medium text-gray-700 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                  >
                    <option value="ALL">Tất cả nguồn</option>
                    {sources.map((s) => (
                      <option key={s.name} value={s.name}>
                        {s.name} ({s.count.toLocaleString('vi-VN')})
                      </option>
                    ))}
                  </select>

                  <select
                    aria-label="Khoảng thời gian"
                    value={selectedDays}
                    onChange={(e) => {
                      setSelectedDays(e.target.value);
                      setCurrentPage(1);
                    }}
                    className="px-3 py-2.5 bg-gray-50/70 border border-gray-200 rounded-xl text-xs font-medium text-gray-700 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                  >
                    <option value="ALL">Mọi lúc</option>
                    <option value="7">7 ngày qua</option>
                    <option value="30">30 ngày qua</option>
                    <option value="90">3 tháng qua</option>
                    <option value="365">1 năm qua</option>
                  </select>
                </>
              )}

              <select
                aria-label="Sắp xếp"
                value={sortOrder}
                onChange={(e) => {
                  setSortOrder(e.target.value as any);
                  setCurrentPage(1);
                }}
                className="px-3 py-2.5 bg-gray-50/70 border border-gray-200 rounded-xl text-xs font-medium text-gray-700 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
              >
                <option value="newest">Mới nhất trước</option>
                <option value="oldest">Cũ nhất trước</option>
              </select>
            </div>
          </div>

          {/* Row 2: DOCUMENT-SPECIFIC FILTERS (Chỉ hiển thị khi ở tab Tài liệu PDF) */}
          {searchMode === 'document' && (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 pt-3 border-t border-gray-100">

              {/* Phân loại tài liệu */}
              <div>
                <label className="text-[11px] font-bold text-gray-500 uppercase block mb-1">
                  Loại tài liệu
                </label>
                <select
                  value={selectedDocType}
                  onChange={(e) => {
                    setSelectedDocType(e.target.value);
                    setCurrentPage(1);
                  }}
                  className="w-full px-3 py-2 bg-gray-50/70 border border-gray-200 rounded-xl text-xs font-medium text-gray-800 focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
                >
                  <option value="ALL">Tất cả loại ({pagination.totalItems.toLocaleString()})</option>
                  {docTypes.map((dt) => (
                    <option key={dt.code} value={dt.code}>
                      {dt.label} ({dt.count.toLocaleString()})
                    </option>
                  ))}
                </select>
              </div>

              {/* Năm tài chính */}
              <div>
                <label className="text-[11px] font-bold text-gray-500 uppercase block mb-1">
                  Năm tài chính
                </label>
                <select
                  value={selectedYear}
                  onChange={(e) => {
                    setSelectedYear(e.target.value);
                    setCurrentPage(1);
                  }}
                  className="w-full px-3 py-2 bg-gray-50/70 border border-gray-200 rounded-xl text-xs font-medium text-gray-800 focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
                >
                  <option value="ALL">Tất cả các năm</option>
                  {availableYears.map((yr) => (
                    <option key={yr.year} value={yr.year.toString()}>
                      Năm {yr.year} ({yr.count.toLocaleString()})
                    </option>
                  ))}
                </select>
              </div>

              {/* Kỳ báo cáo */}
              <div>
                <label className="text-[11px] font-bold text-gray-500 uppercase block mb-1">
                  Kỳ báo cáo
                </label>
                <select
                  value={selectedPeriod}
                  onChange={(e) => {
                    setSelectedPeriod(e.target.value);
                    setCurrentPage(1);
                  }}
                  className="w-full px-3 py-2 bg-gray-50/70 border border-gray-200 rounded-xl text-xs font-medium text-gray-800 focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
                >
                  <option value="ALL">Tất cả các kỳ</option>
                  {availablePeriods.map((p) => (
                    <option key={p.code} value={p.code}>
                      {p.label} ({p.count.toLocaleString()})
                    </option>
                  ))}
                </select>
              </div>

              {/* Trạng thái Kiểm toán */}
              <div>
                <label className="text-[11px] font-bold text-gray-500 uppercase block mb-1">
                  Kiểm toán
                </label>
                <select
                  value={isAuditedFilter}
                  onChange={(e) => {
                    setIsAuditedFilter(e.target.value as any);
                    setCurrentPage(1);
                  }}
                  className="w-full px-3 py-2 bg-gray-50/70 border border-gray-200 rounded-xl text-xs font-medium text-gray-800 focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
                >
                  <option value="ALL">Tất cả</option>
                  <option value="true">✓ Đã kiểm toán</option>
                  <option value="false">Chưa kiểm toán / Tự lập</option>
                </select>
              </div>

              {/* Báo cáo hợp nhất */}
              <div>
                <label className="text-[11px] font-bold text-gray-500 uppercase block mb-1">
                  Hợp nhất / Mẹ
                </label>
                <select
                  value={isConsolidatedFilter}
                  onChange={(e) => {
                    setIsConsolidatedFilter(e.target.value as any);
                    setCurrentPage(1);
                  }}
                  className="w-full px-3 py-2 bg-gray-50/70 border border-gray-200 rounded-xl text-xs font-medium text-gray-800 focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
                >
                  <option value="ALL">Tất cả</option>
                  <option value="true">✓ Báo cáo hợp nhất</option>
                  <option value="false">Báo cáo công ty mẹ</option>
                </select>
              </div>

            </div>
          )}



          {/* Row 3: Hot Ticker Chips */}
          <div className="flex flex-wrap items-center gap-1.5 pt-2 text-xs border-t border-gray-100">
            <span className="text-xs font-semibold text-gray-500 shrink-0 flex items-center gap-1 mr-1">
              <Tag className="w-3 h-3 text-gray-400" /> Mã nổi bật:
            </span>
            <button
              onClick={() => handleSelectTicker('ALL')}
              className={`px-2.5 py-0.5 rounded-full text-xs font-semibold shrink-0 transition-colors cursor-pointer ${selectedTicker === 'ALL'
                ? 'bg-blue-600 text-white'
                : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                }`}
            >
              Tất cả mã
            </button>
            {topTickers.slice(0, 10).map((t) => (
              <button
                key={t.ticker}
                onClick={() => handleSelectTicker(t.ticker)}
                className={`px-2.5 py-0.5 rounded-full text-xs font-semibold shrink-0 transition-colors flex items-center gap-1 cursor-pointer ${selectedTicker === t.ticker
                  ? 'bg-blue-600 text-white shadow-sm'
                  : 'bg-white border border-gray-200 text-gray-700 hover:border-blue-300 hover:text-blue-600'
                  }`}
              >
                <span>{t.ticker}</span>
                <span className={`text-[10px] ${selectedTicker === t.ticker ? 'text-blue-100' : 'text-gray-400'}`}>{t.count}</span>
              </button>
            ))}
          </div>

        </div>
      </div>

      {/* 4. RESULTS GRID */}
      <main className="max-w-7xl mx-auto px-4 mt-8">
        {fetchError && (
          <div className="mb-6 p-4 rounded-2xl bg-rose-50 border border-rose-200 text-rose-900 text-xs flex items-center justify-between shadow-xs">
            <div className="flex items-center gap-2.5">
              <span className="w-2 h-2 rounded-full bg-rose-600 animate-pulse"></span>
              <span className="font-semibold">{fetchError}</span>
            </div>
            <button
              onClick={() => fetchData()}
              className="px-3.5 py-1.5 bg-white hover:bg-rose-100 text-rose-700 font-bold rounded-xl border border-rose-300 transition text-xs shadow-2xs"
            >
              Thử Lại
            </button>
          </div>
        )}

        {/* Results summary bar */}
        <div className="flex items-center justify-between mb-5 text-xs text-gray-500">
          <div className="flex items-center gap-2">
            <span>
              Tìm thấy <strong className="text-gray-900 font-bold">{pagination.totalItems.toLocaleString('vi-VN')}</strong> {searchMode === 'news' ? 'bài viết' : 'tài liệu & báo cáo'}
            </span>
            {selectedTicker !== 'ALL' && (
              <span className="px-2 py-0.5 bg-blue-50 text-blue-700 rounded-md font-bold text-[11px] border border-blue-200">
                #{selectedTicker}
              </span>
            )}
            {appliedSearch && (
              <span className="px-2 py-0.5 bg-gray-100 text-gray-700 rounded-md font-medium text-[11px] border border-gray-200">
                Từ khóa: &quot;{appliedSearch}&quot;
              </span>
            )}
          </div>
          <div>
            Trang {pagination.page} / {pagination.totalPages}
          </div>
        </div>

        {/* Loading State */}
        {loading ? (
          <div className="py-24 flex flex-col items-center justify-center space-y-4">
            <div className="w-10 h-10 border-4 border-blue-600 border-t-transparent rounded-full animate-spin"></div>
            <p className="text-sm font-medium text-gray-500">
              Đang tìm kiếm tin tức & tài liệu...
            </p>
          </div>
        ) : searchMode === 'document' ? (

          /* ── 4A. DOCUMENTS & PDF CARDS GRID ── */
          documents.length === 0 ? (
            <div className="py-20 text-center bg-white border border-gray-200 rounded-2xl p-8">
              <FolderOpen className="w-12 h-12 text-gray-300 mx-auto mb-3" />
              <h3 className="text-base font-bold text-gray-700">Không tìm thấy tài liệu phù hợp</h3>
              <p className="text-xs text-gray-400 mt-1">
                Hãy thử đổi mã cổ phiếu, năm tài chính hoặc từ khóa tìm kiếm.
              </p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
              {documents.map((doc) => (
                <div
                  key={doc.id}
                  className="bg-white border border-gray-200/90 rounded-2xl p-5 hover:shadow-lg hover:border-emerald-300 transition-all duration-200 flex flex-col justify-between group"
                >
                  <div className="space-y-3">

                    {/* Header: Dynamic file badge (PDF, ZIP, RAR, DOC, XLS), Doc Type, Ticker, Badges */}
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-1.5">
                        {(() => {
                          const fileInfo = getDocFileInfo(doc.url);
                          return (
                            <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-md border text-[10px] font-black uppercase tracking-wider ${fileInfo.badgeClass}`}>
                              {fileInfo.isArchive ? <Archive className="w-3 h-3 text-amber-600" /> : <FileText className="w-3 h-3" />}
                              {fileInfo.ext}
                            </span>
                          );
                        })()}

                        {/* Doc Type Badge */}
                        <span
                          className={`text-[11px] font-bold px-2 py-0.5 rounded-md border ${getDocTypeBadgeStyle(
                            doc.doc_type
                          )}`}
                        >
                          {doc.doc_type_label}
                        </span>

                        {/* Ticker Badge */}
                        {doc.ticker && (
                          <button
                            onClick={() => handleSelectTicker(doc.ticker)}
                            className="text-xs font-black bg-blue-50 text-blue-700 hover:bg-blue-100 border border-blue-200 px-2 py-0.5 rounded-md transition-colors"
                          >
                            #{doc.ticker}
                          </button>
                        )}
                      </div>

                      {/* Consolidate / Audit tags */}
                      <div className="flex items-center gap-1 shrink-0">
                        {doc.is_audited && (
                          <span
                            title="Báo cáo đã kiểm toán"
                            className="p-1 rounded bg-emerald-50 text-emerald-600 border border-emerald-200 text-[10px]"
                          >
                            <ShieldCheck className="w-3.5 h-3.5" />
                          </span>
                        )}
                        {doc.is_consolidated && (
                          <span
                            title="Báo cáo hợp nhất"
                            className="px-1.5 py-0.5 rounded bg-blue-50 text-blue-600 border border-blue-100 text-[10px] font-bold"
                          >
                            HN
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Document Title */}
                    <h2
                      onClick={() => setSelectedDoc(doc)}
                      className="text-sm sm:text-base font-bold text-gray-900 group-hover:text-emerald-700 leading-snug line-clamp-3 min-h-[3.75rem] cursor-pointer transition-colors"
                      title={doc.title}
                    >
                      {doc.title}
                    </h2>

                    {/* Metadata Details */}
                    <div className="pt-2 border-t border-gray-100 text-xs text-gray-500 space-y-1">
                      <div className="flex items-center justify-between">
                        <span>Kỳ / Năm:</span>
                        <span className="font-semibold text-gray-800">
                          {doc.fiscal_period_label || doc.fiscal_period} {doc.fiscal_year ? `• ${doc.fiscal_year}` : ''}
                        </span>
                      </div>
                      <div className="flex items-center justify-between">
                        <span>Ngày công bố:</span>
                        <span className="font-medium text-gray-600">{formatDate(doc.published_at)}</span>
                      </div>
                      <div className="flex items-center justify-between">
                        <span>Hình thức:</span>
                        <span className="font-medium text-gray-600">Công bố thông tin điện tử</span>
                      </div>
                    </div>

                  </div>

                  {/* Card Actions */}
                  <div className="pt-4 mt-4 border-t border-gray-100 flex items-center justify-between gap-2">
                    {(() => {
                      const fileInfo = getDocFileInfo(doc.url);
                      return (
                        <button
                          onClick={() => setSelectedDoc(doc)}
                          className={`flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-2 text-xs font-bold rounded-xl border transition-colors shadow-sm ${
                            fileInfo.isPdf
                              ? 'bg-emerald-50 hover:bg-emerald-100 text-emerald-700 border-emerald-200'
                              : 'bg-amber-50 hover:bg-amber-100 text-amber-800 border-amber-200'
                          }`}
                        >
                          {fileInfo.isPdf ? (
                            <>
                              <Eye className="w-3.5 h-3.5" />
                              <span>Xem trực tiếp</span>
                            </>
                          ) : (
                            <>
                              <Download className="w-3.5 h-3.5" />
                              <span>Tải tệp ({fileInfo.ext})</span>
                            </>
                          )}
                        </button>
                      );
                    })()}

                    {doc.url && (
                      <a
                        href={encodeURI(doc.url)}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center justify-center p-2 text-gray-500 hover:text-emerald-700 hover:bg-gray-100 rounded-xl border border-gray-200 transition-colors"
                        title="Tải tệp đính kèm về máy"
                      >
                        <FileDown className="w-4 h-4" />
                      </a>
                    )}
                  </div>

                </div>
              ))}
            </div>
          )

        ) : (

          /* ── 4B. NEWS CARDS GRID ── */
          news.length === 0 ? (
            <div className="py-20 text-center bg-white border border-gray-200 rounded-2xl p-8">
              <Newspaper className="w-12 h-12 text-gray-300 mx-auto mb-3" />
              <h3 className="text-base font-bold text-gray-700">Không tìm thấy bài viết phù hợp</h3>
              <p className="text-xs text-gray-400 mt-1">
                Hãy thử chọn mã cổ phiếu khác hoặc từ khóa tìm kiếm chung hơn.
              </p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {news.map((item) => (
                <article
                  key={item.id}
                  onClick={() => handleOpenArticle(item)}
                  className="bg-white border border-gray-200/90 rounded-2xl hover:shadow-lg hover:border-blue-300 transition-all duration-200 flex flex-col justify-between cursor-pointer group relative"
                >
                  <div>
                    {item.image_url ? (
                      <div className="w-full h-44 bg-gray-100 overflow-hidden rounded-t-2xl relative">
                        <img
                          src={item.image_url}
                          alt={item.title}
                          onError={(e: any) => {
                            e.target.style.display = 'none';
                          }}
                          className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                        />
                        {/* Logo nguồn báo ở góc trên bên trái */}
                        <div className="absolute top-3 left-3 z-10 shadow-sm">
                          <SourceLogo source={item.source} />
                        </div>
                        {/* Phân loại tin tức ở góc trên bên phải */}
                        <div className="absolute top-3 right-3 bg-black/60 backdrop-blur-md px-2 py-0.5 rounded-lg text-[10px] font-bold uppercase tracking-wider text-white shadow-sm border border-white/20">
                          {item.category || 'TIN TỨC'}
                        </div>
                      </div>
                    ) : (
                      <div className="w-full h-24 bg-gradient-to-r from-blue-50 to-indigo-50 p-4 flex items-center justify-between border-b border-gray-100 rounded-t-2xl">
                        {/* Logo nguồn báo ở góc trên bên trái */}
                        <SourceLogo source={item.source} />
                        <span className="text-xs font-bold uppercase tracking-wider text-blue-700 bg-white px-2.5 py-1 rounded-md shadow-sm border border-blue-100">
                          {item.category || 'TIN TỨC'}
                        </span>
                      </div>
                    )}

                    <div className="p-5 space-y-2.5">
                      <div className="flex items-center justify-between gap-2 text-[11px] text-gray-600 font-medium flex-wrap">
                        <div className="flex items-center gap-1.5 flex-wrap">
                          <Calendar className="w-3.5 h-3.5 text-gray-500" />
                          <span>{formatDate(item.published_at)}</span>
                          {isRecentNews(item.published_at) && (
                            <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-rose-50 text-rose-600 border border-rose-200">
                              MỚI
                            </span>
                          )}
                        </div>
                        {(() => {
                          const sent = detectSentiment(item.title, item.summary);
                          return (
                            <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${sent.badge}`}>
                              {sent.label}
                            </span>
                          );
                        })()}
                      </div>

                      <h2 className="text-base font-bold text-gray-900 group-hover:text-blue-600 leading-snug line-clamp-2 transition-colors">
                        {cleanNewsText(item.title)}
                      </h2>

                      <p className="text-xs text-gray-500 leading-relaxed line-clamp-3">
                        {cleanNewsText(item.summary)}
                      </p>
                    </div>
                  </div>

                  {/* Card Footer: Mã cổ phiếu & Phản ứng thị giá (Rê chuột xem bảng phân tích nổi) */}
                  <div className="px-5 pb-5 pt-2 border-t border-gray-50 flex items-center justify-between text-xs relative">
                    <div className="flex flex-wrap items-center gap-1.5">
                      {item.tickers && item.tickers.length > 0 ? (
                        item.tickers.slice(0, 3).map((t) => (
                          <TickerImpactHoverChip
                            key={t}
                            ticker={t}
                            impact={item.price_impacts?.[t]}
                            publishedAt={item.published_at}
                          />
                        ))
                      ) : (
                        <span className="text-[10px] text-gray-500">Thị trường chung</span>
                      )}
                    </div>

                    <span className="inline-flex items-center gap-1 font-bold text-blue-600 group-hover:translate-x-0.5 transition-transform shrink-0">
                      <span>Đọc tiếp</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </span>
                  </div>
                </article>
              ))}
            </div>
          )

        )}

        {/* 5. PAGINATION TOOLBAR */}
        {!loading && pagination.totalPages > 1 && (
          <div className="mt-12 flex flex-col sm:flex-row items-center justify-between gap-4 border-t border-gray-200 pt-6">
            <span className="text-xs text-gray-500">
              Hiển thị {(pagination.page - 1) * pagination.pageSize + 1} -{' '}
              {Math.min(pagination.page * pagination.pageSize, pagination.totalItems)} trong tổng số{' '}
              {pagination.totalItems.toLocaleString('vi-VN')} {searchMode === 'news' ? 'bài viết' : 'tài liệu'}
            </span>

            <div className="flex items-center gap-1.5">
              <button
                onClick={() => setCurrentPage(1)}
                disabled={pagination.page === 1}
                title="Trang đầu"
                className="p-2 border border-gray-200 rounded-lg text-gray-600 hover:bg-gray-100 disabled:opacity-30 disabled:pointer-events-none transition-colors"
              >
                <ChevronsLeft className="w-4 h-4" />
              </button>

              <button
                onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                disabled={pagination.page === 1}
                title="Trang trước"
                className="p-2 border border-gray-200 rounded-lg text-gray-600 hover:bg-gray-100 disabled:opacity-30 disabled:pointer-events-none transition-colors"
              >
                <ChevronLeft className="w-4 h-4" />
              </button>

              <div className="flex items-center gap-1">
                {getPageNumbers().map((p, idx) =>
                  p === '...' ? (
                    <span key={idx} className="px-2 py-1 text-xs text-gray-400">
                      ...
                    </span>
                  ) : (
                    <button
                      key={idx}
                      onClick={() => setCurrentPage(Number(p))}
                      className={`min-w-8 h-8 px-2 text-xs font-bold rounded-lg transition-colors ${pagination.page === p
                        ? 'bg-blue-600 text-white shadow-sm'
                        : 'border border-gray-200 text-gray-700 hover:bg-gray-50'
                        }`}
                    >
                      {p}
                    </button>
                  )
                )}
              </div>

              <button
                onClick={() => setCurrentPage((p) => Math.min(pagination.totalPages, p + 1))}
                disabled={pagination.page === pagination.totalPages}
                title="Trang kế tiếp"
                className="p-2 border border-gray-200 rounded-lg text-gray-600 hover:bg-gray-100 disabled:opacity-30 disabled:pointer-events-none transition-colors"
              >
                <ChevronRight className="w-4 h-4" />
              </button>

              <button
                onClick={() => setCurrentPage(pagination.totalPages)}
                disabled={pagination.page === pagination.totalPages}
                title="Trang cuối"
                className="p-2 border border-gray-200 rounded-lg text-gray-600 hover:bg-gray-100 disabled:opacity-30 disabled:pointer-events-none transition-colors"
              >
                <ChevronsRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}

      </main>

      {/* 6. MODAL 1: DOCUMENT / PDF PREVIEW MODAL */}
      {selectedDoc && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-6 bg-slate-900/75 backdrop-blur-sm animate-fade-in"
          onClick={() => setSelectedDoc(null)}
        >
          <div
            className="bg-white rounded-3xl max-w-4xl w-full max-h-[92vh] flex flex-col shadow-2xl overflow-hidden border border-gray-100"
            onClick={(e) => e.stopPropagation()}
          >
            {(() => {
              const fileInfo = getDocFileInfo(selectedDoc.url);
              const safeUrl = selectedDoc.url ? encodeURI(selectedDoc.url) : '';

              return (
                <>
                  {/* Modal Header */}
                  <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between bg-white shrink-0">
                    <div className="flex items-center gap-2">
                      <span className={`text-[11px] font-black uppercase px-2.5 py-0.5 rounded shadow-sm flex items-center gap-1 border ${fileInfo.badgeClass}`}>
                        {fileInfo.isArchive ? <Archive className="w-3.5 h-3.5" /> : <FileText className="w-3.5 h-3.5" />}
                        {fileInfo.label}
                      </span>
                      <span className="text-xs font-bold bg-blue-50 text-blue-700 px-2.5 py-0.5 rounded border border-blue-200">
                        #{selectedDoc.ticker}
                      </span>
                      <span className="text-xs text-gray-500 hidden sm:inline">
                        {formatDate(selectedDoc.published_at)}
                      </span>
                    </div>

                    <div className="flex items-center gap-2">
                      {safeUrl && (
                        <a
                          href={safeUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          download
                          className="p-2 text-gray-500 hover:text-emerald-700 hover:bg-emerald-50 rounded-xl transition-colors"
                          title="Tải tệp về máy"
                        >
                          <Download className="w-4 h-4" />
                        </a>
                      )}
                      <button
                        onClick={() => setSelectedDoc(null)}
                        className="p-2 text-gray-400 hover:text-gray-700 hover:bg-gray-100 rounded-xl transition-colors"
                      >
                        <X className="w-5 h-5" />
                      </button>
                    </div>
                  </div>

                  {/* Modal Body */}
                  <div className="p-6 overflow-y-auto space-y-4 flex-1">

                    {/* Header Info */}
                    <div className="space-y-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className={`text-xs font-bold px-2.5 py-1 rounded-lg border ${getDocTypeBadgeStyle(selectedDoc.doc_type)}`}>
                          {selectedDoc.doc_type_label}
                        </span>
                        <span className="text-xs font-semibold bg-gray-100 text-gray-700 px-2.5 py-1 rounded-lg">
                          {selectedDoc.fiscal_period_label || selectedDoc.fiscal_period} {selectedDoc.fiscal_year ? `• Năm ${selectedDoc.fiscal_year}` : ''}
                        </span>
                        {selectedDoc.is_audited && (
                          <span className="text-xs font-bold bg-emerald-50 text-emerald-700 border border-emerald-200 px-2.5 py-1 rounded-lg flex items-center gap-1">
                            <ShieldCheck className="w-3.5 h-3.5" /> Đã kiểm toán
                          </span>
                        )}
                        {selectedDoc.is_consolidated && (
                          <span className="text-xs font-bold bg-blue-50 text-blue-700 border border-blue-200 px-2.5 py-1 rounded-lg">
                            Báo cáo hợp nhất
                          </span>
                        )}
                      </div>

                      <h1 className="text-lg sm:text-xl font-black text-gray-950 leading-snug">
                        {selectedDoc.title}
                      </h1>
                    </div>

                    {/* PDF Viewer or Archive / Office Download Box */}
                    {fileInfo.isPdf ? (
                      <div className="rounded-2xl overflow-hidden border border-gray-200 bg-gray-50 min-h-[460px] flex flex-col justify-center items-center relative shadow-inner">
                        {safeUrl ? (
                          <iframe
                            src={safeUrl}
                            className="w-full h-[520px] rounded-2xl"
                            title={selectedDoc.title}
                          />
                        ) : (
                          <div className="text-center p-8 space-y-3">
                            <FileText className="w-12 h-12 text-gray-300 mx-auto" />
                            <p className="text-sm font-semibold text-gray-600">
                              Tài liệu không có đường dẫn xem trực tiếp
                            </p>
                          </div>
                        )}
                      </div>
                    ) : (
                      <div className="rounded-2xl border border-amber-200/80 bg-gradient-to-br from-amber-50/50 to-orange-50/30 p-8 sm:p-12 flex flex-col items-center justify-center text-center space-y-4">
                        <div className="w-16 h-16 rounded-2xl bg-amber-100 text-amber-700 flex items-center justify-center shadow-sm">
                          <Archive className="w-8 h-8" />
                        </div>
                        <div className="max-w-md space-y-2">
                          <h3 className="text-base font-bold text-gray-900">
                            Bộ tài liệu đính kèm định dạng {fileInfo.ext}
                          </h3>
                          <p className="text-xs sm:text-sm text-gray-600 leading-relaxed">
                            Doanh nghiệp đã phát hành bộ tài liệu kèm nhiều phụ lục dưới dạng tệp nén <strong>.{fileInfo.ext.toLowerCase()}</strong>. Định dạng này cần được tải về máy tính để giải nén xem chi tiết.
                          </p>
                          <p className="text-xs text-amber-800 bg-amber-100/70 p-2.5 rounded-xl border border-amber-200 font-medium">
                            Lưu ý: Trình duyệt không thể mở trực tiếp tệp nén trong trang web để tránh tải ngầm tự động.
                          </p>
                        </div>
                        {safeUrl && (
                          <a
                            href={safeUrl}
                            download
                            className="inline-flex items-center gap-2 px-6 py-3 bg-amber-600 hover:bg-amber-700 text-white font-bold text-sm rounded-xl shadow-md hover:shadow-lg transition-all"
                          >
                            <Download className="w-4 h-4" />
                            <span>Tải xuống tệp {fileInfo.ext}</span>
                          </a>
                        )}
                      </div>
                    )}

                    {/* Document Info Footer */}
                    <div className="p-3 bg-gray-50 border border-gray-200 rounded-xl text-xs text-gray-600 flex items-center justify-between">
                      <span>Tài liệu công bố chính thức của mã <strong>#{selectedDoc.ticker}</strong></span>
                      <span className="text-gray-400 font-mono text-[11px]">ID: {selectedDoc.id.slice(0, 10)}...</span>
                    </div>

                  </div>

                  {/* Modal Footer */}
                  <div className="px-6 py-4 bg-gray-50 border-t border-gray-100 flex items-center justify-between shrink-0">
                    <span className="text-xs text-gray-500">
                      Hệ thống tra cứu tài liệu doanh nghiệp
                    </span>

                    <div className="flex items-center gap-3">
                      {safeUrl && fileInfo.isPdf && (
                        <a
                          href={safeUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1.5 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold rounded-xl shadow-sm transition-colors"
                        >
                          <span>Mở PDF trong tab mới</span>
                          <ExternalLink className="w-3.5 h-3.5" />
                        </a>
                      )}
                      <button
                        onClick={() => setSelectedDoc(null)}
                        className="px-4 py-2 bg-white border border-gray-200 text-gray-700 text-xs font-semibold rounded-xl hover:bg-gray-100 transition-colors"
                      >
                        Đóng
                      </button>
                    </div>
                  </div>
                </>
              );
            })()}

          </div>
        </div>
      )}

      {/* 7. MODAL 2: FULL-ARTICLE NEWS READER MODAL */}
      {selectedArticle && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6 bg-slate-900/75 backdrop-blur-sm animate-fade-in"
          onClick={() => setSelectedArticle(null)}
        >
          <div
            className="bg-white rounded-3xl max-w-3xl w-full max-h-[90vh] flex flex-col shadow-2xl overflow-hidden border border-gray-100 animate-scale-up"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Modal Header */}
            <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between bg-white shrink-0">
              <div className="flex items-center gap-2.5">
                <SourceLogo source={selectedArticle.source} />
                <span className="bg-blue-600 text-white text-[11px] font-black uppercase px-2.5 py-0.5 rounded shadow-sm">
                  {selectedArticle.category || 'TIN TỨC'}
                </span>
                <span className="text-xs text-gray-600">
                  {formatDate(selectedArticle.published_at)}
                </span>
              </div>

              <div className="flex items-center gap-2">
                {selectedArticle.url && (
                  <a
                    href={selectedArticle.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="p-2 text-gray-500 hover:text-blue-600 hover:bg-blue-50 rounded-xl transition-colors"
                    title="Mở bài viết gốc trên trang báo"
                  >
                    <ExternalLink className="w-4 h-4" />
                  </a>
                )}
                <button
                  onClick={() => setSelectedArticle(null)}
                  className="p-2 text-gray-400 hover:text-gray-700 hover:bg-gray-100 rounded-xl transition-colors"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>
            </div>

            {/* Modal Body (Scrollable) */}
            <div className="p-6 sm:p-8 overflow-y-auto space-y-6">

              {/* Tickers Badges & Recency Tag */}
              <div className="flex flex-wrap items-center justify-between gap-2 pb-1 border-b border-gray-100">
                {selectedArticle.tickers && selectedArticle.tickers.length > 0 ? (
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-xs font-semibold text-gray-500 flex items-center gap-1">
                      <Activity className="w-3.5 h-3.5 text-blue-500" />
                      Mã liên quan:
                    </span>
                    {selectedArticle.tickers.map((t) => (
                      <TickerImpactHoverChip
                        key={t}
                        ticker={t}
                        impact={selectedArticle.price_impacts?.[t]}
                        publishedAt={selectedArticle.published_at}
                        isModalLink={true}
                      />
                    ))}
                  </div>
                ) : (
                  <div></div>
                )}

                {isRecentNews(selectedArticle.published_at) && (
                  <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-rose-50 text-rose-600 border border-rose-200">
                    Tin mới cập nhật
                  </span>
                )}
              </div>

              {/* Title */}
              <h1 className="text-xl sm:text-2xl font-bold text-gray-950 leading-snug">
                {cleanNewsText(selectedArticle.title)}
              </h1>

              {/* Featured Image */}
              {selectedArticle.image_url && (
                <div className="rounded-2xl overflow-hidden bg-gray-100 max-h-80 shadow-md border border-gray-100">
                  <img
                    src={selectedArticle.image_url}
                    alt={selectedArticle.title}
                    onError={(e: any) => {
                      e.target.style.display = 'none';
                    }}
                    className="w-full h-full object-cover max-h-80"
                  />
                </div>
              )}

              {/* Article Content / Full Text */}
              <div className="pt-4 border-t border-gray-200 space-y-4">
                <div className="flex items-center gap-2 text-xs font-bold text-gray-700 uppercase tracking-wider">
                  <FileText className="w-4 h-4 text-blue-600" />
                  <span>Nội dung chi tiết</span>
                </div>

                {modalLoading ? (
                  <div className="py-12 flex flex-col items-center justify-center space-y-3">
                    <div className="w-7 h-7 border-2 border-blue-600 border-t-transparent rounded-full animate-spin"></div>
                    <span className="text-xs text-gray-400">Đang tải nội dung bài viết...</span>
                  </div>
                ) : (
                  (() => {
                    const { sapo, paragraphs } = getArticleFormattedContent(
                      selectedArticle.title,
                      selectedArticle.summary,
                      selectedArticle.full_text
                    );
                    return (
                      <div className="prose prose-slate max-w-none text-gray-800 leading-relaxed text-sm sm:text-base space-y-4 font-normal">
                        {sapo && paragraphs.length > 0 && (
                          <div className="p-4 bg-blue-50/70 border-l-4 border-blue-600 rounded-r-xl text-sm sm:text-base text-gray-700 italic font-medium leading-relaxed shadow-sm mb-4">
                            {sapo}
                          </div>
                        )}
                        {paragraphs.length > 0 ? (
                          paragraphs.map((paragraph, idx) => (
                            <p key={idx} className="text-justify text-gray-800 leading-relaxed font-normal">
                              {paragraph}
                            </p>
                          ))
                        ) : sapo ? (
                          <p className="text-justify text-gray-800 leading-relaxed font-normal">
                            {sapo}
                          </p>
                        ) : (
                          <p className="text-gray-500 italic text-sm">
                            Nội dung chi tiết đang được cập nhật.
                          </p>
                        )}
                      </div>
                    );
                  })()
                )}
              </div>

            </div>

            {/* Modal Footer */}
            <div className="px-6 py-4 bg-gray-50 border-t border-gray-100 flex items-center justify-between shrink-0">


              <div className="flex items-center gap-3">
                {selectedArticle.url && (
                  <a
                    href={selectedArticle.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1.5 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold rounded-xl shadow-sm transition-colors"
                  >
                    <span>Xem bài viết gốc</span>
                    <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                )}
                <button
                  onClick={() => setSelectedArticle(null)}
                  className="px-4 py-2 bg-white border border-gray-200 text-gray-700 text-xs font-semibold rounded-xl hover:bg-gray-100 transition-colors"
                >
                  Đóng
                </button>
              </div>
            </div>

          </div>
        </div>
      )}

      <footer className="max-w-7xl mx-auto px-4 mt-12 pt-5 border-t border-gray-200 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-gray-400">
        <span>Stock Discovery · Tin tức &amp; công bố thông tin thị trường chứng khoán Việt Nam</span>
        <span>Thông tin chỉ mang tính chất tham khảo</span>
      </footer>
    </div>
  );
}
