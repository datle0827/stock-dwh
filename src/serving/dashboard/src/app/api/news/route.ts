import { NextResponse } from 'next/server';
import { execFile } from 'child_process';
import path from 'path';
import { promisify } from 'util';

const execFileAsync = promisify(execFile);

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const type = searchParams.get('type') || 'news'; // 'news' or 'document'
  const ticker = searchParams.get('ticker') || 'ALL';
  const page = searchParams.get('page') || '1';
  const pageSize = searchParams.get('pageSize') || '12';
  const q = searchParams.get('q') || '';
  const source = searchParams.get('source') || 'ALL';
  const infoType = searchParams.get('infoType') || 'ALL';
  const days = searchParams.get('days') || 'ALL';
  const sort = searchParams.get('sort') || 'newest';
  const id = searchParams.get('id') || '';

  // Document-specific filters
  const docType = searchParams.get('docType') || 'ALL';
  const year = searchParams.get('year') || 'ALL';
  const period = searchParams.get('period') || 'ALL';
  const isAudited = searchParams.get('isAudited') || 'ALL';
  const isConsolidated = searchParams.get('isConsolidated') || 'ALL';

  try {
    const scriptPath = path.join(process.cwd(), 'fetch_news.py');
    const args = [
      scriptPath,
      '--type', type,
      '--ticker', ticker,
      '--page', page,
      '--pageSize', pageSize,
      '--q', q,
      '--source', source,
      '--infoType', infoType,
      '--days', days,
      '--sort', sort,
      '--docType', docType,
      '--year', year,
      '--period', period,
      '--isAudited', isAudited,
      '--isConsolidated', isConsolidated,
    ];

    if (id) {
      args.push('--id', id);
    }

    const { stdout } = await execFileAsync('python', args, {
      encoding: 'utf-8',
      maxBuffer: 20 * 1024 * 1024,
      env: { ...process.env, PYTHONIOENCODING: 'utf-8' }
    });

    const data = JSON.parse(stdout);

    if (data.error) {
      return NextResponse.json({ error: data.error }, { status: 500 });
    }

    return NextResponse.json(data);
  } catch (error: any) {
    console.error('API /api/news error:', error);
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}
