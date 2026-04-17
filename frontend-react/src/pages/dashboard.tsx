import { useRouter } from 'next/router';
import { useEffect, useState } from 'react';
import AppShell from '@/components/AppShell';
import { getMetrics, getRanking } from '@/lib/api';

export default function Dashboard() {
  const router = useRouter();
  const [user, setUser] = useState<any>(null);
  const [metrics, setMetrics] = useState<any>(null);
  const [ranking, setRanking] = useState<any>(null);

  useEffect(() => {
    const userData = localStorage.getItem('user');
    const token = localStorage.getItem('token');
    const isAuthenticated = localStorage.getItem('isAuthenticated');

    if ((!token && isAuthenticated !== 'true') || !userData) {
      router.push('/login');
      return;
    }

    try {
      setUser(JSON.parse(userData));
    } catch {
      router.push('/login');
    }
  }, [router]);

  useEffect(() => {
    const load = async () => {
      try {
        const [metricasResp, rankingResp] = await Promise.all([getMetrics(), getRanking()]);
        setMetrics(metricasResp);
        setRanking(rankingResp);
      } catch {
        setMetrics(null);
        setRanking(null);
      }
    };
    load();
  }, []);

  if (!user) return <div className="flex items-center justify-center min-h-screen">Carregando...</div>;

  const userRole = String(user?.papel || user?.nome_papel || '');
  const userType = typeof window !== 'undefined' ? String(localStorage.getItem('userType') || user?.tipo || 'admin') : String(user?.tipo || 'admin');
  const canViewSupplierNames = userType === 'admin' && userRole === 'Admin Master';
  const ownSupplierId = Number(user?.id || user?.id_usuario || 0);

  const rankingList = Array.isArray(ranking?.ranking) ? ranking.ranking : [];
  const percentComplete = metrics?.total_fornecedores ? (metrics.respondidos / metrics.total_fornecedores) * 100 : 0;
  const baixos = rankingList.filter((item: any) => Number(item.score_final) >= 70).length;
  const medios = rankingList.filter((item: any) => Number(item.score_final) >= 50 && Number(item.score_final) < 70).length;
  const altos = rankingList.filter((item: any) => Number(item.score_final) < 50).length;
  const matrixPoints = rankingList.map((item: any, index: number) => {
    const score = Math.max(0, Math.min(100, Number(item.score_final) || 0));
    const maturity = score;
    const impact = 100 - score;
    const jitterX = ((index % 3) - 1) * 2.2;
    const jitterY = (Math.floor(index / 3) % 3 - 1) * 2.2;
    const category = score >= 70 ? 'Baixo Risco' : score >= 50 ? 'Médio Risco' : 'Alto Risco';
    const color = score >= 70 ? '#0f9d58' : score >= 50 ? '#f59e0b' : '#e53935';
    const quadrant = score >= 70 ? 'Baixo risco' : score >= 50 ? 'Médio risco' : 'Alto risco';

    const isOwnSupplier = Number(item.id_usuario_fornecedor || 0) === ownSupplierId;
    const fornecedorLabel = canViewSupplierNames
      ? item.fornecedor || 'Fornecedor'
      : isOwnSupplier
        ? 'Você (Anônimo)'
        : `Fornecedor #${index + 1}`;

    return {
      id: item.id_usuario_fornecedor || item.fornecedor || index,
      fornecedor: fornecedorLabel,
      setor: canViewSupplierNames ? item.setor || 'Não informado' : 'Setor oculto',
      score,
      maturity,
      impact,
      category,
      color,
      quadrant,
      left: `calc(${maturity}% + ${jitterX}px)`,
      top: `calc(${score}% + ${jitterY}px)`,
      updatedAt: item.data_avaliacao || 'Não informada',
    };
  });

  return (
    <AppShell title={`Bem-vindo, ${user.nome || 'Usuario'}!`}>
      <style>{`
        .dashboard-hero {
          background: linear-gradient(135deg, #E81F3E 0%, #C8102E 100%);
          color: white;
          border-radius: 24px;
          padding: 18px 20px;
          box-shadow: 0 24px 60px rgba(232, 31, 62, 0.18);
          margin-bottom: 20px;
        }
        .dashboard-hero h1 { margin: 0 0 6px 0; font-size: 1.68rem; line-height: 1.05; font-weight: 800; }
        .dashboard-hero p { color: rgba(255,255,255,0.92); margin: 0; font-size: 0.84rem; line-height: 1.45; }
        .metric-card { background: #FFFFFF; border-radius: 16px; padding: 12px 12px; box-shadow: 0 16px 34px rgba(0, 0, 0, 0.05); transition: transform 0.25s ease, box-shadow 0.25s ease; min-height: 96px; border: 1px solid #edf0f4; }
        .metric-card:hover { transform: translateY(-2px); box-shadow: 0 22px 48px rgba(0, 0, 0, 0.08); }
        .metric-card-title { font-weight: 700; margin-bottom: 6px; color: #242424; font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.03em; }
        .metric-card-value { font-size: 1.45rem; font-weight: 800; color: #111111; margin-bottom: 4px; }
        .metric-card-note { color: #626262; line-height: 1.3; font-size: 0.72rem; }
        .status-card { background: linear-gradient(180deg, #ffffff 0%, #fff1f4 100%); border: 1px solid rgba(232, 31, 62, 0.18); border-radius: 18px; padding: 12px; box-shadow: 0 18px 36px rgba(232, 31, 62, 0.12); margin-bottom: 14px; }
        .status-card-header { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 10px; flex-wrap: wrap; }
        .status-card-title { color: #C8102E; font-size: 0.86rem; font-weight: 700; margin: 0; }
        .status-card-pill { background: #E81F3E; color: white; border-radius: 999px; padding: 4px 10px; font-size: 0.68rem; font-weight: 700; }
        .status-card-body { display: grid; grid-template-columns: 2fr 1fr; gap: 10px; align-items: center; }
        .status-card-value { font-size: 1.55rem; font-weight: 800; color: #111111; }
        .status-card-copy { font-size: 0.72rem; color: #5E5E5E; line-height: 1.3; }
        .status-progress { height: 10px; border-radius: 999px; background: #ffe8eb; overflow: hidden; border: 1px solid rgba(232, 31, 62, 0.18); }
        .status-progress-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #E81F3E 0%, #C8102E 100%); }
        .status-card-right { background: rgba(232, 31, 62, 0.06); border-radius: 14px; padding: 10px; display: grid; gap: 6px; justify-content: center; text-align: center; }
        .status-card-number { font-size: 1.55rem; font-weight: 800; color: #C8102E; line-height: 1; }
        .status-card-note { font-size: 0.68rem; color: #5E5E5E; }
        .summary-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; margin-bottom: 14px; }
        .summary-card { background: #FFFFFF; border: 1px solid #ECECEC; border-radius: 18px; padding: 12px 14px; box-shadow: 0 14px 28px rgba(0, 0, 0, 0.04); }
        .summary-label { font-size: 0.74rem; text-transform: uppercase; color: #64748b; font-weight: 800; letter-spacing: 0.04em; margin-bottom: 6px; }
        .summary-value { font-size: 1.55rem; font-weight: 800; color: #111827; line-height: 1; }
        .summary-hint { margin-top: 6px; color: #6B7280; font-size: 0.82rem; line-height: 1.38; }
        .matrix-card { background: #FFFFFF; border-radius: 22px; border: 1px solid #EAEAEA; box-shadow: 0 18px 36px rgba(0, 0, 0, 0.05); padding: 18px; }
        .matrix-title { font-size: 1.05rem; font-weight: 800; color: #1F1F1F; margin-bottom: 5px; }
        .matrix-descricao { color: #667085; line-height: 1.55; margin-bottom: 12px; font-size: 0.88rem; }
        .matrix-legend { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; }
        .legend-chip { display: inline-flex; align-items: center; gap: 7px; border-radius: 999px; padding: 6px 10px; font-size: 0.72rem; font-weight: 800; }
        .legend-dot { width: 9px; height: 9px; border-radius: 999px; display: inline-block; }
        .matrix-shell { position: relative; border-radius: 24px; overflow: hidden; border: 1px solid #E7EAF0; background: linear-gradient(180deg, #fff 0%, #fafbfc 100%); min-height: 460px; }
        .matrix-grid { position: absolute; inset: 0; display: grid; grid-template-columns: repeat(3, 1fr); grid-template-rows: repeat(3, 1fr); }
        .matrix-cell { position: relative; }
        .matrix-cell.cell-00 { background: #fff0f0; }
        .matrix-cell.cell-01 { background: #fff7e6; }
        .matrix-cell.cell-02 { background: #ecfbf1; }
        .matrix-cell.cell-10 { background: #f8fbff; }
        .matrix-cell.cell-11 { background: #f7f8fa; }
        .matrix-cell.cell-12 { background: #f0fff4; }
        .matrix-cell.cell-20 { background: #eef7ff; }
        .matrix-cell.cell-21 { background: #edf7ff; }
        .matrix-cell.cell-22 { background: #e6fff0; }
        .matrix-lines { position: absolute; inset: 0; pointer-events: none; }
        .matrix-line-v { position: absolute; top: 0; bottom: 0; width: 2px; background: rgba(199, 205, 216, 0.85); }
        .matrix-line-h { position: absolute; left: 0; right: 0; height: 2px; background: rgba(199, 205, 216, 0.85); }
        .matrix-label { position: absolute; font-size: 0.7rem; font-weight: 800; letter-spacing: 0.03em; text-transform: uppercase; }
        .matrix-label.high { top: 14px; left: 14px; color: #e53935; }
        .matrix-label.medium { top: 50%; left: 50%; transform: translate(-50%, -50%); color: #f59e0b; }
        .matrix-label.low { right: 14px; bottom: 14px; color: #0f9d58; }
        .matrix-points { position: absolute; inset: 0; z-index: 2; }
        .matrix-point { position: absolute; transform: translate(-50%, -50%); width: 18px; height: 18px; border-radius: 999px; border: 2px solid #fff; box-shadow: 0 8px 18px rgba(15, 23, 42, 0.14); }
        .matrix-point::after { content: ''; position: absolute; inset: -6px; border-radius: inherit; background: currentColor; opacity: 0.14; }
        .matrix-point-label { position: absolute; top: -22px; left: 50%; transform: translateX(-50%); font-size: 0.62rem; font-weight: 700; color: #1f2a37; white-space: nowrap; pointer-events: none; background: rgba(255,255,255,0.92); border: 1px solid rgba(226, 232, 240, 0.9); border-radius: 999px; padding: 1px 7px; box-shadow: 0 4px 12px rgba(15, 23, 42, 0.08); }
        .matrix-footnote { margin-top: 12px; color: #6B7280; font-size: 0.82rem; line-height: 1.45; }
        .ranking-card { background: #FFFFFF; border: 1px solid #EAEAEA; border-radius: 22px; padding: 18px; box-shadow: 0 18px 36px rgba(0, 0, 0, 0.05); }
        .ranking-card-title { font-size: 1.05rem; font-weight: 800; color: #1F1F1F; margin-bottom: 6px; }
        .ranking-card-subtitle { color: #667085; line-height: 1.55; margin-bottom: 14px; font-size: 0.88rem; }
        .ranking-row { display: grid; grid-template-columns: 0.7fr 3fr 0.9fr; gap: 12px; align-items: center; padding: 12px 12px; border-bottom: 1px solid #F2F2F2; border-radius: 14px; transition: transform 0.18s ease, box-shadow 0.18s ease, background 0.18s ease; }
        .ranking-row:hover { transform: translateY(-1px); background: #FFF8F9; box-shadow: 0 10px 24px rgba(232, 31, 62, 0.06); }
        .ranking-row:last-child { border-bottom: none; }
        .ranking-position { color: #E81F3E; font-weight: 800; font-size: 0.92rem; }
        .ranking-company { display: grid; gap: 6px; }
        .ranking-company-name { color: #111827; font-weight: 800; line-height: 1.2; font-size: 0.92rem; }
        .ranking-tags { display: flex; flex-wrap: wrap; gap: 8px; }
        .ranking-tag { border-radius: 999px; padding: 3px 8px; font-size: 0.72rem; font-weight: 800; background: #F3F4F6; color: #4B5563; }
        .tag-green { background: #E8F9E7; color: #0f9d58; }
        .tag-amber { background: #FFF2D8; color: #B45309; }
        .tag-red { background: #FCE8E8; color: #C81E1E; }
        .ranking-score { justify-self: end; min-width: 64px; text-align: center; border-radius: 999px; padding: 7px 12px; color: white; font-weight: 800; font-size: 0.9rem; }
        .score-green { background: linear-gradient(135deg, #0f9d58 0%, #0a7a45 100%); }
        .score-amber { background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%); }
        .score-red { background: linear-gradient(135deg, #e53935 0%, #c81e1e 100%); }
        @media (max-width: 1100px) { .summary-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
        @media (max-width: 780px) { .dashboard-hero { padding: 16px 16px; } .dashboard-hero h1 { font-size: 1.42rem; } .status-card-body, .ranking-row { grid-template-columns: 1fr; } .ranking-score { justify-self: start; } .summary-grid { grid-template-columns: 1fr; } .matrix-shell { min-height: 400px; } }
      `}</style>

      <div className="dashboard-hero">
        <h1>Dashboard Executivo ESG</h1>
        <p>Gestão de risco e criticidade dos fornecedores com foco em participação e performance.</p>
      </div>

      <div className="grid gap-4 md:grid-cols-3 mb-6">
        <div className="metric-card"><div className="metric-card-title">Total de Fornecedores</div><div className="metric-card-value">{metrics?.total_fornecedores ?? '--'}</div><div className="metric-card-note">Fornecedores ativos cadastrados para avaliação.</div></div>
        <div className="metric-card"><div className="metric-card-title">Score Médio ESG</div><div className="metric-card-value">{metrics?.score_medio ?? '--'}/100</div><div className="metric-card-note">Média dos scores de fornecedores já respondidos.</div></div>
        <div className="metric-card"><div className="metric-card-title">Risco Alto</div><div className="metric-card-value">{metrics?.risco_alto ?? '--'}</div><div className="metric-card-note">Fornecedores com score crítico ou em risco elevado.</div></div>
      </div>

      <div className="status-card">
        <div className="status-card-header"><div><h2 className="status-card-title">📋 Status de Resposta ao Questionário</h2><p className="status-card-copy">Acompanhe quantos fornecedores já responderam e o progresso geral do envio das avaliações.</p></div><div className="status-card-pill">{metrics?.total_fornecedores ? `${percentComplete.toFixed(1)}% completo` : '0% completo'}</div></div>
        <div className="status-card-body"><div><div className="status-card-value">{metrics?.total_fornecedores ? `${percentComplete.toFixed(1)}%` : '0%'}</div><div className="status-card-copy">{metrics?.respondidos ?? '--'}/{metrics?.total_fornecedores ?? '--'} fornecedores responderam ao questionário.</div><div className="status-progress mt-3"><div className="status-progress-fill" style={{ width: `${percentComplete}%` }} /></div></div><div className="status-card-right"><div className="status-card-number">{metrics?.respondidos ?? '--'}</div><div className="status-card-note">fornecedores responderam</div></div></div>
      </div>

      <div className="summary-grid">
        <div className="summary-card"><div className="summary-label">Empresas no ranking</div><div className="summary-value">{rankingList.length}</div><div className="summary-hint">Fornecedores com ao menos uma avaliação válida.</div></div>
        <div className="summary-card"><div className="summary-label">Baixo risco</div><div className="summary-value" style={{ color: '#0f9d58' }}>{baixos}</div><div className="summary-hint">Empresas com score ESG igual ou superior a 70.</div></div>
        <div className="summary-card"><div className="summary-label">Médio/alto risco</div><div className="summary-value" style={{ color: '#f59e0b' }}>{medios + altos}</div><div className="summary-hint">Empresas que exigem monitoramento ou ação corretiva.</div></div>
        <div className="summary-card"><div className="summary-label">Melhor score</div><div className="summary-value" style={{ color: '#E81F3E' }}>{rankingList.length ? Number(rankingList[0].score_final).toFixed(1) : '0.0'}</div><div className="summary-hint">Líder atual da base de fornecedores.</div></div>
      </div>

      <div className="grid gap-4 lg:grid-cols-[1.5fr_1fr]">
        <div className="matrix-card">
          <div className="matrix-title">Matriz de Criticidade (9-Box Heatmap)</div>
          <div className="matrix-descricao">Análise de maturidade ESG versus impacto no negócio para ajudar a priorizar ações.</div>
          <div className="matrix-legend">
            <span className="legend-chip" style={{ background: '#E8F9E7', color: '#0f9d58' }}><span className="legend-dot" style={{ background: '#0f9d58' }} />Baixo risco</span>
            <span className="legend-chip" style={{ background: '#FFF2D8', color: '#B45309' }}><span className="legend-dot" style={{ background: '#f59e0b' }} />Médio risco</span>
            <span className="legend-chip" style={{ background: '#FCE8E8', color: '#C81E1E' }}><span className="legend-dot" style={{ background: '#e53935' }} />Alto risco</span>
          </div>
          {matrixPoints.length ? (
            <>
              <div className="matrix-shell">
                <div className="matrix-grid">
                  <div className="matrix-cell cell-00" />
                  <div className="matrix-cell cell-01" />
                  <div className="matrix-cell cell-02" />
                  <div className="matrix-cell cell-10" />
                  <div className="matrix-cell cell-11" />
                  <div className="matrix-cell cell-12" />
                  <div className="matrix-cell cell-20" />
                  <div className="matrix-cell cell-21" />
                  <div className="matrix-cell cell-22" />
                </div>

                <div className="matrix-lines">
                  <div className="matrix-line-v" style={{ left: '33.33%' }} />
                  <div className="matrix-line-v" style={{ left: '66.66%' }} />
                  <div className="matrix-line-h" style={{ top: '33.33%' }} />
                  <div className="matrix-line-h" style={{ top: '66.66%' }} />
                  <div className="matrix-label high">Alto risco</div>
                  <div className="matrix-label medium">Médio risco</div>
                  <div className="matrix-label low">Baixo risco</div>
                </div>

                <div className="matrix-points">
                  {matrixPoints.map((point: {
                    id: string | number;
                    fornecedor: string;
                    setor: string;
                    score: number;
                    color: string;
                    left: string;
                    top: string;
                    updatedAt: string;
                  }) => (
                    <div
                      key={point.id}
                      className="matrix-point"
                      style={{ left: point.left, top: point.top, background: point.color, color: point.color }}
                      title={`${point.fornecedor} | ${point.setor} | Score ESG ${point.score.toFixed(1)} | Atualizado em ${String(point.updatedAt)}`}
                    >
                      <span className="matrix-point-label">{point.fornecedor}</span>
                    </div>
                  ))}
                </div>
              </div>
              <div className="matrix-footnote">Passe o mouse sobre cada ponto para ver fornecedor, setor, score e data da última avaliação. Aqui, nota menor representa maior risco; por isso os pontos vermelhos ficam no canto superior esquerdo e os verdes no canto inferior direito.</div>
            </>
          ) : (
            <div style={{ padding: '18px 0', color: '#6B6B6B' }}>Ainda não há fornecedores com respostas suficientes para gerar a matriz de criticidade.</div>
          )}
        </div>

        <div className="ranking-card">
          <div className="ranking-card-title">Ranking de Score de Sustentabilidade</div>
          <div className="ranking-card-subtitle">Benchmarking anonimizado e atualizado a partir da última avaliação de cada fornecedor.</div>
          {rankingList.length ? rankingList.slice(0, 6).map((row: any, index: number) => {
            const category = Number(row.score_final) >= 70 ? 'Baixo Risco' : Number(row.score_final) >= 50 ? 'Médio Risco' : 'Alto Risco';
            const tagClass = Number(row.score_final) >= 70 ? 'tag-green' : Number(row.score_final) >= 50 ? 'tag-amber' : 'tag-red';
            const scoreClass = Number(row.score_final) >= 70 ? 'score-green' : Number(row.score_final) >= 50 ? 'score-amber' : 'score-red';
            const isOwnSupplier = Number(row.id_usuario_fornecedor || 0) === ownSupplierId;
            const fornecedorLabel = canViewSupplierNames
              ? row.fornecedor || 'Fornecedor'
              : isOwnSupplier
                ? 'Você (Anônimo)'
                : `Fornecedor #${index + 1}`;
            return (
              <div key={row.id_usuario_fornecedor || row.fornecedor || index} className={`ranking-row ${index === 0 ? 'ranking-row--you' : ''}`}>
                <div className="ranking-position">#{index + 1}</div>
                <div className="ranking-company"><div className="ranking-company-name">{fornecedorLabel}</div><div className="ranking-tags"><span className={`ranking-tag ${tagClass}`}>{category}</span><span className="ranking-tag">{canViewSupplierNames ? row.setor || 'Não informado' : 'Setor oculto'}</span></div></div>
                <div className={`ranking-score ${scoreClass}`}>{Number(row.score_final).toFixed(1)}</div>
              </div>
            );
          }) : <div className="text-sm text-[#6B7280]">Aguardando respostas dos fornecedores para atualizar o ranking.</div>}
        </div>
      </div>

    </AppShell>
  );
}
