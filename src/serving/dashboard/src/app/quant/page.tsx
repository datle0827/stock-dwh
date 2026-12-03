"use client";

import React, { useState, useEffect, useMemo, useRef, useCallback } from 'react';
import Link from 'next/link';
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
  Eye,
  Check,
  ChevronDown,
  Scale,
  Sparkles,
  Percent,
  GitCompare,
  Network,
  X,
  Sliders,
  Settings2,
  Plus,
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

interface SectorPeerMeta {
  code: string;
  name: string;
  leader: string;
  tickers: string[];
  description: string;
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
    category: "Bám theo xu hướng",
    simpleExplanation: "Mua khi đường MA ngắn hạn vượt lên trên đường MA dài hạn (Golden Cross). Bán khi MA ngắn cắt xuống dưới MA dài.",
    guideText: "Đường màu XANH LÁ (MA ngắn) cắt vượt lên trên đường VÀNG CAM (MA dài) là tín hiệu MUA báo hiệu đà tăng mới; cắt xuống dưới là tín hiệu BÁN.",
    ind1Label: "Đường MA Nhanh",
    ind2Label: "Đường MA Chậm"
  },
  {
    id: "rsi_pullback",
    name: "RSI Đảo Chiều (Bắt đáy quá bán / Chốt lời quá mua)",
    shortName: "Chỉ số RSI Đảo Chiều",
    category: "Đảo chiều giá rẻ",
    simpleExplanation: "Báo MUA khi cổ phiếu giảm quá đà vào vùng quá bán rồi bật tăng trở lại. Báo BÁN khi giá tăng nóng chạm vùng quá mua.",
    guideText: "Chỉ số RSI dao động từ 0 đến 100. Vùng dưới ngưỡng Quá bán là vùng giá rẻ bị bán quá đà (MUA khi bật lên); vùng trên ngưỡng Quá mua là vùng hưng phấn (BÁN).",
    ind1Label: "Chỉ số RSI",
    ind2Label: "Ngưỡng Quá Bán / Quá Mua"
  },
  {
    id: "bollinger_bands",
    name: "Bollinger Bands (Bật nảy từ dải biên độ dưới)",
    shortName: "Bollinger Bands",
    category: "Biên độ dao động",
    simpleExplanation: "Dải biên độ bao quanh đường giá. Mua khi giá đâm thủng dải dưới rồi nảy ngược lên lại. Bán khi giá chạm dải trên.",
    guideText: "Đường giá 95% thời gian sẽ chạy bên trong 2 dải biên độ. Khi giá rơi xuống dưới dải biên dưới rồi nảy lên là tín hiệu phục hồi (MUA); chạm dải trên là BÁN.",
    ind1Label: "Dải Trên (Kháng cự)",
    ind2Label: "Dải Dưới (Hỗ trợ)"
  },
  {
    id: "mfi_nonlinear",
    name: "MFI Dòng Tiền × Nén Biến Động (Volume-Weighted Squeeze)",
    shortName: "MFI Dòng Tiền × Nén Biến Động",
    category: "Phi tuyến × Dòng tiền MFI",
    simpleExplanation: "Đo sức mạnh dòng tiền có trọng số khối lượng (MFI) kết hợp độ lệch chuẩn Z-Score để bắt nhịp đảo chiều tăng có lực cầu thực sự hấp thụ.",
    guideText: "Khác với RSI thuần giá, MFI kết hợp cả Giá × Khối lượng để nhận diện dòng tiền lớn vào bắt đáy khi vùng nén biến động đảo chiều bật lên.",
    ind1Label: "SMA(20) Trung Tâm",
    ind2Label: "Biên Hỗ Trợ (-1.5σ)"
  },
  {
    id: "vwap_keltner_breakout",
    name: "VWAP × Keltner Breakout (Giá Trọng Số Khối Lượng)",
    shortName: "VWAP × Keltner Breakout",
    category: "Phi tuyến Thích nghi",
    simpleExplanation: "Mua khi giá hồi về vùng hỗ trợ Rolling VWAP (giá vốn dòng tiền) rồi bật tăng kèm đột biến khối lượng; chốt lời ở kênh trên ATR hoặc Trailing Stop.",
    guideText: "Đường VÀNG CAM (Rolling VWAP) thể hiện giá vốn bình quân theo khối lượng của dòng tiền lớn; đường XANH LÁ là mục tiêu chốt lời kênh biến động ATR.",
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
  ma_cross: { fast_period: 5, slow_period: 20, stop_loss: 7.0, take_profit: 15.0 },
  rsi_pullback: { period: 14, oversold: 30, overbought: 70, stop_loss: 5.0, take_profit: 20.0 },
  bollinger_bands: { period: 20, std_dev: 2.0, stop_loss: 6.0, take_profit: 15.0 },
  mfi_nonlinear: { period: 14, oversold: 32, overbought: 78, vol_mult: 1.05, trailing_stop: 7.0, stop_loss: 6.5, take_profit: 25.0 },
  vwap_keltner_breakout: { period: 20, atr_mult: 0.8, vol_mult: 1.15, trailing_stop: 8.0, stop_loss: 6.5, take_profit: 28.0 }
};

