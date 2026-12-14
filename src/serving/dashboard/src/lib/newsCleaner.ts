// Shared Vietnamese financial news cleaner & paragraph formatter.
// Strips CafeF / Vietstock / VnExpress crawler boilerplate, related-article sidebars,
// footer tag clouds, duplicate titles/timestamps, and orphan mid-article photo captions.

const stripLeadingTitle = (text: string, title?: string): string => {
  if (!text || !title) return text;
  let t = text.trim();
  const cleanTitle = title.trim();
  if (!cleanTitle) return t;

  for (let pass = 0; pass < 2; pass++) {
    if (t.toLowerCase().startsWith(cleanTitle.toLowerCase())) {
      t = t.slice(cleanTitle.length).replace(/^[\s\-:–—.|…]+/, '').trim();
    } else {
      // Handle slightly truncated or punctuation-variant title echo at start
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
      const minNeeded = Math.max(4, Math.ceil(titleWords.length * 0.6));
      if (titleWords.length >= 4 && matched >= minNeeded && matched < textWords.length) {
        const remainder = textWords.slice(matched).join(' ').replace(/^[\s\-:–—.|…]+/, '').trim();
        if (remainder) t = remainder;
        else break;
      } else {
        break;
      }
    }
  }
  return t;
};

export const cleanNewsArticleText = (text?: string, titleToStrip?: string, preserveBreaks = false): string => {
  if (!text) return '';
  let t = String(text).replace(/\u00a0/g, ' ').trim();
  if (!t) return '';

  const cleanTitle = titleToStrip ? cleanNewsArticleText(titleToStrip, undefined, false) : '';

  // 1. Strip duplicate title FIRST so header regexes never eat trailing title words
  if (cleanTitle) {
    t = stripLeadingTitle(t, cleanTitle);
  }

  // 2. Strip CafeF top byline/date/category/share bar:
  //    "Theo Phạm Duy/ VTC News | 10-12-2026 - 11:59 AM | Tài chính - ngân hàng Chia sẻ"
  t = t.replace(
    /^(?:Theo\s+|Thực hiện:\s*)?[^|]{0,75}\|\s*\d{2}[-/]\d{2}[-/]\d{4}(?:\s*[-–—]\s*\d{1,2}:\d{2}(?:\s*[AP]M)?)?\s*\|\s*[^|]{2,60}?\s*Chia sẻ\s*/i,
    ''
  );
  // Truncated CafeF summary ending inside header metadata
  t = t.replace(
    /^(?:Theo\s+|Thực hiện:\s*)?[^|]{0,75}\|\s*\d{2}[-/]\d{2}[-/]\d{4}(?:\s*[-–—]\s*\d{1,2}:\d{2}(?:\s*[AP]M)?)?\s*\|[^|]*$/i,
    ''
  );

  // 3. Strip Vietstock leading relative + ISO timestamp ("33 phút trước 10-12-2026 11:57:00+07:00")
  t = t.replace(
    /^(?:\d+\s+(?:phút|giờ|ngày|tuần|tháng)\s+trước\s+)?\d{2}[-/]\d{2}[-/]\d{4}\s+\d{1,2}:\d{2}(?::\d{2})?(?:\+07:00)?\s*/i,
    ''
  );

  // Strip second duplicate title that Vietstock places right after the ISO timestamp
  if (cleanTitle) {
    t = stripLeadingTitle(t, cleanTitle);
  }

  // 4. Strip CafeF stock quote widgets anywhere in body ("APF: Giá hiện tại Thay đổi Xem hồ sơ doanh nghiệp")
  t = t.replace(
    /(?:^|\s)[A-Z0-9&/]{2,8}:\s*Giá hiện tại\s*Thay đổi\s*Xem hồ sơ doanh nghiệp(?:\s*TIN MỚI)?\s*/gi,
    ' '
  );

  // 5. Strip CafeF top related-news box injected between sapo & body:
  //    "10-12-2026 <headline 1> 10-12-2026 <headline 2> ... TIN MỚI"
  t = t.replace(
    /(?:^|\s)\d{2}-\d{2}-\d{4}\s+[\s\S]{10,750}?\bTIN MỚI\b\s*/gi,
    preserveBreaks ? '\n' : ' '
  );
  // Strip truncated related-news suffix on short summaries ("... chính sách này? 10-12-2026 Sáng 10/12: ...")
  t = t.replace(/(?<=[.!?…”"])\s+\d{2}-\d{2}-\d{4}\s+[\s\S]*$/g, '');

  // 6. Strip remaining standalone CafeF ticker badges
  t = t.replace(/(?:^|\s)(?:TIN MỚI|TIN NHANH|TIN VẮN|TIN NÓNG)\s*[-:–•|]?\s*/gi, ' ');

  // 7. Cut CafeF bottom footer junk (Copy link / Từ khóa / Cùng chuyên mục / Calendar widget / Nổi bật)
  t = t.replace(
    /\s*(?:Copy\s+link\b|Link\s+bài\s+gốc\b|Lấy\s+link!|Từ\s+[Kk]hóa\s*:|CÙNG\s+CHUYÊN\s+MỤC\b|Xem\s+theo\s+ngày\b|\bNgày(?:\s+\d{1,2}){5,31}\s+Tháng\b)[\s\S]*$/i,
    ''
  );

  // 8. Cut Vietstock bottom poll widget / FILI timestamp / Các kênh đầu tư / SEO tags
  //    (Case-sensitive for 'Các kênh đầu tư' to never cut normal body prose like "các kênh đầu tư tài chính")
  t = t.replace(
    /\s*(?:2 phiên\s+3 phiên\s+4 phiên[\s\S]*?|Bạn dự báo hôm nay[\s\S]*?)?FILI\s*[-–—]\s*\d{1,2}:\d{2}\s+\d{2}\/\d{2}\/\d{4}[\s\S]*$/i,
    ''
  );
  t = t.replace(/\s*Các kênh đầu tư\s+[A-ZĐÁÀẢÃẠÂẤẦẨẪẬĂẮẰẲẴẶÉÈẺẼẸÊẾỀỂỄỆÍÌỈĨỊÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÝỲỶỸ][\s\S]*?(?:\d+\s+(?:phút|giờ|ngày)\s+trước)[\s\S]*$/, '');
  t = t.replace(/\s*(?:Tin liên quan\s*:|Bài viết liên quan\s*:)[\s\S]*$/i, '');
  t = t.replace(/\s*2 phiên\s+3 phiên\s+4 phiên\s+5 phiên\s+Giao dịch nhiều[\s\S]*$/i, '');
  t = t.replace(/\s*Bạn dự báo hôm nay\s*\([^)]+\)\s*thị trường sẽ ra sao\?[\s\S]*$/i, '');

  // 9. Strip duplicated CafeF trailing byline ("Theo Phạm Duy/ VTC News VTC News Theo VTC News",
  //    "Dương Dương Gia đình mới Theo Gia đình mới", "Thực hiện: Quỳnh Anh ... Theo ...")
  t = t.replace(
    /(?<=[.!?…”"])\s+(?:Thực hiện:\s*|Theo\s+)?[^.!?\n]{2,80}\s+Theo\s+[^.!?\n]{2,50}$/i,
    ''
  );
  t = t.replace(/(?<=[.!?…”"])\s+Theo\s+[^.!?\n]{2,60}$/i, '');

  // 10. Remove orphan mid-article photo captions & credits left behind when images were not stored:
  //     a) "<caption <= 240 chars> (Ảnh minh họa...)" / "(Hình minh họa...)" / "(Nguồn ảnh...)"
  t = t.replace(
    /(?:^|(?<=[.!?…”"\n]))\s*[^.!?\n]{0,240}?\s*\((?:Ảnh|Hình|Minh họa|Nguồn ảnh)[^)]{0,80}\)\.?\s*/gi,
    preserveBreaks ? '\n' : ' '
  );
  //     b) "<caption <= 240 chars> [-–—.] Ảnh: <Credit>" (handles capitalized orgs, domain credits like chinhphu.vn/..., and lowercase 'ảnh:')
  const creditToken =
    '(?:[a-z0-9.-]+\\.(?:vn|com|net|org)(?:/[^\\s.,;]+)?|[A-ZĐÁÀẢÃẠÂẤẦẨẪẬĂẮẰẲẴẶÉÈẺẼẸÊẾỀỂỄỆÍÌỈĨỊÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÝỲỶỸ][\\w/.-]*|tỉnh|thành|phố|công|an|báo|nhân|vật|cung|cấp|tư|liệu|minh|họa|và|theo|từ|của|hợp|tác|học|thuật|diễn|đàn|[-–—])';
  const captionRx = new RegExp(
    `(?:^|(?<=[.!?…”"\\n]))\\s*[^.!?\\n]{0,240}?(?:\\s*[-–—]\\s*|[.!?]\\s+|\\s+Theo\\s+|\\n|^)[Ảả]nh(?:\\s+minh\\s+họa)?\\s*:\\s*${creditToken}(?:\\s+${creditToken}){0,8}\\.?\\s*`,
    'g'
  );
  t = t.replace(captionRx, preserveBreaks ? '\n' : ' ');
  //     c) Any remaining standalone "(Ảnh...)" / "(Hình...)" or bare "Ảnh: <Credit>" marker
  t = t.replace(/\s*\((?:Ảnh|Hình|Minh họa|Nguồn ảnh)[^)]{0,80}\)\.?\s*/gi, preserveBreaks ? '\n' : ' ');
  const bareCreditRx = new RegExp(
    `(?:\\s*[-–—]\\s*|\\s+|^)[Ảả]nh(?:\\s+minh\\s+họa)?\\s*:\\s*${creditToken}(?:\\s+${creditToken}){0,8}\\.?\\s*`,
    'g'
  );
  t = t.replace(bareCreditRx, preserveBreaks ? '\n' : ' ');

  // 11. Normalize Vietnamese punctuation & quotation spacing
  t = t.replace(/[ \t]+([,.;:!?…])/g, '$1');
  t = t.replace(/([“‘(])[ \t]+/g, '$1');
  t = t.replace(/[ \t]+([”’)])/g, '$1');

  if (preserveBreaks) {
    t = t
      .split('\n')
      .map((line) => line.replace(/[ \t]{2,}/g, ' ').trim())
      .filter(Boolean)
      .join('\n');
  } else {
    t = t.replace(/\s+/g, ' ').trim();
  }

  return t;
};

const splitParagraphBlock = (block: string): string[] => {
  const text = block.trim();
  if (!text) return [];
  if (text.length <= 420) return [text];

  // Sentence boundary preserving decimals / thousand separators like "1.000" or "0.25"
  const sentences = text.match(/(?:[^.!?]|(?<=\d)\.(?=\d)|[!?](?!\s|$)|\.(?!\s|$))+[.!?]*(?:\s+|$)/g) || [text];
  const paragraphs: string[] = [];
  let current = '';

  for (const s of sentences) {
    const trimmed = s.trim();
    if (!trimmed) continue;
    if ((current + ' ' + trimmed).length > 380 && current.length > 130) {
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

const normalizeForCompare = (s: string) =>
  s.toLowerCase().replace(/['"“”«».,:;!?…\-–—\s]+/g, ' ').trim();

export const formatNewsArticleContent = (
  title?: string,
  summary?: string,
  fullText?: string
): { sapo: string; paragraphs: string[] } => {
  const cleanTitle = cleanNewsArticleText(title || '', undefined, false);
  let sapo = cleanNewsArticleText(summary || '', cleanTitle, false);
  let body = cleanNewsArticleText(fullText || '', cleanTitle, true);

  if (!body) {
    return { sapo, paragraphs: [] };
  }

  // Split body on explicit structural breaks (\n inserted after CafeF related-box or photo-caption cuts)
  const rawBlocks = body
    .split(/\n+/)
    .map((b) => b.trim())
    .filter((b) => b.length > 0);

  // If the first block is a complete version of a truncated summary, promote it to Sapo cleanly
  if (rawBlocks.length >= 2 && sapo) {
    const sNorm = normalizeForCompare(sapo.replace(/\.{2,}$/, ''));
    const b0Norm = normalizeForCompare(rawBlocks[0]);
    if (b0Norm.startsWith(sNorm) || sNorm.startsWith(b0Norm)) {
      if (rawBlocks[0].length >= sapo.length) {
        sapo = rawBlocks[0];
      }
      rawBlocks.shift();
    }
  } else if (sapo && rawBlocks.length === 1) {
    const sClean = sapo.replace(/\.{2,}$/, '').trim();
    const sNorm = normalizeForCompare(sClean);
    const bNorm = normalizeForCompare(rawBlocks[0]);
    if (sNorm === bNorm || sNorm.includes(bNorm)) {
      rawBlocks.length = 0;
    } else if (bNorm.startsWith(sNorm)) {
      // Strip matching prefix cleanly from body
      const idx = rawBlocks[0].toLowerCase().indexOf(sClean.toLowerCase());
      if (idx === 0) {
        rawBlocks[0] = rawBlocks[0].slice(sClean.length).replace(/^[\s\-:–—.,…]+/, '').trim();
      } else {
        // Fallback word-count trim
        const sWords = sClean.split(/\s+/).length;
        const bWords = rawBlocks[0].split(/\s+/);
        if (bWords.length > sWords) {
          rawBlocks[0] = bWords.slice(sWords).join(' ').replace(/^[\s\-:–—.,…]+/, '').trim();
        }
      }
      if (!rawBlocks[0]) rawBlocks.length = 0;
    }
  }

  const titleNorm = normalizeForCompare(cleanTitle);
  const sapoNorm = normalizeForCompare(sapo);

  const paragraphs: string[] = [];
  for (const blk of rawBlocks) {
    for (const p of splitParagraphBlock(blk)) {
      const pNorm = normalizeForCompare(p);
      if (!pNorm || pNorm === titleNorm || pNorm === sapoNorm) continue;
      // Drop tiny residual fragments like standalone author initials or stray dates
      if (p.length < 3) continue;
      paragraphs.push(p);
    }
  }

  return { sapo, paragraphs };
};
