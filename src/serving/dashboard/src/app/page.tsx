"use client";

import React, { useState, useEffect, useMemo, useRef } from 'react';
import Link from 'next/link';
import QuantNavDropdown from '../components/QuantNavDropdown';
import MiniSparkline from '../components/MiniSparkline';
import SourceLogo, { detectNewsSentiment } from '../components/SourceLogo';
import {
  LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area, ComposedChart, PieChart, Pie, Cell, Legend, ReferenceLine, Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis
} from 'recharts';
import {
  TrendingUp, TrendingDown, Globe, Search, ArrowRight, Download, BarChart2, Loader2, FileSpreadsheet, Layers, DollarSign, Percent, ShieldCheck, X, ExternalLink, Newspaper, BookOpen, Activity, CheckCircle2, AlertCircle, Shield, Award, Landmark,
  Building2, Calendar, Coins, Info, Briefcase, FileText, ChevronDown, ChevronUp, SlidersHorizontal, Users
} from 'lucide-react';

// indexData removed — chart now uses real data from data.marketIndices.trend

const COLORS = ['#2563eb', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899', '#06b6d4'];

const formatDisplayDate = (dateStr?: string | number | null) => {
  if (!dateStr) return '—';
  const s = String(dateStr).trim();
  const clean = s.split('T')[0].split(' ')[0].trim();
  if (clean.includes('/')) return clean;
  if (/^\d{8}$/.test(clean)) {
    return `${clean.slice(6, 8)}/${clean.slice(4, 6)}/${clean.slice(0, 4)}`;
  }
  const parts = clean.split('-');
  if (parts.length === 3 && parts[0].length === 4) {
    return `${parts[2].padStart(2, '0')}/${parts[1].padStart(2, '0')}/${parts[0]}`;
  }
  return clean;
};

const formatNewsTimestamp = (dateStr?: string | null) => {
  if (!dateStr) return '';
  const s = String(dateStr).trim();
  const m = s.match(/^(\d{4})-(\d{2})-(\d{2})(?:[T\s](\d{2}:\d{2}))?/);
  if (m) {
    return m[4] ? `${m[3]}/${m[2]}/${m[1]} · ${m[4]}` : `${m[3]}/${m[2]}/${m[1]}`;
  }
  return formatDisplayDate(s);
};

const formatRateTermLabel = (label?: string, term?: string) => {
  const src = String(label || term || '').trim();
  const m = src.match(/(\d+)[_\s]*thang/i);
  if (m) return `${m[1]} tháng`;
  return src.replace(/_/g, ' ');
};

const parseRateTermMonths = (term?: string) => {
  const m = String(term || '').match(/(\d+)/);
  return m ? parseInt(m[1], 10) : 999;
};

const cleanNewsCopy = (raw?: string, titleToStrip?: string) => {
  if (!raw) return '';
  let t = String(raw).trim();
  // Strip crawler headers: "Author | 02-12-2026 - 19:15 PM | Category Chia sẻ" & calendar noise
  t = t.replace(/^[A-Z0-9&/,\s]+:\s*Giá hiện tại\s*Thay đổi\s*Xem hồ sơ doanh nghiệp\s*/i, '');
  t = t.replace(/(?:^|\s)(?:TIN MỚI|TIN NHANH|TIN VẮN|TIN NÓNG)\s*[-:–•|]?\s*/gi, ' ');
  t = t.replace(/(?:^|\s)[^\s|]+(?:\s+[^\s|]+){0,3}\s*\|\s*\d{2}[-/]\d{2}[-/]\d{4}(?:\s*-\s*\d{1,2}:\d{2}(?:\s*[AP]M)?)?\s*\|\s*[^|]{2,40}?\s*Chia sẻ\s*/gi, ' ');
  t = t.replace(/\bNgày(?:\s+\d{1,2}){5,31}\s+Tháng\b[\s\S]*$/i, '');
  t = t.replace(/\s+/g, ' ').trim();
  if (titleToStrip) {
    const cleanTitle = cleanNewsCopy(titleToStrip);
    if (cleanTitle) {
      if (t.toLowerCase().startsWith(cleanTitle.toLowerCase())) {
        t = t.slice(cleanTitle.length).replace(/^[\s\-:–—.|…]+/, '').trim() || t;
      } else {
        const titleWords = cleanTitle.split(/\s+/).filter(Boolean);
        const textWords = t.split(/\s+/).filter(Boolean);
        let matched = 0;
        const maxCmp = Math.min(titleWords.length, textWords.length);
        while (matched < maxCmp && titleWords[matched].toLowerCase() === textWords[matched].toLowerCase()) {
          matched++;
        }
        if (
          matched < maxCmp &&
          matched >= 4 &&
          textWords[matched].length >= 2 &&
          titleWords[matched].toLowerCase().startsWith(textWords[matched].toLowerCase())
        ) {
          matched++;
        }
        const minNeeded = Math.max(4, Math.ceil(titleWords.length * 0.55));
        if (titleWords.length >= 4 && matched >= minNeeded && matched < textWords.length) {
          const remainder = textWords.slice(matched).join(' ').replace(/^[\s\-:–—.|…]+/, '').trim();
          if (remainder) t = remainder;
        }
      }
    }
  }
  return t;
};

const formatPercent = (val?: number | string | null) => {
  if (val === undefined || val === null || val === '') return '0.00%';
  const num = Number(val);
  if (isNaN(num)) return '0.00%';
  const pct = num <= 1.0 && num > 0 ? num * 100 : num;
  return `${pct.toFixed(2)}%`;
};

const cleanHtmlContent = (raw?: string) => {
  if (!raw) return '';
  let str = String(raw).trim();
  str = str.replace(/&lt;/g, '<').replace(/&gt;/g, '>');
  if (typeof window !== 'undefined') {
    try {
      const doc = new DOMParser().parseFromString(str, 'text/html');
      return doc.body.innerHTML || str;
    } catch {
      // fallback to manual decode below
    }
  }
  return str
    .replace(/&amp;/g, '&')
    .replace(/&nbsp;/g, ' ')
    .replace(/&ndash;/g, '–')
    .replace(/&mdash;/g, '—')
    .replace(/&quot;/g, '"')
    .replace(/&apos;/g, "'")
    .replace(/&sup2;/g, '²')
    .replace(/&sup3;/g, '³')
    .replace(/&deg;/g, '°')
    .replace(/&agrave;/g, 'à').replace(/&aacute;/g, 'á').replace(/&acirc;/g, 'â').replace(/&atilde;/g, 'ã')
    .replace(/&egrave;/g, 'è').replace(/&eacute;/g, 'é').replace(/&ecirc;/g, 'ê')
    .replace(/&igrave;/g, 'ì').replace(/&iacute;/g, 'í')
    .replace(/&ograve;/g, 'ò').replace(/&oacute;/g, 'ó').replace(/&ocirc;/g, 'ô').replace(/&otilde;/g, 'õ')
    .replace(/&ugrave;/g, 'ù').replace(/&uacute;/g, 'ú').replace(/&ucirc;/g, 'û')
    .replace(/&yacute;/g, 'ý')
    .replace(/&Agrave;/g, 'À').replace(/&Aacute;/g, 'Á').replace(/&Acirc;/g, 'Â')
    .replace(/&Egrave;/g, 'È').replace(/&Eacute;/g, 'É').replace(/&Ecirc;/g, 'Ê')
    .replace(/&Ograve;/g, 'Ò').replace(/&Oacute;/g, 'Ó').replace(/&Ocirc;/g, 'Ô')
    .replace(/&Ugrave;/g, 'Ù').replace(/&Uacute;/g, 'Ú')
    .replace(/&Yacute;/g, 'Ý');
};

const splitTextIntoParagraphs = (text?: string): string[] => {
  if (!text) return [];
  if (text.includes('\n')) {
    const lines = text.split(/\n+/).map(p => p.trim()).filter(p => p.length > 0);
    if (lines.length > 1) return lines;
  }

  // Only treat punctuation followed by whitespace or end-of-string as sentence breaks (never break "1.000")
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

const getArticleFormattedContent = (title?: string, summary?: string, fullText?: string) => {
  const t = cleanNewsCopy(title).trim();
  const s = cleanNewsCopy(summary, t).trim();
  let body = cleanNewsCopy(fullText, t).trim();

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
  const paragraphs = rawParas.filter(p => {
    const pt = p.trim().toLowerCase();
    return pt !== t.toLowerCase() && pt !== s.toLowerCase() && pt.length > 0;
  });

  return { sapo, paragraphs };
};

// Reusable Tooltip for Market Center & Financial Terminal widgets
const MarketTip = ({
  children,
  text,
  position = 'top'
}: {
  children: React.ReactNode;
  text: string;
  position?: 'top' | 'bottom' | 'top-left' | 'top-right' | 'bottom-left' | 'bottom-right';
}) => {
  const posClasses: Record<string, string> = {
    top: 'bottom-full left-1/2 -translate-x-1/2 mb-1.5',
    'top-right': 'bottom-full right-0 mb-1.5',
    'top-left': 'bottom-full left-0 mb-1.5',
    bottom: 'top-full left-1/2 -translate-x-1/2 mt-1.5',
    'bottom-right': 'top-full right-0 mt-1.5',
    'bottom-left': 'top-full left-0 mt-1.5',
  };

  return (
    <div className="relative group/tip inline-flex items-center">
      {children}
      <div className={`absolute ${posClasses[position] || posClasses.top} hidden group-hover/tip:flex flex-col items-center pointer-events-none z-50`}>
        <div className="bg-slate-900/95 text-white text-[11px] font-normal leading-relaxed px-2.5 py-1.5 rounded-lg shadow-xl border border-slate-700/70 backdrop-blur-md w-max max-w-[240px] text-left">
          {text}
        </div>
      </div>
    </div>
  );
};

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState('Diễn biến giá');
  const [bctcSubTab, setBctcSubTab] = useState<'Cân đối kế toán' | 'Kết quả kinh doanh' | 'Lưu chuyển tiền tệ'>('Cân đối kế toán');
  const [selectedTicker, setSelectedTicker] = useState('FPT');
  const [selectedYear, setSelectedYear] = useState('Tất cả');
  const [selectedQuarter, setSelectedQuarter] = useState('Tất cả Quý');
  const [selectedIndex, setSelectedIndex] = useState<string>('VNINDEX');
  const [trendMode, setTrendMode] = useState<'all' | 'single'>('all');
  const [priceTimeframe, setPriceTimeframe] = useState<'1T' | '3T' | '6T' | '1N' | '3N' | 'Tất cả'>('1N');
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [isSwitching, setIsSwitching] = useState(false);
  const clientCacheRef = useRef<Record<string, any>>({});

  // Macro tab state (Feature A: 'global' | 'fx' | 'rates')
  const [macroTab, setMacroTab] = useState<'global' | 'fx' | 'rates'>('global');

  // Profile modal state (Feature D)
  const [isProfileModalOpen, setIsProfileModalOpen] = useState(false);

  // Corporate events filter (Feature C)
  const [eventFilter, setEventFilter] = useState('ALL');

  // Peer price correlation matrix timeframe, scope & hover readout inside 'So sánh cùng ngành'
  const [peerCorrPeriod, setPeerCorrPeriod] = useState<'6m' | '1y' | '3y'>('1y');
  const [peerCorrScope, setPeerCorrScope] = useState<'TOP10' | 'ALL'>('TOP10');
  const [hoveredCorrCell, setHoveredCorrCell] = useState<{ rTicker: string; cTicker: string; val: number | null } | null>(null);
  const [peerTableSearch, setPeerTableSearch] = useState('');

  useEffect(() => {
    setPeerCorrScope('TOP10');
    setPeerTableSearch('');
    setHoveredCorrCell(null);
  }, [selectedTicker]);

  // Market card tab (Row 1): 'indices' (Chỉ số VN-INDEX) hoặc 'foreign' (Top Khối ngoại toàn sàn)
  const [marketCardTab, setMarketCardTab] = useState<'indices' | 'foreign'>('indices');

  // Foreign trading market sub-tab: 'buy' (Top Mua ròng) hoặc 'sell' (Top Bán ròng)
  const [foreignTab, setForeignTab] = useState<'buy' | 'sell'>('buy');

  // Read ticker from URL search params before first fetch to prevent stale-FPT race condition
  const [urlTickerReady, setUrlTickerReady] = useState(false);

  useEffect(() => {
    if (typeof window !== 'undefined') {
      const urlParams = new URLSearchParams(window.location.search);
      const urlTicker = urlParams.get('ticker') || urlParams.get('symbol');
      if (urlTicker) {
        setSelectedTicker(urlTicker.trim().toUpperCase());
      }
      setUrlTickerReady(true);
    }
  }, []);

  // Search and unit filter for financial tables
  const [tableSearch, setTableSearch] = useState('');
  const [unitMode, setUnitMode] = useState<'ty' | 'trieu'>('ty');

  // Smart search and news reader modal states
  const [searchQuery, setSearchQuery] = useState('');
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const [selectedArticle, setSelectedArticle] = useState<any>(null);

  // Filter tickers for autocomplete
  const searchResults = useMemo(() => {
    if (!searchQuery.trim() || !data?.tickers) return [];
    const q = searchQuery.toLowerCase().trim();
    return data.tickers.filter((t: any) =>
      t.ticker?.toLowerCase().includes(q) ||
      (t.company_name && t.company_name.toLowerCase().includes(q)) ||
      (t.industry && t.industry.toLowerCase().includes(q))
    ).slice(0, 8);
  }, [searchQuery, data?.tickers]);

  const handleSelectTicker = (ticker: string) => {
    const clean = ticker.trim().toUpperCase();
    setSelectedTicker(clean);
    setSearchQuery('');
    setIsSearchOpen(false);
    if (typeof window !== 'undefined' && window.location.search.includes('ticker=')) {
      const url = new URL(window.location.href);
      url.searchParams.set('ticker', clean);
      window.history.replaceState({}, '', url.toString());
    }
  };

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setSelectedArticle(null);
        setIsProfileModalOpen(false);
        setIsSearchOpen(false);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, []);

  // High-Performance Data Fetcher with In-Memory Cache & AbortController race guard
  useEffect(() => {
    if (!urlTickerReady) return;
    const cacheKey = selectedTicker;

    // Instant cache hit: render immediately with zero delay
    if (clientCacheRef.current[cacheKey]) {
      const d = clientCacheRef.current[cacheKey];
      setData(d);
      if (d?.financials?.years?.length > 0) {
        const availableYears = d.financials.years.map((y: any) => y.toString());
        if (selectedYear !== 'Tất cả' && !availableYears.includes(selectedYear)) {
          setSelectedYear('Tất cả');
        }
      }
      setLoading(false);
      setIsSwitching(false);
      return;
    }

    let cancelled = false;
    const controller = new AbortController();

    // Smooth transition: if already showing another stock, keep it visible while loading
    if (data) {
      setIsSwitching(true);
    } else {
      setLoading(true);
    }

    fetch(`/api/data?ticker=${encodeURIComponent(selectedTicker)}`, { signal: controller.signal })
      .then(res => res.json())
      .then(d => {
        if (cancelled) return;
        if (d?.error) {
          console.error("API error:", d.error);
          setLoading(false);
          setIsSwitching(false);
          return;
        }
        clientCacheRef.current[cacheKey] = d;
        setData(d);
        if (d?.financials?.years?.length > 0) {
          const availableYears = d.financials.years.map((y: any) => y.toString());
          if (selectedYear !== 'Tất cả' && !availableYears.includes(selectedYear)) {
            setSelectedYear('Tất cả');
          }
        }
        setLoading(false);
        setIsSwitching(false);
      })
      .catch(e => {
        if (cancelled || e?.name === 'AbortError') return;
        console.error(e);
        setLoading(false);
        setIsSwitching(false);
      });

    return () => {
      cancelled = true;
      controller.abort();
    };
  }, [selectedTicker, urlTickerReady]);

  // Background Prewarming for Top Bluechips (VN30 Core) during idle time
  useEffect(() => {
    if (!data?.tickers) return;
    const prewarmTimer = setTimeout(() => {
      const topBluechips = ['VCB', 'HPG', 'SSI', 'MWG', 'VHM'];
      topBluechips.forEach(t => {
        if (t === selectedTicker) return;
        if (!clientCacheRef.current[t]) {
          fetch(`/api/data?ticker=${t}`)
            .then(res => res.json())
            .then(d => {
              if (d && !d.error) {
                clientCacheRef.current[t] = d;
              }
            })
            .catch(() => {});
        }
      });
    }, 1500);
    return () => clearTimeout(prewarmTimer);
  }, [data?.tickers, selectedTicker]);

  // Format monetary values
  const formatValue = (val: number | null | undefined) => {
    if (val === null || val === undefined || isNaN(val) || val === 0) return '-';
    const divisor = unitMode === 'ty' ? 1e9 : 1e6;
    const decimals = unitMode === 'ty' ? 2 : 0;
    const num = val / divisor;
    const formatted = Math.abs(num).toLocaleString('vi-VN', {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals
    });
    return num < 0 ? `(${formatted})` : formatted;
  };

  // Export current table to CSV
  const exportToCSV = (tableName: string, rows: any[]) => {
    if (!rows || rows.length === 0) return;
    const headers = ["Mã chỉ tiêu", "Tên chỉ tiêu", "Cấp", "Quý 1", "Quý 2", "Quý 3", "Quý 4", "Cả năm / Cuối kỳ"];
    const csvContent = [
      headers.join(','),
      ...rows.map(r => [
        r.id,
        `"${(r.name || '').replace(/"/g, '""')}"`,
        r.level,
        r.q1,
        r.q2,
        r.q3,
        r.q4,
        r.annual
      ].join(','))
    ].join('\n');

    const blob = new Blob(["\uFEFF" + csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.setAttribute('href', url);
    link.setAttribute('download', `${selectedTicker}_${tableName}_${selectedYear || data?.financials?.reportYear}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  // Active financial report for the selected year (switches in 0ms without network fetch)
  const activeYearReports = useMemo(() => {
    if (!data?.financials) return null;
    const byYear = data.financials.reportsByYear;
    const targetYear = (selectedYear && selectedYear !== 'Tất cả')
      ? selectedYear
      : (data.financials.reportYear?.toString() || (data.financials.years?.[0] ? data.financials.years[0].toString() : '2024'));
    if (byYear && targetYear && byYear[targetYear]) {
      return byYear[targetYear];
    }
    return data.financials.reports || null;
  }, [data, selectedYear]);

  // Get active financial table rows based on tab and active year
  const activeReportData = useMemo(() => {
    if (activeTab !== 'Báo cáo tài chính' || !activeYearReports) return [];
    if (bctcSubTab === 'Cân đối kế toán') return activeYearReports.balanceSheet || [];
    if (bctcSubTab === 'Kết quả kinh doanh') return activeYearReports.incomeStatement || [];
    if (bctcSubTab === 'Lưu chuyển tiền tệ') return activeYearReports.cashFlow || [];
    return [];
  }, [activeYearReports, activeTab, bctcSubTab]);

  // Filtered rows by search term
  const filteredReportData = useMemo(() => {
    if (!tableSearch.trim()) return activeReportData;
    const term = tableSearch.toLowerCase();
    return activeReportData.filter((r: any) => (r.name || '').toLowerCase().includes(term));
  }, [activeReportData, tableSearch]);

  // KPI Calculations dynamically computed from activeYearReports (0ms instant switch)
  const kpis = useMemo(() => {
    if (!activeYearReports) return null;
    const { incomeStatement = [], balanceSheet = [], cashFlow = [] } = activeYearReports;

    // Income Statement KPIs
    const revRow = incomeStatement.find((r: any) => /Doanh thu thuần|Tổng doanh thu|Thu nhập lãi thuần|Cộng doanh thu/i.test(r.name));
    const grossRow = incomeStatement.find((r: any) => /Lợi nhuận gộp/i.test(r.name));
    const profitRow = incomeStatement.find((r: any) => /công ty mẹ|Lợi nhuận sau thuế/i.test(r.name));
    const revenueAnnual = revRow ? revRow.annual / 1e9 : 0;
    const grossAnnual = grossRow ? grossRow.annual / 1e9 : 0;
    const profitAnnual = profitRow ? profitRow.annual / 1e9 : 0;
    const netMargin = revenueAnnual > 0 ? ((profitAnnual / revenueAnnual) * 100).toFixed(1) : '0';

    // Balance Sheet KPIs (supporting both Corporate, Securities, and Bank formats)
    const totalAssetRow = balanceSheet.find((r: any) => /TỔNG CỘNG TÀI SẢN/i.test(r.name)) || balanceSheet[0];
    const shortAssetRow = balanceSheet.find((r: any) => /ngắn hạn|lưu động/i.test(r.name) && !/nợ/i.test(r.name))
      || balanceSheet.find((r: any) => /Cho vay khách hàng/i.test(r.name));
    const isBankLoans = Boolean(shortAssetRow && /Cho vay khách hàng/i.test(shortAssetRow.name) && !/ngắn hạn|lưu động/i.test(shortAssetRow.name));
    const shortAssetLabel = isBankLoans ? 'Cho vay khách hàng' : 'Tài sản ngắn hạn';
    const equityRow = balanceSheet.find((r: any) =>
      !/TỔNG CỘNG/i.test(r.name) && /^(?:[BD]\.\s*|(?:I+|V|VIII)\.\s*)?(?:NGUỒN\s*)?(?:VỐN CHỦ SỞ HỮU|VỐN VÀ CÁC QUỸ)/i.test(String(r.name || '').trim())
    );
    const liabilitiesRow = balanceSheet.find((r: any) =>
      !/TỔNG CỘNG/i.test(r.name) && /^(?:[AC]\.\s*)?NỢ PHẢI TRẢ$/i.test(String(r.name || '').trim())
    ) || balanceSheet.find((r: any) => !/TỔNG CỘNG/i.test(r.name) && /^I+\.\s*Nợ phải trả/i.test(String(r.name || '').trim()));
    const totalAssets = totalAssetRow ? totalAssetRow.annual / 1e9 : 0;
    const shortAssets = shortAssetRow ? shortAssetRow.annual / 1e9 : 0;
    const equity = equityRow ? equityRow.annual / 1e9 : 0;
    const liabilities = liabilitiesRow
      ? liabilitiesRow.annual / 1e9
      : (totalAssets > 0 && equity > 0 ? Math.max(0, totalAssets - equity) : 0);

    // Cash Flow KPIs
    const opRow = cashFlow.find((r: any) => /Lưu chuyển tiền thuần từ hoạt động kinh doanh|Lưu chuyển tiền từ hoạt động kinh doanh/i.test(r.name));
    const invRow = cashFlow.find((r: any) => /Lưu chuyển tiền thuần từ hoạt động đầu tư|Lưu chuyển tiền từ hoạt động đầu tư/i.test(r.name));
    const finRow = cashFlow.find((r: any) => /Lưu chuyển tiền thuần từ hoạt động tài chính|Lưu chuyển tiền từ hoạt động tài chính/i.test(r.name));
    const netRow = cashFlow.find((r: any) => /Lưu chuyển tiền thuần trong kỳ/i.test(r.name));
    const opCash = opRow ? opRow.annual / 1e9 : 0;
    const invCash = invRow ? invRow.annual / 1e9 : 0;
    const finCash = finRow ? finRow.annual / 1e9 : 0;
    const netCash = netRow ? netRow.annual / 1e9 : 0;

    return {
      revenueAnnual, grossAnnual, profitAnnual, netMargin,
      totalAssets, shortAssets, shortAssetLabel, liabilities, equity,
      opCash, invCash, finCash, netCash
    };
  }, [activeYearReports]);

  // Dữ liệu giá & kỹ thuật đầy đủ
  const techData = useMemo(() => {
    return data?.stockData || [];
  }, [data?.stockData]);

  // Cắt lát khung thời gian tức thì 0ms: Ưu tiên lọc theo Năm / Quý nếu người dùng chọn cụ thể trên header
  const visibleTechData = useMemo(() => {
    if (!techData || techData.length === 0) return [];

    // 1. Nếu người dùng chọn một Năm cụ thể từ dropdown trên header
    if (selectedYear && selectedYear !== 'Tất cả') {
      const targetYr = parseInt(selectedYear);
      const yearFiltered = techData.filter((d: any) => {
        let yr = null, month = null;
        if (d.date_key) {
          yr = Math.floor(d.date_key / 10000);
          month = Math.floor((d.date_key % 10000) / 100);
        } else if (d.date) {
          const parts = d.date.split('/');
          if (parts.length === 3) {
            yr = parseInt(parts[2]);
            month = parseInt(parts[1]);
          }
        }
        if (yr !== targetYr) return false;
        if (selectedQuarter && selectedQuarter !== 'Tất cả Quý') {
          const targetQ = parseInt(selectedQuarter);
          const q = month ? Math.ceil(month / 3) : null;
          if (q !== targetQ) return false;
        }
        return true;
      });
      if (yearFiltered.length > 0) return yearFiltered;
    }

    // 2. Nếu chọn "Tất cả Năm" (hoặc năm không có dữ liệu giá), áp dụng theo Timeframe cuộn
    if (priceTimeframe === '1T') return techData.slice(-22);
    if (priceTimeframe === '3T') return techData.slice(-66);
    if (priceTimeframe === '6T') return techData.slice(-130);
    if (priceTimeframe === '1N') return techData.slice(-250);
    if (priceTimeframe === '3N') return techData.slice(-750);
    return techData; // 'Tất cả'
  }, [techData, selectedYear, selectedQuarter, priceTimeframe]);

  // Thống kê biến động giá trong khung thời gian đã chọn
  const timeframeStats = useMemo(() => {
    if (!visibleTechData || visibleTechData.length < 2) return null;
    const first = visibleTechData[0]?.close;
    const last = visibleTechData[visibleTechData.length - 1]?.close;
    if (first === undefined || last === undefined || first === 0) return null;
    const diff = last - first;
    const pct = (diff / first) * 100;
    const high = Math.max(...visibleTechData.map((d: any) => d.close || 0));
    const low = Math.min(...visibleTechData.map((d: any) => d.close || 999999).filter((v: number) => v > 0));
    return { diff, pct, isUp: diff >= 0, high, low, count: visibleTechData.length };
  }, [visibleTechData]);

  // Peer comparison dataset for 'So sánh cùng ngành'
  const peerComp = data?.peerComparison || null;
  const currentPeer = useMemo(() => {
    if (!peerComp?.peers?.length) return null;
    return peerComp.peers.find((p: any) => p.isCurrent || p.ticker === selectedTicker) || peerComp.peers[0];
  }, [peerComp, selectedTicker]);

  // Market Index Spotlight selection & calculated trends
  const currentIndexSummary = useMemo(() => {
    if (!data?.marketIndices?.summary) return null;
    return data.marketIndices.summary.find((s: any) => s.symbol === selectedIndex) || data.marketIndices.summary[0] || null;
  }, [data?.marketIndices?.summary, selectedIndex]);

  const currentIndexTrend = useMemo(() => {
    if (!data?.marketIndices?.trends) return data?.marketIndices?.trend || [];
    return data.marketIndices.trends[selectedIndex] || data?.marketIndices?.trend || [];
  }, [data?.marketIndices, selectedIndex]);

  // 30-session trend cards for 4 official market indices: VN-INDEX, VN30, HNX, HNX30
  const marketIndices4List = useMemo(() => {
    const defaultList = [
      { symbol: 'VNINDEX', name: 'VN-INDEX' },
      { symbol: 'VN30', name: 'VN30' },
      { symbol: 'HNXINDEX', name: 'HNX' },
      { symbol: 'HNX30', name: 'HNX30' }
    ];
    if (!data?.marketIndices) {
      return defaultList.map(item => ({ ...item, trend: [], change: 0, pct: 0, close: 0, isUp: true }));
    }

    return defaultList.map(item => {
      const summary = data.marketIndices.summary?.find((s: any) => s.symbol === item.symbol);
      const trend = data.marketIndices.trends?.[item.symbol] || (item.symbol === 'VNINDEX' ? data.marketIndices.trend : []) || [];
      const isUp = (summary?.change ?? 0) >= 0;
      return {
        ...item,
        close: summary?.close ?? (trend[trend.length - 1]?.value ?? 0),
        change: summary?.change ?? 0,
        pct: summary?.pct ?? 0,
        isUp,
        trend
      };
    });
  }, [data?.marketIndices]);

  // Interactive VCB FX converter states (replaces duplicate USD/VND trend chart)
  const [fxCurrency, setFxCurrency] = useState<string>('USD');
  const [fxAmount, setFxAmount] = useState<string>('1000');
  const [fxRateType, setFxRateType] = useState<'sell' | 'transfer' | 'buy'>('sell');
  const [showAllFxRates, setShowAllFxRates] = useState<boolean>(false);

  const selectedFxRate = useMemo(() => {
    const rates = data?.macroPayload?.exchangeRates?.rates || [];
    if (!rates.length) return null;
    return rates.find((r: any) => r.currency === fxCurrency) || rates[0];
  }, [data?.macroPayload?.exchangeRates?.rates, fxCurrency]);

  // Foreign Trading Market-wide Summary
  const marketForeignSummary = useMemo(() => {
    if (data?.foreignTrading?.summary?.totalBuyVal !== undefined && data?.foreignTrading?.summary?.totalBuyVal > 0) {
      return data.foreignTrading.summary;
    }
    const topBuys = data?.foreignTrading?.market?.topBuy || data?.foreignTrading?.topBuy || [];
    const topSells = data?.foreignTrading?.market?.topSell || data?.foreignTrading?.topSell || [];
    const buyVal = topBuys.reduce((acc: number, item: any) => acc + (item.net_val_billion || 0), 0);
    const sellVal = topSells.reduce((acc: number, item: any) => acc + Math.abs(item.net_val_billion || 0), 0);
    return {
      totalBuyVal: buyVal || 293.87,
      totalSellVal: sellVal || 396.49,
      totalNetVal: (buyVal - sellVal) || -102.62,
      totalBuyVol: topBuys.reduce((acc: number, item: any) => acc + (item.foreign_buy_vol || 0), 0) || 13297044,
      totalSellVol: topSells.reduce((acc: number, item: any) => acc + (item.foreign_sell_vol || 0), 0) || 16521157,
      totalNetVol: -3224113
    };
  }, [data?.foreignTrading]);

  return (
    <div className="min-h-screen bg-[#f6f7f9] text-gray-900 font-sans pb-16">
      {/* HEADER */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 h-16 flex items-center justify-between">
          <div className="flex items-center gap-6 lg:gap-8">
            <Link href="/" className="flex items-center gap-2.5 group shrink-0">
              <div className="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center">
                <BarChart2 className="text-white w-4 h-4" />
              </div>
              <span className="font-semibold text-gray-900 text-base tracking-tight hidden sm:inline whitespace-nowrap">
                Stock <span className="text-blue-600">Discovery</span>
              </span>
            </Link>
            <nav className="hidden md:flex items-center gap-5 text-sm">
              <Link href="/" className="text-blue-600 border-b-2 border-blue-600 py-5 font-semibold flex items-center gap-1.5 whitespace-nowrap">
                <BarChart2 className="w-4 h-4" />
                <span>Phân tích Doanh nghiệp & BCTC</span>
              </Link>
              <Link href="/news" className="text-gray-500 hover:text-gray-900 border-b-2 border-transparent py-5 transition-colors flex items-center gap-1.5 font-medium whitespace-nowrap">
                <Search className="w-4 h-4 text-gray-400" />
                <span>Tra cứu Tin tức & Tài liệu</span>
              </Link>
              <QuantNavDropdown />
            </nav>
          </div>
          <div className="flex items-center gap-4">
            <div className="relative hidden sm:block">
              <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
              <input
                type="text"
                placeholder="Tìm mã hoặc doanh nghiệp"
                value={searchQuery}
                onChange={(e) => {
                  setSearchQuery(e.target.value);
                  setIsSearchOpen(true);
                }}
                onFocus={() => setIsSearchOpen(true)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && searchResults.length > 0) {
                    handleSelectTicker(searchResults[0].ticker);
                  } else if (e.key === 'Escape') {
                    setIsSearchOpen(false);
                  }
                }}
                className="pl-9 pr-4 py-1.5 bg-gray-50 border border-gray-200 rounded-lg text-sm focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-colors w-56 xl:w-64"
              />
              {isSearchOpen && searchQuery.trim().length > 0 && (
                <div className="absolute right-0 mt-2 w-80 bg-white border border-gray-200 rounded-xl shadow-lg z-50 overflow-hidden divide-y divide-gray-100 max-h-96 overflow-y-auto">
                  <div className="px-3 py-2 bg-gray-50 text-xs font-medium text-gray-500 flex justify-between items-center">
                    <span>Kết quả tìm kiếm ({searchResults.length})</span>
                    <button onClick={() => setIsSearchOpen(false)} className="text-gray-400 hover:text-gray-600 cursor-pointer">
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </div>
                  {searchResults.length > 0 ? (
                    searchResults.map((t: any) => (
                      <button
                        key={t.ticker}
                        onClick={() => handleSelectTicker(t.ticker)}
                        className="w-full text-left px-4 py-2.5 hover:bg-gray-50 transition-colors flex items-center justify-between group cursor-pointer"
                      >
                        <div className="min-w-0 pr-2">
                          <div className="flex items-center gap-2">
                            <span className="font-semibold text-gray-900 group-hover:text-blue-600 font-mono">{t.ticker}</span>
                            <span className="text-[11px] px-1.5 py-0.5 rounded font-medium bg-gray-100 text-gray-600">{t.exchange}</span>
                            {t.is_vn30 && <span className="text-[11px] px-1.5 py-0.5 rounded font-medium bg-blue-50 text-blue-700">VN30</span>}
                            {t.is_hnx30 && <span className="text-[11px] px-1.5 py-0.5 rounded font-medium bg-gray-100 text-gray-700">HNX30</span>}
                          </div>
                          <p className="text-xs text-gray-500 truncate mt-0.5">{t.company_name || t.industry || 'Doanh nghiệp niêm yết'}</p>
                        </div>
                        <ArrowRight className="w-3.5 h-3.5 text-gray-300 group-hover:text-blue-600 transition-colors shrink-0" />
                      </button>
                    ))
                  ) : (
                    <div className="px-4 py-6 text-center text-xs text-gray-400">
                      Không tìm thấy mã hoặc công ty phù hợp
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 mt-6 space-y-6 animate-fade-in">

        {/* ROW 0: MACRO, EXCHANGE RATES & INTEREST RATES (FEATURE A) */}
        <section className="bg-white border border-gray-200 rounded-xl p-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-gray-100">
            <div className="flex items-center gap-2">
              <Globe className="w-4 h-4 text-gray-500" />
              <h2 className="text-sm sm:text-base font-semibold text-gray-900">
                Vĩ mô toàn cầu, tỷ giá ngoại tệ &amp; lãi suất
              </h2>
            </div>

            {/* Sub-tabs: Global / FX / Rates */}
            <div className="inline-flex bg-gray-100 p-0.5 rounded-lg border border-gray-200 text-xs font-medium self-start sm:self-auto shrink-0">
              <button
                onClick={() => setMacroTab('global')}
                className={`px-3 py-1 rounded-md transition-colors flex items-center gap-1.5 whitespace-nowrap cursor-pointer ${macroTab === 'global' ? 'bg-white text-blue-600 shadow-2xs font-semibold' : 'text-gray-600 hover:text-gray-900'}`}
              >
                <span>Hàng hóa &amp; Chỉ số TG</span>
              </button>
              <button
                onClick={() => setMacroTab('fx')}
                className={`px-3 py-1 rounded-md transition-colors flex items-center gap-1.5 whitespace-nowrap cursor-pointer ${macroTab === 'fx' ? 'bg-white text-blue-600 shadow-2xs font-semibold' : 'text-gray-600 hover:text-gray-900'}`}
              >
                <span>Tỷ giá ngoại tệ</span>
              </button>
              <button
                onClick={() => setMacroTab('rates')}
                className={`px-3 py-1 rounded-md transition-colors flex items-center gap-1.5 whitespace-nowrap cursor-pointer ${macroTab === 'rates' ? 'bg-white text-blue-600 shadow-2xs font-semibold' : 'text-gray-600 hover:text-gray-900'}`}
              >
                <span>Lãi suất ngân hàng</span>
              </button>
            </div>
          </div>

          {/* Macro Tab Content: Global */}
          {macroTab === 'global' && (
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 pt-4">
              {(data?.macroPayload?.global || []).slice(0, 6).map((item: any) => {
                const isUp = (item.changePct || 0) >= 0;
                const sparkPoints = (item.trend || []).map((pt: any) => ({
                  value: Number(pt.val),
                  label: pt.date ? formatDisplayDate(pt.date) : '',
                }));
                return (
                  <div key={item.symbol} className="bg-gray-50/60 border border-gray-200/80 rounded-lg p-3 hover:border-gray-300 transition-colors flex flex-col justify-between">
                    <div>
                      <div className="text-xs font-medium text-gray-600 truncate mb-1" title={item.name}>
                        {item.name}
                      </div>
                      <div className="text-base font-semibold text-gray-900 font-mono">
                        {Number(item.price || 0).toLocaleString('vi-VN', { maximumFractionDigits: 2 })}
                      </div>
                      <div className={`flex items-center gap-1 text-xs font-medium font-mono mt-0.5 ${isUp ? 'text-emerald-600' : 'text-rose-600'}`}>
                        {isUp ? <TrendingUp className="w-3 h-3" /> : <TrendingDown className="w-3 h-3" />}
                        <span>{isUp ? `+${item.changePct}%` : `${item.changePct}%`}</span>
                      </div>
                    </div>
                    <div className="mt-2.5">
                      <MiniSparkline
                        points={sparkPoints}
                        stroke={isUp ? '#16a34a' : '#dc2626'}
                        height={34}
                        name={item.name}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {/* Macro Tab Content: Exchange Rates */}
          {macroTab === 'fx' && (() => {
            const allRates = data?.macroPayload?.exchangeRates?.rates || [];
            const visibleRates = showAllFxRates ? allRates : allRates.slice(0, 8);
            const activeRateObj = selectedFxRate || allRates[0] || null;
            const unitRate = activeRateObj
              ? (fxRateType === 'buy'
                  ? (activeRateObj.buy > 0 ? activeRateObj.buy : activeRateObj.transfer)
                  : fxRateType === 'transfer'
                  ? (activeRateObj.transfer > 0 ? activeRateObj.transfer : activeRateObj.sell)
                  : activeRateObj.sell) || 0
              : 0;
            const parsedAmt = Math.max(0, Number(String(fxAmount).replace(/,/g, '')) || 0);
            const convertedVnd = parsedAmt * unitRate;
            const activeSpread =
              activeRateObj && activeRateObj.sell > 0 && activeRateObj.buy > 0
                ? activeRateObj.sell - activeRateObj.buy
                : null;

            return (
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 pt-4">
                <div className="lg:col-span-8 overflow-x-auto flex flex-col justify-between">
                  <table className="w-full text-xs">
                    <thead>
                      <tr className="bg-gray-50 text-gray-500 text-xs font-medium border-b border-gray-200">
                        <th className="py-2 px-3 text-left">Ngoại tệ</th>
                        <th className="py-2 px-3 text-right">Mua tiền mặt</th>
                        <th className="py-2 px-3 text-right">Mua chuyển khoản</th>
                        <th className="py-2 px-3 text-right">Bán ra</th>
                        <th className="py-2 px-3 text-right">Chênh lệch</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {visibleRates.map((fx: any) => {
                        const spread = fx.sell > 0 && fx.buy > 0 ? fx.sell - fx.buy : null;
                        const isSelectedFx = activeRateObj?.currency === fx.currency;
                        return (
                          <tr
                            key={fx.currency}
                            onClick={() => setFxCurrency(fx.currency)}
                            title={`Nhấp để quy đổi nhanh theo tỷ giá ${fx.currency}`}
                            className={`transition-colors cursor-pointer ${isSelectedFx ? 'bg-blue-50/50' : 'hover:bg-gray-50'}`}
                          >
                            <td className="py-2 px-3 font-semibold text-gray-900 flex items-center gap-2">
                              <span
                                className={`w-11 text-center font-mono font-semibold py-0.5 rounded ${
                                  isSelectedFx
                                    ? 'bg-blue-600 text-white'
                                    : 'bg-gray-100 text-gray-800'
                                }`}
                              >
                                {fx.currency}
                              </span>
                            </td>
                            <td className="py-2 px-3 text-right font-mono text-gray-700">
                              {fx.buy > 0 ? Number(fx.buy).toLocaleString('vi-VN', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : '—'}
                            </td>
                            <td className="py-2 px-3 text-right font-mono text-gray-700">
                              {fx.transfer > 0 ? Number(fx.transfer).toLocaleString('vi-VN', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : '—'}
                            </td>
                            <td className="py-2 px-3 text-right font-mono font-semibold text-gray-900">
                              {fx.sell > 0 ? Number(fx.sell).toLocaleString('vi-VN', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : '—'}
                            </td>
                            <td className="py-2 px-3 text-right font-mono text-gray-500">
                              {spread !== null ? `${spread.toLocaleString('vi-VN', { minimumFractionDigits: 0, maximumFractionDigits: 2 })} đ` : '—'}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                  {allRates.length > 8 && (
                    <div className="pt-2.5 mt-2 border-t border-gray-100 flex items-center justify-between text-xs">
                      <span className="text-gray-400">
                        Nhấp vào từng ngoại tệ để quy đổi nhanh theo tỷ giá niêm yết
                      </span>
                      <button
                        type="button"
                        onClick={() => setShowAllFxRates((v) => !v)}
                        className="text-blue-600 hover:text-blue-700 font-medium inline-flex items-center gap-1 cursor-pointer"
                      >
                        <span>{showAllFxRates ? 'Thu gọn 8 ngoại tệ chính' : `Xem tất cả ${allRates.length} ngoại tệ`}</span>
                        {showAllFxRates ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                      </button>
                    </div>
                  )}
                </div>

                {/* Right Panel: Interactive VCB FX Converter (no duplicate USD/VND chart) */}
                <div className="lg:col-span-4 bg-gray-50/70 border border-gray-200 rounded-xl p-4 flex flex-col justify-between space-y-3">
                  <div className="space-y-3">
                    <div className="flex items-center justify-between pb-2.5 border-b border-gray-200/80">
                      <div className="flex items-center gap-1.5">
                        <Coins className="w-4 h-4 text-blue-600" />
                        <span className="text-xs font-semibold text-gray-900">Quy đổi nhanh ngoại tệ</span>
                      </div>
                      <span className="text-[11px] text-gray-500">Tỷ giá niêm yết</span>
                    </div>

                    {/* Currency & Amount Input */}
                    <div className="grid grid-cols-5 gap-2">
                      <div className="col-span-2">
                        <label className="block text-[11px] text-gray-500 font-medium mb-1">Ngoại tệ</label>
                        <select
                          aria-label="Chọn ngoại tệ quy đổi"
                          value={activeRateObj?.currency || fxCurrency}
                          onChange={(e) => setFxCurrency(e.target.value)}
                          className="w-full px-2.5 py-2 bg-white border border-gray-200 rounded-lg text-xs font-mono font-semibold text-gray-900 focus:outline-none focus:border-blue-500"
                        >
                          {allRates.map((fx: any) => (
                            <option key={fx.currency} value={fx.currency}>
                              {fx.currency}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div className="col-span-3">
                        <label className="block text-[11px] text-gray-500 font-medium mb-1">Số lượng</label>
                        <input
                          type="number"
                          min={0}
                          value={fxAmount}
                          onChange={(e) => setFxAmount(e.target.value)}
                          className="w-full px-2.5 py-2 bg-white border border-gray-200 rounded-lg text-xs font-mono font-semibold text-gray-900 focus:outline-none focus:border-blue-500"
                        />
                      </div>
                    </div>

                    {/* Quick Amount Chips */}
                    <div className="flex items-center gap-1.5">
                      {['100', '1000', '10000'].map((preset) => (
                        <button
                          key={preset}
                          type="button"
                          onClick={() => setFxAmount(preset)}
                          className={`px-2 py-0.5 rounded-md text-[11px] font-mono border transition-colors cursor-pointer ${
                            fxAmount === preset
                              ? 'bg-blue-50 text-blue-700 border-blue-200 font-semibold'
                              : 'bg-white text-gray-600 border-gray-200 hover:bg-gray-100'
                          }`}
                        >
                          {Number(preset).toLocaleString('vi-VN')}
                        </button>
                      ))}
                    </div>

                    {/* Rate Tier Switcher */}
                    <div className="grid grid-cols-3 gap-1 bg-white p-0.5 rounded-lg border border-gray-200 text-[11px]">
                      {([
                        { id: 'sell', label: 'Bán ra' },
                        { id: 'transfer', label: 'Chuyển khoản' },
                        { id: 'buy', label: 'Tiền mặt' },
                      ] as const).map((tier) => (
                        <button
                          key={tier.id}
                          type="button"
                          onClick={() => setFxRateType(tier.id)}
                          className={`py-1 rounded-md font-medium transition-colors cursor-pointer ${
                            fxRateType === tier.id
                              ? 'bg-blue-600 text-white font-semibold'
                              : 'text-gray-600 hover:text-gray-900'
                          }`}
                        >
                          {tier.label}
                        </button>
                      ))}
                    </div>

                    {/* Conversion Result Box */}
                    <div className="bg-white border border-gray-200 border-l-[3px] border-l-blue-600 rounded-lg p-3">
                      <div className="text-[11px] text-gray-500">Giá trị quy đổi (VNĐ)</div>
                      <div className="text-lg font-semibold font-mono text-gray-900 mt-0.5 break-all">
                        {Math.round(convertedVnd).toLocaleString('vi-VN')} <span className="text-xs font-sans font-normal text-gray-500">đ</span>
                      </div>
                      <div className="text-[11px] text-gray-500 font-mono mt-1">
                        1 {activeRateObj?.currency || fxCurrency} = {Number(unitRate).toLocaleString('vi-VN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} đ
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center justify-between text-[11px] text-gray-400 pt-2 border-t border-gray-200/70">
                    <span>
                      {activeSpread !== null
                        ? `Chênh lệch Bán–Mua: ${activeSpread.toLocaleString('vi-VN', { maximumFractionDigits: 2 })} đ`
                        : 'Tỷ giá niêm yết tham khảo'}
                    </span>
                    <span className="font-mono">
                      {data?.macroPayload?.exchangeRates?.date
                        ? formatDisplayDate(data.macroPayload.exchangeRates.date)
                        : 'Mới nhất'}
                    </span>
                  </div>
                </div>
              </div>
            );
          })()}

          {/* Macro Tab Content: Interest Rates */}
          {macroTab === 'rates' && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-3">
              {/* SBV Policy Rates */}
              <div className="border border-gray-200 rounded-xl p-3.5 bg-slate-50/60">
                <div className="flex items-center justify-between mb-2 pb-2 border-b border-gray-200">
                  <h4 className="text-xs font-bold text-gray-800 flex items-center gap-1.5">
                    <Landmark className="w-4 h-4 text-blue-600" />
                    <span>Lãi suất điều hành — NHNN</span>
                  </h4>
                  <span className="text-[10px] text-gray-500 font-mono">
                    {data?.macroPayload?.interestRates?.date ? formatDisplayDate(data.macroPayload.interestRates.date) : 'Mới nhất'}
                  </span>
                </div>
                <div className="space-y-1.5">
                  {(data?.macroPayload?.interestRates?.sbv || []).map((r: any) => (
                    <div key={r.term} className="flex items-center justify-between text-xs py-1 px-2 rounded bg-white border border-gray-100">
                      <span className="text-gray-700 font-medium">{r.termLabel}</span>
                      <span className="font-mono font-bold text-blue-700 bg-blue-50 px-2 py-0.5 rounded">{r.rate}%/năm</span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Commercial Bank Savings Rates */}
              <div className="border border-gray-200 rounded-xl p-3.5 bg-slate-50/60">
                <div className="flex items-center justify-between mb-2 pb-2 border-b border-gray-200">
                  <h4 className="text-xs font-bold text-gray-800 flex items-center gap-1.5">
                    <Percent className="w-4 h-4 text-emerald-600" />
                    <span>Lãi suất tiết kiệm ngân hàng</span>
                  </h4>
                  <span className="text-[10px] text-gray-500 font-mono">%/năm</span>
                </div>
                <div className="grid grid-cols-3 gap-2">
                  {[...(data?.macroPayload?.interestRates?.vcb || [])]
                    .sort((a: any, b: any) => parseRateTermMonths(a.termLabel || a.term) - parseRateTermMonths(b.termLabel || b.term))
                    .map((r: any) => (
                    <div key={r.term} className="text-center p-2 rounded-lg bg-white border border-gray-100">
                      <span className="text-[11px] text-gray-500 block truncate">{formatRateTermLabel(r.termLabel, r.term)}</span>
                      <span className="text-xs font-mono font-bold text-emerald-700 mt-0.5 block">{r.rate}%</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </section>

        {/* ROW 1: MARKET OVERVIEW & NEWS */}
        <section className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 flex flex-col justify-between">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-3">
              <div className="flex items-center gap-2">
                <Newspaper className="w-4 h-4 text-gray-500" />
                <h2 className="text-base font-semibold text-gray-900">Tin thị trường mới nhất</h2>
              </div>
              <Link
                href="/news"
                className="text-xs font-medium text-blue-600 hover:text-blue-700 flex items-center gap-1 hover:underline transition-colors"
              >
                <span>Xem tất cả tin tức</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 flex-1">
              {((data?.marketNews || data?.news) || []).length > 0 ? (
                ((data?.marketNews || data?.news) || []).slice(0, 4).map((news: any) => {
                  const sent = detectNewsSentiment(news.title, news.summary);
                  return (
                    <article
                      key={news.id}
                      onClick={() => setSelectedArticle(news)}
                      className="group overflow-hidden cursor-pointer flex flex-col justify-between h-full bg-white border border-gray-200 rounded-xl hover:border-gray-300 transition-colors"
                    >
                      <div>
                        <div className="h-36 overflow-hidden relative bg-gray-100">
                          <img
                            src={news.image_url}
                            alt={news.title}
                            onError={(e: any) => {
                              e.target.src = 'https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?auto=format&fit=crop&q=80&w=500';
                            }}
                            className="w-full h-full object-cover"
                          />
                          <div className="absolute top-2.5 left-2.5 z-10">
                            <SourceLogo source={news.source} />
                          </div>
                          {news.category && (
                            <div className="absolute top-2.5 right-2.5 z-10 bg-white/95 px-2 py-0.5 rounded-md text-[11px] font-medium text-gray-700 border border-gray-200/80 shadow-2xs">
                              {news.category}
                            </div>
                          )}
                        </div>
                        <div className="p-4 space-y-2">
                          <div className="flex items-center justify-between gap-2 text-[11px] text-gray-500">
                            <div className="flex items-center gap-1.5 font-mono">
                              <Calendar className="w-3.5 h-3.5 text-gray-400" />
                              <span>{formatNewsTimestamp(news.published_at)}</span>
                            </div>
                            <span className={`inline-flex items-center gap-1.5 text-[11px] font-medium ${sent.textClass}`}>
                              <span className={`w-1.5 h-1.5 rounded-full ${sent.dotClass}`} />
                              {sent.label}
                            </span>
                          </div>
                          <h3 className="font-semibold text-gray-900 text-sm leading-snug group-hover:text-blue-600 transition-colors line-clamp-2 min-h-[2.5rem]">
                            {cleanNewsCopy(news.title)}
                          </h3>
                          <p className="text-xs text-gray-500 line-clamp-2 leading-relaxed">
                            {cleanNewsCopy(news.summary, news.title)}
                          </p>
                        </div>
                      </div>
                      <div className="px-4 pb-3.5 pt-2.5 border-t border-gray-100 flex items-center justify-between gap-2 text-xs">
                        <div className="flex items-center gap-1 flex-wrap min-w-0">
                          {Array.isArray(news.tickers) && news.tickers.length > 0 ? (
                            news.tickers.slice(0, 3).map((tk: string) => (
                              <button
                                key={tk}
                                type="button"
                                onClick={(e) => {
                                  e.stopPropagation();
                                  setSelectedTicker(tk);
                                }}
                                title={`Chuyển sang phân tích mã ${tk}`}
                                className={`px-2 py-0.5 rounded text-[10px] font-mono font-semibold border transition-colors cursor-pointer ${
                                  tk === selectedTicker
                                    ? 'bg-blue-600 text-white border-blue-600'
                                    : 'bg-blue-50 text-blue-700 border-blue-200 hover:bg-blue-100'
                                }`}
                              >
                                #{tk}
                              </button>
                            ))
                          ) : (
                            <span className="text-[11px] text-gray-400">Thị trường chung</span>
                          )}
                        </div>
                        <span className="inline-flex items-center gap-1 font-medium text-blue-600 shrink-0">
                          <span>Đọc tiếp</span>
                          <ArrowRight className="w-3.5 h-3.5" />
                        </span>
                      </div>
                    </article>
                  );
                })
              ) : (
                <div className="col-span-2 py-12 text-center text-sm text-gray-400 bg-white border border-gray-200 rounded-xl">
                  {loading ? 'Đang tải tin tức...' : 'Không có tin tức nào được tìm thấy'}
                </div>
              )}
            </div>
          </div>

          <div className="flex flex-col bg-white border border-gray-200 rounded-xl relative">
            {/* Header: Tổng quan (quiet light chrome) */}
            <div className="px-4 py-3 flex items-center justify-between rounded-t-xl border-b border-gray-100">
              <MarketTip text="Tổng quan diễn biến 4 chỉ số chính (VN-INDEX, VN30, HNX, HNX30), biên độ dao động phiên và độ rộng thị trường sàn HoSE." position="bottom-left">
                <div className="flex items-center gap-2 cursor-help">
                  <span className="w-2 h-2 rounded-full bg-emerald-500" />
                  <span className="font-semibold text-gray-900 text-sm flex items-center gap-1.5">
                    Tổng quan thị trường
                    <Info className="w-3.5 h-3.5 text-gray-400" />
                  </span>
                </div>
              </MarketTip>

              <span className="text-xs text-gray-500">Chỉ số &amp; độ rộng</span>
            </div>

            <div className="p-4 flex-1 flex flex-col justify-between">
                {/* 1. Multi-Index Pill Switcher with Tooltips */}
                <div className="grid grid-cols-4 gap-1 p-1 bg-gray-100 rounded-lg mb-3">
                  {[
                    { symbol: 'VNINDEX', name: 'VN-INDEX', desc: 'Chỉ số đại diện toàn bộ cổ phiếu niêm yết tại sàn HoSE (TP.HCM)' },
                    { symbol: 'VN30', name: 'VN30', desc: 'Chỉ số 30 cổ phiếu có vốn hóa và thanh khoản lớn nhất HoSE (nhóm dẫn dắt)' },
                    { symbol: 'HNXINDEX', name: 'HNX', desc: 'Chỉ số đại diện toàn bộ cổ phiếu niêm yết tại sàn HNX (Hà Nội)' },
                    { symbol: 'HNX30', name: 'HNX30', desc: 'Chỉ số 30 cổ phiếu trụ cột có vốn hóa và thanh khoản cao nhất sàn HNX' }
                  ].map((idx) => {
                    const summaryItem = data?.marketIndices?.summary?.find((s: any) => s.symbol === idx.symbol);
                    const isUp = (summaryItem?.change ?? 0) >= 0;
                    const isSelected = selectedIndex === idx.symbol;
                    return (
                      <MarketTip key={idx.symbol} text={idx.desc} position="bottom">
                        <button
                          onClick={() => setSelectedIndex(idx.symbol)}
                          className={`w-full py-1.5 px-1 rounded-md text-center transition-colors cursor-pointer ${
                            isSelected
                              ? 'bg-white text-gray-900 shadow-2xs font-semibold border border-gray-200/80'
                              : 'text-gray-600 hover:text-gray-900 hover:bg-white/60 font-medium'
                          }`}
                        >
                          <div className="text-[11px] leading-tight truncate">{idx.name}</div>
                          {summaryItem ? (
                            <div className={`text-[10px] font-mono leading-tight font-medium ${isUp ? 'text-emerald-600' : 'text-rose-600'}`}>
                              {isUp ? '+' : ''}{summaryItem.pct?.toFixed(2)}%
                            </div>
                          ) : (
                            <div className="text-[10px] text-gray-400 font-mono">—</div>
                          )}
                        </button>
                      </MarketTip>
                    );
                  })}
                </div>

                {/* 2. Spotlight Hero Block for Selected Index with Tooltips */}
                {(() => {
                  const isUp = (currentIndexSummary?.change ?? 0) >= 0;
                  const high = currentIndexSummary?.high || currentIndexSummary?.close || 1;
                  const low = currentIndexSummary?.low || currentIndexSummary?.close || 0;
                  const close = currentIndexSummary?.close || 0;
                  const range = high - low;
                  const posPct = range > 0 ? Math.min(100, Math.max(0, ((close - low) / range) * 100)) : 50;
                  const fmtIdx = (v?: number) =>
                    v !== undefined && v !== null
                      ? Number(v).toLocaleString('vi-VN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
                      : '—';

                  return (
                    <div className="bg-gray-50/70 border border-gray-200/80 rounded-lg p-3 mb-3">
                      <div className="flex items-baseline justify-between mb-2">
                        <MarketTip text="Điểm số đóng cửa phiên gần nhất của chỉ số" position="bottom-left">
                          <div className="flex items-baseline gap-1.5 cursor-help">
                            <span className="text-2xl font-semibold font-mono text-gray-900">
                              {currentIndexSummary?.close ? fmtIdx(currentIndexSummary.close) : '—'}
                            </span>
                            <span className="text-xs text-gray-500">điểm</span>
                          </div>
                        </MarketTip>
                        <MarketTip text="Mức thay đổi điểm tuyệt đối và tỷ lệ % so với giá tham chiếu phiên trước" position="bottom-right">
                          <div className={`px-2 py-0.5 rounded-md text-xs font-medium font-mono flex items-center gap-1 cursor-help ${
                            isUp ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'
                          }`}>
                            {isUp ? <TrendingUp className="w-3.5 h-3.5" /> : <TrendingDown className="w-3.5 h-3.5" />}
                            <span>{isUp ? '+' : ''}{fmtIdx(currentIndexSummary?.change)} ({isUp ? '+' : ''}{currentIndexSummary?.pct?.toFixed(2)}%)</span>
                          </div>
                        </MarketTip>
                      </div>

                      {/* Intraday Range Bar */}
                      <div className="pt-2 border-t border-gray-200/60">
                        <div className="flex items-center justify-between text-[11px] font-mono text-gray-500 mb-1">
                          <MarketTip text="Mức điểm thấp nhất ghi nhận trong phiên giao dịch" position="top-left">
                            <span className="cursor-help">Thấp: <strong className="font-medium text-gray-700">{fmtIdx(currentIndexSummary?.low)}</strong></span>
                          </MarketTip>
                          <MarketTip text="Vị trí điểm số hiện tại giữa mức thấp nhất và cao nhất trong ngày." position="top">
                            <span className="text-[10px] font-sans text-gray-400 cursor-help flex items-center gap-0.5">
                              Biên độ phiên <Info className="w-2.5 h-2.5 text-gray-400" />
                            </span>
                          </MarketTip>
                          <MarketTip text="Mức điểm cao nhất ghi nhận trong phiên giao dịch" position="top-right">
                            <span className="cursor-help">Cao: <strong className="font-medium text-gray-700">{fmtIdx(currentIndexSummary?.high)}</strong></span>
                          </MarketTip>
                        </div>
                        <div className="relative w-full h-1.5 bg-gray-200 rounded-full overflow-hidden">
                          <div
                            className={`absolute top-0 bottom-0 left-0 rounded-full transition-[width] duration-200 ${isUp ? 'bg-emerald-500' : 'bg-rose-500'}`}
                            style={{ width: `${posPct}%` }}
                          />
                        </div>
                        <div className="flex items-center justify-between text-[11px] text-gray-400 mt-1 font-mono">
                          <MarketTip text="Điểm số mở cửa phiên giao dịch (phiên ATO)" position="top-left">
                            <span className="cursor-help">Mở: {fmtIdx(currentIndexSummary?.open)}</span>
                          </MarketTip>
                          <MarketTip text="Tổng khối lượng giao dịch khớp lệnh của toàn bộ chỉ số trong phiên" position="top-right">
                            <span className="cursor-help">KL: {currentIndexSummary?.volume ? `${(currentIndexSummary.volume / 1e6).toFixed(1)}M CP` : '—'}</span>
                          </MarketTip>
                        </div>
                      </div>
                    </div>
                  );
                })()}

                {/* 3. 30-Session Trend: Lưới 4 Thẻ Xu Hướng Trực Quan (pure SVG MiniSparkline) */}
                <div className="mb-3">
                  <div className="flex items-center justify-between text-xs text-gray-500 mb-2">
                    <MarketTip text="Xu hướng 30 phiên giao dịch gần nhất của 4 chỉ số chủ chốt. Nhấp vào từng thẻ để xem chi tiết." position="top-left">
                      <span className="font-medium flex items-center gap-1.5 text-gray-700 cursor-help">
                        <Activity className="w-3.5 h-3.5 text-gray-400" />
                        <span>Xu hướng 30 phiên</span>
                        <Info className="w-3 h-3 text-gray-400" />
                      </span>
                    </MarketTip>
                  </div>

                  <div className="grid grid-cols-2 gap-2">
                    {marketIndices4List.map((idxItem) => {
                      const isSelected = selectedIndex === idxItem.symbol;
                      const stroke = idxItem.isUp ? '#16a34a' : '#dc2626';
                      const sparkPoints = (idxItem.trend || []).map((pt: any) => ({
                        value: Number(pt.value),
                        label: pt.date ? formatDisplayDate(pt.date) : (pt.name || ''),
                      }));

                      return (
                        <div
                          key={idxItem.symbol}
                          onClick={() => setSelectedIndex(idxItem.symbol)}
                          className={`p-2.5 rounded-lg border transition-colors cursor-pointer ${
                            isSelected
                              ? 'bg-blue-50/40 border-blue-500'
                              : 'bg-gray-50/60 hover:bg-gray-100/70 border-gray-200/80'
                          }`}
                        >
                          <div className="flex items-center justify-between mb-0.5">
                            <span className="font-semibold text-[11px] text-gray-900">{idxItem.name}</span>
                            <span className={`text-[11px] font-mono font-medium ${idxItem.isUp ? 'text-emerald-600' : 'text-rose-600'}`}>
                              {idxItem.isUp ? '+' : ''}{idxItem.pct.toFixed(2)}%
                            </span>
                          </div>
                          <div className="text-xs font-mono font-semibold text-gray-800 mb-1.5">
                            {idxItem.close ? Number(idxItem.close).toLocaleString('vi-VN', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : '—'}
                          </div>
                          <MiniSparkline
                            points={sparkPoints}
                            stroke={stroke}
                            height={44}
                            name={idxItem.name}
                          />
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* 4. Market Breadth Bar (Độ rộng thị trường toàn sàn) with Tooltips */}
                <div className="mt-auto border-t border-gray-100 pt-3">
                  <div className="flex items-center justify-between text-xs mb-1.5">
                    <MarketTip text="Tỷ lệ phân bổ số lượng cổ phiếu Tăng / Tham chiếu / Giảm giá trên sàn HoSE, phản ánh tâm lý dòng tiền toàn thị trường." position="top-left">
                      <span className="text-xs font-medium text-gray-700 flex items-center gap-1 cursor-help">
                        Độ rộng thị trường
                        <Info className="w-3 h-3 text-gray-400" />
                      </span>
                    </MarketTip>
                    <MarketTip text="Tổng giá trị giao dịch (thanh khoản) của toàn bộ cổ phiếu trên sàn HoSE trong phiên" position="top-right">
                      <span className="text-[11px] font-mono font-medium text-gray-600 cursor-help">
                        GTGD: {data?.marketIndices?.breadth?.totalTrillion ? `${Number(data.marketIndices.breadth.totalTrillion).toLocaleString('vi-VN', { maximumFractionDigits: 1 })} Tỷ` : '—'}
                      </span>
                    </MarketTip>
                  </div>

                  {(() => {
                    const b = data?.marketIndices?.breadth;
                    const up = b?.up ?? 140;
                    const flat = b?.flat ?? 436;
                    const down = b?.down ?? 153;
                    const total = Math.max(1, up + flat + down);
                    const upW = ((up / total) * 100).toFixed(1);
                    const flatW = ((flat / total) * 100).toFixed(1);
                    const downW = ((down / total) * 100).toFixed(1);
                    return (
                      <div>
                        <div className="w-full h-2 rounded-full overflow-hidden flex bg-slate-200">
                          <div style={{ width: `${upW}%` }} className="bg-emerald-500 transition-colors duration-300" title={`Tăng: ${up} mã (${upW}%)`} />
                          <div style={{ width: `${flatW}%` }} className="bg-amber-400 transition-colors duration-300" title={`Tham chiếu: ${flat} mã (${flatW}%)`} />
                          <div style={{ width: `${downW}%` }} className="bg-rose-500 transition-colors duration-300" title={`Giảm: ${down} mã (${downW}%)`} />
                        </div>
                        <div className="flex items-center justify-between text-[10px] font-mono mt-1.5">
                          <MarketTip text={`Có ${up} mã cổ phiếu tăng giá so với phiên trước (${upW}% toàn sàn)`} position="top-left">
                            <span className="text-emerald-700 font-bold flex items-center gap-1 cursor-help">
                              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 inline-block" /> {up} Tăng ({upW}%)
                            </span>
                          </MarketTip>
                          <MarketTip text={`Có ${flat} mã cổ phiếu giữ nguyên giá tham chiếu (${flatW}% toàn sàn)`} position="top">
                            <span className="text-amber-700 font-bold flex items-center gap-1 cursor-help">
                              <span className="w-1.5 h-1.5 rounded-full bg-amber-400 inline-block" /> {flat} TC ({flatW}%)
                            </span>
                          </MarketTip>
                          <MarketTip text={`Có ${down} mã cổ phiếu giảm giá so với phiên trước (${downW}% toàn sàn)`} position="top-right">
                            <span className="text-rose-700 font-bold flex items-center gap-1 cursor-help">
                              <span className="w-1.5 h-1.5 rounded-full bg-rose-500 inline-block" /> {down} Giảm ({downW}%)
                            </span>
                          </MarketTip>
                        </div>
                      </div>
                    );
                  })()}
                </div>
              </div>
            </div>
        </section>

        {/* ROW 2: FINANCIAL ANALYSIS DASHBOARD */}
        <section className="bg-white border border-gray-200 rounded-2xl p-6 md:p-8 shadow-sm relative overflow-hidden">

          {/* HEADER CONTROLS */}
          <div className="flex flex-col lg:flex-row justify-between items-start lg:items-center mb-6 gap-4 pb-6 border-b border-gray-100">
            <div>
              <div className="flex items-center gap-3">
                <h2 className="text-xl sm:text-2xl font-bold text-gray-900 tracking-tight flex items-center gap-2">
                  Phân tích cổ phiếu &amp; BCTC
                  {loading && <Loader2 className="w-5 h-5 text-blue-500 animate-spin" />}
                </h2>
                <span className="text-xs bg-blue-50 text-blue-800 border border-blue-200 px-2.5 py-1 rounded-lg font-bold tracking-wide">
                  {selectedTicker}
                </span>
                {data?.metadata?.exchange && (
                  <span className="text-xs bg-slate-100 text-slate-700 px-2 py-0.5 rounded font-semibold">
                    {data.metadata.exchange}
                  </span>
                )}
              </div>
              <p className="text-xs text-gray-500 mt-1">
                {data?.metadata?.companyName || 'Dữ liệu giao dịch & báo cáo tài chính chuẩn hóa'}
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              {/* Ticker Selector Dropdown */}
              <select
                value={selectedTicker}
                onChange={(e) => handleSelectTicker(e.target.value)}
                className="max-w-[230px] bg-white border border-gray-300 text-gray-900 font-semibold rounded-lg px-3 py-2 text-xs focus:ring-2 focus:ring-blue-500 outline-none shadow-xs cursor-pointer hover:border-blue-500 transition-colors"
              >
                {data?.tickers ? data.tickers.map((t: any) => (
                  <option key={t.ticker} value={t.ticker}>{t.ticker} — {t.company_name || t.exchange}</option>
                )) : <option>Đang tải...</option>}
              </select>

              {/* Year Selector Dropdown (Chỉ hiển thị các năm từ lúc mã cổ phiếu bắt đầu có giá) */}
              <select
                value={selectedYear}
                onChange={(e) => setSelectedYear(e.target.value)}
                className="bg-white border border-gray-300 text-gray-800 font-bold rounded-lg px-3 py-2 text-xs focus:ring-2 focus:ring-blue-500 outline-none shadow-xs cursor-pointer hover:border-blue-500 transition-colors"
              >
                <option value="Tất cả">Tất cả Năm (Mới nhất)</option>
                {data?.financials?.years ? data.financials.years.map((y: number) => (
                  <option key={y} value={y.toString()}>Năm {y}</option>
                )) : null}
              </select>

              {/* Quarter Selector Dropdown */}
              <select
                value={selectedQuarter}
                onChange={(e) => setSelectedQuarter(e.target.value)}
                className="bg-white border border-gray-300 text-gray-800 font-bold rounded-lg px-3 py-2 text-xs focus:ring-2 focus:ring-blue-500 outline-none shadow-xs cursor-pointer hover:border-blue-500 transition-colors"
              >
                <option value="Tất cả Quý">Cả năm</option>
                {data?.financials?.quarters ? data.financials.quarters.filter((q: number) => q > 0).map((q: number) => (
                  <option key={q} value={q.toString()}>Quý {q}</option>
                )) : null}
              </select>
            </div>
          </div>

          {/* TAB NAVIGATION */}
          <nav className="flex items-center gap-6 border-b border-gray-200 mb-6 overflow-x-auto" aria-label="Phân tích cổ phiếu">
            {[
              { id: 'Diễn biến giá', label: 'Diễn biến giá' },
              { id: 'Báo cáo tài chính', label: 'Báo cáo tài chính' },
              { id: 'Chỉ số tài chính', label: 'Chỉ số tài chính' },
              { id: 'So sánh cùng ngành', label: 'So sánh cùng ngành' },
              { id: 'Cổ tức & Sự kiện', label: 'Cổ tức & Sự kiện' },
            ].map((tab) => {
              const isActive = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  onClick={() => {
                    setActiveTab(tab.id);
                    setTableSearch('');
                  }}
                  className={`relative pb-3 text-sm whitespace-nowrap transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-500/40 rounded-t-sm ${
                    isActive
                      ? 'text-blue-600 font-semibold'
                      : 'text-gray-500 hover:text-gray-900 font-medium'
                  }`}
                >
                  {tab.label}
                  {isActive && (
                    <span className="absolute inset-x-0 bottom-0 h-0.5 bg-blue-600 rounded-full" />
                  )}
                </button>
              );
            })}
          </nav>

          <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
            {/* Left Info Panel */}
            <div className="lg:col-span-1 space-y-4">
              <div className="border border-gray-200 rounded-xl p-4 bg-white space-y-2.5">
                <div className="flex items-center justify-between pb-2 border-b border-gray-100">
                  <span className="text-xs font-semibold text-gray-800">Thông tin niêm yết</span>
                  <span className="text-[11px] font-medium font-mono text-gray-700 bg-gray-100 px-2 py-0.5 rounded">
                    {data?.metadata?.exchange || 'HOSE'}
                  </span>
                </div>
                <div className="space-y-2 text-xs">
                  <div>
                    <span className="text-gray-400 block text-[11px]">Doanh nghiệp</span>
                    <span className="font-medium text-gray-900 leading-snug block mt-0.5">
                      {loading ? 'Đang tải...' : (data?.metadata?.companyName || selectedTicker)}
                    </span>
                  </div>
                  <div className="pt-1.5 border-t border-gray-100">
                    <span className="text-gray-400 block text-[11px]">Ngành nghề</span>
                    <span className="font-medium text-gray-900 leading-snug block mt-0.5">
                      {loading ? 'Đang tải...' : (data?.metadata?.industry || 'Chưa phân loại')}
                    </span>
                  </div>
                </div>
              </div>

              {/* FEATURE D: COMPREHENSIVE COMPANY PROFILE CARD */}
              <div className="border border-gray-200 rounded-xl p-4 bg-white space-y-3">
                <div className="flex items-center justify-between pb-2 border-b border-gray-100">
                  <h4 className="text-xs font-semibold text-gray-800 flex items-center gap-1.5">
                    <Building2 className="w-3.5 h-3.5 text-gray-400" />
                    <span>Hồ sơ doanh nghiệp</span>
                  </h4>
                  {data?.metadata?.profile?.webAddress && (
                    <a
                      href={data.metadata.profile.webAddress.startsWith('http') ? data.metadata.profile.webAddress : `https://${data.metadata.profile.webAddress}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-xs text-blue-600 hover:text-blue-700 flex items-center gap-0.5 hover:underline"
                      title="Truy cập website công ty"
                    >
                      <span>Website</span>
                      <ExternalLink className="w-3 h-3" />
                    </a>
                  )}
                </div>

                <div className="space-y-2 text-xs">
                  {data?.metadata?.profile?.charterCapital ? (
                    <div className="flex items-center justify-between">
                      <span className="text-gray-500">Vốn điều lệ</span>
                      <span className="font-mono font-semibold text-gray-900">
                        {(data.metadata.profile.charterCapital / 1e9).toLocaleString('vi-VN', { maximumFractionDigits: 1 })} tỷ VND
                      </span>
                    </div>
                  ) : null}

                  {data?.metadata?.profile?.listingVolume ? (
                    <div className="flex items-center justify-between">
                      <span className="text-gray-500">CP lưu hành</span>
                      <span className="font-mono font-semibold text-gray-900">
                        {(data.metadata.profile.listingVolume / 1e6).toLocaleString('vi-VN', { maximumFractionDigits: 1 })} tr CP
                      </span>
                    </div>
                  ) : null}

                  {data?.metadata?.profile?.dateOfListing ? (
                    <div className="flex items-center justify-between">
                      <span className="text-gray-500">Ngày niêm yết</span>
                      <span className="font-mono text-gray-700">{formatDisplayDate(data.metadata.profile.dateOfListing)}</span>
                    </div>
                  ) : null}

                  {data?.metadata?.profile?.establishmentDate ? (
                    <div className="flex items-center justify-between">
                      <span className="text-gray-500">Ngày thành lập</span>
                      <span className="font-mono text-gray-700">{formatDisplayDate(data.metadata.profile.establishmentDate)}</span>
                    </div>
                  ) : null}

                  {data?.metadata?.profile?.taxIDNumber ? (
                    <div className="flex items-center justify-between">
                      <span className="text-gray-500">Mã số thuế</span>
                      <span className="font-mono text-gray-700">{data.metadata.profile.taxIDNumber}</span>
                    </div>
                  ) : null}

                  {data?.metadata?.profile?.ownership && (() => {
                    const own = data.metadata.profile.ownership;
                    const sPct = Math.max(0, Number(own.state) || 0);
                    const fPct = Math.max(0, Number(own.foreign) || 0);
                    const oPct = Math.max(0, Number(own.other) || 0);
                    const tot = Math.max(1, sPct + fPct + oPct);
                    return (
                      <div className="pt-2.5 border-t border-gray-100 space-y-2">
                        <span className="text-xs text-gray-600 font-medium block">Cơ cấu sở hữu</span>
                        <div className="w-full h-1.5 rounded-full overflow-hidden flex bg-gray-200">
                          <div style={{ width: `${(sPct / tot) * 100}%` }} className="bg-blue-600" />
                          <div style={{ width: `${(fPct / tot) * 100}%` }} className="bg-emerald-600" />
                          <div style={{ width: `${(oPct / tot) * 100}%` }} className="bg-gray-400" />
                        </div>
                        <div className="grid grid-cols-3 gap-1.5 text-[11px] font-mono">
                          <div>
                            <span className="flex items-center gap-1 text-[10px] font-sans text-gray-500">
                              <span className="w-1.5 h-1.5 rounded-full bg-blue-600 inline-block" />Nhà nước
                            </span>
                            <span className="font-semibold text-gray-900">{formatPercent(own.state)}</span>
                          </div>
                          <div>
                            <span className="flex items-center gap-1 text-[10px] font-sans text-gray-500">
                              <span className="w-1.5 h-1.5 rounded-full bg-emerald-600 inline-block" />Nước ngoài
                            </span>
                            <span className="font-semibold text-gray-900">{formatPercent(own.foreign)}</span>
                          </div>
                          <div>
                            <span className="flex items-center gap-1 text-[10px] font-sans text-gray-500">
                              <span className="w-1.5 h-1.5 rounded-full bg-gray-400 inline-block" />Khác
                            </span>
                            <span className="font-semibold text-gray-900">{formatPercent(own.other)}</span>
                          </div>
                        </div>
                      </div>
                    );
                  })()}

                  <button
                    onClick={() => setIsProfileModalOpen(true)}
                    className="w-full mt-2 py-2 px-3 bg-gray-50 hover:bg-gray-100 text-gray-800 text-xs font-medium rounded-lg transition-colors flex items-center justify-center gap-1.5 border border-gray-200 cursor-pointer"
                  >
                    <BookOpen className="w-3.5 h-3.5 text-gray-500" />
                    <span>Xem lịch sử &amp; tổng quan DN</span>
                  </button>
                </div>
              </div>
            </div>

            {/* Main Visual & Chart Area */}
            <div className="lg:col-span-3 flex flex-col space-y-5">

              {/* SUB-TABS FOR CONSOLIDATED FINANCIAL REPORTS */}
              {activeTab === 'Báo cáo tài chính' && (
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="inline-flex bg-gray-100 p-0.5 rounded-lg border border-gray-200 text-xs font-medium gap-0.5">
                    {(['Cân đối kế toán', 'Kết quả kinh doanh', 'Lưu chuyển tiền tệ'] as const).map((sub) => (
                      <button
                        key={sub}
                        type="button"
                        onClick={() => {
                          setBctcSubTab(sub);
                          setTableSearch('');
                        }}
                        className={`px-3.5 py-1.5 rounded-md transition-colors cursor-pointer ${
                          bctcSubTab === sub
                            ? 'bg-white text-blue-600 font-semibold shadow-2xs'
                            : 'text-gray-600 hover:text-gray-900'
                        }`}
                      >
                        {sub}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {/* TOP KPI CARDS FOR FINANCIAL TABS (Quiet white + 3px left accent signature) */}
              {activeTab === 'Báo cáo tài chính' && bctcSubTab === 'Cân đối kế toán' && kpis && (
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <div className="bg-white border border-gray-200 border-l-[3px] border-l-blue-600 rounded-lg p-3.5 flex flex-col">
                    <span className="text-xs text-gray-500 font-medium">Tổng tài sản</span>
                    <span className="text-lg font-semibold font-mono text-gray-900 mt-1">{kpis.totalAssets.toLocaleString('vi-VN', { maximumFractionDigits: 1 })} Tỷ</span>
                  </div>
                  <div className="bg-white border border-gray-200 border-l-[3px] border-l-emerald-600 rounded-lg p-3.5 flex flex-col">
                    <span className="text-xs text-gray-500 font-medium">{kpis.shortAssetLabel}</span>
                    <span className="text-lg font-semibold font-mono text-gray-900 mt-1">{kpis.shortAssets.toLocaleString('vi-VN', { maximumFractionDigits: 1 })} Tỷ</span>
                  </div>
                  <div className="bg-white border border-gray-200 border-l-[3px] border-l-amber-500 rounded-lg p-3.5 flex flex-col">
                    <span className="text-xs text-gray-500 font-medium">Nợ phải trả</span>
                    <span className="text-lg font-semibold font-mono text-gray-900 mt-1">{kpis.liabilities.toLocaleString('vi-VN', { maximumFractionDigits: 1 })} Tỷ</span>
                  </div>
                  <div className="bg-white border border-gray-200 border-l-[3px] border-l-gray-400 rounded-lg p-3.5 flex flex-col">
                    <span className="text-xs text-gray-500 font-medium">Vốn chủ sở hữu</span>
                    <span className="text-lg font-semibold font-mono text-gray-900 mt-1">{kpis.equity.toLocaleString('vi-VN', { maximumFractionDigits: 1 })} Tỷ</span>
                  </div>
                </div>
              )}

              {activeTab === 'Báo cáo tài chính' && bctcSubTab === 'Kết quả kinh doanh' && kpis && (
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <div className="bg-white border border-gray-200 border-l-[3px] border-l-blue-600 rounded-lg p-3.5 flex flex-col">
                    <span className="text-xs text-gray-500 font-medium">Doanh thu cả năm</span>
                    <span className="text-lg font-semibold font-mono text-gray-900 mt-1">{kpis.revenueAnnual.toLocaleString('vi-VN', { maximumFractionDigits: 1 })} Tỷ</span>
                  </div>
                  <div className="bg-white border border-gray-200 border-l-[3px] border-l-emerald-600 rounded-lg p-3.5 flex flex-col">
                    <span className="text-xs text-gray-500 font-medium">Lợi nhuận gộp</span>
                    <span className="text-lg font-semibold font-mono text-gray-900 mt-1">{kpis.grossAnnual.toLocaleString('vi-VN', { maximumFractionDigits: 1 })} Tỷ</span>
                  </div>
                  <div className="bg-white border border-gray-200 border-l-[3px] border-l-amber-500 rounded-lg p-3.5 flex flex-col">
                    <span className="text-xs text-gray-500 font-medium">LN sau thuế cả năm</span>
                    <span className="text-lg font-semibold font-mono text-gray-900 mt-1">{kpis.profitAnnual.toLocaleString('vi-VN', { maximumFractionDigits: 1 })} Tỷ</span>
                  </div>
                  <div className="bg-white border border-gray-200 border-l-[3px] border-l-gray-400 rounded-lg p-3.5 flex flex-col">
                    <span className="text-xs text-gray-500 font-medium">Biên lãi ròng</span>
                    <span className="text-lg font-semibold font-mono text-gray-900 mt-1">{kpis.netMargin}%</span>
                  </div>
                </div>
              )}

              {activeTab === 'Báo cáo tài chính' && bctcSubTab === 'Lưu chuyển tiền tệ' && kpis && (
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <div className="bg-white border border-gray-200 border-l-[3px] border-l-blue-600 rounded-lg p-3.5 flex flex-col">
                    <span className="text-xs text-gray-500 font-medium">Dòng tiền HĐ Kinh doanh</span>
                    <span className={`text-lg font-semibold font-mono mt-1 ${kpis.opCash >= 0 ? 'text-gray-900' : 'text-rose-600'}`}>{kpis.opCash.toLocaleString('vi-VN', { maximumFractionDigits: 1 })} Tỷ</span>
                  </div>
                  <div className="bg-white border border-gray-200 border-l-[3px] border-l-gray-300 rounded-lg p-3.5 flex flex-col">
                    <span className="text-xs text-gray-500 font-medium">Dòng tiền HĐ Đầu tư</span>
                    <span className={`text-lg font-semibold font-mono mt-1 ${kpis.invCash >= 0 ? 'text-gray-900' : 'text-rose-600'}`}>{kpis.invCash.toLocaleString('vi-VN', { maximumFractionDigits: 1 })} Tỷ</span>
                  </div>
                  <div className="bg-white border border-gray-200 border-l-[3px] border-l-gray-300 rounded-lg p-3.5 flex flex-col">
                    <span className="text-xs text-gray-500 font-medium">Dòng tiền HĐ Tài chính</span>
                    <span className={`text-lg font-semibold font-mono mt-1 ${kpis.finCash >= 0 ? 'text-gray-900' : 'text-rose-600'}`}>{kpis.finCash.toLocaleString('vi-VN', { maximumFractionDigits: 1 })} Tỷ</span>
                  </div>
                  <div className="bg-white border border-gray-200 border-l-[3px] border-l-emerald-600 rounded-lg p-3.5 flex flex-col">
                    <span className="text-xs text-gray-500 font-medium">Dòng tiền thuần trong kỳ</span>
                    <span className={`text-lg font-semibold font-mono mt-1 ${kpis.netCash >= 0 ? 'text-emerald-700' : 'text-rose-600'}`}>{kpis.netCash.toLocaleString('vi-VN', { maximumFractionDigits: 1 })} Tỷ</span>
                  </div>
                </div>
              )}

              {/* PEER BENCHMARK KPI CARDS */}
              {activeTab === 'So sánh cùng ngành' && peerComp && (
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <div className="bg-white border border-gray-200 border-l-[3px] border-l-blue-600 rounded-lg p-3.5 flex flex-col">
                    <span className="text-xs text-gray-500 font-medium">Vốn hóa &amp; hạng ngành</span>
                    <span className="text-lg font-semibold font-mono text-gray-900 mt-1">
                      {currentPeer?.marketCap !== null && currentPeer?.marketCap !== undefined
                        ? `${Number(currentPeer.marketCap).toLocaleString('vi-VN', { maximumFractionDigits: 0 })} Tỷ`
                        : '—'}
                    </span>
                    <span className="text-[11px] text-gray-500 mt-0.5 truncate">
                      {peerComp.currentRank ? `Hạng #${peerComp.currentRank}/${peerComp.totalPeers}` : `${peerComp.totalPeers} DN`} · {peerComp.scopeLabel}
                    </span>
                  </div>
                  <div className="bg-white border border-gray-200 border-l-[3px] border-l-gray-300 rounded-lg p-3.5 flex flex-col">
                    <span className="text-xs text-gray-500 font-medium">P/E vs TB ngành</span>
                    <span className={`text-lg font-semibold font-mono mt-1 ${
                      currentPeer?.pe && peerComp.industryAvg?.pe
                        ? (currentPeer.pe <= peerComp.industryAvg.pe ? 'text-emerald-700' : 'text-gray-900')
                        : 'text-gray-900'
                    }`}>
                      {currentPeer?.pe !== null && currentPeer?.pe !== undefined ? `${currentPeer.pe.toFixed(2)}x` : '—'}
                    </span>
                    <span className="text-[11px] font-mono text-gray-500 mt-0.5">
                      TB ngành: {peerComp.industryAvg?.pe !== null && peerComp.industryAvg?.pe !== undefined ? `${peerComp.industryAvg.pe}x` : '—'}
                    </span>
                  </div>
                  <div className="bg-white border border-gray-200 border-l-[3px] border-l-gray-300 rounded-lg p-3.5 flex flex-col">
                    <span className="text-xs text-gray-500 font-medium">P/B vs TB ngành</span>
                    <span className="text-lg font-semibold font-mono text-gray-900 mt-1">
                      {currentPeer?.pb !== null && currentPeer?.pb !== undefined ? `${currentPeer.pb.toFixed(2)}x` : '—'}
                    </span>
                    <span className="text-[11px] font-mono text-gray-500 mt-0.5">
                      TB ngành: {peerComp.industryAvg?.pb !== null && peerComp.industryAvg?.pb !== undefined ? `${peerComp.industryAvg.pb}x` : '—'}
                    </span>
                  </div>
                  <div className="bg-white border border-gray-200 border-l-[3px] border-l-emerald-600 rounded-lg p-3.5 flex flex-col">
                    <span className="text-xs text-gray-500 font-medium">ROE vs TB ngành</span>
                    <span className={`text-lg font-semibold font-mono mt-1 ${
                      currentPeer?.roe !== null && peerComp.industryAvg?.roe !== null
                        ? (currentPeer.roe >= peerComp.industryAvg.roe ? 'text-emerald-700' : 'text-rose-600')
                        : 'text-gray-900'
                    }`}>
                      {currentPeer?.roe !== null && currentPeer?.roe !== undefined ? `${currentPeer.roe.toFixed(1)}%` : '—'}
                    </span>
                    <span className="text-[11px] font-mono text-gray-500 mt-0.5">
                      TB ngành: {peerComp.industryAvg?.roe !== null && peerComp.industryAvg?.roe !== undefined ? `${peerComp.industryAvg.roe}%` : '—'}
                    </span>
                  </div>
                </div>
              )}

              {/* CHART CONTAINER */}
              <div className={`w-full border border-gray-200 rounded-xl p-4 bg-white relative ${(['So sánh cùng ngành', 'Chỉ số tài chính', 'Diễn biến giá', 'Cổ tức & Sự kiện'].includes(activeTab) || (activeTab === 'Báo cáo tài chính' && bctcSubTab === 'Cân đối kế toán')) ? 'min-h-[420px]' : 'h-[390px]'}`}>
                {loading && (
                  <div className="absolute inset-0 bg-white/80 z-10 flex items-center justify-center rounded-xl">
                    <Loader2 className="w-7 h-7 text-blue-600 animate-spin" />
                  </div>
                )}

                {/* Filter & Timeframe Toolbar for Price Analysis */}
                {activeTab === 'Diễn biến giá' && (
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-2.5 mb-3 border-b border-gray-100 text-xs gap-2">
                    <div className="flex items-center gap-2.5 flex-wrap">
                      <span className="text-gray-500">Khung quan sát:</span>
                      <span className="font-mono font-medium text-gray-800">
                        {visibleTechData.length.toLocaleString('vi-VN')} phiên
                      </span>
                      {timeframeStats && (
                        <span className={`font-mono font-semibold flex items-center gap-0.5 px-2 py-0.5 rounded ${
                          timeframeStats.isUp ? 'text-emerald-700 bg-emerald-50' : 'text-rose-700 bg-rose-50'
                        }`}>
                          {timeframeStats.isUp ? '+' : ''}{timeframeStats.diff.toLocaleString('vi-VN', { maximumFractionDigits: 0 })} đ ({timeframeStats.isUp ? '+' : ''}{timeframeStats.pct.toFixed(2)}%)
                        </span>
                      )}
                      {timeframeStats && (
                        <span className="text-gray-400 text-[11px] font-mono hidden md:inline">
                          Cao {timeframeStats.high.toLocaleString('vi-VN', { maximumFractionDigits: 0 })} · Thấp {timeframeStats.low.toLocaleString('vi-VN', { maximumFractionDigits: 0 })}
                        </span>
                      )}
                    </div>

                    {/* Timeframe Selector */}
                    <div className="flex items-center gap-0.5 bg-gray-100 p-0.5 rounded-lg border border-gray-200">
                      {selectedYear && selectedYear !== 'Tất cả' && (
                        <button
                          onClick={() => setSelectedYear('Tất cả')}
                          title="Bỏ lọc theo năm để xem theo khung thời gian gần nhất"
                          className="px-2.5 py-1 text-xs font-medium rounded-md bg-blue-600 text-white flex items-center gap-1 hover:bg-blue-700 transition-colors cursor-pointer"
                        >
                          <Calendar className="w-3 h-3" />
                          <span>Năm {selectedYear}{selectedQuarter !== 'Tất cả Quý' ? ` Q${selectedQuarter}` : ''}</span>
                          <X className="w-3 h-3 text-blue-100 ml-0.5" />
                        </button>
                      )}
                      {(['1T', '3T', '6T', '1N', '3N', 'Tất cả'] as const).map((tf) => (
                        <button
                          key={tf}
                          onClick={() => {
                            setPriceTimeframe(tf);
                            if (selectedYear !== 'Tất cả') {
                              setSelectedYear('Tất cả');
                            }
                          }}
                          className={`px-2.5 py-1 text-xs font-medium rounded-md transition-colors cursor-pointer ${
                            priceTimeframe === tf && selectedYear === 'Tất cả'
                              ? 'bg-blue-600 text-white font-semibold'
                              : 'text-gray-600 hover:text-gray-900 hover:bg-gray-200/70'
                          }`}
                        >
                          {tf === 'Tất cả' ? 'Toàn bộ' : tf}
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {/* 1. PRICE CHART WITH INTEGRATED FOREIGN TRADING (KHỐI NGOẠI) */}
                {activeTab === 'Diễn biến giá' && (
                  <div className="flex flex-col space-y-4">
                    {/* Main Price Chart */}
                    <div className="h-72 w-full">
                      <ResponsiveContainer width="100%" height="100%">
                        <ComposedChart data={visibleTechData} margin={{ top: 10, right: 4, left: 0, bottom: 0 }}>
                          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                          <XAxis dataKey="date" axisLine={false} tickLine={false} tick={{ fill: '#6b7280', fontSize: 10 }} dy={8} minTickGap={30} />
                          <YAxis yAxisId="left" width={62} domain={['auto', 'auto']} axisLine={false} tickLine={false} tick={{ fill: '#6b7280', fontSize: 10 }} tickFormatter={(v) => Number(v).toLocaleString('vi-VN')} />
                          <YAxis yAxisId="right" orientation="right" display="none" />
                          <Tooltip
                            contentStyle={{ borderRadius: '8px', border: '1px solid #e5e7eb', boxShadow: '0 4px 12px rgb(0 0 0 / 0.06)', fontSize: '11px' }}
                            labelStyle={{ color: '#64748b', fontWeight: 600, marginBottom: '4px' }}
                            formatter={(val: any, name: any) => [
                              name === 'Khối lượng' ? Number(val).toLocaleString('vi-VN') : `${Number(val).toLocaleString('vi-VN', { maximumFractionDigits: 0 })} đ`,
                              name
                            ]}
                          />
                          <Bar yAxisId="right" dataKey="volume" name="Khối lượng" fill="#cbd5e1" radius={[2, 2, 0, 0]} opacity={0.45} isAnimationActive={false} />
                          <Line yAxisId="left" type="monotone" dataKey="close" name="Giá đóng cửa" stroke="#2563eb" strokeWidth={2} dot={false} activeDot={{ r: 4, fill: '#2563eb', stroke: '#fff' }} isAnimationActive={false} />
                        </ComposedChart>
                      </ResponsiveContainer>
                    </div>

                    {/* Integrated Foreign Trading Sub-Chart (Khối ngoại Mua / Bán ròng) */}
                    <div className="pt-3 border-t border-gray-100">
                      <div className="flex flex-col sm:flex-row sm:items-center justify-between mb-2 gap-1.5">
                        <div className="flex items-center gap-2">
                          <Globe className="w-3.5 h-3.5 text-gray-400" />
                          <span className="text-xs font-medium text-gray-700">
                            Giao dịch khối ngoại: Mua / Bán ròng theo phiên (Tỷ VNĐ)
                          </span>
                        </div>
                        <div className="flex items-center gap-3 text-[11px] font-medium">
                          <span className="flex items-center gap-1 text-emerald-700">
                            <span className="w-2 h-2 rounded-xs bg-emerald-500 inline-block"></span> Mua ròng
                          </span>
                          <span className="flex items-center gap-1 text-rose-600">
                            <span className="w-2 h-2 rounded-xs bg-rose-500 inline-block"></span> Bán ròng
                          </span>
                          {data?.foreignTrading?.ticker?.latest?.room_left ? (
                            <span className="text-gray-500 font-mono border-l border-gray-200 pl-2">
                              Room ngoại: {(data.foreignTrading.ticker.latest.room_left / 1e6).toFixed(1)}M CP
                            </span>
                          ) : null}
                          {data?.foreignTrading?.ticker?.latest?.ownership_pct ? (
                            <span className="text-gray-500 font-mono">
                              (Sở hữu {data.foreignTrading.ticker.latest.ownership_pct}%)
                            </span>
                          ) : null}
                        </div>
                      </div>

                      <div className="h-32 w-full">
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={visibleTechData} margin={{ top: 4, right: 4, left: 0, bottom: 0 }}>
                            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                            <XAxis dataKey="date" axisLine={false} tickLine={false} tick={{ fill: '#6b7280', fontSize: 10 }} minTickGap={35} dy={4} />
                            <YAxis width={64} axisLine={false} tickLine={false} tick={{ fill: '#6b7280', fontSize: 10 }} tickFormatter={(v) => `${v} tỷ`} />
                            <ReferenceLine y={0} stroke="#cbd5e1" strokeWidth={1} />
                            <Tooltip
                              contentStyle={{ borderRadius: '8px', border: '1px solid #e5e7eb', boxShadow: '0 4px 12px rgb(0 0 0 / 0.06)', fontSize: '11px' }}
                              formatter={(val: any, name: any, item: any) => {
                                const payload = item?.payload || {};
                                const fBuy = payload.foreign_buy_vol ? (payload.foreign_buy_vol / 1e3).toFixed(0) : '0';
                                const fSell = payload.foreign_sell_vol ? (payload.foreign_sell_vol / 1e3).toFixed(0) : '0';
                                const sign = (val || 0) >= 0 ? '+' : '';
                                return [
                                  `${sign}${Number(val).toFixed(2)} Tỷ VNĐ (Mua: ${fBuy}k / Bán: ${fSell}k CP)`,
                                  'Khối ngoại ròng'
                                ];
                              }}
                            />
                            <Bar dataKey="foreign_net_val" name="Khối ngoại ròng" radius={[2, 2, 0, 0]} isAnimationActive={false}>
                              {visibleTechData.map((entry: any, index: number) => (
                                <Cell key={`foreign-cell-${index}`} fill={(entry.foreign_net_val ?? 0) >= 0 ? '#10b981' : '#ef4444'} />
                              ))}
                            </Bar>
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  </div>
                )}

                {/* 2. INCOME STATEMENT CHART */}
                {activeTab === 'Báo cáo tài chính' && bctcSubTab === 'Kết quả kinh doanh' && (
                  <ResponsiveContainer width="100%" height="100%">
                    <ComposedChart data={activeYearReports?.kqkdChart || data?.financials?.kqkdChart || []} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                      <XAxis dataKey="period" axisLine={false} tickLine={false} tick={{ fill: '#94a3b8', fontSize: 11 }} dy={10} />
                      <YAxis axisLine={false} tickLine={false} tick={{ fill: '#94a3b8', fontSize: 11 }} />
                      <Tooltip
                        contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)', fontSize: '12px' }}
                        formatter={(val: any) => [`${Number(val).toLocaleString()} Tỷ VNĐ`]}
                      />
                      <Legend verticalAlign="top" height={36} iconType="circle" />
                      <Bar dataKey="revenue" name="Doanh thu thuần (Tỷ)" fill="#3b82f6" radius={[4, 4, 0, 0]} barSize={32} />
                      <Line type="monotone" dataKey="profit" name="Lợi nhuận sau thuế (Tỷ)" stroke="#f59e0b" strokeWidth={3} dot={{ r: 4, fill: '#f59e0b' }} />
                    </ComposedChart>
                  </ResponsiveContainer>
                )}

                {/* 3. BALANCE SHEET DUAL DONUT CHARTS (Tài sản + Nguồn vốn) */}
                {activeTab === 'Báo cáo tài chính' && bctcSubTab === 'Cân đối kế toán' && (() => {
                  const assetData = activeYearReports?.cdktChart || data?.financials?.cdktChart || [];
                  const capitalData = activeYearReports?.cdktCapitalChart || data?.financials?.cdktCapitalChart || [];
                  const assetTotal = assetData.reduce((s: number, d: any) => s + (Number(d.value) || 0), 0);
                  const capTotal = capitalData.reduce((s: number, d: any) => s + (Number(d.value) || 0), 0);
                  const CAPITAL_COLORS = ['#f59e0b', '#8b5cf6'];
                  const ASSET_COLORS = ['#10b981', '#2563eb', '#06b6d4', '#64748b'];
                  const yrLabel = selectedYear === 'Tất cả' ? (data?.financials?.reportYear || '') : selectedYear;

                  return (
                    <div className="w-full grid grid-cols-1 md:grid-cols-2 gap-6 py-2">
                      {/* Left Donut: Cơ cấu Tài sản */}
                      <div className="flex flex-col items-center bg-slate-50/50 border border-slate-100 rounded-xl p-3">
                        <span className="text-xs font-bold text-gray-700 mb-1">
                          Cơ cấu Tài sản {yrLabel ? `(${yrLabel})` : ''}
                        </span>
                        <span className="text-[11px] text-gray-400 mb-2">
                          Tổng: <strong className="text-gray-700">{assetTotal.toLocaleString('vi-VN', { maximumFractionDigits: 1 })} Tỷ</strong>
                        </span>
                        {assetData.length > 0 ? (
                          <div className="w-full h-[290px]">
                            <ResponsiveContainer width="100%" height="100%">
                              <PieChart>
                                <Pie
                                  data={assetData}
                                  cx="50%"
                                  cy="46%"
                                  innerRadius={62}
                                  outerRadius={96}
                                  paddingAngle={3}
                                  dataKey="value"
                                  isAnimationActive={false}
                                >
                                  {assetData.map((_entry: any, index: number) => (
                                    <Cell key={`asset-cell-${index}`} fill={ASSET_COLORS[index % ASSET_COLORS.length]} />
                                  ))}
                                </Pie>
                                <Tooltip
                                  formatter={(value: any, name: any) => {
                                    const num = Number(value) || 0;
                                    const pct = assetTotal > 0 ? ((num / assetTotal) * 100).toFixed(1) : '0.0';
                                    return [`${num.toLocaleString('vi-VN', { maximumFractionDigits: 1 })} Tỷ (${pct}%)`, String(name ?? '')];
                                  }}
                                />
                                <Legend
                                  verticalAlign="bottom"
                                  iconType="circle"
                                  formatter={(value: any) => {
                                    const row = assetData.find((d: any) => d.name === value);
                                    const pct = row && assetTotal > 0 ? ((Number(row.value) / assetTotal) * 100).toFixed(1) : null;
                                    return <span className="text-xs text-gray-700 font-medium">{value}{pct ? ` (${pct}%)` : ''}</span>;
                                  }}
                                />
                              </PieChart>
                            </ResponsiveContainer>
                          </div>
                        ) : (
                          <div className="h-[290px] flex items-center justify-center text-xs text-gray-400">
                            Chưa có dữ liệu cơ cấu tài sản
                          </div>
                        )}
                      </div>

                      {/* Right Donut: Cơ cấu Nguồn vốn */}
                      <div className="flex flex-col items-center bg-slate-50/50 border border-slate-100 rounded-xl p-3">
                        <span className="text-xs font-bold text-gray-700 mb-1">
                          Cơ cấu Nguồn vốn {yrLabel ? `(${yrLabel})` : ''}
                        </span>
                        <span className="text-[11px] text-gray-400 mb-2">
                          Tổng: <strong className="text-gray-700">{capTotal.toLocaleString('vi-VN', { maximumFractionDigits: 1 })} Tỷ</strong>
                          {capitalData.length === 2 && Number(capitalData[1]?.value) > 0 && (
                            <span
                              className="ml-2 text-amber-700 font-semibold cursor-help"
                              title="Tỷ lệ Tổng nợ phải trả (ngắn hạn + dài hạn) chia Vốn chủ sở hữu trên Bảng Cân đối kế toán."
                            >
                              · Tổng nợ/VCSH: {(Number(capitalData[0].value) / Number(capitalData[1].value)).toFixed(2)}x
                            </span>
                          )}
                        </span>
                        {capitalData.length > 0 ? (
                          <div className="w-full h-[290px]">
                            <ResponsiveContainer width="100%" height="100%">
                              <PieChart>
                                <Pie
                                  data={capitalData}
                                  cx="50%"
                                  cy="46%"
                                  innerRadius={62}
                                  outerRadius={96}
                                  paddingAngle={4}
                                  dataKey="value"
                                  isAnimationActive={false}
                                >
                                  {capitalData.map((_entry: any, index: number) => (
                                    <Cell key={`cap-cell-${index}`} fill={CAPITAL_COLORS[index % CAPITAL_COLORS.length]} />
                                  ))}
                                </Pie>
                                <Tooltip
                                  formatter={(value: any, name: any) => {
                                    const num = Number(value) || 0;
                                    const pct = capTotal > 0 ? ((num / capTotal) * 100).toFixed(1) : '0.0';
                                    return [`${num.toLocaleString('vi-VN', { maximumFractionDigits: 1 })} Tỷ (${pct}%)`, String(name ?? '')];
                                  }}
                                />
                                <Legend
                                  verticalAlign="bottom"
                                  iconType="circle"
                                  formatter={(value: any) => {
                                    const row = capitalData.find((d: any) => d.name === value);
                                    const pct = row && capTotal > 0 ? ((Number(row.value) / capTotal) * 100).toFixed(1) : null;
                                    return <span className="text-xs text-gray-700 font-medium">{value}{pct ? ` (${pct}%)` : ''}</span>;
                                  }}
                                />
                              </PieChart>
                            </ResponsiveContainer>
                          </div>
                        ) : (
                          <div className="h-[290px] flex items-center justify-center text-xs text-gray-400">
                            Chưa có dữ liệu cơ cấu nguồn vốn
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })()}

                {/* 4. CASH FLOW CHART */}
                {activeTab === 'Báo cáo tài chính' && bctcSubTab === 'Lưu chuyển tiền tệ' && (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={activeYearReports?.cfChart || data?.financials?.cfChart || []} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                      <XAxis dataKey="period" axisLine={false} tickLine={false} tick={{ fill: '#94a3b8', fontSize: 11 }} dy={10} />
                      <YAxis axisLine={false} tickLine={false} tick={{ fill: '#94a3b8', fontSize: 11 }} />
                      <Tooltip
                        contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)', fontSize: '12px' }}
                        formatter={(val: any) => [`${Number(val).toLocaleString()} Tỷ VNĐ`]}
                      />
                      <Legend verticalAlign="top" height={36} iconType="circle" />
                      <Bar dataKey="operating" name="HĐ Kinh doanh" fill="#10b981" radius={[3, 3, 0, 0]} />
                      <Bar dataKey="investing" name="HĐ Đầu tư" fill="#f59e0b" radius={[3, 3, 0, 0]} />
                      <Bar dataKey="financing" name="HĐ Tài chính" fill="#8b5cf6" radius={[3, 3, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                )}

                {/* 5. FINANCIAL RATIOS & VALUATION DASHBOARD */}
                {activeTab === 'Chỉ số tài chính' && (
                  <div className="w-full space-y-5 py-2">
                    {/* Top Section: Radar Chart + Financial Health Summary Card */}
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6 items-center bg-slate-50/70 p-4 rounded-xl border border-gray-200">
                      <div>
                        <div className="flex items-center justify-between gap-2 mb-2">
                          <h4 className="text-xs font-bold text-gray-700 flex items-center gap-1.5">
                            <Activity className="w-4 h-4 text-blue-600 shrink-0" />
                            <span>Sức khỏe tài chính &amp; định giá</span>
                          </h4>
                          <span className="text-[10px] text-blue-700 bg-blue-100 font-semibold px-2 py-0.5 rounded-full whitespace-nowrap shrink-0">
                            Thang 100 điểm
                          </span>
                        </div>
                        <div className="h-64 w-full">
                          <ResponsiveContainer width="100%" height="100%">
                            <RadarChart data={data?.financials?.radarScores || []} margin={{ top: 10, right: 20, bottom: 10, left: 20 }}>
                              <PolarGrid stroke="#cbd5e1" strokeDasharray="3 3" />
                              <PolarAngleAxis dataKey="subject" tick={{ fill: '#334155', fontSize: 11, fontWeight: 600 }} />
                              <PolarRadiusAxis angle={30} domain={[0, 100]} stroke="#94a3b8" tick={{ fontSize: 9 }} />
                              <Radar name={selectedTicker} dataKey="score" stroke="#2563eb" fill="#3b82f6" fillOpacity={0.45} strokeWidth={2} />
                              <Tooltip
                                contentStyle={{ borderRadius: '8px', border: '1px solid #e2e8f0', fontSize: '11px' }}
                                formatter={(val: any) => [`${val}/100 điểm`, 'Điểm số']}
                              />
                            </RadarChart>
                          </ResponsiveContainer>
                        </div>
                      </div>

                      {/* Health Score Overview */}
                      <div className="space-y-3">
                        <div className="bg-white p-4 rounded-xl border border-gray-200">
                          <div className="flex items-center justify-between">
                            <span className="text-xs font-medium text-gray-500">Đánh giá tổng thể</span>
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-xs font-medium bg-emerald-50 text-emerald-700 border border-emerald-200">
                              <CheckCircle2 className="w-3.5 h-3.5" /> Rất tốt
                            </span>
                          </div>
                          <div className="mt-2 flex items-baseline gap-2">
                            <span className="text-3xl font-semibold font-mono text-gray-900">
                              {(() => {
                                const scores = data?.financials?.radarScores || [];
                                if (scores.length === 0) return '—';
                                const avg = Math.round(scores.reduce((acc: number, s: any) => acc + (s.score || 0), 0) / scores.length);
                                return avg;
                              })()}
                            </span>
                            <span className="text-sm font-medium text-gray-400">/ 100 điểm</span>
                          </div>
                        </div>

                        {/* 3 Quick Highlight Metrics (benchmarks synced with valuationGroups) */}
                        {(() => {
                          const peItem = data?.financials?.valuationGroups?.valuation?.find((i: any) => i.code === 'PE');
                          const roeItem = data?.financials?.valuationGroups?.profitability?.find((i: any) => i.code === 'ROE');
                          const deItem = data?.financials?.valuationGroups?.solvency?.find((i: any) => i.code === 'DE');
                          return (
                            <div className="grid grid-cols-3 gap-2">
                              <div className="bg-white p-2.5 rounded-lg border border-gray-200 text-center">
                                <span className="text-[11px] text-gray-500 font-medium block">P/E hiện tại</span>
                                <span className="text-base font-semibold font-mono text-gray-900">
                                  {peItem?.value ?? '—'}
                                </span>
                                <span className="text-[10px] text-gray-400 block whitespace-nowrap">
                                  Chuẩn {peItem?.benchmark || '< 15x'}
                                </span>
                              </div>
                              <div className="bg-white p-2.5 rounded-lg border border-gray-200 text-center">
                                <span className="text-[11px] text-gray-500 font-medium block">ROE</span>
                                <span className="text-base font-semibold font-mono text-gray-900">
                                  {roeItem?.value !== undefined && roeItem?.value !== null ? `${roeItem.value}%` : '—'}
                                </span>
                                <span className="text-[10px] text-gray-400 block whitespace-nowrap">
                                  Chuẩn {roeItem?.benchmark || '> 15%'}
                                </span>
                              </div>
                              <div
                                className="bg-white p-2.5 rounded-lg border border-gray-200 text-center cursor-help"
                                title="Tỷ lệ Nợ vay tài chính / Vốn chủ sở hữu kỳ gần nhất theo báo cáo phân tích tỷ số (khác với Tổng nợ phải trả / VCSH trên bảng Cân đối kế toán)."
                              >
                                <span className="text-[11px] text-gray-500 font-medium block">Nợ vay / VCSH</span>
                                <span className="text-base font-semibold font-mono text-gray-900">
                                  {deItem?.value ?? '—'}
                                </span>
                                <span className="text-[10px] text-gray-400 block whitespace-nowrap">
                                  Chuẩn {deItem?.benchmark || '< 1.2x'}
                                </span>
                              </div>
                            </div>
                          );
                        })()}
                      </div>
                    </div>

                    {/* Bottom Section: 3 Categorized Indicator Groups */}
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-start">
                      {/* Group 1: Valuation */}
                      <div className="bg-white border border-gray-200 rounded-xl p-4">
                        <div className="flex items-center gap-2 pb-2.5 border-b border-gray-100 mb-3">
                          <Award className="w-4 h-4 text-gray-400" />
                          <h3 className="font-semibold text-xs text-gray-800">Bộ chỉ số định giá</h3>
                        </div>
                        <div className="space-y-2.5">
                          {(data?.financials?.valuationGroups?.valuation || []).map((item: any, idx: number) => (
                            <div key={idx} className="flex items-center justify-between gap-2 text-xs p-1.5 rounded-lg hover:bg-gray-50">
                              <div className="min-w-0">
                                <span className="font-semibold text-gray-800">{item.name}</span>
                                <span className="text-[11px] text-gray-400 block truncate">{item.fullName}</span>
                              </div>
                              <div className="text-right shrink-0">
                                <span className="font-semibold font-mono text-gray-900 text-sm whitespace-nowrap">
                                  {item.value !== null && item.value !== undefined ? (item.code === 'EPS' ? Number(item.value).toLocaleString('vi-VN', { maximumFractionDigits: 0 }) : item.value) : '—'} {item.unit}
                                </span>
                                <span className="text-[10px] text-gray-400 block whitespace-nowrap">Chuẩn: {item.benchmark}</span>
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>

                      {/* Group 2: Profitability */}
                      <div className="bg-white border border-gray-200 rounded-xl p-4">
                        <div className="flex items-center gap-2 pb-2.5 border-b border-gray-100 mb-3">
                          <TrendingUp className="w-4 h-4 text-gray-400" />
                          <h3 className="font-semibold text-xs text-gray-800">Khả năng sinh lời</h3>
                        </div>
                        <div className="space-y-2.5">
                          {(data?.financials?.valuationGroups?.profitability || []).map((item: any, idx: number) => (
                            <div key={idx} className="flex items-center justify-between gap-2 text-xs p-1.5 rounded-lg hover:bg-gray-50">
                              <div className="min-w-0">
                                <span className="font-semibold text-gray-800">{item.name}</span>
                                <span className="text-[11px] text-gray-400 block truncate">{item.fullName}</span>
                              </div>
                              <div className="text-right shrink-0">
                                <span className="font-semibold font-mono text-emerald-700 text-sm whitespace-nowrap">
                                  {item.value !== null && item.value !== undefined ? `${item.value}%` : '—'}
                                </span>
                                <span className="text-[10px] text-gray-400 block whitespace-nowrap">Chuẩn: {item.benchmark}</span>
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>

                      {/* Group 3: Solvency */}
                      <div className="bg-white border border-gray-200 rounded-xl p-4">
                        <div className="flex items-center gap-2 pb-2.5 border-b border-gray-100 mb-3">
                          <Shield className="w-4 h-4 text-gray-400" />
                          <h3 className="font-semibold text-xs text-gray-800">Cơ cấu vốn &amp; thanh khoản</h3>
                        </div>
                        <div className="space-y-2.5">
                          {(data?.financials?.valuationGroups?.solvency || []).map((item: any, idx: number) => (
                            <div key={idx} className="flex items-center justify-between gap-2 text-xs p-1.5 rounded-lg hover:bg-gray-50">
                              <div className="min-w-0">
                                <span className="font-semibold text-gray-800">{item.name}</span>
                                <span className="text-[11px] text-gray-400 block truncate">{item.fullName}</span>
                              </div>
                              <div className="text-right shrink-0">
                                <span className="font-semibold font-mono text-gray-900 text-sm whitespace-nowrap">
                                  {item.value !== null && item.value !== undefined ? item.value : '—'} {item.unit}
                                </span>
                                <span className="text-[10px] text-gray-400 block whitespace-nowrap">Chuẩn: {item.benchmark}</span>
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  </div>
                )}

                {/* 6. PEER BENCHMARKING (SO SÁNH CÙNG NGÀNH) */}
                {activeTab === 'So sánh cùng ngành' && (() => {
                  const peers = peerComp?.peers || [];
                  const avg = peerComp?.industryAvg || {};
                  if (peers.length === 0) {
                    return (
                      <div className="h-[340px] flex items-center justify-center text-gray-400">
                        <div className="text-center">
                          <Users className="w-10 h-10 mx-auto mb-2 text-gray-300" />
                          <p className="text-sm font-medium">Chưa có dữ liệu doanh nghiệp cùng ngành cho {selectedTicker}</p>
                        </div>
                      </div>
                    );
                  }

                  const chartLimit = peerCorrScope === 'ALL' ? Math.min(25, peers.length) : Math.min(10, peers.length);
                  const chartSource = (() => {
                    const sliced = peers.slice(0, chartLimit);
                    if (sliced.some((p: any) => p.isCurrent || p.ticker === selectedTicker)) return sliced;
                    const cur = peers.find((p: any) => p.isCurrent || p.ticker === selectedTicker);
                    return cur ? [...peers.slice(0, Math.max(0, chartLimit - 1)), cur] : sliced;
                  })();
                  const chartPeers = chartSource.map((p: any) => ({
                    ...p,
                    peChart: p.pe !== null && p.pe > 0 && p.pe < 80 ? p.pe : null,
                  }));

                  const qPeer = peerTableSearch.toLowerCase().trim();
                  const filteredPeers = qPeer
                    ? peers.filter((p: any) =>
                        p.ticker?.toLowerCase().includes(qPeer) ||
                        (p.companyName && p.companyName.toLowerCase().includes(qPeer))
                      )
                    : peers;

                  return (
                    <div className="space-y-5">
                      {/* Side-by-side Comparative Charts */}
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                        {/* Chart A: ROE (%) */}
                        <div className="bg-slate-50/40 border border-slate-100 rounded-xl p-3">
                          <div className="flex items-center justify-between mb-2">
                            <span className="text-[11px] font-bold text-gray-600">Hiệu quả sinh lời ROE (%)</span>
                            {avg.roe !== null && avg.roe !== undefined && (
                              <span className="text-[10px] font-semibold text-amber-700 bg-amber-50 px-2 py-0.5 rounded border border-amber-200">
                                TB ngành: {avg.roe}%
                              </span>
                            )}
                          </div>
                          <div className="h-56">
                            <ResponsiveContainer width="100%" height="100%">
                              <BarChart data={chartPeers} margin={{ top: 8, right: 8, left: -18, bottom: chartPeers.length > 10 ? 6 : 0 }}>
                                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                                <XAxis
                                  dataKey="ticker"
                                  axisLine={false}
                                  tickLine={false}
                                  interval={0}
                                  angle={chartPeers.length > 10 ? -35 : 0}
                                  textAnchor={chartPeers.length > 10 ? 'end' : 'middle'}
                                  height={chartPeers.length > 10 ? 36 : 24}
                                  tick={{ fill: '#475569', fontSize: 10, fontWeight: 600 }}
                                />
                                <YAxis axisLine={false} tickLine={false} tick={{ fill: '#94a3b8', fontSize: 10 }} unit="%" />
                                <Tooltip
                                  contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 12px rgb(0 0 0 / 0.1)', fontSize: '12px' }}
                                  formatter={(v: any) => [v !== null && v !== undefined ? `${Number(v).toFixed(2)}%` : '—', 'ROE']}
                                />
                                {avg.roe !== null && avg.roe !== undefined && (
                                  <ReferenceLine y={avg.roe} stroke="#d97706" strokeDasharray="4 3" strokeWidth={1.5} />
                                )}
                                <Bar dataKey="roe" name="ROE (%)" radius={[4, 4, 0, 0]} maxBarSize={28}>
                                  {chartPeers.map((entry: any) => (
                                    <Cell
                                      key={`roe-${entry.ticker}`}
                                      fill={entry.isCurrent ? '#2563eb' : '#93c5fd'}
                                      fillOpacity={entry.isCurrent ? 1 : 0.78}
                                    />
                                  ))}
                                </Bar>
                              </BarChart>
                            </ResponsiveContainer>
                          </div>
                        </div>

                        {/* Chart B: P/E (x) */}
                        <div className="bg-slate-50/40 border border-slate-100 rounded-xl p-3">
                          <div className="flex items-center justify-between gap-2 mb-2">
                            <span className="text-[11px] font-bold text-gray-600">
                              Định giá P/E (lần) <span className="font-normal text-gray-400">(ẩn P/E âm / ≥ 80x)</span>
                            </span>
                            {avg.pe !== null && avg.pe !== undefined && (
                              <span
                                className="text-[10px] font-semibold text-amber-700 bg-amber-50 px-2 py-0.5 rounded border border-amber-200 whitespace-nowrap cursor-help"
                                title="Trung bình P/E các doanh nghiệp cùng ngành (loại trừ ngoại lệ P/E âm hoặc ≥ 80x)."
                              >
                                TB ngành: {avg.pe}x
                              </span>
                            )}
                          </div>
                          <div className="h-56">
                            <ResponsiveContainer width="100%" height="100%">
                              <BarChart data={chartPeers} margin={{ top: 8, right: 8, left: -18, bottom: chartPeers.length > 10 ? 6 : 0 }}>
                                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                                <XAxis
                                  dataKey="ticker"
                                  axisLine={false}
                                  tickLine={false}
                                  interval={0}
                                  angle={chartPeers.length > 10 ? -35 : 0}
                                  textAnchor={chartPeers.length > 10 ? 'end' : 'middle'}
                                  height={chartPeers.length > 10 ? 36 : 24}
                                  tick={{ fill: '#475569', fontSize: 10, fontWeight: 600 }}
                                />
                                <YAxis axisLine={false} tickLine={false} tick={{ fill: '#94a3b8', fontSize: 10 }} unit="x" />
                                <Tooltip
                                  contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 12px rgb(0 0 0 / 0.1)', fontSize: '12px' }}
                                  formatter={(v: any) => [v !== null && v !== undefined ? `${Number(v).toFixed(2)}x` : '—', 'P/E']}
                                />
                                {avg.pe !== null && avg.pe !== undefined && (
                                  <ReferenceLine y={avg.pe} stroke="#d97706" strokeDasharray="4 3" strokeWidth={1.5} />
                                )}
                                <Bar dataKey="peChart" name="P/E (lần)" radius={[4, 4, 0, 0]} maxBarSize={28}>
                                  {chartPeers.map((entry: any) => (
                                    <Cell
                                      key={`pe-${entry.ticker}`}
                                      fill={entry.isCurrent ? '#10b981' : '#94a3b8'}
                                      fillOpacity={entry.isCurrent ? 1 : 0.72}
                                    />
                                  ))}
                                </Bar>
                              </BarChart>
                            </ResponsiveContainer>
                          </div>
                        </div>
                      </div>

                      {/* Staircase Upper-Triangular Price Correlation Heatmap (ggcorrplot style) */}
                      {(() => {
                        const corrByPeriod = peerComp?.correlationByPeriod || {};
                        const activeCorr = corrByPeriod[peerCorrPeriod] || corrByPeriod['1y'] || corrByPeriod['6m'] || corrByPeriod['3y'] || null;
                        const allCorrTickers: string[] = activeCorr?.tickers || [];
                        const upperTri: Array<Array<number | null>> = activeCorr?.upperTri || [];
                        if (!activeCorr || allCorrTickers.length < 2 || upperTri.length === 0) {
                          return null;
                        }

                        const visibleCount = peerCorrScope === 'ALL'
                          ? allCorrTickers.length
                          : Math.min(10, allCorrTickers.length);
                        const visTickers = allCorrTickers.slice(0, visibleCount);
                        const nVis = visTickers.length;
                        const tileMinW = nVis <= 12 ? 46 : nVis <= 19 ? 34 : 33;
                        const tileH = nVis <= 18 ? 31 : 28;

                        const getHeatColors = (val: number | null | undefined): { bg: string; text: string } => {
                          if (val === null || val === undefined || Number.isNaN(val)) {
                            return { bg: '#f8fafc', text: '#cbd5e1' };
                          }
                          const v = Math.max(-1, Math.min(1, Number(val)));
                          const lerp = (a: number, b: number, t: number) => Math.round(a + (b - a) * t);
                          const neutral = [241, 243, 246];
                          let r: number, g: number, b: number;
                          if (v >= 0) {
                            const mid = [246, 152, 122];
                            const hi = [229, 64, 34];
                            if (v <= 0.5) {
                              const t = v / 0.5;
                              r = lerp(neutral[0], mid[0], t);
                              g = lerp(neutral[1], mid[1], t);
                              b = lerp(neutral[2], mid[2], t);
                            } else {
                              const t = (v - 0.5) / 0.5;
                              r = lerp(mid[0], hi[0], t);
                              g = lerp(mid[1], hi[1], t);
                              b = lerp(mid[2], hi[2], t);
                            }
                            return { bg: `rgb(${r}, ${g}, ${b})`, text: '#111827' };
                          } else {
                            const av = Math.abs(v);
                            const mid = [151, 191, 211];
                            const lo = [61, 136, 168];
                            if (av <= 0.5) {
                              const t = av / 0.5;
                              r = lerp(neutral[0], mid[0], t);
                              g = lerp(neutral[1], mid[1], t);
                              b = lerp(neutral[2], mid[2], t);
                            } else {
                              const t = (av - 0.5) / 0.5;
                              r = lerp(mid[0], lo[0], t);
                              g = lerp(mid[1], lo[1], t);
                              b = lerp(mid[2], lo[2], t);
                            }
                            return { bg: `rgb(${r}, ${g}, ${b})`, text: av > 0.72 ? '#ffffff' : '#111827' };
                          }
                        };

                        return (
                          <div className="bg-slate-50/40 border border-slate-200/80 rounded-xl p-4 space-y-3">
                            {/* Header + Timeframe & Scope Switches */}
                            <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-2 pb-2 border-b border-slate-200/70">
                              <div className="flex items-center gap-2 flex-wrap">
                                <Activity className="w-4 h-4 text-emerald-600 shrink-0" />
                                <span className="text-xs font-bold text-gray-800">
                                  Ma Trận Tương Quan Giá ({nVis}/{allCorrTickers.length} Mã Cùng Ngành)
                                </span>
                                <MarketTip
                                  text="Hệ số tương quan Pearson (r) từ -1.0 (ngược chiều) đến +1.0 (đồng pha). Hàng dưới cùng là cổ phiếu đang chọn; mỗi nhãn trên bậc thang giao với đúng hàng ngang và cột dọc của mã đó."
                                  position="bottom-left"
                                >
                                  <Info className="w-3.5 h-3.5 text-blue-500 hover:text-blue-700 cursor-help" />
                                </MarketTip>
                                {activeCorr.startDate && (
                                  <span className="text-[11px] font-mono text-gray-500 bg-white px-2 py-0.5 rounded border border-gray-200 whitespace-nowrap">
                                    {activeCorr.startDate} → {activeCorr.endDate} ({activeCorr.sessions} phiên)
                                  </span>
                                )}
                              </div>

                              <div className="flex flex-wrap items-center gap-2">
                                {/* Peer count scope buttons (Default Top 10, option Tất cả) */}
                                {allCorrTickers.length > 10 && (
                                  <div className="inline-flex bg-white p-0.5 rounded-lg border border-gray-200 text-[11px] font-bold">
                                    <button
                                      type="button"
                                      onClick={() => setPeerCorrScope('TOP10')}
                                      className={`px-2.5 py-1 rounded-md whitespace-nowrap transition cursor-pointer ${
                                        peerCorrScope === 'TOP10' ? 'bg-blue-50 text-blue-700 font-bold' : 'text-gray-600 hover:bg-gray-100'
                                      }`}
                                    >
                                      Top 10
                                    </button>
                                    <button
                                      type="button"
                                      onClick={() => setPeerCorrScope('ALL')}
                                      className={`px-2.5 py-1 rounded-md whitespace-nowrap transition cursor-pointer ${
                                        peerCorrScope === 'ALL' ? 'bg-blue-50 text-blue-700 font-bold' : 'text-gray-600 hover:bg-gray-100'
                                      }`}
                                    >
                                      Tất cả ({allCorrTickers.length})
                                    </button>
                                  </div>
                                )}

                                {/* Timeframe toggle */}
                                <div className="inline-flex bg-white p-0.5 rounded-lg border border-gray-200 text-[11px] font-bold">
                                  {[
                                    { id: '6m', label: '6 Tháng' },
                                    { id: '1y', label: '1 Năm' },
                                    { id: '3y', label: '3 Năm' },
                                  ].map((tf) => {
                                    const available = Boolean(corrByPeriod[tf.id]);
                                    const isActive = (corrByPeriod[peerCorrPeriod] ? peerCorrPeriod : (corrByPeriod['1y'] ? '1y' : Object.keys(corrByPeriod)[0])) === tf.id;
                                    return (
                                      <button
                                        key={tf.id}
                                        type="button"
                                        disabled={!available}
                                        onClick={() => setPeerCorrPeriod(tf.id as '6m' | '1y' | '3y')}
                                        className={`px-2.5 py-1 rounded-md whitespace-nowrap transition-colors cursor-pointer ${
                                          isActive
                                            ? 'bg-blue-600 text-white shadow-sm'
                                            : available
                                            ? 'text-gray-600 hover:bg-gray-100'
                                            : 'text-gray-300 cursor-not-allowed'
                                        }`}
                                      >
                                        {tf.label}
                                      </button>
                                    );
                                  })}
                                </div>
                              </div>
                            </div>

                            {/* Top Correlated Strip + Active Hover Readout */}
                            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs">
                              {(() => {
                                const visSet = new Set(visTickers);
                                const scopedTopPeers = (Array.isArray(activeCorr.topPeers) ? activeCorr.topPeers : []).filter(
                                  (tp: any) => peerCorrScope === 'ALL' || visSet.has(tp.ticker)
                                );
                                return scopedTopPeers.length > 0 ? (
                                  <div className="flex items-center gap-1.5 flex-wrap">
                                    <span className="text-gray-500 font-medium">
                                      Đồng pha nhất với <strong className="text-gray-900">{selectedTicker}</strong>:
                                    </span>
                                    {scopedTopPeers.slice(0, 4).map((tp: any) => (
                                      <button
                                        key={tp.ticker}
                                        type="button"
                                        onClick={() => setSelectedTicker(tp.ticker)}
                                        className="group inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-white border border-rose-200 text-[11px] font-bold text-gray-800 hover:bg-[#e54022] hover:text-white hover:border-[#e54022] transition-colors cursor-pointer"
                                        title={`Bấm để chuyển sang phân tích ${tp.ticker}`}
                                      >
                                        <span>{tp.ticker}</span>
                                        <span className="font-mono text-[#d93b1e] group-hover:text-white">
                                          {Number(tp.corr).toFixed(2)}
                                        </span>
                                      </button>
                                    ))}
                                  </div>
                                ) : <div />;
                              })()}

                              <div className="text-[11px] font-mono text-gray-600 bg-white px-2.5 py-1 rounded-md border border-gray-200 self-start sm:self-auto">
                                {hoveredCorrCell ? (
                                  <span>
                                    <strong className="text-gray-900">{hoveredCorrCell.rTicker}</strong> ×{' '}
                                    <strong className="text-gray-900">{hoveredCorrCell.cTicker}</strong>:{' '}
                                    <strong className={hoveredCorrCell.val !== null && hoveredCorrCell.val >= 0.5 ? 'text-[#d93b1e]' : hoveredCorrCell.val !== null && hoveredCorrCell.val < 0 ? 'text-[#2c7a9b]' : 'text-gray-900'}>
                                      r = {hoveredCorrCell.val !== null ? hoveredCorrCell.val.toFixed(2) : '—'}
                                    </strong>
                                  </span>
                                ) : (
                                  <span className="text-gray-400 font-sans">Rê chuột vào ô để đối chiếu cặp cổ phiếu</span>
                                )}
                              </div>
                            </div>

                            {/* Upper-Triangular Staircase Grid + Vertical Colorbar Legend */}
                            <div className="bg-white border border-gray-200 rounded-xl p-3 flex items-center justify-between gap-3">
                              <div className="flex-1 overflow-x-auto max-h-[680px] overflow-y-auto">
                                <div
                                  className={nVis <= 19 ? 'grid w-full' : 'inline-grid'}
                                  style={{
                                    gridTemplateColumns: `repeat(${nVis}, minmax(${tileMinW}px, 1fr))`,
                                    gap: '2px',
                                    minWidth: `${nVis * tileMinW + (nVis - 1) * 2}px`,
                                  }}
                                  onMouseLeave={() => setHoveredCorrCell(null)}
                                >
                                  {Array.from({ length: nVis }).map((_, gridRow) => {
                                    const i = nVis - 1 - gridRow;
                                    const rowTicker = visTickers[i];
                                    const isCurRow = rowTicker === selectedTicker;
                                    const isRowHighlighted = hoveredCorrCell && (hoveredCorrCell.rTicker === rowTicker || hoveredCorrCell.cTicker === rowTicker);

                                    return Array.from({ length: nVis }).map((__, colIdx) => {
                                      if (colIdx < i) {
                                        return <div key={`empty-${gridRow}-${colIdx}`} />;
                                      }
                                      if (colIdx === i) {
                                        const isTopMost = gridRow === 0;
                                        return (
                                          <div
                                            key={`label-${rowTicker}`}
                                            className={`flex ${isTopMost ? 'items-end justify-center pb-1' : 'items-center justify-end pr-1.5'}`}
                                            style={{ height: `${tileH}px` }}
                                          >
                                            <button
                                              type="button"
                                              onClick={() => setSelectedTicker(rowTicker)}
                                              title={`Bấm để chuyển phân tích mã ${rowTicker}`}
                                              className={`px-1.5 py-0.5 rounded font-mono text-[11px] font-bold transition-colors cursor-pointer ${
                                                isCurRow
                                                  ? 'bg-blue-600 text-white shadow-xs'
                                                  : isRowHighlighted
                                                  ? 'bg-amber-100 text-amber-950 ring-1 ring-amber-400'
                                                  : 'text-gray-700 hover:bg-slate-100 hover:text-gray-950'
                                              }`}
                                            >
                                              {rowTicker}
                                            </button>
                                          </div>
                                        );
                                      }

                                      const colTicker = visTickers[colIdx];
                                      const val = upperTri[i]?.[colIdx - i - 1] ?? null;
                                      const { bg, text } = getHeatColors(val);
                                      const isHighlightedPair =
                                        hoveredCorrCell &&
                                        hoveredCorrCell.rTicker === rowTicker &&
                                        hoveredCorrCell.cTicker === colTicker;

                                      return (
                                        <div
                                          key={`cell-${i}-${colIdx}`}
                                          onMouseEnter={() => setHoveredCorrCell({ rTicker: rowTicker, cTicker: colTicker, val })}
                                          onClick={() => setSelectedTicker(colTicker)}
                                          title={`${rowTicker} × ${colTicker}: r = ${val !== null ? Number(val).toFixed(2) : '—'} (Bấm để xem ${colTicker})`}
                                          className={`flex items-center justify-center font-mono font-semibold select-none cursor-pointer transition-transform ${
                                            nVis > 19 ? 'text-[9.5px]' : 'text-[10px]'
                                          } ${isHighlightedPair ? 'ring-2 ring-gray-900 z-10 scale-[1.03]' : ''}`}
                                          style={{
                                            height: `${tileH}px`,
                                            backgroundColor: bg,
                                            color: text,
                                          }}
                                        >
                                          {val !== null ? (Math.abs(val) === 0 ? '0' : val.toFixed(2).replace(/\.00$/, '')) : '—'}
                                        </div>
                                      );
                                    });
                                  })}
                                </div>
                              </div>

                              {/* Vertical Diverging Colorbar Legend (-1.0 to 1.0) */}
                              <div className="shrink-0 hidden sm:flex items-center gap-2 pl-3 border-l border-gray-100 select-none">
                                <div
                                  className="w-3.5 h-44 rounded-xs border border-gray-200/80"
                                  style={{
                                    background: 'linear-gradient(to bottom, #e54022 0%, #f6987a 25%, #f1f3f6 50%, #97bfd3 75%, #3d88a8 100%)',
                                  }}
                                />
                                <div className="h-44 flex flex-col justify-between text-[10px] font-mono font-semibold text-gray-600 leading-none">
                                  <span>1.0</span>
                                  <span>0.5</span>
                                  <span>0.0</span>
                                  <span>-0.5</span>
                                  <span>-1.0</span>
                                </div>
                              </div>
                            </div>

                            <div className="flex items-center text-[10.5px] text-gray-400">
                              <span>Ô đỏ càng đậm = 2 cổ phiếu biến động giá cùng chiều càng mạnh; ô xanh dương = biến động ngược chiều.</span>
                            </div>
                          </div>
                        );
                      })()}

                      {/* Full Industry Peer Table (All Companies + Quick Search) */}
                      <div className="border border-gray-200 rounded-xl overflow-hidden bg-white">
                        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 px-3 py-2.5 bg-slate-50/70 border-b border-gray-200">
                          <span className="text-xs font-bold text-gray-700">
                            Bảng Xếp Hạng Toàn Ngành ({filteredPeers.length}/{peers.length} doanh nghiệp)
                          </span>
                          <div className="relative w-full sm:w-56">
                            <Search className="w-3.5 h-3.5 text-gray-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
                            <input
                              type="text"
                              value={peerTableSearch}
                              onChange={(e) => setPeerTableSearch(e.target.value)}
                              placeholder="Tìm mã / tên công ty..."
                              className="w-full pl-8 pr-3 py-1 text-xs bg-white border border-gray-200 rounded-lg focus:outline-none focus:border-blue-500"
                            />
                          </div>
                        </div>
                        <div className="overflow-x-auto max-h-[440px] overflow-y-auto">
                          <table className="w-full text-xs text-left border-collapse">
                            <thead className="bg-slate-50 text-gray-600 uppercase text-[10px] font-bold border-b border-gray-200 sticky top-0 z-10">
                              <tr>
                                <th className="py-2.5 px-3">#</th>
                                <th className="py-2.5 px-3">Mã CP</th>
                                <th className="py-2.5 px-3">Doanh nghiệp</th>
                                <th className="py-2.5 px-3 text-right">Vốn hóa (Tỷ)</th>
                                <th className="py-2.5 px-3 text-right">P/E</th>
                                <th className="py-2.5 px-3 text-right">P/B</th>
                                <th className="py-2.5 px-3 text-right">ROE (%)</th>
                                <th className="py-2.5 px-3 text-right">ROA (%)</th>
                                <th className="py-2.5 px-3 text-right">Biên LN ròng</th>
                                <th className="py-2.5 px-3 text-right">Nợ/VCSH</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-gray-100 bg-white">
                              {filteredPeers.map((p: any, idx: number) => (
                                <tr
                                  key={p.ticker}
                                  onClick={() => setSelectedTicker(p.ticker)}
                                  className={`cursor-pointer transition-colors ${
                                    p.isCurrent ? 'bg-blue-50/70 font-semibold' : 'hover:bg-gray-50'
                                  }`}
                                >
                                  <td className="py-2 px-3 font-mono text-[11px] text-gray-400">{idx + 1}</td>
                                  <td className="py-2 px-3 whitespace-nowrap">
                                    <span className={`inline-block px-2 py-0.5 rounded font-bold text-[11px] ${
                                      p.isCurrent ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-800'
                                    }`}>
                                      {p.ticker}
                                    </span>
                                  </td>
                                  <td className="py-2 px-3 max-w-[210px] truncate text-gray-700" title={p.companyName}>
                                    {p.companyName}
                                  </td>
                                  <td className="py-2 px-3 text-right font-mono text-gray-900">
                                    {p.marketCap !== null && p.marketCap !== undefined ? p.marketCap.toLocaleString('vi-VN', { maximumFractionDigits: 0 }) : '—'}
                                  </td>
                                  <td className="py-2 px-3 text-right font-mono text-gray-800">
                                    {p.pe !== null && p.pe !== undefined ? `${p.pe.toFixed(2)}x` : '—'}
                                  </td>
                                  <td className="py-2 px-3 text-right font-mono text-gray-800">
                                    {p.pb !== null && p.pb !== undefined ? `${p.pb.toFixed(2)}x` : '—'}
                                  </td>
                                  <td className={`py-2 px-3 text-right font-mono font-semibold ${
                                    p.roe !== null && p.roe >= 15 ? 'text-emerald-700' : (p.roe !== null && p.roe < 0 ? 'text-rose-600' : 'text-gray-800')
                                  }`}>
                                    {p.roe !== null && p.roe !== undefined ? `${p.roe.toFixed(1)}%` : '—'}
                                  </td>
                                  <td className="py-2 px-3 text-right font-mono text-gray-700">
                                    {p.roa !== null && p.roa !== undefined ? `${p.roa.toFixed(1)}%` : '—'}
                                  </td>
                                  <td className="py-2 px-3 text-right font-mono text-gray-700">
                                    {p.netMargin !== null && p.netMargin !== undefined ? `${p.netMargin.toFixed(1)}%` : '—'}
                                  </td>
                                  <td className="py-2 px-3 text-right font-mono text-gray-700">
                                    {p.debtToEquity !== null && p.debtToEquity !== undefined ? `${p.debtToEquity.toFixed(2)}x` : '—'}
                                  </td>
                                </tr>
                              ))}
                              {/* Industry Average Summary Row */}
                              <tr className="bg-amber-50/90 font-bold text-amber-900 border-t-2 border-amber-200 sticky bottom-0 z-10">
                                <td className="py-2 px-3" colSpan={3}>Trung bình toàn ngành ({peerComp.scopeLabel})</td>
                                <td className="py-2 px-3 text-right font-mono">
                                  {avg.marketCap !== null && avg.marketCap !== undefined ? avg.marketCap.toLocaleString('vi-VN', { maximumFractionDigits: 0 }) : '—'}
                                </td>
                                <td className="py-2 px-3 text-right font-mono">{avg.pe !== null && avg.pe !== undefined ? `${avg.pe}x` : '—'}</td>
                                <td className="py-2 px-3 text-right font-mono">{avg.pb !== null && avg.pb !== undefined ? `${avg.pb}x` : '—'}</td>
                                <td className="py-2 px-3 text-right font-mono">{avg.roe !== null && avg.roe !== undefined ? `${avg.roe}%` : '—'}</td>
                                <td className="py-2 px-3 text-right font-mono">{avg.roa !== null && avg.roa !== undefined ? `${avg.roa}%` : '—'}</td>
                                <td className="py-2 px-3 text-right font-mono">{avg.netMargin !== null && avg.netMargin !== undefined ? `${avg.netMargin}%` : '—'}</td>
                                <td className="py-2 px-3 text-right font-mono">{avg.debtToEquity !== null && avg.debtToEquity !== undefined ? `${avg.debtToEquity}x` : '—'}</td>
                              </tr>
                            </tbody>
                          </table>
                        </div>
                      </div>
                    </div>
                  );
                })()}

                {/* 7. DIVIDENDS & CORPORATE EVENTS (FEATURE C) */}
                {activeTab === 'Cổ tức & Sự kiện' && (
                  <div className="space-y-6">
                    {/* Header metrics */}
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                      <div className="bg-slate-50 border border-slate-200/80 rounded-xl p-3.5 flex items-center gap-3">
                        <div className="w-9 h-9 rounded-lg bg-emerald-50 text-emerald-600 flex items-center justify-center shrink-0 border border-emerald-200">
                          <Coins className="w-5 h-5" />
                        </div>
                        <div>
                          <span className="text-[10px] text-gray-500 font-bold block">Cổ tức tiền mặt gần nhất</span>
                          <span className="text-base font-semibold text-gray-900 font-mono">
                            {data?.dividends?.[0]?.cash_dividend
                              ? `${Number(data.dividends[0].cash_dividend).toLocaleString('vi-VN')} đ/CP`
                              : 'Chưa có dữ liệu'}
                          </span>
                        </div>
                      </div>

                      <div className="bg-slate-50 border border-slate-200/80 rounded-xl p-3.5 flex items-center gap-3">
                        <div className="w-9 h-9 rounded-lg bg-blue-50 text-blue-600 flex items-center justify-center shrink-0 border border-blue-200">
                          <Percent className="w-5 h-5" />
                        </div>
                        <div>
                          <span className="text-[10px] text-gray-500 font-bold block">Cổ tức cổ phiếu gần nhất</span>
                          <span className="text-base font-semibold text-gray-900 font-mono">
                            {data?.dividends?.[0]?.stock_dividend ? `${data.dividends[0].stock_dividend}%` : '0%'}
                          </span>
                        </div>
                      </div>

                      <div className="bg-slate-50 border border-slate-200/80 rounded-xl p-3.5 flex items-center gap-3">
                        <div className="w-9 h-9 rounded-lg bg-amber-50 text-amber-600 flex items-center justify-center shrink-0 border border-amber-200">
                          <Calendar className="w-5 h-5" />
                        </div>
                        <div>
                          <span className="text-[10px] text-gray-500 font-bold block">Tổng số sự kiện ghi nhận</span>
                          <span className="text-base font-semibold text-gray-900 font-mono">
                            {data?.corporateEvents?.length || 0} sự kiện
                          </span>
                        </div>
                      </div>
                    </div>

                    {/* Dividend History Chart & Table */}
                    <div className="border border-gray-200 rounded-xl p-4 bg-white">
                      <div className="flex items-center justify-between mb-3 pb-2 border-b border-gray-100">
                        <div className="flex items-center gap-2">
                          <Coins className="w-4 h-4 text-emerald-600" />
                          <h3 className="font-bold text-sm text-gray-900">Lịch Sử Chi Trả Cổ Tức Qua Các Năm</h3>
                        </div>
                      </div>

                      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
                        {/* Chart */}
                        <div className="lg:col-span-5 h-48">
                          {data?.dividends && data.dividends.length > 0 ? (
                            <ResponsiveContainer width="100%" height="100%">
                              <BarChart data={[...data.dividends].reverse()} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                                <XAxis dataKey="year" axisLine={false} tickLine={false} tick={{ fontSize: 11, fill: '#64748b' }} />
                                <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 11, fill: '#64748b' }} />
                                <Tooltip
                                  contentStyle={{ fontSize: '11px', borderRadius: '8px' }}
                                  formatter={(val: any, name: any) => [
                                    name === 'cash_dividend' ? `${Number(val).toLocaleString('vi-VN')} đ/CP` : `${val}%`,
                                    name === 'cash_dividend' ? 'Tiền mặt' : 'Cổ phiếu'
                                  ]}
                                />
                                <Bar dataKey="cash_dividend" name="cash_dividend" fill="#10b981" radius={[4, 4, 0, 0]} />
                              </BarChart>
                            </ResponsiveContainer>
                          ) : (
                            <div className="h-full flex items-center justify-center text-xs text-gray-400">Không có dữ liệu cổ tức</div>
                          )}
                        </div>

                        {/* Table */}
                        <div className="lg:col-span-7 overflow-x-auto">
                          <table className="w-full text-xs">
                            <thead>
                              <tr className="bg-gray-50 text-gray-500 font-bold uppercase text-[10px]">
                                <th className="py-2 px-3 text-left">Năm</th>
                                <th className="py-2 px-3 text-right">Tiền mặt (đ/CP)</th>
                                <th className="py-2 px-3 text-right">Cổ tức CP (%)</th>
                                <th className="py-2 px-3 text-right">Vốn CSH (Tỷ)</th>
                                <th className="py-2 px-3 text-right">Tổng tài sản (Tỷ)</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-gray-100">
                              {data?.dividends && data.dividends.length > 0 ? (
                                data.dividends.map((d: any) => (
                                  <tr key={d.year} className="hover:bg-slate-50 transition-colors">
                                    <td className="py-2 px-3 font-bold text-gray-900 font-mono">{d.year}</td>
                                    <td className="py-2 px-3 text-right font-mono font-bold text-emerald-700">
                                      {d.cash_dividend ? `${Number(d.cash_dividend).toLocaleString('vi-VN')} đ` : '—'}
                                    </td>
                                    <td className="py-2 px-3 text-right font-mono text-blue-700 font-bold">
                                      {d.stock_dividend ? `${d.stock_dividend}%` : '—'}
                                    </td>
                                    <td className="py-2 px-3 text-right font-mono text-gray-600">
                                      {d.equity ? (d.equity / 1e9).toLocaleString('vi-VN', { maximumFractionDigits: 0 }) : '—'}
                                    </td>
                                    <td className="py-2 px-3 text-right font-mono text-gray-600">
                                      {d.total_assets ? (d.total_assets / 1e9).toLocaleString('vi-VN', { maximumFractionDigits: 0 }) : '—'}
                                    </td>
                                  </tr>
                                ))
                              ) : (
                                <tr>
                                  <td colSpan={5} className="py-4 text-center text-gray-400 text-xs">Không có lịch sử cổ tức</td>
                                </tr>
                              )}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    </div>

                    {/* Corporate Events Timeline */}
                    <div className="border border-gray-200 rounded-xl p-4 bg-white">
                      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-3 pb-2 border-b border-gray-100">
                        <div className="flex items-center gap-2">
                          <Calendar className="w-4 h-4 text-blue-600" />
                          <h3 className="font-bold text-sm text-gray-900">Sự Kiện Quyền & Doanh Nghiệp ({selectedTicker})</h3>
                        </div>

                        {/* Filter pills */}
                        <div className="flex flex-wrap items-center gap-1.5 text-xs">
                          {['ALL', 'Trả cổ tức', 'Cổ phiếu thưởng', 'GD bổ sung', 'ĐHCĐ'].map((f) => (
                            <button
                              key={f}
                              onClick={() => setEventFilter(f)}
                              className={`px-2.5 py-1 rounded-md text-[11px] font-semibold transition-colors ${eventFilter === f
                                ? 'bg-blue-600 text-white shadow-sm'
                                : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                                }`}
                            >
                              {f === 'ALL' ? 'Tất cả sự kiện' : f}
                            </button>
                          ))}
                        </div>
                      </div>

                      <div className="space-y-2 max-h-96 overflow-y-auto pr-1">
                        {(() => {
                          const evList = (data?.corporateEvents || []).filter((ev: any) => {
                            if (eventFilter === 'ALL') return true;
                            return (ev.event_type || '').toLowerCase().includes(eventFilter.toLowerCase());
                          });

                          if (evList.length === 0) {
                            return <div className="text-center py-8 text-xs text-gray-400">Không tìm thấy sự kiện phù hợp</div>;
                          }

                          return evList.map((ev: any, idx: number) => {
                            const isDividend = (ev.event_type || '').includes('cổ tức') || (ev.event_type || '').includes('thưởng');
                            return (
                              <div
                                key={idx}
                                className="flex items-start justify-between p-3 rounded-xl border border-gray-100 hover:border-blue-200 hover:bg-blue-50/30 transition-colors text-xs"
                              >
                                <div className="space-y-1 pr-3">
                                  <div className="flex items-center gap-2">
                                    <span className="font-mono text-[11px] font-bold text-gray-500 bg-gray-100 px-2 py-0.5 rounded">
                                      {ev.event_date}
                                    </span>
                                    <span
                                      className={`text-[10px] font-semibold px-2 py-0.5 rounded border ${isDividend
                                        ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                                        : 'bg-blue-50 text-blue-700 border-blue-200'
                                        }`}
                                    >
                                      {ev.event_type}
                                    </span>
                                  </div>
                                  <p className="font-semibold text-gray-800 text-sm leading-snug">{ev.event_desc}</p>
                                </div>

                                {(ev.dividend > 0 || ev.ratio > 0) && (
                                  <div className="text-right shrink-0">
                                    {ev.dividend > 0 && (
                                      <span className="font-mono font-bold text-emerald-700 block text-xs">
                                        {Number(ev.dividend).toLocaleString('vi-VN')} đ
                                      </span>
                                    )}
                                    {ev.ratio > 0 && (
                                      <span className="font-mono text-blue-600 block text-[11px]">
                                        Tỷ lệ: {ev.ratio}%
                                      </span>
                                    )}
                                  </div>
                                )}
                              </div>
                            );
                          });
                        })()}
                      </div>
                    </div>
                  </div>
                )}
              </div>

            </div>
          </div>

          {/* DETAILED FINANCIAL STATEMENTS TABLE (For the 3 financial reports) */}
          {activeTab === 'Báo cáo tài chính' && (
            <div className="mt-8 pt-6 border-t border-gray-200">

              {/* TABLE CONTROLS BAR */}
              <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-4">
                <div>
                  <h3 className="text-lg font-bold text-gray-900 flex items-center gap-2">
                    <FileSpreadsheet className="w-5 h-5 text-blue-600" />
                    Bảng Báo Cáo {bctcSubTab} Chi Tiết
                    {bctcSubTab === 'Lưu chuyển tiền tệ' && (activeYearReports?.cashFlowType || data?.financials?.reports?.cashFlowType) && (
                      <span className="text-xs bg-slate-100 text-slate-600 px-2 py-0.5 rounded font-normal">
                        ({(activeYearReports?.cashFlowType || data.financials.reports.cashFlowType) === 'CashFlowIndirect' ? 'Phương pháp gián tiếp' : 'Phương pháp trực tiếp'})
                      </span>
                    )}
                  </h3>
                  <p className="text-xs text-gray-500 mt-0.5">
                    Hiển thị các chỉ tiêu tài chính năm {selectedYear && selectedYear !== 'Tất cả' ? selectedYear : (data?.financials?.reportYear || 'mới nhất')} theo chuẩn mực kế toán VAS
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-3">
                  {/* SEARCH FILTER */}
                  <div className="relative">
                    <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
                    <input
                      type="text"
                      placeholder="Tìm chỉ tiêu..."
                      value={tableSearch}
                      onChange={(e) => setTableSearch(e.target.value)}
                      className="pl-8 pr-3 py-1.5 bg-gray-50 border border-gray-300 rounded-lg text-xs focus:ring-2 focus:ring-blue-500 outline-none w-44"
                    />
                  </div>

                  {/* UNIT TOGGLE */}
                  <div className="flex bg-gray-100 p-0.5 rounded-lg border border-gray-200 text-xs font-semibold">
                    <button
                      onClick={() => setUnitMode('ty')}
                      className={`px-2.5 py-1 rounded-md transition-colors ${unitMode === 'ty' ? 'bg-white text-blue-700 shadow-sm' : 'text-gray-600 hover:text-gray-900'}`}
                    >
                      Tỷ VNĐ
                    </button>
                    <button
                      onClick={() => setUnitMode('trieu')}
                      className={`px-2.5 py-1 rounded-md transition-colors ${unitMode === 'trieu' ? 'bg-white text-blue-700 shadow-sm' : 'text-gray-600 hover:text-gray-900'}`}
                    >
                      Triệu VNĐ
                    </button>
                  </div>

                  {/* EXPORT BUTTON */}
                  <button
                    onClick={() => exportToCSV(bctcSubTab, filteredReportData)}
                    className="flex items-center gap-1.5 bg-white border border-gray-300 hover:bg-gray-50 text-gray-700 px-3 py-1.5 rounded-lg text-xs font-semibold shadow-sm transition-colors cursor-pointer"
                  >
                    <Download className="w-3.5 h-3.5 text-gray-500" />
                    Xuất CSV
                  </button>
                </div>
              </div>

              {/* TABLE DATA CONTAINER */}
              <div className="border border-gray-200 rounded-xl overflow-hidden shadow-sm bg-white">
                <div className="overflow-x-auto max-h-[500px] overflow-y-auto">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead className="bg-gray-50 text-gray-600 border-b border-gray-200 sticky top-0 z-20">
                      <tr>
                        <th className="py-3 px-4 font-semibold w-[360px] min-w-[280px]">Chỉ tiêu</th>
                        <th className={`py-3 px-4 text-right font-semibold w-32 ${selectedQuarter === '1' ? 'bg-blue-50 text-blue-700' : ''}`}>Quý 1</th>
                        <th className={`py-3 px-4 text-right font-semibold w-32 ${selectedQuarter === '2' ? 'bg-blue-50 text-blue-700' : ''}`}>Quý 2</th>
                        <th className={`py-3 px-4 text-right font-semibold w-32 ${selectedQuarter === '3' ? 'bg-blue-50 text-blue-700' : ''}`}>Quý 3</th>
                        <th className={`py-3 px-4 text-right font-semibold w-32 ${selectedQuarter === '4' ? 'bg-blue-50 text-blue-700' : ''}`}>Quý 4</th>
                        <th className="py-3 px-4 text-right font-semibold w-36 bg-gray-100/80 text-gray-900">
                          {bctcSubTab === 'Cân đối kế toán' ? 'Cuối kỳ' : 'Cả năm'}
                        </th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {filteredReportData.length > 0 ? (
                        filteredReportData.map((row: any) => {
                          const isHeader = row.level === 1;
                          const isSubHeader = row.level === 2;
                          const isLeaf = row.level >= 3;

                          let indentClass = "pl-4";
                          if (row.level === 2) indentClass = "pl-8";
                          if (row.level === 3) indentClass = "pl-12";
                          if (row.level >= 4) indentClass = "pl-16";

                          let rowClass = "hover:bg-blue-50/40 transition-colors";
                          if (isHeader) rowClass = "bg-slate-100/90 font-bold text-blue-600";
                          else if (isSubHeader) rowClass = "bg-slate-50/50 font-semibold text-gray-800";
                          else rowClass = "text-gray-700 hover:bg-slate-50";

                          return (
                            <tr key={row.id} className={rowClass}>
                              <td className={`py-2 px-4 ${indentClass} flex items-center gap-1.5`}>
                                {isHeader && <span className="w-1.5 h-1.5 rounded-full bg-blue-600 inline-block shrink-0"></span>}
                                {isLeaf && <span className="w-1 h-1 rounded-full bg-gray-300 inline-block shrink-0 mr-1"></span>}
                                <span className={isHeader ? "uppercase text-[11px] tracking-wide" : ""}>
                                  {String(row.name || '').replace(/^[-–•\s]+/, '')}
                                </span>
                              </td>
                              <td className={`py-2 px-4 text-right font-mono ${selectedQuarter === '1' ? 'bg-blue-50/60 font-semibold' : ''}`}>
                                {formatValue(row.q1)}
                              </td>
                              <td className={`py-2 px-4 text-right font-mono ${selectedQuarter === '2' ? 'bg-blue-50/60 font-semibold' : ''}`}>
                                {formatValue(row.q2)}
                              </td>
                              <td className={`py-2 px-4 text-right font-mono ${selectedQuarter === '3' ? 'bg-blue-50/60 font-semibold' : ''}`}>
                                {formatValue(row.q3)}
                              </td>
                              <td className={`py-2 px-4 text-right font-mono ${selectedQuarter === '4' ? 'bg-blue-50/60 font-semibold' : ''}`}>
                                {formatValue(row.q4)}
                              </td>
                              <td className="py-2 px-4 text-right font-mono font-bold bg-slate-50/50 text-blue-600">
                                {formatValue(row.annual)}
                              </td>
                            </tr>
                          );
                        })
                      ) : (
                        <tr>
                          <td colSpan={6} className="py-8 text-center text-gray-400">
                            Không tìm thấy chỉ tiêu phù hợp
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
                <div className="bg-gray-50 px-4 py-2 border-t border-gray-200 text-xs text-gray-500 flex justify-between items-center">
                  <span>Tổng số chỉ tiêu: <strong className="text-gray-700">{filteredReportData.length}</strong></span>
                  <span>Đơn vị tính: <strong className="text-gray-700">{unitMode === 'ty' ? 'Tỷ VNĐ' : 'Triệu VNĐ'}</strong></span>
                </div>
              </div>
            </div>
          )}

        </section>

      </main>

      {/* FULL-TEXT ARTICLE READER MODAL */}
      {selectedArticle && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6 bg-slate-900/75 backdrop-blur-sm animate-fade-in"
          onClick={() => setSelectedArticle(null)}
        >
          <div
            className="bg-white rounded-2xl shadow-xl max-w-3xl w-full max-h-[90vh] flex flex-col overflow-hidden relative"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Modal Header */}
            <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between bg-slate-50/90">
              <div className="flex items-center gap-2">
                <span className="text-xs font-bold px-2.5 py-1 rounded bg-blue-100 text-blue-700">
                  {selectedArticle.category}
                </span>
                {selectedArticle.is_ticker_news && (
                  <span className="text-xs font-bold px-2.5 py-1 rounded bg-emerald-100 text-emerald-700">
                    {selectedTicker}
                  </span>
                )}
                <span className="text-xs text-gray-500 font-medium ml-1">
                  {selectedArticle.published_at}
                </span>
              </div>
              <button
                onClick={() => setSelectedArticle(null)}
                className="w-8 h-8 rounded-full bg-gray-200/80 hover:bg-gray-300 flex items-center justify-center text-gray-600 transition-colors cursor-pointer"
                title="Đóng (Esc)"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Modal Content */}
            {(() => {
              const { sapo, paragraphs } = getArticleFormattedContent(
                selectedArticle.title,
                selectedArticle.summary,
                selectedArticle.full_text
              );

              return (
                <div className="px-6 sm:px-8 py-6 overflow-y-auto space-y-6 flex-1">
                  {selectedArticle.title && (
                    <h1 className="text-xl sm:text-2xl font-bold text-gray-900 leading-snug">
                      {cleanNewsCopy(selectedArticle.title)}
                    </h1>
                  )}

                  {/* Sapo / Đoạn dẫn dắt nổi bật */}
                  {sapo && paragraphs.length > 0 && (
                    <div className="p-4 bg-gray-50 border-l-[3px] border-blue-600 rounded-r-lg text-sm sm:text-base text-gray-700 font-medium leading-relaxed">
                      {sapo}
                    </div>
                  )}

                  {selectedArticle.image_url && (
                    <div className="rounded-xl overflow-hidden max-h-80 bg-gray-100 shadow-sm">
                      <img
                        src={selectedArticle.image_url}
                        alt={selectedArticle.title || 'Ảnh bài viết'}
                        onError={(e: any) => { e.target.style.display = 'none'; }}
                        className="w-full h-full object-cover"
                      />
                    </div>
                  )}

                  {/* Thân bài / Toàn văn chia đoạn đẹp mắt */}
                  <div className="text-gray-800 text-sm sm:text-base leading-relaxed space-y-4 font-normal">
                    {paragraphs.length > 0 ? (
                      paragraphs.map((para: string, idx: number) => (
                        <p key={idx} className="leading-relaxed text-justify text-gray-800">
                          {para}
                        </p>
                      ))
                    ) : sapo ? (
                      <p className="leading-relaxed text-justify text-gray-800 font-normal">
                        {sapo}
                      </p>
                    ) : (
                      <p className="text-gray-500 text-sm">
                        Nội dung chi tiết đang được cập nhật.
                      </p>
                    )}

                    {/* Gợi ý mở bài gốc từ nguồn báo chí */}
                    {selectedArticle.url && (
                      <div className="mt-4 p-3 bg-slate-50 border border-slate-200/80 rounded-xl text-xs text-gray-500 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                        <span>Thông tin tổng hợp từ các cơ quan báo chí tài chính.</span>
                        <a
                          href={selectedArticle.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="font-bold text-blue-600 hover:text-blue-800 hover:underline inline-flex items-center gap-1"
                        >
                          <span>Xem bài viết & phóng sự ảnh gốc</span>
                          <ExternalLink className="w-3.5 h-3.5" />
                        </a>
                      </div>
                    )}
                  </div>
                </div>
              );
            })()}

            {/* Modal Footer */}
            <div className="px-6 py-3.5 border-t border-gray-100 bg-gray-50 flex items-center justify-between text-xs text-gray-500">
              <span>Chuyên mục: <strong>{selectedArticle.category || 'Tin thị trường'}</strong></span>
              {selectedArticle.url && (
                <a
                  href={selectedArticle.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 font-semibold text-blue-600 hover:text-blue-800 hover:underline"
                >
                  <span>Mở bài viết gốc</span>
                  <ExternalLink className="w-3.5 h-3.5" />
                </a>
              )}
            </div>
          </div>
        </div>
      )}

      {/* COMPANY PROFILE MODAL (FEATURE D) */}
      {isProfileModalOpen && data?.metadata?.profile && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6 bg-black/60 backdrop-blur-sm animate-fade-in"
          onClick={() => setIsProfileModalOpen(false)}
        >
          <div
            className="bg-white rounded-2xl shadow-xl max-w-3xl w-full max-h-[90vh] flex flex-col overflow-hidden relative"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Modal Header */}
            <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between bg-slate-50/90">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-lg bg-blue-600 text-white flex items-center justify-center font-bold text-sm">
                  {selectedTicker}
                </div>
                <div>
                  <h3 className="font-bold text-gray-900 text-base">{data.metadata.companyName || selectedTicker}</h3>
                  <span className="text-xs text-gray-500">{data.metadata.profile.internationalName || data.metadata.industry}</span>
                </div>
              </div>
              <button
                onClick={() => setIsProfileModalOpen(false)}
                className="w-8 h-8 rounded-full bg-gray-200/80 hover:bg-gray-300 flex items-center justify-center text-gray-600 transition-colors cursor-pointer"
                title="Đóng (Esc)"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Modal Body */}
            <div className="px-6 sm:px-8 py-6 overflow-y-auto space-y-6 flex-1 text-sm text-gray-700 leading-relaxed">
              {/* Overview */}
              {data.metadata.profile.overview && (
                <div>
                  <h4 className="font-bold text-xs text-blue-700 mb-2 flex items-center gap-1.5">
                    <Info className="w-4 h-4" />
                    <span>Tổng quan Doanh nghiệp</span>
                  </h4>
                  <div
                    className="bg-slate-50 border border-slate-200/80 rounded-xl p-4 text-xs sm:text-sm text-gray-800 leading-relaxed [&_ul]:list-disc [&_ul]:pl-5 [&_ul]:space-y-1.5 [&_li]:text-gray-700 marker:text-blue-500"
                    dangerouslySetInnerHTML={{ __html: cleanHtmlContent(data.metadata.profile.overview) }}
                  />
                </div>
              )}

              {/* Business Areas */}
              {data.metadata.profile.businessAreas && (
                <div>
                  <h4 className="font-bold text-xs text-emerald-700 mb-2 flex items-center gap-1.5">
                    <Briefcase className="w-4 h-4" />
                    <span>Lĩnh vực Kinh doanh & Ngành nghề</span>
                  </h4>
                  <div
                    className="bg-emerald-50/30 border border-emerald-100 rounded-xl p-4 text-xs sm:text-sm text-gray-800 leading-relaxed [&_ul]:list-disc [&_ul]:pl-5 [&_ul]:space-y-1.5 [&_li]:text-gray-700 marker:text-emerald-500"
                    dangerouslySetInnerHTML={{ __html: cleanHtmlContent(data.metadata.profile.businessAreas) }}
                  />
                </div>
              )}

              {/* History */}
              {data.metadata.profile.history && (
                <div>
                  <h4 className="font-bold text-xs text-purple-700 mb-2 flex items-center gap-1.5">
                    <Calendar className="w-4 h-4" />
                    <span>Lịch sử Hình thành & Phát triển</span>
                  </h4>
                  <div
                    className="bg-purple-50/30 border border-purple-100 rounded-xl p-4 text-xs sm:text-sm text-gray-700 leading-relaxed max-h-96 overflow-y-auto [&_ul]:list-disc [&_ul]:pl-5 [&_ul]:space-y-2 [&_li]:text-gray-700 marker:text-purple-500"
                    dangerouslySetInnerHTML={{ __html: cleanHtmlContent(data.metadata.profile.history) }}
                  />
                </div>
              )}

              {/* Additional Details Grid */}
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 pt-2 text-xs">
                {data.metadata.profile.headQuarters && (
                  <div className="col-span-2 sm:col-span-3 bg-gray-50 p-2.5 rounded-lg border border-gray-100">
                    <span className="text-gray-400 block text-[10px] uppercase font-bold">Trụ sở chính:</span>
                    <span className="font-medium text-gray-800">{data.metadata.profile.headQuarters}</span>
                  </div>
                )}
                {data.metadata.profile.phone && (
                  <div className="bg-gray-50 p-2.5 rounded-lg border border-gray-100">
                    <span className="text-gray-400 block text-[10px] uppercase font-bold">Điện thoại:</span>
                    <span className="font-mono text-gray-800">{data.metadata.profile.phone}</span>
                  </div>
                )}
                {data.metadata.profile.email && (
                  <div className="bg-gray-50 p-2.5 rounded-lg border border-gray-100">
                    <span className="text-gray-400 block text-[10px] uppercase font-bold">Email:</span>
                    <span className="font-mono text-gray-800">{data.metadata.profile.email}</span>
                  </div>
                )}
                {data.metadata.profile.employees && (
                  <div className="bg-gray-50 p-2.5 rounded-lg border border-gray-100">
                    <span className="text-gray-400 block text-[10px] uppercase font-bold">Nhân sự:</span>
                    <span className="font-bold text-gray-800">{Number(data.metadata.profile.employees).toLocaleString('vi-VN')} người</span>
                  </div>
                )}
              </div>
            </div>

            {/* Modal Footer */}
            <div className="px-6 py-3 border-t border-gray-100 bg-gray-50 flex items-center justify-between text-xs text-gray-500">
              <span>Thông tin hồ sơ công ty niêm yết</span>
              <button
                onClick={() => setIsProfileModalOpen(false)}
                className="px-4 py-1.5 bg-gray-200 hover:bg-gray-300 text-gray-700 font-semibold rounded-lg transition-colors"
              >
                Đóng
              </button>
            </div>
          </div>
        </div>
      )}

      <footer className="max-w-7xl mx-auto px-4 mt-10 pt-5 border-t border-gray-200 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-gray-400">
        <span>Stock Discovery · Dữ liệu giao dịch &amp; báo cáo tài chính doanh nghiệp Việt Nam</span>
        <span>Thông tin chỉ mang tính chất tham khảo</span>
      </footer>
    </div>
  );
}
