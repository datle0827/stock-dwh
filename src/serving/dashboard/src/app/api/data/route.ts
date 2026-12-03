import { NextResponse } from 'next/server';
import { execFile } from 'child_process';
import path from 'path';

// In-memory server cache & inflight promise map for instant response (< 1ms)
interface CacheRecord {
  data: any;
  expires: number;
}

const serverCache = new Map<string, CacheRecord>();
const inflightRequests = new Map<string, Promise<any>>();
const CACHE_TTL_MS = 20 * 60 * 1000; // 20 minutes

function runPythonFetch(ticker: string, year: string, quarter: string): Promise<any> {
  const scriptPath = path.join(process.cwd(), 'fetch_data.py');
  return new Promise((resolve, reject) => {
    execFile(
      'python',
      [scriptPath, ticker, year, quarter],
      {
        encoding: 'utf-8',
        maxBuffer: 40 * 1024 * 1024,
        env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
      },
      (error, stdout, stderr) => {
        if (error) {
          return reject(new Error(error.message || stderr));
        }
        try {
          const data = JSON.parse(stdout);
          if (data.error) {
            return reject(new Error(data.error));
          }
          resolve(data);
        } catch (e: any) {
          reject(new Error(`Lỗi parse dữ liệu Python: ${e.message}`));
        }
      }
    );
  });
}

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const ticker = (searchParams.get('ticker') || 'FPT').toUpperCase();
  const year = searchParams.get('year') || '2024';
  const quarter = searchParams.get('quarter') || 'Tất cả Quý';
  const cacheKey = ticker;

  // 1. Check in-memory cache
  const cached = serverCache.get(cacheKey);
  const now = Date.now();
  if (cached && cached.expires > now) {
    return NextResponse.json(cached.data);
  }

  // 2. Deduplicate inflight requests for the same stock ticker
  try {
    let fetchPromise = inflightRequests.get(cacheKey);
    if (!fetchPromise) {
      fetchPromise = runPythonFetch(ticker, year, quarter)
        .then((data) => {
          serverCache.set(cacheKey, { data, expires: Date.now() + CACHE_TTL_MS });
          inflightRequests.delete(cacheKey);
          return data;
        })
        .catch((err) => {
          inflightRequests.delete(cacheKey);
          throw err;
        });
      inflightRequests.set(cacheKey, fetchPromise);
    }

    const data = await fetchPromise;
    return NextResponse.json(data);
  } catch (error: any) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}
