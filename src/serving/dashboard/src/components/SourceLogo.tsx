'use client';

import React from 'react';
import { Globe } from 'lucide-react';

export function detectNewsSentiment(title?: string, summary?: string): {
  label: 'Tích cực' | 'Thận trọng' | 'Trung lập';
  dotClass: string;
  textClass: string;
} {
  // Unicode-safe Vietnamese financial phrase lexicon (avoids JS ASCII \b pitfalls and 'lãi suất' false positives)
  const raw = ` ${`${title || ''} ${summary || ''}`
    .toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu, ' ')
    .trim()} `;

  const hasAny = (src: string, phrases: string[]) => phrases.some((p) => src.includes(` ${p} `));

  // Replace neutral/rate & double-meaning phrases with ' | ' so adjacent words never merge
  let cleaned = raw;
  const neutralizePhrases = [
    'lãi suất điều hành',
    'lãi suất huy động',
    'lãi suất cho vay',
    'lãi suất',
    'lãi vay',
    'trả lãi',
    'chịu lãi',
    'chi phí lãi',
    'lãi tiền gửi',
    'giảm lỗ',
    'thu hẹp lỗ',
    'thoát lỗ',
    'hết lỗ',
    'giảm chi phí',
    'giảm nợ',
    'giảm áp lực',
    'giảm tỷ lệ nợ xấu',
  ];
  for (const ph of neutralizePhrases) {
    cleaned = cleaned.split(` ${ph} `).join(' | ');
  }

  // Non-overlapping semantic groups (max +1 per group to avoid double-counting synonyms)
  const posGroups: { src: 'raw' | 'cleaned'; phrases: string[] }[] = [
    {
      src: 'cleaned',
      phrases: ['báo lãi', 'lãi ròng', 'lãi sau thuế', 'lãi trước thuế', 'có lãi', 'lãi kỷ lục', 'lãi lớn', 'lãi khủng', 'lợi nhuận tăng', 'tăng lãi'],
    },
    {
      src: 'cleaned',
      phrases: ['tăng trưởng', 'tăng mạnh', 'tăng tốc', 'bứt phá', 'khởi sắc', 'vượt kế hoạch', 'hoàn thành vượt', 'lập đỉnh', 'kỷ lục', 'cao nhất'],
    },
    {
      src: 'cleaned',
      phrases: ['cổ tức tiền mặt', 'chia cổ tức', 'thưởng cổ phiếu', 'mua ròng', 'tích cực', 'lạc quan', 'nâng hạng'],
    },
    {
      src: 'raw',
      phrases: ['giảm lỗ', 'thu hẹp lỗ', 'thoát lỗ', 'hết lỗ', 'hạ lãi suất', 'giảm lãi suất'],
    },
  ];

  const negGroups: { src: 'raw' | 'cleaned'; phrases: string[] }[] = [
    {
      src: 'cleaned',
      phrases: ['thua lỗ', 'báo lỗ', 'lỗ ròng', 'lỗ sau thuế', 'lỗ trước thuế', 'lỗ lũy kế', 'chịu lỗ', 'gánh lỗ', 'bị lỗ'],
    },
    {
      src: 'cleaned',
      phrases: ['lao dốc', 'giảm mạnh', 'giảm sâu', 'sụt giảm', 'bốc hơi', 'bán tháo', 'đỏ lửa', 'trắng bên mua', 'thủng đáy'],
    },
    {
      src: 'cleaned',
      phrases: ['khó khăn', 'bán ròng', 'cảnh báo', 'kiểm soát đặc biệt', 'hạn chế giao dịch', 'vi phạm', 'xử phạt', 'đình chỉ', 'hủy niêm yết', 'phá sản', 'nợ xấu tăng'],
    },
    {
      src: 'raw',
      phrases: ['lợi nhuận giảm', 'doanh thu giảm', 'đi lùi', 'tăng lãi suất'],
    },
  ];

  let posScore = 0;
  let negScore = 0;
  for (const g of posGroups) {
    if (hasAny(g.src === 'raw' ? raw : cleaned, g.phrases)) posScore++;
  }
  for (const g of negGroups) {
    if (hasAny(g.src === 'raw' ? raw : cleaned, g.phrases)) negScore++;
  }

  if (posScore > negScore) {
    return { label: 'Tích cực', dotClass: 'bg-emerald-500', textClass: 'text-emerald-700' };
  }
  if (negScore > posScore) {
    return { label: 'Thận trọng', dotClass: 'bg-rose-500', textClass: 'text-rose-600' };
  }
  return { label: 'Trung lập', dotClass: 'bg-gray-400', textClass: 'text-gray-500' };
}

export default function SourceLogo({
  source,
  className = '',
}: {
  source?: string;
  className?: string;
}) {
  const s = (source || '').trim().toLowerCase();

  if (s.includes('cafef')) {
    return (
      <div
        className={`inline-flex items-center justify-center bg-white/95 backdrop-blur-xs px-2 py-0.5 rounded-md shadow-2xs border border-gray-200/90 h-7 select-none ${className}`}
      >
        <img src="/logos/cafef.png" alt="CafeF" className="h-4 w-auto object-contain" />
      </div>
    );
  }

  if (s.includes('vietstock')) {
    return (
      <div
        className={`inline-flex items-center justify-center bg-white/95 backdrop-blur-xs px-2 py-0.5 rounded-md shadow-2xs border border-gray-200/90 h-7 select-none ${className}`}
      >
        <img src="/logos/vietstock.png" alt="Vietstock" className="h-4.5 w-auto object-contain" />
      </div>
    );
  }

  if (s.includes('vnexpress') || s.includes('vne')) {
    return (
      <div
        className={`inline-flex items-center justify-center bg-white/95 backdrop-blur-xs px-2 py-0.5 rounded-md shadow-2xs border border-gray-200/90 h-7 select-none ${className}`}
      >
        <img src="/logos/vnexpress.svg" alt="VnExpress" className="h-3.5 w-auto object-contain" />
      </div>
    );
  }

  return (
    <div
      className={`inline-flex items-center gap-1.5 bg-white/95 text-gray-800 px-2 py-0.5 rounded-md shadow-2xs border border-gray-200/90 text-[11px] font-semibold h-7 select-none ${className}`}
    >
      <Globe className="w-3.5 h-3.5 text-blue-600" />
      <span>{source || 'Tin tức'}</span>
    </div>
  );
}
