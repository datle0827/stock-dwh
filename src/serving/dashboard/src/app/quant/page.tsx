"use client";

import React, { useState, useEffect, useMemo, useRef, useCallback, useTransition } from 'react';
import Link from 'next/link';
import QuantNavDropdown, { QuantTabId } from '../../components/QuantNavDropdown';
import TimelineBrush from '../../components/TimelineBrush';
import {
  TrendingUp,
  TrendingDown,
  BarChart2,
  Newspaper,
  SlidersHorizontal,
  Activity,
  Globe,
  Layers,
  Code2,
  Play,
  RotateCcw,
  CheckCircle2,
  AlertTriangle,
  ArrowUpRight,
  ArrowDownRight,
  Calendar,
  Clock,
  Filter,
  Search,
  ExternalLink,
  ChevronRight,
  ShieldCheck,
  Zap,
  Info,
  DollarSign,
  ArrowRight,
  ArrowLeft,
  Eye,
  Check,
  ChevronDown,
  Scale,
  Sparkles,
  Percent,
  GitCompare,
  X,
  Sliders,
  Settings2,
  Flame,
  Target,
  RefreshCw
} from 'lucide-react';
import {
  ResponsiveContainer,
  ComposedChart,
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
  ReferenceLine,
  ReferenceArea,
  Cell,
  Brush
} from 'recharts';

// ── TYPES ───────────────────────────────────────────────────────────────────

interface StrategyMeta {
  id: string;
  name: string;
  shortName: string;
  category: string;
  simpleExplanation: string;
  guideText: string;
  ind1Label: string;
  ind2Label: string;
}

interface MacroAssetMeta {
  symbol: string;
  name: string;
  unit: string;
  description: string;
  suggested_tickers: string[];
}

interface EconomicCycleMeta {
  id: string;
  name: string;
  start: number;
  end: number;
  description: string;
}

interface TickerMeta {
  ticker: string;
  name: string;
  exchange: string;
  industry: string;
  is_vn30: boolean;
}

const STRATEGIES_LIST: StrategyMeta[] = [
  {
    id: "ma_cross",
    name: "MA Crossover (Đường trung bình ngắn & dài cắt nhau)",
    shortName: "MA Crossover",
    category: "Xu hướng",
    simpleExplanation: "Mua khi đường MA ngắn hạn vượt lên trên đường MA dài hạn (Golden Cross). Bán khi MA ngắn cắt xuống dưới MA dài.",
    guideText: "Đường xanh lá (MA ngắn) cắt lên trên đường vàng cam (MA dài) báo hiệu mua; cắt xuống dưới là tín hiệu bán.",
    ind1Label: "Đường MA Nhanh",
    ind2Label: "Đường MA Chậm"
  },
  {
    id: "rsi_pullback",
    name: "RSI Đảo Chiều (Bắt đáy quá bán / Chốt lời quá mua)",
    shortName: "RSI Đảo chiều",
    category: "Đảo chiều",
    simpleExplanation: "Báo MUA khi cổ phiếu giảm quá đà vào vùng quá bán rồi bật tăng trở lại. Báo BÁN khi giá tăng nóng chạm vùng quá mua.",
    guideText: "Khi RSI xuống dưới ngưỡng quá bán rồi bật hồi sẽ phát tín hiệu mua; vượt ngưỡng quá mua sẽ phát tín hiệu bán.",
    ind1Label: "Chỉ số RSI",
    ind2Label: "Ngưỡng Quá Bán / Quá Mua"
  },
  {
    id: "bollinger_bands",
    name: "Bollinger Bands (Bật nảy từ dải biên độ dưới)",
    shortName: "Bollinger Bands",
    category: "Biên độ",
    simpleExplanation: "Dải biên độ bao quanh đường giá. Mua khi giá đâm thủng dải dưới rồi nảy ngược lên lại. Bán khi giá chạm dải trên.",
    guideText: "Khi giá chạm dải dưới và nảy lên cho tín hiệu mua phục hồi; chạm dải trên cho tín hiệu bán.",
    ind1Label: "Dải Trên (Kháng cự)",
    ind2Label: "Dải Dưới (Hỗ trợ)"
  },
  {
    id: "mfi_nonlinear",
    name: "MFI Dòng Tiền × Nén Biến Động (Volume-Weighted Squeeze)",
    shortName: "MFI × Nén biến động",
    category: "Dòng tiền MFI",
    simpleExplanation: "Đo sức mạnh dòng tiền có trọng số khối lượng (MFI) kết hợp độ lệch chuẩn Z-Score để bắt nhịp đảo chiều tăng có lực cầu thực sự hấp thụ.",
    guideText: "MFI kết hợp giá và khối lượng để nhận diện lực cầu bắt đáy khi biên độ nén bật trở lại.",
    ind1Label: "SMA(20) Trung Tâm",
    ind2Label: "Biên Hỗ Trợ (-1.5σ)"
  },
  {
    id: "vwap_keltner_breakout",
    name: "VWAP × Keltner Breakout (Giá Trọng Số Khối Lượng)",
    shortName: "VWAP × Keltner",
    category: "Thích nghi",
    simpleExplanation: "Mua khi giá hồi về vùng hỗ trợ Rolling VWAP (giá vốn dòng tiền) rồi bật tăng kèm đột biến khối lượng; chốt lời ở kênh trên ATR hoặc Trailing Stop.",
    guideText: "Rolling VWAP thể hiện giá vốn bình quân theo khối lượng; kênh trên ATR đóng vai trò vùng chốt lời.",
    ind1Label: "Kênh Chốt Lời VWAP+ATR",
    ind2Label: "Rolling VWAP"
  }
];

interface ParamField {
  id: string;
  label: string;
  min: number;
  max: number;
  step: number;
  tooltip: string;
  unit: string;
}

const DEFAULT_STRATEGY_PARAMS: Record<string, Record<string, number>> = {
  ma_cross: { fast_period: 5, slow_period: 20, stop_loss: 7.0, take_profit: 20.0 },
  rsi_pullback: { period: 14, oversold: 30, overbought: 70, stop_loss: 7.0, take_profit: 20.0 },
  bollinger_bands: { period: 20, std_dev: 2.0, stop_loss: 7.0, take_profit: 20.0 },
  mfi_nonlinear: { period: 14, oversold: 32, overbought: 78, vol_mult: 1.1, stop_loss: 7.0, take_profit: 20.0 },
  vwap_keltner_breakout: { period: 20, atr_mult: 0.8, vol_mult: 1.25, trailing_stop: 7.0, stop_loss: 7.0, take_profit: 20.0 }
};

const SCREENER_PARAM_LABEL: Record<string, string> = {
  ma_cross: 'MA(5/20)',
  rsi_pullback: 'RSI(14, 30/70)',
  bollinger_bands: 'BB(20, 2.0σ)',
  mfi_nonlinear: 'MFI(14, 32/78, Vol≥1.1x)',
  vwap_keltner_breakout: 'VWAP(20, 0.8ATR, Vol≥1.25x)'
};

const STRATEGY_PARAM_FIELDS: Record<string, ParamField[]> = {
  ma_cross: [
    { id: 'fast_period', label: 'MA Nhanh (phiên)', min: 2, max: 50, step: 1, tooltip: 'Số phiên tính trung bình ngắn hạn (thường dùng MA 5 hoặc MA 10)', unit: 'phiên' },
    { id: 'slow_period', label: 'MA Chậm (phiên)', min: 5, max: 200, step: 1, tooltip: 'Số phiên tính trung bình dài hạn (thường dùng MA 20, 50 hoặc 100)', unit: 'phiên' },
    { id: 'stop_loss', label: 'Cắt lỗ (%)', min: 1, max: 20, step: 0.5, tooltip: 'Mức sụt giảm tối đa từ giá mua trước khi tự động bán cắt lỗ (mặc định chung 7%)', unit: '%' },
    { id: 'take_profit', label: 'Chốt lời (%)', min: 2, max: 50, step: 1, tooltip: 'Biên độ lãi kỳ vọng để chốt lời bảo vệ thành quả (mặc định chung 20%)', unit: '%' }
  ],
  rsi_pullback: [
    { id: 'period', label: 'Chu kỳ RSI (phiên)', min: 5, max: 30, step: 1, tooltip: 'Số phiên tính toán chỉ báo RSI (mặc định 14)', unit: 'phiên' },
    { id: 'oversold', label: 'Vùng Quá Bán', min: 15, max: 40, step: 1, tooltip: 'Khi RSI giảm dưới ngưỡng này rồi bật lên sẽ kích hoạt MUA', unit: 'điểm' },
    { id: 'overbought', label: 'Vùng Quá Mua', min: 60, max: 85, step: 1, tooltip: 'Khi RSI chạm hoặc vượt ngưỡng này sẽ kích hoạt BÁN', unit: 'điểm' },
    { id: 'stop_loss', label: 'Cắt lỗ (%)', min: 1, max: 20, step: 0.5, tooltip: 'Ngưỡng cắt lỗ chuẩn hóa chung giữa các chỉ báo (7%)', unit: '%' },
    { id: 'take_profit', label: 'Chốt lời (%)', min: 2, max: 50, step: 1, tooltip: 'Biên độ lãi kỳ vọng chuẩn hóa chung giữa các chỉ báo (20%)', unit: '%' }
  ],
  bollinger_bands: [
    { id: 'period', label: 'Chu kỳ BB (phiên)', min: 10, max: 50, step: 1, tooltip: 'Chu kỳ tính đường SMA trung tâm của dải Bollinger', unit: 'phiên' },
    { id: 'std_dev', label: 'Độ lệch chuẩn (σ)', min: 1.0, max: 3.0, step: 0.1, tooltip: 'Độ rộng của dải trên và dưới (2.0 bao quát 95% biến động giá)', unit: 'σ' },
    { id: 'stop_loss', label: 'Cắt lỗ (%)', min: 1, max: 20, step: 0.5, tooltip: 'Ngưỡng cắt lỗ chuẩn hóa chung giữa các chỉ báo (7%)', unit: '%' },
    { id: 'take_profit', label: 'Chốt lời (%)', min: 2, max: 50, step: 1, tooltip: 'Biên độ lãi kỳ vọng chuẩn hóa chung giữa các chỉ báo (20%)', unit: '%' }
  ],
  mfi_nonlinear: [
    { id: 'period', label: 'Chu kỳ MFI (phiên)', min: 7, max: 28, step: 1, tooltip: 'Chu kỳ tính dòng tiền có trọng số khối lượng MFI', unit: 'phiên' },
    { id: 'oversold', label: 'MFI Quá Bán', min: 15, max: 45, step: 1, tooltip: 'Ngưỡng dòng tiền cạn lực bán', unit: 'điểm' },
    { id: 'overbought', label: 'MFI Quá Mua', min: 65, max: 90, step: 1, tooltip: 'Ngưỡng chốt lời khi dòng tiền hưng phấn', unit: 'điểm' },
    { id: 'vol_mult', label: 'Xác nhận Vol', min: 0.7, max: 2.5, step: 0.05, tooltip: 'Lực cầu tối thiểu so với trung bình 20 phiên', unit: 'x' },
    { id: 'stop_loss', label: 'Cắt lỗ (%)', min: 1, max: 20, step: 0.5, tooltip: 'Ngưỡng cắt lỗ chuẩn hóa chung giữa các chỉ báo (7%)', unit: '%' },
    { id: 'take_profit', label: 'Chốt lời (%)', min: 2, max: 50, step: 1, tooltip: 'Biên độ lãi kỳ vọng chuẩn hóa chung giữa các chỉ báo (20%)', unit: '%' }
  ],
  vwap_keltner_breakout: [
    { id: 'period', label: 'Chu kỳ VWAP/ATR', min: 10, max: 50, step: 1, tooltip: 'Chu kỳ tính giá vốn dòng tiền VWAP và biên độ ATR', unit: 'phiên' },
    { id: 'atr_mult', label: 'Hệ số Kênh ATR', min: 0.2, max: 2.5, step: 0.1, tooltip: 'Độ rộng kênh hỗ trợ/chốt lời theo biến động ATR', unit: 'ATR' },
    { id: 'vol_mult', label: 'Xác nhận Vol', min: 0.8, max: 2.5, step: 0.05, tooltip: 'Khối lượng nến bật tăng phải ≥ N × MA20(Vol)', unit: 'x' },
    { id: 'trailing_stop', label: 'Trailing Stop (%)', min: 3, max: 20, step: 0.5, tooltip: 'Ngưỡng chốt lời trượt phi tuyến theo đỉnh (mặc định 7%)', unit: '%' },
    { id: 'stop_loss', label: 'Cắt lỗ (%)', min: 1, max: 20, step: 0.5, tooltip: 'Ngưỡng cắt lỗ chuẩn hóa chung giữa các chỉ báo (7%)', unit: '%' },
    { id: 'take_profit', label: 'Chốt lời (%)', min: 2, max: 50, step: 1, tooltip: 'Biên độ lãi kỳ vọng chuẩn hóa chung giữa các chỉ báo (20%)', unit: '%' }
  ]
};

const MODEL_HOVER_TIPS: Record<string, string> = {
  ma_cross: 'MA Crossover (Xu hướng): Mua khi MA ngắn cắt lên MA dài (Golden Cross); Bán khi cắt xuống hoặc chạm Cắt lỗ/Chốt lời.',
  rsi_pullback: 'RSI Mean-Reversion (Đảo chiều): Mua khi RSI bật hồi phục từ vùng Quá bán; Bán khi RSI vào vùng Quá mua.',
  bollinger_bands: 'Bollinger Bands (Biên độ σ): Mua khi giá chạm/thủng dải dưới rồi bật lại; Bán khi giá chạm dải trên.',
  mfi_nonlinear: 'MFI × Nén Biến Động Phi Tuyến: Mua khi chỉ số dòng tiền có trọng số khối lượng (MFI) đảo chiều tăng từ vùng quá bán/nén Z-Score kèm xác nhận lực cầu.',
  vwap_keltner_breakout: 'VWAP × Keltner Breakout: Mua khi giá bật tăng từ vùng giá vốn dòng tiền Rolling VWAP kèm khối lượng xác nhận; chốt lời ở kênh trên ATR hoặc Trailing Stop.'
};

// Exact Student-t upper-tail survival function P(T > t) matching scipy.stats.t.sf
function _logGamma(z: number): number {
  const c = [
    76.18009172947146, -86.50532032941677, 24.01409824083091,
    -1.231739572450155, 0.001208650973866179, -0.000005395239384953
  ];
  let x = z;
  let y = z;
  let tmp = x + 5.5;
  tmp -= (x + 0.5) * Math.log(tmp);
  let ser = 1.000000000190015;
  for (let j = 0; j < 6; j++) {
    y += 1;
    ser += c[j] / y;
  }
  return -tmp + Math.log((2.5066282746310005 * ser) / x);
}

function _betacf(a: number, b: number, x: number): number {
  const MAXIT = 200;
  const EPS = 3e-7;
  const FPMIN = 1e-30;
  const qab = a + b;
  const qap = a + 1;
  const qam = a - 1;
  let c = 1;
  let d = 1 - (qab * x) / qap;
  if (Math.abs(d) < FPMIN) d = FPMIN;
  d = 1 / d;
  let h = d;
  for (let m = 1; m <= MAXIT; m++) {
    const m2 = 2 * m;
    let aa = (m * (b - m) * x) / ((qam + m2) * (a + m2));
    d = 1 + aa * d;
    if (Math.abs(d) < FPMIN) d = FPMIN;
    c = 1 + aa / c;
    if (Math.abs(c) < FPMIN) c = FPMIN;
    d = 1 / d;
    h *= d * c;
    aa = (-(a + m) * (qab + m) * x) / ((a + m2) * (qap + m2));
    d = 1 + aa * d;
    if (Math.abs(d) < FPMIN) d = FPMIN;
    c = 1 + aa / c;
    if (Math.abs(c) < FPMIN) c = FPMIN;
    d = 1 / d;
    const del = d * c;
    h *= del;
    if (Math.abs(del - 1) < EPS) break;
  }
  return h;
}

function _betainc(x: number, a: number, b: number): number {
  if (x <= 0) return 0;
  if (x >= 1) return 1;
  const bt = Math.exp(_logGamma(a + b) - _logGamma(a) - _logGamma(b) + a * Math.log(x) + b * Math.log(1 - x));
  if (x < (a + 1) / (a + b + 2)) return (bt * _betacf(a, b, x)) / a;
  return 1 - (bt * _betacf(b, a, 1 - x)) / b;
}

function studentTSf(tStat: number, df: number): number {
  if (!Number.isFinite(tStat) || !Number.isFinite(df) || df <= 0) return 1.0;
  const x = df / (df + tStat * tStat);
  const halfTwoTail = 0.5 * _betainc(x, df / 2, 0.5);
  return tStat >= 0 ? Math.max(0, Math.min(1, halfTwoTail)) : Math.max(0, Math.min(1, 1 - halfTwoTail));
}

function renderConsensusCell(c: any) {
  if (!c) return <span className="text-[10px] text-gray-300">—</span>;
  const b = Number(c.buyCount ?? 0);
  const s = Number(c.sellCount ?? 0);
  const buyList = Array.isArray(c.buyModels) ? c.buyModels : [];
  const sellList = Array.isArray(c.sellModels) ? c.sellModels : [];
  const tipParts: string[] = [];
  if (buyList.length > 0) tipParts.push(`MUA (${b}): ${buyList.join(', ')}`);
  if (sellList.length > 0) tipParts.push(`BÁN (${s}): ${sellList.join(', ')}`);
  const tooltip = tipParts.length > 0 ? tipParts.join(' | ') : 'Chưa có tín hiệu rõ ràng trong 10 phiên gần nhất';

  let badgeCls = 'bg-gray-100 text-gray-500 border-gray-200';
  let subText = '';
  if (b >= 2 && b > s) {
    badgeCls = 'bg-emerald-100 text-emerald-800 border-emerald-300';
    subText = buyList.join(', ');
  } else if (s >= 2 && s > b) {
    badgeCls = 'bg-rose-100 text-rose-800 border-rose-300';
    subText = sellList.join(', ');
  } else if (b > 0 && s > 0) {
    badgeCls = 'bg-amber-50 text-amber-800 border-amber-200';
    subText = `M:${buyList[0] || ''} · B:${sellList[0] || ''}`;
  } else if (b === 1) {
    badgeCls = 'bg-emerald-50 text-emerald-700 border-emerald-200';
    subText = buyList[0] || '';
  } else if (s === 1) {
    badgeCls = 'bg-rose-50 text-rose-700 border-rose-200';
    subText = sellList[0] || '';
  }

  return (
    <div className="cursor-help" title={tooltip}>
      <span className={`inline-block px-2 py-0.5 rounded border font-semibold text-[11px] whitespace-nowrap ${badgeCls}`}>
        {c.label || '0/5'}
      </span>
      {subText && (
        <div className="text-[10px] text-gray-500 truncate max-w-[125px] mt-0.5">
          {subText}
        </div>
      )}
    </div>
  );
}

