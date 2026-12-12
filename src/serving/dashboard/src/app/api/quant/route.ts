import { NextResponse } from 'next/server';
import { execFile } from 'child_process';
import path from 'path';

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const action = searchParams.get('action') || 'meta';

  return new Promise<NextResponse>((resolve) => {
    const scriptPath = path.join(process.cwd(), 'quant_engine.py');
    const args = [scriptPath, action];

    execFile('python', args, {
      encoding: 'utf-8',
      maxBuffer: 30 * 1024 * 1024,
      env: { ...process.env, PYTHONIOENCODING: 'utf-8' }
    }, (error, stdout, stderr) => {
      if (error) {
        return resolve(NextResponse.json({ error: error.message, stderr }, { status: 500 }));
      }
      try {
        const data = JSON.parse(stdout);
        if (data.error) {
          return resolve(NextResponse.json({ error: data.error }, { status: 500 }));
        }
        return resolve(NextResponse.json(data));
      } catch (e: any) {
        return resolve(NextResponse.json({ error: 'Failed to parse JSON response', raw: stdout }, { status: 500 }));
      }
    });
  });
}

export async function POST(request: Request) {
  try {
    const body = await request.json();
    const action = body.action || 'backtest';

    const scriptPath = path.join(process.cwd(), 'quant_engine.py');
    const args: string[] = [scriptPath, action];

    if (action === 'backtest') {
      const ticker = body.ticker || 'FPT';
      const modelId = body.modelId || 'ma_cross';
      const params = JSON.stringify(body.params || {});
      const startDate = body.startDate || 'all';
      const endDate = body.endDate || 'all';
      args.push(ticker, modelId, params, startDate, endDate);
    } else if (action === 'multi_stock') {
      const modelId = body.modelId || 'ma_cross';
      const params = JSON.stringify(body.params || {});
      const basket = body.basket || 'VN30';
      const startDate = body.startDate || 'all';
      const endDate = body.endDate || 'all';
      args.push(modelId, params, basket, startDate, endDate);
    } else if (action === 'macro_impact') {
      const ticker = body.ticker || 'GAS';
      const macroSymbol = body.macroSymbol || 'CL=F';
      const startDate = body.startDate || 'all';
      const endDate = body.endDate || 'all';
      args.push(ticker, macroSymbol, startDate, endDate);
    } else if (action === 'macro_screener') {
      const macroSymbol = body.macroSymbol || 'CL=F';
      const basket = body.basket || 'VN30';
      const startDate = body.startDate || 'all';
      const endDate = body.endDate || 'all';
      args.push(macroSymbol, basket, startDate, endDate);
    } else if (action === 'compare_models') {
      const ticker = body.ticker || 'FPT';
      const startDate = body.startDate || 'all';
      const endDate = body.endDate || 'all';
      args.push(ticker, startDate, endDate);
    } else if (action === 'cycle_backtest') {
      const ticker = body.ticker || 'FPT';
      const modelId = body.modelId || 'ma_cross';
      args.push(ticker, modelId);
    } else if (action === 'peer_correlation') {
      const sectorCode = body.sectorCode || 'THEP';
      const startDate = body.startDate || 'all';
      const endDate = body.endDate || 'all';
      const customLeader = body.customLeader || 'none';
      const customTickers = Array.isArray(body.customTickers) ? body.customTickers.join(',') : (body.customTickers || 'none');
      args.push(sectorCode, startDate, endDate, customLeader, customTickers);
    } else if (action === 'batch_matrix') {
      const basket = body.basket || 'VN30';
      const startDate = body.startDate || 'all';
      const endDate = body.endDate || 'all';
      args.push(basket, startDate, endDate);
    } else {
      return NextResponse.json({ error: `Unknown action ${action}` }, { status: 400 });
    }

    return new Promise<NextResponse>((resolve) => {
      execFile('python', args, {
        encoding: 'utf-8',
        maxBuffer: 40 * 1024 * 1024,
        env: { ...process.env, PYTHONIOENCODING: 'utf-8' }
      }, (error, stdout, stderr) => {
        if (error) {
          return resolve(NextResponse.json({ error: error.message, stderr }, { status: 500 }));
        }
        try {
          const data = JSON.parse(stdout);
          if (data.error) {
            return resolve(NextResponse.json({ error: data.error }, { status: 500 }));
          }
          return resolve(NextResponse.json(data));
        } catch (e: any) {
          return resolve(NextResponse.json({ error: 'Failed to parse JSON response', raw: stdout }, { status: 500 }));
        }
      });
    });
  } catch (err: any) {
    return NextResponse.json({ error: err.message }, { status: 500 });
  }
}