const STRATEGY_PARAM_FIELDS: Record<string, ParamField[]> = {
  ma_cross: [
    { id: 'fast_period', label: 'MA Nhanh (phiên)', min: 2, max: 50, step: 1, tooltip: 'Số phiên tính trung bình ngắn hạn (thường dùng MA 5 hoặc MA 10)', unit: 'phiên' },
    { id: 'slow_period', label: 'MA Chậm (phiên)', min: 5, max: 200, step: 1, tooltip: 'Số phiên tính trung bình dài hạn (thường dùng MA 20, 50 hoặc 100)', unit: 'phiên' },
    { id: 'stop_loss', label: 'Cắt lỗ (%)', min: 1, max: 20, step: 0.5, tooltip: 'Mức sụt giảm tối đa từ giá mua trước khi tự động bán cắt lỗ', unit: '%' },
    { id: 'take_profit', label: 'Chốt lời (%)', min: 2, max: 50, step: 1, tooltip: 'Biên độ lãi kỳ vọng để chốt lời bảo vệ thành quả', unit: '%' }
  ],
  rsi_pullback: [
    { id: 'period', label: 'Chu kỳ RSI (phiên)', min: 5, max: 30, step: 1, tooltip: 'Số phiên tính toán chỉ báo RSI (mặc định 14)', unit: 'phiên' },
    { id: 'oversold', label: 'Vùng Quá Bán', min: 15, max: 40, step: 1, tooltip: 'Khi RSI giảm dưới ngưỡng này rồi bật lên sẽ kích hoạt MUA', unit: 'điểm' },
    { id: 'overbought', label: 'Vùng Quá Mua', min: 60, max: 85, step: 1, tooltip: 'Khi RSI chạm hoặc vượt ngưỡng này sẽ kích hoạt BÁN', unit: 'điểm' },
    { id: 'stop_loss', label: 'Cắt lỗ (%)', min: 1, max: 20, step: 0.5, tooltip: 'Ngưỡng cắt lỗ nếu bắt đáy thất bại', unit: '%' },
    { id: 'take_profit', label: 'Chốt lời (%)', min: 2, max: 50, step: 1, tooltip: 'Biên độ lãi kỳ vọng', unit: '%' }
  ],
  bollinger_bands: [
    { id: 'period', label: 'Chu kỳ BB (phiên)', min: 10, max: 50, step: 1, tooltip: 'Chu kỳ tính đường SMA trung tâm của dải Bollinger', unit: 'phiên' },
    { id: 'std_dev', label: 'Độ lệch chuẩn (σ)', min: 1.0, max: 3.0, step: 0.1, tooltip: 'Độ rộng của dải trên và dưới (2.0 bao quát 95% biến động giá)', unit: 'σ' },
    { id: 'stop_loss', label: 'Cắt lỗ (%)', min: 1, max: 20, step: 0.5, tooltip: 'Ngưỡng cắt lỗ bảo vệ tài khoản', unit: '%' },
    { id: 'take_profit', label: 'Chốt lời (%)', min: 2, max: 50, step: 1, tooltip: 'Biên độ lãi kỳ vọng', unit: '%' }
  ],
  mfi_nonlinear: [
    { id: 'period', label: 'Chu kỳ MFI (phiên)', min: 7, max: 28, step: 1, tooltip: 'Chu kỳ tính dòng tiền có trọng số khối lượng MFI', unit: 'phiên' },
    { id: 'oversold', label: 'MFI Quá Bán', min: 15, max: 45, step: 1, tooltip: 'Ngưỡng dòng tiền cạn lực bán', unit: 'điểm' },
    { id: 'overbought', label: 'MFI Quá Mua', min: 65, max: 90, step: 1, tooltip: 'Ngưỡng chốt lời khi dòng tiền hưng phấn', unit: 'điểm' },
    { id: 'vol_mult', label: 'Xác nhận Vol', min: 0.7, max: 2.5, step: 0.05, tooltip: 'Lực cầu tối thiểu so với trung bình 20 phiên', unit: 'x' }
  ],
  vwap_keltner_breakout: [
    { id: 'period', label: 'Chu kỳ VWAP/ATR', min: 10, max: 50, step: 1, tooltip: 'Chu kỳ tính giá vốn dòng tiền VWAP và biên độ ATR', unit: 'phiên' },
    { id: 'atr_mult', label: 'Hệ số Kênh ATR', min: 0.2, max: 2.5, step: 0.1, tooltip: 'Độ rộng kênh hỗ trợ/chốt lời theo biến động ATR', unit: 'ATR' },
    { id: 'vol_mult', label: 'Xác nhận Vol', min: 0.8, max: 2.5, step: 0.05, tooltip: 'Khối lượng nến bật tăng phải ≥ N × MA20(Vol)', unit: 'x' },
    { id: 'trailing_stop', label: 'Trailing Stop (%)', min: 3, max: 20, step: 0.5, tooltip: 'Ngưỡng chốt lời trượt phi tuyến theo đỉnh', unit: '%' }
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

function matchesConsensusFilter(c: any, filter: string): boolean {
  if (!filter || filter === 'ALL') return true;
  const b = Number(c?.buyCount ?? 0);
  const s = Number(c?.sellCount ?? 0);
  if (filter === 'BUY_2PLUS') return b >= 2 && b > s;
  if (filter === 'SELL_2PLUS') return s >= 2 && s > b;
  if (filter === 'ANY_2PLUS') return (b >= 2 && b > s) || (s >= 2 && s > b);
  return true;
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
      <span className={`inline-block px-2 py-0.5 rounded border font-bold text-[11px] whitespace-nowrap ${badgeCls}`}>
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
  // ─── 4 MAIN PILLAR TABS ────────────────────────────────────────────────────
  const [activeTab, setActiveTab] = useState<'backtest' | 'matrix' | 'macro' | 'contagion'>('backtest');
  const [showEngineerModal, setShowEngineerModal] = useState(false);
  const [showAdvancedMetrics, setShowAdvancedMetrics] = useState(false);
  const [showRiskExitsOnChart, setShowRiskExitsOnChart] = useState(false);

  // Metadata
  const [metaLoading, setMetaLoading] = useState(true);
  const [macroAssets, setMacroAssets] = useState<MacroAssetMeta[]>([]);
  const [sectorPeers, setSectorPeers] = useState<SectorPeerMeta[]>([]);
  const [economicCycles, setEconomicCycles] = useState<EconomicCycleMeta[]>([]);
  const [tickers, setTickers] = useState<TickerMeta[]>([]);

  // ─── PILLAR I: BACKTEST & VISUAL PRICE CHART ──────────────────────────────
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

  // ─── PILLAR II: MULTI-DIMENSIONAL MATRIX & STATISTICAL VALIDATION ─────────
  const [matrixSubTab, setMatrixSubTab] = useState<'stock_matrix' | 'screener'>('stock_matrix');
  const [matrixBasket, setMatrixBasket] = useState<string>('VN30');
  const [matrixTimeframe, setMatrixTimeframe] = useState<'6m' | '1y' | '3y' | 'all'>('1y');
  const [matrixParamMode, setMatrixParamMode] = useState<'best' | 'all_variants'>('best');
  const [matrixMetricView, setMatrixMetricView] = useState<'return' | 'sharpe' | 'trend_p'>('return');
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

  const [screenerModelId, setScreenerModelId] = useState<string>('mfi_nonlinear');
  const [screenerBasket, setScreenerBasket] = useState<string>('VN30');
  const [screenerTimeframe, setScreenerTimeframe] = useState<string>('1y');
  const [screenerSearchText, setScreenerSearchText] = useState<string>('');
  const [customScreenerInput, setCustomScreenerInput] = useState<string>('');
  const [screenerLoading, setScreenerLoading] = useState(false);
  const [screenerData, setScreenerData] = useState<any[]>([]);
  const [screenerRange, setScreenerRange] = useState<{ startDate?: string; endDate?: string } | null>(null);
  const [screenerFilter, setScreenerFilter] = useState<'ALL' | 'BUY' | 'SELL' | 'HOLD'>('ALL');
  const [screenerConsensusFilter, setScreenerConsensusFilter] = useState<'ALL' | 'BUY_2PLUS' | 'SELL_2PLUS' | 'ANY_2PLUS'>('ALL');
  const [screenerVerdictBucket, setScreenerVerdictBucket] = useState<'ALL' | 'top' | 'ok' | 'no_trades' | 'poor'>('ALL');
  const [screenerIndustryFilter, setScreenerIndustryFilter] = useState<string>('ALL');
  const [screenerExchangeFilter, setScreenerExchangeFilter] = useState<'ALL' | 'HOSE' | 'HNX'>('ALL');
  const [screenerSortBy, setScreenerSortBy] = useState<'sharpeRatio' | 'returnPct' | 'alpha' | 'trendPValue' | 'winRate' | 'volumeRatio' | 'maxDrawdown' | 'consensusScore' | 'ticker'>('sharpeRatio');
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

  // ─── PILLAR IV.2: SECTOR PEER CORRELATION & CONTAGION ──────────────────────
  const [selectedSector, setSelectedSector] = useState('THEP');
  const [isCustomContagion, setIsCustomContagion] = useState(false);
  const [customLeader, setCustomLeader] = useState('HPG');
  const [leaderSearchQuery, setLeaderSearchQuery] = useState('');
  const [showLeaderDropdown, setShowLeaderDropdown] = useState(false);
  const [customPeers, setCustomPeers] = useState<string[]>(['HPG', 'HSG', 'NKG']);
  const [peerSearchQuery, setPeerSearchQuery] = useState('');
  const [showPeerDropdown, setShowPeerDropdown] = useState(false);
  const [contagionTimeframe, setContagionTimeframe] = useState<'6m' | '1y' | '3y' | '5y' | 'all'>('3y');
  const [peerCustomWindow, setPeerCustomWindow] = useState<{ startDate?: string; endDate?: string } | null>(null);
  const peerBrushDebounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [peerLoading, setPeerLoading] = useState(false);
  const [peerData, setPeerData] = useState<any>(null);
  const [focusTickers, setFocusTickers] = useState<string[]>([]);

  // Bảng phân tích bước đi đồng thuận và độ nhạy bám sóng Leader
  const peerConsensusAnalysis = useMemo(() => {
    if (!peerData?.normalizedSeries || peerData.normalizedSeries.length === 0 || !peerData?.tickers) return [];
    const series = peerData.normalizedSeries;
    const first = series[0];
    const last = series[series.length - 1];

    return peerData.tickers.map((t: string) => {
      const startVal = Number(first[t]) || 100;
      const endVal = Number(last[t]) || 100;
      const returnPct = Number((((endVal - startVal) / startVal) * 100).toFixed(1));
      const isLeader = t === peerData.leader;

      let corrWithLeader = isLeader ? 1 : 0.5;
      if (Array.isArray(peerData.correlationMatrix)) {
        const leaderRow = peerData.correlationMatrix.find((r: any) => r.ticker === peerData.leader);
        if (leaderRow && leaderRow[t] !== undefined && leaderRow[t] !== null) {
          corrWithLeader = Number(leaderRow[t]);
        }
      } else if (peerData.correlationMatrix && peerData.correlationMatrix[peerData.leader]) {
        corrWithLeader = peerData.correlationMatrix[peerData.leader][t] ?? (isLeader ? 1 : 0.5);
      }
      const rNum = Number(Number(corrWithLeader).toFixed(2));
      const coMovePct = Math.min(100, Math.max(0, Math.round(Math.abs(rNum) * 100)));

      let statusBadge = 'Đồng pha rất cao';
      let statusColor = 'text-emerald-700 bg-emerald-50 border-emerald-200';
      let advice = `Bám sát ${coMovePct}% nhịp biến động của ${peerData.leader}, xác suất cao bứt phá theo khi Leader nổ vol.`;

      if (isLeader) {
        statusBadge = 'Đầu Tàu Dẫn Sóng (Leader)';
        statusColor = 'text-blue-800 bg-blue-100 border-blue-300 font-black';
        advice = `Mã dẫn dắt dòng tiền toàn ngành. Khi ${t} tăng mạnh, hiệu ứng lan tỏa sẽ kéo các mã cùng ngành chạy theo sau 0–1 phiên.`;
      } else if (rNum < 0.4) {
        statusBadge = 'Phân hóa độc lập';
        statusColor = 'text-slate-700 bg-slate-100 border-slate-300';
        advice = `Tương quan thấp với ${peerData.leader}. Vận động theo câu chuyện riêng, ít ăn theo sóng ngành.`;
      } else if (rNum < 0.7) {
        statusBadge = 'Đồng pha trung bình';
        statusColor = 'text-amber-800 bg-amber-50 border-amber-200';
        advice = `Thường có độ trễ 1–2 phiên sau khi ${peerData.leader} bứt phá. Phù hợp mua đón đầu khi Leader đã xác nhận sóng.`;
      }

      return {
        ticker: t,
        returnPct,
        endVal: Number(endVal.toFixed(1)),
        isLeader,
        corrWithLeader: rNum,
        coMovePct,
        statusBadge,
        statusColor,
        advice
      };
    }).sort((a: any, b: any) => (b.isLeader ? 1 : 0) - (a.isLeader ? 1 : 0) || b.corrWithLeader - a.corrWithLeader);
  }, [peerData]);

  // ── INITIAL FETCH METADATA ────────────────────────────────────────────────
  useEffect(() => {
    async function loadMeta() {
      try {
        const res = await fetch('/api/quant?action=meta');
        const d = await res.json();
        if (d && !d.error) {
          setMacroAssets(d.macroAssets || []);
          setTickers(d.tickers || []);
          setSectorPeers(d.sectorPeers || []);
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

  // Debounce ref for live param updates
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Dynamic strategy explanation guide based on selected strategy & current params
  const dynamicGuideText = useMemo(() => {
    const p = modelParams;
    if (selectedStrategyId === 'ma_cross') {
      const fast = p.fast_period ?? 5;
      const slow = p.slow_period ?? 20;
      const sl = p.stop_loss ?? 7;
      const tp = p.take_profit ?? 15;
      return `Đường XANH LÁ (MA${fast}) vs VÀNG CAM (MA${slow}): Khi MA${fast} cắt vượt lên MA${slow} là tín hiệu MUA; cắt xuống là tín hiệu BÁN. Quản trị vốn: Cắt lỗ -${sl}%, Chốt lời +${tp}%.`;
    }
    if (selectedStrategyId === 'rsi_pullback') {
      const period = p.period ?? 14;
      const ob = p.overbought ?? 70;
      const os = p.oversold ?? 30;
      const sl = p.stop_loss ?? 5;
      const tp = p.take_profit ?? 20;
      return `Đường RSI(${period}) trực quan ngay trên trục phải (0–100): Khi RSI rơi dưới ngưỡng nét đứt XANH (${os} điểm — Quá bán) rồi bật hồi lên sẽ phát tín hiệu MUA; vượt ngưỡng nét đứt CAM (${ob} điểm — Quá mua) là tín hiệu BÁN. Quản trị vốn: Cắt lỗ -${sl}%, Chốt lời +${tp}%.`;
    }
    if (selectedStrategyId === 'bollinger_bands') {
      const period = p.period ?? 20;
      const std = p.std_dev ?? 2.0;
      const sl = p.stop_loss ?? 6;
      const tp = p.take_profit ?? 15;
      return `Dải Bollinger(${period}, ±${std}σ): Giá chạm/thủng dải dưới rồi bật lên là tín hiệu MUA; chạm dải trên là tín hiệu BÁN. Cắt lỗ -${sl}%, Chốt lời +${tp}%.`;
    }
    if (selectedStrategyId === 'mfi_nonlinear') {
      const period = p.period ?? 14;
      const os = p.oversold ?? 32;
      const ob = p.overbought ?? 78;
      const vm = p.vol_mult ?? 1.05;
      return `Dòng tiền MFI(${period}): Kết hợp SMA(20) & Biên hỗ trợ (-1.5σ) cùng lực cầu tối thiểu ${vm}× MA20(Vol). Mua khi MFI bật khỏi vùng quá bán (${os}); Bán khi hưng phấn (${ob}) hoặc kích hoạt Trailing Stop.`;
    }
    if (selectedStrategyId === 'vwap_keltner_breakout') {
      const period = p.period ?? 20;
      const atr = p.atr_mult ?? 0.8;
      const vm = p.vol_mult ?? 1.15;
      const ts = p.trailing_stop ?? 8;
      return `Rolling VWAP(${period}) & Kênh ATR(${atr}×): Mua khi giá bật tăng từ giá vốn VWAP kèm khối lượng ≥ ${vm}× MA20; chốt lời tại biên trên VWAP+${atr}ATR hoặc Trailing Stop -${ts}%.`;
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

  // Tab 3: Autocomplete suggestions for macro stock search
  const macroFilteredSuggestions = useMemo(() => {
    if (!macroSearchQuery.trim()) return [];
    const q = macroSearchQuery.toLowerCase().trim();
    return tickers
      .filter((t) => t.ticker.toLowerCase().includes(q) || (t.name && t.name.toLowerCase().includes(q)))
      .slice(0, 8);
  }, [tickers, macroSearchQuery]);

  // Tab 4: Autocomplete suggestions for leader search
  const leaderFilteredSuggestions = useMemo(() => {
    if (!leaderSearchQuery.trim()) return [];
    const q = leaderSearchQuery.toLowerCase().trim();
    return tickers
      .filter((t) => t.ticker.toLowerCase().includes(q) || (t.name && t.name.toLowerCase().includes(q)))
      .slice(0, 8);
  }, [tickers, leaderSearchQuery]);

  // Tab 4: Autocomplete suggestions for peer search
  const peerFilteredSuggestions = useMemo(() => {
    if (!peerSearchQuery.trim()) return [];
    const q = peerSearchQuery.toLowerCase().trim();
    return tickers
      .filter((t) => t.ticker.toLowerCase().includes(q) || (t.name && t.name.toLowerCase().includes(q)))
      .slice(0, 8);
  }, [tickers, peerSearchQuery]);

  // Unique industries
  const uniqueIndustries = useMemo(() => {
    const s = new Set<string>();
    tickers.forEach(t => {
      if (t.industry && t.industry !== 'Chưa phân loại') s.add(t.industry);
    });
    return Array.from(s).sort();
  }, [tickers]);

  // ── FETCH FULL BACKTEST DATA (FROM THE VERY BEGINNING OF LISTING) ─────────
  const triggerBacktest = async (tTicker = selectedTicker, mId = selectedStrategyId, p = modelParams) => {
    setBacktestLoading(true);
    try {
      const res = await fetch('/api/quant', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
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
        const total = d.candlesticks.length;
        setRangeIndices(prev => {
          if (prev[1] > 0 && prev[1] < total && prev[0] < prev[1]) return prev;
          const defaultStart = Math.max(0, total - 250); // Mặc định 1 năm (~250 phiên giao dịch)
          return [defaultStart, total - 1];
        });
      }
    } catch (err) {
      console.error(err);
    } finally {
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

    // High performance downsampling: Cap at ~260 points for 60 FPS SVG rendering
    let downsampled = sliced;
    if (nSlice > 280) {
      const step = Math.ceil(nSlice / 240);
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

    // Filter trades that occurred within this index window
    const allTrades = backtestData.trades || [];
    const windowTrades = allTrades.filter(
      (t: any) => t.entryIdx >= s && t.exitIdx <= e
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

    const verdict =
      finalIsTrendSig && finalStrategyReturn > 0 && finalSharpe >= 0.4
        ? 'top'
        : finalIsTrendSig ||
          finalIsAlphaSig ||
          (finalTrendP < 0.15 && finalStrategyReturn > 0) ||
          finalAlphaP < 0.1 ||
          (finalStrategyReturn > 0 && finalAlpha > 0 && finalSharpe >= 0.2)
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
  const triggerBatchMatrix = async (basket = matrixBasket, tf = matrixTimeframe) => {
    const cacheKey = `batch_matrix_${basket}_${tf}`;
    if (cacheRef.current[cacheKey]) {
      setMatrixData(cacheRef.current[cacheKey]);
      return;
    }
    setMatrixLoading(true);
    try {
      const sd = getRelativeStartDate(tf);
      const res = await fetch('/api/quant', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'batch_matrix', basket, startDate: sd })
      });
      const d = await res.json();
      if (!d.error && d.rows) {
        setMatrixData(d);
        setMatrixSectorFilter('ALL');
        cacheRef.current[cacheKey] = d;
      }
    } catch (e) {
      console.error(e);
    } finally {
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
    const sd = getRelativeStartDate(matrixTimeframe);
    const cacheKey = `drilldown_${ticker}_${modelId}_${cell.paramKey}_${sd}`;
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
          endDate: 'all'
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

  const matrixAvailableSectors = useMemo(() => {
    if (!matrixData?.rows) return [];
    const set = new Set<string>();
    matrixData.rows.forEach((r: any) => {
      if (r.industry) set.add(r.industry);
    });
    return Array.from(set).sort();
  }, [matrixData]);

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
        if (matrixMetricView === 'sharpe') return cell.sharpeRatio ?? -999;
        if (matrixMetricView === 'trend_p') return -(cell.trendPValue ?? 1);
        return cell.strategyReturn ?? -999;
      };
      return (getCellVal(a) - getCellVal(b)) * dir;
    });
    return rows;
  }, [matrixData, matrixSectorFilter, matrixVerdictFilter, matrixSearchQuery, matrixSortKey, matrixSortDir, matrixMetricView]);

  const triggerScreener = async (mId = screenerModelId, basket = screenerBasket, tf = screenerTimeframe) => {
    const cacheKey = `screener_${mId}_${basket}_${tf}`;
    if (cacheRef.current[cacheKey]) {
      const cached = cacheRef.current[cacheKey];
      setScreenerData(cached.screenerResults || []);
      setScreenerRange(cached.startDate ? { startDate: cached.startDate, endDate: cached.endDate } : null);
      setScreenerPage(1);
      return;
    }
    setScreenerLoading(true);
    try {
      const sd = getRelativeStartDate(tf);
      const res = await fetch('/api/quant', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'multi_stock', modelId: mId, params: {}, basket, startDate: sd })
      });
      const d = await res.json();
      if (!d.error && d.screenerResults) {
        setScreenerData(d.screenerResults);
        setScreenerRange(d.startDate ? { startDate: d.startDate, endDate: d.endDate } : null);
        setScreenerIndustryFilter('ALL');
        setScreenerPage(1);
        cacheRef.current[cacheKey] = d;
      }
    } catch (e) {
      console.error(e);
    } finally {
      setScreenerLoading(false);
    }
  };

  const screenerAvailableIndustries = useMemo(() => {
    const set = new Set<string>();
    screenerData.forEach((item: any) => {
      if (item.industry) set.add(item.industry);
    });
    return Array.from(set).sort();
  }, [screenerData]);

  const filteredScreenerData = useMemo(() => {
    const filtered = screenerData.filter((item) => {
      if (screenerFilter === 'BUY' && !item.latestSignal?.startsWith('MUA')) return false;
      if (screenerFilter === 'SELL' && !item.latestSignal?.startsWith('BÁN')) return false;
      if (screenerFilter === 'HOLD' && (item.latestSignal?.startsWith('MUA') || item.latestSignal?.startsWith('BÁN'))) return false;
      if (!matchesConsensusFilter(item.consensus, screenerConsensusFilter)) return false;
      if (screenerVerdictBucket === 'top' && item.verdict !== 'top') return false;
      if (screenerVerdictBucket === 'ok' && item.verdict !== 'ok') return false;
      if (screenerVerdictBucket === 'no_trades' && !(item.verdict !== 'top' && item.verdict !== 'ok' && Number(item.totalTrades ?? 0) === 0)) return false;
      if (screenerVerdictBucket === 'poor' && !(item.verdict !== 'top' && item.verdict !== 'ok' && Number(item.totalTrades ?? 0) > 0)) return false;
      if (screenerIndustryFilter !== 'ALL' && item.industry !== screenerIndustryFilter) return false;
      if (screenerExchangeFilter !== 'ALL' && item.exchange !== screenerExchangeFilter) return false;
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
    return [...filtered].sort((a: any, b: any) => {
      if (screenerSortBy === 'ticker') {
        return a.ticker.localeCompare(b.ticker) * dir;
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
    screenerConsensusFilter,
    screenerVerdictBucket,
    screenerIndustryFilter,
    screenerExchangeFilter,
    screenerSearchText,
    screenerSortBy,
    screenerSortDir
  ]);

  useEffect(() => {
    if (activeTab === 'matrix') {
      if (matrixSubTab !== 'screener' && !matrixData) triggerBatchMatrix(matrixBasket, matrixTimeframe);
      if (matrixSubTab === 'screener' && screenerData.length === 0) triggerScreener(screenerModelId, screenerBasket, screenerTimeframe);
    }
  }, [activeTab, matrixSubTab]);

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

  // ── TRIGGER PILLAR IV.2: SECTOR PEER CONTAGION (WITH INSTANT CACHE) ────────
  const triggerPeerCorrelation = async (
    sec = selectedSector,
    tf = contagionTimeframe,
    leader = customLeader,
    peers = customPeers,
    isCustom = isCustomContagion,
    customSd?: string,
    customEd?: string
  ) => {
    const sd = customSd || getRelativeStartDate(tf, true);
    const ed = customEd || 'all';
    const cacheKey = `peer_${sec}_${sd}_${ed}_${isCustom ? `${leader}_${peers.join(',')}` : 'predefined'}`;
    if (cacheRef.current[cacheKey]) {
      setPeerData(cacheRef.current[cacheKey]);
      return;
    }
    setPeerLoading(true);
    try {
      const body: any = { action: 'peer_correlation', sectorCode: sec, startDate: sd, endDate: ed };
      if (isCustom && peers.length >= 2) {
        body.customLeader = leader;
        body.customTickers = peers;
      }
      const res = await fetch('/api/quant', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
      });
      const d = await res.json();
      if (!d.error) {
        setPeerData(d);
        cacheRef.current[cacheKey] = d;
      }
    } catch (e) {
      console.error(e);
    } finally {
      setPeerLoading(false);
    }
  };

  useEffect(() => {
    if (activeTab === 'contagion' && !peerData) {
      triggerPeerCorrelation(selectedSector, contagionTimeframe, customLeader, customPeers, isCustomContagion);
    }
  }, [activeTab]);

  // Filtered tickers for search
  const filteredTickers = useMemo(() => {
    if (!tickerSearch) return tickers.slice(0, 30);
    const q = tickerSearch.toLowerCase();
    return tickers.filter((t) => t.ticker.toLowerCase().includes(q) || t.name.toLowerCase().includes(q)).slice(0, 25);
  }, [tickers, tickerSearch]);

  // Tab 4: Peers in same industry as customLeader
  const customLeaderIndustry = useMemo(() => {
    const found = tickers.find((t) => t.ticker === customLeader);
    return found?.industry || '';
  }, [tickers, customLeader]);

  const sameIndustryPeers = useMemo(() => {
    if (!customLeaderIndustry) return [];
    return tickers
      .filter((t) => t.industry === customLeaderIndustry && t.ticker.length === 3)
      .sort((a, b) => (b.is_vn30 ? 1 : 0) - (a.is_vn30 ? 1 : 0) || a.ticker.localeCompare(b.ticker));
  }, [tickers, customLeaderIndustry]);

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
      category: 'BÁN THEO MÔ HÌNH',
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
    <div className="min-h-screen bg-[#f8f9fa] text-gray-800 font-sans pb-16">
      {/* 1. TOP HEADER NAVIGATION */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-40 shadow-sm backdrop-blur-md bg-white/95">
        <div className="max-w-7xl mx-auto px-4 h-16 flex items-center justify-between">
          <div className="flex items-center gap-8">
            <Link href="/" className="flex items-center gap-2.5 group">
              <div className="w-9 h-9 rounded-xl bg-blue-600 flex items-center justify-center shadow-sm group-hover:scale-105 transition-transform">
                <BarChart2 className="text-white w-5 h-5" />
              </div>
              <span className="font-extrabold text-gray-900 text-lg tracking-tight hidden sm:inline">
                Stock <span className="text-blue-600">Discovery</span>
              </span>
            </Link>

            <nav className="hidden md:flex items-center gap-1.5 text-sm font-medium">
              <Link
                href="/"
                className="flex items-center gap-2 px-3.5 py-2 rounded-lg text-gray-600 hover:text-blue-600 hover:bg-gray-50 transition-all"
              >
                <BarChart2 className="w-4 h-4" />
                <span>Phân tích Doanh nghiệp & BCTC</span>
              </Link>
              <Link
                href="/news"
                className="flex items-center gap-2 px-3.5 py-2 rounded-lg text-gray-600 hover:text-blue-600 hover:bg-gray-50 transition-all"
              >
                <Search className="w-4 h-4" />
                <span>Tra cứu Tin tức & Tài liệu</span>
              </Link>
              <div className="flex items-center gap-2 px-3.5 py-2 rounded-lg text-blue-600 bg-blue-50/80 font-bold border border-blue-100">
                <SlidersHorizontal className="w-4 h-4 text-blue-600" />
                <span>Mô hình Định lượng (Quant)</span>
              </div>
            </nav>
          </div>


        </div>
      </header>

      {/* 2. PAGE HEADER & 4 CORE PILLARS NAVIGATION */}
      <section className="bg-white border-b border-gray-200 pt-5 pb-4">
        <div className="max-w-7xl mx-auto px-4">
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
            <div>
              <div className="flex items-center gap-2 text-xs font-bold text-blue-600 uppercase tracking-wider mb-1">
                <Zap className="w-3.5 h-3.5" />
                <span>Nền tảng Phân tích Định lượng & Kiểm định Mô hình</span>
              </div>
              <h1 className="text-2xl font-black text-gray-900 tracking-tight">
                Quant Lab & Strategy Workbench
              </h1>
            </div>

            {/* 4 Core Pillar Tabs */}
            <div className="inline-flex p-1 bg-gray-100/90 rounded-xl border border-gray-200 self-start lg:self-auto shadow-inner flex-wrap gap-1">
              <button
                onClick={() => setActiveTab('backtest')}
                className={`flex items-center gap-1.5 px-3.5 py-2 text-xs font-bold rounded-lg transition-all ${
                  activeTab === 'backtest'
                    ? 'bg-white text-blue-600 shadow-sm'
                    : 'text-gray-600 hover:text-gray-900'
                }`}
              >
                <TrendingUp className="w-3.5 h-3.5" />
                <span>I. Biểu Đồ & Kiểm Định</span>
              </button>
              <button
                onClick={() => setActiveTab('matrix')}
                className={`flex items-center gap-1.5 px-3.5 py-2 text-xs font-bold rounded-lg transition-all ${
                  activeTab === 'matrix'
                    ? 'bg-white text-blue-600 shadow-sm'
                    : 'text-gray-600 hover:text-gray-900'
                }`}
              >
                <GitCompare className="w-3.5 h-3.5" />
                <span>II. Ma Trận Đối Đầu</span>
              </button>
              <button
                onClick={() => setActiveTab('macro')}
                className={`flex items-center gap-1.5 px-3.5 py-2 text-xs font-bold rounded-lg transition-all ${
                  activeTab === 'macro'
                    ? 'bg-white text-blue-600 shadow-sm'
                    : 'text-gray-600 hover:text-gray-900'
                }`}
              >
                <Globe className="w-3.5 h-3.5" />
                <span>III. Dầu & Vàng Thế Giới</span>
              </button>
              <button
                onClick={() => setActiveTab('contagion')}
                className={`flex items-center gap-1.5 px-3.5 py-2 text-xs font-bold rounded-lg transition-all ${
                  activeTab === 'contagion'
                    ? 'bg-white text-blue-600 shadow-sm'
                    : 'text-gray-600 hover:text-gray-900'
                }`}
              >
                <Network className="w-3.5 h-3.5" />
                <span>IV. Lan Truyền Cùng Ngành</span>
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* 3. MAIN WORKBENCH CONTENT */}
      <main className="max-w-7xl mx-auto px-4 pt-6">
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
                    <label className="text-xs font-bold text-gray-500 uppercase tracking-wider">
                      1. Chọn Cổ Phiếu Kiểm Thử
                    </label>
                    <span className="text-[11px] text-blue-700 font-bold bg-blue-50 px-2 py-0.5 rounded-lg border border-blue-200">
                      {selectedTicker} • {tickers.find(t => t.ticker === selectedTicker)?.exchange || 'HOSE'}
                    </span>
                  </div>

                  <div className="relative">
                    <Search className="w-3.5 h-3.5 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                    <input
                      type="text"
                      placeholder={`Đang chọn: ${selectedTicker} (Gõ mã CP khác để đổi...)`}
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
                              <span className="font-mono font-black text-gray-900">{st.ticker}</span>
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
                    <label className="text-xs font-bold text-gray-500 uppercase tracking-wider">
                      2. Chọn Mô Hình Kỹ Thuật Vẽ Đè Lên Đồ Thị Giá
                    </label>
                    <span className="text-[11px] text-gray-400">
                      5 mô hình định lượng tinh gọn (Kinh điển + Phi tuyến Khối lượng)
                    </span>
                  </div>
                  <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-2">
                    {STRATEGIES_LIST.map((s) => (
                      <button
                        key={s.id}
                        onClick={() => handleSelectStrategy(s.id)}
                        title={`${s.name}\nNguyên lý: ${s.simpleExplanation}`}
                        className={`p-2.5 rounded-xl text-left border transition-all cursor-help ${
                          selectedStrategyId === s.id
                            ? 'bg-blue-50 border-blue-500 text-blue-900 font-bold shadow-xs'
                            : 'bg-gray-50/70 border-gray-200 text-gray-700 hover:bg-gray-100 font-medium'
                        }`}
                      >
                        <div className="text-xs truncate">
                          {selectedStrategyId === s.id ? dynamicStrategyShortName : s.shortName}
                        </div>
                        <div className="text-[10px] text-gray-400 font-normal mt-0.5 truncate">{s.category}</div>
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
                    <span className="text-xs font-bold text-gray-800 uppercase tracking-wider">
                      Tùy Chỉnh Tham Số Mô Hình ({dynamicStrategyShortName})
                    </span>
                    <span className="text-[11px] text-gray-400 hidden sm:inline">
                      — Kéo thanh trượt để thay đổi thông số và tính toán lại
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => {
                        const def = DEFAULT_STRATEGY_PARAMS[selectedStrategyId] || {};
                        setModelParams(def);
                        triggerBacktest(selectedTicker, selectedStrategyId, def);
                      }}
                      className="px-2.5 py-1 text-xs text-gray-600 hover:text-gray-900 border border-gray-200 rounded-lg hover:bg-gray-100 font-medium flex items-center gap-1 transition"
                    >
                      <RotateCcw className="w-3 h-3" />
                      <span>Khôi Phục Mặc Định</span>
                    </button>
                    <div className="px-2.5 py-1 text-[11px] text-blue-600 bg-blue-50 border border-blue-200 rounded-lg flex items-center gap-1 font-medium">
                      {backtestLoading ? (
                        <><span className="animate-spin inline-block w-3 h-3 border-2 border-blue-400 border-t-transparent rounded-full"></span><span>Đang tính...</span></>
                      ) : (
                        <span>Tự động cập nhật khi kéo</span>
                      )}
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3">
                  {STRATEGY_PARAM_FIELDS[selectedStrategyId]?.map((param) => (
                    <div key={param.id} className="bg-gray-50/80 p-2.5 rounded-xl border border-gray-200">
                      <div className="flex items-center justify-between text-xs mb-1.5">
                        <span className="font-semibold text-gray-700 truncate" title={param.tooltip}>
                          {param.label}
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
                          className="font-mono font-bold text-blue-700 bg-blue-50 border border-blue-200 px-1.5 py-0.5 rounded text-[11px] w-16 text-center focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-200"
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
                        <span className="text-[10px] text-gray-500 truncate max-w-[100px]" title={param.tooltip}>{param.tooltip}</span>
                        <span>{param.max}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Explainable AI Guide Banner (Pillar V) */}
              <div className="pt-3 border-t border-gray-100 flex items-start gap-2.5 text-xs bg-amber-50/70 border border-amber-200/60 rounded-xl p-3 text-amber-900">
                <Info className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
                <div>
                  <span className="font-bold">Hướng dẫn đọc {dynamicStrategyShortName}: </span>
                  <span>{dynamicGuideText}</span>
                </div>
              </div>
            </div>

            {/* LIVE DYNAMIC METRICS & VALIDATION FOR SELECTED TIMEFRAME & PARAMS */}
            {windowMetrics && (
              <div className="bg-white rounded-2xl p-4 border border-gray-200 shadow-sm space-y-3">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-gray-100 pb-2.5 text-xs">
                  <div className="flex flex-wrap items-center gap-2">
                    <Clock className="w-4 h-4 text-blue-600" />
                    <span className="font-bold text-gray-900">
                      Kết Quả &amp; Kiểm Định Theo Khung Thời Gian Đang Chọn ({windowMetrics.windowStartDate} ──► {windowMetrics.windowEndDate}):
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

                <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
                  {/* Card 1: Strategy Return & Alpha */}
                  <div
                    className="bg-gray-50/80 p-3 rounded-xl border border-gray-200 group relative cursor-help transition hover:border-blue-300"
                    title="Tổng tỷ suất sinh lời lũy kế của mô hình trong khung thời gian & bộ tham số đang chọn (đã trừ 0.25% phí + trượt giá mỗi vòng). Alpha là mức sinh lời vượt trội so với Mua & Nắm giữ."
                  >
                    <div className="text-[11px] text-gray-500 font-medium flex items-center justify-between">
                      <span>Lợi Nhuận Mô Hình</span>
                      <Info className="w-3.5 h-3.5 text-gray-400 group-hover:text-blue-600 transition-colors" />
                    </div>
                    <div
                      className={`text-xl font-black mt-0.5 ${
                        windowMetrics.strategyReturn >= 0 ? 'text-emerald-600' : 'text-rose-600'
                      }`}
                    >
                      {windowMetrics.strategyReturn >= 0 ? '+' : ''}
                      {windowMetrics.strategyReturn}%
                    </div>
                    <div className="text-[10px] text-gray-500 mt-0.5 font-medium">
                      Alpha:{' '}
                      <span className={`font-bold ${windowMetrics.alpha >= 0 ? 'text-emerald-700' : 'text-rose-600'}`}>
                        {windowMetrics.alpha >= 0 ? '+' : ''}
                        {windowMetrics.alpha}%
                      </span>{' '}
                      vs B&amp;H
                    </div>
                  </div>

                  {/* Card 2: Welch Trend t-test Validation (Always Visible) */}
                  <div
                    className={`p-3 rounded-xl border group relative cursor-help transition ${
                      windowMetrics.isTrendSignificant
                        ? 'bg-emerald-50/60 border-emerald-200 hover:border-emerald-400'
                        : 'bg-gray-50/80 border-gray-200 hover:border-blue-300'
                    }`}
                    title="Kiểm định Welch 2-Sample t-test (H0: lợi suất ngày khi giữ lệnh <= khi đứng ngoài). p_trend < 0.05 khẳng định mô hình thực sự bắt đúng xu hướng chứ không phải ăn may."
                  >
                    <div className="text-[11px] text-gray-600 font-medium flex items-center justify-between">
                      <span>Kiểm Định (Welch t-test)</span>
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
                    <div className="text-xl font-black text-gray-900 mt-0.5 font-mono">
                      p = {Number(windowMetrics.trendPValue).toFixed(4)}
                    </div>
                    <div className="text-[10px] text-gray-600 mt-0.5 truncate">
                      Giữ <strong className="text-emerald-700">{windowMetrics.trendMeanInPct >= 0 ? '+' : ''}{windowMetrics.trendMeanInPct}%</strong> vs Ngoài{' '}
                      <strong className="text-gray-800">{windowMetrics.trendMeanOutPct >= 0 ? '+' : ''}{windowMetrics.trendMeanOutPct}%</strong>/n
                    </div>
                  </div>

                  {/* Card 3: Sharpe & Max Drawdown */}
                  <div
                    className="bg-gray-50/80 p-3 rounded-xl border border-gray-200 group relative cursor-help transition hover:border-blue-300"
                    title="Chỉ số Sharpe (lợi nhuận điều chỉnh theo rủi ro, Rf=5%/năm) và Max Drawdown (mức sụt giảm sâu nhất từ đỉnh tài khoản của chiến lược)."
                  >
                    <div className="text-[11px] text-gray-500 font-medium flex items-center justify-between">
                      <span>Sharpe &amp; Sụt Vốn (MDD)</span>
                      <Info className="w-3.5 h-3.5 text-gray-400 group-hover:text-blue-600 transition-colors" />
                    </div>
                    <div className="text-xl font-black text-gray-900 mt-0.5 font-mono">
                      {windowMetrics.sharpeRatio}
                    </div>
                    <div className="text-[10px] text-gray-500 mt-0.5">
                      MDD <span className="text-rose-600 font-bold">-{windowMetrics.maxDrawdown}%</span> · σ {windowMetrics.volatility}%
                    </div>
                  </div>

                  {/* Card 4: Win Rate & Profit Factor */}
                  <div
                    className="bg-gray-50/80 p-3 rounded-xl border border-gray-200 group relative cursor-help transition hover:border-blue-300"
                    title="Tỷ lệ phần trăm các vòng lệnh khép kín có lãi và Hệ số Lời / Lỗ (Profit Factor = Tổng lãi / Tổng lỗ)."
                  >
                    <div className="text-[11px] text-gray-500 font-medium flex items-center justify-between">
                      <span>Win Rate &amp; Profit Factor</span>
                      <Info className="w-3.5 h-3.5 text-gray-400 group-hover:text-blue-600 transition-colors" />
                    </div>
                    <div className="text-xl font-black text-gray-900 mt-0.5">
                      {windowMetrics.winRate}%{' '}
                      <span className="text-xs font-mono font-bold text-blue-700">· PF {windowMetrics.profitFactor}</span>
                    </div>
                    <div className="text-[10px] text-gray-500 mt-0.5">
                      <span className="text-emerald-600 font-bold">{windowMetrics.winningTrades} Thắng</span> /{' '}
                      <span className="text-rose-600 font-bold">{windowMetrics.losingTrades} Thua</span> ({windowMetrics.totalTrades} lệnh)
                    </div>
                  </div>

                  {/* Card 5: Buy & Hold Benchmark */}
                  <div
                    className="bg-gray-50/80 p-3 rounded-xl border border-gray-200 group relative cursor-help transition hover:border-blue-300"
                    title="Tỷ suất sinh lời nếu chỉ mua ở ngày đầu tiên và giữ tới ngày cuối của khung thời gian đang chọn. Dùng làm mốc đối chứng."
                  >
                    <div className="text-[11px] text-gray-500 font-medium flex items-center justify-between">
                      <span>Mua &amp; Nắm Giữ (B&amp;H)</span>
                      <Info className="w-3.5 h-3.5 text-gray-400 group-hover:text-blue-600 transition-colors" />
                    </div>
                    <div
                      className={`text-xl font-black mt-0.5 ${
                        windowMetrics.buyHoldReturn >= 0 ? 'text-emerald-600' : 'text-rose-600'
                      }`}
                    >
                      {windowMetrics.buyHoldReturn >= 0 ? '+' : ''}
                      {windowMetrics.buyHoldReturn}%
                    </div>
                    <div className="text-[10px] text-gray-400 mt-0.5 truncate">
                      {windowMetrics.firstPrice.toLocaleString('vi-VN')} đ ──► {windowMetrics.lastPrice.toLocaleString('vi-VN')} đ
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
                  <p className="text-xs text-gray-500">
                    Kéo thanh điều hướng timeline bên dưới để thu phóng hoặc dịch chuyển khung thời gian phân tích xuyên suốt lịch sử niêm yết.
                  </p>
                </div>
              </div>

              {/* Legend Indicator Explanation + Toggle for Risk Exits */}
              <div className="flex flex-wrap items-center justify-between gap-3 text-xs font-semibold bg-gray-50 p-2.5 rounded-xl border border-gray-100">
                <div className="flex flex-wrap items-center gap-4">
                  <span className="flex items-center gap-1.5">
                    <span className="w-3.5 h-1 bg-[#1a2d5c] rounded-full inline-block"></span>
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
                    <span>MUA (Mô hình)</span>
                  </span>
                  <span className="flex items-center gap-1 text-rose-600 font-bold">
                    <span className="text-sm leading-none">▼</span>
                    <span>BÁN (Mô hình)</span>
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
                  title="Mặc định đồ thị chỉ vẽ đúng điểm MUA/BÁN do mô hình kỹ thuật phát ra. Bật tùy chọn này nếu muốn xem thêm chấm tròn tại nơi Cắt lỗ / Chốt lời."
                >
                  {showRiskExitsOnChart ? '✓ Đang hiện Cắt lỗ / Chốt lời' : '+ Hiện điểm Cắt lỗ / Chốt lời'}
                </button>
              </div>

              {/* The Actual Recharts Chart */}
              <div className="h-96 w-full relative">
                {backtestLoading ? (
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
                          if (item?.signal === 'BUY') sigBadge = ` [MUA: ${item.signalText || 'Tín hiệu mô hình'}]`;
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

              {/* SLIK UNIFIED TIMELINE NAVIGATOR (TRỰC QUAN - DỄ THAO TÁC - CHUẨN FINANCIAL TERMINAL) */}
              {totalSessionsCount > 0 && (
                <div className="bg-slate-50/90 p-4 rounded-2xl border border-slate-200/90 shadow-2xs space-y-3">
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
                    {/* Live Date Window & Duration Badge */}
                    <div className="flex items-center gap-2.5">
                      <div className="w-8 h-8 rounded-xl bg-blue-100 flex items-center justify-center text-blue-700 font-bold shrink-0">
                        <Calendar className="w-4 h-4" />
                      </div>
                      <div>
                        <div className="flex items-center gap-2 text-xs">
                          <span className="font-mono font-black text-slate-900 bg-white px-2.5 py-1 rounded-lg border border-slate-200 shadow-2xs">
                            {backtestData.candlesticks[rangeIndices[0]]?.date}
                          </span>
                          <span className="text-slate-400 font-bold">➔</span>
                          <span className="font-mono font-black text-blue-700 bg-blue-50 px-2.5 py-1 rounded-lg border border-blue-200 shadow-2xs">
                            {backtestData.candlesticks[rangeIndices[1]]?.date}
                          </span>
                        </div>
                        <div className="text-[10px] text-slate-500 font-medium mt-0.5">
                          Khung đang chọn: <strong className="text-slate-800 font-bold">{rangeIndices[1] - rangeIndices[0] + 1} phiên</strong> (~{((rangeIndices[1] - rangeIndices[0] + 1) / 250).toFixed(1)} năm dữ liệu)
                        </div>
                      </div>
                    </div>

                    {/* Quick Preset Timeframe Buttons (1-Click Instant) */}
                    <div className="flex flex-wrap items-center gap-1 bg-white p-1 rounded-xl border border-slate-200/80 shadow-2xs">
                      {[
                        { label: '3 Tháng', val: 0.25 },
                        { label: '6 Tháng', val: 0.5 },
                        { label: '1 Năm', val: 1 },
                        { label: '3 Năm', val: 3 },
                        { label: '5 Năm', val: 5 },
                        { label: 'Toàn Bộ', val: 'all' }
                      ].map((p) => {
                        const sessions = p.val === 'all' ? totalSessionsCount : Math.round(Number(p.val) * 250);
                        const isCurrent = Math.abs((rangeIndices[1] - rangeIndices[0] + 1) - sessions) < 15;
                        return (
                          <button
                            key={p.label}
                            onClick={() => applyPresetTimeframe(p.val as any)}
                            className={`px-2.5 py-1 text-xs font-bold rounded-lg transition-all ${
                              isCurrent
                                ? 'bg-blue-600 text-white shadow-xs'
                                : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
                            }`}
                          >
                            {p.label}
                          </button>
                        );
                      })}
                    </div>
                  </div>

                  {/* Single Interactive Timeline Navigator Bar */}
                  <div className="space-y-1.5 pt-1">
                    <div className="relative h-4 bg-slate-200/90 rounded-full overflow-hidden border border-slate-300">
                      {/* Active window indicator bar */}
                      <div
                        className="absolute top-0 bottom-0 bg-gradient-to-r from-blue-600 via-indigo-600 to-blue-500 rounded-full shadow-inner transition-all duration-75"
                        style={{
                          left: `${(rangeIndices[0] / (totalSessionsCount - 1)) * 100}%`,
                          width: `${Math.max(2, ((rangeIndices[1] - rangeIndices[0]) / (totalSessionsCount - 1)) * 100)}%`
                        }}
                      />
                    </div>

                    {/* Timeline Navigation Actions: Pan Left/Right & Jump to Latest */}
                    <div className="flex items-center justify-between text-xs pt-1">
                      <div className="flex items-center gap-1.5">
                        <button
                          onClick={() => {
                            const step = Math.max(20, Math.round((rangeIndices[1] - rangeIndices[0]) * 0.3));
                            const newStart = Math.max(0, rangeIndices[0] - step);
                            const newEnd = Math.max(newStart + 20, rangeIndices[1] - step);
                            setRangeIndices([newStart, newEnd]);
                          }}
                          className="px-2.5 py-1 bg-white hover:bg-slate-100 border border-slate-200 rounded-lg text-slate-700 font-semibold shadow-2xs transition flex items-center gap-1"
                          title="Lùi về quá khứ"
                        >
                          <span>◄ Lùi 3 Tháng</span>
                        </button>
                        <button
                          onClick={() => {
                            const step = Math.max(20, Math.round((rangeIndices[1] - rangeIndices[0]) * 0.3));
                            const newEnd = Math.min(totalSessionsCount - 1, rangeIndices[1] + step);
                            const newStart = Math.min(newEnd - 20, rangeIndices[0] + step);
                            setRangeIndices([newStart, newEnd]);
                          }}
                          className="px-2.5 py-1 bg-white hover:bg-slate-100 border border-slate-200 rounded-lg text-slate-700 font-semibold shadow-2xs transition flex items-center gap-1"
                          title="Tiến về hiện tại"
                        >
                          <span>Tiến 3 Tháng ►</span>
                        </button>
                      </div>

                      <div className="hidden sm:block text-[10px] text-slate-400 font-mono">
                        Từ ngày niêm yết {backtestData.candlesticks[0]?.date} ──► {backtestData.candlesticks[totalSessionsCount - 1]?.date}
                      </div>

                      <button
                        onClick={() => {
                          const windowLen = rangeIndices[1] - rangeIndices[0];
                          setRangeIndices([Math.max(0, totalSessionsCount - 1 - windowLen), totalSessionsCount - 1]);
                        }}
                        className="px-2.5 py-1 bg-blue-50 hover:bg-blue-100 text-blue-700 border border-blue-200 rounded-lg font-bold shadow-2xs transition"
                        title="Dịch chuyển khung nhìn về phiên giao dịch mới nhất"
                      >
                        Về mới nhất ⤑
                      </button>
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* RECENT TRADES IN THIS WINDOW */}
            <div className="bg-white rounded-2xl p-5 border border-gray-200 shadow-sm space-y-3">
              <div className="flex items-center justify-between border-b border-gray-100 pb-3">
                <div>
                  <h3 className="text-sm font-bold text-gray-900 flex items-center gap-2">
                    <Clock className="w-4 h-4 text-blue-600" />
                    <span>Lịch Sử Các Điểm Mua / Bán Gần Nhất Trong Khung Thời Gian Đang Chọn</span>
                  </h3>
                  <p className="text-xs text-gray-500">
                    Mỗi lần xuất hiện điểm giao cắt, hệ thống ghi nhận giá mua và giá bán thực tế kèm lý do thoát lệnh.
                  </p>
                </div>
                <button
                  onClick={() => setShowAdvancedMetrics(!showAdvancedMetrics)}
                  className="text-xs font-semibold text-blue-600 hover:text-blue-700 bg-blue-50 px-3 py-1.5 rounded-lg border border-blue-200"
                >
                  {showAdvancedMetrics ? 'Thu gọn thống kê chuyên sâu' : 'Xem Thống Kê Chuyên Sâu (Pillar III)'}
                </button>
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
                          className={`px-2 py-0.5 rounded text-xs font-black ${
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

              {/* PILLAR III: ADVANCED QUANT & DEVIATION METRICS (EXPANDABLE) */}
              {showAdvancedMetrics && backtestData?.metrics && (() => {
                const advSharpe = windowMetrics?.sharpeRatio ?? backtestData.metrics.sharpeRatio;
                const advVol = windowMetrics?.volatility ?? backtestData.metrics.volatility;
                const advTrendP = windowMetrics?.trendPValue ?? backtestData.metrics.trendPValue ?? backtestData.metrics.pValue ?? 1;
                const advTrendSig = windowMetrics ? windowMetrics.isTrendSignificant : Boolean(backtestData.metrics.isTrendSignificant);
                const advAlphaP = windowMetrics?.alphaPValue ?? backtestData.metrics.alphaPValue ?? 1;

                return (
                  <div className="mt-4 pt-4 border-t border-gray-100 bg-gray-50/70 p-4 rounded-xl border border-gray-200 space-y-3">
                    <div className="text-xs font-bold text-gray-900 flex items-center gap-2">
                      <Scale className="w-4 h-4 text-blue-600" />
                      <span>Hệ Thống Kiểm Định Thống Kê &amp; Đo Lường Độ Lệch ({windowMetrics?.windowStartDate} ──► {windowMetrics?.windowEndDate})</span>
                    </div>
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
                      <div
                        className="bg-white p-2.5 rounded-lg border border-gray-200 cursor-help transition hover:border-blue-300 group"
                        title="Chỉ số Sharpe đo lường tỷ suất sinh lời vượt trội trên mỗi đơn vị rủi ro chấp nhận (so với lãi suất tiền gửi phi rủi ro 5%/năm). Sharpe > 1.0 là tốt, > 2.0 là xuất sắc."
                      >
                        <div className="text-gray-500 font-medium flex items-center justify-between">
                          <span>Chỉ Số Sharpe Ratio:</span>
                          <Info className="w-3 h-3 text-gray-400 group-hover:text-blue-600" />
                        </div>
                        <div className="text-base font-black text-gray-900">{advSharpe}</div>
                        <div className="text-[10px] text-gray-400">Hiệu suất / Đơn vị rủi ro (Rf = 5%)</div>
                      </div>
                      <div
                        className="bg-white p-2.5 rounded-lg border border-gray-200 cursor-help transition hover:border-blue-300 group"
                        title="Độ biến động hàng năm (Volatility σ) đo lường mức độ trồi sụt, rung lắc của giá cổ phiếu quanh mức trung bình. Độ biến động càng cao thì rủi ro càng lớn nhưng cơ hội ăn sóng cũng rộng hơn."
                      >
                        <div className="text-gray-500 font-medium flex items-center justify-between">
                          <span>Độ Biến Động Hàng Năm (σ):</span>
                          <Info className="w-3 h-3 text-gray-400 group-hover:text-blue-600" />
                        </div>
                        <div className="text-base font-black text-gray-900">{advVol}%</div>
                        <div className="text-[10px] text-gray-400">Độ lệch chuẩn tỷ suất sinh lời ngày</div>
                      </div>
                      <div
                        className="bg-white p-2.5 rounded-lg border border-gray-200 cursor-help transition hover:border-blue-300 group"
                        title="Welch's 2-Sample t-test (Bắt Xu Hướng): So sánh tỷ suất sinh lời ngày khi mô hình Nắm Giữ vs lúc Đứng Ngoài (H0: μ_giữ ≤ μ_ngoài). Nếu p_trend < 0.05, mô hình thật sự phân biệt được pha tăng và né được pha giảm."
                      >
                        <div className="text-gray-500 font-medium flex items-center justify-between">
                          <span>Welch t-test Bắt Xu Hướng:</span>
                          <Info className="w-3 h-3 text-gray-400 group-hover:text-blue-600" />
                        </div>
                        <div className="text-base font-black text-gray-900">p = {Number(advTrendP).toFixed(4)}</div>
                        <div className={`text-[10px] font-bold ${advTrendSig ? 'text-emerald-600' : 'text-amber-600'}`}>
                          {advTrendSig ? 'Bắt đúng xu hướng (p < 0.05)' : 'Chưa đạt p_trend < 0.05'} · p_α={Number(advAlphaP).toFixed(3)}
                        </div>
                      </div>
                      <div
                        className="bg-white p-2.5 rounded-lg border border-gray-200 cursor-help transition hover:border-blue-300 group"
                        title="Ước lượng chi phí thực tế cho mỗi chu kỳ Mua - Bán, gồm: 0.15% phí giao dịch CTCK và thuế TNCN, cộng 0.10% độ trượt giá (chênh lệch giữa giá khớp thực tế và giá đóng cửa phiên)."
                      >
                        <div className="text-gray-500 font-medium flex items-center justify-between">
                          <span>Phí &amp; Độ Trượt Giá (Slippage):</span>
                          <Info className="w-3 h-3 text-gray-400 group-hover:text-blue-600" />
                        </div>
                        <div className="text-base font-black text-gray-900">0.25% / vòng</div>
                        <div className="text-[10px] text-gray-400">0.15% phí môi giới + 0.1% thuế bán</div>
                      </div>
                    </div>
                  </div>
                );
              })()}
            </div>
          </div>
        )}

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* PILLAR II: MULTI-DIMENSIONAL EXECUTION MATRIX & MODEL VALIDATION    */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {activeTab === 'matrix' && (
          <div className="space-y-5">
            {/* Header & View Switcher */}
            <div className="bg-white rounded-2xl p-4 border border-gray-200 shadow-sm flex flex-col xl:flex-row xl:items-center justify-between gap-3">
              <div className="min-w-0">
                <h3 className="text-sm font-bold text-gray-900">
                  Ma Trận Tổng Hợp Đa Chiều &amp; Kiểm Định
                </h3>
              </div>

              <div className="inline-flex flex-wrap xl:flex-nowrap p-1 bg-gray-100 rounded-xl border border-gray-200 text-xs font-bold gap-1 shrink-0 self-start xl:self-auto">
                <button
                  type="button"
                  onClick={() => setMatrixSubTab('stock_matrix')}
                  className={`px-3 py-1.5 rounded-lg transition-all whitespace-nowrap ${
                    matrixSubTab === 'stock_matrix' ? 'bg-white text-blue-600 shadow-xs' : 'text-gray-600 hover:text-gray-900'
                  }`}
                >
                  Ma Trận Cổ Phiếu
                </button>
                <button
                  type="button"
                  onClick={() => setMatrixSubTab('screener')}
                  className={`px-3 py-1.5 rounded-lg transition-all whitespace-nowrap ${
                    matrixSubTab === 'screener' ? 'bg-white text-blue-600 shadow-xs' : 'text-gray-600 hover:text-gray-900'
                  }`}
                >
                  Quét Tín Hiệu
                </button>
              </div>
            </div>

            {/* SHARED CONTROL PANEL FOR MATRIX TABS (STEP 1 & 2) */}
            {matrixSubTab !== 'screener' && (
              <>
                <div className="bg-white rounded-2xl p-3.5 border border-gray-200 shadow-sm space-y-2.5">
                  <div className="flex flex-col xl:flex-row xl:items-center justify-between gap-2.5">
                    {/* Step 1: Unified Scope / Basket / Sector Selector */}
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-[11px] font-bold text-gray-500 uppercase tracking-wider">1. Phạm vi:</span>
                      <select
                        value={showMatrixCustomInput ? '__CUSTOM__' : matrixBasket}
                        onChange={(e) => {
                          const val = e.target.value;
                          if (val === '__CUSTOM__') {
                            setShowMatrixCustomInput(true);
                          } else {
                            setShowMatrixCustomInput(false);
                            setMatrixBasket(val);
                            setMatrixPage(1);
                            triggerBatchMatrix(val, matrixTimeframe);
                          }
                        }}
                        className="px-3 py-1.5 text-xs bg-gray-50 border border-gray-200 rounded-xl font-bold text-gray-800 focus:outline-none focus:border-blue-500"
                      >
                        <optgroup label="Chỉ số & Toàn sàn">
                          <option value="VN30">VN30 (30 Cổ phiếu Trụ)</option>
                          <option value="HNX30">HNX30 (30 Mã HNX)</option>
                          <option value="HOSE">Sàn HOSE (~769 Mã)</option>
                          <option value="ALL">Toàn Thị Trường HOSE + HNX (~1.120 Mã)</option>
                        </optgroup>
                        <optgroup label="Nhóm Ngành Tiêu Biểu">
                          <option value="NGAN_HANG">Ngành Ngân Hàng</option>
                          <option value="CHUNG_KHOAN">Ngành Chứng Khoán</option>
                          <option value="BAT_DONG_SAN">Ngành Bất Động Sản</option>
                          <option value="THEP">Ngành Thép &amp; Vật Liệu</option>
                          <option value="DAU_KHI">Ngành Dầu Khí &amp; Năng Lượng</option>
                          <option value="CONG_NGHE">Ngành Công Nghệ</option>
                          <option value="BAN_LE">Ngành Bán Lẻ</option>
                        </optgroup>
                        <optgroup label="Chi Tiết Theo Ngành DWH">
                          {uniqueIndustries.map((ind) => (
                            <option key={ind} value={`IND:${ind}`}>
                              {ind}
                            </option>
                          ))}
                        </optgroup>
                        <option value="__CUSTOM__">Nhập danh sách mã tùy chọn...</option>
                      </select>

                      {/* 3 Quick Scope Shortcuts */}
                      <div className="inline-flex items-center gap-1 text-xs font-semibold">
                        {[
                          { id: 'VN30', label: 'VN30' },
                          { id: 'HOSE', label: 'HOSE (~769)' },
                          { id: 'ALL', label: 'Toàn TT (~1.120)' }
                        ].map((q) => (
                          <button
                            key={q.id}
                            type="button"
                            onClick={() => {
                              setShowMatrixCustomInput(false);
                              setMatrixBasket(q.id);
                              setMatrixPage(1);
                              triggerBatchMatrix(q.id, matrixTimeframe);
                            }}
                            className={`px-2.5 py-1 rounded-lg border transition ${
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
                          className={`px-2.5 py-1 rounded-lg border transition ${
                            showMatrixCustomInput
                              ? 'bg-blue-50 text-blue-700 border-blue-300 font-bold'
                              : 'bg-white text-gray-600 border-gray-200 hover:bg-gray-50'
                          }`}
                        >
                          + Nhập mã
                        </button>
                      </div>
                    </div>

                    {/* Step 2: Timeframe & Run */}
                    <div className="flex flex-wrap items-center gap-2 shrink-0">
                      <span className="text-[11px] font-bold text-gray-500 uppercase tracking-wider">2. Khung:</span>
                      <div className="flex items-center gap-1 bg-gray-100 p-0.5 rounded-xl text-xs font-semibold">
                        {([
                          { id: '6m', label: '6 Tháng' },
                          { id: '1y', label: '1 Năm' },
                          { id: '3y', label: '3 Năm' },
                          { id: 'all', label: 'Toàn Bộ' }
                        ] as const).map((tf) => (
                          <button
                            key={tf.id}
                            type="button"
                            onClick={() => {
                              setMatrixTimeframe(tf.id);
                              setMatrixPage(1);
                              triggerBatchMatrix(matrixBasket, tf.id);
                            }}
                            className={`px-2.5 py-1 rounded-lg transition ${
                              matrixTimeframe === tf.id
                                ? 'bg-white text-blue-600 font-bold shadow-xs'
                                : 'text-gray-600 hover:text-gray-900'
                            }`}
                          >
                            {tf.label}
                          </button>
                        ))}
                      </div>

                      <button
                        type="button"
                        onClick={() => triggerBatchMatrix(matrixBasket, matrixTimeframe)}
                        disabled={matrixLoading}
                        className="px-3 py-1.5 bg-gray-900 hover:bg-gray-800 text-white rounded-xl text-xs font-bold transition flex items-center gap-1.5 shrink-0"
                      >
                        <RefreshCw className={`w-3.5 h-3.5 ${matrixLoading ? 'animate-spin' : ''}`} />
                        <span>{matrixLoading ? 'Đang tính...' : 'Chạy Lại'}</span>
                      </button>
                    </div>
                  </div>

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
                  <div className="bg-white rounded-2xl p-4 border border-gray-200 shadow-sm space-y-3">
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                      <div
                        className="p-3 rounded-xl bg-slate-50 border border-gray-200 cursor-help"
                        title="Cấu hình tham số cho hiệu quả tổng thể tốt nhất trên toàn bộ cổ phiếu đang xét."
                      >
                        <div className="text-[11px] font-bold text-gray-500 uppercase flex items-center justify-between">
                          <span>Cấu Hình Hiệu Quả Nhất</span>
                          <Info className="w-3 h-3 text-gray-400" />
                        </div>
                        <div className="text-base font-black text-gray-900 font-mono mt-0.5 truncate">
                          {matrixData.overallConclusion.topParam?.label || '—'}
                        </div>
                        <div className="text-[11px] text-gray-600 mt-0.5">
                          Thắng Mua &amp; Giữ: <strong className="text-gray-900">{matrixData.overallConclusion.topParam?.beatBuyHoldPct ?? '—'}%</strong> · Sharpe TB: <strong className="text-blue-700">{matrixData.overallConclusion.topParam?.avgSharpe ?? '—'}</strong>
                        </div>
                      </div>

                      <div
                        className="p-3 rounded-xl bg-emerald-50/50 border border-emerald-200/80 cursor-help"
                        title="Kiểm định Welch t-test (p < 0.05): Xác nhận những phiên mô hình giữ cổ phiếu có lợi nhuận cao hơn rõ rệt so với lúc đứng ngoài cầm tiền."
                      >
                        <div className="text-[11px] font-bold text-emerald-800 uppercase flex items-center justify-between">
                          <span>Vượt Kiểm Định Xu Hướng (p &lt; 0.05)</span>
                          <Info className="w-3 h-3 text-emerald-600" />
                        </div>
                        <div className="text-base font-black text-emerald-700 font-mono mt-0.5">
                          {matrixData.overallConclusion.statSigPct}% <span className="text-xs font-normal text-gray-600">tổ hợp đạt chuẩn</span>
                        </div>
                        <div className="text-[11px] text-gray-600 mt-0.5">
                          {matrixData.overallConclusion.totalStatSig}/{matrixData.overallConclusion.totalEvaluations} phép thử bắt đúng nhịp tăng/giảm
                        </div>
                      </div>

                      <div className="p-3 rounded-xl bg-gray-50 border border-gray-200 flex flex-col justify-between">
                        <div>
                          <div className="text-[11px] font-bold text-gray-700 uppercase">
                            Cách Đọc Bảng
                          </div>
                          <div className="text-[11px] text-gray-600 mt-0.5">
                            Bấm vào từng ô để xem đồ thị &amp; kiểm định chi tiết của mã đó.
                          </div>
                        </div>
                        <button
                          type="button"
                          onClick={() => setShowValidationGuide(!showValidationGuide)}
                          className="mt-1.5 text-left text-[11px] font-bold text-blue-600 hover:underline flex items-center gap-1"
                        >
                          <ShieldCheck className="w-3.5 h-3.5" />
                          <span>{showValidationGuide ? 'Thu gọn giải thích kiểm định' : 'Xem giải thích Giả thuyết H₀/H₁ & Chỉ số'}</span>
                        </button>
                      </div>
                    </div>

                    {/* Collapsible Statistical Hypothesis Testing, Rejection Regions & Metric Dictionary */}
                    {showValidationGuide && (
                      <div className="pt-3 border-t border-gray-200 space-y-3 text-[11px]">
                        <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
                          <div className="p-3 rounded-xl bg-blue-50/50 border border-blue-200 space-y-1.5">
                            <div className="font-bold text-blue-900 text-xs">
                              A1. Kiểm định chính — Welch’s t-test 2 mẫu (Bắt Xu Hướng · α = 0.05)
                            </div>
                            <div className="text-gray-700">
                              <strong>• Mẫu dữ liệu:</strong> Chia toàn bộ ~250–750 phiên ngày làm 2 nhóm: <strong>Giữ cổ phiếu</strong> (<span className="font-mono">r_giữ</span>) và <strong>Đứng ngoài cầm tiền</strong> (<span className="font-mono">r_ngoài</span>).
                            </div>
                            <div className="text-gray-700">
                              <strong>• Giả thuyết (H₀ / H₁):</strong> <span className="font-mono">H₀: μ_giữ ≤ μ_ngoài</span> (mô hình không phân biệt được pha tăng/giảm) vs <span className="font-mono">H₁: μ_giữ &gt; μ_ngoài</span> (khi giữ hàng cổ phiếu tăng mạnh hơn hẳn lúc đứng ngoài).
                            </div>
                            <div className="text-gray-700">
                              <strong>• Vùng bác bỏ H₀:</strong> Tính <span className="font-mono">t = (r̄₁ - r̄₀) / √(s₁²/n₁ + s₀²/n₀)</span>; bác bỏ khi <strong><span className="font-mono">p_trend &lt; 0.05</span></strong> (độ tin cậy 95%).
                            </div>
                          </div>

                          <div className="p-3 rounded-xl bg-emerald-50/50 border border-emerald-200 space-y-1.5">
                            <div className="font-bold text-emerald-900 text-xs">
                              A2. Kiểm định bổ trợ — Paired t-test ghép cặp hàng ngày (Alpha vs Buy &amp; Hold)
                            </div>
                            <div className="text-gray-700">
                              <strong>• Mẫu dữ liệu:</strong> Độ chênh lợi nhuận ngày ròng (đã trừ 0.25% phí/vòng): <span className="font-mono">d_t = r_chiến_lược,t − r_cổ_phiếu,t</span>.
                            </div>
                            <div className="text-gray-700">
                              <strong>• Giả thuyết (H₀ / H₁):</strong> <span className="font-mono">H₀: μ_d ≤ 0</span> (đánh theo mô hình không hơn gì mua vứt đó) vs <span className="font-mono">H₁: μ_d &gt; 0</span> (tạo Alpha dương vượt trội thực sự).
                            </div>
                            <div className="text-gray-700">
                              <strong>• Vùng bác bỏ H₀:</strong> <strong><span className="font-mono">p_alpha &lt; 0.05</span></strong> (kèm kiểm định Nhị thức tỷ lệ thắng <span className="font-mono">Binom p &lt; 0.05</span> nếu ≥ 5 lệnh).
                            </div>
                          </div>
                        </div>

                        <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
                          <div className="p-2.5 rounded-xl bg-gray-50 border border-gray-200">
                            <div className="font-bold text-gray-900">Lợi nhuận &amp; Alpha vs Buy &amp; Hold</div>
                            <div className="text-gray-600 mt-0.5">
                              <strong>Lợi nhuận:</strong> % lãi/lỗ thực tế sau 0.25% phí &amp; trượt giá. <strong>Alpha:</strong> Lãi mô hình trừ lãi Mua &amp; Giữ; dương (+) là thắng thị trường.
                            </div>
                          </div>
                          <div className="p-2.5 rounded-xl bg-gray-50 border border-gray-200">
                            <div className="font-bold text-gray-900">Sharpe, Sortino &amp; Calmar</div>
                            <div className="text-gray-600 mt-0.5">
                              <strong>Sharpe:</strong> Lãi vượt tiết kiệm (Rf=5%) chia độ rung lắc (≥ 0.4 là đạt chuẩn). <strong>Sortino:</strong> Chỉ phạt lúc lỗ (≥ 1.0 là tốt). <strong>Calmar:</strong> CAGR chia MDD.
                            </div>
                          </div>
                          <div className="p-2.5 rounded-xl bg-gray-50 border border-gray-200">
                            <div className="font-bold text-gray-900">Tiêu chí Kết luận (Cân bằng)</div>
                            <div className="text-gray-600 mt-0.5">
                              <strong>Đạt chuẩn:</strong> <span className="font-mono">p_trend &lt; 0.05</span> + Lãi &gt; 0% + Sharpe ≥ 0.4. <strong>Khả quan:</strong> <span className="font-mono">p_trend &lt; 0.15</span> (Lãi &gt; 0%), hoặc <span className="font-mono">p_alpha &lt; 0.10</span>, hoặc Alpha &gt; 0 &amp; Sharpe ≥ 0.2.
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
                      Hệ thống đang backtest đồng thời 5 mô hình tinh gọn (gồm 2 mô hình phi tuyến khối lượng) × 3 bộ tham số = 15 cấu hình.
                    </div>
                  </div>
                )}

                {/* VIEW 1: STOCK × MODEL MATRIX (BEST PARAMS OR ALL 15 PARAMS) */}
                {!matrixLoading && matrixSubTab === 'stock_matrix' && matrixData?.rows && (
                  <div className="bg-white rounded-2xl p-5 border border-gray-200 shadow-sm space-y-4">
                    {/* Simplified Toolbar */}
                    <div className="flex flex-col xl:flex-row xl:items-center justify-between gap-2.5 border-b border-gray-100 pb-3">
                      <div className="flex flex-wrap items-center gap-2">
                        {/* Metric Display Toggle */}
                        <div className="inline-flex p-0.5 bg-gray-100 rounded-xl text-xs font-semibold">
                          {([
                            { id: 'return', label: 'Lợi Nhuận (%)' },
                            { id: 'sharpe', label: 'Sharpe' },
                            { id: 'trend_p', label: 'Kiểm định (p)' }
                          ] as const).map((mv) => (
                            <button
                              key={mv.id}
                              type="button"
                              onClick={() => setMatrixMetricView(mv.id)}
                              className={`px-3 py-1 rounded-lg transition ${
                                matrixMetricView === mv.id ? 'bg-white text-blue-600 font-bold shadow-xs' : 'text-gray-600'
                              }`}
                            >
                              {mv.label}
                            </button>
                          ))}
                        </div>

                        {/* Parameter Mode Toggle */}
                        <div className="inline-flex p-0.5 bg-gray-100 rounded-xl text-xs font-semibold">
                          <button
                            type="button"
                            onClick={() => setMatrixParamMode('best')}
                            className={`px-3 py-1 rounded-lg transition ${
                              matrixParamMode === 'best' ? 'bg-blue-600 text-white font-bold shadow-xs' : 'text-gray-600'
                            }`}
                          >
                            Theo 5 mô hình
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
                        {/* Sector Filter inside current matrix */}
                        <select
                          value={matrixSectorFilter}
                          onChange={(e) => {
                            setMatrixSectorFilter(e.target.value);
                            setMatrixPage(1);
                          }}
                          className="px-2.5 py-1.5 text-xs bg-gray-50 border border-gray-200 rounded-xl font-semibold text-gray-700 focus:outline-none"
                        >
                          <option value="ALL">Tất cả ngành ({matrixData.rows.length} mã)</option>
                          {matrixAvailableSectors.map((sec) => (
                            <option key={sec} value={sec}>{sec}</option>
                          ))}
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
                        Bấm vào từng ô để xem đồ thị và kiểm định chi tiết ({matrixData.startDate} ──► {matrixData.endDate}). Khung viền xanh dương đánh dấu mô hình tối ưu nhất của mã.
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
                                      className="py-2.5 px-2.5 text-center cursor-pointer hover:bg-slate-100 min-w-[132px] transition-colors"
                                      title={`${MODEL_HOVER_TIPS[mId] || (matrixData.modelNames?.[mId] || mId)} (Bấm để sắp xếp theo mô hình này)`}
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
                                      const primaryVal =
                                        matrixMetricView === 'sharpe'
                                          ? `${cell.sharpeRatio}`
                                          : matrixMetricView === 'trend_p'
                                          ? `p=${Number(cell.trendPValue ?? 1).toFixed(3)}`
                                          : `${cell.strategyReturn >= 0 ? '+' : ''}${cell.strategyReturn}%`;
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
                                            title={`${row.ticker} × ${cell.paramLabel}: Lợi nhuận ${cell.strategyReturn >= 0 ? '+' : ''}${cell.strategyReturn}% | Alpha vs B&H: ${cell.alpha >= 0 ? '+' : ''}${cell.alpha}% | Sharpe: ${cell.sharpeRatio} | Win Rate: ${cell.winRate}% | p_trend=${cell.trendPValue ?? cell.pValue}. Bấm để xem chi tiết!`}
                                          >
                                            <div className="flex items-center justify-between gap-1.5">
                                              <span
                                                className={`font-mono font-bold text-[13px] tabular-nums ${
                                                  matrixMetricView === 'trend_p'
                                                    ? cell.isTrendSig
                                                      ? 'text-emerald-700'
                                                      : 'text-slate-700'
                                                    : cell.strategyReturn > 0
                                                    ? 'text-emerald-700'
                                                    : cell.strategyReturn < 0
                                                    ? 'text-rose-600'
                                                    : 'text-slate-600'
                                                }`}
                                              >
                                                {primaryVal}
                                              </span>
                                              {cell.verdict === 'top' && (
                                                <span className="text-[9px] font-bold px-1.5 py-0.2 rounded bg-emerald-100 text-emerald-800">
                                                  Đạt
                                                </span>
                                              )}
                                            </div>
                                            <div className="text-[10px] font-mono text-slate-500 truncate mt-0.5">
                                              {cell.paramLabel}
                                            </div>
                                          </button>
                                        </td>
                                      );
                                    })
                                  : visibleParamGrid.map((pg: any) => {
                                      const cell = row.variants?.[pg.key];
                                      if (!cell) return <td key={pg.key} className="p-1 text-center text-gray-300">—</td>;
                                      const isBestOverall = row.bestParamKey === pg.key;
                                      const primaryVal =
                                        matrixMetricView === 'sharpe'
                                          ? `${cell.sharpeRatio}`
                                          : matrixMetricView === 'trend_p'
                                          ? `p=${Number(cell.trendPValue ?? 1).toFixed(3)}`
                                          : `${cell.strategyReturn >= 0 ? '+' : ''}${cell.strategyReturn}%`;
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
                                            className={`w-full px-2 py-2 rounded-lg border text-center transition cursor-pointer ${accentClass} ${
                                              isBestOverall ? 'ring-1 ring-blue-600 bg-blue-50/25' : ''
                                            }`}
                                            title={`Sharpe: ${cell.sharpeRatio} | Win Rate: ${cell.winRate}% | p_trend=${cell.trendPValue ?? 1}`}
                                          >
                                            <div
                                              className={`font-mono font-bold text-xs tabular-nums ${
                                                cell.strategyReturn >= 0 ? 'text-emerald-700' : 'text-rose-600'
                                              }`}
                                            >
                                              {primaryVal}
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
              </>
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
                <div className="bg-white rounded-2xl border border-gray-200 shadow-2xl max-w-5xl w-full max-h-[92vh] overflow-y-auto p-6 space-y-5">
                  {/* Modal Header */}
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-gray-200 pb-4">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xl font-black text-gray-900">{selectedCell.ticker}</span>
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
                        Mô hình: <strong className="text-gray-900">{selectedCell.modelName}</strong> — Bộ tham số:{' '}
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
                          setActiveTab('backtest');
                        }}
                        className="px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-xl text-xs font-bold flex items-center gap-1.5"
                      >
                        <Play className="w-3.5 h-3.5 fill-current" />
                        <span>Mở Sang Tab I Tinh Chỉnh</span>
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
                      <h5 className="text-xs font-bold text-gray-900 uppercase tracking-wider flex items-center gap-1.5">
                        <ShieldCheck className="w-4 h-4 text-blue-600" />
                        <span>Báo Cáo Kiểm Định Định Lượng &amp; Kết Luận Cho Tổ Hợp Này</span>
                      </h5>
                      <span className="text-xs font-bold text-blue-700 font-mono">
                        {selectedCell.cell.isTrendSig ? 'Welch p_trend < 0.05 (Đạt 95%)' : `p_trend = ${selectedCell.cell.trendPValue ?? selectedCell.cell.pValue}`}
                      </span>
                    </div>

                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-xs">
                      <div
                        className="bg-white p-2.5 rounded-xl border border-gray-200 cursor-help"
                        title="Lợi nhuận mô hình sau phí 0.25%/vòng so với mua và nắm giữ cổ phiếu (Buy & Hold)."
                      >
                        <div className="text-gray-500 text-[11px]">Lợi Nhuận Mô Hình</div>
                        <div className={`text-base font-black font-mono ${selectedCell.cell.strategyReturn >= 0 ? 'text-emerald-700' : 'text-rose-700'}`}>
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
                        <div className="text-gray-500 text-[11px]">Kiểm Định Xu Hướng</div>
                        <div className="text-base font-black font-mono text-gray-900">
                          p = {selectedCell.cell.trendPValue ?? selectedCell.cell.pValue}
                        </div>
                        <div className={`text-[10px] font-semibold ${selectedCell.cell.isTrendSig ? 'text-emerald-600' : 'text-gray-500'}`}>
                          Giữ {selectedCell.cell.trendMeanInPct ?? 0}% vs Ngoài {selectedCell.cell.trendMeanOutPct ?? 0}%/n
                        </div>
                      </div>

                      <div
                        className="bg-white p-2.5 rounded-xl border border-gray-200 cursor-help"
                        title="Chỉ số Sharpe (lợi nhuận vượt tiết kiệm trên mỗi đơn vị rủi ro) và mức sụt giảm vốn tối đa (MDD)."
                      >
                        <div className="text-gray-500 text-[11px]">Sharpe &amp; Sụt Vốn (MDD)</div>
                        <div className="text-base font-black font-mono text-gray-900">
                          Sharpe {selectedCell.cell.sharpeRatio}
                        </div>
                        <div className="text-[10px] text-rose-600 font-semibold">
                          Sụt tối đa: -{selectedCell.cell.maxDrawdown}%
                        </div>
                      </div>

                      <div
                        className="bg-white p-2.5 rounded-xl border border-gray-200 cursor-help"
                        title="Tỷ lệ vòng lệnh có lãi và Hệ số lợi nhuận (Tổng lãi / Tổng lỗ)."
                      >
                        <div className="text-gray-500 text-[11px]">Thống Kê Lệnh</div>
                        <div className="text-base font-black font-mono text-gray-900">
                          {selectedCell.cell.winRate}% ({selectedCell.cell.totalTrades} lệnh)
                        </div>
                        <div className="text-[10px] text-gray-500">
                          Profit Factor: <strong>{selectedCell.cell.profitFactor}</strong>
                        </div>
                      </div>
                    </div>

                    <div className="bg-blue-50/80 border border-blue-200 rounded-xl p-3 text-xs text-blue-950">
                      <strong>Kết luận kiểm định: </strong>
                      {selectedCell.cell.verdict === 'top'
                        ? `Tổ hợp ${selectedCell.ticker} × ${selectedCell.cell.paramLabel} ĐẠT CHUẨN: Welch t-test xác nhận nắm giữ lãi hơn đứng ngoài rõ rệt (${selectedCell.cell.trendMeanInPct ?? 0}% vs ${selectedCell.cell.trendMeanOutPct ?? 0}%/phiên, p_trend = ${selectedCell.cell.trendPValue ?? selectedCell.cell.pValue} < 0.05), Lợi nhuận ${selectedCell.cell.strategyReturn >= 0 ? '+' : ''}${selectedCell.cell.strategyReturn}% và Sharpe ${selectedCell.cell.sharpeRatio} ≥ 0.4.`
                        : selectedCell.cell.verdict === 'ok'
                        ? `Tổ hợp ${selectedCell.ticker} × ${selectedCell.cell.paramLabel} ở mức KHẢ QUAN: có dấu hiệu bắt nhịp hoặc lợi thế (p_trend = ${selectedCell.cell.trendPValue ?? selectedCell.cell.pValue}, p_alpha = ${selectedCell.cell.alphaPValue ?? 1}, Alpha ${selectedCell.cell.alpha >= 0 ? '+' : ''}${selectedCell.cell.alpha}%, Sharpe = ${selectedCell.cell.sharpeRatio}) nhưng chưa hội tụ đồng thời p_trend < 0.05 và Sharpe ≥ 0.4.`
                        : `Tổ hợp ${selectedCell.ticker} × ${selectedCell.cell.paramLabel} CHƯA ĐẠT: chưa chứng minh được lợi thế thống kê đủ mạnh (p_trend = ${selectedCell.cell.trendPValue ?? selectedCell.cell.pValue}, Lợi nhuận ${selectedCell.cell.strategyReturn}%). Khuyến nghị thử mô hình hoặc tham số khác cho ${selectedCell.ticker}.`}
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
                            {showRiskExitsOnChart ? '✓ Đang hiện Cắt lỗ/Chốt lời' : '+ Hiện Cắt lỗ/Chốt lời'}
                          </button>
                        </div>
                        <div className="flex flex-wrap items-center gap-3 text-[10px] font-bold text-gray-600">
                          <span className="text-emerald-700">▲ MUA (Mô hình)</span>
                          <span className="text-rose-600">▼ BÁN (Mô hình)</span>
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

            {/* II.2: SCREENER TABLE WITH DISTRIBUTION BAR, CLASSIFICATION & SORTING */}
            {matrixSubTab === 'screener' && (
              <div className="bg-white rounded-2xl p-5 border border-gray-200 shadow-sm space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-gray-100 pb-3">
                  <div>
                    <h4 className="text-sm font-bold text-gray-900 flex flex-wrap items-center gap-2">
                      <span>Bảng Quét Tín Hiệu &amp; Phân Bố Thị Trường</span>
                      <span className="font-mono px-2 py-0.5 rounded-lg bg-blue-100 text-blue-900 font-bold text-xs">
                        {STRATEGIES_LIST.find((s) => s.id === screenerModelId)?.shortName || screenerModelId}
                      </span>
                      <span className="font-mono px-2 py-0.5 rounded-lg bg-emerald-100 text-emerald-900 font-bold text-xs">
                        {screenerBasket} ({screenerData.length} Mã)
                      </span>
                      {screenerRange?.startDate && (
                        <span className="font-mono px-2 py-0.5 rounded-lg bg-gray-100 text-gray-600 font-semibold text-[11px]">
                          {screenerRange.startDate} ──► {screenerRange.endDate}
                        </span>
                      )}
                    </h4>
                    <p className="text-xs text-gray-500 mt-0.5">
                      Quét tín hiệu trên toàn bộ thị trường (tới ~1.120 mã HOSE + HNX), theo dõi phân bố tỷ lệ đoán đúng và sắp xếp theo Sharpe, lợi nhuận hoặc khối lượng.
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => triggerScreener(screenerModelId, screenerBasket, screenerTimeframe)}
                    disabled={screenerLoading}
                    className="px-3.5 py-1.5 bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold rounded-xl transition shadow-xs flex items-center gap-1.5 shrink-0"
                  >
                    <Play className="w-3.5 h-3.5 fill-current" />
                    <span>{screenerLoading ? 'Đang quét...' : `Quét Lại (${screenerBasket})`}</span>
                  </button>
                </div>

                {/* Compact 1-Row Screener Control Bar: Model + Scope + Timeframe */}
                <div className="bg-gray-50/80 p-3.5 rounded-2xl border border-gray-200 space-y-2.5">
                  <div className="flex flex-col xl:flex-row xl:items-center justify-between gap-2.5">
                    <div className="flex flex-wrap items-center gap-2">
                      {/* 1. Model Dropdown */}
                      <div className="flex items-center gap-1.5">
                        <span className="text-[11px] font-bold text-gray-500 uppercase">1. Mô hình:</span>
                        <select
                          value={screenerModelId}
                          onChange={(e) => {
                            setScreenerModelId(e.target.value);
                            triggerScreener(e.target.value, screenerBasket, screenerTimeframe);
                          }}
                          className="px-2.5 py-1.5 text-xs bg-white border border-gray-200 rounded-xl font-bold text-gray-800 focus:outline-none focus:border-blue-500"
                        >
                          <optgroup label="Nhóm Phi Tuyến &amp; Khối Lượng">
                            <option value="mfi_nonlinear">MFI Dòng Tiền × Nén Biến Động</option>
                            <option value="vwap_keltner_breakout">VWAP × Keltner Breakout</option>
                          </optgroup>
                          <optgroup label="Nhóm Kinh Điển">
                            <option value="ma_cross">MA Crossover (5/20)</option>
                            <option value="rsi_pullback">RSI(14) Đảo Chiều</option>
                            <option value="bollinger_bands">Bollinger Bands</option>
                          </optgroup>
                        </select>
                      </div>

                      {/* 2. Scope Dropdown */}
                      <div className="flex items-center gap-1.5">
                        <span className="text-[11px] font-bold text-gray-500 uppercase">2. Phạm vi:</span>
                        <select
                          value={screenerBasket}
                          onChange={(e) => {
                            setScreenerBasket(e.target.value);
                            triggerScreener(screenerModelId, e.target.value, screenerTimeframe);
                          }}
                          className="px-2.5 py-1.5 text-xs bg-white border border-gray-200 rounded-xl font-bold text-gray-800 focus:outline-none focus:border-blue-500"
                        >
                          <optgroup label="Chỉ số &amp; Toàn sàn">
                            <option value="VN30">VN30 (30 Mã)</option>
                            <option value="HNX30">HNX30 (30 Mã)</option>
                            <option value="HOSE">Sàn HOSE (~769 Mã)</option>
                            <option value="ALL">Toàn Thị Trường (~1.120 Mã)</option>
                            <option value="TOP50">Top 50 Dẫn Dắt</option>
                          </optgroup>
                          <optgroup label="Theo Ngành">
                            <option value="NGAN_HANG">Ngân Hàng</option>
                            <option value="CHUNG_KHOAN">Chứng Khoán</option>
                            <option value="BAT_DONG_SAN">Bất Động Sản</option>
                            <option value="THEP">Thép &amp; Vật Liệu</option>
                            <option value="DAU_KHI">Dầu Khí</option>
                            <option value="CONG_NGHE">Công Nghệ</option>
                            <option value="BAN_LE">Bán Lẻ</option>
                          </optgroup>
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
                              setScreenerBasket(customScreenerInput.trim());
                              triggerScreener(screenerModelId, customScreenerInput.trim(), screenerTimeframe);
                            }
                          }}
                          placeholder="Hoặc mã: HPG, FPT..."
                          className="w-36 px-2.5 py-1.5 text-xs bg-white border border-gray-200 rounded-xl focus:outline-none focus:border-blue-500 font-mono font-bold"
                        />
                        {customScreenerInput.trim() && (
                          <button
                            type="button"
                            onClick={() => {
                              setScreenerBasket(customScreenerInput.trim());
                              triggerScreener(screenerModelId, customScreenerInput.trim(), screenerTimeframe);
                            }}
                            className="px-2.5 py-1.5 bg-blue-600 text-white rounded-xl text-xs font-bold"
                          >
                            Quét
                          </button>
                        )}
                      </div>
                    </div>

                    {/* 3. Timeframe Selector */}
                    <div className="flex items-center gap-1.5 shrink-0 self-start xl:self-auto">
                      <span className="text-[11px] font-bold text-gray-500 uppercase">3. Kỳ:</span>
                      <div className="flex items-center gap-1 bg-white p-0.5 rounded-xl border border-gray-200 text-xs font-semibold">
                        {[
                          { id: '6m', label: '6 Tháng' },
                          { id: '1y', label: '1 Năm' },
                          { id: '3y', label: '3 Năm' },
                          { id: 'all', label: 'Toàn Bộ' }
                        ].map((tf) => (
                          <button
                            key={tf.id}
                            type="button"
                            onClick={() => {
                              setScreenerTimeframe(tf.id);
                              triggerScreener(screenerModelId, screenerBasket, tf.id);
                            }}
                            className={`px-2.5 py-1 rounded-lg text-xs transition ${
                              screenerTimeframe === tf.id
                                ? 'bg-blue-600 text-white font-bold shadow-xs'
                                : 'text-gray-600 hover:text-gray-900'
                            }`}
                          >
                            {tf.label}
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>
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
                      label: 'Đạt chuẩn (p < 0.05 & Lãi)',
                      shortLabel: 'Đạt chuẩn',
                      count: topCount,
                      barClass: 'bg-emerald-500 hover:bg-emerald-600 text-white',
                      dotClass: 'bg-emerald-500',
                      activePill: 'bg-emerald-100 border-emerald-500 text-emerald-900 font-bold ring-1 ring-emerald-500',
                      idlePill: 'bg-white border-emerald-200 text-emerald-800 hover:bg-emerald-50',
                      tip: 'Mô hình vượt kiểm định xu hướng Welch (p < 0.05), có lãi ròng và Sharpe tốt. Bấm để lọc danh sách.'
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
                      tip: 'Mô hình có tín hiệu lợi thế hoặc Alpha dương trên cổ phiếu này. Bấm để lọc danh sách.'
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
                      tip: 'Mô hình chưa phát sinh vòng lệnh khép kín nào trong khung thời gian đã chọn. Bấm để lọc danh sách.'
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
                      tip: 'Chưa chứng minh được lợi thế thống kê trên cổ phiếu này (p ≥ 0.05 hoặc âm). Bấm để lọc danh sách.'
                    }
                  ];

                  const buyCount = screenerData.filter((i: any) => i.latestSignal?.startsWith('MUA')).length;
                  const holdCount = screenerData.filter(
                    (i: any) => !i.latestSignal?.startsWith('MUA') && !i.latestSignal?.startsWith('BÁN')
                  ).length;
                  const sellCount = screenerData.filter((i: any) => i.latestSignal?.startsWith('BÁN')).length;

                  const signalCards = [
                    {
                      id: 'BUY' as const,
                      label: 'Tín Hiệu MUA',
                      count: buyCount,
                      dotClass: 'bg-emerald-600',
                      activeCard: 'bg-emerald-100 border-emerald-500 ring-2 ring-emerald-500',
                      idleCard: 'bg-emerald-50/70 border-emerald-200 hover:bg-emerald-100/80',
                      titleClass: 'text-emerald-800',
                      valueClass: 'text-emerald-700',
                      tip: 'Toàn bộ cổ phiếu đang phát tín hiệu MUA trong 10 phiên gần nhất theo mô hình đang chọn. Bấm để lọc danh sách.'
                    },
                    {
                      id: 'HOLD' as const,
                      label: 'Nắm Giữ / Chờ Xác Nhận',
                      count: holdCount,
                      dotClass: 'bg-slate-500',
                      activeCard: 'bg-slate-200 border-slate-500 ring-2 ring-slate-500',
                      idleCard: 'bg-white border-slate-200 hover:bg-slate-100',
                      titleClass: 'text-slate-700',
                      valueClass: 'text-slate-800',
                      tip: 'Các cổ phiếu đang trong trạng thái nắm giữ hoặc chờ điểm cắt xác nhận tiếp theo. Bấm để lọc danh sách.'
                    },
                    {
                      id: 'SELL' as const,
                      label: 'Tín Hiệu BÁN / Thoát',
                      count: sellCount,
                      dotClass: 'bg-rose-600',
                      activeCard: 'bg-rose-100 border-rose-500 ring-2 ring-rose-500',
                      idleCard: 'bg-rose-50/70 border-rose-200 hover:bg-rose-100/80',
                      titleClass: 'text-rose-800',
                      valueClass: 'text-rose-700',
                      tip: 'Các cổ phiếu vừa kích hoạt tín hiệu BÁN hoặc thoát vị thế theo mô hình. Bấm để lọc danh sách.'
                    }
                  ];

                  const pct = (v: number) => (total > 0 ? ((v / total) * 100).toFixed(1) : '0.0');

                  return (
                    <div className="bg-slate-50 rounded-2xl p-4 border border-slate-200 space-y-3">
                      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-2 text-xs font-bold text-gray-800 uppercase tracking-wider">
                          <BarChart2 className="w-4 h-4 text-blue-600" />
                          <span>Phân Bổ Mức Độ Kiểm Định Mô Hình ({total} Mã)</span>
                        </div>
                        {total > 0 && (
                          <div className="flex flex-wrap items-center gap-2 text-[11px]">
                            <span className="px-2 py-0.5 rounded-full bg-white border border-emerald-200 text-emerald-700 font-semibold">
                              Đạt chuẩn: <strong>{topCount}/{total} ({pct(topCount)}%)</strong>
                            </span>
                            <span className="px-2 py-0.5 rounded-full bg-white border border-amber-200 text-amber-700 font-semibold">
                              Khả quan: <strong>{okCount}/{total}</strong>
                            </span>
                            <span className="px-2 py-0.5 rounded-full bg-white border border-rose-200 text-rose-700 font-semibold">
                              Chưa đạt: <strong>{poorCount}/{total}</strong>
                            </span>
                          </div>
                        )}
                      </div>

                      {/* Stacked Horizontal Validation Tier Distribution Bar */}
                      {total > 0 && (
                        <div className="space-y-2">
                          <div className="h-6 w-full rounded-full overflow-hidden flex bg-gray-200 shadow-inner">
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
                                  className={`h-full transition flex items-center justify-center text-[10px] font-black whitespace-nowrap px-1 ${seg.barClass} ${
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
                            <div className={`text-lg font-black mt-0.5 font-mono ${card.valueClass}`}>
                              {card.count} mã <span className="text-xs font-semibold opacity-80">({pct(card.count)}%)</span>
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
                        setScreenerConsensusFilter('ALL');
                        setScreenerVerdictBucket('ALL');
                        setScreenerIndustryFilter('ALL');
                        setScreenerExchangeFilter('ALL');
                        setScreenerPage(1);
                      }}
                      className={`px-2.5 py-1.5 rounded-xl border transition ${
                        screenerFilter === 'ALL' &&
                        screenerConsensusFilter === 'ALL' &&
                        screenerVerdictBucket === 'ALL' &&
                        screenerIndustryFilter === 'ALL' &&
                        screenerExchangeFilter === 'ALL'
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

                    {/* 5-Model Consensus Filter */}
                    <select
                      value={screenerConsensusFilter}
                      onChange={(e) => {
                        setScreenerConsensusFilter(e.target.value as any);
                        setScreenerPage(1);
                      }}
                      className="px-2.5 py-1.5 bg-gray-50 border border-gray-200 rounded-xl font-semibold text-gray-700 focus:outline-none"
                      title="Lọc cổ phiếu có ≥ 2/5 mô hình đồng thuận MUA hoặc BÁN trong 10 phiên gần nhất"
                    >
                      <option value="ALL">Đồng thuận: Tất cả</option>
                      <option value="ANY_2PLUS">Đồng thuận ≥ 2/5</option>
                      <option value="BUY_2PLUS">≥ 2/5 cùng MUA</option>
                      <option value="SELL_2PLUS">≥ 2/5 cùng BÁN</option>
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

                    {/* Classification by Sector */}
                    <select
                      value={screenerIndustryFilter}
                      onChange={(e) => {
                        setScreenerIndustryFilter(e.target.value);
                        setScreenerPage(1);
                      }}
                      className="px-2.5 py-1.5 bg-gray-50 border border-gray-200 rounded-xl font-semibold text-gray-700 focus:outline-none"
                    >
                      <option value="ALL">Phân loại Ngành: Tất cả</option>
                      {screenerAvailableIndustries.map((ind) => (
                        <option key={ind} value={ind}>{ind}</option>
                      ))}
                    </select>

                    {/* Classification by Exchange */}
                    <select
                      value={screenerExchangeFilter}
                      onChange={(e) => {
                        setScreenerExchangeFilter(e.target.value as any);
                        setScreenerPage(1);
                      }}
                      className="px-2.5 py-1.5 bg-gray-50 border border-gray-200 rounded-xl font-semibold text-gray-700 focus:outline-none"
                    >
                      <option value="ALL">Sàn: Tất cả</option>
                      <option value="HOSE">Sàn HOSE</option>
                      <option value="HNX">Sàn HNX</option>
                    </select>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    {/* Sort Selector */}
                    <div className="flex items-center gap-1 bg-gray-50 border border-gray-200 rounded-xl px-2 py-1">
                      <span className="text-[11px] font-bold text-gray-500">Sắp xếp:</span>
                      <select
                        value={screenerSortBy}
                        onChange={(e) => {
                          setScreenerSortBy(e.target.value as any);
                          setScreenerPage(1);
                        }}
                        className="bg-transparent text-xs font-bold text-gray-800 focus:outline-none"
                      >
                        <option value="sharpeRatio">Chỉ số Sharpe</option>
                        <option value="consensusScore">Đồng thuận 5 mô hình</option>
                        <option value="trendPValue">Kiểm định (p_trend)</option>
                        <option value="returnPct">Lợi nhuận Mô hình (%)</option>
                        <option value="alpha">Alpha vs Buy &amp; Hold (%)</option>
                        <option value="winRate">Tỷ lệ đoán đúng (Win Rate)</option>
                        <option value="volumeRatio">Đột biến Khối lượng (Vol/MA20)</option>
                        <option value="maxDrawdown">Max Drawdown (%)</option>
                        <option value="ticker">Mã Cổ Phiếu (A-Z)</option>
                      </select>
                      <button
                        type="button"
                        onClick={() => setScreenerSortDir((d) => (d === 'desc' ? 'asc' : 'desc'))}
                        className="px-1.5 py-0.5 rounded bg-white border border-gray-200 text-blue-600 font-black"
                        title="Đảo chiều sắp xếp"
                      >
                        {screenerSortDir === 'desc' ? '↓' : '↑'}
                      </button>
                    </div>

                    <div className="relative w-48">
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
                          className="py-3 px-2.5 cursor-pointer hover:bg-gray-100"
                        >
                          Mã / Doanh Nghiệp {screenerSortBy === 'ticker' ? (screenerSortDir === 'desc' ? '↓' : '↑') : ''}
                        </th>
                        <th className="py-3 px-2 text-right">Giá Hiện Tại</th>
                        <th
                          className="py-3 px-2.5 cursor-help"
                          title="Tín hiệu giao dịch mới nhất xuất hiện trong 10 phiên gần đây của mô hình đang chọn."
                        >
                          Tín Hiệu Hiện Tại
                        </th>
                        <th
                          onClick={() => {
                            if (screenerSortBy === 'consensusScore') setScreenerSortDir((d) => (d === 'desc' ? 'asc' : 'desc'));
                            else { setScreenerSortBy('consensusScore'); setScreenerSortDir('desc'); }
                          }}
                          className="py-3 px-2.5 cursor-pointer hover:bg-gray-100"
                          title="Đếm số mô hình trong bộ 5 mô hình (MA Cross, RSI, Bollinger, MFI, VWAP) cùng phát tín hiệu MUA hoặc BÁN trong 10 phiên gần nhất."
                        >
                          Đồng thuận (5 MH) {screenerSortBy === 'consensusScore' ? (screenerSortDir === 'desc' ? '↓' : '↑') : ''}
                        </th>
                        <th
                          onClick={() => {
                            if (screenerSortBy === 'trendPValue') setScreenerSortDir((d) => (d === 'desc' ? 'asc' : 'desc'));
                            else { setScreenerSortBy('trendPValue'); setScreenerSortDir('desc'); }
                          }}
                          className="py-3 px-2.5 cursor-pointer hover:bg-gray-100"
                          title="Kết quả kiểm định Welch Trend t-test (p_trend < 0.05) xem mô hình có thực sự phân biệt được pha tăng/giảm trên cổ phiếu này hay không."
                        >
                          Kiểm Định {screenerSortBy === 'trendPValue' ? (screenerSortDir === 'desc' ? '↓' : '↑') : ''}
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
                          title="Tổng tỷ suất sinh lời lũy kế của mô hình trong kỳ tính (đã trừ 0.25% phí/trượt giá mỗi vòng lệnh)."
                        >
                          Lợi Nhuận {screenerSortBy === 'returnPct' ? (screenerSortDir === 'desc' ? '↓' : '↑') : ''}
                        </th>
                        <th
                          onClick={() => {
                            if (screenerSortBy === 'alpha') setScreenerSortDir((d) => (d === 'desc' ? 'asc' : 'desc'));
                            else { setScreenerSortBy('alpha'); setScreenerSortDir('desc'); }
                          }}
                          className="py-3 px-2 text-right cursor-pointer hover:bg-gray-100"
                          title="Chênh lệch sinh lời của mô hình so với Mua & Nắm giữ (Buy & Hold). Dương (+) chứng tỏ mô hình hiệu quả hơn giữ thụ động."
                        >
                          Alpha {screenerSortBy === 'alpha' ? (screenerSortDir === 'desc' ? '↓' : '↑') : ''}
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
                          title="Tỷ lệ % số vòng giao dịch khép kín có lợi nhuận dương (> 0%)."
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

                        return (
                          <tr key={item.ticker || idx} className="hover:bg-gray-50/80 transition-colors">
                            <td className="py-2.5 px-2.5">
                              <div className="flex items-center gap-1.5">
                                <span className="font-black text-gray-900 font-mono text-sm">{item.ticker}</span>
                                <span className="text-[10px] px-1.5 py-0.2 rounded bg-gray-100 text-gray-600 font-bold">{item.exchange || 'HOSE'}</span>
                              </div>
                              <div
                                className="text-[11px] text-gray-600 truncate max-w-[230px]"
                                title={`${item.companyName || item.ticker}${item.industry ? ` · Ngành: ${item.industry}` : ''}`}
                              >
                                {item.companyName || item.ticker}
                              </div>
                            </td>
                            <td className="py-2.5 px-2 text-right font-mono font-bold text-gray-900">
                              {Number(item.latestPrice).toLocaleString('vi-VN')} đ
                            </td>
                            <td className="py-2.5 px-2.5">
                              <span
                                className={`px-2 py-0.5 rounded font-bold text-[11px] inline-flex items-center gap-1 ${
                                  isBuy ? 'bg-emerald-100 text-emerald-800' : isSell ? 'bg-rose-100 text-rose-800' : 'bg-gray-100 text-gray-700'
                                }`}
                              >
                                {isBuy && <ArrowUpRight className="w-3.5 h-3.5 text-emerald-600" />}
                                {isSell && <ArrowDownRight className="w-3.5 h-3.5 text-rose-600" />}
                                {item.latestSignal}
                              </span>
                              <div className="text-[10px] text-gray-400 font-mono mt-0.5">{item.signalDate}</div>
                            </td>
                            <td className="py-2.5 px-2.5">
                              {renderConsensusCell(item.consensus)}
                            </td>
                            <td className="py-2.5 px-2.5">
                              <div
                                className="cursor-help"
                                title={`Welch Trend t-test: Giữ ${Number(item.trendMeanInPct ?? 0).toFixed(3)}%/ngày vs Ngoài ${Number(item.trendMeanOutPct ?? 0).toFixed(3)}%/ngày · Alpha p=${Number(item.alphaPValue ?? 1).toFixed(3)}`}
                              >
                                <span className={`px-2 py-0.5 rounded border font-bold text-[11px] inline-block ${vBadgeCls}`}>
                                  {vLbl}
                                </span>
                                <div className="text-[10px] text-gray-500 font-mono mt-0.5">
                                  p={Number(item.trendPValue ?? 1).toFixed(3)}
                                </div>
                              </div>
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
                            <td className={`py-2.5 px-2 text-right font-mono font-bold ${item.returnPct >= 0 ? 'text-emerald-700' : 'text-rose-600'}`}>
                              {item.returnPct >= 0 ? '+' : ''}{item.returnPct}%
                            </td>
                            <td className={`py-2.5 px-2 text-right font-mono font-bold ${(item.alpha ?? 0) >= 0 ? 'text-emerald-700' : 'text-rose-600'}`}>
                              {(item.alpha ?? 0) >= 0 ? '+' : ''}{item.alpha ?? 0}%
                            </td>
                            <td className="py-2.5 px-2 text-right font-mono font-bold text-gray-900">{item.sharpeRatio}</td>
                            <td className="py-2.5 px-2 text-right font-mono font-bold text-gray-800">{item.winRate}%</td>
                            <td className="py-2.5 px-2 text-center">
                              <button
                                type="button"
                                onClick={() => {
                                  const defParams = DEFAULT_STRATEGY_PARAMS[screenerModelId] || {};
                                  setSelectedTicker(item.ticker);
                                  setSelectedStrategyId(screenerModelId);
                                  setModelParams(defParams);
                                  triggerBacktest(item.ticker, screenerModelId, defParams);
                                  setActiveTab('backtest');
                                }}
                                className="px-2.5 py-1 text-xs font-bold text-blue-600 hover:text-white bg-blue-50 hover:bg-blue-600 rounded-lg transition-colors border border-blue-200"
                              >
                                Xem Đồ Thị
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
            )}
          </div>
        )}

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* PILLAR III: MACRO & COMMODITY IMPACT (OIL, GOLD <-> STOCKS)         */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {activeTab === 'macro' && (
          <div className="space-y-6">
            {/* Dynamic AI Guide for Pillar III */}
            <div className="flex items-start gap-2.5 text-xs bg-amber-50/70 border border-amber-200/60 rounded-xl p-3 text-amber-900">
              <Info className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
              <div>
                <span className="font-bold">
                  Hướng dẫn Phân tích Độ nhạy cảm Vĩ mô ({macroTicker} vs {macroData?.macroName || macroSymbol}):{' '}
                </span>
                <span>
                  Hệ số Beta (β ={' '}
                  {macroData?.statistics?.beta !== undefined
                    ? (macroData.statistics.beta >= 0 ? `+` : '') + Number(macroData.statistics.beta).toFixed(3)
                    : '...'}
                  ) đo độ co giãn giá (khi giá thế giới biến động 10%, cổ phiếu {macroTicker} có biến động lý thuyết tương ứng{' '}
                  {macroData?.statistics?.beta !== undefined
                    ? `${(Number(macroData.statistics.beta) * 10).toFixed(1)}%`
                    : '...'}
                  ). Hệ số tương quan r ({macroData?.statistics?.priceCorrelation !== undefined ? Number(macroData.statistics.priceCorrelation).toFixed(2) : '...'}) và Độ trễ Lag giúp bạn nhận biết thời điểm dòng tiền trong nước bắt sóng theo tin tức quốc tế (phản ứng cùng phiên T+0 hay trễ T+1, T+2).
                </span>
              </div>
            </div>

            <div className="bg-white rounded-2xl p-5 border border-gray-200 shadow-sm space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-gray-500 uppercase tracking-wider mb-1.5">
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
                                <span className="font-mono font-black text-gray-900">{st.ticker}</span>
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
                  <label className="block text-xs font-bold text-gray-500 uppercase tracking-wider mb-1.5">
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
                  <span className="font-bold text-gray-400 uppercase tracking-wider text-[11px]">Khung Thời Gian:</span>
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
                      className={`px-2.5 py-1 rounded-lg border transition-all font-semibold ${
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
                  <span className="font-bold text-gray-400 uppercase tracking-wider text-[11px]">Cặp Điển Hình:</span>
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
                  <div className="text-xl font-black text-gray-900 mt-0.5">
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
                  <div className="text-xl font-black text-emerald-600 mt-0.5">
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
                  <div className={`text-xl font-black mt-0.5 ${macroData.statistics.priceCorrelation >= 0 ? 'text-blue-600' : 'text-rose-600'}`}>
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
                  <div className="text-xl font-black text-gray-900 mt-0.5">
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
                    <p className="text-xs text-gray-500">
                      Cột nào cao nhất thể hiện số ngày cổ phiếu {macroTicker} đi sau (hoặc đi trước) tài sản quốc tế {macroData.macroName} (từ -5 đến +5 phiên).
                    </p>
                  </div>
                  <span className="text-xs font-bold text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded-lg border border-emerald-200">
                    ★ Độ trễ phản ứng tối ưu: {macroData.statistics?.optimalLag === 0 ? 'Cùng phiên' : `Sau +${macroData.statistics?.optimalLag} phiên`}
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
                    <p className="text-xs text-gray-500">
                      Cho thấy mức độ gắn kết giữa 2 tài sản biến thiên thế nào theo thời gian (có lúc bám sát, có lúc tách rời).
                    </p>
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
                      <span>Mô Phỏng Cú Sốc Giá Vĩ Mô & Kiểm Định Phản Ứng (Shock Event Simulator)</span>
                    </h3>
                    <p className="text-xs text-gray-500 mt-0.5">
                      Kiểm tra khi <strong className="text-gray-800">{macroData.macroName}</strong> biến động đột ngột (do địa chính trị, OPEC, Fed...), cổ phiếu <strong className="text-blue-600">{macroTicker}</strong> thường phản ứng thế nào trong lịch sử?
                    </p>
                  </div>
                  <span className="text-xs font-semibold px-2.5 py-1 bg-amber-50 text-amber-800 rounded-xl border border-amber-200 self-start sm:self-auto">
                    Mô hình Beta + Thống Kê Sự Kiện Lịch Sử
                  </span>
                </div>

                {/* Preset Tier Buttons & Custom Slider */}
                <div className="space-y-3 bg-gray-50/70 p-4 rounded-xl border border-gray-200/80">
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold text-gray-700 uppercase tracking-wider">Cú sốc {macroData.macroName}:</span>
                      <div className="flex flex-wrap items-center gap-1.5">
                        {[
                          { id: '+3%', val: 3.0, label: '+3% (Tăng vừa)', color: 'text-emerald-700 bg-emerald-50 border-emerald-300' },
                          { id: '+5%', val: 5.0, label: '+5% (Cú sốc mạnh)', color: 'text-emerald-800 bg-emerald-100/80 border-emerald-400 font-black' },
                          { id: '+10%', val: 10.0, label: '+10% (Cực đại)', color: 'text-purple-800 bg-purple-100 border-purple-400 font-black' },
                          { id: '-3%', val: -3.0, label: '-3% (Giảm vừa)', color: 'text-rose-700 bg-rose-50 border-rose-300' },
                          { id: '-5%', val: -5.0, label: '-5% (Giảm mạnh)', color: 'text-rose-800 bg-rose-100/80 border-rose-400 font-black' },
                          { id: '-10%', val: -10.0, label: '-10% (Sập giá)', color: 'text-red-900 bg-red-100 border-red-500 font-black' },
                        ].map((tier) => (
                          <button
                            key={tier.id}
                            onClick={() => {
                              setSelectedShockTier(tier.id);
                              setCustomShockValue(tier.val);
                            }}
                            className={`px-2.5 py-1.5 rounded-lg text-xs font-bold transition-all border ${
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
                      <span className={`text-xs font-mono font-black px-2 py-0.5 rounded border min-w-[55px] text-center ${customShockValue >= 0 ? 'text-emerald-700 bg-emerald-50 border-emerald-200' : 'text-rose-700 bg-rose-50 border-rose-200'}`}>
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
                          className="bg-gradient-to-br from-blue-50/60 to-indigo-50/30 p-4 rounded-xl border border-blue-200 shadow-xs space-y-2 cursor-help group transition hover:border-blue-400"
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
                            <div className={`text-2xl font-black mt-0.5 ${theorRet >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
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
                  <p className="text-xs text-gray-500 mt-0.5">
                    Quét toàn bộ cổ phiếu thị trường theo khung thời gian đang chọn để lọc ra Top mã hưởng lợi mạnh nhất (Beta dương) và Top mã chịu tác động nghịch (Beta âm).
                  </p>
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
                  <span className="font-bold text-gray-500 uppercase tracking-wider text-[11px]">Rổ Cổ Phiếu:</span>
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
                      <span className="text-xs font-black text-emerald-900 flex items-center gap-1.5">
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
                            <span className="w-5 h-5 rounded-full bg-emerald-100 text-emerald-800 font-black text-[11px] flex items-center justify-center">
                              {idx + 1}
                            </span>
                            <div>
                              <div className="flex items-center gap-1.5">
                                <span className="font-black text-gray-900 text-xs font-mono">{item.ticker}</span>
                                {item.is_vn30 && <span className="text-[9px] font-bold bg-blue-50 text-blue-700 px-1 rounded">VN30</span>}
                              </div>
                              <div className="text-[10px] text-gray-500 truncate max-w-[140px]">{item.name}</div>
                            </div>
                          </div>
                          <div className="flex items-center gap-3">
                            <div className="text-right">
                              <div className={`text-xs font-black font-mono ${item.beta >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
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
                      <span className="text-xs font-black text-rose-900 flex items-center gap-1.5">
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
                            <span className="w-5 h-5 rounded-full bg-rose-100 text-rose-800 font-black text-[11px] flex items-center justify-center">
                              {idx + 1}
                            </span>
                            <div>
                              <div className="flex items-center gap-1.5">
                                <span className="font-black text-gray-900 text-xs font-mono">{item.ticker}</span>
                                {item.is_vn30 && <span className="text-[9px] font-bold bg-blue-50 text-blue-700 px-1 rounded">VN30</span>}
                              </div>
                              <div className="text-[10px] text-gray-500 truncate max-w-[140px]">{item.name}</div>
                            </div>
                          </div>
                          <div className="flex items-center gap-3">
                            <div className="text-right">
                              <div className="text-xs font-black text-rose-600 font-mono">β = {item.beta.toFixed(3)}</div>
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
                            <td className="py-2 px-3 font-mono font-black text-gray-900">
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
                            <td className={`py-2 px-3 text-right font-mono font-black ${isPos ? 'text-emerald-600' : 'text-rose-600'}`}>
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

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* PILLAR IV: SECTOR PEER CORRELATION & CONTAGION                     */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {activeTab === 'contagion' && (
          <div className="space-y-6">
            {/* Dynamic AI Guide for Pillar IV */}
            <div className="flex items-start gap-2.5 text-xs bg-indigo-50/70 border border-indigo-200/60 rounded-xl p-3 text-indigo-900">
              <Info className="w-4 h-4 text-indigo-600 shrink-0 mt-0.5" />
              <div>
                <span className="font-bold">
                  Hướng dẫn Lan truyền Sóng Ngành ({peerData?.sectorName || 'Nhóm Cổ Phiếu'}):{' '}
                </span>
                <span>
                  Cổ phiếu đầu tàu ({peerData?.leader || customLeader}) thường hút dòng tiền thông minh và bứt phá trước. Sau 0 đến 1 phiên (T+0, T+1), hiệu ứng lan truyền sẽ kéo các mã cùng ngành tăng theo. Các cặp cổ phiếu có hệ số tương quan r ≥ 0.60 trong ma trận nhiệt bên dưới là những mã có xác suất đồng thuận cao nhất để đánh sóng ngành.
                </span>
              </div>
            </div>

            <div className="bg-white rounded-2xl p-5 border border-gray-200 shadow-sm space-y-4">
              <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                <div>
                  <h3 className="text-sm font-bold text-gray-900 flex flex-wrap items-center gap-2">
                    <Network className="w-4 h-4 text-blue-600" />
                    <span>Mô Hình Tương Quan &amp; Lan Truyền Giá Cùng Ngành (Peer Contagion)</span>
                    {peerData?.startDate && (
                      <span className="font-mono text-[11px] bg-slate-100 text-slate-700 px-2 py-0.5 rounded-lg border border-slate-200 font-semibold">
                        {peerData.startDate} ──► {peerData.endDate} ({peerData.sessions} phiên)
                      </span>
                    )}
                  </h3>
                  <p className="text-xs text-gray-500">
                    Phân tích cổ phiếu Dẫn dắt (Leader) và cổ phiếu Đi sau (Follower). Khi cổ phiếu đầu ngành tăng, xác suất các mã cùng ngành tăng theo là bao nhiêu %?
                  </p>
                </div>

                {/* Timeframe selector */}
                <div className="flex flex-wrap items-center gap-1.5 bg-gray-100 p-1 rounded-xl text-xs font-semibold shrink-0">
                  <span className="font-bold text-gray-400 uppercase tracking-wider text-[10px] px-1.5">Khung:</span>
                  {[
                    { id: '6m', label: '6 Tháng' },
                    { id: '1y', label: '1 Năm' },
                    { id: '3y', label: '3 Năm' },
                    { id: '5y', label: '5 Năm' },
                    { id: 'all', label: 'Toàn Bộ' }
                  ].map((tf) => (
                    <button
                      key={tf.id}
                      onClick={() => {
                        setContagionTimeframe(tf.id as any);
                        setPeerCustomWindow(null);
                        triggerPeerCorrelation(selectedSector, tf.id as any, customLeader, customPeers, isCustomContagion);
                      }}
                      className={`px-2.5 py-1 rounded-lg transition ${
                        !peerCustomWindow && contagionTimeframe === tf.id
                          ? 'bg-white text-blue-600 font-bold shadow-xs'
                          : 'text-gray-600 hover:text-gray-900'
                      }`}
                    >
                      {tf.label}
                    </button>
                  ))}
                  {peerCustomWindow && (
                    <button
                      type="button"
                      onClick={() => {
                        setPeerCustomWindow(null);
                        triggerPeerCorrelation(selectedSector, contagionTimeframe, customLeader, customPeers, isCustomContagion);
                      }}
                      className="px-2 py-1 rounded-lg bg-amber-100 text-amber-800 border border-amber-300 font-bold hover:bg-amber-200 transition"
                    >
                      Đặt lại khung
                    </button>
                  )}
                </div>
              </div>

              {/* UNIFIED 3-COLUMN CONTROL BAR */}
              <div className="pt-3 border-t border-gray-100 grid grid-cols-1 md:grid-cols-12 gap-3 text-xs items-start">
                {/* 1. Sector Preset (3 cols) */}
                <div className="md:col-span-3 space-y-1.5">
                  <label className="block text-xs font-bold text-gray-500 uppercase tracking-wider">
                    1. Rổ Ngành Mẫu
                  </label>
                  <select
                    value={isCustomContagion ? 'CUSTOM' : selectedSector}
                    onChange={(e) => {
                      const val = e.target.value;
                      if (val === 'CUSTOM') {
                        setIsCustomContagion(true);
                      } else {
                        setSelectedSector(val);
                        setIsCustomContagion(false);
                        const sec = sectorPeers.find((s: any) => s.code === val);
                        const leader = sec?.leader || (val === 'THEP' ? 'HPG' : val === 'NGAN_HANG' ? 'VCB' : 'SSI');
                        const peers = sec?.tickers || (val === 'THEP' ? ['HPG', 'HSG', 'NKG'] : ['VCB', 'BID', 'CTG']);
                        setCustomLeader(leader);
                        setCustomPeers(peers);
                        triggerPeerCorrelation(val, contagionTimeframe, leader, peers, false);
                      }
                    }}
                    className="w-full px-3 py-2 text-xs bg-gray-50 border border-gray-200 rounded-xl font-bold focus:bg-white focus:outline-none"
                  >
                    <option value="THEP">Thép & Tôn Mạ (HPG, HSG, NKG)</option>
                    <option value="NGAN_HANG">Ngân Hàng (VCB, BID, CTG, MBB, TCB)</option>
                    <option value="CHUNG_KHOAN">Chứng Khoán (SSI, VND, VCI, HCM)</option>
                    <option value="BAT_DONG_SAN">Bất Động Sản (VHM, VIC, NVL, DXG)</option>
                    <option value="CONG_NGHE">Công Nghệ (FPT, CMG, FOX)</option>
                    <option value="DAU_KHI">Dầu Khí (GAS, PVD, PVS, BSR, PLX)</option>
                    <option value="CUSTOM">-- Tự Chọn Rổ Cổ Phiếu --</option>
                  </select>
                </div>
                {/* 2. Leader Selector (4 cols) */}
                <div className="md:col-span-4 space-y-1.5">
                  <div className="flex items-center justify-between">
                    <label className="block text-xs font-bold text-gray-500 uppercase tracking-wider">
                      2. Cổ Phiếu Dẫn Dắt (Leader)
                    </label>
                    <span className="text-[11px] font-mono font-black text-blue-800 bg-blue-100 px-2 py-0.5 rounded-lg border border-blue-200">
                      {customLeader}
                    </span>
                  </div>
                  <div className="relative">
                    <Search className="w-3.5 h-3.5 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                    <input
                      type="text"
                      placeholder={`Leader: ${customLeader} (Gõ mã để đổi...)`}
                      value={leaderSearchQuery}
                      onChange={(e) => {
                        setLeaderSearchQuery(e.target.value);
                        setShowLeaderDropdown(true);
                      }}
                      onFocus={() => setShowLeaderDropdown(true)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter') {
                          const val = leaderSearchQuery.trim().toUpperCase();
                          if (val) {
                            setCustomLeader(val);
                            const nextPeers = customPeers.includes(val) ? customPeers : [val, ...customPeers];
                            setCustomPeers(nextPeers);
                            setIsCustomContagion(true);
                            setLeaderSearchQuery('');
                            setShowLeaderDropdown(false);
                            triggerPeerCorrelation(selectedSector, contagionTimeframe, val, nextPeers, true);
                          }
                        }
                      }}
                      className="w-full pl-8 pr-7 py-2 text-xs bg-gray-50 border border-gray-200 rounded-xl font-bold focus:bg-white focus:border-blue-500 focus:ring-2 focus:ring-blue-100 focus:outline-none"
                    />
                    {leaderSearchQuery && (
                      <button
                        type="button"
                        onClick={() => {
                          setLeaderSearchQuery('');
                          setShowLeaderDropdown(false);
                        }}
                        className="absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                      >
                        <X className="w-3.5 h-3.5" />
                      </button>
                    )}
                    {showLeaderDropdown && leaderSearchQuery.trim() && (
                      <div className="absolute left-0 right-0 top-full mt-1 bg-white border border-gray-200 rounded-xl shadow-xl z-50 max-h-56 overflow-y-auto divide-y divide-gray-50">
                        {leaderFilteredSuggestions.map((st) => (
                          <button
                            key={st.ticker}
                            type="button"
                            onClick={() => {
                              setCustomLeader(st.ticker);
                              const nextPeers = customPeers.includes(st.ticker) ? customPeers : [st.ticker, ...customPeers];
                              setCustomPeers(nextPeers);
                              setIsCustomContagion(true);
                              setLeaderSearchQuery('');
                              setShowLeaderDropdown(false);
                              triggerPeerCorrelation(selectedSector, contagionTimeframe, st.ticker, nextPeers, true);
                            }}
                            className="w-full text-left px-3 py-2 text-xs hover:bg-blue-50 flex items-center justify-between transition"
                          >
                            <div className="flex items-center gap-2">
                              <span className="font-mono font-black text-gray-900">{st.ticker}</span>
                              <span className="text-[11px] text-gray-500 truncate max-w-[150px]">{st.name}</span>
                            </div>
                            <span className="text-[10px] font-bold text-blue-600 bg-blue-50 px-1.5 py-0.5 rounded">{st.exchange}</span>
                          </button>
                        ))}
                        {leaderFilteredSuggestions.length === 0 && (
                          <div className="p-3 text-[11px] text-gray-400 text-center">Không tìm thấy mã nào</div>
                        )}
                      </div>
                    )}
                  </div>
                </div>

                {/* 3. Peers Selector & Tags (5 cols) */}
                <div className="md:col-span-5 space-y-1.5">
                  <div className="flex items-center justify-between">
                    <label className="block text-xs font-bold text-gray-500 uppercase tracking-wider">
                      3. Các Mã Cùng Ngành ({customPeers.length} mã)
                    </label>
                    <span className="text-[11px] text-gray-400">
                      Nhấp × để xóa hoặc gõ thêm
                    </span>
                  </div>
                  <div className="flex flex-wrap items-center gap-1.5 p-1.5 bg-gray-50 border border-gray-200 rounded-xl min-h-[42px]">
                    {customPeers.map((cp) => {
                      const isLeader = cp === customLeader;
                      return (
                        <span
                          key={cp}
                          className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-lg font-mono font-bold text-xs border ${
                            isLeader
                              ? 'bg-amber-100 text-amber-900 border-amber-300'
                              : 'bg-white text-gray-800 border-gray-200 shadow-2xs'
                          }`}
                        >
                          {cp}
                          {isLeader && <span className="text-[9px] text-amber-700 font-sans font-bold">★ Leader</span>}
                          {!isLeader && (
                            <button
                              type="button"
                              onClick={() => {
                                const next = customPeers.filter((t) => t !== cp);
                                setCustomPeers(next);
                                setIsCustomContagion(true);
                                triggerPeerCorrelation(selectedSector, contagionTimeframe, customLeader, next, true);
                              }}
                              className="text-gray-400 hover:text-rose-600 font-sans text-xs ml-0.5 font-bold"
                            >
                              ×
                            </button>
                          )}
                        </span>
                      );
                    })}

                    {/* Inline Peer Search Input */}
                    <div className="relative flex-1 min-w-[110px]">
                      <input
                        type="text"
                        placeholder="+ Thêm mã..."
                        value={peerSearchQuery}
                        onChange={(e) => {
                          setPeerSearchQuery(e.target.value);
                          setShowPeerDropdown(true);
                        }}
                        onFocus={() => setShowPeerDropdown(true)}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter') {
                            const val = peerSearchQuery.trim().toUpperCase();
                            if (val && !customPeers.includes(val)) {
                              const next = [...customPeers, val];
                              setCustomPeers(next);
                              setIsCustomContagion(true);
                              setPeerSearchQuery('');
                              setShowPeerDropdown(false);
                              triggerPeerCorrelation(selectedSector, contagionTimeframe, customLeader, next, true);
                            }
                          }
                        }}
                        className="w-full px-2 py-1 text-xs bg-transparent border-0 font-bold focus:outline-none placeholder:text-gray-400 placeholder:font-normal"
                      />
                      {showPeerDropdown && peerSearchQuery.trim() && (
                        <div className="absolute left-0 right-0 top-full mt-1 bg-white border border-gray-200 rounded-xl shadow-xl z-50 max-h-52 overflow-y-auto divide-y divide-gray-50 min-w-[190px]">
                          {peerFilteredSuggestions.map((st) => (
                            <button
                              key={st.ticker}
                              type="button"
                              onClick={() => {
                                if (!customPeers.includes(st.ticker)) {
                                  const next = [...customPeers, st.ticker];
                                  setCustomPeers(next);
                                  setIsCustomContagion(true);
                                  triggerPeerCorrelation(selectedSector, contagionTimeframe, customLeader, next, true);
                                }
                                setPeerSearchQuery('');
                                setShowPeerDropdown(false);
                              }}
                              className="w-full text-left px-3 py-2 text-xs hover:bg-blue-50 flex items-center justify-between transition"
                            >
                              <div className="flex items-center gap-2">
                                <span className="font-mono font-black text-gray-900">{st.ticker}</span>
                                <span className="text-[11px] text-gray-500 truncate max-w-[120px]">{st.name}</span>
                              </div>
                              <span className="text-[10px] font-bold text-blue-600 bg-blue-50 px-1.5 py-0.5 rounded">{st.exchange}</span>
                            </button>
                          ))}
                          {peerFilteredSuggestions.length === 0 && (
                            <div className="p-3 text-[11px] text-gray-400 text-center">Không tìm thấy mã nào</div>
                          )}
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              </div>


            </div>



            {/* Correlation Matrix Table */}
            {peerData?.correlationMatrix && peerData?.tickers && (
              <div className="bg-white rounded-2xl p-5 border border-gray-200 shadow-sm space-y-3">
                <div className="flex items-center justify-between border-b border-gray-100 pb-2 flex-wrap gap-2">
                  <h4 className="text-xs font-bold text-gray-800 uppercase tracking-wider flex items-center gap-2">
                    <Activity className="w-4 h-4 text-emerald-600" />
                    <span>Ma Trận Tương Quan Giá (Pearson r)</span>
                    <span
                      title="Hệ số tương quan Pearson (r) đo mức độ đồng biến tuyến tính giữa tỷ suất sinh lời hàng ngày của 2 cổ phiếu. r = 1.0: biến động hoàn toàn cùng chiều. r = 0: độc lập nhau. r = -1.0: hoàn toàn ngược chiều."
                      className="cursor-help text-blue-500 hover:text-blue-700 text-sm"
                    >ⓘ</span>
                  </h4>
                  <span className="text-[11px] text-gray-500">
                    Leader: <span className="font-bold text-blue-600">{peerData.leader}</span>
                    <span className="ml-2 text-gray-400">| ≥0.6: tương quan mạnh · ≥0.4: trung bình · &lt;0.4: yếu</span>
                  </span>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-center text-xs">
                    <thead>
                      <tr className="border-b border-gray-100 bg-gray-50/75">
                        <th className="py-2.5 px-3 text-left font-bold text-gray-600">Mã Cổ Phiếu</th>
                        {peerData.tickers.map((t: string) => (
                          <th key={t} className="py-2.5 px-3 font-bold text-gray-700">
                            {t} {t === peerData.leader && <span className="text-[10px] text-blue-600 font-semibold">(Leader)</span>}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-50">
                      {peerData.correlationMatrix.map((row: any) => (
                        <tr key={row.ticker} className="hover:bg-gray-50/50 transition">
                          <td className="py-2.5 px-3 text-left font-bold text-gray-900 flex items-center gap-1.5">
                            <span className="font-mono">{row.ticker}</span>
                            {row.ticker === peerData.leader && (
                              <span className="px-1.5 py-0.5 rounded text-[10px] bg-blue-100 text-blue-800 font-sans">Leader</span>
                            )}
                          </td>
                          {peerData.tickers.map((col: string) => {
                            const val = row[col];
                            const isSelf = row.ticker === col;
                            const cellBg = isSelf ? 'bg-gray-200 text-gray-400'
                              : val >= 0.7 ? 'bg-blue-700 text-white font-bold'
                              : val >= 0.5 ? 'bg-blue-500 text-white font-bold'
                              : val >= 0.3 ? 'bg-blue-200 text-blue-900 font-semibold'
                              : val >= 0.1 ? 'bg-blue-50 text-blue-700'
                              : val <= -0.3 ? 'bg-rose-500 text-white font-bold'
                              : val <= -0.1 ? 'bg-rose-100 text-rose-800'
                              : 'bg-white text-gray-600';
                            return (
                              <td key={col} className="py-1.5 px-2 font-mono font-medium">
                                <span
                                  className={`inline-block px-2 py-1 rounded-lg text-xs min-w-[42px] text-center cursor-help ${cellBg}`}
                                  title={
                                    isSelf
                                      ? `Đường chéo chính: Tương quan tự thân của ${row.ticker} luôn bằng 1.0`
                                      : `${row.ticker} vs ${col}: r = ${val !== undefined ? val.toFixed(3) : '-'} (${
                                          val >= 0.6
                                            ? 'Đồng thuận rất mạnh'
                                            : val >= 0.4
                                            ? 'Tương quan vừa'
                                            : val >= 0
                                            ? 'Tương quan yếu'
                                            : 'Biến động ngược chiều'
                                        })`
                                  }
                                >
                                  {isSelf ? '—' : val !== undefined ? val.toFixed(2) : '-'}
                                </span>
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <p className="text-[11px] text-gray-500 pt-1">
                  * Hệ số tương quan &gt; 0.60: Rất mạnh, biến động giá của 2 mã gần như song hành. &gt; 0.40: Tương quan vừa. Dưới 0.30: Phân hóa độc lập.
                </p>
              </div>
            )}

            
            {/* Normalized Peer Chart & Co-movement Consensus Views */}
            {peerData?.normalizedSeries && (
              <div className="bg-white rounded-2xl p-5 border border-gray-200 shadow-sm space-y-5">
                {/* Header */}
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-gray-100 pb-3">
                  <div>
                    <h3 className="text-sm font-bold text-gray-900 flex flex-wrap items-center gap-2">
                      <Scale className="w-4 h-4 text-blue-600" />
                      <span>Bước Đi Đồng Thuận &amp; Bám Sóng Đầu Tàu ({peerData.sectorName})</span>
                      {peerData.startDate && (
                        <span className="font-mono text-[11px] bg-blue-50 text-blue-700 px-2 py-0.5 rounded-md border border-blue-100 font-semibold">
                          {peerData.startDate} ──► {peerData.endDate}
                        </span>
                      )}
                    </h3>
                    <p className="text-xs text-gray-500 mt-0.5">
                      Chuẩn hóa mốc 100 theo ngày đầu khung đang chọn để xem mức độ đồng pha với <strong className="text-blue-700">{peerData.leader}</strong>. Kéo thanh timeline dưới đồ thị để tự động tính lại tương quan cho khoảng thời gian mới.
                    </p>
                  </div>

                  {/* Interactive Ticker Pills: Bật/tắt từng mã trên biểu đồ */}
                  <div className="flex flex-wrap items-center gap-1.5 self-start sm:self-auto">
                    <span className="text-[11px] font-bold text-gray-400 uppercase mr-1">Bật/tắt mã:</span>
                    {peerData.tickers.map((t: string) => {
                      const activeList = focusTickers.length > 0 ? focusTickers : [peerData.leader, ...peerData.tickers.filter((x: string) => x !== peerData.leader).slice(0, 2)];
                      const isSelected = activeList.includes(t);
                      const isLdr = t === peerData.leader;

                      return (
                        <button
                          key={t}
                          onClick={() => {
                            if (isSelected) {
                              if (activeList.length > 1) {
                                setFocusTickers(activeList.filter((x) => x !== t));
                              }
                            } else {
                              setFocusTickers([...activeList, t]);
                            }
                          }}
                          className={`px-2.5 py-1 text-xs font-bold rounded-lg border transition-all flex items-center gap-1 cursor-pointer ${
                            isSelected
                              ? isLdr
                                ? 'bg-blue-600 text-white border-blue-600 shadow-xs'
                                : 'bg-emerald-600 text-white border-emerald-600 shadow-xs'
                              : 'bg-gray-100 text-gray-500 border-gray-200 hover:bg-gray-200'
                          }`}
                        >
                          <span>{t}</span>
                          {isLdr && <span className="text-[9px] opacity-90 font-black">★ Leader</span>}
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* The Clean Trajectory Chart */}
                <div className="h-80 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={peerData.normalizedSeries} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" vertical={false} />
                      <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#64748b' }} tickLine={false} minTickGap={40} />
                      <YAxis tick={{ fontSize: 11, fill: '#64748b' }} tickLine={false} axisLine={false} />
                      <Tooltip
                        contentStyle={{ backgroundColor: '#ffffff', borderRadius: '12px', border: '1px solid #e2e8f0', fontSize: '12px' }}
                        formatter={(val: any, name: any) => [
                          `${Number(val).toFixed(1)} điểm (${Number(val) - 100 >= 0 ? '+' : ''}${(Number(val) - 100).toFixed(1)}%)`,
                          name
                        ]}
                      />
                      <Legend />
                      <ReferenceLine y={100} stroke="#94a3b8" strokeDasharray="3 3" />
                      {(() => {
                        const activeList = focusTickers.length > 0 ? focusTickers : [peerData.leader, ...peerData.tickers.filter((x: string) => x !== peerData.leader).slice(0, 2)];
                        const colors = ['#2563eb', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899', '#06b6d4'];
                        return activeList.map((t: string, idx: number) => (
                          <Line
                            key={t}
                            type="monotone"
                            dataKey={t}
                            stroke={t === peerData.leader ? '#2563eb' : colors[(idx + 1) % colors.length]}
                            strokeWidth={t === peerData.leader ? 2.8 : 1.8}
                            dot={false}
                            name={t === peerData.leader ? `${t} (Leader)` : t}
                          />
                        ));
                      })()}
                      <Brush
                        dataKey="date"
                        height={30}
                        stroke="#2563eb"
                        fill="#f8fafc"
                        onChange={(range: any) => {
                          const series = peerData.normalizedSeries || [];
                          if (!range || series.length < 15) return;
                          const sIdx = Number(range.startIndex ?? 0);
                          const eIdx = Number(range.endIndex ?? series.length - 1);
                          if (sIdx <= 0 && eIdx >= series.length - 1) return;
                          if (eIdx - sIdx < 9) return;
                          const sDk = series[sIdx]?.dateKey;
                          const eDk = series[eIdx]?.dateKey;
                          if (!sDk || !eDk) return;
                          if (peerBrushDebounceRef.current) clearTimeout(peerBrushDebounceRef.current);
                          peerBrushDebounceRef.current = setTimeout(() => {
                            const sdStr = String(sDk);
                            const edStr = String(eDk);
                            setPeerCustomWindow({ startDate: sdStr, endDate: edStr });
                            triggerPeerCorrelation(
                              selectedSector,
                              contagionTimeframe,
                              customLeader,
                              customPeers,
                              isCustomContagion,
                              sdStr,
                              edStr
                            );
                          }, 450);
                        }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>

                {/* Consensus Scorecard: Bảng Đánh Giá Độ Nhạy & Bám Sóng Thực Chiến */}
                <div className="pt-2 border-t border-gray-100 space-y-2">
                  <div className="flex items-center justify-between text-xs font-bold text-gray-700">
                    <span className="flex items-center gap-1.5 uppercase tracking-wider">
                      <Target className="w-4 h-4 text-emerald-600" />
                      <span>Bảng Đánh Giá Độ Đồng Pha & Khuyến Nghị Thực Chiến</span>
                    </span>
                    <span className="text-[11px] text-gray-400 font-normal">
                      So sánh trực tiếp với mã đầu ngành {peerData.leader}
                    </span>
                  </div>

                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead className="bg-gray-50 text-gray-500 font-bold border-b border-gray-200">
                        <tr>
                          <th className="py-2.5 px-3">Mã CP</th>
                          <th className="py-2.5 px-3">Vai Trò</th>
                          <th className="py-2.5 px-3 text-center">Độ Đồng Pha</th>
                          <th className="py-2.5 px-3 text-right">Hiệu Suất Chu Kỳ</th>
                          <th className="py-2.5 px-3">Nhận Định Bám Sóng</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-gray-100">
                        {peerConsensusAnalysis.map((item: any) => (
                          <tr key={item.ticker} className={`hover:bg-gray-50/80 transition ${item.isLeader ? 'bg-blue-50/30' : ''}`}>
                            <td className="py-2.5 px-3 font-mono font-black text-sm text-gray-900">
                              {item.ticker}
                            </td>
                            <td className="py-2.5 px-3">
                              {item.isLeader ? (
                                <span className="px-2 py-0.5 rounded text-[10px] font-black bg-blue-600 text-white">
                                  ★ Đầu Tàu (Leader)
                                </span>
                              ) : (
                                <span className="text-gray-500 text-xs">Cùng nhóm ngành</span>
                              )}
                            </td>
                            <td className="py-2.5 px-3">
                              <div className="flex items-center justify-center gap-2">
                                <div className="w-16 h-2 bg-gray-200 rounded-full overflow-hidden">
                                  <div
                                    className={`h-full rounded-full ${item.isLeader ? 'bg-blue-600' : item.corrWithLeader >= 0.7 ? 'bg-emerald-500' : item.corrWithLeader >= 0.4 ? 'bg-amber-500' : 'bg-gray-400'}`}
                                    style={{ width: `${item.coMovePct}%` }}
                                  />
                                </div>
                                <span className="font-mono font-bold text-xs text-gray-800">
                                  r = {item.corrWithLeader} ({item.coMovePct}%)
                                </span>
                              </div>
                            </td>
                            <td className={`py-2.5 px-3 text-right font-mono font-bold ${item.returnPct >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                              {item.returnPct >= 0 ? '+' : ''}{item.returnPct}%
                            </td>
                            <td className="py-2.5 px-3 text-gray-600">
                              <div className="flex items-center gap-1.5">
                                <span className={`text-[10px] font-bold px-1.5 py-0.2 rounded border shrink-0 ${item.statusColor}`}>
                                  {item.statusBadge}
                                </span>
                                <span className="text-[11px] text-gray-500 truncate max-w-[280px]">
                                  {item.advice}
                                </span>
                              </div>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