export default function QuantPage() {
  // ─── 4 MAIN TABS ──────────────────────────────────────────────────────────
  const [activeTab, setActiveTab] = useState<'backtest' | 'matrix' | 'screener' | 'macro'>('backtest');
  const [showEngineerModal, setShowEngineerModal] = useState(false);
  const [showRiskExitsOnChart, setShowRiskExitsOnChart] = useState(false);

  // Return-to-Screener navigation & scroll restoration state
  const [screenerReturnCtx, setScreenerReturnCtx] = useState<{ ticker: string } | null>(null);
  const [lastViewedScreenerTicker, setLastViewedScreenerTicker] = useState<string | null>(null);
  const screenerScrollYRef = useRef<number>(0);
  const pendingScrollRestoreRef = useRef<number | null>(null);
  const pendingChartRangeRef = useRef<{ startDk: number; endDk: number } | null>(null);
  const matrixPrevBasketRef = useRef<string>('VN30');
  const screenerPrevBasketRef = useRef<string>('VN30');

  const handleSelectQuantTab = useCallback(
    (tab: QuantTabId, opts?: { fromScreener?: boolean; replace?: boolean }) => {
      setActiveTab(tab);
      if (!opts?.fromScreener && tab !== 'backtest') {
        setScreenerReturnCtx(null);
      }
      if (typeof window !== 'undefined') {
        const url = new URL(window.location.href);
        const curTab = url.searchParams.get('tab') || 'backtest';
        url.searchParams.set('tab', tab);
        const nextUrl = url.pathname + url.search;
        if (opts?.replace || curTab === tab) {
          window.history.replaceState({ tab, fromScreener: !!opts?.fromScreener }, '', nextUrl);
        } else {
          window.history.pushState({ tab, fromScreener: !!opts?.fromScreener }, '', nextUrl);
        }
      }
    },
    []
  );

  const handleReturnToScreener = useCallback(() => {
    pendingScrollRestoreRef.current = screenerScrollYRef.current;
    setScreenerReturnCtx(null);
    if (typeof window !== 'undefined' && window.history.state?.fromScreener) {
      window.history.back();
    } else {
      handleSelectQuantTab('screener', { replace: true });
    }
  }, [handleSelectQuantTab]);

  useEffect(() => {
    const syncTabFromUrl = (e?: PopStateEvent) => {
      if (typeof window === 'undefined') return;
      const t = new URLSearchParams(window.location.search).get('tab');
      const targetTab: QuantTabId = t === 'matrix' || t === 'screener' ? t : 'backtest';
      if (e && targetTab === 'screener' && screenerScrollYRef.current > 0) {
        pendingScrollRestoreRef.current = screenerScrollYRef.current;
      }
      if (targetTab !== 'backtest') {
        setScreenerReturnCtx(null);
      }
      setActiveTab(targetTab);
    };
    syncTabFromUrl();
    window.addEventListener('popstate', syncTabFromUrl);
    return () => window.removeEventListener('popstate', syncTabFromUrl);
  }, []);

  useEffect(() => {
    if (activeTab === 'screener' && pendingScrollRestoreRef.current !== null) {
      const y = pendingScrollRestoreRef.current;
      pendingScrollRestoreRef.current = null;
      requestAnimationFrame(() => {
        window.scrollTo({ top: y, behavior: 'instant' as ScrollBehavior });
      });
    }
  }, [activeTab]);

  // Metadata
  const [metaLoading, setMetaLoading] = useState(true);
  const [macroAssets, setMacroAssets] = useState<MacroAssetMeta[]>([]);
  const [economicCycles, setEconomicCycles] = useState<EconomicCycleMeta[]>([]);
  const [tickers, setTickers] = useState<TickerMeta[]>([]);

  // ─── TAB I: BACKTEST & VISUAL PRICE CHART ─────────────────────────────────
  const [selectedTicker, setSelectedTicker] = useState('FPT');
  const [tickerSearch, setTickerSearch] = useState('');
  const [showTickerDropdown, setShowTickerDropdown] = useState(false);
  const [selectedStrategyId, setSelectedStrategyId] = useState('ma_cross');
  const [modelParams, setModelParams] = useState<Record<string, number>>(DEFAULT_STRATEGY_PARAMS['ma_cross']);
  const [backtestLoading, setBacktestLoading] = useState(false);
  const [backtestData, setBacktestData] = useState<any>(null);

  // Client-Side Cache for 0ms Instant Tab & Parameter Switching
  const cacheRef = useRef<Record<string, any>>({});

  // High-Performance Zero-Lag Slider Window (Indices in backtestData.candlesticks)
  const [rangeIndices, setRangeIndices] = useState<[number, number]>([0, 0]);
  const [, startRangeTransition] = useTransition();
  const handleRangeChange = useCallback((next: [number, number]) => {
    startRangeTransition(() => {
      setRangeIndices(next);
    });
  }, []);

  // ─── TAB II & III: MATRIX & SIGNAL SCREENER ───────────────────────────────
  const [matrixBasket, setMatrixBasket] = useState<string>('VN30');
  const [matrixTimeframe, setMatrixTimeframe] = useState<'6m' | '1y' | '3y' | 'all' | 'custom'>('1y');
  const [matrixCustomStart, setMatrixCustomStart] = useState<string>('2024-01-01');
  const [matrixCustomEnd, setMatrixCustomEnd] = useState<string>('2026-12-10');
  const [matrixParamMode, setMatrixParamMode] = useState<'best' | 'all_variants'>('best');
  const [matrixSearchQuery, setMatrixSearchQuery] = useState<string>('');
  const [matrixSectorFilter, setMatrixSectorFilter] = useState<string>('ALL');
  const [matrixVerdictFilter, setMatrixVerdictFilter] = useState<'ALL' | 'top' | 'ok' | 'poor'>('ALL');
  const [matrixCustomInput, setMatrixCustomInput] = useState<string>('');
  const [matrixSortKey, setMatrixSortKey] = useState<string>('best');
  const [matrixSortDir, setMatrixSortDir] = useState<'desc' | 'asc'>('desc');
  const [matrixLoading, setMatrixLoading] = useState<boolean>(false);
  const [matrixData, setMatrixData] = useState<any>(null);
  const [matrixPage, setMatrixPage] = useState<number>(1);
  const [matrixModelGroup, setMatrixModelGroup] = useState<'all' | 'classic' | 'nonlinear'>('all');
  const [showMatrixCustomInput, setShowMatrixCustomInput] = useState<boolean>(false);
  const [showValidationGuide, setShowValidationGuide] = useState<boolean>(false);

  // Drilldown Modal State (click any matrix cell -> full chart + statistical tests)
  const [selectedCell, setSelectedCell] = useState<{
    ticker: string;
    companyName: string;
    industry: string;
    modelId: string;
    modelName: string;
    cell: any;
    allModelVariants: any[];
  } | null>(null);
  const [drilldownLoading, setDrilldownLoading] = useState<boolean>(false);
  const [drilldownData, setDrilldownData] = useState<any>(null);

  const [screenerModelId, setScreenerModelId] = useState<string>('ma_cross');
  const [screenerBasket, setScreenerBasket] = useState<string>('VN30');
  const [screenerTimeframe, setScreenerTimeframe] = useState<'6m' | '1y' | '3y' | 'all' | 'custom'>('1y');
  const [screenerCustomStart, setScreenerCustomStart] = useState<string>('2024-01-01');
  const [screenerCustomEnd, setScreenerCustomEnd] = useState<string>('2026-12-10');
  const [screenerSearchText, setScreenerSearchText] = useState<string>('');
  const [customScreenerInput, setCustomScreenerInput] = useState<string>('');
  const [screenerLoading, setScreenerLoading] = useState(false);
  const [screenerData, setScreenerData] = useState<any[]>([]);
  const [screenerRange, setScreenerRange] = useState<{ startDate?: string; endDate?: string } | null>(null);
  const [screenerFilter, setScreenerFilter] = useState<'ALL' | 'BUY' | 'SELL' | 'HOLD'>('ALL');
  const [screenerVerdictBucket, setScreenerVerdictBucket] = useState<'ALL' | 'top' | 'ok' | 'no_trades' | 'poor'>('ALL');
  const [screenerIndustryFilter, setScreenerIndustryFilter] = useState<string>('ALL');
  const [screenerSortBy, setScreenerSortBy] = useState<'sharpeRatio' | 'returnPct' | 'alpha' | 'trendPValue' | 'winRate' | 'volumeRatio' | 'maxDrawdown' | 'consensusScore' | 'accuracy' | 'precision' | 'recall' | 'f1Score' | 'latestPrice' | 'signalRank' | 'ticker'>('sharpeRatio');
  const [screenerSortDir, setScreenerSortDir] = useState<'desc' | 'asc'>('desc');
  const [screenerPage, setScreenerPage] = useState<number>(1);

  // ─── PILLAR IV.1: MACRO & COMMODITY IMPACT ─────────────────────────────────
  const [macroTicker, setMacroTicker] = useState('GAS');
  const [macroSymbol, setMacroSymbol] = useState('CL=F');
  const [macroTimeframe, setMacroTimeframe] = useState<'1m' | '3m' | '6m' | '1y' | '3y' | '5y' | 'all'>('all');
  const [macroLoading, setMacroLoading] = useState(false);
  const [macroData, setMacroData] = useState<any>(null);

  // Shock Simulation & Macro Sensitivity Screener
  const [selectedShockTier, setSelectedShockTier] = useState<string>('+5%');
  const [customShockValue, setCustomShockValue] = useState<number>(5.0);
  const [macroScreenerBasket, setMacroScreenerBasket] = useState<string>('VN30');
  const [macroScreenerLoading, setMacroScreenerLoading] = useState<boolean>(false);
  const [macroScreenerData, setMacroScreenerData] = useState<any>(null);
  const [macroScreenerSearch, setMacroScreenerSearch] = useState<string>('');
  const [macroSearchQuery, setMacroSearchQuery] = useState<string>('');
  const [showMacroDropdown, setShowMacroDropdown] = useState<boolean>(false);

  // ── INITIAL FETCH METADATA ────────────────────────────────────────────────
  useEffect(() => {
    async function loadMeta() {
      try {
        const res = await fetch('/api/quant?action=meta');
        const d = await res.json();
        if (d && !d.error) {
          setMacroAssets(d.macroAssets || []);
          setTickers(d.tickers || []);
          setEconomicCycles(d.economicCycles || []);
        }
      } catch (err) {
        console.error('Failed to load quant metadata', err);
      } finally {
        setMetaLoading(false);
      }
    }
    loadMeta();
  }, []);

  // Current strategy meta
  const currentStrategy = useMemo(() => {
    return STRATEGIES_LIST.find((s) => s.id === selectedStrategyId) || STRATEGIES_LIST[0];
  }, [selectedStrategyId]);

  // Dynamic indicator & model titles based on active tuned params
  const dynamicStrategyShortName = useMemo(() => {
    const p = modelParams;
    if (selectedStrategyId === 'ma_cross') {
      return `Đường MA${p.fast_period ?? 5} cắt MA${p.slow_period ?? 20}`;
    }
    if (selectedStrategyId === 'rsi_pullback') {
      return `Chỉ số RSI(${p.period ?? 14}) [${p.oversold ?? 30}/${p.overbought ?? 70}]`;
    }
    if (selectedStrategyId === 'bollinger_bands') {
      return `Bollinger Bands (${p.period ?? 20}, ±${p.std_dev ?? 2}σ)`;
    }
    if (selectedStrategyId === 'mfi_nonlinear') {
      return `MFI(${p.period ?? 14}) Nén Biến Động`;
    }
    if (selectedStrategyId === 'vwap_keltner_breakout') {
      return `VWAP(${p.period ?? 20}) × Keltner (${p.atr_mult ?? 0.8} ATR)`;
    }
    return currentStrategy.shortName;
  }, [selectedStrategyId, modelParams, currentStrategy]);

  const dynamicInd1Label = useMemo(() => {
    if (selectedStrategyId === 'ma_cross') return `MA${modelParams.fast_period ?? 5} (Nhanh)`;
    if (selectedStrategyId === 'rsi_pullback') return `RSI(${modelParams.period ?? 14})`;
    if (selectedStrategyId === 'bollinger_bands') return `Dải Trên BB (${modelParams.period ?? 20}, ±${modelParams.std_dev ?? 2}σ)`;
    if (selectedStrategyId === 'mfi_nonlinear') return `SMA(20) Trung Tâm · MFI(${modelParams.period ?? 14})`;
    if (selectedStrategyId === 'vwap_keltner_breakout') return `VWAP(${modelParams.period ?? 20}) + ${modelParams.atr_mult ?? 0.8}ATR`;
    return currentStrategy.ind1Label;
  }, [selectedStrategyId, modelParams, currentStrategy]);

  const dynamicInd2Label = useMemo(() => {
    if (selectedStrategyId === 'ma_cross') return `MA${modelParams.slow_period ?? 20} (Chậm)`;
    if (selectedStrategyId === 'rsi_pullback') return `Ngưỡng Quá bán ${modelParams.oversold ?? 30} / Quá mua ${modelParams.overbought ?? 70}`;
    if (selectedStrategyId === 'bollinger_bands') return `Dải Dưới BB (${modelParams.period ?? 20}, ±${modelParams.std_dev ?? 2}σ)`;
    if (selectedStrategyId === 'mfi_nonlinear') return `Biên Hỗ Trợ (-1.5σ) · Ngưỡng(${modelParams.oversold ?? 32}/${modelParams.overbought ?? 78})`;
    if (selectedStrategyId === 'vwap_keltner_breakout') return `Rolling VWAP(${modelParams.period ?? 20}) · Vol≥${modelParams.vol_mult ?? 1.15}x`;
    return currentStrategy.ind2Label;
  }, [selectedStrategyId, modelParams, currentStrategy]);

  // Debounce ref for live param updates & request abort tracking on unmount
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const abortControllersRef = useRef<Set<AbortController>>(new Set());

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setSelectedCell(null);
        setShowEngineerModal(false);
        setShowTickerDropdown(false);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => {
      window.removeEventListener('keydown', onKeyDown);
      abortControllersRef.current.forEach((ctrl) => ctrl.abort());
      abortControllersRef.current.clear();
    };
  }, []);

  // Dynamic strategy explanation guide based on selected strategy & current params
  const dynamicGuideText = useMemo(() => {
    const p = modelParams;
    if (selectedStrategyId === 'ma_cross') {
      const fast = p.fast_period ?? 5;
      const slow = p.slow_period ?? 20;
      const sl = p.stop_loss ?? 7;
      const tp = p.take_profit ?? 20;
      return `Đường xanh lá (MA${fast}) so với vàng cam (MA${slow}): khi MA${fast} cắt lên MA${slow} là tín hiệu Mua; cắt xuống là tín hiệu Bán. Quản trị vốn: cắt lỗ -${sl}%, chốt lời +${tp}%.`;
    }
    if (selectedStrategyId === 'rsi_pullback') {
      const period = p.period ?? 14;
      const ob = p.overbought ?? 70;
      const os = p.oversold ?? 30;
      const sl = p.stop_loss ?? 7;
      const tp = p.take_profit ?? 20;
      return `Đường RSI(${period}) hiển thị trên trục phải (0–100): khi RSI rơi dưới ngưỡng nét đứt xanh (${os} điểm — quá bán) rồi bật hồi lên là tín hiệu Mua; vượt ngưỡng nét đứt cam (${ob} điểm — quá mua) là tín hiệu Bán. Quản trị vốn: cắt lỗ -${sl}%, chốt lời +${tp}%.`;
    }
    if (selectedStrategyId === 'bollinger_bands') {
      const period = p.period ?? 20;
      const std = p.std_dev ?? 2.0;
      const sl = p.stop_loss ?? 7;
      const tp = p.take_profit ?? 20;
      return `Dải Bollinger(${period}, ±${std}σ): Giá chạm/thủng dải dưới rồi bật lên là tín hiệu MUA; chạm dải trên là tín hiệu BÁN. Cắt lỗ -${sl}%, Chốt lời +${tp}%.`;
    }
    if (selectedStrategyId === 'mfi_nonlinear') {
      const period = p.period ?? 14;
      const os = p.oversold ?? 32;
      const ob = p.overbought ?? 78;
      const vm = p.vol_mult ?? 1.1;
      const sl = p.stop_loss ?? 7;
      const tp = p.take_profit ?? 20;
      return `Dòng tiền MFI(${period}): Kết hợp SMA(20) & Biên hỗ trợ (-1.5σ) cùng lực cầu tối thiểu ${vm}× MA20(Vol). Mua khi MFI bật khỏi vùng quá bán (${os}); Bán khi hưng phấn (${ob}). Cắt lỗ -${sl}%, Chốt lời +${tp}%.`;
    }
    if (selectedStrategyId === 'vwap_keltner_breakout') {
      const period = p.period ?? 20;
      const atr = p.atr_mult ?? 0.8;
      const vm = p.vol_mult ?? 1.25;
      const ts = p.trailing_stop ?? 7;
      const sl = p.stop_loss ?? 7;
      const tp = p.take_profit ?? 20;
      return `Rolling VWAP(${period}) & Kênh ATR(${atr}×): Mua khi giá bật tăng từ giá vốn VWAP kèm khối lượng ≥ ${vm}× MA20; chốt lời tại kênh trên hoặc Trailing Stop -${ts}% (Cắt lỗ -${sl}%, Chốt lời +${tp}%).`;
    }
    return currentStrategy.guideText;
  }, [selectedStrategyId, modelParams, currentStrategy]);

  // Tab 1: Autocomplete suggestions for stock search
  const tab1FilteredSuggestions = useMemo(() => {
    if (!tickerSearch.trim()) return [];
    const q = tickerSearch.toLowerCase().trim();
    return tickers
      .filter((t) => t.ticker.toLowerCase().includes(q) || (t.name && t.name.toLowerCase().includes(q)))
      .slice(0, 8);
  }, [tickers, tickerSearch]);

  // Helper: compute YYYYMMDD startDate dynamically from timeframe across all tabs
  const getRelativeStartDate = (tf: string, fullHistoryAll = false) => {
    if (tf === 'all') return fullHistoryAll ? 'all' : '20200101';
    if (tf === '2023') return '20230101';
    if (tf === '2020') return '20200101';
    const d = new Date();
    if (tf === '1m') d.setMonth(d.getMonth() - 1);
    else if (tf === '3m') d.setMonth(d.getMonth() - 3);
    else if (tf === '6m') d.setMonth(d.getMonth() - 6);
    else if (tf === '1y') d.setFullYear(d.getFullYear() - 1);
    else if (tf === '3y') d.setFullYear(d.getFullYear() - 3);
    else if (tf === '5y') d.setFullYear(d.getFullYear() - 5);
    else return fullHistoryAll ? 'all' : '20200101';
    const yyyy = d.getFullYear();
    const mm = String(d.getMonth() + 1).padStart(2, '0');
    const dd = String(d.getDate()).padStart(2, '0');
    return `${yyyy}${mm}${dd}`;
  };

  const resolveTimeframeDates = (tf: string, customStart: string, customEnd: string) => {
    if (tf === 'custom') {
      const sd = customStart ? customStart.replace(/-/g, '') : '20200101';
      const ed = customEnd ? customEnd.replace(/-/g, '') : 'all';
      return { startDate: sd, endDate: ed };
    }
    return { startDate: getRelativeStartDate(tf), endDate: 'all' };
  };

  const QUICK_CYCLES = [
    { label: '2020–2021', start: '2020-01-01', end: '2021-12-31' },
    { label: '2022 (Giảm sâu)', start: '2022-01-01', end: '2022-12-31' },
    { label: '2023–2024', start: '2023-01-01', end: '2024-12-31' },
    { label: '2025–2026', start: '2025-01-01', end: '2026-12-10' },
  ];

  // Tab 3: Autocomplete suggestions for macro stock search
  const macroFilteredSuggestions = useMemo(() => {
    if (!macroSearchQuery.trim()) return [];
    const q = macroSearchQuery.toLowerCase().trim();
    return tickers
      .filter((t) => t.ticker.toLowerCase().includes(q) || (t.name && t.name.toLowerCase().includes(q)))
      .slice(0, 8);
  }, [tickers, macroSearchQuery]);

  // Unique industries & counts across ALL listed instruments in DWH (21 industries incl. CW & Bonds)
  const { uniqueIndustries, industryCountsMap } = useMemo(() => {
    const counts: Record<string, number> = {};
    tickers.forEach(t => {
      if (t.industry && t.industry !== 'Chưa phân loại') {
        counts[t.industry] = (counts[t.industry] || 0) + 1;
      }
    });
    const list = Object.keys(counts).sort((a, b) => a.localeCompare(b, 'vi'));
    return { uniqueIndustries: list, industryCountsMap: counts };
  }, [tickers]);

  // ── FETCH FULL BACKTEST DATA (FROM THE VERY BEGINNING OF LISTING) ─────────
  const triggerBacktest = async (tTicker = selectedTicker, mId = selectedStrategyId, p = modelParams) => {
    const controller = new AbortController();
    abortControllersRef.current.add(controller);
    setBacktestLoading(true);
    try {
      const res = await fetch('/api/quant', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        signal: controller.signal,
        body: JSON.stringify({
          action: 'backtest',
          ticker: tTicker,
          modelId: mId,
          params: p,
          startDate: 'all', // Load entire history from beginning
          endDate: 'all'
        })
      });
      const d = await res.json();
      if (!d.error && d.candlesticks) {
        setBacktestData(d);
        const candles = d.candlesticks;
        const total = candles.length;
        const pendingRange = pendingChartRangeRef.current;
        if (pendingRange && total > 0) {
          pendingChartRangeRef.current = null;
          let sIdx = 0;
          let eIdx = total - 1;
          for (let i = 0; i < total; i++) {
            if (candles[i].dateKey >= pendingRange.startDk) {
              sIdx = i;
              break;
            }
          }
          for (let i = total - 1; i >= 0; i--) {
            if (candles[i].dateKey <= pendingRange.endDk) {
              eIdx = i;
              break;
            }
          }
          if (eIdx - sIdx < 15) {
            sIdx = Math.max(0, eIdx - 250);
          }
          setRangeIndices([sIdx, Math.max(sIdx, eIdx)]);
        } else {
          setRangeIndices(prev => {
            if (prev[1] > 0 && prev[1] < total && prev[0] < prev[1]) return prev;
            const defaultStart = Math.max(0, total - 250); // Mặc định 1 năm (~250 phiên giao dịch)
            return [defaultStart, total - 1];
          });
        }
      }
    } catch (err: any) {
      if (err?.name !== 'AbortError') console.error(err);
    } finally {
      abortControllersRef.current.delete(controller);
      setBacktestLoading(false);
    }
  };

  const handleSelectStrategy = (id: string) => {
    setSelectedStrategyId(id);
    const def = DEFAULT_STRATEGY_PARAMS[id] || {};
    setModelParams(def);
    triggerBacktest(selectedTicker, id, def);
  };

  const handleSelectTicker = (ticker: string) => {
    setSelectedTicker(ticker);
    triggerBacktest(ticker, selectedStrategyId, modelParams);
  };

  useEffect(() => {
    if (!metaLoading) {
      triggerBacktest(selectedTicker, selectedStrategyId, modelParams);
    }
  }, [metaLoading]);

  // ── DYNAMIC DOWNSAMPLING & LIVE WINDOW RECALCULATION (ZERO LAG) ───────────
  const { visibleCandles, windowMetrics, recentWindowTrades } = useMemo(() => {
    if (!backtestData?.candlesticks || backtestData.candlesticks.length === 0) {
      return { visibleCandles: [], windowMetrics: null, recentWindowTrades: [] };
    }

    const allCandles = backtestData.candlesticks;
    const total = allCandles.length;
    const [startIdx, endIdx] = rangeIndices;
    const s = Math.max(0, Math.min(startIdx, total - 1));
    const e = Math.max(s, Math.min(endIdx, total - 1));

    const sliced = allCandles.slice(s, e + 1);
    const nSlice = sliced.length;

    // High performance downsampling: Cap at ~180 points for snappy 60 FPS SVG rendering while dragging brush
    let downsampled = sliced;
    if (nSlice > 200) {
      const step = Math.ceil(nSlice / 170);
      const res = [];
      for (let i = 0; i < nSlice; i++) {
        // ALWAYS keep points that have a BUY or SELL signal marker
        if (i % step === 0 || i === nSlice - 1 || sliced[i].signal) {
          res.push(sliced[i]);
        }
      }
      downsampled = res;
    }

    // Live Dynamic Metrics + Statistical Tests for this exact window & active params
    const firstPrice = sliced[0]?.close || 1;
    const lastPrice = sliced[nSlice - 1]?.close || 1;
    const windowBuyHoldReturn = ((lastPrice - firstPrice) / firstPrice) * 100;

    const eqAll = backtestData.equityCurve || [];
    const eqSlice = eqAll.slice(s, e + 1);
    const firstPort = eqSlice[0]?.portfolio || 100_000_000;
    const lastPort = eqSlice[eqSlice.length - 1]?.portfolio || firstPort;
    const windowStrategyReturn = firstPort > 0 && eqSlice.length > 1 ? ((lastPort - firstPort) / firstPort) * 100 : 0;
    const windowAlpha = windowStrategyReturn - windowBuyHoldReturn;

    // Include trades active during this index window (entry <= e && exit >= s) so straddling trades don't zero out Sharpe/verdict
    const allTrades = backtestData.trades || [];
    const windowTrades = allTrades.filter(
      (t: any) => t.exitIdx >= s && t.entryIdx <= e
    );

    const numTrades = windowTrades.length;
    const wins = windowTrades.filter((t: any) => t.isWin).length;
    const winRate = numTrades > 0 ? (wins / numTrades) * 100 : 0;
    const totalGains = windowTrades.reduce((acc: number, t: any) => (t.pnl > 0 ? acc + t.pnl : acc), 0);
    const totalLosses = Math.abs(windowTrades.reduce((acc: number, t: any) => (t.pnl < 0 ? acc + t.pnl : acc), 0));
    const profitFactor = totalLosses > 0 ? totalGains / totalLosses : (totalGains > 0 ? 99 : 1);

    // Strategy equity curve Max Drawdown, Volatility, Sharpe, Welch Trend t-test & Paired Alpha t-test
    let peak = -Infinity;
    let maxDd = 0;
    const portRets: number[] = [];
    const stockRets: number[] = [];
    const inRets: number[] = [];
    const outRets: number[] = [];
    const activeRets: number[] = [];
    let clsTp = 0;
    let clsFp = 0;
    let clsTn = 0;
    let clsFn = 0;

    for (let i = 0; i < nSlice; i++) {
      const pv = eqSlice[i]?.portfolio ?? sliced[i].close;
      if (pv > peak) peak = pv;
      if (peak > 0) {
        const dd = ((pv - peak) / peak) * 100;
        if (dd < maxDd) maxDd = dd;
      }
      if (i > 0) {
        const prevClose = sliced[i - 1]?.close || 1;
        const currClose = sliced[i]?.close || prevClose;
        const sr = prevClose > 0 ? (currClose - prevClose) / prevClose : 0;
        stockRets.push(sr);

        const prevPv = eqSlice[i - 1]?.portfolio ?? prevClose;
        const currPv = eqSlice[i]?.portfolio ?? currClose;
        const pr = prevPv > 0 ? (currPv - prevPv) / prevPv : 0;
        portRets.push(pr);
        activeRets.push(pr - sr);

        const heldYesterday = Boolean(eqSlice[i - 1]?.inPosition);
        if (heldYesterday) inRets.push(sr);
        else outRets.push(sr);

        const isUp = sr > 0;
        if (heldYesterday && isUp) clsTp++;
        else if (heldYesterday && !isUp) clsFp++;
        else if (!heldYesterday && !isUp) clsTn++;
        else clsFn++;
      }
    }

    const meanArr = (arr: number[]) => (arr.length > 0 ? arr.reduce((a, b) => a + b, 0) / arr.length : 0);
    const varSample = (arr: number[], m: number) =>
      arr.length > 1 ? arr.reduce((a, b) => a + (b - m) * (b - m), 0) / (arr.length - 1) : 0;

    // Window Volatility & Sharpe (Rf = 5%/yr)
    const meanPr = meanArr(portRets);
    const stdPr = Math.sqrt(varSample(portRets, meanPr));
    const volatility = stdPr > 1e-8 ? stdPr * Math.sqrt(250) * 100 : 0;
    const rfDaily = 0.05 / 250;
    const excessMean = meanPr - rfDaily;
    const windowSharpe =
      numTrades === 0 || inRets.length === 0 || stdPr < 1e-8 ? 0 : (excessMean / stdPr) * Math.sqrt(250);

    // Welch's 2-sample Trend t-test on the selected window
    let trendTStat = 0;
    let trendPValue = 1.0;
    const meanInD = meanArr(inRets);
    const meanOutD = meanArr(outRets);
    if (inRets.length >= 5 && outRets.length >= 5) {
      const v1 = varSample(inRets, meanInD);
      const v0 = varSample(outRets, meanOutD);
      const se2 = v1 / inRets.length + v0 / outRets.length;
      if (se2 > 1e-16) {
        trendTStat = (meanInD - meanOutD) / Math.sqrt(se2);
        const denom =
          Math.pow(v1 / inRets.length, 2) / (inRets.length - 1) +
          Math.pow(v0 / outRets.length, 2) / (outRets.length - 1);
        const df = denom > 1e-18 ? (se2 * se2) / denom : Math.max(1, Math.min(inRets.length, outRets.length) - 1);
        trendPValue = studentTSf(trendTStat, df);
      }
    }
    const isTrendSig = trendPValue < 0.05 && meanInD > meanOutD;

    // Paired Alpha t-test on the selected window
    let alphaPValue = 1.0;
    if (activeRets.length >= 10) {
      const meanAct = meanArr(activeRets);
      const sdAct = Math.sqrt(varSample(activeRets, meanAct));
      if (sdAct > 1e-12) {
        const tAct = meanAct / (sdAct / Math.sqrt(activeRets.length));
        alphaPValue = studentTSf(tAct, activeRets.length - 1);
      }
    }
    const isAlphaSig = alphaPValue < 0.05 && windowAlpha > 0;

    // Exact consistency with backend full-range numbers when slider covers all available candles
    const isFullRange = s === 0 && e === total - 1 && backtestData?.metrics;
    const finalStrategyReturn = isFullRange ? Number(backtestData.metrics.strategyReturn) : Math.round(windowStrategyReturn * 100) / 100;
    const finalBuyHoldReturn = isFullRange ? Number(backtestData.metrics.benchmarkReturn) : Math.round(windowBuyHoldReturn * 100) / 100;
    const finalAlpha = Math.round((finalStrategyReturn - finalBuyHoldReturn) * 100) / 100;
    const finalSharpe = isFullRange ? Number(backtestData.metrics.sharpeRatio) : Math.round(windowSharpe * 100) / 100;
    const finalMdd = isFullRange ? Number(backtestData.metrics.maxDrawdown) : Math.round(Math.abs(maxDd) * 100) / 100;
    const finalVol = isFullRange ? Number(backtestData.metrics.volatility) : Math.round(volatility * 100) / 100;
    const finalTrendP = isFullRange ? Number(backtestData.metrics.trendPValue ?? 1) : Math.round(trendPValue * 10000) / 10000;
    const finalTrendT = isFullRange ? Number(backtestData.metrics.trendTStat ?? 0) : Math.round(trendTStat * 100) / 100;
    const finalMeanInPct = isFullRange ? Number(backtestData.metrics.trendMeanInPct ?? 0) : Math.round(meanInD * 100000) / 1000;
    const finalMeanOutPct = isFullRange ? Number(backtestData.metrics.trendMeanOutPct ?? 0) : Math.round(meanOutD * 100000) / 1000;
    const finalIsTrendSig = isFullRange ? Boolean(backtestData.metrics.isTrendSignificant) : isTrendSig;
    const finalAlphaP = isFullRange ? Number(backtestData.metrics.alphaPValue ?? 1) : Math.round(alphaPValue * 10000) / 10000;
    const finalIsAlphaSig = isFullRange ? Boolean(backtestData.metrics.isAlphaSignificant) : isAlphaSig;

    const evalSessionsCount = clsTp + clsFp + clsTn + clsFn;
    const winAcc = evalSessionsCount > 0 ? ((clsTp + clsTn) / evalSessionsCount) * 100 : 0;
    const winPrec = clsTp + clsFp > 0 ? (clsTp / (clsTp + clsFp)) * 100 : 0;
    const winRec = clsTp + clsFn > 0 ? (clsTp / (clsTp + clsFn)) * 100 : 0;
    const winF1 = winPrec + winRec > 0 ? (2 * winPrec * winRec) / (winPrec + winRec) : 0;

    const hasBackendCls = isFullRange && backtestData.metrics.evalSessions !== undefined;
    const finalTp = hasBackendCls ? Number(backtestData.metrics.tp ?? clsTp) : clsTp;
    const finalFp = hasBackendCls ? Number(backtestData.metrics.fp ?? clsFp) : clsFp;
    const finalTn = hasBackendCls ? Number(backtestData.metrics.tn ?? clsTn) : clsTn;
    const finalFn = hasBackendCls ? Number(backtestData.metrics.fn ?? clsFn) : clsFn;
    const finalEvalSessions = hasBackendCls ? Number(backtestData.metrics.evalSessions ?? evalSessionsCount) : evalSessionsCount;
    const finalAccuracy = hasBackendCls ? Number(backtestData.metrics.accuracy ?? 0) : Math.round(winAcc * 10) / 10;
    const finalPrecision = hasBackendCls ? Number(backtestData.metrics.precision ?? 0) : Math.round(winPrec * 10) / 10;
    const finalRecall = hasBackendCls ? Number(backtestData.metrics.recall ?? 0) : Math.round(winRec * 10) / 10;
    const finalF1 = hasBackendCls ? Number(backtestData.metrics.f1Score ?? 0) : Math.round(winF1 * 10) / 10;

    const verdict =
      numTrades <= 0 || finalStrategyReturn <= 0 || finalSharpe <= 0
        ? 'poor'
        : finalIsTrendSig && finalSharpe >= 0.4 && numTrades >= 2
        ? 'top'
        : finalIsTrendSig ||
          finalIsAlphaSig ||
          finalTrendP < 0.15 ||
          (finalAlphaP < 0.1 && finalAlpha > 0) ||
          (finalAlpha > 0 && finalSharpe >= 0.2)
        ? 'ok'
        : 'poor';

    const metrics = {
      windowStartDate: sliced[0]?.date || '',
      windowEndDate: sliced[nSlice - 1]?.date || '',
      totalSessions: nSlice,
      firstPrice,
      lastPrice,
      strategyReturn: finalStrategyReturn,
      buyHoldReturn: finalBuyHoldReturn,
      alpha: finalAlpha,
      sharpeRatio: finalSharpe,
      volatility: finalVol,
      totalTrades: numTrades,
      winningTrades: wins,
      losingTrades: numTrades - wins,
      winRate: Math.round(winRate * 10) / 10,
      profitFactor: Math.round(profitFactor * 100) / 100,
      maxDrawdown: finalMdd,
      trendPValue: finalTrendP,
      trendTStat: finalTrendT,
      trendMeanInPct: finalMeanInPct,
      trendMeanOutPct: finalMeanOutPct,
      isTrendSignificant: finalIsTrendSig,
      alphaPValue: finalAlphaP,
      isAlphaSignificant: finalIsAlphaSig,
      tp: finalTp,
      fp: finalFp,
      tn: finalTn,
      fn: finalFn,
      evalSessions: finalEvalSessions,
      accuracy: finalAccuracy,
      precision: finalPrecision,
      recall: finalRecall,
      f1Score: finalF1,
      verdict,
      verdictLabel: verdict === 'top' ? 'Đạt chuẩn' : verdict === 'ok' ? 'Khả quan' : 'Chưa đạt'
    };

    return {
      visibleCandles: downsampled,
      windowMetrics: metrics,
      recentWindowTrades: [...windowTrades].reverse().slice(0, 4)
    };
  }, [backtestData, rangeIndices]);

  // ── QUICK PRESET BUTTONS FOR TIMELINE ─────────────────────────────────────
  const applyPresetTimeframe = (yearsOrAll: number | 'all') => {
    if (!backtestData?.candlesticks) return;
    const total = backtestData.candlesticks.length;
    if (yearsOrAll === 'all') {
      setRangeIndices([0, total - 1]);
    } else {
      const sessions = Math.round(yearsOrAll * 250);
      setRangeIndices([Math.max(0, total - sessions), total - 1]);
    }
  };

  const applyEconomicCyclePreset = (startDk: number, endDk: number) => {
    if (!backtestData?.candlesticks) return;
    const candles = backtestData.candlesticks;
    let sIdx = 0;
    let eIdx = candles.length - 1;

    for (let i = 0; i < candles.length; i++) {
      if (candles[i].dateKey >= startDk) {
        sIdx = i;
        break;
      }
    }
    for (let i = candles.length - 1; i >= 0; i--) {
      if (candles[i].dateKey <= endDk) {
        eIdx = i;
        break;
      }
    }
    setRangeIndices([sIdx, Math.max(sIdx, eIdx)]);
  };

  // ── TRIGGER PILLAR II: MULTI-DIMENSIONAL BATCH MATRIX & DRILLDOWN ──────────
  const triggerBatchMatrix = async (
    basket = matrixBasket,
    tf: '6m' | '1y' | '3y' | 'all' | 'custom' = matrixTimeframe,
    customStart = matrixCustomStart,
    customEnd = matrixCustomEnd
  ) => {
    const { startDate: sd, endDate: ed } = resolveTimeframeDates(tf, customStart, customEnd);
    const cacheKey = `batch_matrix_${basket}_${sd}_${ed}`;
    if (cacheRef.current[cacheKey]) {
      setMatrixData(cacheRef.current[cacheKey]);
      return;
    }
    const controller = new AbortController();
    abortControllersRef.current.add(controller);
    setMatrixLoading(true);
    try {
      const res = await fetch('/api/quant', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        signal: controller.signal,
        body: JSON.stringify({ action: 'batch_matrix', basket, startDate: sd, endDate: ed })
      });
      const d = await res.json();
      if (!d.error && d.rows) {
        setMatrixData(d);
        setMatrixSectorFilter('ALL');
        cacheRef.current[cacheKey] = d;
      }
    } catch (e: any) {
      if (e?.name !== 'AbortError') console.error(e);
    } finally {
      abortControllersRef.current.delete(controller);
      setMatrixLoading(false);
    }
  };

  const triggerCellDrilldown = async (
    ticker: string,
    companyName: string,
    industry: string,
    modelId: string,
    cell: any,
    allVariants: Record<string, any>
  ) => {
    const modelName = matrixData?.modelNames?.[modelId] || modelId;
    const modelVariantsList = Object.values(allVariants || {}).filter((v: any) => v.modelId === modelId);
    setSelectedCell({
      ticker,
      companyName,
      industry,
      modelId,
      modelName,
      cell,
      allModelVariants: modelVariantsList
    });
    const { startDate: sd, endDate: ed } = resolveTimeframeDates(matrixTimeframe, matrixCustomStart, matrixCustomEnd);
    const cacheKey = `drilldown_${ticker}_${modelId}_${cell.paramKey}_${sd}_${ed}`;
    if (cacheRef.current[cacheKey]) {
      setDrilldownData(cacheRef.current[cacheKey]);
      return;
    }
    setDrilldownLoading(true);
    setDrilldownData(null);
    try {
      const res = await fetch('/api/quant', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          action: 'backtest',
          ticker,
          modelId,
          params: cell.params || {},
          startDate: sd,
          endDate: ed
        })
      });
      const d = await res.json();
      if (!d.error) {
        setDrilldownData(d);
        cacheRef.current[cacheKey] = d;
      }
    } catch (e) {
      console.error(e);
    } finally {
      setDrilldownLoading(false);
    }
  };

  const { matrixAvailableSectors, matrixSectorCounts, matrixMissingSectors } = useMemo(() => {
    const counts: Record<string, number> = {};
    (matrixData?.rows || []).forEach((r: any) => {
      if (r.industry) counts[r.industry] = (counts[r.industry] || 0) + 1;
    });
    const present = Object.keys(counts).sort((a, b) => a.localeCompare(b, 'vi'));
    const presentSet = new Set(present);
    const missing = uniqueIndustries.filter((ind) => !presentSet.has(ind));
    return { matrixAvailableSectors: present, matrixSectorCounts: counts, matrixMissingSectors: missing };
  }, [matrixData, uniqueIndustries]);

  const filteredMatrixRows = useMemo(() => {
    if (!matrixData?.rows) return [];
    let rows = matrixData.rows.filter((r: any) => {
      if (matrixSectorFilter !== 'ALL' && r.industry !== matrixSectorFilter) return false;
      if (matrixVerdictFilter !== 'ALL') {
        const bestCell = r.models?.[r.bestModelId];
        if (!bestCell || bestCell.verdict !== matrixVerdictFilter) return false;
      }
      if (matrixSearchQuery.trim()) {
        const q = matrixSearchQuery.toLowerCase().trim();
        return (
          r.ticker.toLowerCase().includes(q) ||
          (r.companyName && r.companyName.toLowerCase().includes(q)) ||
          (r.industry && r.industry.toLowerCase().includes(q))
        );
      }
      return true;
    });

    const dir = matrixSortDir === 'desc' ? -1 : 1;
    rows = [...rows].sort((a: any, b: any) => {
      const getCellVal = (row: any) => {
        const cell =
          matrixSortKey === 'best'
            ? row.models?.[row.bestModelId]
            : row.models?.[matrixSortKey] || row.variants?.[matrixSortKey];
        if (!cell) return -99999;
        return cell.strategyReturn ?? -999;
      };
      return (getCellVal(a) - getCellVal(b)) * dir;
    });
    return rows;
  }, [matrixData, matrixSectorFilter, matrixVerdictFilter, matrixSearchQuery, matrixSortKey, matrixSortDir]);

  const triggerScreener = async (
    mId = screenerModelId,
    basket = screenerBasket,
    tf: '6m' | '1y' | '3y' | 'all' | 'custom' = screenerTimeframe,
    customStart = screenerCustomStart,
    customEnd = screenerCustomEnd
  ) => {
    const { startDate: sd, endDate: ed } = resolveTimeframeDates(tf, customStart, customEnd);
    const cacheKey = `screener_${mId}_${basket}_${sd}_${ed}`;
    if (cacheRef.current[cacheKey]) {
      const cached = cacheRef.current[cacheKey];
      setScreenerData(cached.screenerResults || []);
      setScreenerRange(cached.startDate ? { startDate: cached.startDate, endDate: cached.endDate } : null);
      setScreenerPage(1);
      return;
    }
    const controller = new AbortController();
    abortControllersRef.current.add(controller);
    setScreenerLoading(true);
    try {
      const res = await fetch('/api/quant', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        signal: controller.signal,
        body: JSON.stringify({ action: 'multi_stock', modelId: mId, params: {}, basket, startDate: sd, endDate: ed })
      });
      const d = await res.json();
      if (!d.error && d.screenerResults) {
        setScreenerData(d.screenerResults);
        setScreenerRange(d.startDate ? { startDate: d.startDate, endDate: d.endDate } : null);
        setScreenerIndustryFilter('ALL');
        setScreenerPage(1);
        cacheRef.current[cacheKey] = d;
      }
    } catch (e: any) {
      if (e?.name !== 'AbortError') console.error(e);
    } finally {
      abortControllersRef.current.delete(controller);
      setScreenerLoading(false);
    }
  };

  const { screenerAvailableIndustries, screenerIndustryCounts, screenerMissingIndustries } = useMemo(() => {
    const counts: Record<string, number> = {};
    screenerData.forEach((item: any) => {
      if (item.industry) {
        counts[item.industry] = (counts[item.industry] || 0) + 1;
      }
    });
    const present = Object.keys(counts).sort((a, b) => a.localeCompare(b, 'vi'));
    const presentSet = new Set(present);
    const missing = uniqueIndustries.filter((ind) => !presentSet.has(ind));
    return {
      screenerAvailableIndustries: present,
      screenerIndustryCounts: counts,
      screenerMissingIndustries: missing,
    };
  }, [screenerData, uniqueIndustries]);

  const filteredScreenerData = useMemo(() => {
    const filtered = screenerData.filter((item) => {
      if (screenerFilter === 'BUY' && !item.latestSignal?.startsWith('MUA')) return false;
      if (screenerFilter === 'SELL' && !item.latestSignal?.startsWith('BÁN')) return false;
      if (screenerFilter === 'HOLD' && (item.latestSignal?.startsWith('MUA') || item.latestSignal?.startsWith('BÁN'))) return false;
      if (screenerVerdictBucket === 'top' && item.verdict !== 'top') return false;
      if (screenerVerdictBucket === 'ok' && item.verdict !== 'ok') return false;
      if (screenerVerdictBucket === 'no_trades' && !(item.verdict !== 'top' && item.verdict !== 'ok' && Number(item.totalTrades ?? 0) === 0)) return false;
      if (screenerVerdictBucket === 'poor' && !(item.verdict !== 'top' && item.verdict !== 'ok' && Number(item.totalTrades ?? 0) > 0)) return false;
      if (screenerIndustryFilter !== 'ALL' && item.industry !== screenerIndustryFilter) return false;
      if (screenerSearchText.trim()) {
        const q = screenerSearchText.toLowerCase().trim();
        return (
          item.ticker.toLowerCase().includes(q) ||
          (item.companyName && item.companyName.toLowerCase().includes(q)) ||
          (item.industry && item.industry.toLowerCase().includes(q))
        );
      }
      return true;
    });

    const dir = screenerSortDir === 'desc' ? -1 : 1;
    const getSignalRank = (sig: any) => {
      const s = String(sig || '');
      if (s.startsWith('MUA')) return 2;
      if (s.startsWith('BÁN')) return 0;
      return 1;
    };
    return [...filtered].sort((a: any, b: any) => {
      if (screenerSortBy === 'ticker') {
        return a.ticker.localeCompare(b.ticker) * dir;
      }
      if (screenerSortBy === 'signalRank') {
        return (getSignalRank(a.latestSignal) - getSignalRank(b.latestSignal)) * dir;
      }
      if (screenerSortBy === 'trendPValue') {
        const pa = -(Number(a.trendPValue ?? 1));
        const pb = -(Number(b.trendPValue ?? 1));
        return (pa - pb) * dir;
      }
      if (screenerSortBy === 'consensusScore') {
        const ca = Number(a.consensusScore ?? ((a.consensus?.buyCount ?? 0) - (a.consensus?.sellCount ?? 0)));
        const cb = Number(b.consensusScore ?? ((b.consensus?.buyCount ?? 0) - (b.consensus?.sellCount ?? 0)));
        return (ca - cb) * dir;
      }
      const va = Number(a[screenerSortBy] ?? 0);
      const vb = Number(b[screenerSortBy] ?? 0);
      return (va - vb) * dir;
    });
  }, [
    screenerData,
    screenerFilter,
    screenerVerdictBucket,
    screenerIndustryFilter,
    screenerSearchText,
    screenerSortBy,
    screenerSortDir
  ]);

  useEffect(() => {
    if (activeTab === 'matrix' && !matrixData) {
      triggerBatchMatrix(matrixBasket, matrixTimeframe);
    }
    if (activeTab === 'screener' && screenerData.length === 0) {
      triggerScreener(screenerModelId, screenerBasket, screenerTimeframe);
    }
  }, [activeTab]);

  // ── TRIGGER PILLAR IV.1: MACRO IMPACT (WITH INSTANT CACHE) ─────────────────
  const triggerMacroImpact = async (tTicker = macroTicker, mSym = macroSymbol, tf = macroTimeframe) => {
    const cacheKey = `macro_${tTicker}_${mSym}_${tf}`;
    if (cacheRef.current[cacheKey]) {
      setMacroData(cacheRef.current[cacheKey]);
      return;
    }
    setMacroLoading(true);
    try {
      const sd = getRelativeStartDate(tf, true);
      const res = await fetch('/api/quant', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'macro_impact', ticker: tTicker, macroSymbol: mSym, startDate: sd, endDate: 'all' })
      });
      const d = await res.json();
      if (!d.error) {
        setMacroData(d);
        cacheRef.current[cacheKey] = d;
      }
    } catch (e) {
      console.error(e);
    } finally {
      setMacroLoading(false);
    }
  };

  const triggerMacroScreener = async (mSym = macroSymbol, basket = macroScreenerBasket, tf = macroTimeframe) => {
    const cacheKey = `macro_screener_${mSym}_${basket}_${tf}`;
    if (cacheRef.current[cacheKey]) {
      setMacroScreenerData(cacheRef.current[cacheKey]);
      return;
    }
    setMacroScreenerLoading(true);
    try {
      const sd = getRelativeStartDate(tf, true);
      const res = await fetch('/api/quant', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'macro_screener', macroSymbol: mSym, basket, startDate: sd, endDate: 'all' })
      });
      const d = await res.json();
      if (!d.error) {
        setMacroScreenerData(d);
        cacheRef.current[cacheKey] = d;
      }
    } catch (e) {
      console.error(e);
    } finally {
      setMacroScreenerLoading(false);
    }
  };

  useEffect(() => {
    if (activeTab === 'macro') {
      if (!macroData) triggerMacroImpact(macroTicker, macroSymbol, macroTimeframe);
      if (!macroScreenerData) triggerMacroScreener(macroSymbol, macroScreenerBasket, macroTimeframe);
    }
  }, [activeTab]);

  // Filtered tickers for search
  const filteredTickers = useMemo(() => {
    if (!tickerSearch) return tickers.slice(0, 30);
    const q = tickerSearch.toLowerCase();
    return tickers.filter((t) => t.ticker.toLowerCase().includes(q) || t.name.toLowerCase().includes(q)).slice(0, 25);
  }, [tickers, tickerSearch]);

  // Tab 3: Filtered Macro Screener Rankings
  const filteredMacroScreenerRankings = useMemo(() => {
    if (!macroScreenerData?.rankings) return [];
    if (!macroScreenerSearch.trim()) return macroScreenerData.rankings;
    const q = macroScreenerSearch.toLowerCase().trim();
    return macroScreenerData.rankings.filter((item: any) =>
      item.ticker.toLowerCase().includes(q) ||
      (item.name && item.name.toLowerCase().includes(q)) ||
      (item.industry && item.industry.toLowerCase().includes(q))
    );
  }, [macroScreenerData, macroScreenerSearch]);

  const totalSessionsCount = backtestData?.candlesticks?.length || 0;

  // ── SHARED VISUAL META FOR EXIT SIGNAL CATEGORIES ─────────────────────────
  const getExitVisualMeta = (signalText?: string) => {
    const txt = (signalText || '').toLowerCase();
    if (txt.includes('cắt lỗ')) {
      return {
        isModelExit: false,
        color: '#dc2626',
        halo: '#ef4444',
        category: 'BÁN CẮT LỖ',
        pillClass: 'bg-rose-100 text-rose-800 border border-rose-200'
      };
    }
    if (txt.includes('trailing')) {
      return {
        isModelExit: false,
        color: '#7c3aed',
        halo: '#8b5cf6',
        category: 'TRAILING STOP',
        pillClass: 'bg-violet-100 text-violet-800 border border-violet-200'
      };
    }
    if (txt.includes('chốt lời')) {
      return {
        isModelExit: false,
        color: '#d97706',
        halo: '#f59e0b',
        category: 'BÁN CHỐT LỜI',
        pillClass: 'bg-amber-100 text-amber-800 border border-amber-200'
      };
    }
    if (txt.includes('kết thúc')) {
      return {
        isModelExit: false,
        color: '#64748b',
        halo: '#94a3b8',
        category: 'TẤT TOÁN CUỐI KỲ',
        pillClass: 'bg-slate-100 text-slate-700 border border-slate-200'
      };
    }
    return {
      isModelExit: true,
      color: '#e11d48',
      halo: '#f43f5e',
      category: 'BÁN THEO CHỈ BÁO',
      pillClass: 'bg-blue-100 text-blue-800 border border-blue-200'
    };
  };

  // ── PROMINENT LABELED SIGNAL MARKERS (PURE MODEL SIGNALS BY DEFAULT) ─────
  const renderPriceSignalMarker = (cx: number | undefined, cy: number | undefined, payload: any, keyPrefix: string) => {
    if (!payload || cx === undefined || cy === undefined || !payload.signal) return <g key={`${keyPrefix}-empty`} />;

    if (payload.signal === 'BUY') {
      return (
        <g key={`${keyPrefix}-buy-${payload.date}-${cx}`}>
          <circle cx={cx} cy={cy} r={10} fill="#10b981" opacity={0.32} />
          <circle cx={cx} cy={cy} r={5} fill="#059669" stroke="#ffffff" strokeWidth={2} />
          <path d={`M ${cx} ${cy - 7} L ${cx - 5} ${cy - 13} L ${cx + 5} ${cy - 13} Z`} fill="#059669" />
          <rect x={cx - 24} y={cy - 28} width={48} height={16} rx={4} fill="#059669" stroke="#ffffff" strokeWidth={1} />
          <text x={cx} y={cy - 17} fill="#ffffff" fontSize={9} fontWeight="900" textAnchor="middle" fontFamily="sans-serif">
            ▲ MUA
          </text>
        </g>
      );
    }

    if (payload.signal === 'SELL') {
      const meta = getExitVisualMeta(payload.signalText);
      if (meta.isModelExit) {
        return (
          <g key={`${keyPrefix}-sell-${payload.date}-${cx}`}>
            <circle cx={cx} cy={cy} r={10} fill="#ef4444" opacity={0.32} />
            <circle cx={cx} cy={cy} r={5} fill="#dc2626" stroke="#ffffff" strokeWidth={2} />
            <path d={`M ${cx} ${cy + 7} L ${cx - 5} ${cy + 13} L ${cx + 5} ${cy + 13} Z`} fill="#dc2626" />
            <rect x={cx - 24} y={cy + 13} width={48} height={16} rx={4} fill="#dc2626" stroke="#ffffff" strokeWidth={1} />
            <text x={cx} y={cy + 24} fill="#ffffff" fontSize={9} fontWeight="900" textAnchor="middle" fontFamily="sans-serif">
              ▼ BÁN
            </text>
          </g>
        );
      }
      if (!showRiskExitsOnChart) return <g key={`${keyPrefix}-hidden-${payload.date}`} />;
      return (
        <g key={`${keyPrefix}-risk-${payload.date}-${cx}`}>
          <circle cx={cx} cy={cy} r={8} fill={meta.halo} opacity={0.22} />
          <circle cx={cx} cy={cy} r={5} fill={meta.color} stroke="#ffffff" strokeWidth={1.6} />
        </g>
      );
    }

    return <g key={`${keyPrefix}-none`} />;
  };

  const CustomizedSignalDot = (props: any) => {
    return renderPriceSignalMarker(props.cx, props.cy, props.payload, `tab1-${props.index ?? 0}`);
  };

  return (
    <div className="min-h-screen bg-[#f6f7f9] text-gray-900 font-sans pb-16">
      {/* 1. TOP HEADER NAVIGATION */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-40">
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
              <Link
                href="/"
                className="text-gray-500 hover:text-gray-900 border-b-2 border-transparent py-5 transition-colors flex items-center gap-1.5 font-medium whitespace-nowrap"
              >
                <BarChart2 className="w-4 h-4 text-gray-400" />
                <span>Phân tích Doanh nghiệp & BCTC</span>
              </Link>
              <Link
                href="/news"
                className="text-gray-500 hover:text-gray-900 border-b-2 border-transparent py-5 transition-colors flex items-center gap-1.5 font-medium whitespace-nowrap"
              >
                <Search className="w-4 h-4 text-gray-400" />
                <span>Tra cứu Tin tức & Tài liệu</span>
              </Link>
              <QuantNavDropdown
                isActivePage
                activeTab={activeTab === 'macro' ? 'backtest' : activeTab}
                onSelectTab={handleSelectQuantTab}
              />
            </nav>
          </div>
        </div>
      </header>

      {/* 2. MAIN WORKBENCH CONTENT */}
      <main className="max-w-7xl mx-auto px-4 pt-5 space-y-5">
        {/* Compact active view title & live context */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-1">
          <div className="flex flex-wrap items-center gap-2.5">
            {activeTab === 'backtest' && screenerReturnCtx && (
              <button
                type="button"
                onClick={handleReturnToScreener}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-medium text-blue-700 bg-blue-50 hover:bg-blue-100 border border-blue-200 transition-colors cursor-pointer"
                title="Quay lại đúng vị trí bảng Quét tín hiệu trước đó"
              >
                <ArrowLeft className="w-3.5 h-3.5" />
                <span>Quay lại Quét tín hiệu</span>
              </button>
            )}
            <h1 className="text-lg sm:text-xl font-bold text-gray-900 tracking-tight">
              {activeTab === 'backtest'
                ? 'Biểu đồ & Kiểm định'
                : activeTab === 'matrix'
                ? 'Ma trận đối đầu'
                : 'Quét tín hiệu'}
            </h1>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs text-gray-500 shrink-0">
            {activeTab === 'backtest' && (
              <>
                <span className="font-bold text-gray-900">{selectedTicker}</span>
                <span>·</span>
                <span>{dynamicStrategyShortName}</span>
                {windowMetrics?.windowStartDate && (
                  <span className="font-mono text-[11px] bg-white border border-gray-200 text-gray-700 px-2 py-0.5 rounded-md">
                    {windowMetrics.windowStartDate} – {windowMetrics.windowEndDate}
                  </span>
                )}
              </>
            )}
            {activeTab === 'matrix' && (
              <>
                <span className="font-bold text-gray-900">
                  {matrixBasket.startsWith('IND:') ? matrixBasket.slice(4) : matrixBasket}
                </span>
                <span>·</span>
                <span>{matrixData?.rows ? `${matrixData.rows.length} mã × 5 chỉ báo` : 'So sánh 5 chỉ báo'}</span>
                {matrixData?.startDate && (
                  <span className="font-mono text-[11px] bg-white border border-gray-200 text-gray-700 px-2 py-0.5 rounded-md">
                    {matrixData.startDate} – {matrixData.endDate}
                  </span>
                )}
              </>
            )}
            {activeTab === 'screener' && (
              <>
                <span className="font-bold text-gray-900">
                  {screenerBasket.startsWith('IND:') ? screenerBasket.slice(4) : screenerBasket}
                </span>
                <span>·</span>
                <span>{STRATEGIES_LIST.find((s) => s.id === screenerModelId)?.shortName || screenerModelId}</span>
                {screenerData.length > 0 && (
                  <span className="font-mono text-[11px] bg-white border border-gray-200 text-gray-700 px-2 py-0.5 rounded-md">
                    {screenerData.length} mã
                  </span>
                )}
              </>
            )}
          </div>
        </div>
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* PILLAR I: BACKTEST & VISUAL PRICE CHART (FULL HISTORY + 60FPS SLIDER)*/}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {activeTab === 'backtest' && (
          <div className="space-y-6">
            {/* Control Bar: Ticker Selection + Strategy Selection + Parameter Tuning */}
            <div className="bg-white rounded-2xl p-5 border border-gray-200 shadow-sm space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-start">
                {/* 1. Ticker Selector: Tìm kiếm nhanh trực tiếp */}
                <div className="relative">
                  <div className="flex items-center justify-between mb-1.5">
                    <label className="text-xs font-bold text-gray-500">
                      Cổ phiếu kiểm thử
                    </label>
                    <span className="text-[11px] text-blue-700 font-bold bg-blue-50 px-2 py-0.5 rounded-lg border border-blue-200">
                      {selectedTicker} • {tickers.find(t => t.ticker === selectedTicker)?.exchange || 'HOSE'}
                    </span>
                  </div>

                  <div className="relative">
                    <Search className="w-3.5 h-3.5 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                    <input
                      type="text"
                      placeholder={`Tìm mã cổ phiếu (đang xem ${selectedTicker})`}
                      value={tickerSearch}
                      onChange={(e) => {
                        setTickerSearch(e.target.value);
                        setShowTickerDropdown(true);
                      }}
                      onFocus={() => setShowTickerDropdown(true)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter') {
                          const val = tickerSearch.trim().toUpperCase();
                          if (val) {
                            handleSelectTicker(val);
                            setTickerSearch('');
                            setShowTickerDropdown(false);
                          }
                        }
                      }}
                      className="w-full pl-8 pr-7 py-2 text-xs bg-gray-50 border border-gray-200 rounded-xl font-bold focus:bg-white focus:border-blue-500 focus:ring-2 focus:ring-blue-100 focus:outline-none"
                    />
                    {tickerSearch && (
                      <button
                        type="button"
                        onClick={() => {
                          setTickerSearch('');
                          setShowTickerDropdown(false);
                        }}
                        className="absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                      >
                        <X className="w-3.5 h-3.5" />
                      </button>
                    )}
                    {showTickerDropdown && tickerSearch.trim() && (
                      <div className="absolute left-0 right-0 top-full mt-1 bg-white border border-gray-200 rounded-xl shadow-xl z-50 max-h-56 overflow-y-auto divide-y divide-gray-50">
                        {tab1FilteredSuggestions.map((st) => (
                          <button
                            key={st.ticker}
                            type="button"
                            onClick={() => {
                              handleSelectTicker(st.ticker);
                              setTickerSearch('');
                              setShowTickerDropdown(false);
                            }}
                            className="w-full text-left px-3 py-2 text-xs hover:bg-blue-50 flex items-center justify-between transition"
                          >
                            <div className="flex items-center gap-2">
                              <span className="font-mono font-semibold text-gray-900">{st.ticker}</span>
                              <span className="text-[11px] text-gray-500 truncate max-w-[150px]">{st.name}</span>
                            </div>
                            <span className="text-[10px] font-bold text-blue-600 bg-blue-50 px-1.5 py-0.5 rounded">{st.exchange}</span>
                          </button>
                        ))}
                        {tab1FilteredSuggestions.length === 0 && (
                          <div className="p-3 text-[11px] text-gray-400 text-center">Không tìm thấy mã nào</div>
                        )}
                      </div>
                    )}
                  </div>
                </div>

                {/* 2. Model Selector */}
                <div className="md:col-span-2">
                  <div className="flex items-center justify-between mb-1.5">
                    <label className="text-xs font-bold text-gray-500">
                      Chỉ báo kỹ thuật
                    </label>
                  </div>
                  <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-2">
                    {STRATEGIES_LIST.map((s) => (
                      <button
                        key={s.id}
                        onClick={() => handleSelectStrategy(s.id)}
                        title={`${s.name}\n${s.simpleExplanation}`}
                        className={`p-2.5 rounded-xl text-left border transition-colors cursor-pointer ${
                          selectedStrategyId === s.id
                            ? 'bg-blue-50 border-blue-500 text-blue-900 font-bold shadow-xs'
                            : 'bg-gray-50/70 border-gray-200 text-gray-700 hover:bg-gray-100 font-medium'
                        }`}
                      >
                        <div className="text-xs leading-snug">
                          {s.shortName}
                        </div>
                        <div className="text-[10px] text-gray-400 font-normal mt-0.5">{s.category}</div>
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              {/* 3. INTERACTIVE PARAMETER TUNING PANEL */}
              <div className="pt-3.5 border-t border-gray-100">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-3">
                  <div className="flex items-center gap-2">
                    <Settings2 className="w-4 h-4 text-blue-600" />
                    <span className="text-xs font-bold text-gray-800">
                      Tham số chỉ báo ({dynamicStrategyShortName})
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => {
                        const def = DEFAULT_STRATEGY_PARAMS[selectedStrategyId] || {};
                        setModelParams(def);
                        triggerBacktest(selectedTicker, selectedStrategyId, def);
                      }}
                      className="px-2.5 py-1 text-xs text-gray-600 hover:text-gray-900 border border-gray-200 rounded-lg hover:bg-gray-100 font-medium flex items-center gap-1 transition cursor-pointer"
                    >
                      <RotateCcw className="w-3 h-3" />
                      <span>Mặc định</span>
                    </button>
                    {backtestLoading && (
                      <div className="px-2.5 py-1 text-[11px] text-blue-600 bg-blue-50 border border-blue-200 rounded-lg flex items-center gap-1 font-medium">
                        <span className="animate-spin inline-block w-3 h-3 border-2 border-blue-400 border-t-transparent rounded-full"></span>
                        <span>Đang tính...</span>
                      </div>
                    )}
                  </div>
                </div>

                <div
                  className={`grid grid-cols-1 sm:grid-cols-2 ${
                    (STRATEGY_PARAM_FIELDS[selectedStrategyId]?.length || 4) >= 6
                      ? 'lg:grid-cols-3'
                      : (STRATEGY_PARAM_FIELDS[selectedStrategyId]?.length || 4) === 5
                      ? 'lg:grid-cols-5'
                      : 'md:grid-cols-4'
                  } gap-3`}
                >
                  {STRATEGY_PARAM_FIELDS[selectedStrategyId]?.map((param) => (
                    <div key={param.id} className="bg-gray-50/80 p-2.5 rounded-xl border border-gray-200">
                      <div className="flex items-center justify-between text-xs mb-1.5 gap-1">
                        <span className="font-semibold text-gray-700 inline-flex items-center gap-1" title={param.tooltip}>
                          <span>{param.label}</span>
                          <Info className="w-3 h-3 text-gray-400 shrink-0 cursor-help" />
                        </span>
                        <input
                          type="number"
                          min={param.min}
                          max={param.max}
                          step={param.step}
                          value={modelParams[param.id] ?? param.min}
                          onChange={(e) => {
                            const val = Math.min(param.max, Math.max(param.min, parseFloat(e.target.value) || param.min));
                            const newParams = { ...modelParams, [param.id]: val };
                            setModelParams(newParams);
                            if (debounceRef.current) clearTimeout(debounceRef.current);
                            debounceRef.current = setTimeout(() => {
                              triggerBacktest(selectedTicker, selectedStrategyId, newParams);
                            }, 250);
                          }}
                          className="font-mono font-bold text-blue-700 bg-white border border-gray-200 px-1.5 py-0.5 rounded text-[11px] w-16 text-center focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-200"
                        />
                      </div>
                      <input
                        type="range"
                        min={param.min}
                        max={param.max}
                        step={param.step}
                        value={modelParams[param.id] ?? param.min}
                        onChange={(e) => {
                          const val = parseFloat(e.target.value);
                          const newParams = { ...modelParams, [param.id]: val };
                          setModelParams(newParams);
                          if (debounceRef.current) clearTimeout(debounceRef.current);
                          debounceRef.current = setTimeout(() => {
                            triggerBacktest(selectedTicker, selectedStrategyId, newParams);
                          }, 250);
                        }}
                        className="w-full accent-blue-600 cursor-pointer h-1.5 bg-gray-200 rounded-lg"
                      />
                      <div className="flex justify-between text-[10px] text-gray-400 mt-1 font-mono">
                        <span>{param.min}</span>
                        <span>{param.max}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="pt-2.5 border-t border-gray-100 text-xs text-gray-500 flex items-start gap-2">
                <Info className="w-3.5 h-3.5 text-gray-400 shrink-0 mt-0.5" />
                <span>{dynamicGuideText}</span>
              </div>
            </div>

            {/* LIVE DYNAMIC METRICS & VALIDATION FOR SELECTED TIMEFRAME & PARAMS */}
            {windowMetrics && (
              <div className="bg-white rounded-2xl p-4 border border-gray-200 shadow-sm space-y-3">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-gray-100 pb-2.5 text-xs">
                  <div className="flex flex-wrap items-center gap-2">
                    <Clock className="w-4 h-4 text-blue-600" />
                    <span className="font-bold text-gray-900">
                      Hiệu quả &amp; kiểm định ({windowMetrics.windowStartDate} → {windowMetrics.windowEndDate}):
                    </span>
                    <span className="bg-blue-50 text-blue-700 px-2 py-0.5 rounded font-mono font-bold">
                      {windowMetrics.totalSessions.toLocaleString()} phiên
                    </span>
                  </div>
                  <div className="flex flex-wrap items-center gap-2 text-[11px]">
                    <span className="text-gray-500 font-medium">Kiểm định cấu hình:</span>
                    <span
                      className={`px-2.5 py-0.5 rounded-full font-bold border ${
                        windowMetrics.verdict === 'top'
                          ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                          : windowMetrics.verdict === 'ok'
                          ? 'bg-amber-50 text-amber-700 border-amber-200'
                          : 'bg-slate-100 text-slate-600 border-slate-200'
                      }`}
                    >
                      {windowMetrics.verdictLabel}
                    </span>
                    <span className="font-mono text-gray-600 bg-gray-100 px-2 py-0.5 rounded">
                      p_trend = {Number(windowMetrics.trendPValue).toFixed(4)}
                    </span>
                  </div>
                </div>

                <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
                  {/* Card 1: Strategy Return vs Buy & Hold */}
                  <div
                    className="bg-gray-50/80 p-3 rounded-xl border border-gray-200 group relative cursor-help transition hover:border-blue-300"
                    title="Tổng tỷ suất sinh lời ròng lũy kế của chiến lược chỉ báo (đã trừ 0.40% phí & thuế/vòng, khớp ATO phiên kế tiếp, ràng buộc T+2, lô 100 CP) đối chiếu với Mua & Nắm giữ (B&H)."
                  >
                    <div className="text-[11px] text-gray-500 font-medium flex items-center justify-between">
                      <span>Lợi nhuận chiến lược</span>
                      <Info className="w-3.5 h-3.5 text-gray-400 group-hover:text-blue-600 transition-colors" />
                    </div>
                    <div
                      className={`text-xl font-semibold mt-0.5 ${
                        windowMetrics.strategyReturn >= 0 ? 'text-emerald-600' : 'text-rose-600'
                      }`}
                    >
                      {windowMetrics.strategyReturn >= 0 ? '+' : ''}
                      {windowMetrics.strategyReturn}%
                    </div>
                    <div className="text-[10px] text-gray-500 mt-0.5 font-medium truncate">
                      Mua &amp; Giữ:{' '}
                      <strong className={windowMetrics.buyHoldReturn >= 0 ? 'text-emerald-700' : 'text-rose-600'}>
                        {windowMetrics.buyHoldReturn >= 0 ? '+' : ''}
                        {windowMetrics.buyHoldReturn}%
                      </strong>{' '}
                      · Alpha:{' '}
                      <strong className={windowMetrics.alpha >= 0 ? 'text-emerald-700' : 'text-rose-600'}>
                        {windowMetrics.alpha >= 0 ? '+' : ''}
                        {windowMetrics.alpha}%
                      </strong>
                    </div>
                  </div>

                  {/* Card 2: Welch Trend t-test Validation */}
                  <div
                    className={`p-3 rounded-xl border group relative cursor-help transition ${
                      windowMetrics.isTrendSignificant
                        ? 'bg-emerald-50/60 border-emerald-200 hover:border-emerald-400'
                        : 'bg-gray-50/80 border-gray-200 hover:border-blue-300'
                    }`}
                    title="Kiểm định Welch 2-Sample t-test (H0: lợi suất ngày khi giữ lệnh <= khi đứng ngoài). p_trend < 0.05 khẳng định chiến lược chỉ báo thực sự bắt đúng xu hướng chứ không phải ăn may."
                  >
                    <div className="text-[11px] text-gray-600 font-medium flex items-center justify-between">
                      <span>Kiểm định (Welch t-test)</span>
                      <span
                        className={`text-[10px] font-bold px-1.5 py-0.2 rounded ${
                          windowMetrics.isTrendSignificant
                            ? 'bg-emerald-100 text-emerald-800'
                            : 'bg-amber-100 text-amber-800'
                        }`}
                      >
                        {windowMetrics.isTrendSignificant ? 'p < 0.05' : 'p ≥ 0.05'}
                      </span>
                    </div>
                    <div className="text-xl font-semibold text-gray-900 mt-0.5 font-mono">
                      p = {Number(windowMetrics.trendPValue).toFixed(4)}
                    </div>
                    <div className="text-[10px] text-gray-600 mt-0.5 truncate">
                      Giữ <strong className="text-emerald-700">{windowMetrics.trendMeanInPct >= 0 ? '+' : ''}{windowMetrics.trendMeanInPct}%</strong> vs Ngoài{' '}
                      <strong className="text-gray-800">{windowMetrics.trendMeanOutPct >= 0 ? '+' : ''}{windowMetrics.trendMeanOutPct}%</strong>/ngày
                    </div>
                  </div>

                  {/* Card 3: Sharpe & Max Drawdown */}
                  <div
                    className="bg-gray-50/80 p-3 rounded-xl border border-gray-200 group relative cursor-help transition hover:border-blue-300"
                    title="Chỉ số Sharpe (lợi nhuận điều chỉnh theo rủi ro, Rf=5%/năm) và Sụt vốn tối đa (Max Drawdown — mức giảm sâu nhất từ đỉnh tài khoản)."
                  >
                    <div className="text-[11px] text-gray-500 font-medium flex items-center justify-between">
                      <span>Sharpe &amp; Sụt vốn (MDD)</span>
                      <Info className="w-3.5 h-3.5 text-gray-400 group-hover:text-blue-600 transition-colors" />
                    </div>
                    <div className="text-xl font-semibold text-gray-900 mt-0.5 font-mono">
                      {windowMetrics.sharpeRatio}
                    </div>
                    <div className="text-[10px] text-gray-500 mt-0.5">
                      Sụt vốn tối đa: <span className="text-rose-600 font-bold">-{windowMetrics.maxDrawdown}%</span>
                    </div>
                  </div>

                  {/* Card 4: Win Rate & Trade Count */}
                  <div
                    className="bg-gray-50/80 p-3 rounded-xl border border-gray-200 group relative cursor-help transition hover:border-blue-300"
                    title="Tỷ lệ phần trăm các vòng lệnh khép kín có lãi trên tổng số vòng giao dịch thực tế trong khung thời gian đang chọn."
                  >
                    <div className="text-[11px] text-gray-500 font-medium flex items-center justify-between">
                      <span>Tỷ lệ thắng (Win Rate)</span>
                      <Info className="w-3.5 h-3.5 text-gray-400 group-hover:text-blue-600 transition-colors" />
                    </div>
                    <div className="text-xl font-semibold text-gray-900 mt-0.5 font-mono">
                      {windowMetrics.winRate}%
                    </div>
                    <div className="text-[10px] text-gray-500 mt-0.5">
                      <span className="text-emerald-600 font-bold">{windowMetrics.winningTrades} thắng</span> /{' '}
                      <span className="text-rose-600 font-bold">{windowMetrics.losingTrades} thua</span> ({windowMetrics.totalTrades} lệnh)
                    </div>
                  </div>
                </div>

                {/* Standard Classification Metrics Row: Accuracy, Precision, Recall, F1 */}
                <div className="pt-3 border-t border-gray-100 space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                    <span className="font-semibold text-gray-700">
                      Đánh giá phân loại theo phiên{' '}
                      <span className="font-normal text-gray-400">({windowMetrics.evalSessions.toLocaleString()} phiên)</span>
                    </span>
                    <span
                      className="font-mono text-[10px] text-gray-500 cursor-help"
                      title="TP: Giữ & Giá tăng · FP: Giữ & Giá giảm · TN: Đứng ngoài & Giá giảm · FN: Đứng ngoài & Giá tăng"
                    >
                      TP {windowMetrics.tp} · FP {windowMetrics.fp} · TN {windowMetrics.tn} · FN {windowMetrics.fn}
                    </span>
                  </div>
                  <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
                    <div
                      className="px-3 py-2 rounded-xl bg-slate-50/70 border border-gray-200/80 cursor-help flex items-center justify-between"
                      title="Accuracy = (TP + TN) / Tổng số phiên: Tỷ lệ % số phiên chiến lược đứng đúng chiều thị trường (giữ khi giá tăng, cầm tiền khi giá giảm)."
                    >
                      <div>
                        <div className="text-[10px] text-gray-500 font-medium">Accuracy</div>
                        <div className="text-[10px] text-gray-400">Đúng chiều chung</div>
                      </div>
                      <span className={`text-base font-semibold font-mono ${windowMetrics.accuracy >= 52 ? 'text-emerald-700' : 'text-gray-900'}`}>
                        {windowMetrics.accuracy}%
                      </span>
                    </div>

                    <div
                      className="px-3 py-2 rounded-xl bg-slate-50/70 border border-gray-200/80 cursor-help flex items-center justify-between"
                      title="Precision = TP / (TP + FP): Trong những phiên chiến lược quyết định nắm giữ cổ phiếu, có bao nhiêu % phiên giá thực sự tăng."
                    >
                      <div>
                        <div className="text-[10px] text-gray-500 font-medium">Precision</div>
                        <div className="text-[10px] text-gray-400">Độ chuẩn khi giữ</div>
                      </div>
                      <span className="text-base font-semibold font-mono text-gray-900">
                        {windowMetrics.precision}%
                      </span>
                    </div>

                    <div
                      className="px-3 py-2 rounded-xl bg-slate-50/70 border border-gray-200/80 cursor-help flex items-center justify-between"
                      title="Recall = TP / (TP + FN): Trong tổng số phiên cổ phiếu tăng giá, chiến lược bắt được bao nhiêu %."
                    >
                      <div>
                        <div className="text-[10px] text-gray-500 font-medium">Recall</div>
                        <div className="text-[10px] text-gray-400">Độ phủ phiên tăng</div>
                      </div>
                      <span className="text-base font-semibold font-mono text-gray-900">
                        {windowMetrics.recall}%
                      </span>
                    </div>

                    <div
                      className="px-3 py-2 rounded-xl bg-slate-50/70 border border-gray-200/80 cursor-help flex items-center justify-between"
                      title="F1-Score = 2 × Precision × Recall / (Precision + Recall): Trung bình điều hòa cân bằng giữa độ chuẩn (Precision) và độ phủ (Recall)."
                    >
                      <div>
                        <div className="text-[10px] text-gray-500 font-medium">F1-Score</div>
                        <div className="text-[10px] text-gray-400">Cân bằng P &amp; R</div>
                      </div>
                      <span className="text-base font-semibold font-mono text-gray-900">
                        {windowMetrics.f1Score}%
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* 60FPS ZERO-LAG PRICE CHART WITH DRAWN INDICATORS */}
            <div className="bg-white rounded-2xl p-5 border border-gray-200 shadow-sm space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-gray-100 pb-3">
                <div>
                  <h3 className="text-sm font-bold text-gray-900 flex flex-wrap items-center gap-2">
                    <TrendingUp className="w-4 h-4 text-blue-600" />
                    <span>Đồ Thị Giá {selectedTicker} &amp; Chỉ Báo {dynamicStrategyShortName}</span>
                    <span className="text-[11px] font-mono font-semibold bg-blue-50 text-blue-700 px-2 py-0.5 rounded-md border border-blue-100">
                      {dynamicInd1Label} · {dynamicInd2Label}
                    </span>
                  </h3>
                </div>
              </div>

              {/* Legend Indicator Explanation + Toggle for Risk Exits */}
              <div className="flex flex-wrap items-center justify-between gap-3 text-xs font-semibold bg-gray-50 p-2.5 rounded-xl border border-gray-100">
                <div className="flex flex-wrap items-center gap-4">
                  <span className="flex items-center gap-1.5">
                    <span className="w-3.5 h-1 bg-blue-600 rounded-full inline-block"></span>
                    <span className="text-gray-900">Đường Giá Đóng Cửa (VNĐ)</span>
                  </span>
                  {selectedStrategyId === 'rsi_pullback' ? (
                    <>
                      <span className="flex items-center gap-1.5">
                        <span className="w-3.5 h-1 bg-blue-600 rounded-full inline-block"></span>
                        <span className="text-blue-700 font-bold">{dynamicInd1Label} (Trục phải)</span>
                      </span>
                      <span className="flex items-center gap-1.5 text-[11px]">
                        <span className="w-3.5 border-t-2 border-dashed border-emerald-600 inline-block"></span>
                        <span className="text-emerald-700">Quá bán {modelParams.oversold ?? 30}</span>
                        <span className="text-gray-300">/</span>
                        <span className="w-3.5 border-t-2 border-dashed border-amber-500 inline-block"></span>
                        <span className="text-amber-700">Quá mua {modelParams.overbought ?? 70}</span>
                      </span>
                    </>
                  ) : (
                    <>
                      <span className="flex items-center gap-1.5">
                        <span className="w-3.5 h-1 bg-emerald-500 rounded-full inline-block"></span>
                        <span className="text-emerald-700 font-bold">{dynamicInd1Label}</span>
                      </span>
                      <span className="flex items-center gap-1.5">
                        <span className="w-3.5 h-1 bg-amber-500 rounded-full inline-block"></span>
                        <span className="text-amber-700 font-bold">{dynamicInd2Label}</span>
                      </span>
                    </>
                  )}
                  <span className="flex items-center gap-1 text-emerald-700 font-bold">
                    <span className="text-sm leading-none">▲</span>
                    <span>MUA (Chỉ báo)</span>
                  </span>
                  <span className="flex items-center gap-1 text-rose-600 font-bold">
                    <span className="text-sm leading-none">▼</span>
                    <span>BÁN (Chỉ báo)</span>
                  </span>
                  {showRiskExitsOnChart && (
                    <span className="text-[11px] text-gray-500 flex items-center gap-2">
                      · Chấm tròn: <span className="text-rose-600">● Cắt lỗ</span> / <span className="text-amber-600">● Chốt lời</span> / <span className="text-violet-600">● Trailing</span>
                    </span>
                  )}
                </div>

                <button
                  type="button"
                  onClick={() => setShowRiskExitsOnChart((v) => !v)}
                  className={`px-2.5 py-1 rounded-lg border text-[11px] font-bold transition ${
                    showRiskExitsOnChart
                      ? 'bg-blue-600 text-white border-blue-600'
                      : 'bg-white text-gray-600 border-gray-200 hover:bg-gray-100'
                  }`}
                  title="Mặc định đồ thị chỉ vẽ đúng điểm MUA/BÁN do chỉ báo kỹ thuật phát ra. Bật tùy chọn này nếu muốn xem thêm chấm tròn tại nơi Cắt lỗ / Chốt lời."
                >
                  {showRiskExitsOnChart ? 'Đang hiện Cắt lỗ / Chốt lời' : '+ Hiện điểm Cắt lỗ / Chốt lời'}
                </button>
              </div>

              {/* The Actual Recharts Chart */}
              <div className="h-96 w-full relative">
                {backtestLoading || (metaLoading && !backtestData) ? (
                  <div className="h-full flex items-center justify-center text-gray-400 text-sm">
                    Đang nạp toàn bộ lịch sử giá và vẽ đường chỉ báo kỹ thuật...
                  </div>
                ) : visibleCandles.length > 0 ? (() => {
                  const rsiOs = Number(modelParams.oversold ?? 30);
                  const rsiOb = Number(modelParams.overbought ?? 70);
                  return (
                  <ResponsiveContainer width="100%" height="100%">
                    <ComposedChart
                      data={visibleCandles}
                      margin={{ top: 32, right: 24, left: -10, bottom: 24 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                      <XAxis
                        dataKey="date"
                        tick={{ fontSize: 11, fill: '#64748b' }}
                        tickLine={false}
                        minTickGap={40}
                      />
                      <YAxis
                        yAxisId="price"
                        domain={['auto', 'auto']}
                        tick={{ fontSize: 11, fill: '#64748b' }}
                        tickLine={false}
                        axisLine={false}
                        tickFormatter={(v) => `${(v / 1000).toFixed(0)}k`}
                      />
                      <YAxis yAxisId="volume" orientation="right" display="none" />
                      <YAxis
                        yAxisId="rsi"
                        orientation="right"
                        domain={[0, 100]}
                        ticks={[0, rsiOs, 50, rsiOb, 100]}
                        hide={selectedStrategyId !== 'rsi_pullback'}
                        width={32}
                        tick={{ fontSize: 10, fill: '#2563eb' }}
                        tickLine={false}
                        axisLine={false}
                      />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#ffffff',
                          borderRadius: '12px',
                          border: '1px solid #e2e8f0',
                          boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)',
                          fontSize: '12px'
                        }}
                        formatter={(val: any, name: any) => {
                          const n = Number(val);
                          if (name === 'close') return [`${n.toLocaleString('vi-VN')} đ`, 'Giá đóng cửa'];
                          if (name === 'ind1') {
                            return [
                              selectedStrategyId === 'rsi_pullback' ? `${n.toFixed(1)} điểm` : `${n.toLocaleString('vi-VN')} đ`,
                              dynamicInd1Label
                            ];
                          }
                          if (name === 'ind2') {
                            return [
                              selectedStrategyId === 'rsi_pullback' ? `${n.toFixed(1)} điểm` : `${n.toLocaleString('vi-VN')} đ`,
                              dynamicInd2Label
                            ];
                          }
                          if (name === 'volume') return [`${n.toLocaleString('vi-VN')} cp`, 'Khối lượng'];
                          return [val, name];
                        }}
                        labelFormatter={(lbl, payload) => {
                          const item = payload?.[0]?.payload;
                          let sigBadge = '';
                          if (item?.signal === 'BUY') sigBadge = ` [MUA: ${item.signalText || 'Tín hiệu chỉ báo'}]`;
                          else if (item?.signal === 'SELL') {
                            const meta = getExitVisualMeta(item.signalText);
                            sigBadge = ` [${meta.category}: ${item.signalText || 'Thoát lệnh'}]`;
                          }
                          return `Ngày: ${lbl}${sigBadge}`;
                        }}
                      />
                      {selectedStrategyId === 'rsi_pullback' && (
                        <>
                          <ReferenceArea yAxisId="rsi" y1={0} y2={rsiOs} fill="#10b981" fillOpacity={0.05} />
                          <ReferenceArea yAxisId="rsi" y1={rsiOb} y2={100} fill="#f43f5e" fillOpacity={0.05} />
                          <ReferenceLine
                            yAxisId="rsi"
                            y={rsiOb}
                            stroke="#f59e0b"
                            strokeDasharray="4 4"
                            strokeWidth={1.3}
                            label={{ value: `Quá mua ${rsiOb}`, position: 'insideTopRight', fill: '#d97706', fontSize: 10, fontWeight: 700 }}
                          />
                          <ReferenceLine
                            yAxisId="rsi"
                            y={rsiOs}
                            stroke="#10b981"
                            strokeDasharray="4 4"
                            strokeWidth={1.3}
                            label={{ value: `Quá bán ${rsiOs}`, position: 'insideBottomRight', fill: '#059669', fontSize: 10, fontWeight: 700 }}
                          />
                        </>
                      )}
                      <Bar
                        yAxisId="volume"
                        dataKey="volume"
                        fill="#cbd5e1"
                        opacity={0.35}
                        radius={[2, 2, 0, 0]}
                        name="volume"
                        isAnimationActive={false}
                      />
                      <Line
                        yAxisId="price"
                        type="monotone"
                        dataKey="close"
                        stroke="#1a2d5c"
                        strokeWidth={2.5}
                        dot={<CustomizedSignalDot />}
                        activeDot={{ r: 6, stroke: '#ffffff', strokeWidth: 2 }}
                        name="close"
                        isAnimationActive={false}
                      />
                      {selectedStrategyId === 'rsi_pullback' ? (
                        <Line
                          yAxisId="rsi"
                          type="monotone"
                          dataKey="ind1"
                          stroke="#2563eb"
                          strokeWidth={1.8}
                          strokeOpacity={0.85}
                          dot={false}
                          connectNulls
                          name="ind1"
                          isAnimationActive={false}
                        />
                      ) : (
                        <>
                          <Line
                            yAxisId="price"
                            type="monotone"
                            dataKey="ind1"
                            stroke="#10b981"
                            strokeWidth={1.8}
                            dot={false}
                            connectNulls
                            name="ind1"
                            isAnimationActive={false}
                          />
                          <Line
                            yAxisId="price"
                            type="monotone"
                            dataKey="ind2"
                            stroke="#f59e0b"
                            strokeWidth={1.8}
                            dot={false}
                            connectNulls
                            name="ind2"
                            isAnimationActive={false}
                          />
                        </>
                      )}
                    </ComposedChart>
                  </ResponsiveContainer>
                  );
                })() : (
                  <div className="h-full flex items-center justify-center text-gray-400 text-sm">
                    Không có dữ liệu giá.
                  </div>
                )}
              </div>

              {/* INTERACTIVE DRAGGABLE TIMELINE BRUSH (PAN + RESIZE HANDLES + DIRECT DATE PICKER) */}
              {totalSessionsCount > 0 && backtestData?.candlesticks && (
                <TimelineBrush
                  candles={backtestData.candlesticks}
                  rangeIndices={rangeIndices}
                  onChange={handleRangeChange}
                />
              )}
            </div>

            {/* RECENT TRADES IN THIS WINDOW */}
            <div className="bg-white rounded-2xl p-5 border border-gray-200 shadow-sm space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-gray-100 pb-3">
                <h3 className="text-sm font-bold text-gray-900 flex items-center gap-2">
                  <Clock className="w-4 h-4 text-blue-600" />
                  <span>Lịch sử các điểm Mua / Bán gần nhất trong khung thời gian đang chọn</span>
                </h3>
                <span className="text-[11px] text-gray-400">Lãi ròng sau 0.40% phí &amp; thuế/vòng · Khớp ATO (T+1) · T+2</span>
              </div>

              {recentWindowTrades.length === 0 ? (
                <div className="text-xs text-gray-400 py-3 text-center">
                  Không có lệnh mua bán hoàn tất trong khoảng thời gian đang chọn.
                </div>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 pt-1">
                  {recentWindowTrades.map((tr: any, idx: number) => (
                    <div
                      key={idx}
                      className={`p-3.5 rounded-xl border flex flex-col justify-between ${
                        tr.isWin
                          ? 'bg-emerald-50/60 border-emerald-200 text-emerald-950'
                          : 'bg-rose-50/60 border-rose-200 text-rose-950'
                      }`}
                    >
                      <div className="flex items-center justify-between text-xs font-bold mb-2">
                        <span className="flex items-center gap-1">
                          {tr.isWin ? (
                            <ArrowUpRight className="w-4 h-4 text-emerald-600" />
                          ) : (
                            <ArrowDownRight className="w-4 h-4 text-rose-600" />
                          )}
                          <span>Lệnh {idx === 0 ? 'Gần nhất' : `#${idx + 1}`}</span>
                        </span>
                        <span
                          className={`px-2 py-0.5 rounded text-xs font-semibold ${
                            tr.isWin ? 'bg-emerald-200/80 text-emerald-800' : 'bg-rose-200/80 text-rose-800'
                          }`}
                        >
                          {tr.returnPct >= 0 ? '+' : ''}
                          {tr.returnPct}%
                        </span>
                      </div>

                      <div className="space-y-1 text-xs text-gray-600 font-medium">
                        <div className="flex justify-between">
                          <span>Mua ngày:</span>
                          <span className="font-bold text-gray-900">{tr.entryDate} (@ {tr.entryPrice.toLocaleString('vi-VN')})</span>
                        </div>
                        <div className="flex justify-between">
                          <span>Bán ngày:</span>
                          <span className="font-bold text-gray-900">{tr.exitDate} (@ {tr.exitPrice.toLocaleString('vi-VN')})</span>
                        </div>
                        <div className="flex justify-between items-center pt-1 border-t border-gray-200/60 text-[11px]">
                          <span>Lý do đóng lệnh:</span>
                          <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${getExitVisualMeta(tr.exitReason).pillClass}`}>
                            {tr.exitReason}
                          </span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* TAB II: MULTI-DIMENSIONAL MATRIX & STATISTICAL VALIDATION          */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {activeTab === 'matrix' && (
          <div className="space-y-5">
            {/* CONTROL PANEL (STEP 1 & 2) */}
            <div className="bg-white rounded-2xl p-3.5 border border-gray-200 shadow-sm space-y-2.5">
                  <div className="flex flex-col xl:flex-row xl:items-center justify-between gap-2.5">
                    {/* Step 1: Clean Market Scope Selector (industries handled in single filter below) */}
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-[11px] font-bold text-gray-500">Phạm vi:</span>
                      <select
                        value={showMatrixCustomInput ? '__CUSTOM__' : matrixBasket}
                        onChange={(e) => {
                          const val = e.target.value;
                          if (val === '__CUSTOM__') {
                            setShowMatrixCustomInput(true);
                          } else {
                            setShowMatrixCustomInput(false);
                            if (!val.startsWith('IND:')) matrixPrevBasketRef.current = val;
                            setMatrixBasket(val);
                            setMatrixPage(1);
                            triggerBatchMatrix(val, matrixTimeframe, matrixCustomStart, matrixCustomEnd);
                          }
                        }}
                        className="px-3 py-1.5 text-xs bg-gray-50 border border-gray-200 rounded-xl font-bold text-gray-800 focus:outline-none focus:border-blue-500"
                      >
                        <option value="VN30">VN30 (30 Cổ phiếu Trụ)</option>
                        <option value="HNX30">HNX30 (30 Mã HNX)</option>
                        <option value="HOSE">Sàn HOSE (769 Mã)</option>
                        <option value="ALL">Toàn Thị Trường HOSE + HNX (1.122 Mã)</option>
                        {matrixBasket.startsWith('IND:') && (
                          <option value={matrixBasket}>Theo ngành: {matrixBasket.slice(4)}</option>
                        )}
                        <option value="__CUSTOM__">Nhập danh sách mã tùy chọn...</option>
                      </select>

                      {/* 3 Quick Scope Shortcuts */}
                      <div className="inline-flex items-center gap-1 text-xs font-semibold">
                        {[
                          { id: 'VN30', label: 'VN30' },
                          { id: 'HOSE', label: 'HOSE (769)' },
                          { id: 'ALL', label: 'Toàn TT (1.122)' }
                        ].map((q) => (
                          <button
                            key={q.id}
                            type="button"
                            onClick={() => {
                              setShowMatrixCustomInput(false);
                              matrixPrevBasketRef.current = q.id;
                              setMatrixBasket(q.id);
                              setMatrixPage(1);
                              triggerBatchMatrix(q.id, matrixTimeframe, matrixCustomStart, matrixCustomEnd);
                            }}
                            className={`px-2.5 py-1 rounded-lg border transition cursor-pointer ${
                              !showMatrixCustomInput && matrixBasket === q.id
                                ? 'bg-blue-600 text-white border-blue-600 font-bold'
                                : 'bg-white text-gray-600 border-gray-200 hover:bg-gray-50'
                            }`}
                          >
                            {q.label}
                          </button>
                        ))}
                        <button
                          type="button"
                          onClick={() => setShowMatrixCustomInput((v) => !v)}
                          className={`px-2.5 py-1 rounded-lg border transition cursor-pointer ${
                            showMatrixCustomInput
                              ? 'bg-blue-50 text-blue-700 border-blue-300 font-bold'
                              : 'bg-white text-gray-600 border-gray-200 hover:bg-gray-50'
                          }`}
                        >
                          + Nhập mã
                        </button>
                      </div>
                    </div>

                    {/* Step 2: Timeframe (Presets + Custom Date Range) & Run */}
                    <div className="flex flex-wrap items-center gap-2 shrink-0">
                      <span className="text-[11px] font-bold text-gray-500">Khung:</span>
                      <div className="flex items-center gap-1 bg-gray-100 p-0.5 rounded-xl text-xs font-semibold">
                        {([
                          { id: '6m', label: '6 Tháng' },
                          { id: '1y', label: '1 Năm' },
                          { id: '3y', label: '3 Năm' },
                          { id: 'all', label: 'Toàn Bộ' },
                          { id: 'custom', label: 'Tùy chọn' }
                        ] as const).map((tf) => (
                          <button
                            key={tf.id}
                            type="button"
                            onClick={() => {
                              setMatrixTimeframe(tf.id);
                              if (tf.id !== 'custom') {
                                setMatrixPage(1);
                                triggerBatchMatrix(matrixBasket, tf.id);
                              }
                            }}
                            className={`px-2.5 py-1 rounded-lg transition inline-flex items-center gap-1 cursor-pointer ${
                              matrixTimeframe === tf.id
                                ? 'bg-white text-blue-600 font-bold shadow-xs'
                                : 'text-gray-600 hover:text-gray-900'
                            }`}
                          >
                            {tf.id === 'custom' && <Calendar className="w-3 h-3" />}
                            <span>{tf.label}</span>
                          </button>
                        ))}
                      </div>

                      <button
                        type="button"
                        onClick={() => triggerBatchMatrix(matrixBasket, matrixTimeframe, matrixCustomStart, matrixCustomEnd)}
                        disabled={matrixLoading}
                        className="px-3 py-1.5 bg-gray-900 hover:bg-gray-800 text-white rounded-xl text-xs font-bold transition flex items-center gap-1.5 shrink-0 cursor-pointer"
                      >
                        <RefreshCw className={`w-3.5 h-3.5 ${matrixLoading ? 'animate-spin' : ''}`} />
                        <span>{matrixLoading ? 'Đang tính...' : 'Chạy Lại'}</span>
                      </button>
                    </div>
                  </div>

                  {/* Custom Date Range Strip for Matrix */}
                  {matrixTimeframe === 'custom' && (
                    <div className="pt-2.5 border-t border-gray-100 flex flex-wrap items-center justify-between gap-2.5 text-xs">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-gray-500 font-medium">Khoảng thời gian:</span>
                        <input
                          type="date"
                          aria-label="Ngày bắt đầu ma trận"
                          value={matrixCustomStart}
                          max={matrixCustomEnd}
                          onChange={(e) => setMatrixCustomStart(e.target.value)}
                          className="font-mono text-xs font-medium text-gray-800 bg-gray-50 px-2 py-1 rounded-lg border border-gray-200 focus:bg-white focus:outline-none focus:border-blue-500"
                        />
                        <span className="text-gray-400">→</span>
                        <input
                          type="date"
                          aria-label="Ngày kết thúc ma trận"
                          value={matrixCustomEnd}
                          min={matrixCustomStart}
                          onChange={(e) => setMatrixCustomEnd(e.target.value)}
                          className="font-mono text-xs font-medium text-blue-700 bg-gray-50 px-2 py-1 rounded-lg border border-blue-200 focus:bg-white focus:outline-none focus:border-blue-500"
                        />
                        <button
                          type="button"
                          disabled={matrixLoading}
                          onClick={() => {
                            setMatrixPage(1);
                            triggerBatchMatrix(matrixBasket, 'custom', matrixCustomStart, matrixCustomEnd);
                          }}
                          className="px-3 py-1 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-semibold transition-colors cursor-pointer"
                        >
                          Áp dụng
                        </button>
                      </div>
                      <div className="flex flex-wrap items-center gap-1">
                        <span className="text-[11px] text-gray-400 mr-0.5">Chu kỳ nhanh:</span>
                        {QUICK_CYCLES.map((c) => (
                          <button
                            key={c.label}
                            type="button"
                            onClick={() => {
                              setMatrixCustomStart(c.start);
                              setMatrixCustomEnd(c.end);
                              setMatrixPage(1);
                              triggerBatchMatrix(matrixBasket, 'custom', c.start, c.end);
                            }}
                            className={`px-2 py-0.5 rounded-md text-[11px] border transition-colors cursor-pointer ${
                              matrixCustomStart === c.start && matrixCustomEnd === c.end
                                ? 'bg-blue-50 text-blue-700 border-blue-200 font-semibold'
                                : 'bg-white text-gray-600 border-gray-200 hover:bg-gray-50'
                            }`}
                          >
                            {c.label}
                          </button>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Custom ticker list input (only shown when user clicks "+ Nhập mã") */}
                  {showMatrixCustomInput && (
                    <div className="pt-2 border-t border-gray-100 flex items-center gap-2">
                      <input
                        type="text"
                        value={matrixCustomInput}
                        onChange={(e) => setMatrixCustomInput(e.target.value.toUpperCase())}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter' && matrixCustomInput.trim()) {
                            const val = matrixCustomInput.trim();
                            setMatrixBasket(val);
                            setMatrixPage(1);
                            triggerBatchMatrix(val, matrixTimeframe);
                          }
                        }}
                        placeholder="Nhập danh sách mã cách nhau bằng dấu phẩy. VD: FPT, HPG, SSI, VCB, MWG..."
                        className="flex-1 max-w-lg px-3 py-1.5 text-xs bg-gray-50 border border-gray-300 rounded-xl font-mono font-bold focus:bg-white focus:outline-none focus:border-blue-500"
                      />
                      <button
                        type="button"
                        onClick={() => {
                          if (matrixCustomInput.trim()) {
                            const val = matrixCustomInput.trim();
                            setMatrixBasket(val);
                            setMatrixPage(1);
                            triggerBatchMatrix(val, matrixTimeframe);
                          }
                        }}
                        className="px-3.5 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-xl text-xs font-bold transition shrink-0"
                      >
                        Chạy Danh Sách Này
                      </button>
                    </div>
                  )}
                </div>

                {/* SIMPLIFIED 3-CARD SUMMARY STRIP + COLLAPSIBLE HYPOTHESIS REFERENCE */}
                {matrixData?.overallConclusion && (
                  <div className="bg-white rounded-xl p-4 border border-gray-200 space-y-3">
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                      <div
                        className="p-3.5 rounded-lg bg-white border border-gray-200 border-l-[3px] border-l-blue-600 cursor-help"
                        title="Cấu hình tham số cho hiệu quả tổng thể tốt nhất trên toàn bộ cổ phiếu đang xét."
                      >
                        <div className="text-xs font-medium text-gray-500 flex items-center justify-between">
                          <span>Cấu hình hiệu quả nhất</span>
                          <Info className="w-3.5 h-3.5 text-gray-400" />
                        </div>
                        <div className="text-base font-semibold text-gray-900 font-mono mt-1 truncate">
                          {matrixData.overallConclusion.topParam?.label || '—'}
                        </div>
                        <div className="text-xs text-gray-600 mt-1">
                          Thắng Mua &amp; Giữ: <strong className="font-mono text-gray-900">{matrixData.overallConclusion.topParam?.beatBuyHoldPct ?? '—'}%</strong> · Sharpe TB: <strong className="font-mono text-blue-600">{matrixData.overallConclusion.topParam?.avgSharpe ?? '—'}</strong>
                        </div>
                      </div>

                      <div
                        className="p-3.5 rounded-lg bg-white border border-gray-200 border-l-[3px] border-l-emerald-600 cursor-help"
                        title="Kiểm định Welch t-test (p < 0.05): Xác nhận những phiên chiến lược giữ cổ phiếu có lợi nhuận cao hơn rõ rệt so với lúc đứng ngoài cầm tiền."
                      >
                        <div className="text-xs font-medium text-gray-500 flex items-center justify-between">
                          <span>Vượt kiểm định xu hướng (p &lt; 0.05)</span>
                          <Info className="w-3.5 h-3.5 text-gray-400" />
                        </div>
                        <div className="text-base font-semibold text-emerald-700 font-mono mt-1">
                          {matrixData.overallConclusion.statSigPct}% <span className="text-xs font-sans font-normal text-gray-500">tổ hợp đạt chuẩn</span>
                        </div>
                        <div className="text-xs text-gray-600 mt-1 font-mono">
                          {matrixData.overallConclusion.totalStatSig}/{matrixData.overallConclusion.totalEvaluations} <span className="font-sans">phép thử bắt đúng nhịp tăng/giảm</span>
                        </div>
                      </div>

                      <div className="p-3.5 rounded-lg bg-white border border-gray-200 border-l-[3px] border-l-gray-300 flex flex-col justify-between">
                        <div>
                          <div className="text-xs font-medium text-gray-500">
                            Kiểm định thống kê
                          </div>
                          <div className="text-xs text-gray-600 mt-1">
                            Nhấp vào từng ô để xem đồ thị chi tiết và phân loại theo phiên.
                          </div>
                        </div>
                        <button
                          type="button"
                          onClick={() => setShowValidationGuide(!showValidationGuide)}
                          className="mt-2 text-left text-xs font-medium text-blue-600 hover:underline flex items-center gap-1 cursor-pointer"
                        >
                          <ShieldCheck className="w-3.5 h-3.5" />
                          <span>{showValidationGuide ? 'Thu gọn giải thích kiểm định' : 'Xem giải thích Giả thuyết H₀/H₁ & Chỉ số'}</span>
                        </button>
                      </div>
                    </div>

                    {/* Collapsible Statistical Hypothesis Testing & Core Metric Reference */}
                    {showValidationGuide && (
                      <div className="pt-3 border-t border-gray-200 space-y-3 text-[11px]">
                        <div className="p-3 rounded-xl bg-blue-50/50 border border-blue-200 space-y-1.5">
                          <div className="font-bold text-blue-900 text-xs">
                            Kiểm định Welch’s t-test 2 mẫu (Bắt Xu Hướng · α = 0.05)
                          </div>
                          <div className="text-gray-700">
                            <strong>• Mẫu dữ liệu:</strong> Chia toàn bộ phiên giao dịch trong khung thời gian chọn làm 2 nhóm: <strong>Giữ cổ phiếu</strong> (<span className="font-mono">r_giữ</span>) và <strong>Đứng ngoài cầm tiền</strong> (<span className="font-mono">r_ngoài</span>).
                          </div>
                          <div className="text-gray-700">
                            <strong>• Giả thuyết (H₀ / H₁):</strong> <span className="font-mono">H₀: μ_giữ ≤ μ_ngoài</span> (chiến lược chỉ báo không phân biệt được pha tăng/giảm) vs <span className="font-mono">H₁: μ_giữ &gt; μ_ngoài</span> (lợi suất khi giữ hàng cao hơn rõ rệt lúc đứng ngoài). Bác bỏ H₀ khi <strong><span className="font-mono">p_trend &lt; 0.05</span></strong> (độ tin cậy 95%).
                          </div>
                        </div>

                        <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
                          <div className="p-2.5 rounded-xl bg-gray-50 border border-gray-200">
                            <div className="font-bold text-gray-900">Lợi nhuận ròng &amp; Quy tắc khớp lệnh</div>
                            <div className="text-gray-600 mt-0.5">
                              <strong>Thực tế VN:</strong> Khớp giá mở cửa <strong>ATO phiên kế tiếp</strong> (tránh nhìn trước giá đóng cửa), ràng buộc <strong>T+2</strong>, lô <strong>100 CP</strong>, trừ <strong>0.40% phí &amp; thuế/vòng</strong> (0.15% mua + 0.15% bán + 0.10% thuế TNCN).
                            </div>
                          </div>
                          <div className="p-2.5 rounded-xl bg-gray-50 border border-gray-200">
                            <div className="font-bold text-gray-900">Sharpe &amp; Sụt vốn tối đa (MDD)</div>
                            <div className="text-gray-600 mt-0.5">
                              <strong>Sharpe:</strong> Lãi vượt tiết kiệm (Rf = 5%) trên mỗi đơn vị rủi ro (≥ 0.4 là đạt chuẩn). <strong>MDD:</strong> Mức sụt giảm sâu nhất từ đỉnh tài khoản.
                            </div>
                          </div>
                          <div className="p-2.5 rounded-xl bg-gray-50 border border-gray-200">
                            <div className="font-bold text-gray-900">Tiêu chí Kết luận</div>
                            <div className="text-gray-600 mt-0.5">
                              <strong>Đạt chuẩn:</strong> <span className="font-mono">p_trend &lt; 0.05</span> + Lãi &gt; 0% + Sharpe ≥ 0.4 + ≥ 2 lệnh. <strong>Khả quan:</strong> Lãi &gt; 0% + Sharpe &gt; 0 kèm dấu hiệu bắt nhịp (<span className="font-mono">p_trend &lt; 0.15</span>) hoặc Alpha &gt; 0 &amp; Sharpe ≥ 0.2.
                            </div>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                )}

                {/* LOADING STATE */}
                {matrixLoading && (
                  <div className="bg-white rounded-2xl p-10 border border-gray-200 text-center space-y-2">
                    <RefreshCw className="w-7 h-7 text-blue-600 animate-spin mx-auto" />
                    <div className="text-sm font-bold text-gray-800">
                      Đang chạy ma trận đa chiều trên rổ {matrixBasket}...
                    </div>
                    <div className="text-xs text-gray-500">
                      Đang tính toán 5 chỉ báo kỹ thuật × 3 bộ tham số trên dữ liệu lịch sử...
                    </div>
                  </div>
                )}

                {/* STOCK × MODEL MATRIX */}
                {!matrixLoading && matrixData?.rows && (
                  <div className="bg-white rounded-2xl p-5 border border-gray-200 shadow-sm space-y-4">
                    {/* Simplified Toolbar */}
                    <div className="flex flex-col xl:flex-row xl:items-center justify-between gap-2.5 border-b border-gray-100 pb-3">
                      <div className="flex flex-wrap items-center gap-2">
                        {/* Parameter Mode Toggle */}
                        <div className="inline-flex p-0.5 bg-gray-100 rounded-xl text-xs font-semibold">
                          <button
                            type="button"
                            onClick={() => setMatrixParamMode('best')}
                            className={`px-3 py-1 rounded-lg transition ${
                              matrixParamMode === 'best' ? 'bg-blue-600 text-white font-bold shadow-xs' : 'text-gray-600'
                            }`}
                          >
                            Theo 5 chỉ báo
                          </button>
                          <button
                            type="button"
                            onClick={() => setMatrixParamMode('all_variants')}
                            className={`px-3 py-1 rounded-lg transition ${
                              matrixParamMode === 'all_variants' ? 'bg-blue-600 text-white font-bold shadow-xs' : 'text-gray-600'
                            }`}
                          >
                            Tất cả 15 tham số
                          </button>
                        </div>
                      </div>

                      <div className="flex flex-wrap items-center gap-2">
                        {/* Unified 21-Industry Selector for Matrix */}
                        <select
                          value={matrixBasket.startsWith('IND:') ? matrixBasket.slice(4) : matrixSectorFilter}
                          onChange={(e) => {
                            const val = e.target.value;
                            if (val === 'ALL') {
                              setMatrixSectorFilter('ALL');
                              setMatrixPage(1);
                              if (matrixBasket.startsWith('IND:')) {
                                const restore = matrixPrevBasketRef.current || 'VN30';
                                setMatrixBasket(restore);
                                triggerBatchMatrix(restore, matrixTimeframe, matrixCustomStart, matrixCustomEnd);
                              }
                            } else if (val.startsWith('SCAN_IND:')) {
                              const indName = val.slice('SCAN_IND:'.length);
                              if (!matrixBasket.startsWith('IND:')) {
                                matrixPrevBasketRef.current = matrixBasket;
                              }
                              const nextBasket = `IND:${indName}`;
                              setMatrixBasket(nextBasket);
                              setMatrixSectorFilter('ALL');
                              setMatrixPage(1);
                              triggerBatchMatrix(nextBasket, matrixTimeframe, matrixCustomStart, matrixCustomEnd);
                            } else {
                              setMatrixSectorFilter(val);
                              setMatrixPage(1);
                            }
                          }}
                          className="px-2.5 py-1.5 text-xs bg-gray-50 border border-gray-200 rounded-xl font-semibold text-gray-700 focus:outline-none max-w-[260px]"
                        >
                          <option value="ALL">
                            {matrixBasket.startsWith('IND:')
                              ? `Tất cả ngành (về ${matrixPrevBasketRef.current})`
                              : `Tất cả ngành (${matrixAvailableSectors.length}/${uniqueIndustries.length || matrixAvailableSectors.length} ngành)`}
                          </option>
                          {matrixAvailableSectors.length > 0 && (
                            <optgroup label="Ngành có trong phạm vi đang chạy">
                              {matrixAvailableSectors.map((sec) => (
                                <option key={sec} value={sec}>
                                  {sec} ({matrixSectorCounts[sec] || 0})
                                </option>
                              ))}
                            </optgroup>
                          )}
                          {matrixMissingSectors.length > 0 && (
                            <optgroup label="Ngành khác ngoài phạm vi (chọn để chạy cả ngành)">
                              {matrixMissingSectors.map((sec) => (
                                <option key={`mscan-${sec}`} value={`SCAN_IND:${sec}`}>
                                  {sec} ({industryCountsMap[sec] || 0} mã · chạy ngành)
                                </option>
                              ))}
                            </optgroup>
                          )}
                        </select>

                        {/* Verdict Filter */}
                        <select
                          value={matrixVerdictFilter}
                          onChange={(e) => {
                            setMatrixVerdictFilter(e.target.value as any);
                            setMatrixPage(1);
                          }}
                          className="px-2.5 py-1.5 text-xs bg-gray-50 border border-gray-200 rounded-xl font-semibold text-gray-700 focus:outline-none"
                        >
                          <option value="ALL">Mọi kết luận</option>
                          <option value="top">Đạt kiểm định</option>
                          <option value="ok">Khả quan</option>
                          <option value="poor">Không đạt</option>
                        </select>

                        {/* Search in matrix */}
                        <div className="relative w-44">
                          <Search className="w-3.5 h-3.5 text-gray-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
                          <input
                            type="text"
                            value={matrixSearchQuery}
                            onChange={(e) => {
                              setMatrixSearchQuery(e.target.value);
                              setMatrixPage(1);
                            }}
                            placeholder="Lọc mã / ngành..."
                            className="w-full pl-8 pr-3 py-1.5 text-xs bg-gray-50 border border-gray-200 rounded-xl focus:bg-white focus:outline-none focus:border-blue-500"
                          />
                        </div>
                      </div>
                    </div>

                    {/* Clean Minimalist Legend Note */}
                    <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-gray-500">
                      <span>
                        Nhấp vào ô bất kỳ để xem đồ thị chi tiết ({matrixData.startDate} → {matrixData.endDate}). Viền xanh đánh dấu chỉ báo hiệu quả nhất của mã.
                      </span>
                      <span className="flex items-center gap-3.5 font-semibold text-gray-600">
                        <span className="inline-flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-emerald-600"></span>Đạt chuẩn (p_trend &lt; 0.05 &amp; Lãi &amp; S ≥ 0.4)</span>
                        <span className="inline-flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-amber-400"></span>Khả quan</span>
                        <span className="inline-flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-gray-300"></span>Chưa đạt</span>
                      </span>
                    </div>

                    {/* Matrix Table */}
                    <div className="overflow-x-auto max-h-[620px] overflow-y-auto border border-gray-200 rounded-xl">
                      {(() => {
                        const visibleModelIds = (matrixData.modelIds || []).filter((id: string) => {
                          const isNl = ['mfi_nonlinear', 'vwap_keltner_breakout'].includes(id);
                          if (matrixModelGroup === 'nonlinear') return isNl;
                          if (matrixModelGroup === 'classic') return !isNl;
                          return true;
                        });
                        const visibleParamGrid = (matrixData.paramGrid || []).filter((pg: any) => {
                          const isNl = ['mfi_nonlinear', 'vwap_keltner_breakout'].includes(pg.modelId);
                          if (matrixModelGroup === 'nonlinear') return isNl;
                          if (matrixModelGroup === 'classic') return !isNl;
                          return true;
                        });
                        return (
                      <table className="w-full text-left text-xs border-collapse">
                        <thead className="bg-slate-50 text-slate-700 font-bold border-b border-gray-200 sticky top-0 z-10">
                          <tr>
                            <th className="py-3 px-3 sticky left-0 bg-slate-50 z-20 border-r border-gray-200 min-w-[140px]">
                              Cổ Phiếu / Ngành
                            </th>
                            {matrixParamMode === 'best'
                              ? visibleModelIds.map((mId: string) => {
                                  const isNl = ['mfi_nonlinear', 'vwap_keltner_breakout'].includes(mId);
                                  return (
                                    <th
                                      key={mId}
                                      onClick={() => {
                                        if (matrixSortKey === mId) {
                                          setMatrixSortDir(matrixSortDir === 'desc' ? 'asc' : 'desc');
                                        } else {
                                          setMatrixSortKey(mId);
                                          setMatrixSortDir('desc');
                                        }
                                      }}
                                      className="py-2.5 px-2.5 text-center cursor-pointer hover:bg-slate-100 min-w-[148px] transition-colors"
                                      title={`${MODEL_HOVER_TIPS[mId] || (matrixData.modelNames?.[mId] || mId)} (Bấm để sắp xếp theo chỉ báo này)`}
                                    >
                                      <div className="flex items-center justify-center gap-1 text-slate-800">
                                        <span className="truncate">{matrixData.modelNames?.[mId] || mId}</span>
                                        {matrixSortKey === mId && (
                                          <span className="text-blue-600">{matrixSortDir === 'desc' ? '↓' : '↑'}</span>
                                        )}
                                      </div>
                                      <div className="text-[10px] font-medium text-slate-400 mt-0.5">
                                        {isNl ? 'Phi tuyến · Khối lượng' : 'Kinh điển'}
                                      </div>
                                    </th>
                                  );
                                })
                              : visibleParamGrid.map((pg: any) => (
                                  <th
                                    key={pg.key}
                                    onClick={() => {
                                      if (matrixSortKey === pg.key) {
                                        setMatrixSortDir(matrixSortDir === 'desc' ? 'asc' : 'desc');
                                      } else {
                                        setMatrixSortKey(pg.key);
                                        setMatrixSortDir('desc');
                                      }
                                    }}
                                    className="py-2 px-2.5 text-center cursor-pointer hover:bg-slate-100 min-w-[120px] border-l border-gray-100"
                                  >
                                    <div className="font-mono text-[11px] text-slate-900">{pg.label}</div>
                                    <div className="text-[10px] font-normal text-slate-400">{pg.regime}</div>
                                  </th>
                                ))}
                            <th
                              onClick={() => {
                                setMatrixSortKey('best');
                                setMatrixSortDir(matrixSortDir === 'desc' ? 'asc' : 'desc');
                              }}
                              className="py-3 px-3 text-left cursor-pointer hover:bg-slate-100 min-w-[138px] border-l border-gray-200"
                            >
                              Tối Ưu Nhất
                            </th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-gray-100 bg-white">
                          {filteredMatrixRows.slice((matrixPage - 1) * 50, matrixPage * 50).map((row: any) => {
                            const championCell = row.models?.[row.bestModelId];
                            return (
                              <tr key={row.ticker} className="hover:bg-slate-50/70 transition-colors">
                                <td className="py-2.5 px-3 sticky left-0 bg-white border-r border-gray-100 z-10">
                                  <div className="flex items-center gap-1.5">
                                    <span className="font-mono font-bold text-sm text-gray-900">{row.ticker}</span>
                                    <span className="text-[10px] text-gray-400 font-mono">{row.sessions}p</span>
                                  </div>
                                  <div className="text-[10px] text-gray-500 truncate max-w-[130px]" title={row.industry}>
                                    {row.industry}
                                  </div>
                                </td>

                                {matrixParamMode === 'best'
                                  ? visibleModelIds.map((mId: string) => {
                                      const cell = row.models?.[mId];
                                      if (!cell) return <td key={mId} className="p-2 text-center text-gray-300">—</td>;
                                      const isChamp = row.bestModelId === mId;
                                      const accentClass =
                                        cell.verdict === 'top'
                                          ? 'bg-emerald-50/45 hover:bg-emerald-50/90 border-gray-200 border-l-[3px] border-l-emerald-600'
                                          : cell.verdict === 'ok'
                                          ? 'bg-white hover:bg-amber-50/50 border-gray-200 border-l-[3px] border-l-amber-400'
                                          : 'bg-white hover:bg-gray-50 border-gray-200/80 border-l-[3px] border-l-gray-200';
                                      return (
                                        <td key={mId} className="p-1.5">
                                          <button
                                            type="button"
                                            data-cell-btn={`${row.ticker}-${mId}`}
                                            onClick={() =>
                                              triggerCellDrilldown(row.ticker, row.companyName, row.industry, mId, cell, row.variants)
                                            }
                                            className={`w-full px-3 py-2 rounded-lg border text-left transition cursor-pointer ${accentClass} ${
                                              isChamp ? 'ring-1 ring-blue-500 bg-blue-50/25' : ''
                                            }`}
                                            title={`${row.ticker} × ${cell.paramLabel}: Lợi nhuận ${cell.strategyReturn >= 0 ? '+' : ''}${cell.strategyReturn}% | Alpha vs B&H: ${cell.alpha >= 0 ? '+' : ''}${cell.alpha}% | Sharpe: ${cell.sharpeRatio} | Precision: ${cell.precision ?? 0}% | Win Rate: ${cell.winRate}% | p_trend=${cell.trendPValue ?? cell.pValue}. Bấm để xem chi tiết!`}
                                          >
                                            <div className="flex items-center justify-between gap-1.5">
                                              <span
                                                className={`font-mono font-bold text-[13px] tabular-nums ${
                                                  cell.strategyReturn > 0
                                                    ? 'text-emerald-700'
                                                    : cell.strategyReturn < 0
                                                    ? 'text-rose-600'
                                                    : 'text-slate-600'
                                                }`}
                                              >
                                                {cell.strategyReturn >= 0 ? '+' : ''}{cell.strategyReturn}%
                                              </span>
                                              {cell.verdict === 'top' && (
                                                <span className="text-[9px] font-bold px-1.5 py-0.2 rounded bg-emerald-100 text-emerald-800">
                                                  Đạt
                                                </span>
                                              )}
                                            </div>
                                            <div className="flex items-center justify-between gap-1.5 text-[10px] font-mono mt-0.5">
                                              <span className="text-slate-500 truncate">{cell.paramLabel}</span>
                                              <span
                                                className={`shrink-0 font-semibold ${
                                                  cell.sharpeRatio >= 1
                                                    ? 'text-blue-700'
                                                    : cell.sharpeRatio > 0
                                                    ? 'text-slate-600'
                                                    : 'text-slate-400'
                                                }`}
                                              >
                                                S {cell.sharpeRatio}
                                              </span>
                                            </div>
                                          </button>
                                        </td>
                                      );
                                    })
                                  : visibleParamGrid.map((pg: any) => {
                                      const cell = row.variants?.[pg.key];
                                      if (!cell) return <td key={pg.key} className="p-1 text-center text-gray-300">—</td>;
                                      const isBestOverall = row.bestParamKey === pg.key;
                                      const accentClass =
                                        cell.verdict === 'top'
                                          ? 'bg-emerald-50/45 hover:bg-emerald-50 border-gray-200 border-l-[3px] border-l-emerald-600'
                                          : cell.verdict === 'ok'
                                          ? 'bg-white hover:bg-amber-50/40 border-gray-200 border-l-[3px] border-l-amber-400'
                                          : 'bg-white hover:bg-gray-50 border-gray-200/80';
                                      return (
                                        <td key={pg.key} className="p-1 border-l border-gray-100">
                                          <button
                                            type="button"
                                            data-cell-btn={`${row.ticker}-${pg.key}`}
                                            onClick={() =>
                                              triggerCellDrilldown(row.ticker, row.companyName, row.industry, pg.modelId, cell, row.variants)
                                            }
                                            className={`w-full px-2 py-1.5 rounded-lg border text-center transition cursor-pointer ${accentClass} ${
                                              isBestOverall ? 'ring-1 ring-blue-600 bg-blue-50/25' : ''
                                            }`}
                                            title={`Lợi nhuận: ${cell.strategyReturn >= 0 ? '+' : ''}${cell.strategyReturn}% | Sharpe: ${cell.sharpeRatio} | Precision: ${cell.precision ?? 0}% | Win Rate: ${cell.winRate}% | p_trend=${cell.trendPValue ?? 1}`}
                                          >
                                            <div
                                              className={`font-mono font-bold text-xs tabular-nums ${
                                                cell.strategyReturn >= 0 ? 'text-emerald-700' : 'text-rose-600'
                                              }`}
                                            >
                                              {cell.strategyReturn >= 0 ? '+' : ''}{cell.strategyReturn}%
                                            </div>
                                            <div className="text-[10px] font-mono text-slate-500 mt-0.5">
                                              S {cell.sharpeRatio}
                                            </div>
                                          </button>
                                        </td>
                                      );
                                    })}

                                {/* Best Conclusion Column */}
                                <td className="py-2 px-3 border-l border-gray-200">
                                  {championCell && (
                                    <button
                                      type="button"
                                      onClick={() =>
                                        triggerCellDrilldown(
                                          row.ticker,
                                          row.companyName,
                                          row.industry,
                                          row.bestModelId,
                                          championCell,
                                          row.variants
                                        )
                                      }
                                      className="text-left group cursor-pointer"
                                    >
                                      <div className="font-bold text-blue-700 group-hover:underline font-mono text-[11px]">
                                        {championCell.paramLabel}
                                      </div>
                                      <div className="mt-1">
                                        <span
                                          className={`text-[10px] px-1.5 py-0.5 rounded font-semibold ${
                                            championCell.verdict === 'top'
                                              ? 'bg-emerald-100 text-emerald-800'
                                              : championCell.verdict === 'ok'
                                              ? 'bg-amber-100 text-amber-800'
                                              : 'bg-gray-100 text-gray-600'
                                          }`}
                                        >
                                          {championCell.verdict === 'top' ? 'Đạt kiểm định' : championCell.verdict === 'ok' ? 'Khả quan' : 'Chưa đạt'}
                                        </span>
                                      </div>
                                    </button>
                                  )}
                                </td>
                              </tr>
                            );
                          })}
                          {filteredMatrixRows.length === 0 && (
                            <tr>
                              <td colSpan={24} className="py-8 text-center text-gray-400">
                                Không có mã cổ phiếu nào khớp bộ lọc hiện tại.
                              </td>
                            </tr>
                          )}
                        </tbody>
                      </table>
                        );
                      })()}
                    </div>

                    {/* Matrix Pagination Footer */}
                    {filteredMatrixRows.length > 50 && (
                      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pt-2 text-xs text-gray-600">
                        <div>
                          Hiển thị <strong className="text-gray-900">{(matrixPage - 1) * 50 + 1}–{Math.min(matrixPage * 50, filteredMatrixRows.length)}</strong> trên tổng số <strong className="text-gray-900">{filteredMatrixRows.length}</strong> mã cổ phiếu
                        </div>
                        <div className="flex items-center gap-1.5">
                          <button
                            type="button"
                            disabled={matrixPage <= 1}
                            onClick={() => setMatrixPage((p) => Math.max(1, p - 1))}
                            className="px-3 py-1 rounded-lg border border-gray-200 bg-white hover:bg-gray-50 disabled:opacity-40 font-semibold"
                          >
                            Trang Trước
                          </button>
                          <span className="px-2.5 py-1 font-mono font-bold text-gray-800">
                            Trang {matrixPage} / {Math.ceil(filteredMatrixRows.length / 50)}
                          </span>
                          <button
                            type="button"
                            disabled={matrixPage >= Math.ceil(filteredMatrixRows.length / 50)}
                            onClick={() => setMatrixPage((p) => Math.min(Math.ceil(filteredMatrixRows.length / 50), p + 1))}
                            className="px-3 py-1 rounded-lg border border-gray-200 bg-white hover:bg-gray-50 disabled:opacity-40 font-semibold"
                          >
                            Trang Sau
                          </button>
                        </div>
                      </div>
                    )}
                  </div>
                )}

            {/* DRILLDOWN VISUALIZATION & STATISTICAL AUDIT MODAL */}
            {selectedCell && (
              <div
                role="dialog"
                aria-modal="true"
                aria-label={`Chi tiết ${selectedCell.ticker} - ${selectedCell.modelName}`}
                onClick={(e) => {
                  if (e.target === e.currentTarget) setSelectedCell(null);
                }}
                className="fixed inset-0 z-[100] bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4 overflow-y-auto"
              >
                <div className="bg-white rounded-2xl border border-gray-200 shadow-xl max-w-5xl w-full max-h-[92vh] overflow-y-auto p-6 space-y-5">
                  {/* Modal Header */}
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-gray-200 pb-4">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xl font-semibold text-gray-900">{selectedCell.ticker}</span>
                        <span className="text-sm font-bold text-gray-600">{selectedCell.companyName}</span>
                        <span className="text-[11px] px-2 py-0.5 rounded-full bg-gray-100 text-gray-600 font-semibold">
                          {selectedCell.industry}
                        </span>
                        <span
                          className={`text-xs px-2.5 py-0.5 rounded-full font-bold ${
                            selectedCell.cell.verdict === 'top'
                              ? 'bg-emerald-100 text-emerald-800'
                              : selectedCell.cell.verdict === 'ok'
                              ? 'bg-amber-100 text-amber-800'
                              : 'bg-rose-100 text-rose-800'
                          }`}
                        >
                          {selectedCell.cell.verdictLabel}
                        </span>
                      </div>
                      <p className="text-xs text-gray-500 mt-1">
                        Chỉ báo: <strong className="text-gray-900">{selectedCell.modelName}</strong> — Bộ tham số:{' '}
                        <strong className="font-mono text-blue-700">{selectedCell.cell.paramLabel}</strong> ({selectedCell.cell.paramRegime})
                      </p>
                    </div>

                    <div className="flex items-center gap-2 shrink-0">
                      <button
                        onClick={() => {
                          const targetTicker = selectedCell.ticker;
                          const targetModel = selectedCell.modelId;
                          const targetParams = selectedCell.cell.params || DEFAULT_STRATEGY_PARAMS[targetModel] || {};
                          setSelectedTicker(targetTicker);
                          setSelectedStrategyId(targetModel);
                          setModelParams(targetParams);
                          triggerBacktest(targetTicker, targetModel, targetParams);
                          setSelectedCell(null);
                          handleSelectQuantTab('backtest');
                        }}
                        className="px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-xl text-xs font-bold flex items-center gap-1.5"
                      >
                        <Play className="w-3.5 h-3.5 fill-current" />
                        <span>Mở trên biểu đồ</span>
                      </button>
                      <button
                        type="button"
                        aria-label="Đóng chi tiết"
                        onClick={() => setSelectedCell(null)}
                        className="p-2 rounded-xl bg-gray-100 hover:bg-gray-200 text-gray-600"
                      >
                        <X className="w-4 h-4" />
                      </button>
                    </div>
                  </div>

                  {/* Quick Parameter Variant Switcher */}
                  {selectedCell.allModelVariants.length > 1 && (
                    <div className="flex flex-wrap items-center gap-2 bg-gray-50 p-2.5 rounded-xl border border-gray-200 text-xs">
                      <span className="font-bold text-gray-500 uppercase text-[11px] px-1">Đổi Bộ Tham Số:</span>
                      {selectedCell.allModelVariants.map((v: any) => (
                        <button
                          key={v.paramKey}
                          onClick={() => {
                            const row = matrixData?.rows?.find((r: any) => r.ticker === selectedCell.ticker);
                            triggerCellDrilldown(
                              selectedCell.ticker,
                              selectedCell.companyName,
                              selectedCell.industry,
                              selectedCell.modelId,
                              v,
                              row?.variants || {}
                            );
                          }}
                          className={`px-3 py-1 rounded-lg font-mono font-bold border transition ${
                            selectedCell.cell.paramKey === v.paramKey
                              ? 'bg-blue-600 text-white border-blue-600'
                              : 'bg-white text-gray-700 border-gray-200 hover:bg-gray-100'
                          }`}
                        >
                          {v.paramLabel} ({v.strategyReturn >= 0 ? '+' : ''}{v.strategyReturn}%)
                        </button>
                      ))}
                    </div>
                  )}

                  {/* Statistical Validation Checklist for this specific cell */}
                  <div className="bg-slate-50 rounded-2xl p-4 border border-slate-200 space-y-3">
                    <div className="flex items-center justify-between">
                      <h5 className="text-xs font-bold text-gray-900 flex items-center gap-1.5">
                        <ShieldCheck className="w-4 h-4 text-blue-600" />
                        <span>Kết quả kiểm định định lượng</span>
                      </h5>
                      <span className="text-xs font-bold text-blue-700 font-mono">
                        {selectedCell.cell.isTrendSig ? 'Welch p_trend < 0.05 (Đạt 95%)' : `p_trend = ${selectedCell.cell.trendPValue ?? selectedCell.cell.pValue}`}
                      </span>
                    </div>

                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-xs">
                      <div
                        className="bg-white p-2.5 rounded-xl border border-gray-200 cursor-help"
                        title="Lợi nhuận chiến lược sau phí & thuế 0.40%/vòng (khớp ATO phiên kế tiếp, ràng buộc T+2) so với mua và nắm giữ cổ phiếu (Buy & Hold)."
                      >
                        <div className="text-gray-500 text-[11px]">Lợi nhuận chiến lược</div>
                        <div className={`text-base font-semibold font-mono ${selectedCell.cell.strategyReturn >= 0 ? 'text-emerald-700' : 'text-rose-700'}`}>
                          {selectedCell.cell.strategyReturn >= 0 ? '+' : ''}{selectedCell.cell.strategyReturn}%
                        </div>
                        <div className="text-[10px] text-gray-500">
                          Alpha: <strong className={selectedCell.cell.alpha >= 0 ? 'text-emerald-700' : 'text-rose-600'}>
                            {selectedCell.cell.alpha >= 0 ? '+' : ''}{selectedCell.cell.alpha}%
                          </strong>
                        </div>
                      </div>

                      <div
                        className="bg-white p-2.5 rounded-xl border border-gray-200 cursor-help"
                        title="Kiểm định Welch t-test so sánh lợi nhuận ngày khi giữ cổ phiếu vs lúc đứng ngoài cầm tiền (p < 0.05 là đạt)."
                      >
                        <div className="text-gray-500 text-[11px]">Kiểm định xu hướng</div>
                        <div className="text-base font-semibold font-mono text-gray-900">
                          p = {selectedCell.cell.trendPValue ?? selectedCell.cell.pValue}
                        </div>
                        <div className={`text-[10px] font-semibold ${selectedCell.cell.isTrendSig ? 'text-emerald-600' : 'text-gray-500'}`}>
                          Giữ {selectedCell.cell.trendMeanInPct ?? 0}% vs Ngoài {selectedCell.cell.trendMeanOutPct ?? 0}%/ngày
                        </div>
                      </div>

                      <div
                        className="bg-white p-2.5 rounded-xl border border-gray-200 cursor-help"
                        title="Chỉ số Sharpe (lợi nhuận vượt tiết kiệm trên mỗi đơn vị rủi ro) và mức sụt giảm vốn tối đa (MDD)."
                      >
                        <div className="text-gray-500 text-[11px]">Sharpe &amp; Sụt Vốn (MDD)</div>
                        <div className="text-base font-semibold font-mono text-gray-900">
                          Sharpe {selectedCell.cell.sharpeRatio}
                        </div>
                        <div className="text-[10px] text-rose-600 font-semibold">
                          Sụt tối đa: -{selectedCell.cell.maxDrawdown}%
                        </div>
                      </div>

                      <div
                        className="bg-white p-2.5 rounded-xl border border-gray-200 cursor-help"
                        title="Tỷ lệ phần trăm các vòng lệnh khép kín có lãi trên tổng số lệnh thực tế."
                      >
                        <div className="text-gray-500 text-[11px]">Tỷ lệ thắng (Win Rate)</div>
                        <div className="text-base font-semibold font-mono text-gray-900">
                          {selectedCell.cell.winRate}%
                        </div>
                        <div className="text-[10px] text-gray-500">
                          Tổng số vòng lệnh: <strong>{selectedCell.cell.totalTrades} lệnh</strong>
                        </div>
                      </div>
                    </div>

                    {selectedCell.cell.evalSessions !== undefined && (
                      <div className="bg-white p-3 rounded-xl border border-gray-200 space-y-2">
                        <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                          <span className="font-bold text-gray-800">
                            Đánh giá phân loại theo phiên ({selectedCell.cell.evalSessions} phiên)
                          </span>
                          <span className="font-mono text-[10px] text-gray-500">
                            TP {selectedCell.cell.tp} · FP {selectedCell.cell.fp} · TN {selectedCell.cell.tn} · FN {selectedCell.cell.fn}
                          </span>
                        </div>
                        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs font-mono">
                          <div className="bg-slate-50 px-2.5 py-1.5 rounded-lg border border-gray-100 flex items-center justify-between">
                            <span className="text-[11px] font-sans text-gray-500">Accuracy</span>
                            <span className="font-bold text-gray-900">{selectedCell.cell.accuracy}%</span>
                          </div>
                          <div className="bg-slate-50 px-2.5 py-1.5 rounded-lg border border-gray-100 flex items-center justify-between">
                            <span className="text-[11px] font-sans text-gray-500">Precision</span>
                            <span className="font-bold text-gray-900">{selectedCell.cell.precision}%</span>
                          </div>
                          <div className="bg-slate-50 px-2.5 py-1.5 rounded-lg border border-gray-100 flex items-center justify-between">
                            <span className="text-[11px] font-sans text-gray-500">Recall</span>
                            <span className="font-bold text-gray-900">{selectedCell.cell.recall}%</span>
                          </div>
                          <div className="bg-slate-50 px-2.5 py-1.5 rounded-lg border border-gray-100 flex items-center justify-between">
                            <span className="text-[11px] font-sans text-gray-500">F1-Score</span>
                            <span className="font-bold text-gray-900">{selectedCell.cell.f1Score}%</span>
                          </div>
                        </div>
                      </div>
                    )}

                    <div className="bg-blue-50/80 border border-blue-200 rounded-xl p-3 text-xs text-blue-950">
                      <strong>Kết luận kiểm định: </strong>
                      {selectedCell.cell.verdict === 'top'
                        ? `Tổ hợp ${selectedCell.ticker} × ${selectedCell.cell.paramLabel} ĐẠT CHUẨN: Welch t-test xác nhận nắm giữ lãi hơn đứng ngoài rõ rệt (${selectedCell.cell.trendMeanInPct ?? 0}% vs ${selectedCell.cell.trendMeanOutPct ?? 0}%/phiên, p_trend = ${selectedCell.cell.trendPValue ?? selectedCell.cell.pValue} < 0.05), Lợi nhuận ${selectedCell.cell.strategyReturn >= 0 ? '+' : ''}${selectedCell.cell.strategyReturn}% và Sharpe ${selectedCell.cell.sharpeRatio} ≥ 0.4.`
                        : selectedCell.cell.verdict === 'ok'
                        ? `Tổ hợp ${selectedCell.ticker} × ${selectedCell.cell.paramLabel} ở mức KHẢ QUAN: có dấu hiệu bắt nhịp hoặc lợi thế (p_trend = ${selectedCell.cell.trendPValue ?? selectedCell.cell.pValue}, Alpha ${selectedCell.cell.alpha >= 0 ? '+' : ''}${selectedCell.cell.alpha}%, Sharpe = ${selectedCell.cell.sharpeRatio}) nhưng chưa hội tụ đồng thời p_trend < 0.05 và Sharpe ≥ 0.4.`
                        : `Tổ hợp ${selectedCell.ticker} × ${selectedCell.cell.paramLabel} CHƯA ĐẠT: chưa chứng minh được lợi thế thống kê đủ mạnh (p_trend = ${selectedCell.cell.trendPValue ?? selectedCell.cell.pValue}, Lợi nhuận ${selectedCell.cell.strategyReturn}%). Khuyến nghị thử chỉ báo hoặc tham số khác cho ${selectedCell.ticker}.`}
                    </div>
                  </div>

                  {/* Full-width Price & Signal Chart in Drilldown (Equity Curve removed per user request) */}
                  {drilldownLoading ? (
                    <div className="py-12 text-center text-xs text-gray-500">
                      <RefreshCw className="w-6 h-6 text-blue-600 animate-spin mx-auto mb-2" />
                      Đang dựng đồ thị giá, đường chỉ báo và nhật ký giao dịch cho {selectedCell.ticker}...
                    </div>
                  ) : drilldownData?.candlesticks ? (
                    <div className="space-y-4">
                      <div className="bg-white p-4 rounded-2xl border border-gray-200 space-y-2.5">
                        <div className="text-xs font-bold text-gray-800 flex items-center justify-between gap-2">
                          <span>
                            Đồ Thị Giá {selectedCell.ticker} &amp; Tín Hiệu ({selectedCell.cell.paramLabel}
                            {selectedCell.modelId !== 'rsi_pullback' && drilldownData.indicator1Name
                              ? ` · ${drilldownData.indicator1Name} / ${drilldownData.indicator2Name}`
                              : ''}
                            )
                          </span>
                          <button
                            type="button"
                            onClick={() => setShowRiskExitsOnChart((v) => !v)}
                            className={`px-2 py-0.5 rounded-lg border text-[10px] font-bold transition shrink-0 ${
                              showRiskExitsOnChart
                                ? 'bg-blue-600 text-white border-blue-600'
                                : 'bg-gray-50 text-gray-600 border-gray-200 hover:bg-gray-100'
                            }`}
                          >
                            {showRiskExitsOnChart ? 'Đang hiện Cắt lỗ / Chốt lời' : '+ Hiện Cắt lỗ/Chốt lời'}
                          </button>
                        </div>
                        <div className="flex flex-wrap items-center gap-3 text-[10px] font-bold text-gray-600">
                          <span className="text-emerald-700">▲ MUA (Chỉ báo)</span>
                          <span className="text-rose-600">▼ BÁN (Chỉ báo)</span>
                          {showRiskExitsOnChart && (
                            <span>· <span className="text-rose-600">● Cắt lỗ</span> · <span className="text-amber-600">● Chốt lời</span> · <span className="text-violet-600">● Trailing</span></span>
                          )}
                          <span className="text-gray-400 font-normal ml-auto">{drilldownData.candlesticks.length} phiên</span>
                        </div>
                        {(() => {
                          const modalCandles =
                            drilldownData.candlesticks.length > 260
                              ? drilldownData.candlesticks.filter(
                                  (c: any, idx: number) =>
                                    idx % Math.ceil(drilldownData.candlesticks.length / 220) === 0 ||
                                    c.signal ||
                                    idx === drilldownData.candlesticks.length - 1
                                )
                              : drilldownData.candlesticks;
                          const modalOs = Number(selectedCell.cell.params?.oversold ?? 30);
                          const modalOb = Number(selectedCell.cell.params?.overbought ?? 70);
                          const modalPeriod = Number(selectedCell.cell.params?.period ?? 14);
                          return (
                            <div className="h-80 w-full">
                              <ResponsiveContainer width="100%" height="100%">
                                <ComposedChart
                                  data={modalCandles}
                                  margin={{ top: 28, right: 20, left: -10, bottom: 24 }}
                                >
                                  <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                                  <XAxis dataKey="date" tick={{ fontSize: 10, fill: '#64748b' }} minTickGap={30} />
                                  <YAxis yAxisId="price" domain={['auto', 'auto']} tick={{ fontSize: 10, fill: '#64748b' }} tickFormatter={(v) => `${(v / 1000).toFixed(0)}k`} />
                                  <YAxis
                                    yAxisId="rsi"
                                    orientation="right"
                                    domain={[0, 100]}
                                    ticks={[0, modalOs, 50, modalOb, 100]}
                                    hide={selectedCell.modelId !== 'rsi_pullback'}
                                    width={30}
                                    tick={{ fontSize: 10, fill: '#2563eb' }}
                                    tickLine={false}
                                    axisLine={false}
                                  />
                                  <Tooltip
                                    contentStyle={{ fontSize: '11px', borderRadius: '10px' }}
                                    formatter={(v: any, name: any) => [
                                      selectedCell.modelId === 'rsi_pullback' && String(name).startsWith('RSI')
                                        ? `${Number(v).toFixed(1)} điểm`
                                        : `${Number(v).toLocaleString('vi-VN')} đ`,
                                      name
                                    ]}
                                    labelFormatter={(lbl, payload) => {
                                      const item = payload?.[0]?.payload;
                                      if (item?.signal === 'BUY') return `${lbl} · [▲ MUA: ${item.signalText || 'Vào lệnh'}]`;
                                      if (item?.signal === 'SELL') {
                                        const meta = getExitVisualMeta(item.signalText);
                                        return `${lbl} · [${meta.category}: ${item.signalText || 'Thoát lệnh'}]`;
                                      }
                                      return `Ngày ${lbl}`;
                                    }}
                                  />
                                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                                  {selectedCell.modelId === 'rsi_pullback' && (
                                    <>
                                      <ReferenceArea yAxisId="rsi" y1={0} y2={modalOs} fill="#10b981" fillOpacity={0.05} />
                                      <ReferenceArea yAxisId="rsi" y1={modalOb} y2={100} fill="#f43f5e" fillOpacity={0.05} />
                                      <ReferenceLine yAxisId="rsi" y={modalOb} stroke="#f59e0b" strokeDasharray="4 4" strokeWidth={1.3} label={{ value: `Quá mua ${modalOb}`, position: 'insideTopRight', fill: '#d97706', fontSize: 10, fontWeight: 700 }} />
                                      <ReferenceLine yAxisId="rsi" y={modalOs} stroke="#10b981" strokeDasharray="4 4" strokeWidth={1.3} label={{ value: `Quá bán ${modalOs}`, position: 'insideBottomRight', fill: '#059669', fontSize: 10, fontWeight: 700 }} />
                                    </>
                                  )}
                                  <Line
                                    yAxisId="price"
                                    type="monotone"
                                    dataKey="close"
                                    name="Giá Đóng Cửa"
                                    stroke="#0f172a"
                                    strokeWidth={2}
                                    dot={(props: any) =>
                                      renderPriceSignalMarker(props.cx, props.cy, props.payload, `modal-${props.index ?? 0}`)
                                    }
                                  />
                                  {selectedCell.modelId === 'rsi_pullback' ? (
                                    <Line yAxisId="rsi" type="monotone" dataKey="ind1" name={`RSI(${modalPeriod})`} stroke="#2563eb" strokeWidth={1.8} strokeOpacity={0.85} dot={false} />
                                  ) : (
                                    <>
                                      <Line yAxisId="price" type="monotone" dataKey="ind1" name={drilldownData.indicator1Name} stroke="#10b981" strokeWidth={1.6} dot={false} />
                                      <Line yAxisId="price" type="monotone" dataKey="ind2" name={drilldownData.indicator2Name} stroke="#f59e0b" strokeWidth={1.6} dot={false} />
                                    </>
                                  )}
                                </ComposedChart>
                              </ResponsiveContainer>
                            </div>
                          );
                        })()}
                      </div>

                      {/* Recent Trades Log inside Modal */}
                      {drilldownData.trades && drilldownData.trades.length > 0 && (
                        <div className="bg-white p-4 rounded-2xl border border-gray-200">
                          <div className="text-xs font-bold text-gray-800 mb-2">
                            Nhật Ký Giao Dịch Gần Nhất ({drilldownData.trades.length} lệnh)
                          </div>
                          <div className="overflow-x-auto max-h-48 overflow-y-auto">
                            <table className="w-full text-left text-xs">
                              <thead className="bg-gray-50 text-gray-500 font-bold border-b border-gray-200">
                                <tr>
                                  <th className="py-2 px-2">Ngày Mua</th>
                                  <th className="py-2 px-2 text-right">Giá Mua</th>
                                  <th className="py-2 px-2">Ngày Bán</th>
                                  <th className="py-2 px-2 text-right">Giá Bán</th>
                                  <th className="py-2 px-2 text-right">Lợi Nhuận</th>
                                  <th className="py-2 px-2">Lý Do Thoát Lệnh</th>
                                </tr>
                              </thead>
                              <tbody className="divide-y divide-gray-100">
                                {[...drilldownData.trades].reverse().slice(0, 8).map((t: any, idx: number) => (
                                  <tr key={idx}>
                                    <td className="py-1.5 px-2 font-mono">{t.entryDate}</td>
                                    <td className="py-1.5 px-2 text-right font-mono">{Number(t.entryPrice).toLocaleString('vi-VN')}</td>
                                    <td className="py-1.5 px-2 font-mono">{t.exitDate}</td>
                                    <td className="py-1.5 px-2 text-right font-mono">{Number(t.exitPrice).toLocaleString('vi-VN')}</td>
                                    <td className={`py-1.5 px-2 text-right font-mono font-bold ${t.returnPct >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                                      {t.returnPct >= 0 ? '+' : ''}{t.returnPct}%
                                    </td>
                                    <td className="py-1.5 px-2">
                                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${getExitVisualMeta(t.exitReason).pillClass}`}>
                                        {t.exitReason}
                                      </span>
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        </div>
                      )}
                    </div>
                  ) : null}
                </div>
              </div>
            )}
          </div>
        )}

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* TAB III: MARKET SIGNAL SCREENER                                     */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {activeTab === 'screener' && (
          <div className="space-y-5">
            <div className="bg-white rounded-2xl p-5 border border-gray-200 shadow-sm space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-gray-100 pb-3">
                <div className="flex flex-wrap items-center gap-2.5">
                  <h4 className="text-sm font-bold text-gray-900">
                    Quét tín hiệu thị trường
                  </h4>
                  <span className="font-mono px-2 py-0.5 rounded-md bg-blue-50 text-blue-700 border border-blue-200/80 font-medium text-[11px]">
                    {SCREENER_PARAM_LABEL[screenerModelId] || screenerModelId}
                  </span>
                  {screenerRange?.startDate && (
                    <span className="font-mono px-2 py-0.5 rounded-md bg-gray-100 text-gray-600 font-medium text-[11px]">
                      {screenerRange.startDate} → {screenerRange.endDate}
                    </span>
                  )}
                </div>
                  <button
                    type="button"
                    onClick={() => triggerScreener(screenerModelId, screenerBasket, screenerTimeframe, screenerCustomStart, screenerCustomEnd)}
                    disabled={screenerLoading}
                    className="px-3.5 py-1.5 bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold rounded-xl transition shadow-xs flex items-center gap-1.5 shrink-0 cursor-pointer"
                  >
                    <Play className="w-3.5 h-3.5 fill-current" />
                    <span>
                      {screenerLoading
                        ? 'Đang quét...'
                        : `Quét lại (${screenerBasket.startsWith('IND:') ? screenerBasket.slice(4) : screenerBasket})`}
                    </span>
                  </button>
                </div>

                {/* Compact Screener Control Bar: Model + Clean Scope + Timeframe (Presets + Custom) */}
                <div className="bg-gray-50/80 p-3.5 rounded-2xl border border-gray-200 space-y-2.5">
                  <div className="flex flex-col xl:flex-row xl:items-center justify-between gap-2.5">
                    <div className="flex flex-wrap items-center gap-2">
                      {/* Model Dropdown */}
                      <div className="flex items-center gap-1.5">
                        <span className="text-xs font-medium text-gray-500">Chỉ báo:</span>
                        <select
                          value={screenerModelId}
                          onChange={(e) => {
                            setScreenerModelId(e.target.value);
                            triggerScreener(e.target.value, screenerBasket, screenerTimeframe, screenerCustomStart, screenerCustomEnd);
                          }}
                          className="px-2.5 py-1.5 text-xs bg-white border border-gray-200 rounded-xl font-semibold text-gray-800 focus:outline-none focus:border-blue-500"
                        >
                          <optgroup label="Nhóm Kinh Điển">
                            <option value="ma_cross">MA Crossover (5/20)</option>
                            <option value="rsi_pullback">RSI(14) Đảo chiều</option>
                            <option value="bollinger_bands">Bollinger Bands</option>
                          </optgroup>
                          <optgroup label="Nhóm Dòng Tiền &amp; Thích Nghi">
                            <option value="mfi_nonlinear">MFI × Nén biến động</option>
                            <option value="vwap_keltner_breakout">VWAP × Keltner</option>
                          </optgroup>
                        </select>
                      </div>

                      {/* Clean Market Scope Dropdown (21 industries owned by single Phân loại Ngành filter below) */}
                      <div className="flex items-center gap-1.5">
                        <span className="text-xs font-medium text-gray-500">Phạm vi:</span>
                        <select
                          value={screenerBasket}
                          onChange={(e) => {
                            const val = e.target.value;
                            if (!val.startsWith('IND:')) screenerPrevBasketRef.current = val;
                            setScreenerBasket(val);
                            triggerScreener(screenerModelId, val, screenerTimeframe, screenerCustomStart, screenerCustomEnd);
                          }}
                          className="px-2.5 py-1.5 text-xs bg-white border border-gray-200 rounded-xl font-semibold text-gray-800 focus:outline-none focus:border-blue-500 max-w-[240px]"
                        >
                          <option value="VN30">VN30 (30 Mã)</option>
                          <option value="HNX30">HNX30 (30 Mã)</option>
                          <option value="HOSE">Sàn HOSE (769 Mã)</option>
                          <option value="ALL">Toàn Thị Trường (1.122 Mã)</option>
                          <option value="TOP50">Top 50 Dẫn Dắt</option>
                          {screenerBasket.startsWith('IND:') && (
                            <option value={screenerBasket}>Theo ngành: {screenerBasket.slice(4)}</option>
                          )}
                        </select>
                      </div>

                      {/* Custom quick ticker input */}
                      <div className="flex items-center gap-1">
                        <input
                          type="text"
                          value={customScreenerInput}
                          onChange={(e) => setCustomScreenerInput(e.target.value.toUpperCase())}
                          onKeyDown={(e) => {
                            if (e.key === 'Enter' && customScreenerInput.trim()) {
                              const val = customScreenerInput.trim();
                              setScreenerBasket(val);
                              triggerScreener(screenerModelId, val, screenerTimeframe, screenerCustomStart, screenerCustomEnd);
                            }
                          }}
                          placeholder="VD: HPG, FPT"
                          className="w-32 px-2.5 py-1.5 text-xs bg-white border border-gray-200 rounded-xl focus:outline-none focus:border-blue-500 font-mono font-bold"
                        />
                        {customScreenerInput.trim() && (
                          <button
                            type="button"
                            onClick={() => {
                              const val = customScreenerInput.trim();
                              setScreenerBasket(val);
                              triggerScreener(screenerModelId, val, screenerTimeframe, screenerCustomStart, screenerCustomEnd);
                            }}
                            className="px-2.5 py-1.5 bg-blue-600 text-white rounded-xl text-xs font-bold cursor-pointer"
                          >
                            Quét
                          </button>
                        )}
                      </div>
                    </div>

                    {/* Timeframe Selector (Presets + Custom Date Range) */}
                    <div className="flex items-center gap-1.5 shrink-0 self-start xl:self-auto">
                      <span className="text-xs font-medium text-gray-500">Kỳ:</span>
                      <div className="flex items-center gap-1 bg-white p-0.5 rounded-xl border border-gray-200 text-xs font-semibold">
                        {([
                          { id: '6m', label: '6 Tháng' },
                          { id: '1y', label: '1 Năm' },
                          { id: '3y', label: '3 Năm' },
                          { id: 'all', label: 'Toàn Bộ' },
                          { id: 'custom', label: 'Tùy chọn' }
                        ] as const).map((tf) => (
                          <button
                            key={tf.id}
                            type="button"
                            onClick={() => {
                              setScreenerTimeframe(tf.id);
                              if (tf.id !== 'custom') {
                                triggerScreener(screenerModelId, screenerBasket, tf.id);
                              }
                            }}
                            className={`px-2.5 py-1 rounded-lg text-xs transition inline-flex items-center gap-1 cursor-pointer ${
                              screenerTimeframe === tf.id
                                ? 'bg-blue-600 text-white font-bold shadow-xs'
                                : 'text-gray-600 hover:text-gray-900'
                            }`}
                          >
                            {tf.id === 'custom' && <Calendar className="w-3 h-3" />}
                            <span>{tf.label}</span>
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>

                  {/* Custom Date Range Strip for Screener */}
                  {screenerTimeframe === 'custom' && (
                    <div className="pt-2.5 border-t border-gray-200/80 flex flex-wrap items-center justify-between gap-2.5 text-xs">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-gray-600 font-medium">Khoảng thời gian:</span>
                        <input
                          type="date"
                          aria-label="Ngày bắt đầu quét tín hiệu"
                          value={screenerCustomStart}
                          max={screenerCustomEnd}
                          onChange={(e) => setScreenerCustomStart(e.target.value)}
                          className="font-mono text-xs font-medium text-gray-800 bg-white px-2 py-1 rounded-lg border border-gray-200 focus:outline-none focus:border-blue-500"
                        />
                        <span className="text-gray-400">→</span>
                        <input
                          type="date"
                          aria-label="Ngày kết thúc quét tín hiệu"
                          value={screenerCustomEnd}
                          min={screenerCustomStart}
                          onChange={(e) => setScreenerCustomEnd(e.target.value)}
                          className="font-mono text-xs font-medium text-blue-700 bg-white px-2 py-1 rounded-lg border border-blue-200 focus:outline-none focus:border-blue-500"
                        />
                        <button
                          type="button"
                          disabled={screenerLoading}
                          onClick={() => triggerScreener(screenerModelId, screenerBasket, 'custom', screenerCustomStart, screenerCustomEnd)}
                          className="px-3 py-1 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-semibold transition-colors cursor-pointer"
                        >
                          Áp dụng
                        </button>
                      </div>
                      <div className="flex flex-wrap items-center gap-1">
                        <span className="text-[11px] text-gray-400 mr-0.5">Chu kỳ nhanh:</span>
                        {QUICK_CYCLES.map((c) => (
                          <button
                            key={c.label}
                            type="button"
                            onClick={() => {
                              setScreenerCustomStart(c.start);
                              setScreenerCustomEnd(c.end);
                              triggerScreener(screenerModelId, screenerBasket, 'custom', c.start, c.end);
                            }}
                            className={`px-2 py-0.5 rounded-md text-[11px] border transition-colors cursor-pointer ${
                              screenerCustomStart === c.start && screenerCustomEnd === c.end
                                ? 'bg-blue-50 text-blue-700 border-blue-200 font-semibold'
                                : 'bg-white text-gray-600 border-gray-200 hover:bg-gray-50'
                            }`}
                          >
                            {c.label}
                          </button>
                        ))}
                      </div>
                    </div>
                  )}
                </div>

                {/* TOP MODEL VALIDATION DISTRIBUTION BAR + 4 ACTIONABLE SIGNAL CARDS BELOW */}
                {(() => {
                  const total = screenerData.length;
                  const topCount = screenerData.filter((i: any) => i.verdict === 'top').length;
                  const okCount = screenerData.filter((i: any) => i.verdict === 'ok').length;
                  const noTradeCount = screenerData.filter(
                    (i: any) => i.verdict !== 'top' && i.verdict !== 'ok' && Number(i.totalTrades ?? 0) === 0
                  ).length;
                  const poorCount = screenerData.filter(
                    (i: any) => i.verdict !== 'top' && i.verdict !== 'ok' && Number(i.totalTrades ?? 0) > 0
                  ).length;

                  const validationSegments = [
                    {
                      id: 'top' as const,
                      label: 'Đạt chuẩn (p < 0.05, Lãi & S ≥ 0.4)',
                      shortLabel: 'Đạt chuẩn',
                      count: topCount,
                      barClass: 'bg-emerald-500 hover:bg-emerald-600 text-white',
                      dotClass: 'bg-emerald-500',
                      activePill: 'bg-emerald-100 border-emerald-500 text-emerald-900 font-bold ring-1 ring-emerald-500',
                      idlePill: 'bg-white border-emerald-200 text-emerald-800 hover:bg-emerald-50',
                      tip: 'Chiến lược chỉ báo vượt kiểm định xu hướng Welch (p < 0.05), có lãi ròng > 0%, Sharpe ≥ 0.4 và ≥ 2 lệnh. Bấm để lọc danh sách.'
                    },
                    {
                      id: 'ok' as const,
                      label: 'Khả quan',
                      shortLabel: 'Khả quan',
                      count: okCount,
                      barClass: 'bg-amber-400 hover:bg-amber-500 text-slate-900',
                      dotClass: 'bg-amber-400',
                      activePill: 'bg-amber-100 border-amber-500 text-amber-900 font-bold ring-1 ring-amber-500',
                      idlePill: 'bg-white border-amber-200 text-amber-800 hover:bg-amber-50',
                      tip: 'Chiến lược chỉ báo có lãi ròng > 0%, Sharpe > 0 và có dấu hiệu bắt nhịp hoặc Alpha dương. Bấm để lọc danh sách.'
                    },
                    {
                      id: 'no_trades' as const,
                      label: 'Chưa có lệnh',
                      shortLabel: 'Chưa lệnh',
                      count: noTradeCount,
                      barClass: 'bg-slate-400 hover:bg-slate-500 text-white',
                      dotClass: 'bg-slate-400',
                      activePill: 'bg-slate-100 border-slate-500 text-slate-900 font-bold ring-1 ring-slate-500',
                      idlePill: 'bg-white border-slate-200 text-slate-700 hover:bg-slate-50',
                      tip: 'Chỉ báo chưa phát sinh vòng lệnh khép kín nào trong khung thời gian đã chọn. Bấm để lọc danh sách.'
                    },
                    {
                      id: 'poor' as const,
                      label: 'Chưa đạt',
                      shortLabel: 'Chưa đạt',
                      count: poorCount,
                      barClass: 'bg-rose-500 hover:bg-rose-600 text-white',
                      dotClass: 'bg-rose-500',
                      activePill: 'bg-rose-100 border-rose-500 text-rose-900 font-bold ring-1 ring-rose-500',
                      idlePill: 'bg-white border-rose-200 text-rose-800 hover:bg-rose-50',
                      tip: 'Chưa chứng minh được lợi thế thống kê hoặc lỗ ròng/Sharpe âm trên cổ phiếu này. Bấm để lọc danh sách.'
                    }
                  ];

                  const buyItems = screenerData.filter((i: any) => i.latestSignal?.startsWith('MUA'));
                  const buyCount = buyItems.length;
                  const verifiedBuyCount = buyItems.filter((i: any) => i.verdict === 'top' || i.verdict === 'ok').length;
                  const holdCount = screenerData.filter(
                    (i: any) => !i.latestSignal?.startsWith('MUA') && !i.latestSignal?.startsWith('BÁN')
                  ).length;
                  const sellItems = screenerData.filter((i: any) => i.latestSignal?.startsWith('BÁN'));
                  const sellCount = sellItems.length;
                  const verifiedSellCount = sellItems.filter((i: any) => i.verdict === 'top' || i.verdict === 'ok').length;

                  const signalCards = [
                    {
                      id: 'BUY' as const,
                      label: 'Tín Hiệu MUA',
                      count: buyCount,
                      subNote: `${verifiedBuyCount}/${buyCount} mã đạt chuẩn hoặc khả quan`,
                      dotClass: 'bg-emerald-600',
                      activeCard: 'bg-emerald-50/60 border-emerald-500 border-l-[3px] border-l-emerald-600 ring-1 ring-emerald-500/30',
                      idleCard: 'bg-white border-gray-200 border-l-[3px] border-l-emerald-600 hover:bg-gray-50',
                      titleClass: 'text-gray-600',
                      valueClass: 'text-emerald-700',
                      tip: 'Toàn bộ cổ phiếu đang phát tín hiệu MUA trong 10 phiên gần nhất theo chỉ báo đang chọn. Nên ưu tiên các mã Đạt chuẩn / Khả quan.'
                    },
                    {
                      id: 'HOLD' as const,
                      label: 'Nắm giữ / Chờ xác nhận',
                      count: holdCount,
                      subNote: 'Chưa có điểm cắt mới trong 10 phiên',
                      dotClass: 'bg-gray-400',
                      activeCard: 'bg-gray-100 border-gray-500 border-l-[3px] border-l-gray-500 ring-1 ring-gray-400/40',
                      idleCard: 'bg-white border-gray-200 border-l-[3px] border-l-gray-300 hover:bg-gray-50',
                      titleClass: 'text-gray-600',
                      valueClass: 'text-gray-900',
                      tip: 'Các cổ phiếu đang trong trạng thái nắm giữ hoặc chờ điểm cắt xác nhận tiếp theo. Bấm để lọc danh sách.'
                    },
                    {
                      id: 'SELL' as const,
                      label: 'Tín hiệu Bán / Thoát',
                      count: sellCount,
                      subNote: `${verifiedSellCount}/${sellCount} mã đạt chuẩn hoặc khả quan`,
                      dotClass: 'bg-rose-500',
                      activeCard: 'bg-rose-50/60 border-rose-500 border-l-[3px] border-l-rose-600 ring-1 ring-rose-500/30',
                      idleCard: 'bg-white border-gray-200 border-l-[3px] border-l-rose-500 hover:bg-gray-50',
                      titleClass: 'text-gray-600',
                      valueClass: 'text-rose-600',
                      tip: 'Các cổ phiếu vừa kích hoạt tín hiệu BÁN hoặc thoát vị thế theo chỉ báo. Bấm để lọc danh sách.'
                    }
                  ];

                  const pct = (v: number) => (total > 0 ? ((v / total) * 100).toFixed(1) : '0.0');

                  return (
                    <div className="bg-gray-50/70 rounded-xl p-4 border border-gray-200 space-y-3">
                      <div className="flex items-center justify-between gap-2">
                        <div className="flex items-center gap-2 text-xs font-semibold text-gray-800">
                          <BarChart2 className="w-4 h-4 text-gray-400" />
                          <span>Phân bổ kiểm định ({total} mã)</span>
                        </div>
                      </div>

                      {/* Stacked Horizontal Validation Tier Distribution Bar */}
                      {total > 0 && (
                        <div className="space-y-2">
                          <div className="h-5 w-full rounded-lg overflow-hidden flex bg-gray-200">
                            {validationSegments.map((seg) =>
                              seg.count > 0 ? (
                                <button
                                  key={seg.id}
                                  type="button"
                                  onClick={() => {
                                    setScreenerVerdictBucket(screenerVerdictBucket === seg.id ? 'ALL' : seg.id);
                                    setScreenerPage(1);
                                  }}
                                  style={{ width: `${(seg.count / total) * 100}%` }}
                                  className={`h-full transition flex items-center justify-center text-[10px] font-semibold whitespace-nowrap px-1 ${seg.barClass} ${
                                    screenerVerdictBucket !== 'ALL' && screenerVerdictBucket !== seg.id ? 'opacity-45' : ''
                                  }`}
                                  title={`${seg.label}: ${seg.count} mã (${pct(seg.count)}%)`}
                                >
                                  {seg.count / total >= 0.09
                                    ? `${seg.shortLabel} (${pct(seg.count)}%)`
                                    : seg.count / total >= 0.045
                                    ? `${pct(seg.count)}%`
                                    : ''}
                                </button>
                              ) : null
                            )}
                          </div>

                          {/* Compact Interactive Legend for the 4 Validation Tiers */}
                          <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                            {validationSegments.map((seg) => (
                              <button
                                key={seg.id}
                                type="button"
                                onClick={() => {
                                  setScreenerVerdictBucket(screenerVerdictBucket === seg.id ? 'ALL' : seg.id);
                                  setScreenerPage(1);
                                }}
                                title={seg.tip}
                                className={`px-2.5 py-1 rounded-full border inline-flex items-center gap-1.5 transition ${
                                  screenerVerdictBucket === seg.id ? seg.activePill : seg.idlePill
                                }`}
                              >
                                <span className={`w-2 h-2 rounded-full shrink-0 ${seg.dotClass}`}></span>
                                <span>{seg.label}:</span>
                                <strong className="font-mono">{seg.count}</strong>
                                <span className="opacity-75">({pct(seg.count)}%)</span>
                              </button>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* 3 Actionable Trading Signal Cards Below */}
                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 text-xs pt-1">
                        {signalCards.map((card) => (
                          <button
                            key={card.id}
                            type="button"
                            onClick={() => {
                              setScreenerFilter(screenerFilter === card.id ? 'ALL' : card.id);
                              setScreenerPage(1);
                            }}
                            title={card.tip}
                            className={`p-3 rounded-xl border text-left transition cursor-help ${
                              screenerFilter === card.id ? card.activeCard : card.idleCard
                            }`}
                          >
                            <div className={`text-[11px] font-bold flex items-center gap-1.5 ${card.titleClass}`}>
                              <span className={`w-2.5 h-2.5 rounded-full shrink-0 ${card.dotClass}`}></span>
                              <span className="truncate">{card.label}</span>
                            </div>
                            <div className={`text-lg font-semibold mt-0.5 font-mono ${card.valueClass}`}>
                              {card.count} mã <span className="text-xs font-semibold opacity-80">({pct(card.count)}%)</span>
                            </div>
                            <div className="text-[11px] text-gray-500 mt-0.5 truncate">
                              {card.subNote}
                            </div>
                          </button>
                        ))}
                      </div>
                    </div>
                  );
                })()}

                {/* CLASSIFICATION & SORT TOOLBAR */}
                <div className="flex flex-col xl:flex-row xl:items-center justify-between gap-2.5 text-xs">
                  <div className="flex flex-wrap items-center gap-2 font-semibold">
                    <button
                      type="button"
                      onClick={() => {
                        setScreenerFilter('ALL');
                        setScreenerVerdictBucket('ALL');
                        setScreenerIndustryFilter('ALL');
                        setScreenerPage(1);
                        if (screenerBasket.startsWith('IND:')) {
                          const restore = screenerPrevBasketRef.current || 'VN30';
                          setScreenerBasket(restore);
                          triggerScreener(screenerModelId, restore, screenerTimeframe, screenerCustomStart, screenerCustomEnd);
                        }
                      }}
                      className={`px-2.5 py-1.5 rounded-xl border transition cursor-pointer ${
                        screenerFilter === 'ALL' &&
                        screenerVerdictBucket === 'ALL' &&
                        screenerIndustryFilter === 'ALL' &&
                        !screenerBasket.startsWith('IND:')
                          ? 'bg-gray-900 text-white border-gray-900 font-bold'
                          : 'bg-white text-gray-600 border-gray-200 hover:bg-gray-100'
                      }`}
                    >
                      Tất Cả ({screenerData.length})
                    </button>

                    {/* Signal Filter */}
                    <select
                      value={screenerFilter}
                      onChange={(e) => {
                        setScreenerFilter(e.target.value as any);
                        setScreenerPage(1);
                      }}
                      className="px-2.5 py-1.5 bg-gray-50 border border-gray-200 rounded-xl font-semibold text-gray-700 focus:outline-none"
                    >
                      <option value="ALL">Tín hiệu: Tất cả</option>
                      <option value="BUY">Tín hiệu MUA</option>
                      <option value="HOLD">Nắm Giữ / Trung lập</option>
                      <option value="SELL">Tín hiệu BÁN / Thoát</option>
                    </select>

                    {/* Validation Filter */}
                    <select
                      value={screenerVerdictBucket}
                      onChange={(e) => {
                        setScreenerVerdictBucket(e.target.value as any);
                        setScreenerPage(1);
                      }}
                      className="px-2.5 py-1.5 bg-gray-50 border border-gray-200 rounded-xl font-semibold text-gray-700 focus:outline-none"
                    >
                      <option value="ALL">Kiểm định: Tất cả</option>
                      <option value="top">Đạt chuẩn (p &lt; 0.05)</option>
                      <option value="ok">Khả quan</option>
                      <option value="no_trades">Chưa có lệnh</option>
                      <option value="poor">Chưa đạt</option>
                    </select>

                    {/* Unified 21-Industry Selector (all 21 DWH industries & groups) */}
                    <select
                      value={screenerBasket.startsWith('IND:') ? screenerBasket.slice(4) : screenerIndustryFilter}
                      onChange={(e) => {
                        const val = e.target.value;
                        if (val === 'ALL') {
                          setScreenerIndustryFilter('ALL');
                          setScreenerPage(1);
                          if (screenerBasket.startsWith('IND:')) {
                            const restore = screenerPrevBasketRef.current || 'VN30';
                            setScreenerBasket(restore);
                            triggerScreener(screenerModelId, restore, screenerTimeframe, screenerCustomStart, screenerCustomEnd);
                          }
                        } else if (val.startsWith('SCAN_IND:')) {
                          const indName = val.slice('SCAN_IND:'.length);
                          if (!screenerBasket.startsWith('IND:')) {
                            screenerPrevBasketRef.current = screenerBasket;
                          }
                          const nextBasket = `IND:${indName}`;
                          setScreenerBasket(nextBasket);
                          setScreenerIndustryFilter('ALL');
                          setScreenerPage(1);
                          triggerScreener(screenerModelId, nextBasket, screenerTimeframe, screenerCustomStart, screenerCustomEnd);
                        } else {
                          setScreenerIndustryFilter(val);
                          setScreenerPage(1);
                        }
                      }}
                      className="px-2.5 py-1.5 bg-gray-50 border border-gray-200 rounded-xl font-semibold text-gray-700 focus:outline-none max-w-[270px]"
                    >
                      <option value="ALL">
                        {screenerBasket.startsWith('IND:')
                          ? `Phân loại Ngành: Tất cả (về ${screenerPrevBasketRef.current})`
                          : `Phân loại Ngành: Tất cả (${screenerAvailableIndustries.length}/${uniqueIndustries.length || screenerAvailableIndustries.length} ngành)`}
                      </option>
                      {screenerAvailableIndustries.length > 0 && (
                        <optgroup label="Ngành có trong phạm vi đang quét">
                          {screenerAvailableIndustries.map((ind) => (
                            <option key={ind} value={ind}>
                              {ind} ({screenerIndustryCounts[ind] || 0})
                            </option>
                          ))}
                        </optgroup>
                      )}
                      {screenerMissingIndustries.length > 0 && (
                        <optgroup label="Ngành khác ngoài phạm vi (chọn để quét cả ngành)">
                          {screenerMissingIndustries.map((ind) => (
                            <option key={`scan-${ind}`} value={`SCAN_IND:${ind}`}>
                              {ind} ({industryCountsMap[ind] || 0} mã · quét ngành)
                            </option>
                          ))}
                        </optgroup>
                      )}
                    </select>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <div className="relative w-52">
                      <Search className="w-3.5 h-3.5 text-gray-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
                      <input
                        type="text"
                        value={screenerSearchText}
                        onChange={(e) => {
                          setScreenerSearchText(e.target.value);
                          setScreenerPage(1);
                        }}
                        placeholder="Tìm mã / DN / ngành..."
                        className="w-full pl-8 pr-3 py-1.5 text-xs bg-gray-50 border border-gray-200 rounded-xl focus:bg-white focus:outline-none focus:border-blue-500 font-medium"
                      />
                    </div>
                  </div>
                </div>

                {/* Screener Results Table */}
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-gray-50 text-gray-500 font-bold border-b border-gray-200">
                      <tr>
                        <th
                          onClick={() => {
                            if (screenerSortBy === 'ticker') setScreenerSortDir((d) => (d === 'desc' ? 'asc' : 'desc'));
                            else { setScreenerSortBy('ticker'); setScreenerSortDir('asc'); }
                          }}
                          className="py-3 px-2.5 cursor-pointer hover:bg-gray-100 select-none"
                        >
                          Mã / Doanh Nghiệp {screenerSortBy === 'ticker' ? (screenerSortDir === 'desc' ? '↓' : '↑') : ''}
                        </th>
                        <th
                          onClick={() => {
                            if (screenerSortBy === 'latestPrice') setScreenerSortDir((d) => (d === 'desc' ? 'asc' : 'desc'));
                            else { setScreenerSortBy('latestPrice'); setScreenerSortDir('desc'); }
                          }}
                          className="py-3 px-2 text-right cursor-pointer hover:bg-gray-100 select-none"
                          title="Giá đóng cửa phiên gần nhất (bấm để sắp xếp)."
                        >
                          Giá Hiện Tại {screenerSortBy === 'latestPrice' ? (screenerSortDir === 'desc' ? '↓' : '↑') : ''}
                        </th>
                        <th
                          onClick={() => {
                            if (screenerSortBy === 'signalRank') setScreenerSortDir((d) => (d === 'desc' ? 'asc' : 'desc'));
                            else { setScreenerSortBy('signalRank'); setScreenerSortDir('desc'); }
                          }}
                          className="py-3 px-2.5 cursor-pointer hover:bg-gray-100 select-none"
                          title="Tín hiệu giao dịch mới nhất xuất hiện trong 10 phiên gần đây của chỉ báo đang chọn (bấm để sắp xếp MUA / Nắm giữ / BÁN)."
                        >
                          Tín Hiệu Hiện Tại {screenerSortBy === 'signalRank' ? (screenerSortDir === 'desc' ? '↓' : '↑') : ''}
                        </th>
                        <th
                          onClick={() => {
                            if (screenerSortBy === 'consensusScore') setScreenerSortDir((d) => (d === 'desc' ? 'asc' : 'desc'));
                            else { setScreenerSortBy('consensusScore'); setScreenerSortDir('desc'); }
                          }}
                          className="py-3 px-2.5 cursor-pointer hover:bg-gray-100"
                          title="Đếm số chỉ báo trong bộ 5 chỉ báo kỹ thuật (MA Cross, RSI, Bollinger, MFI, VWAP) cùng phát tín hiệu MUA hoặc BÁN trong 10 phiên gần nhất."
                        >
                          Đồng thuận (5 CB) {screenerSortBy === 'consensusScore' ? (screenerSortDir === 'desc' ? '↓' : '↑') : ''}
                        </th>
                        <th
                          onClick={() => {
                            if (screenerSortBy === 'trendPValue') setScreenerSortDir((d) => (d === 'desc' ? 'asc' : 'desc'));
                            else { setScreenerSortBy('trendPValue'); setScreenerSortDir('desc'); }
                          }}
                          className="py-3 px-2.5 cursor-pointer hover:bg-gray-100"
                          title="Kết quả kiểm định Welch Trend t-test (p_trend < 0.05) xem chiến lược chỉ báo có thực sự phân biệt được pha tăng/giảm trên cổ phiếu này hay không."
                        >
                          Kiểm Định {screenerSortBy === 'trendPValue' ? (screenerSortDir === 'desc' ? '↓' : '↑') : ''}
                        </th>
                        <th
                          onClick={() => {
                            if (screenerSortBy === 'precision') setScreenerSortDir((d) => (d === 'desc' ? 'asc' : 'desc'));
                            else { setScreenerSortBy('precision'); setScreenerSortDir('desc'); }
                          }}
                          className="py-3 px-2 text-right cursor-pointer hover:bg-gray-100 whitespace-nowrap"
                          title="Precision = TP / (TP + FP): Tỷ lệ % phiên giá tăng trong tổng số phiên chiến lược nắm giữ cổ phiếu. Di chuột vào từng ô để xem thêm Accuracy, Recall, F1."
                        >
                          Precision {screenerSortBy === 'precision' ? (screenerSortDir === 'desc' ? '↓' : '↑') : ''}
                        </th>
                        <th
                          onClick={() => {
                            if (screenerSortBy === 'volumeRatio') setScreenerSortDir((d) => (d === 'desc' ? 'asc' : 'desc'));
                            else { setScreenerSortBy('volumeRatio'); setScreenerSortDir('desc'); }
                          }}
                          className="py-3 px-2 text-right cursor-pointer hover:bg-gray-100"
                          title="Tỷ lệ Khối lượng khớp lệnh phiên gần nhất chia cho Trung bình 20 phiên (≥ 1.5x màu vàng là dòng tiền đột biến mạnh)."
                        >
                          Vol / MA20 {screenerSortBy === 'volumeRatio' ? (screenerSortDir === 'desc' ? '↓' : '↑') : ''}
                        </th>
                        <th
                          onClick={() => {
                            if (screenerSortBy === 'returnPct') setScreenerSortDir((d) => (d === 'desc' ? 'asc' : 'desc'));
                            else { setScreenerSortBy('returnPct'); setScreenerSortDir('desc'); }
                          }}
                          className="py-3 px-2 text-right cursor-pointer hover:bg-gray-100"
                          title="Tổng tỷ suất sinh lời ròng lũy kế của chiến lược trong kỳ tính (khớp ATO phiên kế tiếp, ràng buộc T+2, trừ 0.40% phí & thuế/vòng). Di chuột vào số để xem đối chiếu Mua & Giữ."
                        >
                          Lợi Nhuận {screenerSortBy === 'returnPct' ? (screenerSortDir === 'desc' ? '↓' : '↑') : ''}
                        </th>
                        <th
                          onClick={() => {
                            if (screenerSortBy === 'sharpeRatio') setScreenerSortDir((d) => (d === 'desc' ? 'asc' : 'desc'));
                            else { setScreenerSortBy('sharpeRatio'); setScreenerSortDir('desc'); }
                          }}
                          className="py-3 px-2 text-right cursor-pointer hover:bg-gray-100"
                          title="Chỉ số Sharpe (Rf = 5%/năm): đo hiệu quả sinh lời trên mỗi đơn vị rủi ro. Sharpe ≥ 1.0 là chiến lược vững chắc."
                        >
                          Sharpe {screenerSortBy === 'sharpeRatio' ? (screenerSortDir === 'desc' ? '↓' : '↑') : ''}
                        </th>
                        <th
                          onClick={() => {
                            if (screenerSortBy === 'winRate') setScreenerSortDir((d) => (d === 'desc' ? 'asc' : 'desc'));
                            else { setScreenerSortBy('winRate'); setScreenerSortDir('desc'); }
                          }}
                          className="py-3 px-2 text-right cursor-pointer hover:bg-gray-100"
                          title="Tỷ lệ % số vòng giao dịch khép kín có lãi kèm tổng số vòng lệnh."
                        >
                          Win Rate {screenerSortBy === 'winRate' ? (screenerSortDir === 'desc' ? '↓' : '↑') : ''}
                        </th>
                        <th className="py-3 px-2 text-center">Hành Động</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {filteredScreenerData.slice((screenerPage - 1) * 50, screenerPage * 50).map((item, idx) => {
                        const isBuy = item.latestSignal?.startsWith('MUA');
                        const isSell = item.latestSignal?.startsWith('BÁN');
                        const v = item.verdict || 'poor';
                        const vLbl = item.verdictLabel || (v === 'top' ? 'Đạt chuẩn' : v === 'ok' ? 'Khả quan' : 'Chưa đạt');
                        const vBadgeCls =
                          v === 'top'
                            ? 'bg-emerald-100 text-emerald-800 border-emerald-200'
                            : v === 'ok'
                            ? 'bg-amber-100 text-amber-800 border-amber-200'
                            : 'bg-slate-100 text-slate-600 border-slate-200';

                        const isLastViewed = lastViewedScreenerTicker === item.ticker;

                        return (
                          <tr
                            key={item.ticker || idx}
                            className={`transition-colors ${isLastViewed ? 'bg-blue-50/50 hover:bg-blue-50/80' : 'hover:bg-gray-50/80'}`}
                          >
                            <td className="py-2.5 px-2.5">
                              <div className="flex items-center gap-1.5">
                                <span className="font-semibold text-gray-900 font-mono text-sm">{item.ticker}</span>
                                <span className="text-[10px] px-1.5 py-0.2 rounded bg-gray-100 text-gray-600 font-bold">{item.exchange || 'HOSE'}</span>
                              </div>
                              <div
                                className="text-[11px] text-gray-600 truncate max-w-[180px]"
                                title={`${item.companyName || item.ticker}${item.industry ? ` · Ngành: ${item.industry}` : ''}`}
                              >
                                {item.companyName || item.ticker}
                              </div>
                            </td>
                            <td className="py-2.5 px-2 text-right font-mono font-bold text-gray-900">
                              {Number(item.latestPrice).toLocaleString('vi-VN')} đ
                            </td>
                            <td className="py-2.5 px-2.5">
                              {(() => {
                                const isUnverified = v === 'poor' && (isBuy || isSell);
                                const sigCls = isUnverified
                                  ? isBuy
                                    ? 'bg-white text-emerald-700 border border-dashed border-emerald-300'
                                    : 'bg-white text-rose-600 border border-dashed border-rose-300'
                                  : isBuy
                                  ? 'bg-emerald-100 text-emerald-800'
                                  : isSell
                                  ? 'bg-rose-100 text-rose-800'
                                  : 'bg-gray-100 text-gray-700';
                                return (
                                  <>
                                    <span
                                      title={
                                        isUnverified
                                          ? 'Lưu ý: Chỉ báo chưa vượt kiểm định thống kê trên cổ phiếu này (Chưa đạt) — tín hiệu chỉ mang tính tham khảo.'
                                          : 'Tín hiệu mới nhất trong 10 phiên gần đây theo chỉ báo đang chọn.'
                                      }
                                      className={`px-2 py-0.5 rounded font-bold text-[11px] inline-flex items-center gap-1 ${sigCls}`}
                                    >
                                      {isBuy && <ArrowUpRight className="w-3.5 h-3.5 text-emerald-600" />}
                                      {isSell && <ArrowDownRight className="w-3.5 h-3.5 text-rose-600" />}
                                      {item.latestSignal}
                                    </span>
                                    <div className="flex items-center gap-1.5 text-[10px] text-gray-400 font-mono mt-0.5">
                                      <span>{item.signalDate}</span>
                                      {isUnverified && (
                                        <span className="font-sans text-[10px] text-amber-700 font-medium">· Chưa đạt KĐ</span>
                                      )}
                                    </div>
                                  </>
                                );
                              })()}
                            </td>
                            <td className="py-2.5 px-2.5">
                              {renderConsensusCell(item.consensus)}
                            </td>
                            <td className="py-2.5 px-2.5">
                              <div
                                className="cursor-help"
                                title={`Welch Trend t-test: Giữ ${Number(item.trendMeanInPct ?? 0).toFixed(3)}%/ngày vs Ngoài ${Number(item.trendMeanOutPct ?? 0).toFixed(3)}%/ngày`}
                              >
                                <span className={`px-2 py-0.5 rounded border font-bold text-[11px] inline-block ${vBadgeCls}`}>
                                  {vLbl}
                                </span>
                                <div className="text-[10px] text-gray-500 font-mono mt-0.5">
                                  p={Number(item.trendPValue ?? 1).toFixed(3)}
                                </div>
                              </div>
                            </td>
                            <td className="py-2.5 px-2 text-right font-mono whitespace-nowrap">
                              {((item.tp ?? 0) + (item.fp ?? 0)) > 0 ? (
                                <span
                                  className={`font-bold cursor-help ${
                                    (item.precision ?? 0) >= 50 ? 'text-emerald-700' : 'text-gray-700'
                                  }`}
                                  title={`Precision: ${item.precision ?? 0}% · Accuracy: ${item.accuracy ?? 0}% · Recall: ${item.recall ?? 0}% · F1-Score: ${item.f1Score ?? 0}% | TP ${item.tp ?? 0} · FP ${item.fp ?? 0} · TN ${item.tn ?? 0} · FN ${item.fn ?? 0} (${item.evalSessions ?? 0} phiên)`}
                                >
                                  {item.precision ?? 0}%
                                </span>
                              ) : (
                                <span
                                  className="text-gray-400 cursor-help"
                                  title={`Chưa có phiên nắm giữ cổ phiếu trong kỳ này (Accuracy: ${item.accuracy ?? 0}%)`}
                                >
                                  —
                                </span>
                              )}
                            </td>
                            <td className="py-2.5 px-2 text-right font-mono">
                              <span
                                className={`px-1.5 py-0.5 rounded font-bold ${
                                  (item.volumeRatio ?? 1) >= 1.5
                                    ? 'bg-amber-100 text-amber-800'
                                    : (item.volumeRatio ?? 1) >= 1.1
                                    ? 'text-blue-700'
                                    : 'text-gray-500'
                                }`}
                              >
                                {item.volumeRatio ?? 1}x
                              </span>
                            </td>
                            <td
                              className={`py-2.5 px-2 text-right font-mono font-bold cursor-help ${item.returnPct >= 0 ? 'text-emerald-700' : 'text-rose-600'}`}
                              title={`Mua & Giữ (B&H): ${(item.benchmarkPct ?? 0) >= 0 ? '+' : ''}${item.benchmarkPct ?? 0}% · Alpha: ${(item.alpha ?? 0) >= 0 ? '+' : ''}${item.alpha ?? 0}% · MDD: -${item.maxDrawdown ?? 0}%`}
                            >
                              {item.returnPct >= 0 ? '+' : ''}{item.returnPct}%
                            </td>
                            <td className="py-2.5 px-2 text-right font-mono font-bold text-gray-900">{item.sharpeRatio}</td>
                            <td className="py-2.5 px-2 text-right font-mono">
                              <div className="font-bold text-gray-800">{item.winRate}%</div>
                              <div className="text-[10px] text-gray-400">{item.totalTrades ?? 0} lệnh</div>
                            </td>
                            <td className="py-2.5 px-2 text-center">
                              <button
                                type="button"
                                onClick={() => {
                                  if (typeof window !== 'undefined') {
                                    screenerScrollYRef.current = window.scrollY;
                                  }
                                  setScreenerReturnCtx({ ticker: item.ticker });
                                  setLastViewedScreenerTicker(item.ticker);
                                  const { startDate: sd, endDate: ed } = resolveTimeframeDates(
                                    screenerTimeframe,
                                    screenerCustomStart,
                                    screenerCustomEnd
                                  );
                                  const startDk = sd && sd !== 'all' ? parseInt(sd, 10) : 20000101;
                                  const endDk = ed && ed !== 'all' ? parseInt(ed, 10) : 20991231;
                                  pendingChartRangeRef.current = { startDk, endDk };
                                  const defParams = DEFAULT_STRATEGY_PARAMS[screenerModelId] || {};
                                  setSelectedTicker(item.ticker);
                                  setSelectedStrategyId(screenerModelId);
                                  setModelParams(defParams);
                                  triggerBacktest(item.ticker, screenerModelId, defParams);
                                  handleSelectQuantTab('backtest', { fromScreener: true });
                                  if (typeof window !== 'undefined') {
                                    window.scrollTo({ top: 0, behavior: 'instant' as ScrollBehavior });
                                  }
                                }}
                                className="px-2.5 py-1 text-xs font-bold text-blue-600 hover:text-white bg-blue-50 hover:bg-blue-600 rounded-lg transition-colors border border-blue-200 whitespace-nowrap cursor-pointer"
                              >
                                Biểu đồ
                              </button>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>

                {/* Screener Pagination Footer */}
                {filteredScreenerData.length > 50 && (
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pt-2 text-xs text-gray-600 border-t border-gray-100">
                    <div>
                      Hiển thị <strong className="text-gray-900">{(screenerPage - 1) * 50 + 1}–{Math.min(screenerPage * 50, filteredScreenerData.length)}</strong> trên <strong className="text-gray-900">{filteredScreenerData.length}</strong> cổ phiếu khớp điều kiện
                    </div>
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        disabled={screenerPage <= 1}
                        onClick={() => setScreenerPage((p) => Math.max(1, p - 1))}
                        className="px-3 py-1 rounded-lg border border-gray-200 bg-white hover:bg-gray-50 disabled:opacity-40 font-semibold"
                      >
                        Trang Trước
                      </button>
                      <span className="px-2.5 py-1 font-mono font-bold text-gray-800">
                        Trang {screenerPage} / {Math.ceil(filteredScreenerData.length / 50)}
                      </span>
                      <button
                        type="button"
                        disabled={screenerPage >= Math.ceil(filteredScreenerData.length / 50)}
                        onClick={() => setScreenerPage((p) => Math.min(Math.ceil(filteredScreenerData.length / 50), p + 1))}
                        className="px-3 py-1 rounded-lg border border-gray-200 bg-white hover:bg-gray-50 disabled:opacity-40 font-semibold"
                      >
                        Trang Sau
                      </button>
                    </div>
                  </div>
                )}
              </div>
          </div>
        )}

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* TAB IV: MACRO & COMMODITY IMPACT (OIL, GOLD <-> STOCKS)             */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {activeTab === 'macro' && (
          <div className="space-y-6">

            <div className="bg-white rounded-2xl p-5 border border-gray-200 shadow-sm space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-gray-500 mb-1.5">
                    1. Cổ Phiếu Việt Nam Đối Chiếu
                  </label>
                  <div className="flex flex-wrap items-center gap-2">
                    {/* Live searchable ticker input with dropdown */}
                    <div className="relative min-w-[210px] flex-1 sm:flex-initial">
                      <Search className="w-3.5 h-3.5 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                      <input
                        type="text"
                        placeholder={`Mã hiện tại: ${macroTicker} (Gõ tìm mã...)`}
                        value={macroSearchQuery}
                        onChange={(e) => {
                          setMacroSearchQuery(e.target.value);
                          setShowMacroDropdown(true);
                        }}
                        onFocus={() => setShowMacroDropdown(true)}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter') {
                            const val = macroSearchQuery.trim().toUpperCase();
                            if (val) {
                              setMacroTicker(val);
                              setMacroSearchQuery('');
                              setShowMacroDropdown(false);
                              triggerMacroImpact(val, macroSymbol, macroTimeframe);
                            }
                          }
                        }}
                        className="w-full pl-8 pr-7 py-2 text-xs bg-gray-50 border border-gray-200 rounded-xl font-bold focus:bg-white focus:border-blue-500 focus:ring-2 focus:ring-blue-100 focus:outline-none"
                      />
                      {macroSearchQuery && (
                        <button
                          type="button"
                          onClick={() => {
                            setMacroSearchQuery('');
                            setShowMacroDropdown(false);
                          }}
                          className="absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                        >
                          <X className="w-3.5 h-3.5" />
                        </button>
                      )}
                      {showMacroDropdown && macroSearchQuery.trim() && (
                        <div className="absolute left-0 right-0 top-full mt-1 bg-white border border-gray-200 rounded-xl shadow-xl z-50 max-h-56 overflow-y-auto divide-y divide-gray-50">
                          {macroFilteredSuggestions.map((st) => (
                            <button
                              key={st.ticker}
                              type="button"
                              onClick={() => {
                                setMacroTicker(st.ticker);
                                setMacroSearchQuery('');
                                setShowMacroDropdown(false);
                                triggerMacroImpact(st.ticker, macroSymbol, macroTimeframe);
                              }}
                              className="w-full text-left px-3 py-2 text-xs hover:bg-blue-50 flex items-center justify-between transition"
                            >
                              <div className="flex items-center gap-2">
                                <span className="font-mono font-semibold text-gray-900">{st.ticker}</span>
                                <span className="text-[11px] text-gray-500 truncate max-w-[130px]">{st.name}</span>
                              </div>
                              <span className="text-[10px] font-bold text-blue-600 bg-blue-50 px-1.5 py-0.5 rounded">{st.exchange}</span>
                            </button>
                          ))}
                          {macroFilteredSuggestions.length === 0 && (
                            <div className="p-3 text-[11px] text-gray-400 text-center">Không tìm thấy mã nào</div>
                          )}
                        </div>
                      )}
                    </div>

                    <span className="text-[11px] text-blue-700 font-bold bg-blue-50 px-2.5 py-2 rounded-xl border border-blue-200 shrink-0">
                      {macroTicker} • {tickers.find(t => t.ticker === macroTicker)?.exchange || 'HOSE'}
                    </span>

                  </div>
                </div>

                <div>
                  <label className="block text-xs font-bold text-gray-500 mb-1.5">
                    2. Giá Hàng Hóa / Vĩ Mô Quốc Tế
                  </label>
                  <select
                    value={macroSymbol}
                    onChange={(e) => {
                      const nextSym = e.target.value;
                      setMacroSymbol(nextSym);
                      triggerMacroImpact(macroTicker, nextSym, macroTimeframe);
                      triggerMacroScreener(nextSym, macroScreenerBasket, macroTimeframe);
                    }}
                    className="w-full px-3.5 py-2 text-sm bg-gray-50 border border-gray-200 rounded-xl focus:bg-white focus:border-blue-500 focus:outline-none font-semibold"
                  >
                    {macroAssets.map((m) => (
                      <option key={m.symbol} value={m.symbol}>
                        {m.name} ({m.symbol})
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              {/* Timeframe Presets & Typical Pairs */}
              <div className="pt-3 border-t border-gray-100 flex flex-wrap items-center justify-between gap-3 text-xs">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="font-bold text-gray-400 text-[11px]">Khung Thời Gian:</span>
                  {[
                    { id: '1m', label: '1 Tháng' },
                    { id: '3m', label: '3 Tháng' },
                    { id: '6m', label: '6 Tháng' },
                    { id: '1y', label: '1 Năm' },
                    { id: '3y', label: '3 Năm' },
                    { id: '5y', label: '5 Năm' },
                    { id: 'all', label: 'Toàn Bộ Lịch Sử' }
                  ].map((tf) => (
                    <button
                      key={tf.id}
                      onClick={() => {
                        setMacroTimeframe(tf.id as any);
                        triggerMacroImpact(macroTicker, macroSymbol, tf.id as any);
                        triggerMacroScreener(macroSymbol, macroScreenerBasket, tf.id as any);
                      }}
                      className={`px-2.5 py-1 rounded-lg border transition-colors font-semibold ${
                        macroTimeframe === tf.id
                          ? 'bg-blue-600 text-white border-blue-600 shadow-xs'
                          : 'bg-gray-100 text-gray-600 border-gray-200 hover:bg-gray-200'
                      }`}
                    >
                      {tf.label}
                    </button>
                  ))}
                  {macroData?.startDate && (
                    <span className="font-mono text-[11px] bg-slate-100 text-slate-700 px-2 py-0.5 rounded-lg border border-slate-200 ml-1">
                      {macroData.startDate} ──► {macroData.endDate} ({macroData.matchedSessions} phiên)
                    </span>
                  )}
                </div>

                <div className="flex items-center gap-1.5">
                  <span className="font-bold text-gray-400 text-[11px]">Cặp Điển Hình:</span>
                  {[
                    { t: 'GAS', m: 'CL=F', label: 'GAS & Dầu Thô' },
                    { t: 'PNJ', m: 'GC=F', label: 'PNJ & Giá Vàng' },
                    { t: 'HPG', m: 'USDVND=X', label: 'HPG & Tỷ Giá USD' },
                    { t: 'VNINDEX', m: '^GSPC', label: 'VN-Index & S&P 500' }
                  ].map((pair, idx) => (
                    <button
                      key={idx}
                      onClick={() => {
                        setMacroTicker(pair.t);
                        setMacroSymbol(pair.m);
                        triggerMacroImpact(pair.t, pair.m, macroTimeframe);
                        triggerMacroScreener(pair.m, macroScreenerBasket, macroTimeframe);
                      }}
                      className="px-2.5 py-1 rounded-lg bg-gray-50 hover:bg-blue-50 hover:text-blue-600 border border-gray-200 transition text-[11px] font-medium"
                    >
                      {pair.label}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            {/* Verdict Box & Sensitivity Stats */}
            {macroData?.statistics && (
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div
                  className="bg-white p-3.5 rounded-xl border border-gray-200 shadow-xs cursor-help transition hover:border-blue-300 group"
                  title="Hệ số Beta (β) đo mức độ nhạy cảm và độ co giãn của giá cổ phiếu theo biến động giá hàng hóa thế giới. Ví dụ: β = +1.5 nghĩa là khi giá Dầu/Vàng thế giới tăng 10%, giá cổ phiếu có xu hướng tăng 15%. Nếu β < 0 nghĩa là cổ phiếu biến động ngược chiều."
                >
                  <div className="text-[11px] text-gray-500 font-medium flex items-center justify-between">
                    <span>Hệ Số Nhạy Cảm (Beta β)</span>
                    <Info className="w-3.5 h-3.5 text-gray-400 group-hover:text-blue-600 transition-colors" />
                  </div>
                  <div className="text-xl font-semibold text-gray-900 mt-0.5">
                    {macroData.statistics.beta !== undefined ? Number(macroData.statistics.beta).toFixed(3) : '-'}
                  </div>
                  <div className="text-[10px] text-blue-600 font-semibold mt-1">
                    {Math.abs(macroData.statistics.beta) > 0.5 ? 'Biến động nhạy theo giá quốc tế' : 'Ít phụ thuộc biến động'}
                  </div>
                </div>

                <div
                  className="bg-white p-3.5 rounded-xl border border-gray-200 shadow-xs cursor-help transition hover:border-blue-300 group"
                  title="Độ trễ tối ưu cho biết cổ phiếu phản ứng ngay cùng phiên (Lag 0) hay có độ trễ 1-2 phiên (Lag +1, +2) sau khi giá thế giới biến động. Giúp nhà đầu tư đón đầu dòng tiền trước khi thị trường phản ánh hết tin tức quốc tế."
                >
                  <div className="text-[11px] text-gray-500 font-medium flex items-center justify-between">
                    <span>Độ Trễ Phản Ứng Tối Ưu</span>
                    <Info className="w-3.5 h-3.5 text-gray-400 group-hover:text-blue-600 transition-colors" />
                  </div>
                  <div className="text-xl font-semibold text-emerald-600 mt-0.5">
                    {macroData.statistics.optimalLag === 0 ? 'Cùng ngày (0)' : (macroData.statistics.optimalLag > 0 ? `Sau +${macroData.statistics.optimalLag} ngày` : `Trước ${Math.abs(macroData.statistics.optimalLag)} ngày`)}
                  </div>
                  <div className="text-[10px] text-gray-500 mt-1">
                    {macroData.statistics.optimalLag > 0 ? 'Giá thế giới chạy trước cổ phiếu' : 'Biến động song hành'}
                  </div>
                </div>

                <div
                  className="bg-white p-3.5 rounded-xl border border-gray-200 shadow-xs cursor-help transition hover:border-blue-300 group"
                  title="Hệ số tương quan Pearson (r) đo độ gắn kết biến động giữa cổ phiếu và giá thế giới (từ -1.0 đến +1.0). r > 0.5: biến động cùng chiều rất mạnh; r quanh 0: độc lập không liên quan; r < -0.3: biến động ngược chiều."
                >
                  <div className="text-[11px] text-gray-500 font-medium flex items-center justify-between">
                    <span>Tương Quan Đồng Pha (r)</span>
                    <Info className="w-3.5 h-3.5 text-gray-400 group-hover:text-blue-600 transition-colors" />
                  </div>
                  <div className={`text-xl font-semibold mt-0.5 ${macroData.statistics.priceCorrelation >= 0 ? 'text-blue-600' : 'text-rose-600'}`}>
                    {macroData.statistics.priceCorrelation !== undefined ? Number(macroData.statistics.priceCorrelation).toFixed(3) : '-'}
                  </div>
                  <div className="text-[10px] text-gray-500 mt-1">
                    {Math.abs(macroData.statistics.priceCorrelation) >= 0.5 ? 'Tương quan rất mạnh' : 'Tương quan vừa phải'}
                  </div>
                </div>

                <div
                  className="bg-white p-3.5 rounded-xl border border-gray-200 shadow-xs cursor-help transition hover:border-blue-300 group"
                  title="Hệ số xác định R² (R-squared) cho biết bao nhiêu % sự biến động giá cổ phiếu được giải thích bởi biến động của tài sản vĩ mô thế giới. R² càng cao (trên 30-50%), mô hình hồi quy càng có độ tin cậy lớn."
                >
                  <div className="text-[11px] text-gray-500 font-medium flex items-center justify-between">
                    <span>Độ Tin Cậy Mô Hình (R²)</span>
                    <Info className="w-3.5 h-3.5 text-gray-400 group-hover:text-blue-600 transition-colors" />
                  </div>
                  <div className="text-xl font-semibold text-gray-900 mt-0.5">
                    {macroData.statistics.rSquared !== undefined ? `${(Number(macroData.statistics.rSquared) * 100).toFixed(1)}%` : '-'}
                  </div>
                  <div className="text-[10px] text-gray-400 mt-1">Mức độ giải thích của giá thế giới</div>
                </div>
              </div>
            )}

            {macroData?.verdict && (
              <div className="bg-blue-50/80 border border-blue-200 rounded-2xl p-4 text-xs sm:text-sm text-blue-950 flex items-start gap-3 shadow-xs">
                <Info className="w-5 h-5 text-blue-600 shrink-0 mt-0.5" />
                <div className="space-y-1">
                  <div className="font-bold text-base text-blue-900">{macroData.verdict.title}</div>
                  <div>{macroData.verdict.description}</div>
                  <div className="font-bold text-blue-800 pt-1 flex items-center gap-1.5">
                    <Clock className="w-4 h-4 text-blue-600" />
                    <span>{macroData.verdict.lagExplanation}</span>
                  </div>
                </div>
              </div>
            )}

            {/* Visual Lead-Lag Cross Correlation Bar Chart */}
            {macroData?.leadLagSeries && (
              <div className="bg-white rounded-2xl p-5 border border-gray-200 shadow-sm space-y-3">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-gray-100 pb-2.5">
                  <div>
                    <h3 className="text-sm font-bold text-gray-900">
                      Biểu Đồ Độ Trễ Phản Ứng: {macroTicker} vs {macroData.macroName} ({macroData.startDate} ──► {macroData.endDate})
                    </h3>
                  </div>
                  <span className="text-xs font-bold text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded-lg border border-emerald-200">
                    Độ trễ phản ứng tối ưu: {macroData.statistics?.optimalLag === 0 ? 'Cùng phiên' : `Sau +${macroData.statistics?.optimalLag} phiên`}
                  </span>
                </div>

                <div className="h-60 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={macroData.leadLagSeries} margin={{ top: 15, right: 10, left: -10, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                      <XAxis dataKey="label" tick={{ fontSize: 11, fill: '#64748b' }} />
                      <YAxis tick={{ fontSize: 11, fill: '#64748b' }} />
                      <Tooltip contentStyle={{ backgroundColor: '#ffffff', borderRadius: '12px', border: '1px solid #e2e8f0', fontSize: '12px' }} />
                      <ReferenceLine y={0} stroke="#94a3b8" />
                      <Bar dataKey="correlation" name="Hệ Số Tương Quan">
                        {macroData.leadLagSeries.map((entry: any, index: number) => (
                          <Cell
                            key={`cell-${index}`}
                            fill={entry.isOptimal ? '#10b981' : entry.correlation >= 0 ? '#3b82f6' : '#94a3b8'}
                          />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
                <div className="flex items-center justify-between text-[11px] text-gray-400 font-medium px-2">
                  <span>◄── Phía bên trái (Lag âm): Cổ phiếu chạy trước thế giới</span>
                  <span className="font-bold text-emerald-700">Cột màu xanh lá = Đỉnh điểm phản ứng</span>
                  <span>Phía bên phải (Lag dương): Thế giới chạy trước cổ phiếu ──►</span>
                </div>
              </div>
            )}

            {/* Rolling Correlation Over Time */}
            {macroData?.rollingCorrelation && macroData.rollingCorrelation.length > 0 && (
              <div className="bg-white rounded-2xl p-5 border border-gray-200 shadow-sm space-y-3">
                <div className="flex items-center justify-between border-b border-gray-100 pb-2.5">
                  <div>
                    <h3 className="text-sm font-bold text-gray-900">
                      Đồ Thị Tương Quan Lăn 60 Phiên: {macroTicker} vs {macroData.macroName} ({macroData.startDate} ──► {macroData.endDate})
                    </h3>
                  </div>
                </div>

                <div className="h-48 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={macroData.rollingCorrelation} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" vertical={false} />
                      <XAxis dataKey="date" tick={{ fontSize: 10, fill: '#64748b' }} minTickGap={50} />
                      <YAxis domain={[-1, 1]} tick={{ fontSize: 10, fill: '#64748b' }} />
                      <Tooltip contentStyle={{ backgroundColor: '#ffffff', borderRadius: '12px', border: '1px solid #e2e8f0', fontSize: '12px' }} />
                      <ReferenceLine y={0} stroke="#94a3b8" strokeDasharray="3 3" />
                      <Line type="monotone" dataKey="correlation" stroke="#8b5cf6" strokeWidth={2} dot={false} name="Tương Quan Lăn" />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

            {/* ── STRESS TEST & SHOCK SCENARIO SIMULATOR (±3%, ±5%, ±10%) ── */}
            {macroData?.shockAnalysis && (
              <div className="bg-white rounded-2xl p-5 border border-gray-200 shadow-sm space-y-5">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-gray-100 pb-3">
                  <div>
                    <h3 className="text-sm font-bold text-gray-900 flex items-center gap-2">
                      <Zap className="w-4 h-4 text-amber-500 fill-amber-500" />
                      <span>Mô Phỏng Cú Sốc Giá Vĩ Mô &amp; Kiểm Định Phản Ứng</span>
                    </h3>
                  </div>
                </div>

                {/* Preset Tier Buttons & Custom Slider */}
                <div className="space-y-3 bg-gray-50/70 p-4 rounded-xl border border-gray-200/80">
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold text-gray-700">Cú sốc {macroData.macroName}:</span>
                      <div className="flex flex-wrap items-center gap-1.5">
                        {[
                          { id: '+3%', val: 3.0, label: '+3% (Tăng vừa)', color: 'text-emerald-700 bg-emerald-50 border-emerald-300' },
                          { id: '+5%', val: 5.0, label: '+5% (Cú sốc mạnh)', color: 'text-emerald-800 bg-emerald-100/80 border-emerald-400 font-semibold' },
                          { id: '+10%', val: 10.0, label: '+10% (Cực đại)', color: 'text-purple-800 bg-purple-100 border-purple-400 font-semibold' },
                          { id: '-3%', val: -3.0, label: '-3% (Giảm vừa)', color: 'text-rose-700 bg-rose-50 border-rose-300' },
                          { id: '-5%', val: -5.0, label: '-5% (Giảm mạnh)', color: 'text-rose-800 bg-rose-100/80 border-rose-400 font-semibold' },
                          { id: '-10%', val: -10.0, label: '-10% (Sập giá)', color: 'text-red-900 bg-red-100 border-red-500 font-semibold' },
                        ].map((tier) => (
                          <button
                            key={tier.id}
                            onClick={() => {
                              setSelectedShockTier(tier.id);
                              setCustomShockValue(tier.val);
                            }}
                            className={`px-2.5 py-1.5 rounded-lg text-xs font-bold transition-colors border ${
                              selectedShockTier === tier.id
                                ? `${tier.color} shadow-sm ring-2 ring-blue-500 ring-offset-1`
                                : 'bg-white text-gray-600 border-gray-200 hover:bg-gray-100'
                            }`}
                          >
                            {tier.label}
                          </button>
                        ))}
                      </div>
                    </div>

                    {/* Numeric slider */}
                    <div className="flex items-center gap-3">
                      <span className="text-xs text-gray-500 font-medium whitespace-nowrap">Tùy chỉnh:</span>
                      <input
                        type="range"
                        min="-15"
                        max="15"
                        step="0.5"
                        value={customShockValue}
                        onChange={(e) => {
                          const val = parseFloat(e.target.value);
                          setCustomShockValue(val);
                          const k = `${val >= 0 ? '+' : ''}${val}%`;
                          setSelectedShockTier(macroData.shockAnalysis.scenarios?.[k] ? k : 'custom');
                        }}
                        className="w-28 sm:w-36 accent-blue-600"
                      />
                      <span className={`text-xs font-mono font-semibold px-2 py-0.5 rounded border min-w-[55px] text-center ${customShockValue >= 0 ? 'text-emerald-700 bg-emerald-50 border-emerald-200' : 'text-rose-700 bg-rose-50 border-rose-200'}`}>
                        {customShockValue > 0 ? `+${customShockValue}%` : `${customShockValue}%`}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Scenario Impact Grid */}
                {(() => {
                  const scenario = macroData.shockAnalysis.scenarios?.[selectedShockTier];
                  const shockVal = customShockValue;
                  const betaVal = macroData.statistics?.beta || 0;
                  const theorRet = betaVal * shockVal;
                  const currPrice = macroData.shockAnalysis.currentPrice || 0;
                  const targetPrice = currPrice * (1 + theorRet / 100);

                  return (
                    <div className="space-y-4">
                      <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5">
                        {/* 1. Theoretical Projection */}
                        <div
                          className="bg-blue-50/40 p-4 rounded-xl border border-blue-200 shadow-xs space-y-2 cursor-help group transition hover:border-blue-400"
                          title="Dự phóng biến động giá cổ phiếu theo mô hình hồi quy độ nhạy cảm Beta: % Thay Đổi Cổ Phiếu = Beta × % Cú Sốc Giá Vĩ Mô."
                        >
                          <div className="flex items-center justify-between">
                            <span className="text-xs font-bold text-blue-900 flex items-center gap-1.5">
                              <Target className="w-3.5 h-3.5 text-blue-600" />
                              Dự Phóng Lý Thuyết (Beta)
                              <Info className="w-3 h-3 text-blue-400 group-hover:text-blue-600" />
                            </span>
                            <span className="text-[10px] font-mono font-bold bg-blue-100 text-blue-700 px-1.5 py-0.5 rounded">
                              β = {betaVal.toFixed(3)}
                            </span>
                          </div>
                          <div>
                            <div className="text-xs text-gray-500 font-medium">Biến động giá dự kiến:</div>
                            <div className={`text-2xl font-semibold mt-0.5 ${theorRet >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                              {theorRet >= 0 ? `+${theorRet.toFixed(2)}%` : `${theorRet.toFixed(2)}%`}
                            </div>
                          </div>
                          <div className="pt-2 border-t border-blue-100/80 flex items-center justify-between text-xs">
                            <span className="text-gray-500">Giá mục tiêu ước tính:</span>
                            <span className="font-bold text-gray-900 font-mono">
                              {Math.round(targetPrice).toLocaleString()} đ
                            </span>
                          </div>
                          <div className="text-[10px] text-gray-400">
                            Công thức: ΔP = {betaVal.toFixed(2)} × ({shockVal > 0 ? `+${shockVal}` : shockVal}%) = {theorRet.toFixed(2)}%
                          </div>
                        </div>

                        {/* 2. Empirical Historical Evidence */}
                        <div
                          className="bg-white p-4 rounded-xl border border-gray-200 shadow-xs space-y-2 cursor-help group transition hover:border-indigo-300"
                          title="Thống kê thực tế trong quá khứ: Mỗi khi tài sản thế giới có cú sốc biến động ở mức này, cổ phiếu phản ứng tăng hay giảm thế nào ở phiên cùng ngày (T+0), phiên sau (T+1) và sau 2 phiên (T+2)."
                        >
                          <div className="flex items-center justify-between">
                            <span className="text-xs font-bold text-gray-900 flex items-center gap-1.5">
                              <Calendar className="w-3.5 h-3.5 text-indigo-600" />
                              Kiểm Định Lịch Sử Thực Tế
                              <Info className="w-3 h-3 text-gray-400 group-hover:text-indigo-600" />
                            </span>
                            <span className="text-[10px] font-bold bg-indigo-50 text-indigo-700 px-1.5 py-0.5 rounded border border-indigo-200">
                              {scenario ? `${scenario.eventsCount} lần xảy ra` : 'Ước tính nội suy'}
                            </span>
                          </div>

                          {scenario && scenario.eventsCount > 0 ? (
                            <div className="space-y-1.5">
                              <div className="flex items-center justify-between text-xs">
                                <span className="text-gray-500">Phiên cùng ngày (T+0):</span>
                                <span className="font-bold text-gray-900 font-mono">
                                  {scenario.t0AvgReturn >= 0 ? `+${scenario.t0AvgReturn.toFixed(2)}%` : `${scenario.t0AvgReturn.toFixed(2)}%`}
                                  <span className="text-gray-400 font-normal ml-1">(Tăng: {scenario.t0ProbUp.toFixed(0)}%)</span>
                                </span>
                              </div>
                              <div className="flex items-center justify-between text-xs">
                                <span className="text-gray-500">Phiên kế tiếp (T+1):</span>
                                <span className="font-bold font-mono text-emerald-600">
                                  {scenario.t1AvgReturn >= 0 ? `+${scenario.t1AvgReturn.toFixed(2)}%` : `${scenario.t1AvgReturn.toFixed(2)}%`}
                                  <span className="text-blue-600 font-bold ml-1">(Win rate: {scenario.t1ProbUp.toFixed(1)}%)</span>
                                </span>
                              </div>
                              <div className="flex items-center justify-between text-xs">
                                <span className="text-gray-500">Lũy kế 2 phiên (T+2):</span>
                                <span className="font-bold text-gray-900 font-mono">
                                  {scenario.t2AvgReturn >= 0 ? `+${scenario.t2AvgReturn.toFixed(2)}%` : `${scenario.t2AvgReturn.toFixed(2)}%`}
                                </span>
                              </div>
                            </div>
                          ) : (
                            <div className="text-xs text-gray-400 py-3 text-center">
                              Không có đủ phiên biến động tương tự trong lịch sử để thống kê.
                            </div>
                          )}

                          <div className="pt-2 border-t border-gray-100 text-[10px] text-gray-400">
                            Thống kê trên toàn bộ {macroData.matchedSessions} phiên giao dịch trùng khớp.
                          </div>
                        </div>

                        {/* 3. Strategic Takeaway & Actionable Insight */}
                        <div className="bg-gray-50 p-4 rounded-xl border border-gray-200 shadow-xs flex flex-col justify-between space-y-2">
                          <div className="space-y-1.5">
                            <span className="text-xs font-bold text-gray-900 flex items-center gap-1.5">
                              <Sparkles className="w-3.5 h-3.5 text-amber-500" />
                              Nhận Định & Khuyến Nghị
                            </span>
                            <div className="text-xs text-gray-700 leading-relaxed">
                              {scenario && scenario.eventsCount > 0 ? (
                                scenario.t1ProbUp >= 55 ? (
                                  <>
                                    Khi <strong className="text-gray-900">{macroData.macroName}</strong> biến động {shockVal > 0 ? `+${shockVal}%` : `${shockVal}%`}, cổ phiếu <strong className="text-blue-600">{macroTicker}</strong> có tỷ lệ tăng phiên sau đạt <strong className="text-emerald-700">{scenario.t1ProbUp.toFixed(1)}%</strong> với mức sinh lời trung bình <strong className="text-emerald-700">+{scenario.t1AvgReturn.toFixed(2)}%</strong>. Đây là cơ hội bắt sóng theo tin tức quốc tế.
                                  </>
                                ) : scenario.t1ProbUp <= 45 ? (
                                  <>
                                    Biến động này trong quá khứ thường tạo áp lực chốt lời hoặc điều chỉnh cho <strong className="text-gray-900">{macroTicker}</strong> (xác suất giảm {(100 - scenario.t1ProbUp).toFixed(1)}%). Nhà đầu tư nên thận trọng, tránh fomo mua đuổi phiên ATO.
                                  </>
                                ) : (
                                  <>
                                    Phản ứng của <strong className="text-gray-900">{macroTicker}</strong> ở mốc này phân hóa (Win rate ~50%). Cần kết hợp thêm các chỉ báo kỹ thuật dòng tiền và xu hướng thị trường chung.
                                  </>
                                )
                              ) : (
                                <>Mức biến động lớn hiếm gặp, độ nhạy sẽ phụ thuộc chủ yếu vào xu hướng chung của thị trường Việt Nam.</>
                              )}
                            </div>
                          </div>
                          <div className="text-[10px] text-blue-700 font-semibold bg-blue-50/70 p-2 rounded-lg border border-blue-100 flex items-center gap-1">
                            <Info className="w-3 h-3 text-blue-600 shrink-0" />
                            <span>Độ trễ tối ưu của cặp này: Lag {macroData.statistics?.optimalLag} phiên</span>
                          </div>
                        </div>
                      </div>

                      {/* Recent Shock Occurrences Log Table */}
                      {scenario?.recentEvents && scenario.recentEvents.length > 0 && (
                        <div className="pt-2">
                          <div className="text-xs font-bold text-gray-700 mb-2 flex items-center justify-between">
                            <span>Nhật Ký Các Phiên Cú Sốc Lịch Sử Gần Nhất ({macroData.macroName} {selectedShockTier}):</span>
                            <span className="text-[11px] text-gray-400 font-normal">Gần đây nhất ──►</span>
                          </div>
                          <div className="overflow-x-auto rounded-xl border border-gray-200">
                            <table className="w-full text-xs text-left">
                              <thead className="bg-gray-100 text-gray-600 font-semibold border-b border-gray-200">
                                <tr>
                                  <th className="py-2 px-3">Ngày Xảy Ra</th>
                                  <th className="py-2 px-3 text-right">Biến Động {macroData.macroName}</th>
                                  <th className="py-2 px-3 text-right">{macroTicker} Cùng Ngày (T+0)</th>
                                  <th className="py-2 px-3 text-right">{macroTicker} Phiên Sau (T+1)</th>
                                  <th className="py-2 px-3 text-right">{macroTicker} Phiên T+2</th>
                                  <th className="py-2 px-3 text-center">Kết Quả T+1</th>
                                </tr>
                              </thead>
                              <tbody className="divide-y divide-gray-100 bg-white">
                                {scenario.recentEvents.map((ev: any, idx: number) => {
                                  const isWin = ev.stockT1Return > 0;
                                  return (
                                    <tr key={idx} className="hover:bg-blue-50/40">
                                      <td className="py-2 px-3 font-medium text-gray-900">{ev.date}</td>
                                      <td className={`py-2 px-3 text-right font-mono font-bold ${ev.macroReturn >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                                        {ev.macroReturn >= 0 ? `+${ev.macroReturn.toFixed(2)}%` : `${ev.macroReturn.toFixed(2)}%`}
                                      </td>
                                      <td className={`py-2 px-3 text-right font-mono ${ev.stockT0Return >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                                        {ev.stockT0Return >= 0 ? `+${ev.stockT0Return.toFixed(2)}%` : `${ev.stockT0Return.toFixed(2)}%`}
                                      </td>
                                      <td className={`py-2 px-3 text-right font-mono font-bold ${ev.stockT1Return >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                                        {ev.stockT1Return >= 0 ? `+${ev.stockT1Return.toFixed(2)}%` : `${ev.stockT1Return.toFixed(2)}%`}
                                      </td>
                                      <td className={`py-2 px-3 text-right font-mono ${ev.stockT2Return >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                                        {ev.stockT2Return >= 0 ? `+${ev.stockT2Return.toFixed(2)}%` : `${ev.stockT2Return.toFixed(2)}%`}
                                      </td>
                                      <td className="py-2 px-3 text-center">
                                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${isWin ? 'bg-emerald-100 text-emerald-800' : 'bg-rose-100 text-rose-800'}`}>
                                          {isWin ? 'Tăng (+)' : 'Giảm (-)'}
                                        </span>
                                      </td>
                                    </tr>
                                  );
                                })}
                              </tbody>
                            </table>
                          </div>
                        </div>
                      )}
                    </div>
                  );
                })()}
              </div>
            )}

            {/* ── CROSS-MARKET MACRO SENSITIVITY SCREENER ──────────────── */}
            <div className="bg-white rounded-2xl p-5 border border-gray-200 shadow-sm space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-gray-100 pb-3">
                <div>
                  <h3 className="text-sm font-bold text-gray-900 flex flex-wrap items-center gap-2">
                    <Globe className="w-4 h-4 text-blue-600" />
                    <span>Bảng Xếp Hạng Độ Nhạy Cảm Toàn Thị Trường Với {macroData?.macroName || 'Tài Sản Vĩ Mô'}</span>
                    {macroScreenerData?.startDate && (
                      <span className="font-mono text-[11px] bg-slate-100 text-slate-700 px-2 py-0.5 rounded-lg border border-slate-200 font-semibold">
                        {macroScreenerData.startDate} ──► {macroScreenerData.endDate}
                      </span>
                    )}
                  </h3>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => triggerMacroScreener(macroSymbol, macroScreenerBasket, macroTimeframe)}
                    disabled={macroScreenerLoading}
                    className="px-3 py-1.5 bg-blue-50 hover:bg-blue-100 text-blue-700 border border-blue-200 rounded-xl text-xs font-bold flex items-center gap-1.5 transition disabled:opacity-50"
                  >
                    <RefreshCw className={`w-3.5 h-3.5 ${macroScreenerLoading ? 'animate-spin' : ''}`} />
                    <span>{macroScreenerLoading ? 'Đang Quét...' : 'Quét Lại'}</span>
                  </button>
                </div>
              </div>

              {/* Basket Filter + Search */}
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 text-xs">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="font-bold text-gray-500 text-[11px]">Rổ Cổ Phiếu:</span>
                  {[
                    { id: 'VN30', label: 'VN30 (30 Mã)' },
                    { id: 'TOP100', label: 'Top 100 Vốn Hóa' },
                    { id: 'DAU_KHI', label: 'Dầu Khí' },
                    { id: 'THEP', label: 'Thép & Tài Nguyên' },
                    { id: 'NGAN_HANG', label: 'Ngân Hàng' },
                    { id: 'BAT_DONG_SAN', label: 'Bất Động Sản' },
                    { id: 'CHUNG_KHOAN', label: 'Chứng Khoán' },
                    { id: 'ALL', label: 'Toàn Thị Trường (250 Mã)' },
                  ].map((b) => (
                    <button
                      key={b.id}
                      onClick={() => {
                        setMacroScreenerBasket(b.id);
                        triggerMacroScreener(macroSymbol, b.id, macroTimeframe);
                      }}
                      className={`px-2.5 py-1 rounded-lg border font-semibold transition ${
                        macroScreenerBasket === b.id
                          ? 'bg-blue-600 text-white border-blue-600 shadow-xs'
                          : 'bg-gray-100 text-gray-600 border-gray-200 hover:bg-gray-200'
                      }`}
                    >
                      {b.label}
                    </button>
                  ))}
                </div>

                <div className="relative min-w-[230px]">
                  <Search className="w-3.5 h-3.5 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                  <input
                    type="text"
                    placeholder="Tìm mã hoặc ngành trong bảng..."
                    value={macroScreenerSearch}
                    onChange={(e) => setMacroScreenerSearch(e.target.value)}
                    className="w-full pl-8 pr-8 py-1.5 text-xs bg-gray-50 border border-gray-200 rounded-xl focus:bg-white focus:border-blue-500 focus:ring-2 focus:ring-blue-100 focus:outline-none font-medium"
                  />
                  {macroScreenerSearch && (
                    <button
                      type="button"
                      onClick={() => setMacroScreenerSearch('')}
                      className="absolute right-2.5 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              </div>

              {/* Highlights: Top 3 Beneficiaries vs Top 3 Sufferers */}
              {macroScreenerData && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {/* Top Beneficiaries */}
                  <div className="bg-emerald-50/50 rounded-xl p-4 border border-emerald-200/80 space-y-2.5">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold text-emerald-900 flex items-center gap-1.5">
                        <Flame className="w-4 h-4 text-emerald-600 fill-emerald-600" />
                        TOP HƯỞNG LỢI (BETA DƯƠNG CAO NHẤT)
                      </span>
                      <span className="text-[10px] text-emerald-700 font-semibold bg-emerald-100/70 px-2 py-0.5 rounded-full">
                        Biến động cùng chiều mạnh
                      </span>
                    </div>
                    <div className="space-y-1.5">
                      {(macroScreenerData.topBeneficiaries || []).slice(0, 3).map((item: any, idx: number) => (
                        <div
                          key={item.ticker}
                          className="flex items-center justify-between p-2 rounded-lg bg-white border border-emerald-100 shadow-2xs hover:border-emerald-300 transition"
                        >
                          <div className="flex items-center gap-2">
                            <span className="w-5 h-5 rounded-full bg-emerald-100 text-emerald-800 font-semibold text-[11px] flex items-center justify-center">
                              {idx + 1}
                            </span>
                            <div>
                              <div className="flex items-center gap-1.5">
                                <span className="font-semibold text-gray-900 text-xs font-mono">{item.ticker}</span>
                                {item.is_vn30 && <span className="text-[9px] font-bold bg-blue-50 text-blue-700 px-1 rounded">VN30</span>}
                              </div>
                              <div className="text-[10px] text-gray-500 truncate max-w-[140px]">{item.name}</div>
                            </div>
                          </div>
                          <div className="flex items-center gap-3">
                            <div className="text-right">
                              <div className={`text-xs font-semibold font-mono ${item.beta >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                                β = {item.beta >= 0 ? `+${item.beta.toFixed(3)}` : item.beta.toFixed(3)}
                              </div>
                              <div className="text-[10px] text-gray-400">r = {item.correlation.toFixed(2)} • Win: {item.shockProbUp}%</div>
                            </div>
                            <button
                              onClick={() => {
                                setMacroTicker(item.ticker);
                                triggerMacroImpact(item.ticker, macroSymbol, macroTimeframe);
                                window.scrollTo({ top: 400, behavior: 'smooth' });
                              }}
                              className="px-2 py-1 text-[11px] font-bold text-emerald-700 hover:text-white bg-emerald-50 hover:bg-emerald-600 rounded-lg transition border border-emerald-200"
                            >
                              Xem Chi Tiết
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Top Sufferers */}
                  <div className="bg-rose-50/50 rounded-xl p-4 border border-rose-200/80 space-y-2.5">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold text-rose-900 flex items-center gap-1.5">
                        <TrendingDown className="w-4 h-4 text-rose-600" />
                        TOP NGHỊCH CHIỀU (BETA ÂM LỚN NHẤT)
                      </span>
                      <span className="text-[10px] text-rose-700 font-semibold bg-rose-100/70 px-2 py-0.5 rounded-full">
                        Áp lực điều chỉnh khi vĩ mô tăng
                      </span>
                    </div>
                    <div className="space-y-1.5">
                      {(macroScreenerData.topSufferers || []).slice(0, 3).map((item: any, idx: number) => (
                        <div
                          key={item.ticker}
                          className="flex items-center justify-between p-2 rounded-lg bg-white border border-rose-100 shadow-2xs hover:border-rose-300 transition"
                        >
                          <div className="flex items-center gap-2">
                            <span className="w-5 h-5 rounded-full bg-rose-100 text-rose-800 font-semibold text-[11px] flex items-center justify-center">
                              {idx + 1}
                            </span>
                            <div>
                              <div className="flex items-center gap-1.5">
                                <span className="font-semibold text-gray-900 text-xs font-mono">{item.ticker}</span>
                                {item.is_vn30 && <span className="text-[9px] font-bold bg-blue-50 text-blue-700 px-1 rounded">VN30</span>}
                              </div>
                              <div className="text-[10px] text-gray-500 truncate max-w-[140px]">{item.name}</div>
                            </div>
                          </div>
                          <div className="flex items-center gap-3">
                            <div className="text-right">
                              <div className="text-xs font-semibold text-rose-600 font-mono">β = {item.beta.toFixed(3)}</div>
                              <div className="text-[10px] text-gray-400">r = {item.correlation.toFixed(2)} • Win: {item.shockProbUp}%</div>
                            </div>
                            <button
                              onClick={() => {
                                setMacroTicker(item.ticker);
                                triggerMacroImpact(item.ticker, macroSymbol, macroTimeframe);
                                window.scrollTo({ top: 400, behavior: 'smooth' });
                              }}
                              className="px-2 py-1 text-[11px] font-bold text-rose-700 hover:text-white bg-rose-50 hover:bg-rose-600 rounded-lg transition border border-rose-200"
                            >
                              Xem Chi Tiết
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {/* Full Searchable Rankings Table */}
              <div className="overflow-x-auto rounded-xl border border-gray-200">
                <table className="w-full text-xs text-left">
                  <thead className="bg-gray-100 text-gray-600 font-semibold border-b border-gray-200">
                    <tr>
                      <th className="py-2.5 px-3 text-center">#</th>
                      <th className="py-2.5 px-3">Mã Cổ Phiếu</th>
                      <th className="py-2.5 px-3">Doanh Nghiệp & Ngành</th>
                      <th className="py-2.5 px-3 text-right">Giá Gần Nhất</th>
                      <th
                        className="py-2.5 px-3 text-right cursor-help"
                        title="Hệ số Beta (β): Đo độ co giãn giá của cổ phiếu so với biến động giá thế giới. Beta > 1.0 là cực kỳ nhạy cảm; Beta > 0 là hưởng lợi cùng chiều; Beta < 0 là chịu tác động nghịch chiều."
                      >
                        <span className="inline-flex items-center gap-1 justify-end">
                          Hệ Số Beta (β)
                          <Info className="w-3 h-3 text-gray-400" />
                        </span>
                      </th>
                      <th
                        className="py-2.5 px-3 text-right cursor-help"
                        title="Hệ số tương quan Pearson (r): Đo mức độ đồng biến xu hướng giữa cổ phiếu và giá thế giới (từ -1.0 đến +1.0)."
                      >
                        <span className="inline-flex items-center gap-1 justify-end">
                          Tương Quan (r)
                          <Info className="w-3 h-3 text-gray-400" />
                        </span>
                      </th>
                      <th
                        className="py-2.5 px-3 text-right cursor-help"
                        title="Tỷ lệ tăng ở phiên tiếp theo (T+1): Xác suất cổ phiếu tăng điểm ở phiên giao dịch sau khi giá thế giới xuất hiện cú sốc tăng trên +3%."
                      >
                        <span className="inline-flex items-center gap-1 justify-end">
                          Cú Sốc +3%: T+1 Win Rate
                          <Info className="w-3 h-3 text-gray-400" />
                        </span>
                      </th>
                      <th
                        className="py-2.5 px-3 text-right cursor-help"
                        title="Lợi suất bình quân T+1: Tỷ suất sinh lời trung bình thực tế của cổ phiếu trong phiên kế tiếp sau khi giá thế giới tăng mạnh."
                      >
                        <span className="inline-flex items-center gap-1 justify-end">
                          Lợi Suất TB T+1
                          <Info className="w-3 h-3 text-gray-400" />
                        </span>
                      </th>
                      <th className="py-2.5 px-3 text-center">Hành Động</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100 bg-white">
                    {filteredMacroScreenerRankings.length === 0 ? (
                      <tr>
                        <td colSpan={9} className="py-8 text-center text-gray-400">
                          {macroScreenerLoading ? 'Đang phân tích độ nhạy cảm toàn bộ cổ phiếu...' : 'Không tìm thấy mã nào phù hợp với bộ lọc.'}
                        </td>
                      </tr>
                    ) : (
                      filteredMacroScreenerRankings.map((item: any, idx: number) => {
                        const isPos = item.beta >= 0;
                        return (
                          <tr key={item.ticker} className="hover:bg-blue-50/40 transition">
                            <td className="py-2 px-3 text-center text-gray-400 font-mono text-[11px]">{idx + 1}</td>
                            <td className="py-2 px-3 font-mono font-semibold text-gray-900">
                              <span className="flex items-center gap-1.5">
                                <span>{item.ticker}</span>
                                {item.is_vn30 && <span className="text-[9px] font-bold bg-blue-50 text-blue-700 px-1 rounded">VN30</span>}
                              </span>
                            </td>
                            <td className="py-2 px-3">
                              <div className="font-medium text-gray-900 truncate max-w-[200px]">{item.name}</div>
                              <div className="text-[10px] text-gray-400">{item.industry} • Sàn {item.exchange}</div>
                            </td>
                            <td className="py-2 px-3 text-right font-mono font-bold text-gray-900">
                              {item.lastPrice ? item.lastPrice.toLocaleString() + ' đ' : '-'}
                            </td>
                            <td className={`py-2 px-3 text-right font-mono font-semibold ${isPos ? 'text-emerald-600' : 'text-rose-600'}`}>
                              {isPos ? `+${item.beta.toFixed(3)}` : item.beta.toFixed(3)}
                            </td>
                            <td className={`py-2 px-3 text-right font-mono ${item.correlation >= 0 ? 'text-blue-600 font-semibold' : 'text-gray-600'}`}>
                              {item.correlation.toFixed(3)}
                            </td>
                            <td className="py-2 px-3 text-right font-mono">
                              <span className={`px-1.5 py-0.5 rounded text-[11px] font-bold ${item.shockProbUp >= 55 ? 'bg-emerald-100 text-emerald-800' : item.shockProbUp <= 45 ? 'bg-rose-100 text-rose-800' : 'bg-gray-100 text-gray-700'}`}>
                                {item.shockProbUp}%
                              </span>
                            </td>
                            <td className={`py-2 px-3 text-right font-mono font-semibold ${item.shockAvgGain >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                              {item.shockAvgGain >= 0 ? `+${item.shockAvgGain.toFixed(2)}%` : `${item.shockAvgGain.toFixed(2)}%`}
                            </td>
                            <td className="py-2 px-3 text-center">
                              <button
                                onClick={() => {
                                  setMacroTicker(item.ticker);
                                  triggerMacroImpact(item.ticker, macroSymbol, macroTimeframe);
                                  window.scrollTo({ top: 400, behavior: 'smooth' });
                                }}
                                className="px-2.5 py-1 text-xs font-bold text-blue-600 hover:text-white bg-blue-50 hover:bg-blue-600 rounded-lg transition border border-blue-200"
                              >
                                Xem Chi Tiết
                              </button>
                            </td>
                          </tr>
                        );
                      })
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}
      </main>

      <footer className="max-w-7xl mx-auto px-4 mt-12 pt-5 border-t border-gray-200 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-gray-400">
        <span>Stock Discovery · Phân tích định lượng &amp; kiểm định chiến lược chứng khoán Việt Nam</span>
        <span>Kết quả quá khứ không đảm bảo lợi nhuận tương lai</span>
      </footer>
    </div>
  );
}
