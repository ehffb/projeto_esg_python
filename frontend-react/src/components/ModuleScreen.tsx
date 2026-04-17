import { useEffect, useMemo, useState } from 'react';
import AppShell from '@/components/AppShell';
import { getModuleById } from '@/lib/moduleRegistry';
import {
  createPerguntaGestao,
  createPlanoAcao,
  createUser,
  deletePerguntaGestao,
  deleteUser,
  getAuditLogs,
  getAvaliacoesColaborador,
  getDetalhesAvaliacao,
  getFeedbackFornecedor,
  getFeedbackHistoricoColaborador,
  getFornecedoresGestao,
  getFornecedoresDaPergunta,
  getMetrics,
  getPerguntasGestao,
  getPerguntasPersonalizadas,
  getPlanosAcao,
  getQuestionarioProgresso,
  getQuestionarioStatusEnvio,
  getRanking,
  getUsers,
  responderPlanoAcaoFornecedor,
  saveQuestionarioProgresso,
  saveFeedbackColaborador,
  submitQuestionario,
  updatePlanoAcaoStatus,
  updatePerguntaGestao,
} from '@/lib/api';

type ModuleScreenProps = {
  moduleId: string;
};

export default function ModuleScreen({ moduleId }: ModuleScreenProps) {
  const module = getModuleById(moduleId);
  const PLANOS_POLLING_INTERVAL_MS = 12000;
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [data, setData] = useState<any>(null);

  const [abaGestaoUsuarios, setAbaGestaoUsuarios] = useState<'colaborador' | 'fornecedor'>('colaborador');
  const [novoColaborador, setNovoColaborador] = useState({
    nome: '',
    email: '',
    documento: '',
    papel: 'Gestor',
    aceitar_termos: false,
  });
  const [novoFornecedor, setNovoFornecedor] = useState({
    nome_empresa: '',
    cnpj: '',
    setor: '',
    num_colaboradores: '',
    faturamento_anual: '',
    nome_contato: '',
    cargo: '',
    email: '',
    aceitar_termos: false,
  });
  const [emailDelete, setEmailDelete] = useState('');
  const [novoPlano, setNovoPlano] = useState({
    fornecedor_email: '',
    pilar_esg: 'G',
    prioridade: '🟡 Média',
    data_prazo: '',
    descricao: '',
    acoes_recomendadas: '',
  });
  const [respostaPlanosFornecedor, setRespostaPlanosFornecedor] = useState<Record<number, string>>({});
  const [planoAtualizandoId, setPlanoAtualizandoId] = useState<number | null>(null);
  const [planoRespondendoId, setPlanoRespondendoId] = useState<number | null>(null);
  const [activePlanoColaboradorTab, setActivePlanoColaboradorTab] = useState<'carteira' | 'respondidos' | 'nao_respondidos' | 'finalizados'>('carteira');
  const [activeFornecedorPlanoTab, setActiveFornecedorPlanoTab] = useState<'recebidos' | 'respondidos' | 'nao_respondidos' | 'finalizados'>('recebidos');
  const [filtroProtocoloPlanoRecebidos, setFiltroProtocoloPlanoRecebidos] = useState('');
  const [filtroProtocoloPlanoRespondidos, setFiltroProtocoloPlanoRespondidos] = useState('');
  const [filtroProtocoloPlanoNaoRespondidos, setFiltroProtocoloPlanoNaoRespondidos] = useState('');
  const [filtroProtocoloPlanoFinalizados, setFiltroProtocoloPlanoFinalizados] = useState('');
  const [detalhesPlanoFornecedorAberto, setDetalhesPlanoFornecedorAberto] = useState(false);
  const [planoFornecedorSelecionado, setPlanoFornecedorSelecionado] = useState<any | null>(null);
  const [protocoloFeedbackFornecedorInput, setProtocoloFeedbackFornecedorInput] = useState('');
  const [protocoloFeedbackFornecedorFiltro, setProtocoloFeedbackFornecedorFiltro] = useState('');
  const [questionarioNovoArquivo, setQuestionarioNovoArquivo] = useState<Record<string, File | null>>({});
  const [novaPergunta, setNovaPergunta] = useState({
    texto: '',
    pilar: 'E',
    peso: 'Baixo',
    permite_texto: true,
    permite_anexo: true,
    destinatarios: [] as number[],
  });
  const [perguntaEmEdicao, setPerguntaEmEdicao] = useState<any | null>(null);
  const [questionarioRespostas, setQuestionarioRespostas] = useState<Record<string, string>>({});
  const [questionarioComentarios, setQuestionarioComentarios] = useState<Record<string, string>>({});
  const [activePilarTab, setActivePilarTab] = useState<'E' | 'S' | 'G'>('E');
  const [activeRecebidosTab, setActiveRecebidosTab] = useState<'avaliar' | 'historico'>('avaliar');
  const [avaliacaoSelecionada, setAvaliacaoSelecionada] = useState<any>(null);
  const [detalhesAvaliacaoAberto, setDetalhesAvaliacaoAberto] = useState(false);
  const [respostasAvaliacaoCarregando, setRespostasAvaliacaoCarregando] = useState(false);
  const [detalhesAvaliacaoCarregados, setDetalhesAvaliacaoCarregados] = useState<any>(null);
  const [validacoesPorCodigo, setValidacoesPorCodigo] = useState<Record<string, string>>({});
  const [protocoloBuscaHistorico, setProtocoloBuscaHistorico] = useState('');
  const [avaliacoesPorPergunta, setAvaliacoesPorPergunta] = useState<Record<string, 'Selecione' | 'Aceito' | 'Negado'>>({});
  const [comprovanteEnvio, setComprovanteEnvio] = useState<{ protocolo: string; dataEnvio: string; dataFeedback?: string | null } | null>(null);
  const [comprovanteFeedback, setComprovanteFeedback] = useState<{ protocolo: string; score?: number | null; rating?: string | null } | null>(null);
  const [feedbackFornecedorDetalheAberto, setFeedbackFornecedorDetalheAberto] = useState(false);
  const [feedbackFornecedorSelecionado, setFeedbackFornecedorSelecionado] = useState<any | null>(null);
  const [dropdownEdicaoAberto, setDropdownEdicaoAberto] = useState(false);
  const [dropdownNovaAberto, setDropdownNovaAberto] = useState(false);
  const [activePerguntasGestaoTab, setActivePerguntasGestaoTab] = useState<'listar' | 'adicionar'>('listar');
  const [userContextReady, setUserContextReady] = useState(false);
  const [userContext, setUserContext] = useState<{
    userId: number;
    userType: 'admin' | 'fornecedor';
    userEmail: string;
    papel: string;
    permissoes: string[];
  }>({
    userId: 0,
    userType: 'admin',
    userEmail: '',
    papel: '',
    permissoes: [],
  });

  const pilarOptions = [
    { value: 'E', label: 'E (Ambiental)' },
    { value: 'S', label: 'S (Social)' },
    { value: 'G', label: 'G (Governança)' },
  ];
  const pesoOptions = ['Baixo', 'Médio', 'Alto', 'Crítico'];
  const papeisColaborador = ['Admin Master', 'Auditor', 'Gestor'];
  const setoresFornecedor = ['Tecnologia', 'Indústria', 'Transporte e Logística', 'Serviços', 'Alimentos', 'Saúde', 'Construção Civil', 'Químico', 'Financeiro', 'Outros'];
  const portesFornecedor = ['1-10 colaboradores', '11-50 colaboradores', '51-200 colaboradores', '201-500 colaboradores', '500+ colaboradores'];
  const faturamentosFornecedor = ['Até R$ 360 mil', 'R$ 360 mil - R$ 4.8 milhões', 'R$ 4.8 milhões - R$ 300 milhões', 'Acima de R$ 300 milhões'];
  const pilaresPlanoOptions = [
    { value: 'E', label: 'Ambiental (E)' },
    { value: 'S', label: 'Social (S)' },
    { value: 'G', label: 'Governança (G)' },
  ];
  const prioridadePlanoOptions = ['🔴 Crítica', '🟠 Alta', '🟡 Média', '🟢 Baixa'];
  const statusPlanoOptions = ['ativo', 'respondido', 'inativo', 'nao_respondido', 'finalizado'] as const;

  const pilarFromBackend = (value: string) => {
    const normalized = String(value || '').toLowerCase();
    if (normalized.startsWith('amb')) return 'E';
    if (normalized.startsWith('soc')) return 'S';
    if (normalized.startsWith('gov') || normalized.startsWith('gover')) return 'G';
    return String(value || '').toUpperCase() === 'E' || String(value || '').toUpperCase() === 'S' || String(value || '').toUpperCase() === 'G' ? String(value || '').toUpperCase() : 'E';
  };

  const pilarToBackend = (value: string) => {
    if (value === 'S') return 'Social';
    if (value === 'G') return 'Governança';
    return 'Ambiental';
  };

  const formatarPilar = (value: string) => {
    const backend = pilarToBackend(pilarFromBackend(value));
    return `${pilarFromBackend(value)} (${backend})`;
  };

  const respostaMarcada = (valor: string | undefined | null) => {
    const texto = String(valor || '').trim().toLowerCase();
    return Boolean(texto && texto !== 'selecione' && texto !== 'não respondida' && texto !== 'nao respondida');
  };

  const normalizarStatusPlano = (status: any) => String(status || '').trim().toLowerCase();

  const codigoResposta = (key: string) => {
    if (/^([esg])(\d+)$/.test(key)) {
      return key.toUpperCase().replace(/^([ESG])(\d+)$/, '$1-$2');
    }
    if (key.startsWith('custom_')) {
      return `C-${key.replace('custom_', '')}`;
    }
    return key;
  };

  const chaveFrontendPorCodigo = (codigo: string) => {
    if (/^([ESG])-(\d+)$/.test(codigo)) {
      return codigo.toLowerCase().replace('-', '');
    }
    if (/^C-(\d+)$/.test(codigo)) {
      return `custom_${codigo.split('-')[1]}`;
    }
    return codigo;
  };

  const extrairMapaRespostas = (raw: any): Record<string, { resposta: string; comentario: string }> => {
    const mapa: Record<string, { resposta: string; comentario: string }> = {};
    if (!raw || typeof raw !== 'object') {
      return mapa;
    }

    Object.entries(raw).forEach(([codigo, info]) => {
      if (codigo === 'ultima_atualizacao' || codigo === '__meta') {
        return;
      }
      if (info && typeof info === 'object' && !Array.isArray(info)) {
        mapa[codigo] = {
          resposta: String((info as any).resposta || 'Selecione'),
          comentario: String((info as any).comentario || ''),
        };
      }
    });

    return mapa;
  };

  const fileToBase64 = (file: File) =>
    new Promise<string>((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => {
        const result = String(reader.result || '');
        const base64 = result.includes(',') ? result.split(',')[1] : result;
        resolve(base64);
      };
      reader.onerror = () => reject(new Error('Falha ao ler arquivo.'));
      reader.readAsDataURL(file);
    });

  const normalizarDocumento = (valor: string) => String(valor || '').replace(/\D/g, '');
  const normalizarEmail = (valor: string) => String(valor || '').trim().toLowerCase();

  const agruparPerguntasPorPilar = (itens: any[]) => {
    const grupos: Record<'E' | 'S' | 'G', any[]> = { E: [], S: [], G: [] };
    (itens || []).forEach((item) => {
      const sigla = pilarFromBackend(item?.pilar || item?.categoria || 'E') as 'E' | 'S' | 'G';
      grupos[sigla].push(item);
    });
    return grupos;
  };

  const notificarPerguntasAtualizadas = () => {
    if (typeof window === 'undefined') {
      return;
    }

    const marcador = String(Date.now());
    try {
      localStorage.setItem('questionarios_updated_at', marcador);
    } catch {
      // Melhor esforço apenas.
    }
    window.dispatchEvent(new Event('questionarios-updated'));
  };

  const baixarArquivo = (nomeArquivo: string, conteudo: string, tipoMime: string) => {
    if (typeof window === 'undefined') {
      return;
    }
    const blob = new Blob([conteudo], { type: tipoMime });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = nomeArquivo;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  };

  const formatarValorCsv = (valor: unknown) => {
    const texto = String(valor ?? '');
    return `"${texto.split('"').join('""')}"`;
  };

  const baixarLogsAuditoria = (formato: 'csv' | 'json') => {
    const linhas = logsRows.map((log: any) => ({
      acao: log.acao || '',
      usuario_nome: log.usuario_nome || '',
      recurso_acessado: log.recurso_acessado || '',
      data_hora: log.data_hora || '',
      ip_origem: log.ip_origem || '',
      hash_assinatura: log.hash_assinatura || '',
      detalhes: log.detalhes || log.observacao || '',
    }));

    if (formato === 'json') {
      baixarArquivo(`logs-auditoria-${new Date().toISOString().slice(0, 19).split(':').join('-')}.json`, JSON.stringify(linhas, null, 2), 'application/json;charset=utf-8');
      return;
    }

    const cabecalho = ['acao', 'usuario_nome', 'recurso_acessado', 'data_hora', 'ip_origem', 'hash_assinatura', 'detalhes'];
    const csv = [cabecalho.join(';')]
      .concat(linhas.map((linha: Record<string, unknown>) => cabecalho.map((campo) => formatarValorCsv(linha[campo])).join(';')))
      .join('\n');
    baixarArquivo(`logs-auditoria-${new Date().toISOString().slice(0, 19).split(':').join('-')}.csv`, csv, 'text/csv;charset=utf-8');
  };

  useEffect(() => {
    if (typeof window === 'undefined') {
      return;
    }

    const raw = localStorage.getItem('user');
    const userType = (localStorage.getItem('userType') as 'admin' | 'fornecedor') || 'admin';

    if (!raw) {
      setUserContext({ userId: 0, userType, userEmail: '', papel: '', permissoes: [] });
      setUserContextReady(true);
      return;
    }

    try {
      const parsed = JSON.parse(raw);
      setUserContext({
        userId: Number(parsed?.id || parsed?.id_usuario || 0),
        userType,
        userEmail: String(parsed?.email || ''),
        papel: String(parsed?.papel || parsed?.nome_papel || ''),
        permissoes: Array.isArray(parsed?.permissoes) ? parsed.permissoes : [],
      });
    } catch {
      setUserContext({ userId: 0, userType, userEmail: '', papel: '', permissoes: [] });
    } finally {
      setUserContextReady(true);
    }
  }, []);

  const canAccessModule = useMemo(() => {
    const hasPermission = (perm: string) => userContext.permissoes.includes(perm);
    if (userContext.userType === 'fornecedor') {
      return ['fornecedor-dashboard', 'questionario-fornecedor', 'ranking-fornecedores', 'feedback-fornecedor', 'fornecedor-plano-acao'].includes(moduleId);
    }

    const isAuditor = userContext.papel === 'Auditor';
    const allowed = new Set<string>();
    if (hasPermission('ver_ranking_geral') || isAuditor) {
      allowed.add('dashboard');
      allowed.add('ranking-fornecedores');
    }
    if (hasPermission('ver_logs') || isAuditor) {
      allowed.add('auditoria-dashboard');
    }
    if (!isAuditor) {
      if (hasPermission('gestao_questionarios')) allowed.add('gestao-questionarios');
      if (hasPermission('ver_questionarios_recebidos')) allowed.add('colaborador-respostas-fornecedor');
      if (hasPermission('criar_usuario') || hasPermission('gestao_usuarios')) allowed.add('usuario-management');
      if (hasPermission('gestao_plano_acao')) allowed.add('plano-acao');
    }
    if (!allowed.size) {
      allowed.add('dashboard');
    }
    return allowed.has(moduleId);
  }, [moduleId, userContext]);

  const canViewSupplierNames = userContext.userType === 'admin' && userContext.papel === 'Admin Master';

  const formatarDataHora = (value: any) => {
    if (!value) return 'Não disponível';
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) {
      return String(value);
    }
    return date.toLocaleString('pt-BR');
  };

  const formatarHoraCurta = (value: any) => {
    if (!value) return '--:--';
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) {
      return '--:--';
    }
    return date.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
  };

  const respostaExigeValidacao = (resposta: any) => {
    const valorNormalizado = String(resposta || '')
      .trim()
      .toLowerCase()
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '');
    return !['', 'nao', 'nao respondida', 'selecione'].includes(valorNormalizado);
  };

  const detalheRespostaMap = (avaliacao: any): Record<string, any> => {
    const raw = avaliacao?.respostas_json;
    if (!raw) return {};
    if (typeof raw === 'object' && raw?.detalhes && typeof raw.detalhes === 'object') {
      return raw.detalhes;
    }
    if (typeof raw === 'string') {
      try {
        const parsed = JSON.parse(raw);
        return parsed?.detalhes && typeof parsed.detalhes === 'object' ? parsed.detalhes : {};
      } catch {
        return {};
      }
    }
    return {};
  };

  const chaveValidacao = (idFornecedor: number | string, codigo: string) => `validacao_${idFornecedor}_${codigo}`;

  const loadData = async () => {
    if (!module || !userContextReady) {
      return;
    }
    setLoading(true);
    setError('');

    try {
      switch (module.id) {
        case 'admin-dashboard': {
          const [metricas, ranking] = await Promise.all([getMetrics(), getRanking()]);
          setData({ metricas, ranking });
          break;
        }
        case 'auditoria-dashboard': {
          const logs = await getAuditLogs(200);
          setData(logs);
          break;
        }
        case 'gestao-questionarios': {
          const [fornecedores, perguntas] = await Promise.all([getFornecedoresGestao(), getPerguntasGestao()]);
          setData({ fornecedores, perguntas });
          break;
        }
        case 'questionario-esg-abas':
        case 'questionario-esg-completo': {
          const perguntas = await getPerguntasGestao();
          setData({ perguntas });
          break;
        }
        case 'colaborador-respostas-fornecedor': {
          const [avaliacoes, historico] = await Promise.all([
            getAvaliacoesColaborador(userContext.userId),
            getFeedbackHistoricoColaborador(userContext.userId),
          ]);
          setData({ avaliacoes, historico });
          break;
        }
        case 'usuario-management': {
          const usuarios = await getUsers();
          setData(usuarios);
          break;
        }
        case 'plano-acao':
        case 'fornecedor-plano-acao': {
          const planos = await getPlanosAcao(module.id === 'fornecedor-plano-acao' ? userContext.userId : undefined);
          setData(planos);
          break;
        }
        case 'fornecedor-dashboard':
        case 'fornecedor-dashboard-novo': {
          const [statusEnvio, progresso, feedback] = await Promise.all([
            getQuestionarioStatusEnvio(userContext.userId),
            getQuestionarioProgresso(userContext.userId),
            getFeedbackFornecedor(userContext.userId),
          ]);
          if (statusEnvio?.protocolo_ultimo_envio) {
            setComprovanteEnvio({
              protocolo: String(statusEnvio.protocolo_ultimo_envio),
              dataEnvio: String(statusEnvio.data_ultima_avaliacao || ''),
              dataFeedback: statusEnvio.data_ultimo_feedback ? String(statusEnvio.data_ultimo_feedback) : null,
            });
          }
          setData({ statusEnvio, progresso, feedback });
          break;
        }
        case 'questionario-fornecedor': {
          const [perguntas, progresso, statusEnvio] = await Promise.all([
            getPerguntasPersonalizadas(userContext.userId),
            getQuestionarioProgresso(userContext.userId),
            getQuestionarioStatusEnvio(userContext.userId),
          ]);
          if (statusEnvio?.protocolo_ultimo_envio) {
            setComprovanteEnvio({
              protocolo: String(statusEnvio.protocolo_ultimo_envio),
              dataEnvio: String(statusEnvio.data_ultima_avaliacao || ''),
              dataFeedback: statusEnvio.data_ultimo_feedback ? String(statusEnvio.data_ultimo_feedback) : null,
            });
          }
          setData({ perguntas, progresso, statusEnvio });
          break;
        }
        case 'ranking-fornecedores': {
          const ranking = await getRanking();
          setData(ranking);
          break;
        }
        case 'feedback-fornecedor': {
          const protocoloFiltro = protocoloFeedbackFornecedorFiltro.trim();
          const feedback = await getFeedbackFornecedor(userContext.userId, protocoloFiltro || undefined);
          setData(feedback);
          break;
        }
        default:
          setData({});
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Falha ao carregar dados do backend.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [module?.id, userContextReady, protocoloFeedbackFornecedorFiltro]);

  useEffect(() => {
    const moduleIsQuestionario = ['questionario-fornecedor', 'questionario-esg-abas', 'questionario-esg-completo'].includes(module?.id || '');
    if (!moduleIsQuestionario || !userContextReady) {
      return;
    }

    const handleRefresh = () => {
      loadData();
    };

    const handleStorageRefresh = (event: StorageEvent) => {
      if (event.key === 'questionarios_updated_at') {
        handleRefresh();
      }
    };

    window.addEventListener('questionarios-updated', handleRefresh as EventListener);
    window.addEventListener('storage', handleStorageRefresh);

    return () => {
      window.removeEventListener('questionarios-updated', handleRefresh as EventListener);
      window.removeEventListener('storage', handleStorageRefresh);
    };
  }, [module?.id, userContextReady, loadData]);

  useEffect(() => {
    const isPlanoModule = module?.id === 'plano-acao' || module?.id === 'fornecedor-plano-acao';
    if (!isPlanoModule || !userContextReady) {
      return;
    }

    const intervalId = window.setInterval(async () => {
      if (typeof document !== 'undefined' && document.visibilityState === 'hidden') {
        return;
      }
      try {
        const planosAtualizados = await getPlanosAcao(module?.id === 'fornecedor-plano-acao' ? userContext.userId : undefined);
        setData(planosAtualizados);
      } catch {
        // Polling best-effort: não deve interromper a experiência da tela.
      }
    }, PLANOS_POLLING_INTERVAL_MS);

    return () => {
      window.clearInterval(intervalId);
    };
  }, [module?.id, userContextReady, userContext.userId]);

  useEffect(() => {
    if (module?.id !== 'questionario-fornecedor') {
      return;
    }
    const respostasSalvas = extrairMapaRespostas(data?.progresso?.respostas);
    if (!Object.keys(respostasSalvas).length) {
      return;
    }
    if (Object.keys(questionarioRespostas).length || Object.keys(questionarioComentarios).length) {
      return;
    }

    const respostasHydrate: Record<string, string> = {};
    const comentariosHydrate: Record<string, string> = {};

    Object.entries(respostasSalvas).forEach(([codigo, info]) => {
      const chave = chaveFrontendPorCodigo(codigo);
      respostasHydrate[chave] = info.resposta || 'Selecione';
      if (info.comentario) {
        comentariosHydrate[chave] = info.comentario;
      }
    });

    setQuestionarioRespostas(respostasHydrate);
    setQuestionarioComentarios(comentariosHydrate);
  }, [module?.id, data?.progresso?.respostas]);

  if (!module) {
    return (
      <AppShell title="Modulo nao encontrado">
        <div className="rounded-2xl bg-white p-6 shadow-sm border border-esg-border">
          <p className="text-sm text-esg-text-muted">O modulo solicitado nao existe no registro de interfaces.</p>
        </div>
      </AppShell>
    );
  }

  if (!userContextReady) {
    return (
      <AppShell title={module.title}>
        <div className="rounded-2xl bg-white p-6 shadow-sm border border-esg-border">
          <p className="text-sm text-esg-text-muted">Carregando contexto do usuário...</p>
        </div>
      </AppShell>
    );
  }

  if (!canAccessModule) {
    return (
      <AppShell title="Acesso restrito">
        <div className="rounded-2xl bg-white p-6 shadow-sm border border-esg-border">
          <p className="text-sm text-esg-text-muted">Você não possui permissão para acessar este módulo no perfil atual.</p>
        </div>
      </AppShell>
    );
  }

  const handleCreateColaborador = async () => {
    setError('');
    setSuccess('');

    const nome = String(novoColaborador.nome || '').trim();
    const email = normalizarEmail(novoColaborador.email);
    const documentoRaw = String(novoColaborador.documento || '').trim();
    const documento = normalizarDocumento(documentoRaw);

    if (!nome || !email || !documento || !novoColaborador.papel) {
      setError('Todos os campos de colaborador são obrigatórios.');
      return;
    }
    if (!/^\d{11}$/.test(documento) || /[^\d]/.test(documentoRaw.replace(/\s/g, ''))) {
      setError('CPF inválido. Informe 11 dígitos numéricos.');
      return;
    }
    if (!novoColaborador.aceitar_termos) {
      setError('É necessário confirmar a veracidade das informações para criar o colaborador.');
      return;
    }

    try {
      await createUser({
        tipo: 'colaborador',
        nome,
        email,
        documento,
        papel: novoColaborador.papel,
      });
      setSuccess('Colaborador criado com sucesso. Credenciais temporárias enviadas por e-mail.');
      setNovoColaborador({ nome: '', email: '', documento: '', papel: 'Gestor', aceitar_termos: false });
      await loadData();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Erro ao criar colaborador.');
    }
  };

  const handleCreateFornecedor = async () => {
    setError('');
    setSuccess('');

    const nome = String(novoFornecedor.nome_empresa || '').trim();
    const email = normalizarEmail(novoFornecedor.email);
    const documentoRaw = String(novoFornecedor.cnpj || '').trim();
    const documento = normalizarDocumento(documentoRaw);
    const nomeContato = String(novoFornecedor.nome_contato || '').trim();
    const cargo = String(novoFornecedor.cargo || '').trim();

    if (!nome || !email || !documento || !nomeContato || !cargo) {
      setError('Preencha todos os campos obrigatórios do fornecedor.');
      return;
    }
    if (!/^\d{14}$/.test(documento) || /[^\d]/.test(documentoRaw.replace(/\s/g, ''))) {
      setError('CNPJ inválido. Informe 14 dígitos numéricos.');
      return;
    }
    if (!novoFornecedor.setor || !novoFornecedor.num_colaboradores || !novoFornecedor.faturamento_anual) {
      setError('Selecione setor, porte e faturamento do fornecedor.');
      return;
    }
    if (!novoFornecedor.aceitar_termos) {
      setError('É necessário confirmar a veracidade das informações para criar o fornecedor.');
      return;
    }

    try {
      await createUser({
        tipo: 'fornecedor',
        nome,
        email,
        documento,
        setor: novoFornecedor.setor,
        nome_contato: nomeContato,
        cargo,
        num_colaboradores: novoFornecedor.num_colaboradores,
        faturamento_anual: novoFornecedor.faturamento_anual,
      });
      setSuccess('Fornecedor criado com sucesso. Credenciais temporárias enviadas por e-mail.');
      setNovoFornecedor({
        nome_empresa: '',
        cnpj: '',
        setor: '',
        num_colaboradores: '',
        faturamento_anual: '',
        nome_contato: '',
        cargo: '',
        email: '',
        aceitar_termos: false,
      });
      await loadData();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Erro ao criar fornecedor.');
    }
  };

  const handleDeleteUser = async () => {
    setError('');
    setSuccess('');
    try {
      await deleteUser(emailDelete);
      setSuccess('Usuario removido com sucesso.');
      await loadData();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Erro ao remover usuario.');
    }
  };

  const handleCreatePlano = async () => {
    setError('');
    setSuccess('');
    const pilarNormalizado = (() => {
      const valor = String(novoPlano.pilar_esg || '').trim().toUpperCase();
      if (valor === 'E' || valor.startsWith('AMBI')) return 'E';
      if (valor === 'S' || valor.startsWith('SOC')) return 'S';
      return 'G';
    })();

    try {
      await createPlanoAcao({
        ...novoPlano,
        pilar_esg: pilarNormalizado,
        id_colaborador_criador: userContext.userId,
      });
      setSuccess('Plano de ação enviado para o fornecedor com sucesso.');
      setNovoPlano({
        fornecedor_email: '',
        pilar_esg: 'G',
        prioridade: '🟡 Média',
        data_prazo: '',
        descricao: '',
        acoes_recomendadas: '',
      });
      await loadData();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Erro ao criar plano de acao.');
    }
  };

  const handleAtualizarStatusPlano = async (idPlano: number, status: 'ativo' | 'respondido' | 'inativo' | 'nao_respondido' | 'finalizado') => {
    setError('');
    setSuccess('');
    setPlanoAtualizandoId(idPlano);
    try {
      await updatePlanoAcaoStatus({
        id_plano: idPlano,
        status,
        id_colaborador: userContext.userId,
      });
      setData((current: any) => {
        if (!current) return current;
        if (Array.isArray(current)) {
          return current.map((plano: any) => {
            const currentId = Number(plano?.id_plano || plano?.id || 0);
            if (currentId !== idPlano) return plano;
            return { ...plano, status, atualizado_em: new Date().toISOString() };
          });
        }
        if (Array.isArray(current?.planos)) {
          return {
            ...current,
            planos: current.planos.map((plano: any) => {
              const currentId = Number(plano?.id_plano || plano?.id || 0);
              if (currentId !== idPlano) return plano;
              return { ...plano, status, atualizado_em: new Date().toISOString() };
            }),
          };
        }
        return current;
      });

      if (status === 'finalizado') {
        setActivePlanoColaboradorTab('finalizados');
      }

      setSuccess(`Status do plano #${idPlano} atualizado para ${status}.`);
      await loadData();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Erro ao atualizar status do plano.');
    } finally {
      setPlanoAtualizandoId(null);
    }
  };

  const handleResponderPlanoFornecedor = async (idPlano: number) => {
    setError('');
    setSuccess('');
    const resposta = String(respostaPlanosFornecedor[idPlano] || '').trim();
    if (!resposta) {
      setError('Informe a resposta do fornecedor antes de enviar.');
      return;
    }

    setPlanoRespondendoId(idPlano);
    try {
      await responderPlanoAcaoFornecedor({
        id_plano: idPlano,
        resposta_fornecedor: resposta,
        id_fornecedor: userContext.userId,
      });
      setSuccess(`Resposta registrada no plano #${idPlano}.`);
      setPlanoFornecedorSelecionado((current: any) => {
        if (!current) return current;
        const currentId = Number(current.id_plano || current.id || 0);
        if (currentId !== idPlano) return current;
        return {
          ...current,
          resposta_fornecedor: resposta,
          status: 'respondido',
          data_resposta_fornecedor: new Date().toISOString(),
        };
      });
      setRespostaPlanosFornecedor((current) => ({ ...current, [idPlano]: '' }));
      await loadData();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Erro ao responder plano de ação.');
    } finally {
      setPlanoRespondendoId(null);
    }
  };

  const abrirDetalhesPlanoFornecedor = (plano: any) => {
    const idPlano = Number(plano?.id_plano || plano?.id || 0);
    if (idPlano > 0) {
      setRespostaPlanosFornecedor((current) => {
        if (current[idPlano] !== undefined) {
          return current;
        }
        return { ...current, [idPlano]: String(plano?.resposta_fornecedor || '') };
      });
    }
    setPlanoFornecedorSelecionado(plano);
    setDetalhesPlanoFornecedorAberto(true);
  };

  const handleCreatePergunta = async () => {
    setError('');
    setSuccess('');
    if (!novaPergunta.texto.trim()) {
      setError('Informe o texto da pergunta.');
      return;
    }
    if (!novaPergunta.destinatarios.length) {
      setError('Selecione ao menos um fornecedor destinatário.');
      return;
    }
    try {
      await createPerguntaGestao({
        texto: novaPergunta.texto,
        pilar: pilarToBackend(novaPergunta.pilar),
        peso: novaPergunta.peso,
        destinatarios: novaPergunta.destinatarios,
        id_usuario: userContext.userId,
        permite_texto: novaPergunta.permite_texto,
        permite_anexo: novaPergunta.permite_anexo,
      });
      setSuccess('Pergunta criada com sucesso.');
      setNovaPergunta({ texto: '', pilar: 'E', peso: 'Baixo', permite_texto: true, permite_anexo: true, destinatarios: [] });
      await loadData();
      notificarPerguntasAtualizadas();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Erro ao criar pergunta.');
    }
  };

  const handleAbrirEdicaoPergunta = async (pergunta: any) => {
    setError('');
    setSuccess('');
    try {
      const fornecedores = await getFornecedoresDaPergunta(pergunta.id_pergunta);
      setPerguntaEmEdicao({
        id_pergunta: pergunta.id_pergunta,
        texto: pergunta.texto || '',
        pilar: pilarFromBackend(pergunta.pilar),
        peso: pergunta.peso || 'Baixo',
        permite_texto: Boolean(pergunta.permite_texto ?? true),
        permite_anexo: Boolean(pergunta.permite_anexo ?? true),
        destinatarios: Array.isArray(fornecedores?.fornecedores)
          ? fornecedores.fornecedores.map((item: any) => Number(item.id_usuario)).filter((id: number) => Number.isFinite(id) && id > 0)
          : [],
      });
    } catch (err: any) {
      setPerguntaEmEdicao({
        id_pergunta: pergunta.id_pergunta,
        texto: pergunta.texto || '',
        pilar: pilarFromBackend(pergunta.pilar),
        peso: pergunta.peso || 'Baixo',
        permite_texto: Boolean(pergunta.permite_texto ?? true),
        permite_anexo: Boolean(pergunta.permite_anexo ?? true),
        destinatarios: [],
      });
      setError(err.response?.data?.detail || 'Não foi possível carregar os destinatários desta pergunta.');
    }
  };

  const handleSalvarPerguntaEditada = async () => {
    if (!perguntaEmEdicao) {
      return;
    }
    setError('');
    setSuccess('');
    if (!String(perguntaEmEdicao.texto || '').trim()) {
      setError('Informe o texto da pergunta.');
      return;
    }
    if (!Array.isArray(perguntaEmEdicao.destinatarios) || !perguntaEmEdicao.destinatarios.length) {
      setError('Selecione ao menos um fornecedor destinatário.');
      return;
    }
    try {
      await updatePerguntaGestao(perguntaEmEdicao.id_pergunta, {
        texto: perguntaEmEdicao.texto,
        pilar: pilarToBackend(perguntaEmEdicao.pilar),
        peso: perguntaEmEdicao.peso,
        destinatarios: perguntaEmEdicao.destinatarios,
        id_usuario: userContext.userId,
        permite_texto: Boolean(perguntaEmEdicao.permite_texto),
        permite_anexo: Boolean(perguntaEmEdicao.permite_anexo),
      });
      setPerguntaEmEdicao(null);
      setSuccess('Pergunta atualizada com sucesso.');
      await loadData();
      notificarPerguntasAtualizadas();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Erro ao atualizar pergunta.');
    }
  };

  const handleApagarPergunta = async (idPergunta: number) => {
    setError('');
    setSuccess('');
    try {
      await deletePerguntaGestao(idPergunta);
      setSuccess('Pergunta deletada com sucesso.');
      await loadData();
      notificarPerguntasAtualizadas();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Erro ao deletar pergunta.');
    }
  };

  const handleAbrirAvaliacaoDetalhes = async (avaliacao: any) => {
    setRespostasAvaliacaoCarregando(true);
    setAvaliacaoSelecionada(avaliacao);
    setDetalhesAvaliacaoAberto(true);
    setDetalhesAvaliacaoCarregados(null);
    setValidacoesPorCodigo({});
    
    try {
      const detalhes = await getDetalhesAvaliacao(avaliacao.id_avaliacao);
      setDetalhesAvaliacaoCarregados(detalhes);
    } catch (err: any) {
      console.error('Erro ao carregar detalhes da avaliação:', err);
      setError('Erro ao carregar detalhes da avaliação');
    } finally {
      setRespostasAvaliacaoCarregando(false);
    }
  };

  const handleConfirmarAvaliacaoDetalhada = async () => {
    if (!detalhesAvaliacaoCarregados?.avaliacao) {
      setError('Detalhes da avaliação não carregados.');
      return;
    }

    const respostasPorPilar = detalhesAvaliacaoCarregados?.respostas_por_pilar || {};
    const respostasValidaveis: Array<{ codigo: string; resposta: string }> = [];

    (['E', 'S', 'G'] as const).forEach((pilar) => {
      const itens = Array.isArray(respostasPorPilar[pilar]) ? respostasPorPilar[pilar] : [];
      itens.forEach((item: any) => {
        if (respostaExigeValidacao(item?.resposta)) {
          respostasValidaveis.push({ codigo: String(item.codigo || ''), resposta: String(item.resposta || '') });
        }
      });
    });

    const avaliacaoRespostas: Record<string, string> = {};
    const pendentes: string[] = [];

    respostasValidaveis.forEach((item) => {
      const valor = validacoesPorCodigo[item.codigo];
      if (valor !== 'Aceito' && valor !== 'Negado') {
        pendentes.push(item.codigo);
        return;
      }
      avaliacaoRespostas[item.codigo] = valor;
    });

    if (pendentes.length) {
      setError(`Finalize Aceito/Negado nas perguntas: ${pendentes.join(', ')}`);
      return;
    }

    setError('');
    setSuccess('');
    try {
      const resposta = await saveFeedbackColaborador({
        id_fornecedor: Number(detalhesAvaliacaoCarregados.avaliacao.id_fornecedor),
        id_gestor: userContext.userId,
        feedback_e: 'Avaliação registrada pelo colaborador com base nas evidências do questionário.',
        feedback_s: 'Avaliação registrada pelo colaborador com base nas evidências do questionário.',
        feedback_g: 'Avaliação registrada pelo colaborador com base nas evidências do questionário.',
        feedback_geral: 'Questionário avaliado pelo colaborador. Consulte o protocolo para rastreabilidade desta análise.',
        recomendacoes: 'Consulte o feedback por pilar e implemente o plano de ação recomendado.',
        avaliacao_respostas: avaliacaoRespostas,
        status: 'enviado',
      });

      const protocolo = String(resposta?.protocolo || '');
      const score = resposta?.score_validado != null ? Number(resposta.score_validado) : null;
      const rating = resposta?.rating_validado ? String(resposta.rating_validado) : null;
      if (protocolo) {
        setComprovanteFeedback({ protocolo, score, rating });
      }

      setDetalhesAvaliacaoAberto(false);
      setAvaliacaoSelecionada(null);
      setDetalhesAvaliacaoCarregados(null);
      setActiveRecebidosTab('historico');
      await loadData();

      if (score != null && rating) {
        setSuccess(`Avaliação confirmada com sucesso. Protocolo: ${protocolo || 'Não informado'} | Nota validada: ${score.toFixed(1)}/100 (${rating}).`);
      } else {
        setSuccess(`Avaliação confirmada com sucesso. Protocolo: ${protocolo || 'Não informado'}.`);
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Erro ao confirmar avaliação.');
    }
  };

  const handleQuestionarioArquivoChange = (key: string, file: File | null) => {
    setQuestionarioNovoArquivo((current) => ({ ...current, [key]: file }));
  };

  const montarPayloadProgressoQuestionario = () => {
    const payload: Record<string, any> = {
      ultima_atualizacao: new Date().toISOString(),
    };

    const chaves = new Set<string>([
      ...Object.keys(questionarioRespostas || {}),
      ...Object.keys(questionarioComentarios || {}),
    ]);

    chaves.forEach((key) => {
      const codigo = codigoResposta(key);
      payload[codigo] = {
        resposta: String(questionarioRespostas[key] || 'Selecione'),
        comentario: String(questionarioComentarios[key] || '').trim(),
      };
    });

    return payload;
  };

  const handleSalvarProgresso = async () => {
    setError('');
    setSuccess('');
    try {
      await saveQuestionarioProgresso({
        id_fornecedor: userContext.userId,
        respostas_atuais: montarPayloadProgressoQuestionario(),
      });
      setSuccess('Progresso salvo com sucesso.');
      await loadData();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Erro ao salvar progresso.');
    }
  };

  const handleSubmeterQuestionario = async () => {
    setError('');
    setSuccess('');
    try {
      if (Boolean(data?.statusEnvio?.bloqueado)) {
        setError(String(data?.statusEnvio?.mensagem || 'Seu último questionário está em análise técnica. Aguarde o feedback para realizar um novo envio.'));
        return;
      }

      const mapaPerguntasBase = new Map<string, string>();
      const mapaPerguntasCustom = new Map<string, { pergunta: string; permite_texto: boolean; permite_anexo: boolean }>();
      (['E', 'S', 'G'] as const).forEach((sigla) => {
        perguntasAgrupadas[sigla].forEach((item: any, idx: number) => {
          const codigoResposta = String(item?.codigo_resposta || '').trim();
          const chavePergunta = codigoResposta ? chaveFrontendPorCodigo(codigoResposta) : `custom_${String(item?.id_pergunta || `${sigla}${idx}`)}`;
          mapaPerguntasBase.set(chavePergunta, String(item?.texto || `Pergunta ${chavePergunta}`));
          mapaPerguntasCustom.set(chavePergunta, {
            pergunta: String(item?.texto || `Pergunta customizada ${chavePergunta}`),
            permite_texto: Boolean(item?.permite_texto ?? true),
            permite_anexo: Boolean(item?.permite_anexo ?? true),
          });
        });
      });

      const todasChaves = new Set<string>([
        ...Object.keys(questionarioRespostas || {}),
        ...Object.keys(questionarioComentarios || {}),
        ...Object.keys(questionarioNovoArquivo || {}),
      ]);

      const faltamAnexos: string[] = [];
      const respostasQuestaoDetalhes: Record<string, any> = {};
      const respostasPersonalizadas: Record<string, string> = {};

      todasChaves.forEach((key) => {
        const resposta = String(questionarioRespostas[key] || 'Selecione').trim();
        const comentario = String(questionarioComentarios[key] || '').trim();
        const arquivoSelecionado = questionarioNovoArquivo[key];
        const codigo = codigoResposta(key);

        const perguntaBase = mapaPerguntasBase.get(key);
        const perguntaCustom = mapaPerguntasCustom.get(key);
        const pergunta = perguntaBase || perguntaCustom?.pergunta || `Pergunta ${codigo}`;
        const permiteTexto = perguntaCustom ? perguntaCustom.permite_texto : true;
        const permiteAnexo = perguntaCustom ? perguntaCustom.permite_anexo : true;

        const respostaNormalizada = resposta.toLowerCase();
        const respostaExigeAnexo = permiteAnexo && respostaNormalizada !== 'não' && respostaNormalizada !== 'nao' && respostaNormalizada !== 'selecione' && respostaNormalizada !== '';
        if (respostaExigeAnexo && !arquivoSelecionado) {
          faltamAnexos.push(`${codigo} - ${pergunta}`);
        }

        respostasQuestaoDetalhes[codigo] = {
          pergunta,
          resposta,
          permite_texto: permiteTexto,
          permite_anexo: permiteAnexo,
          texto_adicional: comentario,
          arquivo_nome: arquivoSelecionado?.name || null,
          arquivo_tipo: arquivoSelecionado?.type || null,
        };

        if (comentario) {
          respostasPersonalizadas[codigo] = comentario;
        }
      });

      if (faltamAnexos.length) {
        const lista = faltamAnexos.slice(0, 8).join('\n• ');
        const sufixo = faltamAnexos.length > 8 ? `\n• ... e mais ${faltamAnexos.length - 8} pergunta(s)` : '';
        setError(`Antes de submeter, anexe os documentos obrigatórios nas perguntas com resposta diferente de "Não".\n\nPerguntas sem anexo:\n• ${lista}${sufixo}`);
        return;
      }

      const anexos = await Promise.all(
        Object.entries(questionarioNovoArquivo)
          .filter(([, file]) => Boolean(file))
          .map(async ([key, file]) => {
            const arquivo = file as File;
            return {
              codigo_resposta: codigoResposta(key),
              nome_arquivo: arquivo.name,
              mime_tipo: arquivo.type || 'application/octet-stream',
              conteudo_base64: await fileToBase64(arquivo),
            };
          })
      );

      await submitQuestionario({
        id_fornecedor: userContext.userId,
        resultado: {},
        respostas: { ...questionarioRespostas },
        respostas_questao: respostasQuestaoDetalhes,
        respostas_personalizadas: respostasPersonalizadas,
        anexos,
      });
      setSuccess('Questionario submetido com sucesso.');
      await loadData();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Erro ao submeter questionario.');
    }
  };

  const abrirDetalhesValidacaoFeedbackFornecedor = (feedback: any) => {
    setFeedbackFornecedorSelecionado(feedback);
    setFeedbackFornecedorDetalheAberto(true);
  };

  const atualizarValidacaoPergunta = (idFornecedor: number, codigo: string, valor: 'Selecione' | 'Aceito' | 'Negado') => {
    const chave = chaveValidacao(idFornecedor, codigo);
    setAvaliacoesPorPergunta((current) => ({ ...current, [chave]: valor }));
  };

  const enviarAvaliacaoColaborador = async (avaliacao: any) => {
    setError('');
    setSuccess('');

    const detalhes = detalheRespostaMap(avaliacao);
    const codigosValidaveis = Object.entries(detalhes)
      .filter(([, info]) => typeof info === 'object' && respostaExigeValidacao((info as any)?.resposta))
      .map(([codigo]) => codigo)
      .sort();

    const avaliacaoRespostas: Record<string, string> = {};
    const pendentes: string[] = [];

    codigosValidaveis.forEach((codigo) => {
      const valor = avaliacoesPorPergunta[chaveValidacao(avaliacao.id_fornecedor, codigo)];
      if (valor !== 'Aceito' && valor !== 'Negado') {
        pendentes.push(codigo);
        return;
      }
      avaliacaoRespostas[codigo] = valor;
    });

    if (pendentes.length) {
      setError(`Para concluir a avaliação, finalize Aceito/Negado nas perguntas: ${pendentes.join(', ')}`);
      return;
    }

    try {
      const resposta = await saveFeedbackColaborador({
        id_fornecedor: Number(avaliacao.id_fornecedor),
        id_gestor: userContext.userId,
        feedback_e: 'Avaliação registrada pelo colaborador com base nas evidências do questionário.',
        feedback_s: 'Avaliação registrada pelo colaborador com base nas evidências do questionário.',
        feedback_g: 'Avaliação registrada pelo colaborador com base nas evidências do questionário.',
        feedback_geral: 'Questionário avaliado pelo colaborador. Consulte o protocolo para rastreabilidade desta análise.',
        recomendacoes: 'Consulte o feedback por pilar e implemente o plano de ação recomendado.',
        avaliacao_respostas: avaliacaoRespostas,
        status: 'enviado',
      });

      const score = resposta?.score_validado != null ? Number(resposta.score_validado) : null;
      const rating = resposta?.rating_validado ? String(resposta.rating_validado) : null;
      const protocolo = resposta?.protocolo ? String(resposta.protocolo) : '';

      if (protocolo) {
        setComprovanteFeedback({ protocolo, score, rating });
      }

      if (score != null && rating) {
        setSuccess(`Devolutiva formalizada com sucesso. Protocolo: ${protocolo || 'Não informado'} | Nota validada: ${score.toFixed(1)}/100 (${rating}).`);
      } else {
        setSuccess(`Devolutiva formalizada com sucesso. Protocolo: ${protocolo || 'Não informado'}.`);
      }
      await loadData();
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Erro ao formalizar devolutiva.');
    }
  };

  const rankingRows = Array.isArray(data?.ranking?.ranking)
    ? data.ranking.ranking
    : Array.isArray(data?.ranking)
      ? data.ranking
      : Array.isArray(data)
        ? data
        : [];
  const logsRows = Array.isArray(data) ? data : Array.isArray(data?.logs) ? data.logs : [];
  const colaboradoresRows = Array.isArray(data?.colaboradores)
    ? data.colaboradores
    : Array.isArray(data?.usuarios?.colaboradores)
      ? data.usuarios.colaboradores
      : [];
  const fornecedoresCadastroRows = Array.isArray(data?.fornecedores)
    ? data.fornecedores
    : Array.isArray(data?.usuarios?.fornecedores)
      ? data.usuarios.fornecedores
      : [];
  const plansRows = Array.isArray(data) ? data : Array.isArray(data?.planos) ? data.planos : [];
  const perguntasRows = Array.isArray(data?.perguntas?.perguntas)
    ? data.perguntas.perguntas
    : Array.isArray(data?.perguntas)
      ? data.perguntas
      : Array.isArray(data)
        ? data
        : [];
  const fornecedoresRows = Array.isArray(data?.fornecedores?.fornecedores)
    ? data.fornecedores.fornecedores
    : Array.isArray(data?.fornecedores)
      ? data.fornecedores
      : [];
  const avaliacoesRows = Array.isArray(data?.avaliacoes)
    ? data.avaliacoes
    : Array.isArray(data?.avaliacoes?.avaliacoes)
      ? data.avaliacoes.avaliacoes
      : Array.isArray(data?.avaliacoes?.items)
        ? data.avaliacoes.items
        : Array.isArray(data?.avaliacoes?.rows)
          ? data.avaliacoes.rows
          : Array.isArray(data?.avaliacoes?.data)
            ? data.avaliacoes.data
            : Array.isArray(data?.avaliacoes?.resultado)
              ? data.avaliacoes.resultado
              : Array.isArray(data)
                ? data
                : [];
  const historicoRows = Array.isArray(data?.historico)
    ? data.historico
    : Array.isArray(data?.historico?.historico)
      ? data.historico.historico
      : Array.isArray(data?.historico?.items)
        ? data.historico.items
        : Array.isArray(data?.historico?.rows)
          ? data.historico.rows
          : Array.isArray(data?.historico?.data)
            ? data.historico.data
            : [];
  const avaliacoesPendentesRows = avaliacoesRows.filter((item: any) => !Boolean(item?.avaliado_colaborador));
  const historicoFiltradoRows = historicoRows.filter((item: any) => {
    const termo = protocoloBuscaHistorico.trim().toLowerCase();
    if (!termo) return true;
    return String(item?.protocolo || '').toLowerCase().includes(termo);
  });
  const feedbackRows = Array.isArray(data?.feedbacks)
    ? data.feedbacks
    : Array.isArray(data?.feedback)
      ? data.feedback
    : Array.isArray(data?.itens)
      ? data.itens
      : Array.isArray(data)
        ? data
        : [];
  const perguntasAgrupadas = agruparPerguntasPorPilar(perguntasRows);

  const summaryCards = (() => {
    switch (module.id) {
      case 'admin-dashboard': {
        const total = Number(data?.metricas?.total_fornecedores ?? rankingRows.length ?? 0);
        const score = Number(data?.metricas?.score_medio ?? (rankingRows.length ? rankingRows.reduce((acc: number, item: any) => acc + Number(item.score_final || 0), 0) / rankingRows.length : 0));
        const highRisk = Number(data?.metricas?.risco_alto ?? rankingRows.filter((item: any) => Number(item.score_final) < 50).length);
        return [
          { label: 'Fornecedores', value: String(total), hint: 'Base geral do painel executivo.' },
          { label: 'Score médio', value: `${Number.isFinite(score) ? score.toFixed(1) : '--'}/100`, hint: 'Referência consolidada do ESG.' },
          { label: 'Risco alto', value: String(highRisk), hint: 'Itens que precisam de ação.' },
          { label: 'Ranking ativo', value: String(rankingRows.length), hint: 'Fornecedores com avaliação válida.' },
        ];
      }
      case 'auditoria-dashboard':
        return [
          { label: 'Logs carregados', value: String(logsRows.length), hint: 'Trilha recente de eventos.' },
          { label: 'Primeiro registro', value: logsRows[0]?.acao || '--', hint: 'Último evento disponível na tela.' },
          { label: 'Integridade', value: 'WORM', hint: 'Registros preparados para auditoria.' },
          { label: 'Status', value: loading ? 'Carregando' : 'Ativo', hint: 'Conexão com o backend.' },
        ];
      case 'gestao-questionarios':
        return [];
      case 'questionario-esg-abas':
      case 'questionario-esg-completo':
        return [
          { label: 'Perguntas', value: String(perguntasRows.length), hint: 'Quantidade disponível na tela.' },
          { label: 'Formato', value: module.id.includes('abas') ? 'Por abas' : 'Completo', hint: 'Experiência do formulário.' },
          { label: 'Foco', value: 'Avaliação ESG', hint: 'Fluxo digital ESG.' },
          { label: 'Status', value: loading ? 'Carregando' : 'Pronto', hint: 'Tela conectada ao backend.' },
        ];
      case 'colaborador-respostas-fornecedor':
        return [];
      case 'usuario-management':
        return [
          { label: 'Colaboradores', value: String(colaboradoresRows.length), hint: 'Contas internas com RBAC.' },
          { label: 'Fornecedores', value: String(fornecedoresCadastroRows.length), hint: 'Empresas cadastradas no portal.' },
          { label: 'Últimos 24h', value: '0', hint: 'Usuários criados hoje.' },
          { label: 'Ativos', value: String(colaboradoresRows.filter((u: any) => u.status === 'Ativo').length), hint: 'Usuários com acesso ativo.' },
        ];
      case 'plano-acao':
        {
          const hoje = new Date();
          hoje.setHours(0, 0, 0, 0);
          const prioridadeAlta = plansRows.filter((item: any) => String(item?.prioridade || '').toLowerCase().includes('alta')).length;
          const atrasados = plansRows.filter((item: any) => {
            const prazoRaw = item?.prazo || item?.data_prazo;
            if (!prazoRaw) return false;
            const prazo = new Date(prazoRaw);
            if (Number.isNaN(prazo.getTime())) return false;
            prazo.setHours(0, 0, 0, 0);
            const status = String(item?.status || '').toLowerCase();
            return prazo < hoje && status !== 'respondido' && status !== 'inativo';
          }).length;
          const respondidos = plansRows.filter((item: any) => String(item?.status || '').toLowerCase() === 'respondido').length;
        return [
          { label: 'Planos de Ação', value: String(plansRows.length), hint: 'Carteira total enviada para fornecedores.' },
          { label: 'Alta prioridade', value: String(prioridadeAlta), hint: 'Demandas criticas para acompanhamento.' },
          { label: 'Atrasados', value: String(atrasados), hint: 'Planos fora do prazo e sem conclusao.' },
          { label: 'Respondidos', value: String(respondidos), hint: 'Planos com devolutiva registrada pelo fornecedor.' },
        ];
      }
      case 'fornecedor-plano-acao': {
        const ativos = plansRows.filter((item: any) => String(item?.status || '').toLowerCase() === 'ativo').length;
        const respondidos = plansRows.filter((item: any) => String(item?.status || '').toLowerCase() === 'respondido').length;
        const inativos = plansRows.filter((item: any) => String(item?.status || '').toLowerCase() === 'inativo').length;
        return [
          { label: 'Planos recebidos', value: String(plansRows.length), hint: 'Demandas enviadas pelo time colaborador.' },
          { label: 'Ativos', value: String(ativos), hint: 'Planos pendentes de tratativa ou acompanhamento.' },
          { label: 'Respondidos', value: String(respondidos), hint: 'Planos já respondidos com evidências.' },
          { label: 'Inativos', value: String(inativos), hint: 'Planos pausados no ciclo atual.' },
        ];
      }
      case 'fornecedor-dashboard':
      case 'fornecedor-dashboard-novo':
        return [];
      case 'questionario-fornecedor':
        return [];
      case 'ranking-fornecedores': {
        const bestScore = rankingRows.length ? Number(rankingRows[0]?.score_final || 0) : 0;
        return [
          { label: 'Avaliados', value: String(rankingRows.length), hint: 'Base considerada no ranking.' },
          { label: 'Baixo risco', value: String(rankingRows.filter((item: any) => Number(item.score_final) >= 70).length), hint: 'Empresas com maturidade ESG acima de 70.' },
          { label: 'Médio/alto risco', value: String(rankingRows.filter((item: any) => Number(item.score_final) < 70).length), hint: 'Pontos de atenção que exigem acompanhamento.' },
          { label: 'Melhor score', value: `${bestScore.toFixed(1)}`, hint: 'Liderança atual entre os fornecedores avaliados.' },
        ];
      }
      case 'feedback-fornecedor':
        return [
          { label: 'Feedbacks', value: String(feedbackRows.length), hint: 'Retornos recebidos.' },
          { label: 'Leitura', value: 'Acompanhar', hint: 'Marcar como lido quando necessário.' },
          { label: 'Canal', value: 'Fornecedor', hint: 'Visão do usuário logado.' },
          { label: 'Status', value: loading ? 'Carregando' : 'Pronto', hint: 'Integração ativa.' },
        ];
      default:
        return [
          { label: 'Status', value: loading ? 'Carregando' : 'Pronto', hint: 'Tela carregada do backend.' },
          { label: 'Integração', value: 'Ativa', hint: 'Comunicação com FastAPI.' },
          { label: 'Layout', value: 'Web app', hint: 'Base visual padronizada.' },
          { label: 'Dados', value: data ? 'Sim' : '--', hint: 'Payload disponível.' },
        ];
    }
  })();

  const perguntasQuestionario = {
    E: [
      ['e1', '1. Utilizamos energias renováveis em nossas operações?'],
      ['e2', '2. Possuímos certificação ambiental (ISO 14001 ou equivalente)?'],
      ['e3', '3. Temos programa de redução de emissões de carbono?'],
      ['e4', '4. Implementamos gestão adequada de resíduos?'],
      ['e5', '5. Possuímos comitê de sustentabilidade ambiental?'],
    ],
    S: [
      ['s1', '6. Possuímos programa de segurança e saúde ocupacional?'],
      ['s2', '7. Oferecemos benefícios adequados aos colaboradores?'],
      ['s3', '8. Temos políticas contra discriminação e assédio?'],
      ['s4', '9. Investimos em treinamento e desenvolvimento profissional?'],
      ['s5', '10. Participamos de programas de responsabilidade social?'],
    ],
    G: [
      ['g1', '11. Possuímos Conselho de Administração estruturado?'],
      ['g2', '12. Temos políticas de conformidade e compliance?'],
      ['g3', '13. Realizamos auditorias internas regularmente?'],
      ['g4', '14. Temos código de ética e conduta definido?'],
      ['g5', '15. Possuímos comitê de governança corporativa?'],
    ],
  } as const;

  const answerOptions = module.id === 'questionario-fornecedor'
    ? ['Selecione', 'Sim', 'Não']
    : ['Selecione', 'Sim', 'Parcial', 'Em processo', 'Não'];

  const progressoQuestionarioFornecedor = (() => {
    const respostasSalvas = extrairMapaRespostas(data?.progresso?.respostas);
    const respostasCombinadas: Record<string, string> = {};

    Object.entries(respostasSalvas).forEach(([codigo, info]) => {
      respostasCombinadas[codigo] = String(info.resposta || 'Selecione');
    });
    Object.entries(questionarioRespostas || {}).forEach(([key, value]) => {
      respostasCombinadas[codigoResposta(key)] = String(value || 'Selecione');
    });

    return (['E', 'S', 'G'] as const).map((sigla) => {
      const perguntasDoPilar = perguntasAgrupadas[sigla] || [];
      const total = perguntasDoPilar.length;
      let respondidas = 0;

      perguntasDoPilar.forEach((pergunta: any, index: number) => {
        const codigoPergunta = String(pergunta?.codigo_resposta || '').trim();
        const chaveResposta = codigoPergunta ? chaveFrontendPorCodigo(codigoPergunta) : `custom_${String(pergunta.id_pergunta || `${sigla}${index}`)}`;
        const codigoPersistido = codigoPergunta ? codigoPergunta : codigoResposta(chaveResposta);
        if (respostaMarcada(respostasCombinadas[codigoPersistido])) {
          respondidas += 1;
        }
      });

      const percentual = total ? Math.round((respondidas / total) * 100) : 0;
      return {
        sigla,
        nome: sigla === 'E' ? 'Ambiental' : sigla === 'S' ? 'Social' : 'Governança',
        total,
        respondidas,
        percentual,
      };
    });
  })();

  const updateQuestionario = (key: string, value: string) => {
    setQuestionarioRespostas((current) => ({ ...current, [key]: value }));
  };

  const renderAnswerField = (key: string, label: string, permitirTexto = true, permitirAnexo = true) => (
    <div className="module-list-item" key={key} style={{ flexDirection: 'column', alignItems: 'stretch', gap: '6px', padding: '10px 11px' }}>
      <div className="module-list-title" style={{ fontSize: '0.84rem', lineHeight: 1.35 }}>{label}</div>
      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(150px, 220px) minmax(200px, 1fr)', gap: '8px', alignItems: 'center' }}>
        <select className="module-input" value={questionarioRespostas[key] || 'Selecione'} onChange={(event) => updateQuestionario(key, event.target.value)} style={{ fontSize: '0.84rem', padding: '7px 10px' }}>
          {answerOptions.map((option) => (
            <option key={option} value={option}>{option}</option>
          ))}
        </select>
        {permitirAnexo ? (
          <input
            className="module-input"
            type="file"
            accept=".pdf,.png,.jpg,.jpeg,.xlsx,.xls,.docx"
            onChange={(event) => handleQuestionarioArquivoChange(key, event.target.files?.[0] || null)}
            style={{ fontSize: '0.8rem', padding: '7px 9px' }}
          />
        ) : (
          <div className="module-pill" style={{ justifyContent: 'center', color: '#64748b', backgroundColor: '#f8fafc' }}>Anexo opcional desativado</div>
        )}
      </div>
      {permitirTexto ? (
        <textarea
          className="module-textarea"
          placeholder="Comentário / evidência (até 500 caracteres)"
          value={questionarioComentarios[key] || ''}
          onChange={(event) => setQuestionarioComentarios((current) => ({ ...current, [key]: event.target.value }))}
          style={{ minHeight: '68px', fontSize: '0.84rem', padding: '8px 10px' }}
        />
      ) : null}
      <div style={{ color: '#64748b', fontSize: '0.72rem' }}>{permitirAnexo ? 'Anexe uma evidência para respostas positivas.' : 'Resposta sem anexo obrigatório nesta pergunta.'}</div>
    </div>
  );

  const enviarQuestionario = async () => {
    await handleSubmeterQuestionario();
  };

  const renderModulePrimary = () => {
    switch (module.id) {
      case 'auditoria-dashboard':
        return (
          <div>
            <div className="module-section" style={{ marginTop: 0, paddingTop: 0, borderTop: 0 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '10px', gap: '12px' }}>
                <div style={{ flex: 1 }}>
                  <h3 className="module-section-title" style={{ marginBottom: '4px' }}>Trilha de Auditoria e Integridade</h3>
                  <p className="module-section-subtitle" style={{ fontSize: '0.82rem', marginBottom: 0 }}>Registros imutáveis de ações e eventos relevantes para análise de segurança.</p>
                </div>
                <div style={{ display: 'flex', gap: '6px', flexShrink: 0 }}>
                  <button className="module-button secondary" onClick={() => baixarLogsAuditoria('json')} style={{ fontSize: '0.78rem', padding: '6px 10px', whiteSpace: 'nowrap' }}>📥 JSON</button>
                  <button className="module-button secondary" onClick={() => baixarLogsAuditoria('csv')} style={{ fontSize: '0.78rem', padding: '6px 10px', whiteSpace: 'nowrap' }}>📥 CSV</button>
                </div>
              </div>
              <div className="module-list" style={{ marginTop: '8px', maxHeight: '360px', overflowY: 'auto', paddingRight: '6px' }}>
                {(logsRows || []).slice(0, 20).map((log: any, index: number) => {
                  // Definir cor baseado no tipo de ação
                  const getTipoAcaoCor = (acao: string) => {
                    const acaoLower = String(acao || '').toLowerCase();
                    if (acaoLower.includes('login') || acaoLower.includes('acesso')) {
                      return { bg: '#e0f2fe', border: '#0369a1', textColor: '#003f6e', icon: '🔐' };
                    } else if (acaoLower.includes('delete') || acaoLower.includes('removido') || acaoLower.includes('exclusão')) {
                      return { bg: '#fee2e2', border: '#dc2626', textColor: '#7f1d1d', icon: '🗑️' };
                    } else if (acaoLower.includes('criar') || acaoLower.includes('criação') || acaoLower.includes('admin')) {
                      return { bg: '#dbeafe', border: '#2563eb', textColor: '#1e3a8a', icon: '✨' };
                    } else if (acaoLower.includes('atualiz') || acaoLower.includes('editar')) {
                      return { bg: '#fef3c7', border: '#d97706', textColor: '#78350f', icon: '✏️' };
                    } else if (acaoLower.includes('erro') || acaoLower.includes('falha')) {
                      return { bg: '#fecaca', border: '#991b1b', textColor: '#7f1d1d', icon: '⚠️' };
                    } else {
                      return { bg: '#f3f4f6', border: '#6b7280', textColor: '#374151', icon: '📋' };
                    }
                  };
                  
                  const tipoAcao = getTipoAcaoCor(log.acao);
                  const temHashValido = Boolean(log.hash_assinatura);

                  return (
                    <details key={`${log.data_hora || index}-${index}`} className="module-preview" style={{ fontSize: '0.74rem', backgroundColor: tipoAcao.bg, borderLeft: `4px solid ${tipoAcao.border}`, borderRadius: '6px', margin: '2px 0' }}>
                      <summary style={{ fontSize: '0.74rem', lineHeight: 1.2, color: tipoAcao.textColor, fontWeight: '600', padding: '4px 0 4px 4px', cursor: 'pointer' }}>
                        <span style={{ fontSize: '0.85rem', marginRight: '4px' }}>{tipoAcao.icon}</span>
                        <strong>{log.acao || 'Evento'}</strong> • {log.usuario_nome || 'Sistema'} • <span style={{ fontSize: '0.68rem', color: tipoAcao.textColor }}>{log.data_hora || '--'}</span>
                      </summary>
                      <div style={{ padding: '5px 8px 5px', fontSize: '0.72rem', borderTop: `1px solid ${tipoAcao.border}33` }}>
                        <div className="module-pill-row" style={{ marginTop: 0, marginBottom: 3, gap: '2px' }}>
                          <span className="module-pill" style={{ backgroundColor: tipoAcao.bg, borderColor: tipoAcao.border, color: tipoAcao.textColor, fontSize: '0.66rem', padding: '1px 4px' }}>📍 {log.recurso_acessado || 'Recurso não informado'}</span>
                          <span className="module-pill" style={{ backgroundColor: '#f0fdf4', borderColor: '#22c55e', color: '#166534', fontSize: '0.66rem', padding: '1px 4px' }}>🌐 IP {log.ip_origem || '--'}</span>
                          <span 
                            className="module-pill" 
                            style={{ 
                              backgroundColor: temHashValido ? '#d1fae5' : '#fee2e2', 
                              borderColor: temHashValido ? '#10b981' : '#fca5a5', 
                              color: temHashValido ? '#065f46' : '#991b1b',
                              fontWeight: temHashValido ? '700' : '500',
                              fontSize: '0.66rem',
                              padding: '1px 4px'
                            }}
                          >
                            {temHashValido ? '✅ OK' : '❌ Sem'}
                          </span>
                        </div>
                        <div style={{ display: 'grid', gap: '2px', fontSize: '0.72rem', color: tipoAcao.textColor, lineHeight: 1.3 }}>
                          <div><strong>👤</strong> {log.usuario_nome || 'Sistema'}</div>
                          <div><strong>🔗</strong> {log.recurso_acessado || '--'}</div>
                          <div><strong>⏰</strong> {log.data_hora || '--'}</div>
                          <div><strong>🔐</strong> <span style={{ color: tipoAcao.textColor, wordBreak: 'break-all', fontSize: '0.68rem', fontFamily: 'monospace', backgroundColor: 'rgba(0,0,0,0.05)', padding: '1px 3px', borderRadius: '2px' }}>{log.hash_assinatura || '--'}</span></div>
                        </div>
                      </div>
                    </details>
                  );
                })}
              </div>
            </div>
          </div>
        );

      case 'gestao-questionarios':
        return (
          <div>
            <div className="module-section" style={{ marginTop: 0, paddingTop: 0, borderTop: 0 }}>
              <h3 className="module-section-title">Gestão de Perguntas</h3>
              <p className="module-section-subtitle">Crie, edite e organize as perguntas do questionário do fornecedor por pilar ESG.</p>
              <div className="module-tab-row" style={{ marginTop: '12px' }}>
                <button type="button" className={`module-tab-button ${activePerguntasGestaoTab === 'listar' ? 'is-active' : ''}`} onClick={() => setActivePerguntasGestaoTab('listar')}>📋 Perguntas cadastradas</button>
                <button type="button" className={`module-tab-button ${activePerguntasGestaoTab === 'adicionar' ? 'is-active' : ''}`} onClick={() => setActivePerguntasGestaoTab('adicionar')}>➕ Adicionar pergunta</button>
              </div>
            </div>

            {activePerguntasGestaoTab === 'listar' && perguntaEmEdicao ? (
              <div className="module-section" style={{ backgroundColor: '#f0fdf4', borderLeft: '4px solid #0f766e', borderRadius: '6px' }}>
                <h3 className="module-section-title" style={{ color: '#0f766e' }}>✏️ Editar Pergunta</h3>
                <div className="module-form-grid" style={{ marginTop: '12px' }}>
                  <div style={{ gridColumn: '1 / -1', backgroundColor: '#fff', padding: '12px', borderRadius: '6px', border: '1px solid #e2e8f0' }}>
                    <label className="module-list-title" style={{ fontSize: '0.85rem', marginBottom: '6px', display: 'block', color: '#64748b' }}>📝 Texto da Pergunta</label>
                    <textarea className="module-textarea" placeholder="Texto da pergunta" value={perguntaEmEdicao.texto} onChange={(e) => setPerguntaEmEdicao({ ...perguntaEmEdicao, texto: e.target.value })} />
                  </div>
                  <div style={{ gridColumn: '1 / -1', backgroundColor: '#fff', padding: '12px', borderRadius: '6px', border: '1px solid #e2e8f0' }}>
                    <label className="module-list-title" style={{ fontSize: '0.85rem', marginBottom: '6px', display: 'block', color: '#64748b' }}>⚙️ Configurações da Pregunta</label>
                    <div className="module-form-grid two" style={{ gap: '8px' }}>
                      <div>
                        <label style={{ fontSize: '0.8rem', color: '#94a3b8', marginBottom: '4px', display: 'block' }}>Pilar ESG</label>
                        <select className="module-select" value={perguntaEmEdicao.pilar} onChange={(e) => setPerguntaEmEdicao({ ...perguntaEmEdicao, pilar: e.target.value })}>
                          {pilarOptions.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
                        </select>
                      </div>
                      <div>
                        <label style={{ fontSize: '0.8rem', color: '#94a3b8', marginBottom: '4px', display: 'block' }}>Peso</label>
                        <select className="module-select" value={perguntaEmEdicao.peso} onChange={(e) => setPerguntaEmEdicao({ ...perguntaEmEdicao, peso: e.target.value })}>
                          {pesoOptions.map((option) => <option key={option} value={option}>{option}</option>)}
                        </select>
                      </div>
                    </div>
                  </div>
                  <div style={{ gridColumn: '1 / -1', display: 'flex', alignItems: 'center', gap: '12px', padding: '12px', backgroundColor: '#fffbeb', borderRadius: '6px', border: '1px solid #fcd34d' }}>
                    <input 
                      type="checkbox" 
                      checked={Boolean(perguntaEmEdicao.permite_texto)} 
                      onChange={(e) => setPerguntaEmEdicao({ ...perguntaEmEdicao, permite_texto: e.target.checked })} 
                      style={{ width: '16px', height: '16px', accentColor: '#0f766e', cursor: 'pointer' }} 
                    />
                    <span className="module-list-title" style={{ fontSize: '0.86rem', margin: 0 }}>✏️ Permitir texto livre para o fornecedor</span>
                  </div>
                  <div style={{ gridColumn: '1 / -1', display: 'flex', alignItems: 'center', gap: '12px', padding: '12px', backgroundColor: '#ecfeff', borderRadius: '6px', border: '1px solid #67e8f9' }}>
                    <input 
                      type="checkbox" 
                      checked={Boolean(perguntaEmEdicao.permite_anexo)} 
                      onChange={(e) => setPerguntaEmEdicao({ ...perguntaEmEdicao, permite_anexo: e.target.checked })} 
                      style={{ width: '16px', height: '16px', accentColor: '#0f766e', cursor: 'pointer' }} 
                    />
                    <span className="module-list-title" style={{ fontSize: '0.86rem', margin: 0 }}>📎 Permitir anexo de documento para o fornecedor</span>
                  </div>
                  <div style={{ gridColumn: '1 / -1', backgroundColor: '#fff', padding: '12px', borderRadius: '6px', border: '1px solid #e2e8f0', display: 'grid', gap: '8px', position: 'relative' }}>
                    <label className="module-list-title" style={{ fontSize: '0.85rem', color: '#64748b' }}>👥 Selecione o Fornecedor</label>
                    <button
                      type="button"
                      onClick={() => setDropdownEdicaoAberto(!dropdownEdicaoAberto)}
                      className="module-button secondary"
                      style={{ textAlign: 'left', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}
                    >
                      <span>
                        {perguntaEmEdicao.destinatarios?.length ? `${perguntaEmEdicao.destinatarios.length} fornecedor(es) selecionado(s)` : 'Clique para selecionar'}
                      </span>
                      <span style={{ fontSize: '0.8rem' }}>{dropdownEdicaoAberto ? '▼' : '▶'}</span>
                    </button>
                    {dropdownEdicaoAberto && (
                      <div style={{ position: 'absolute', top: '100%', left: 0, right: 0, backgroundColor: '#fff', border: '1px solid #e2e8f0', borderRadius: '6px', boxShadow: '0 4px 12px rgba(0,0,0,0.1)', zIndex: 10, marginTop: '2px' }}>
                        <div style={{ maxHeight: '240px', overflowY: 'auto' }}>
                          <button
                            type="button"
                            onClick={() => {
                              const todosIds = fornecedoresRows.map((f: any) => Number(f.id_usuario));
                              setPerguntaEmEdicao({ ...perguntaEmEdicao, destinatarios: todosIds });
                            }}
                            style={{ width: '100%', padding: '10px 12px', textAlign: 'left', fontSize: '0.88rem', fontWeight: '600', backgroundColor: '#f0fdf4', borderBottom: '1px solid #e2e8f0', cursor: 'pointer', color: '#15803d', transition: 'background-color 0.2s' }}
                            onMouseEnter={(e) => (e.currentTarget.style.backgroundColor = '#dcfce7')}
                            onMouseLeave={(e) => (e.currentTarget.style.backgroundColor = '#f0fdf4')}
                          >
                            ✓ Enviar para todos
                          </button>
                          {fornecedoresRows.map((fornecedor: any) => {
                            const idFornecedor = Number(fornecedor.id_usuario);
                            const nomeFornecedor = fornecedor.nome_razao || fornecedor.nome || fornecedor.email || `Fornecedor ${idFornecedor}`;
                            const isSelected = perguntaEmEdicao.destinatarios?.includes(idFornecedor);
                            return (
                              <button
                                key={`edit-forn-${idFornecedor}`}
                                type="button"
                                onClick={() => {
                                  const newDest = isSelected 
                                    ? perguntaEmEdicao.destinatarios.filter((id: number) => id !== idFornecedor)
                                    : [...(perguntaEmEdicao.destinatarios || []), idFornecedor];
                                  setPerguntaEmEdicao({ ...perguntaEmEdicao, destinatarios: newDest });
                                }}
                                style={{
                                  width: '100%', padding: '10px 12px', textAlign: 'left', fontSize: '0.86rem',
                                  backgroundColor: isSelected ? '#f0fdf4' : '#fff', borderBottom: '1px solid #f1f5f9',
                                  cursor: 'pointer', color: '#1e293b', transition: 'background-color 0.2s', border: 'none'
                                }}
                                onMouseEnter={(e) => (e.currentTarget.style.backgroundColor = isSelected ? '#dcfce7' : '#f8fafc')}
                                onMouseLeave={(e) => (e.currentTarget.style.backgroundColor = isSelected ? '#f0fdf4' : '#fff')}
                              >
                                {isSelected ? '✓ ' : '  '}{nomeFornecedor}
                              </button>
                            );
                          })}
                        </div>
                      </div>
                    )}
                    {perguntaEmEdicao.destinatarios?.length > 0 && (
                      <div className="module-pill-row" style={{ marginTop: '6px' }}>
                        {perguntaEmEdicao.destinatarios.map((idFornecedor: number) => {
                          const fornecedorSelecionado = fornecedoresRows.find((item: any) => Number(item.id_usuario) === Number(idFornecedor));
                          const nomeSelecionado = fornecedorSelecionado?.nome_razao || fornecedorSelecionado?.nome || fornecedorSelecionado?.email || `Fornecedor ${idFornecedor}`;
                          return (
                            <span key={`edit-picked-${idFornecedor}`} className="module-pill" style={{ fontSize: '0.82rem' }}>
                              {nomeSelecionado}
                            </span>
                          );
                        })}
                      </div>
                    )}
                  </div>
                  <div className="module-action-row">
                    <button className="module-button secondary" onClick={() => setPerguntaEmEdicao(null)}>Cancelar edição</button>
                    <button className="module-button primary" onClick={handleSalvarPerguntaEditada} disabled={!String(perguntaEmEdicao.texto || '').trim() || !Array.isArray(perguntaEmEdicao.destinatarios) || !perguntaEmEdicao.destinatarios.length}>Salvar alterações</button>
                  </div>
                </div>
              </div>
            ) : null}

            {activePerguntasGestaoTab === 'adicionar' ? (
            <div className="module-section" style={{ backgroundColor: '#fafafa', borderLeft: '4px solid #cbd5e1' }}>
              <h3 className="module-section-title">➕ Adicionar Pergunta</h3>
              <p style={{ fontSize: '0.85rem', color: '#667085', margin: '4px 0 14px' }}>Preencha os campos abaixo para criar uma nova pergunta do questionário ESG.</p>
              
              <div style={{ display: 'grid', gap: '10px' }}>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '10px' }}>
                  {/* ETAPA 1: Texto da Pergunta */}
                  <div style={{ backgroundColor: '#fff', padding: '12px', borderRadius: '8px', border: '1px solid #e2e8f0' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                      <span style={{ fontSize: '0.92rem', fontWeight: '800', width: '22px', height: '22px', borderRadius: '50%', backgroundColor: '#0f766e', color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>1</span>
                      <label className="module-list-title" style={{ fontSize: '0.86rem', margin: 0 }}>📝 Texto da Pergunta</label>
                    </div>
                    <textarea className="module-textarea" placeholder="Digite aqui o texto completo da pergunta..." value={novaPergunta.texto} onChange={(e) => setNovaPergunta({ ...novaPergunta, texto: e.target.value })} style={{ fontSize: '0.86rem', minHeight: '120px' }} />
                    <div style={{ fontSize: '0.76rem', color: '#94a3b8', marginTop: '6px' }}>Campo obrigatório • Máximo 500 caracteres</div>
                  </div>

                  {/* ETAPA 2: Configurações */}
                  <div style={{ backgroundColor: '#fff', padding: '12px', borderRadius: '8px', border: '1px solid #e2e8f0' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                      <span style={{ fontSize: '0.92rem', fontWeight: '800', width: '22px', height: '22px', borderRadius: '50%', backgroundColor: '#0f766e', color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>2</span>
                      <label className="module-list-title" style={{ fontSize: '0.86rem', margin: 0 }}>⚙️ Configurações da Pergunta</label>
                    </div>
                    <div style={{ display: 'grid', gap: '8px' }}>
                      <div>
                        <label style={{ fontSize: '0.8rem', color: '#64748b', marginBottom: '4px', display: 'block', fontWeight: '600' }}>Pilar ESG</label>
                        <select className="module-select" value={novaPergunta.pilar} onChange={(e) => setNovaPergunta({ ...novaPergunta, pilar: e.target.value })} style={{ fontSize: '0.84rem', padding: '8px' }}>
                          {pilarOptions.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
                        </select>
                      </div>
                      <div>
                        <label style={{ fontSize: '0.8rem', color: '#64748b', marginBottom: '4px', display: 'block', fontWeight: '600' }}>Peso</label>
                        <select className="module-select" value={novaPergunta.peso} onChange={(e) => setNovaPergunta({ ...novaPergunta, peso: e.target.value })} style={{ fontSize: '0.84rem', padding: '8px' }}>
                          {pesoOptions.map((option) => <option key={option} value={option}>{option}</option>)}
                        </select>
                      </div>
                    </div>
                  </div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '10px' }}>
                  {/* ETAPA 3: Opções */}
                  <div style={{ backgroundColor: '#fffbeb', padding: '12px', borderRadius: '8px', border: '1px solid #fcd34d' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                      <span style={{ fontSize: '0.92rem', fontWeight: '800', width: '22px', height: '22px', borderRadius: '50%', backgroundColor: '#d97706', color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>3</span>
                      <label className="module-list-title" style={{ fontSize: '0.86rem', margin: 0 }}>✏️ Opções Adicionais</label>
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <input 
                        type="checkbox" 
                        checked={Boolean(novaPergunta.permite_texto)} 
                        onChange={(e) => setNovaPergunta({ ...novaPergunta, permite_texto: e.target.checked })} 
                        style={{ width: '16px', height: '16px', accentColor: '#0f766e', cursor: 'pointer' }} 
                      />
                      <span style={{ fontSize: '0.82rem', color: '#1f2937' }}>Permitir resposta com texto livre</span>
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: '8px' }}>
                      <input 
                        type="checkbox" 
                        checked={Boolean(novaPergunta.permite_anexo)} 
                        onChange={(e) => setNovaPergunta({ ...novaPergunta, permite_anexo: e.target.checked })} 
                        style={{ width: '16px', height: '16px', accentColor: '#0f766e', cursor: 'pointer' }} 
                      />
                      <span style={{ fontSize: '0.82rem', color: '#1f2937' }}>Permitir anexo de documento</span>
                    </div>
                  </div>

                  {/* ETAPA 4: Destinatários */}
                  <div style={{ backgroundColor: '#fff', padding: '12px', borderRadius: '8px', border: '2px solid #10b981', position: 'relative' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '10px' }}>
                    <span style={{ fontSize: '0.92rem', fontWeight: '800', width: '22px', height: '22px', borderRadius: '50%', backgroundColor: '#10b981', color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>4</span>
                    <label className="module-list-title" style={{ fontSize: '0.86rem', margin: 0 }}>Selecione</label>
                    <span style={{ fontSize: '0.75rem', fontWeight: '700', backgroundColor: '#dcfce7', color: '#065f46', padding: '2px 8px', borderRadius: '999px', marginLeft: 'auto' }}>OBRIGATÓRIO</span>
                  </div>
                  <button
                    type="button"
                    onClick={() => setDropdownNovaAberto(!dropdownNovaAberto)}
                    className="module-button secondary"
                    style={{ textAlign: 'left', display: 'flex', justifyContent: 'space-between', alignItems: 'center', width: '100%', marginBottom: '8px', fontSize: '0.82rem', padding: '8px 10px' }}
                  >
                    <span style={{ fontSize: '0.82rem' }}>
                      {novaPergunta.destinatarios?.length ? `✅ ${novaPergunta.destinatarios.length} fornecedor(es) selecionado(s)` : '🔽 Selecione fornecedor(es)'}
                    </span>
                    <span style={{ fontSize: '0.8rem' }}>{dropdownNovaAberto ? '▼' : '▶'}</span>
                  </button>
                  {dropdownNovaAberto && (
                    <div style={{ position: 'absolute', backgroundColor: '#fff', border: '1px solid #e2e8f0', borderRadius: '6px', boxShadow: '0 4px 12px rgba(0,0,0,0.1)', zIndex: 10, marginTop: '0px', width: '100%', maxWidth: '520px', left: 0 }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '8px 10px', borderBottom: '1px solid #e2e8f0', backgroundColor: '#f8fafc' }}>
                        <span style={{ fontSize: '0.78rem', color: '#475569', fontWeight: '700' }}>Fornecedores</span>
                        <button
                          type="button"
                          onClick={() => setNovaPergunta({ ...novaPergunta, destinatarios: [] })}
                          style={{ border: 'none', background: 'transparent', color: '#b91c1c', cursor: 'pointer', fontSize: '0.76rem', fontWeight: '700' }}
                        >
                          Limpar seleção
                        </button>
                      </div>
                      <div style={{ maxHeight: '136px', overflowY: 'auto' }}>
                        <button
                          type="button"
                          onClick={() => {
                            const todosIds = fornecedoresRows.map((f: any) => Number(f.id_usuario));
                            setNovaPergunta({ ...novaPergunta, destinatarios: todosIds });
                          }}
                          style={{ width: '100%', padding: '10px 12px', textAlign: 'left', fontSize: '0.88rem', fontWeight: '600', backgroundColor: '#f0fdf4', borderBottom: '1px solid #e2e8f0', cursor: 'pointer', color: '#15803d', transition: 'background-color 0.2s' }}
                          onMouseEnter={(e) => (e.currentTarget.style.backgroundColor = '#dcfce7')}
                          onMouseLeave={(e) => (e.currentTarget.style.backgroundColor = '#f0fdf4')}
                        >
                          ✓ Enviar para todos {fornecedoresRows.length > 0 && `(${fornecedoresRows.length})`}
                        </button>
                        {fornecedoresRows.map((fornecedor: any) => {
                          const idFornecedor = Number(fornecedor.id_usuario);
                          const nomeFornecedor = fornecedor.nome_razao || fornecedor.nome || fornecedor.email || `Fornecedor ${idFornecedor}`;
                          const isSelected = novaPergunta.destinatarios?.includes(idFornecedor);
                          return (
                            <button
                              key={`new-forn-${idFornecedor}`}
                              type="button"
                              onClick={() => {
                                const newDest = isSelected 
                                  ? novaPergunta.destinatarios.filter((id) => id !== idFornecedor)
                                  : [...novaPergunta.destinatarios, idFornecedor];
                                setNovaPergunta({ ...novaPergunta, destinatarios: newDest });
                              }}
                              style={{
                                width: '100%', padding: '10px 12px', textAlign: 'left', fontSize: '0.86rem',
                                backgroundColor: isSelected ? '#f0fdf4' : '#fff', borderBottom: '1px solid #f1f5f9',
                                cursor: 'pointer', color: '#1e293b', transition: 'background-color 0.2s', border: 'none'
                              }}
                              onMouseEnter={(e) => (e.currentTarget.style.backgroundColor = isSelected ? '#dcfce7' : '#f8fafc')}
                              onMouseLeave={(e) => (e.currentTarget.style.backgroundColor = isSelected ? '#f0fdf4' : '#fff')}
                            >
                              {isSelected ? '✓ ' : '  '}{nomeFornecedor}
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  )}
                  {novaPergunta.destinatarios?.length > 0 && (
                    <div style={{ marginTop: '8px', paddingTop: '8px', borderTop: '1px solid #e2e8f0' }}>
                      <div style={{ fontSize: '0.78rem', color: '#64748b', marginBottom: '6px', fontWeight: '600' }}>Selecionados:</div>
                      <div className="module-pill-row" style={{ gap: '6px' }}>
                        {novaPergunta.destinatarios.map((idFornecedor) => {
                          const fornecedorSelecionado = fornecedoresRows.find((item: any) => Number(item.id_usuario) === Number(idFornecedor));
                          const nomeSelecionado = fornecedorSelecionado?.nome_razao || fornecedorSelecionado?.nome || fornecedorSelecionado?.email || `Fornecedor ${idFornecedor}`;
                          return (
                            <span key={`new-picked-${idFornecedor}`} className="module-pill" style={{ fontSize: '0.82rem', display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
                              <span>{nomeSelecionado}</span>
                              <button
                                type="button"
                                onClick={() => setNovaPergunta({ ...novaPergunta, destinatarios: novaPergunta.destinatarios.filter((id) => id !== Number(idFornecedor)) })}
                                style={{ border: 'none', background: 'transparent', color: '#b91c1c', cursor: 'pointer', fontSize: '0.78rem', padding: 0, lineHeight: 1 }}
                                aria-label={`Remover ${nomeSelecionado}`}
                              >
                                ✕
                              </button>
                            </span>
                          );
                        })}
                      </div>
                    </div>
                  )}
                  </div>
                </div>

                {/* BOTÃO DE ENVIO */}
                <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '2px', paddingTop: '10px', borderTop: '1px solid #e2e8f0' }}>
                  <button 
                    className="module-button primary" 
                    onClick={handleCreatePergunta} 
                    style={{ 
                      minWidth: '210px',
                      maxWidth: '100%',
                      padding: '9px 14px', 
                      fontSize: '0.84rem',
                      fontWeight: '800',
                      borderRadius: '10px',
                      boxShadow: '0 8px 14px rgba(232,31,62,0.18)'
                    }}
                  >
                    ✅ Publicar Pergunta
                  </button>
                </div>
              </div>
            </div>
            ) : null}

            {activePerguntasGestaoTab === 'listar' ? (['E', 'S', 'G'] as const).map((sigla) => {
              const perguntasGrupo = agruparPerguntasPorPilar(perguntasRows)[sigla];
              const labels: Record<'E' | 'S' | 'G', string> = {
                E: 'E (Ambiental)',
                S: 'S (Social)',
                G: 'G (Governança)',
              };
              
              // Cores temáticas para cada pilar
              const coresPilar: Record<'E' | 'S' | 'G', { bg: string; border: string; icon: string }> = {
                E: { bg: '#e0f2fe', border: '#0369a1', icon: '🌍' },
                S: { bg: '#fce7f3', border: '#be185d', icon: '👥' },
                G: { bg: '#f3e8ff', border: '#7e22ce', icon: '⚖️' },
              };
              
              const tema = coresPilar[sigla];

              return (
                <div key={sigla} className="module-section" style={{ backgroundColor: tema.bg, borderLeft: `4px solid ${tema.border}`, borderRadius: '6px' }}>
                  <h3 className="module-section-title" style={{ color: tema.border }}>{tema.icon} {labels[sigla]}</h3>
                  <div className="module-list" style={{ marginTop: '10px' }}>
                    {perguntasGrupo.length ? perguntasGrupo.map((pergunta: any) => (
                      <div key={pergunta.id_pergunta} className="module-list-item" style={{ alignItems: 'flex-start', backgroundColor: '#fff', borderRadius: '6px', border: `1px solid ${tema.border}33`, gap: '12px' }}>
                        <div style={{ display: 'grid', gap: '6px', flex: 1 }}>
                          <div className="module-list-title" style={{ fontSize: '0.92rem' }}>{pergunta.id_pergunta}. {pergunta.texto}</div>
                          <div className="module-list-meta" style={{ fontSize: '0.82rem' }}>{formatarPilar(pergunta.pilar)} • {pergunta.peso} • {Number(pergunta.fornecedores_enviados || 0)} fornecedor(es)</div>
                          <div className="module-pill-row">
                            <span className={`module-pill ${pergunta.permite_texto ? 'tag-green' : 'tag-red'}`}>{pergunta.permite_texto ? 'Texto liberado' : 'Sem texto'}</span>
                            <span className={`module-pill ${pergunta.permite_anexo ? 'tag-green' : 'tag-red'}`}>{pergunta.permite_anexo ? 'Anexo liberado' : 'Sem anexo'}</span>
                            <span className="module-pill">Criada em {String(pergunta.data_criacao || '-')}</span>
                          </div>
                        </div>
                        <div style={{ display: 'flex', gap: '6px', flexShrink: 0 }}>
                          <button className="module-button secondary" onClick={() => handleAbrirEdicaoPergunta(pergunta)} style={{ fontSize: '0.82rem', padding: '6px 10px' }}>✏️ Editar</button>
                          <button className="module-button secondary" style={{ fontSize: '0.82rem', padding: '6px 10px', backgroundColor: '#fee2e2', color: '#991b1b', border: '1px solid #fca5a5' }} onClick={() => { if(window.confirm('Tem certeza que deseja deletar esta pergunta?')) { handleApagarPergunta(pergunta.id_pergunta); } }}>🗑️ Apagar</button>
                        </div>
                      </div>
                    )) : <div style={{ backgroundColor: '#fff', borderRadius: '6px', border: `1px dashed ${tema.border}66`, padding: '12px', textAlign: 'center' }}><div className="module-list-meta">📭 Nenhuma pergunta cadastrada neste pilar.</div></div>}
                  </div>
                </div>
              );
            }) : null}
          </div>
        );

      case 'usuario-management':
        return (
          <div>
            <h3 className="module-section-title">Gestão de Usuários (RBAC)</h3>

            {/* ===== SEÇÃO DE CRIAÇÃO ===== */}
            <div className="module-section">
              <div className="module-tab-row" style={{ marginBottom: '12px' }}>
                <button type="button" className={`module-tab-button ${abaGestaoUsuarios === 'colaborador' ? 'is-active' : ''}`} onClick={() => setAbaGestaoUsuarios('colaborador')}>👔 Colaborador</button>
                <button type="button" className={`module-tab-button ${abaGestaoUsuarios === 'fornecedor' ? 'is-active' : ''}`} onClick={() => setAbaGestaoUsuarios('fornecedor')}>🤝 Fornecedor</button>
              </div>

              {abaGestaoUsuarios === 'colaborador' ? (
                <div style={{ padding: '12px 0' }}>
                  <div style={{ fontSize: '0.85rem', fontWeight: '600', marginBottom: '8px', color: '#475569' }}>ℹ️ Dados do colaborador</div>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(190px, 1fr))', gap: '8px', marginBottom: '12px' }}>
                    <input className="module-input" placeholder="Nome completo" value={novoColaborador.nome} onChange={(e) => setNovoColaborador({ ...novoColaborador, nome: e.target.value })} style={{ fontSize: '0.88rem', padding: '8px', gridColumn: 'span 2' }} />
                    <input className="module-input" placeholder="E-mail corporativo" value={novoColaborador.email} onChange={(e) => setNovoColaborador({ ...novoColaborador, email: e.target.value })} style={{ fontSize: '0.88rem', padding: '8px' }} />
                    <input className="module-input" placeholder="CPF (somente numeros)" value={novoColaborador.documento} onChange={(e) => setNovoColaborador({ ...novoColaborador, documento: e.target.value })} style={{ fontSize: '0.88rem', padding: '8px' }} />
                    <select className="module-select" value={novoColaborador.papel} onChange={(e) => setNovoColaborador({ ...novoColaborador, papel: e.target.value })} style={{ fontSize: '0.88rem', padding: '8px' }}>
                      {papeisColaborador.map((papel) => <option key={papel} value={papel}>{papel}</option>)}
                    </select>
                  </div>
                  <div style={{ borderTop: '1px solid #e2e8f0', paddingTop: '10px', marginBottom: '10px' }}></div>
                  <div className="module-list-meta" style={{ fontSize: '0.8rem', marginBottom: '10px' }}>⚠️ A senha temporária é gerada automaticamente e enviada por e-mail.</div>
                  <label style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', marginBottom: '10px' }}>
                    <input
                      type="checkbox"
                      checked={novoColaborador.aceitar_termos}
                      onChange={(e) => setNovoColaborador({ ...novoColaborador, aceitar_termos: e.target.checked })}
                      style={{ width: '13px', height: '13px', margin: 0 }}
                    />
                    <span className="module-list-meta" style={{ fontSize: '0.76rem', lineHeight: 1.2 }}>Declaro que as informações fornecidas são verdadeiras.</span>
                  </label>
                  <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
                    <button
                      className="module-button primary"
                      onClick={handleCreateColaborador}
                      style={{
                        minWidth: '210px',
                        padding: '9px 14px',
                        fontSize: '0.84rem',
                        fontWeight: '800',
                        borderRadius: '10px',
                        backgroundColor: '#0f766e',
                        borderColor: '#0f766e',
                        color: '#ffffff',
                        boxShadow: '0 8px 16px rgba(15, 118, 110, 0.2)',
                      }}
                    >
                      Criar colaborador
                    </button>
                  </div>
                </div>
              ) : (
                <div style={{ padding: '12px 0' }}>
                  <div style={{ fontSize: '0.85rem', fontWeight: '600', marginBottom: '8px', color: '#475569' }}>🏢 Informações da Empresa</div>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(190px, 1fr))', gap: '8px', marginBottom: '12px' }}>
                    <input className="module-input" placeholder="Razão social e nome fantasia" value={novoFornecedor.nome_empresa} onChange={(e) => setNovoFornecedor({ ...novoFornecedor, nome_empresa: e.target.value })} style={{ fontSize: '0.88rem', padding: '8px', gridColumn: 'span 2' }} />
                    <input className="module-input" placeholder="CNPJ (somente números)" value={novoFornecedor.cnpj} onChange={(e) => setNovoFornecedor({ ...novoFornecedor, cnpj: e.target.value })} style={{ fontSize: '0.88rem', padding: '8px' }} />
                    <select className="module-select" value={novoFornecedor.setor} onChange={(e) => setNovoFornecedor({ ...novoFornecedor, setor: e.target.value })} style={{ fontSize: '0.88rem', padding: '8px' }}>
                      <option value="">Selecione o setor</option>
                      {setoresFornecedor.map((setor) => <option key={setor} value={setor}>{setor}</option>)}
                    </select>
                    <select className="module-select" value={novoFornecedor.num_colaboradores} onChange={(e) => setNovoFornecedor({ ...novoFornecedor, num_colaboradores: e.target.value })} style={{ fontSize: '0.88rem', padding: '8px' }}>
                      <option value="">Selecione o porte</option>
                      {portesFornecedor.map((porte) => <option key={porte} value={porte}>{porte}</option>)}
                    </select>
                    <select className="module-select" value={novoFornecedor.faturamento_anual} onChange={(e) => setNovoFornecedor({ ...novoFornecedor, faturamento_anual: e.target.value })} style={{ fontSize: '0.88rem', padding: '8px' }}>
                      <option value="">Selecione o faturamento</option>
                      {faturamentosFornecedor.map((item) => <option key={item} value={item}>{item}</option>)}
                    </select>
                  </div>

                  <div style={{ borderTop: '1px solid #e2e8f0', paddingTop: '10px', marginBottom: '10px' }}></div>

                  <div style={{ fontSize: '0.85rem', fontWeight: '600', marginBottom: '8px', color: '#475569' }}>👤 Dados do Contato</div>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(190px, 1fr))', gap: '8px', marginBottom: '12px' }}>
                    <input className="module-input" placeholder="Nome completo do contato" value={novoFornecedor.nome_contato} onChange={(e) => setNovoFornecedor({ ...novoFornecedor, nome_contato: e.target.value })} style={{ fontSize: '0.88rem', padding: '8px' }} />
                    <input className="module-input" placeholder="Cargo do contato" value={novoFornecedor.cargo} onChange={(e) => setNovoFornecedor({ ...novoFornecedor, cargo: e.target.value })} style={{ fontSize: '0.88rem', padding: '8px' }} />
                    <input className="module-input" placeholder="E-mail corporativo" value={novoFornecedor.email} onChange={(e) => setNovoFornecedor({ ...novoFornecedor, email: e.target.value })} style={{ fontSize: '0.88rem', padding: '8px' }} />
                  </div>

                  <div style={{ borderTop: '1px solid #e2e8f0', paddingTop: '10px', marginBottom: '10px' }}></div>

                  <label style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', marginBottom: '10px' }}>
                    <input
                      type="checkbox"
                      checked={novoFornecedor.aceitar_termos}
                      onChange={(e) => setNovoFornecedor({ ...novoFornecedor, aceitar_termos: e.target.checked })}
                      style={{ width: '13px', height: '13px', margin: 0 }}
                    />
                    <span className="module-list-meta" style={{ fontSize: '0.76rem', lineHeight: 1.2 }}>Declaro que as informações fornecidas são verdadeiras.</span>
                  </label>
                  <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
                    <button
                      className="module-button primary"
                      onClick={handleCreateFornecedor}
                      style={{
                        minWidth: '210px',
                        padding: '9px 14px',
                        fontSize: '0.84rem',
                        fontWeight: '800',
                        borderRadius: '10px',
                        backgroundColor: '#15803d',
                        borderColor: '#15803d',
                        color: '#ffffff',
                        boxShadow: '0 8px 16px rgba(21, 128, 61, 0.2)',
                      }}
                    >
                      Criar fornecedor
                    </button>
                  </div>
                </div>
              )}

            </div>
          </div>
        );

      case 'plano-acao':
        {
        const planosColaboradorAbertosCount = plansRows.filter((plano: any) => {
          const status = normalizarStatusPlano(plano?.status);
          return status !== 'respondido' && status !== 'finalizado' && status !== 'nao_respondido' && status !== 'deletado';
        }).length;
        const planosColaboradorRespondidosCount = plansRows.filter((plano: any) => normalizarStatusPlano(plano?.status) === 'respondido').length;
        const planosColaboradorNaoRespondidosCount = plansRows.filter((plano: any) => normalizarStatusPlano(plano?.status) === 'nao_respondido').length;
        const planosColaboradorFinalizadosCount = plansRows.filter((plano: any) => normalizarStatusPlano(plano?.status) === 'finalizado').length;

        return (
          <div>
            <h3 className="module-section-title">Plano de Ação - Fornecedores</h3>
            <p className="module-section-subtitle">Crie e acompanhe planos de ação com recomendações de melhorias para os fornecedores.</p>
            <div className="module-section" style={{ marginTop: '12px' }}>
              <div style={{ fontSize: '0.85rem', fontWeight: '600', marginBottom: '8px', color: '#475569' }}>📌 Novo plano</div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(190px, 1fr))', gap: '8px', marginBottom: '10px' }}>
                <input className="module-input" placeholder="Email fornecedor" value={novoPlano.fornecedor_email} onChange={(e) => setNovoPlano({ ...novoPlano, fornecedor_email: e.target.value })} style={{ fontSize: '0.88rem', padding: '8px', gridColumn: 'span 2' }} />
                <select className="module-select" value={novoPlano.pilar_esg} onChange={(e) => setNovoPlano({ ...novoPlano, pilar_esg: e.target.value })} style={{ fontSize: '0.88rem', padding: '8px' }}>
                  {pilaresPlanoOptions.map((item) => (
                    <option key={item.value} value={item.value}>{item.label}</option>
                  ))}
                </select>
                <select className="module-select" value={novoPlano.prioridade} onChange={(e) => setNovoPlano({ ...novoPlano, prioridade: e.target.value })} style={{ fontSize: '0.88rem', padding: '8px' }}>
                  {prioridadePlanoOptions.map((item) => (
                    <option key={item} value={item}>{item}</option>
                  ))}
                </select>
                <div style={{ display: 'grid', gap: '4px' }}>
                  <label style={{ fontSize: '0.74rem', color: '#64748b', fontWeight: 700 }}>
                    Prazo máximo para resposta do fornecedor
                  </label>
                  <input className="module-input" type="date" value={novoPlano.data_prazo} onChange={(e) => setNovoPlano({ ...novoPlano, data_prazo: e.target.value })} style={{ fontSize: '0.88rem', padding: '8px' }} />
                </div>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '8px', marginBottom: '12px' }}>
                <textarea className="module-textarea" placeholder="Descricao do plano" value={novoPlano.descricao} onChange={(e) => setNovoPlano({ ...novoPlano, descricao: e.target.value })} style={{ minHeight: '92px', fontSize: '0.88rem', padding: '8px' }} />
                <textarea className="module-textarea" placeholder="Acoes recomendadas" value={novoPlano.acoes_recomendadas} onChange={(e) => setNovoPlano({ ...novoPlano, acoes_recomendadas: e.target.value })} style={{ minHeight: '92px', fontSize: '0.88rem', padding: '8px' }} />
              </div>
              <button className="module-button primary" onClick={handleCreatePlano} style={{ backgroundColor: '#15803d', borderColor: '#15803d', boxShadow: '0 8px 18px rgba(21, 128, 61, 0.25)' }}>Enviar plano de ação</button>

              <div
                style={{
                  marginTop: '10px',
                  padding: '10px 12px',
                  borderRadius: '10px',
                  border: '1px solid #bfdbfe',
                  background: 'linear-gradient(180deg, #eff6ff 0%, #f8fbff 100%)',
                }}
              >
                <div style={{ fontSize: '0.82rem', fontWeight: 800, color: '#1e3a8a', marginBottom: '4px' }}>🗂️ Histórico de Planos de Ação</div>
                <div className="module-list-meta" style={{ fontSize: '0.78rem', color: '#334155', lineHeight: 1.5 }}>
                  Todos os planos enviados ficam registrados abaixo, organizados em abas por status e com protocolo para rastreabilidade.
                </div>
              </div>
            </div>

            <div className="module-section">
              <div
                style={{
                  display: 'flex',
                  gap: '8px',
                  marginBottom: '10px',
                  padding: '8px',
                  borderRadius: '12px',
                  border: '1px solid #e2e8f0',
                  backgroundColor: '#f8fafc',
                  flexWrap: 'wrap',
                }}
              >
                <button
                  type="button"
                  className={`module-tab-button ${activePlanoColaboradorTab === 'carteira' ? 'is-active' : ''}`}
                  onClick={() => setActivePlanoColaboradorTab('carteira')}
                  style={{ minWidth: '220px', justifyContent: 'center' }}
                >
                  📋 Planos de Ação ({planosColaboradorAbertosCount})
                </button>
                <button
                  type="button"
                  className={`module-tab-button ${activePlanoColaboradorTab === 'respondidos' ? 'is-active' : ''}`}
                  onClick={() => setActivePlanoColaboradorTab('respondidos')}
                  style={{ minWidth: '250px', justifyContent: 'center' }}
                >
                  🧾 Planos de Ação Respondidos ({planosColaboradorRespondidosCount})
                </button>
                <button
                  type="button"
                  className={`module-tab-button ${activePlanoColaboradorTab === 'nao_respondidos' ? 'is-active' : ''}`}
                  onClick={() => setActivePlanoColaboradorTab('nao_respondidos')}
                  style={{ minWidth: '250px', justifyContent: 'center' }}
                >
                  ⚠️ Não respondidos ({planosColaboradorNaoRespondidosCount})
                </button>
                <button
                  type="button"
                  className={`module-tab-button ${activePlanoColaboradorTab === 'finalizados' ? 'is-active' : ''}`}
                  onClick={() => setActivePlanoColaboradorTab('finalizados')}
                  style={{ minWidth: '250px', justifyContent: 'center' }}
                >
                  ✅ Planos de Ação Finalizados ({planosColaboradorFinalizadosCount})
                </button>
              </div>

              <h3 className="module-section-title">{activePlanoColaboradorTab === 'carteira' ? 'Planos de Ação' : activePlanoColaboradorTab === 'respondidos' ? 'Planos de Ação Respondidos' : activePlanoColaboradorTab === 'nao_respondidos' ? 'Planos Não respondidos' : 'Planos de Ação Finalizados'}</h3>
              <div className="module-list" style={{ marginTop: '10px' }}>
                {plansRows
                  .filter((plano: any) => {
                    const status = normalizarStatusPlano(plano?.status);
                    if (activePlanoColaboradorTab === 'finalizados') return status === 'finalizado';
                    if (activePlanoColaboradorTab === 'nao_respondidos') return status === 'nao_respondido';
                    if (activePlanoColaboradorTab === 'respondidos') return status === 'respondido';
                    return status !== 'respondido' && status !== 'finalizado' && status !== 'nao_respondido' && status !== 'deletado';
                  })
                  .slice(0, 20)
                  .map((plano: any, index: number) => (
                  (() => {
                    const idPlano = Number(plano.id_plano || plano.id || 0);
                    const statusAtual = normalizarStatusPlano(plano.status || 'ativo');
                    const statusUi = statusPlanoOptions.includes(statusAtual as typeof statusPlanoOptions[number]) ? statusAtual : 'inativo';
                    const isSlaVencido = statusAtual === 'nao_respondido';
                    const horarioStatusAlterado = formatarHoraCurta(plano.atualizado_em || plano.data_atualizacao || plano.data_resposta_fornecedor);
                    return (
                  <div
                    key={plano.id_plano || plano.id || index}
                    className="module-list-item"
                    style={isSlaVencido
                      ? {
                        border: '1px solid #fecaca',
                        background: 'linear-gradient(180deg, #fff7f7 0%, #fff1f2 100%)',
                        boxShadow: 'inset 0 0 0 1px rgba(239, 68, 68, 0.08)',
                      }
                      : undefined}
                  >
                    <div style={{ flex: 1 }}>
                      <div className="module-list-title">{plano.descricao || plano.titulo || `Plano ${index + 1}`}</div>
                      <div className="module-list-meta">{plano.fornecedor_email || plano.fornecedor || '--'} • {plano.prazo || plano.data_prazo || '--'} • {String(plano.pilar_esg || '').toUpperCase() === 'E' ? 'Ambiental (E)' : String(plano.pilar_esg || '').toUpperCase() === 'S' ? 'Social (S)' : 'Governança (G)'}</div>
                      <div className="module-list-meta">Protocolo: {plano.protocolo || '--'}</div>
                      <div className="module-list-meta" style={{ color: isSlaVencido ? '#991b1b' : '#475569', fontWeight: 600 }}>
                        🕒 Status alterado por colaborador às {horarioStatusAlterado}
                      </div>
                      {isSlaVencido && (
                        <div style={{ marginTop: '6px' }}>
                          <span
                            style={{
                              display: 'inline-flex',
                              alignItems: 'center',
                              gap: '6px',
                              padding: '4px 8px',
                              borderRadius: '999px',
                              border: '1px solid #fca5a5',
                              backgroundColor: '#fee2e2',
                              color: '#991b1b',
                              fontSize: '0.74rem',
                              fontWeight: 800,
                            }}
                          >
                            ⛔ SLA vencido
                          </span>
                        </div>
                      )}
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span className="module-pill">{plano.prioridade || '🟡 Média'}</span>
                      {statusAtual === 'finalizado' ? (
                        <span
                          style={{
                            display: 'inline-flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            minWidth: '140px',
                            padding: '7px 10px',
                            borderRadius: '10px',
                            backgroundColor: '#dcfce7',
                            border: '1px solid #86efac',
                            color: '#166534',
                            fontSize: '0.78rem',
                            fontWeight: 800,
                            letterSpacing: '0.02em',
                            textTransform: 'uppercase',
                          }}
                        >
                          Finalizado
                        </span>
                      ) : (
                        <select
                          className="module-select"
                          value={statusUi}
                          onChange={(e) => handleAtualizarStatusPlano(idPlano, e.target.value as 'ativo' | 'respondido' | 'inativo' | 'nao_respondido' | 'finalizado')}
                          disabled={planoAtualizandoId === idPlano}
                          style={{ minWidth: '140px', fontSize: '0.8rem', padding: '6px 8px' }}
                        >
                          {statusPlanoOptions.map((item) => (
                            <option key={item} value={item}>{item === 'nao_respondido' ? 'nao respondido' : item}</option>
                          ))}
                        </select>
                      )}
                    </div>
                  </div>
                    );
                  })()
                ))}
              </div>
            </div>
          </div>
        );
      }

      case 'fornecedor-plano-acao': {
        const planosRecebidosCount = plansRows.filter((plano: any) => {
          const status = normalizarStatusPlano(plano?.status);
          return status !== 'respondido' && status !== 'finalizado' && status !== 'deletado';
        }).length;
        const planosRespondidosCount = plansRows.filter((plano: any) => normalizarStatusPlano(plano?.status) === 'respondido').length;
        const planosNaoRespondidosCount = plansRows.filter((plano: any) => normalizarStatusPlano(plano?.status) === 'nao_respondido').length;
        const planosFinalizadosCount = plansRows.filter((plano: any) => normalizarStatusPlano(plano?.status) === 'finalizado').length;
        const idPlanoSelecionado = Number(planoFornecedorSelecionado?.id_plano || planoFornecedorSelecionado?.id || 0);
        const statusPlanoSelecionado = normalizarStatusPlano(planoFornecedorSelecionado?.status);
        const podeResponderPlanoSelecionado = Boolean(idPlanoSelecionado) && statusPlanoSelecionado !== 'respondido' && statusPlanoSelecionado !== 'inativo' && statusPlanoSelecionado !== 'finalizado' && statusPlanoSelecionado !== 'nao_respondido';
        const respostaPlanoSelecionado = idPlanoSelecionado
          ? (respostaPlanosFornecedor[idPlanoSelecionado] ?? String(planoFornecedorSelecionado?.resposta_fornecedor || ''))
          : '';

        return (
          <div>
            <h3 className="module-section-title">Planos de Ação Recebidos</h3>
            <p className="module-section-subtitle">Acompanhe planos enviados pelo colaborador, responda com evidências e mantenha rastreabilidade por protocolo.</p>

            <div className="module-section" style={{ marginTop: '12px' }}>
              <div style={{ fontSize: '0.85rem', fontWeight: 700, marginBottom: '8px', color: '#334155' }}>✅ Como usar esta área</div>
              <div className="module-list-meta" style={{ lineHeight: 1.6 }}>
                1. Priorize planos com status <strong>ativo</strong>.<br />
                2. Registre sua devolutiva com contexto e evidências.<br />
                3. Use o protocolo para auditoria e comunicação com o colaborador.
              </div>
            </div>

            <div className="module-section">
              <div style={{ display: 'flex', gap: '8px', marginBottom: '10px' }}>
                <button
                  type="button"
                  className={`module-tab-button ${activeFornecedorPlanoTab === 'recebidos' ? 'is-active' : ''}`}
                  onClick={() => setActiveFornecedorPlanoTab('recebidos')}
                >
                  📥 Planos de Ação Recebidos ({planosRecebidosCount})
                </button>
                <button
                  type="button"
                  className={`module-tab-button ${activeFornecedorPlanoTab === 'respondidos' ? 'is-active' : ''}`}
                  onClick={() => setActiveFornecedorPlanoTab('respondidos')}
                >
                  🧾 Planos de Ação Respondidos ({planosRespondidosCount})
                </button>
                <button
                  type="button"
                  className={`module-tab-button ${activeFornecedorPlanoTab === 'nao_respondidos' ? 'is-active' : ''}`}
                  onClick={() => setActiveFornecedorPlanoTab('nao_respondidos')}
                >
                  ⚠️ Não respondidos ({planosNaoRespondidosCount})
                </button>
                <button
                  type="button"
                  className={`module-tab-button ${activeFornecedorPlanoTab === 'finalizados' ? 'is-active' : ''}`}
                  onClick={() => setActiveFornecedorPlanoTab('finalizados')}
                >
                  ✅ Planos de Ação Finalizados ({planosFinalizadosCount})
                </button>
              </div>

              {activeFornecedorPlanoTab === 'recebidos' ? (
                <div>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr auto', gap: '8px', marginBottom: '10px' }}>
                    <input
                      className="module-input"
                      placeholder="Filtrar recebidos por protocolo"
                      value={filtroProtocoloPlanoRecebidos}
                      onChange={(e) => setFiltroProtocoloPlanoRecebidos(e.target.value)}
                      style={{ fontSize: '0.84rem', padding: '8px' }}
                    />
                    <button className="module-button secondary" onClick={() => setFiltroProtocoloPlanoRecebidos('')}>Limpar</button>
                  </div>

                  <div style={{ overflowX: 'auto' }}>
                    <table style={{ width: '100%', borderCollapse: 'separate', borderSpacing: 0, minWidth: '700px', border: '1px solid #e2e8f0', borderRadius: '10px', overflow: 'hidden' }}>
                      <thead>
                        <tr style={{ background: '#f8fafc' }}>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Protocolo</th>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Descrição</th>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Prazo</th>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Prioridade</th>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Status</th>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Detalhes</th>
                        </tr>
                      </thead>
                      <tbody>
                        {plansRows
                          .filter((plano: any) => {
                            const status = normalizarStatusPlano(plano?.status);
                            const protocolo = String(plano?.protocolo || '').toLowerCase();
                            const filtro = filtroProtocoloPlanoRecebidos.trim().toLowerCase();
                            return status !== 'respondido' && status !== 'finalizado' && status !== 'nao_respondido' && status !== 'deletado' && (filtro ? protocolo.includes(filtro) : true);
                          })
                          .map((plano: any, index: number) => {
                            const idPlano = Number(plano.id_plano || plano.id || 0);
                            const status = String(plano.status || 'ativo').toLowerCase();
                            return (
                              <tr
                                key={idPlano || index}
                                onClick={() => abrirDetalhesPlanoFornecedor(plano)}
                                style={{ borderTop: '1px solid #e2e8f0', cursor: 'pointer', transition: 'background-color 0.2s ease' }}
                                onMouseEnter={(e) => { (e.currentTarget as HTMLTableRowElement).style.backgroundColor = '#f8fafc'; }}
                                onMouseLeave={(e) => { (e.currentTarget as HTMLTableRowElement).style.backgroundColor = 'transparent'; }}
                              >
                                <td style={{ padding: '10px', fontSize: '0.8rem', fontWeight: 700 }}>{plano.protocolo || '--'}</td>
                                <td style={{ padding: '10px', fontSize: '0.8rem' }}>{plano.descricao || '--'}</td>
                                <td style={{ padding: '10px', fontSize: '0.8rem' }}>{plano.data_prazo || '--'}</td>
                                <td style={{ padding: '10px', fontSize: '0.8rem' }}>{plano.prioridade || '--'}</td>
                                <td style={{ padding: '10px', fontSize: '0.8rem', textTransform: 'capitalize' }}>{status}</td>
                                <td style={{ padding: '10px' }}>
                                  <button
                                    className="module-button secondary"
                                    onClick={(e) => { e.stopPropagation(); abrirDetalhesPlanoFornecedor(plano); }}
                                    style={{ fontSize: '0.75rem', padding: '6px 10px' }}
                                  >
                                    Ver detalhes
                                  </button>
                                </td>
                              </tr>
                            );
                          })}
                      </tbody>
                    </table>
                  </div>
                </div>
              ) : activeFornecedorPlanoTab === 'respondidos' ? (
                <div>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr auto', gap: '8px', marginBottom: '10px' }}>
                    <input
                      className="module-input"
                      placeholder="Filtrar respondidos por protocolo"
                      value={filtroProtocoloPlanoRespondidos}
                      onChange={(e) => setFiltroProtocoloPlanoRespondidos(e.target.value)}
                      style={{ fontSize: '0.84rem', padding: '8px' }}
                    />
                    <button className="module-button secondary" onClick={() => setFiltroProtocoloPlanoRespondidos('')}>Limpar</button>
                  </div>

                  <div style={{ overflowX: 'auto' }}>
                    <table style={{ width: '100%', borderCollapse: 'separate', borderSpacing: 0, minWidth: '860px', border: '1px solid #e2e8f0', borderRadius: '10px', overflow: 'hidden' }}>
                      <thead>
                        <tr style={{ background: '#f8fafc' }}>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Protocolo</th>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Descrição</th>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Respondido em</th>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Status</th>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Resposta enviada</th>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Detalhes</th>
                        </tr>
                      </thead>
                      <tbody>
                        {plansRows
                          .filter((plano: any) => {
                            const status = normalizarStatusPlano(plano?.status);
                            const protocolo = String(plano?.protocolo || '').toLowerCase();
                            const filtro = filtroProtocoloPlanoRespondidos.trim().toLowerCase();
                            return status === 'respondido' && (filtro ? protocolo.includes(filtro) : true);
                          })
                          .map((plano: any, index: number) => (
                            <tr
                              key={plano.id_plano || plano.id || index}
                              onClick={() => abrirDetalhesPlanoFornecedor(plano)}
                              style={{ borderTop: '1px solid #e2e8f0', cursor: 'pointer', transition: 'background-color 0.2s ease' }}
                              onMouseEnter={(e) => { (e.currentTarget as HTMLTableRowElement).style.backgroundColor = '#f8fafc'; }}
                              onMouseLeave={(e) => { (e.currentTarget as HTMLTableRowElement).style.backgroundColor = 'transparent'; }}
                            >
                              <td style={{ padding: '10px', fontSize: '0.8rem', fontWeight: 700 }}>{plano.protocolo || '--'}</td>
                              <td style={{ padding: '10px', fontSize: '0.8rem' }}>{plano.descricao || '--'}</td>
                              <td style={{ padding: '10px', fontSize: '0.8rem' }}>{formatarDataHora(plano.data_resposta_fornecedor || plano.atualizado_em || plano.data_criacao)}</td>
                              <td style={{ padding: '10px', fontSize: '0.8rem', textTransform: 'capitalize' }}>{plano.status || '--'}</td>
                              <td style={{ padding: '10px', fontSize: '0.8rem', color: '#334155' }}>{String(plano.resposta_fornecedor || '--')}</td>
                              <td style={{ padding: '10px' }}>
                                <button
                                  className="module-button secondary"
                                  onClick={(e) => { e.stopPropagation(); abrirDetalhesPlanoFornecedor(plano); }}
                                  style={{ fontSize: '0.75rem', padding: '6px 10px' }}
                                >
                                  Ver detalhes
                                </button>
                              </td>
                            </tr>
                          ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              ) : activeFornecedorPlanoTab === 'nao_respondidos' ? (
                <div>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr auto', gap: '8px', marginBottom: '10px' }}>
                    <input
                      className="module-input"
                      placeholder="Filtrar não respondidos por protocolo"
                      value={filtroProtocoloPlanoNaoRespondidos}
                      onChange={(e) => setFiltroProtocoloPlanoNaoRespondidos(e.target.value)}
                      style={{ fontSize: '0.84rem', padding: '8px' }}
                    />
                    <button className="module-button secondary" onClick={() => setFiltroProtocoloPlanoNaoRespondidos('')}>Limpar</button>
                  </div>

                  <div style={{ overflowX: 'auto' }}>
                    <table style={{ width: '100%', borderCollapse: 'separate', borderSpacing: 0, minWidth: '860px', border: '1px solid #fecaca', borderRadius: '10px', overflow: 'hidden' }}>
                      <thead>
                        <tr style={{ background: '#fff1f2' }}>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Protocolo</th>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Descrição</th>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Prazo</th>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Status</th>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Observação</th>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Detalhes</th>
                        </tr>
                      </thead>
                      <tbody>
                        {plansRows
                          .filter((plano: any) => {
                            const status = normalizarStatusPlano(plano?.status);
                            const protocolo = String(plano?.protocolo || '').toLowerCase();
                            const filtro = filtroProtocoloPlanoNaoRespondidos.trim().toLowerCase();
                            return status === 'nao_respondido' && (filtro ? protocolo.includes(filtro) : true);
                          })
                          .map((plano: any, index: number) => (
                            <tr
                              key={plano.id_plano || plano.id || index}
                              onClick={() => abrirDetalhesPlanoFornecedor(plano)}
                              style={{ borderTop: '1px solid #fecaca', cursor: 'pointer', transition: 'background-color 0.2s ease', backgroundColor: '#fff7f7' }}
                              onMouseEnter={(e) => { (e.currentTarget as HTMLTableRowElement).style.backgroundColor = '#fff1f2'; }}
                              onMouseLeave={(e) => { (e.currentTarget as HTMLTableRowElement).style.backgroundColor = '#fff7f7'; }}
                            >
                              <td style={{ padding: '10px', fontSize: '0.8rem', fontWeight: 700, borderLeft: '4px solid #dc2626' }}>{plano.protocolo || '--'}</td>
                              <td style={{ padding: '10px', fontSize: '0.8rem' }}>{plano.descricao || '--'}</td>
                              <td style={{ padding: '10px', fontSize: '0.8rem' }}>{plano.data_prazo || '--'}</td>
                              <td style={{ padding: '10px', fontSize: '0.8rem' }}>
                                <span style={{ display: 'inline-flex', alignItems: 'center', padding: '4px 8px', borderRadius: '999px', border: '1px solid #fca5a5', background: '#fee2e2', color: '#b91c1c', fontWeight: 800 }}>
                                  ⛔ SLA vencido
                                </span>
                              </td>
                              <td style={{ padding: '10px', fontSize: '0.8rem', color: '#991b1b', fontWeight: 700 }}>⚠️ Prazo expirado. Resposta bloqueada.</td>
                              <td style={{ padding: '10px' }}>
                                <button
                                  className="module-button secondary"
                                  onClick={(e) => { e.stopPropagation(); abrirDetalhesPlanoFornecedor(plano); }}
                                  style={{ fontSize: '0.75rem', padding: '6px 10px' }}
                                >
                                  Ver detalhes
                                </button>
                              </td>
                            </tr>
                          ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              ) : (
                <div>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr auto', gap: '8px', marginBottom: '10px' }}>
                    <input
                      className="module-input"
                      placeholder="Filtrar finalizados por protocolo"
                      value={filtroProtocoloPlanoFinalizados}
                      onChange={(e) => setFiltroProtocoloPlanoFinalizados(e.target.value)}
                      style={{ fontSize: '0.84rem', padding: '8px' }}
                    />
                    <button className="module-button secondary" onClick={() => setFiltroProtocoloPlanoFinalizados('')}>Limpar</button>
                  </div>

                  <div style={{ overflowX: 'auto' }}>
                    <table style={{ width: '100%', borderCollapse: 'separate', borderSpacing: 0, minWidth: '860px', border: '1px solid #e2e8f0', borderRadius: '10px', overflow: 'hidden' }}>
                      <thead>
                        <tr style={{ background: '#f8fafc' }}>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Protocolo</th>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Descrição</th>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Finalizado em</th>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Status</th>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Resposta enviada</th>
                          <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem' }}>Detalhes</th>
                        </tr>
                      </thead>
                      <tbody>
                        {plansRows
                          .filter((plano: any) => {
                            const status = normalizarStatusPlano(plano?.status);
                            const protocolo = String(plano?.protocolo || '').toLowerCase();
                            const filtro = filtroProtocoloPlanoFinalizados.trim().toLowerCase();
                            return status === 'finalizado' && (filtro ? protocolo.includes(filtro) : true);
                          })
                          .map((plano: any, index: number) => (
                            <tr
                              key={plano.id_plano || plano.id || index}
                              onClick={() => abrirDetalhesPlanoFornecedor(plano)}
                              style={{ borderTop: '1px solid #e2e8f0', cursor: 'pointer', transition: 'background-color 0.2s ease' }}
                              onMouseEnter={(e) => { (e.currentTarget as HTMLTableRowElement).style.backgroundColor = '#f8fafc'; }}
                              onMouseLeave={(e) => { (e.currentTarget as HTMLTableRowElement).style.backgroundColor = 'transparent'; }}
                            >
                              <td style={{ padding: '10px', fontSize: '0.8rem', fontWeight: 700 }}>{plano.protocolo || '--'}</td>
                              <td style={{ padding: '10px', fontSize: '0.8rem' }}>{plano.descricao || '--'}</td>
                              <td style={{ padding: '10px', fontSize: '0.8rem' }}>{formatarDataHora(plano.atualizado_em || plano.data_resposta_fornecedor || plano.data_criacao)}</td>
                              <td style={{ padding: '10px', fontSize: '0.8rem', textTransform: 'capitalize' }}>{plano.status || '--'}</td>
                              <td style={{ padding: '10px', fontSize: '0.8rem', color: '#334155' }}>{String(plano.resposta_fornecedor || '--')}</td>
                              <td style={{ padding: '10px' }}>
                                <button
                                  className="module-button secondary"
                                  onClick={(e) => { e.stopPropagation(); abrirDetalhesPlanoFornecedor(plano); }}
                                  style={{ fontSize: '0.75rem', padding: '6px 10px' }}
                                >
                                  Ver detalhes
                                </button>
                              </td>
                            </tr>
                          ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {detalhesPlanoFornecedorAberto && planoFornecedorSelecionado && (
                <>
                  <div
                    style={{
                      position: 'fixed',
                      top: 0,
                      left: 0,
                      right: 0,
                      bottom: 0,
                      backgroundColor: 'rgba(0,0,0,0.32)',
                      zIndex: 1099,
                    }}
                    onClick={() => {
                      setDetalhesPlanoFornecedorAberto(false);
                      setPlanoFornecedorSelecionado(null);
                    }}
                  />

                  <div
                    style={{
                      position: 'fixed',
                      top: 0,
                      right: 0,
                      bottom: 0,
                      width: '820px',
                      maxWidth: '92vw',
                      backgroundColor: '#ffffff',
                      boxShadow: '-6px 0 22px rgba(15, 23, 42, 0.22)',
                      zIndex: 1100,
                      overflowY: 'auto',
                      animation: 'slideInRight 0.28s ease-out',
                    }}
                  >
                    <div style={{ position: 'sticky', top: 0, zIndex: 2, background: '#fff', padding: '14px 16px', borderBottom: '1px solid #e2e8f0', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <div>
                        <div style={{ fontSize: '1.04rem', fontWeight: 800, color: '#0f172a' }}>📋 Detalhes do Plano de Ação</div>
                        <div style={{ fontSize: '0.78rem', color: '#64748b' }}>Informações enviadas pelo colaborador para implementação.</div>
                      </div>
                      <button
                        onClick={() => {
                          setDetalhesPlanoFornecedorAberto(false);
                          setPlanoFornecedorSelecionado(null);
                        }}
                        style={{ background: 'none', border: 'none', fontSize: '1.4rem', cursor: 'pointer', color: '#334155' }}
                      >
                        ✕
                      </button>
                    </div>

                    <div style={{ padding: '14px 16px', display: 'grid', gap: '10px' }}>
                      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, minmax(0, 1fr))', gap: '8px' }}>
                        <div style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '8px', padding: '9px' }}>
                          <div style={{ fontSize: '0.72rem', color: '#64748b', fontWeight: 700 }}>Protocolo</div>
                          <div style={{ fontSize: '0.82rem', fontWeight: 800, color: '#0f172a' }}>{planoFornecedorSelecionado.protocolo || '--'}</div>
                        </div>
                        <div style={{ background: statusPlanoSelecionado === 'nao_respondido' ? '#fff1f2' : '#f8fafc', border: statusPlanoSelecionado === 'nao_respondido' ? '1px solid #fca5a5' : '1px solid #e2e8f0', borderRadius: '8px', padding: '9px' }}>
                          <div style={{ fontSize: '0.72rem', color: '#64748b', fontWeight: 700 }}>Status</div>
                          <div style={{ fontSize: '0.82rem', fontWeight: 800, color: statusPlanoSelecionado === 'nao_respondido' ? '#b91c1c' : '#0f172a', textTransform: 'capitalize' }}>
                            {statusPlanoSelecionado === 'nao_respondido' ? '⛔ SLA vencido' : (planoFornecedorSelecionado.status || '--')}
                          </div>
                        </div>
                        <div style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '8px', padding: '9px' }}>
                          <div style={{ fontSize: '0.72rem', color: '#64748b', fontWeight: 700 }}>Prazo</div>
                          <div style={{ fontSize: '0.82rem', fontWeight: 800, color: '#0f172a' }}>{planoFornecedorSelecionado.data_prazo || '--'}</div>
                        </div>
                        <div style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '8px', padding: '9px' }}>
                          <div style={{ fontSize: '0.72rem', color: '#64748b', fontWeight: 700 }}>Prioridade</div>
                          <div style={{ fontSize: '0.82rem', fontWeight: 800, color: '#0f172a' }}>{planoFornecedorSelecionado.prioridade || '--'}</div>
                        </div>
                      </div>

                      <div style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '10px', padding: '10px' }}>
                        <div style={{ fontSize: '0.78rem', color: '#64748b', fontWeight: 700, marginBottom: '5px' }}>Pilar ESG</div>
                        <div style={{ fontSize: '0.86rem', color: '#0f172a', fontWeight: 700 }}>{formatarPilar(String(planoFornecedorSelecionado.pilar_esg || 'G'))}</div>
                      </div>

                      <div style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '10px', padding: '10px' }}>
                        <div style={{ fontSize: '0.78rem', color: '#64748b', fontWeight: 700, marginBottom: '5px' }}>Descrição do plano</div>
                        <div style={{ fontSize: '0.85rem', color: '#0f172a', lineHeight: 1.6 }}>{planoFornecedorSelecionado.descricao || '--'}</div>
                      </div>

                      <div style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '10px', padding: '10px' }}>
                        <div style={{ fontSize: '0.78rem', color: '#64748b', fontWeight: 700, marginBottom: '5px' }}>Ações recomendadas pelo colaborador</div>
                        <div style={{ fontSize: '0.85rem', color: '#0f172a', lineHeight: 1.6 }}>{planoFornecedorSelecionado.acoes_recomendadas || '--'}</div>
                      </div>

                      <div style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '10px', padding: '10px' }}>
                        <div style={{ fontSize: '0.78rem', color: '#64748b', fontWeight: 700, marginBottom: '5px' }}>Sua última devolutiva</div>
                        <div style={{ fontSize: '0.85rem', color: '#0f172a', lineHeight: 1.6 }}>{String(planoFornecedorSelecionado.resposta_fornecedor || 'Ainda sem devolutiva registrada.')}</div>
                      </div>

                      <div style={{ background: '#ffffff', border: '1px solid #cbd5e1', borderRadius: '10px', padding: '10px' }}>
                        <div style={{ fontSize: '0.78rem', color: '#334155', fontWeight: 700, marginBottom: '6px' }}>Responder plano de ação</div>
                        {podeResponderPlanoSelecionado ? (
                          <>
                            <textarea
                              className="module-textarea"
                              value={respostaPlanoSelecionado}
                              onChange={(e) => {
                                setRespostaPlanosFornecedor((current) => ({ ...current, [idPlanoSelecionado]: e.target.value }));
                              }}
                              placeholder="Descreva as ações executadas, evidências e próximos passos."
                              style={{ minHeight: '120px', fontSize: '0.84rem', padding: '8px' }}
                            />
                            <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '8px' }}>
                              <button
                                className="module-button primary"
                                onClick={() => handleResponderPlanoFornecedor(idPlanoSelecionado)}
                                disabled={planoRespondendoId === idPlanoSelecionado}
                                style={{ minWidth: '210px', backgroundColor: '#0f766e', borderColor: '#0f766e', color: '#fff' }}
                              >
                                {planoRespondendoId === idPlanoSelecionado ? 'Enviando...' : 'Responder plano de ação'}
                              </button>
                            </div>
                          </>
                        ) : (
                          <div style={{ fontSize: '0.82rem', color: '#64748b', lineHeight: 1.55 }}>
                            Este plano está com status <strong>{statusPlanoSelecionado || '--'}</strong> e não aceita nova resposta do fornecedor no momento.
                          </div>
                        )}
                      </div>
                    </div>
                  </div>

                  <style>{`
                    @keyframes slideInRight {
                      from { transform: translateX(100%); opacity: 0.35; }
                      to { transform: translateX(0); opacity: 1; }
                    }
                  `}</style>
                </>
              )}
            </div>
          </div>
        );
      }

      case 'fornecedor-dashboard':
      case 'fornecedor-dashboard-novo': {
        const respostasSalvas = extrairMapaRespostas(data?.progresso?.respostas);
        const respostasBase = Object.entries(respostasSalvas).filter(([codigo]) => /^([ESG])-\d+$/.test(codigo));
        const respondidas = respostasBase.filter(([, info]) => respostaMarcada(info?.resposta)).length;
        const totalBase = 15;
        const bloqueado = Boolean(data?.statusEnvio?.bloqueado);
        const protocolo = String(data?.statusEnvio?.protocolo_ultimo_envio || '');
        const feedbackRecebido = feedbackRows.length > 0;
        const temCicloIniciado = respondidas > 0 || bloqueado || Boolean(protocolo) || feedbackRecebido;

        if (!temCicloIniciado) {
          return (
            <div>
              <h3 className="module-section-title">Meu Desempenho ESG</h3>
              <p className="module-section-subtitle">Complete o questionário para gerar seu score, ranking e recomendações personalizadas.</p>

              <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '12px', marginTop: '12px' }}>
                <div className="module-list-item" style={{ alignItems: 'flex-start', flexDirection: 'column' }}>
                  <div className="module-list-title" style={{ fontSize: '0.96rem' }}>🎯 Bem-vindo ao Sistema de Avaliação ESG</div>
                  <div className="module-list-meta" style={{ fontSize: '0.82rem', lineHeight: 1.55 }}>
                    1. Complete o questionário abrangente em cerca de 10 minutos.
                    <br />2. Receba sua avaliação com visão por pilar.
                    <br />3. Acompanhe evolução e recomendações de melhoria.
                  </div>
                  <div className="module-pill-row" style={{ marginTop: '10px' }}>
                    <span className="module-pill">🌍 Ambiental</span>
                    <span className="module-pill">👥 Social</span>
                    <span className="module-pill">⚖️ Governança</span>
                  </div>
                </div>

                <div className="module-list-item" style={{ alignItems: 'flex-start', flexDirection: 'column' }}>
                  <div className="module-list-title" style={{ fontSize: '0.9rem' }}>⏱️ Tempo estimado</div>
                  <div className="module-list-meta" style={{ fontSize: '0.82rem', lineHeight: 1.5 }}>
                    10-15 minutos<br />15 perguntas base<br />Cálculo automático
                  </div>
                </div>
              </div>

              <div style={{ display: 'flex', justifyContent: 'center', marginTop: '14px' }}>
                <button
                  className="module-button primary"
                  style={{ backgroundColor: '#15803d', borderColor: '#15803d', boxShadow: '0 10px 22px rgba(21, 128, 61, 0.24)', minWidth: '230px' }}
                  onClick={() => {
                    if (typeof window !== 'undefined') {
                      window.location.href = '/questionario-fornecedor';
                    }
                  }}
                >
                  📋 Iniciar Questionário ESG
                </button>
              </div>
            </div>
          );
        }

        return (
          <div>
            <h3 className="module-section-title">Meu Desempenho ESG</h3>
            <p className="module-section-subtitle">Acompanhe seu ciclo de avaliação e o andamento por pilar de sustentabilidade.</p>

            <div style={{ backgroundColor: bloqueado ? '#e0f2fe' : '#f0fdf4', border: `1px solid ${bloqueado ? '#93c5fd' : '#86efac'}`, borderRadius: '12px', padding: '10px 12px', color: bloqueado ? '#0c4a6e' : '#166534', fontSize: '0.84rem', marginTop: '12px' }}>
              {String(data?.statusEnvio?.mensagem || (bloqueado ? 'Seu envio está em análise técnica e liberaremos o próximo ciclo após devolutiva.' : 'Seu questionário está em andamento. Continue para finalizar o envio.'))}
            </div>

            <div className="module-section" style={{ marginTop: '12px' }}>
              <div className="module-list-item" style={{ alignItems: 'flex-start', flexDirection: 'column' }}>
                <div className="module-list-title" style={{ fontSize: '0.94rem' }}>🧭 Guia rápido do ciclo ESG</div>
                <div className="module-list-meta" style={{ fontSize: '0.82rem', lineHeight: 1.55 }}>
                  1. Responda o questionário ESG.
                  <br />2. Aguarde a devolutiva do colaborador.
                  <br />3. Acompanhe feedback e planos de ação para evolução contínua.
                </div>
                <div style={{ display: 'flex', justifyContent: 'flex-end', width: '100%', marginTop: '10px' }}>
                  <button
                    className="module-button primary"
                    style={{
                      backgroundColor: bloqueado ? '#94a3b8' : '#15803d',
                      borderColor: bloqueado ? '#94a3b8' : '#15803d',
                      boxShadow: bloqueado ? 'none' : '0 10px 22px rgba(21, 128, 61, 0.24)',
                      minWidth: '240px',
                    }}
                    disabled={bloqueado}
                    onClick={() => {
                      if (typeof window !== 'undefined' && !bloqueado) {
                        window.location.href = '/questionario-fornecedor';
                      }
                    }}
                  >
                    {bloqueado
                      ? '⏳ Aguardando devolutiva'
                      : respondidas > 0
                        ? '📋 Continuar Questionário ESG'
                        : '📋 Iniciar Questionário ESG'}
                  </button>
                </div>
              </div>
            </div>
          </div>
        );
      }

      case 'questionario-esg-abas':
      case 'questionario-esg-completo':
      case 'questionario-fornecedor':
        return (
          <div>
            <h3 className="module-section-title">Questionário ESG</h3>
            <p className="module-section-subtitle">Responda as perguntas para obter sua avaliação ESG completa.</p>

            {module.id === 'questionario-fornecedor' && comprovanteEnvio ? (
              <details style={{ marginTop: '12px', marginBottom: '12px' }}>
                <summary
                  style={{
                    cursor: 'pointer',
                    listStyle: 'none',
                    fontSize: '0.9rem',
                    fontWeight: 800,
                    color: '#14532d',
                    padding: '10px 12px',
                    borderRadius: '10px',
                    border: '1px solid #86efac',
                    background: 'linear-gradient(180deg, #f0fdf4 0%, #dcfce7 100%)',
                  }}
                >
                  Questionario Enviado
                </summary>

                <div className="module-protocol-card" style={{ marginTop: '10px', border: '1px solid #bbf7d0', background: 'linear-gradient(180deg, #ffffff 0%, #f7fff9 100%)' }}>
                  <div className="module-protocol-header">
                    <div>
                      <div className="module-protocol-label">Comprovante de envio</div>
                      <div className="module-protocol-title">Seu envio foi registrado e pode ser rastreado por protocolo.</div>
                    </div>
                    <span className="module-pill tag-green">Status: Protocolo emitido</span>
                  </div>
                  <div className="module-protocol-grid">
                    <div className="module-protocol-item">
                      <div className="module-protocol-item-label">Protocolo</div>
                      <div className="module-protocol-item-value">{comprovanteEnvio.protocolo}</div>
                    </div>
                    <div className="module-protocol-item">
                      <div className="module-protocol-item-label">Data/Hora do envio</div>
                      <div className="module-protocol-item-value">{formatarDataHora(comprovanteEnvio.dataEnvio)}</div>
                    </div>
                    <div className="module-protocol-item">
                      <div className="module-protocol-item-label">Último feedback</div>
                      <div className="module-protocol-item-value">{formatarDataHora(comprovanteEnvio.dataFeedback)}</div>
                    </div>
                  </div>
                  <div className="module-action-row" style={{ justifyContent: 'flex-end', marginTop: '10px' }}>
                    <button
                      className="module-button secondary"
                      onClick={async () => {
                        try {
                          await navigator.clipboard.writeText(comprovanteEnvio.protocolo);
                          setSuccess('Protocolo copiado para a área de transferência.');
                        } catch {
                          setError('Não foi possível copiar o protocolo neste navegador.');
                        }
                      }}
                    >
                      Copiar protocolo
                    </button>
                  </div>
                </div>
              </details>
            ) : null}

            {module.id === 'questionario-fornecedor' && data?.statusEnvio?.bloqueado ? (
              <div className="module-alert loading" style={{ marginTop: '10px' }}>
                {String(data?.statusEnvio?.mensagem || 'Seu último questionário está em análise técnica. O próximo envio será liberado após a devolutiva oficial do colaborador.')}
              </div>
            ) : null}

            <div className="module-section">
              {module.id === 'questionario-fornecedor' ? (
                <>
                  <div className="module-section" style={{ marginTop: 0, paddingTop: 0, borderTop: 0 }}>
                    <h3 className="module-section-title" style={{ fontSize: '0.95rem' }}>📈 Progresso do Questionário</h3>
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, minmax(0, 1fr))', gap: '10px', marginTop: '10px' }}>
                      {progressoQuestionarioFornecedor.map((item) => (
                        <div key={item.sigla} style={{ border: '1px solid #e2e8f0', borderRadius: '10px', padding: '10px', backgroundColor: '#fff' }}>
                          <div style={{ fontSize: '0.78rem', fontWeight: 800, color: '#334155', marginBottom: '6px' }}>{item.sigla} ({item.nome})</div>
                          <div style={{ width: '100%', height: '8px', backgroundColor: '#e2e8f0', borderRadius: '999px', overflow: 'hidden' }}>
                            <div style={{ width: `${item.percentual}%`, height: '100%', background: 'linear-gradient(90deg, #0ea5e9 0%, #22c55e 100%)' }} />
                          </div>
                          <div style={{ marginTop: '6px', color: '#64748b', fontSize: '0.75rem' }}>{item.percentual}% ({item.respondidas}/{item.total})</div>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '14px', marginBottom: '14px' }}>
                    <div className="module-tab-row" style={{ marginBottom: 0 }}>
                      {([
                        { id: 'E', label: 'E (Ambiental)' },
                        { id: 'S', label: 'S (Social)' },
                        { id: 'G', label: 'G (Governança)' },
                      ] as const).map((tab) => (
                        <button
                          key={tab.id}
                          type="button"
                          className={`module-tab-button ${activePilarTab === tab.id ? 'is-active' : ''}`}
                          onClick={() => setActivePilarTab(tab.id)}
                        >
                          {tab.label}
                        </button>
                      ))}
                    </div>
                    <div style={{ marginLeft: '28px', flexShrink: 0 }}>
                      <button
                        className="module-button primary"
                        onClick={enviarQuestionario}
                        disabled={Boolean(data?.statusEnvio?.bloqueado)}
                        style={{ backgroundColor: '#15803d', borderColor: '#15803d', boxShadow: '0 8px 18px rgba(21, 128, 61, 0.24)', padding: '8px 12px', fontSize: '0.8rem' }}
                      >
                        {Boolean(data?.statusEnvio?.bloqueado) ? 'Aguardando feedback para novo envio' : 'Submeter questionario'}
                      </button>
                    </div>
                  </div>

                  <div className="module-list">
                    {perguntasAgrupadas[activePilarTab].map((pergunta: any, index: number) => {
                      const codigoResposta = String(pergunta?.codigo_resposta || '').trim();
                      const responseKey = codigoResposta ? chaveFrontendPorCodigo(codigoResposta) : `custom_${pergunta.id_pergunta || `${activePilarTab}${index}`}`;
                      return renderAnswerField(
                        responseKey,
                        pergunta.texto || pergunta.pergunta || `Pergunta ${index + 1}`,
                        Boolean(pergunta.permite_texto ?? true),
                        Boolean(pergunta.permite_anexo ?? true)
                      );
                    })}
                  </div>
                </>
              ) : (
                <div className="module-form-grid">
                  {module.id === 'questionario-esg-abas' ? (
                    <>
                      <div className="module-section-title" style={{ fontSize: '0.95rem' }}>Pilar E - Ambiental</div>
                      <div className="module-list">{perguntasAgrupadas.E.map((pergunta: any, index: number) => {
                        const codigoResposta = String(pergunta?.codigo_resposta || '').trim();
                        const responseKey = codigoResposta ? chaveFrontendPorCodigo(codigoResposta) : `custom_${pergunta.id_pergunta || `E${index}`}`;
                        return renderAnswerField(responseKey, pergunta.texto || pergunta.pergunta || `Pergunta ${index + 1}`, Boolean(pergunta.permite_texto ?? true), Boolean(pergunta.permite_anexo ?? true));
                      })}</div>
                      <div className="module-section-title" style={{ fontSize: '0.95rem', marginTop: '14px' }}>Pilar S - Social</div>
                      <div className="module-list">{perguntasAgrupadas.S.map((pergunta: any, index: number) => {
                        const codigoResposta = String(pergunta?.codigo_resposta || '').trim();
                        const responseKey = codigoResposta ? chaveFrontendPorCodigo(codigoResposta) : `custom_${pergunta.id_pergunta || `S${index}`}`;
                        return renderAnswerField(responseKey, pergunta.texto || pergunta.pergunta || `Pergunta ${index + 1}`, Boolean(pergunta.permite_texto ?? true), Boolean(pergunta.permite_anexo ?? true));
                      })}</div>
                      <div className="module-section-title" style={{ fontSize: '0.95rem', marginTop: '14px' }}>Pilar G - Governança</div>
                      <div className="module-list">{perguntasAgrupadas.G.map((pergunta: any, index: number) => {
                        const codigoResposta = String(pergunta?.codigo_resposta || '').trim();
                        const responseKey = codigoResposta ? chaveFrontendPorCodigo(codigoResposta) : `custom_${pergunta.id_pergunta || `G${index}`}`;
                        return renderAnswerField(responseKey, pergunta.texto || pergunta.pergunta || `Pergunta ${index + 1}`, Boolean(pergunta.permite_texto ?? true), Boolean(pergunta.permite_anexo ?? true));
                      })}</div>
                    </>
                  ) : (
                    <div className="grid gap-4">
                      <div className="module-list">{perguntasAgrupadas.E.map((pergunta: any, index: number) => {
                        const codigoResposta = String(pergunta?.codigo_resposta || '').trim();
                        const responseKey = codigoResposta ? chaveFrontendPorCodigo(codigoResposta) : `custom_${pergunta.id_pergunta || `E${index}`}`;
                        return renderAnswerField(responseKey, pergunta.texto || pergunta.pergunta || `Pergunta ${index + 1}`, Boolean(pergunta.permite_texto ?? true), Boolean(pergunta.permite_anexo ?? true));
                      })}</div>
                      <div className="module-list">{perguntasAgrupadas.S.map((pergunta: any, index: number) => {
                        const codigoResposta = String(pergunta?.codigo_resposta || '').trim();
                        const responseKey = codigoResposta ? chaveFrontendPorCodigo(codigoResposta) : `custom_${pergunta.id_pergunta || `S${index}`}`;
                        return renderAnswerField(responseKey, pergunta.texto || pergunta.pergunta || `Pergunta ${index + 1}`, Boolean(pergunta.permite_texto ?? true), Boolean(pergunta.permite_anexo ?? true));
                      })}</div>
                      <div className="module-list">{perguntasAgrupadas.G.map((pergunta: any, index: number) => {
                        const codigoResposta = String(pergunta?.codigo_resposta || '').trim();
                        const responseKey = codigoResposta ? chaveFrontendPorCodigo(codigoResposta) : `custom_${pergunta.id_pergunta || `G${index}`}`;
                        return renderAnswerField(responseKey, pergunta.texto || pergunta.pergunta || `Pergunta ${index + 1}`, Boolean(pergunta.permite_texto ?? true), Boolean(pergunta.permite_anexo ?? true));
                      })}</div>
                    </div>
                  )}
                </div>
              )}

              <div className="module-action-row" style={{ marginTop: '14px' }}>
                <button className="module-button secondary" onClick={handleSalvarProgresso}>Salvar progresso</button>
              </div>
            </div>

          </div>
        );

      case 'colaborador-respostas-fornecedor': {
        const avaliacoesPendentes = (avaliacoesRows || []).filter((av: any) => !Boolean(av.avaliado_colaborador));
        const historicoFiltrado = (historicoRows || []).filter((h: any) => !String(protocoloBuscaHistorico || '').trim() || (h.protocolo || '').toLowerCase().includes(String(protocoloBuscaHistorico).toLowerCase()));
        
        const feedbackEnviados = historicoFiltrado.length;
        const pendentesValidacao = avaliacoesPendentes.length;
        const totalRecebidas = avaliacoesRows.length;

        return (
          <div>
            <div className="module-section" style={{ marginTop: 0, paddingTop: 0, borderTop: 0 }}>
              <h3 className="module-section-title">Gestão de Avaliações e Feedback</h3>
              <p className="module-section-subtitle">Revise as avaliações dos fornecedores, envie feedback com recomendações e consulte o histórico de devolutivas.</p>
              
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, minmax(0, 1fr))', gap: '10px', marginTop: '12px', marginBottom: '16px' }}>
                <div style={{ backgroundColor: '#fff3f6', border: '1px solid #f0c8d3', borderRadius: '12px', padding: '12px' }}>
                  <div style={{ fontSize: '0.75rem', fontWeight: '800', textTransform: 'uppercase', color: '#86295c', marginBottom: '4px' }}>Avaliações Recebidas</div>
                  <div style={{ fontSize: '1.48rem', fontWeight: '800', color: '#1f2937' }}>{totalRecebidas}</div>
                </div>
                <div style={{ backgroundColor: '#fef3c7', border: '1px solid #fcd34d', borderRadius: '12px', padding: '12px' }}>
                  <div style={{ fontSize: '0.75rem', fontWeight: '800', textTransform: 'uppercase', color: '#92400e', marginBottom: '4px' }}>Pendentes de Validação</div>
                  <div style={{ fontSize: '1.48rem', fontWeight: '800', color: '#1f2937' }}>{pendentesValidacao}</div>
                </div>
                <div style={{ backgroundColor: '#d1fae5', border: '1px solid #86efac', borderRadius: '12px', padding: '12px' }}>
                  <div style={{ fontSize: '0.75rem', fontWeight: '800', textTransform: 'uppercase', color: '#065f46', marginBottom: '4px' }}>Feedback Enviados</div>
                  <div style={{ fontSize: '1.48rem', fontWeight: '800', color: '#1f2937' }}>{feedbackEnviados}</div>
                </div>
              </div>
            </div>

            <div className="module-section">
              <div className="module-tab-row" style={{ marginBottom: '12px' }}>
                <button type="button" className={`module-tab-button ${activeRecebidosTab === 'avaliar' ? 'is-active' : ''}`} onClick={() => setActiveRecebidosTab('avaliar')}>📩 Avaliação de Questionários ({pendentesValidacao})</button>
                <button type="button" className={`module-tab-button ${activeRecebidosTab === 'historico' ? 'is-active' : ''}`} onClick={() => setActiveRecebidosTab('historico')}>🗂️ Questionários Respondidos ({historicoFiltrado.length})</button>
              </div>

              {activeRecebidosTab === 'avaliar' ? (
                <div>
                  {pendentesValidacao === 0 ? (
                    <div style={{ backgroundColor: '#d1fae5', border: '1px solid #86efac', borderRadius: '12px', padding: '12px', color: '#065f46', fontSize: '0.88rem' }}>
                      ✅ Não há pendências de avaliação no momento. As análises já concluídas permanecem disponíveis na aba de histórico: Questionários Respondidos.
                    </div>
                  ) : (
                    <div className="module-list" style={{ marginTop: '8px' }}>
                      {avaliacoesPendentes.map((avaliacao: any, index: number) => (
                        <div key={avaliacao.id_avaliacao || index} className="module-list-item" style={{ backgroundColor: '#fffbeb', borderLeft: '4px solid #fcd34d', alignItems: 'flex-start', borderRadius: '8px' }}>
                          <div style={{ display: 'grid', gap: '6px', flex: 1 }}>
                            <div className="module-list-title" style={{ fontSize: '0.92rem' }}>📋 {avaliacao.nome_empresa || avaliacao.fornecedor_email || `Avaliação ${index + 1}`}</div>
                            <div className="module-list-meta" style={{ fontSize: '0.82rem' }}>Score: <strong>{Number(avaliacao.score_esg || avaliacao.score_final || 0).toFixed(1)}/100</strong> • Rating: <strong>Aguardando validação</strong></div>
                            <div className="module-pill-row">
                              <span className="module-pill">Respondido em {String(avaliacao.data_resposta || '---').split('T')[0]}</span>
                              <span className="module-pill">{Number(avaliacao.fornecedores_enviados || 0) || 0} pilares</span>
                            </div>
                          </div>
                          <button className="module-button primary" style={{ whiteSpace: 'nowrap' }} onClick={() => handleAbrirAvaliacaoDetalhes(avaliacao)}>Avaliar agora</button>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ) : (
                <div>
                  <div style={{ marginBottom: '12px' }}>
                    <label style={{ fontSize: '0.85rem', color: '#64748b', marginBottom: '6px', display: 'block', fontWeight: '600' }}>🔍 Buscar por Protocolo</label>
                    <input 
                      type="text"
                      placeholder="Ex.: ESG-20260405-143500-AB12CD"
                      value={protocoloBuscaHistorico}
                      onChange={(e) => setProtocoloBuscaHistorico(e.target.value)}
                      className="module-input"
                      style={{ fontSize: '0.86rem' }}
                    />
                  </div>

                  {historicoFiltrado.length === 0 ? (
                    <div style={{ backgroundColor: '#f3e8ff', border: '1px solid #d8b4fe', borderRadius: '12px', padding: '12px', color: '#6b21a8', fontSize: '0.88rem' }}>
                      📚 Nenhum questionário respondido encontrado no histórico.
                    </div>
                  ) : (
                    <div style={{ marginTop: '8px', overflowX: 'auto', border: '1px solid #e2e8f0', borderRadius: '10px', backgroundColor: '#fff' }}>
                      <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.82rem' }}>
                        <thead>
                          <tr style={{ backgroundColor: '#f8fafc', color: '#334155', textAlign: 'left' }}>
                            <th style={{ padding: '10px 12px', borderBottom: '1px solid #e2e8f0' }}>Protocolo</th>
                            <th style={{ padding: '10px 12px', borderBottom: '1px solid #e2e8f0' }}>Fornecedor</th>
                            <th style={{ padding: '10px 12px', borderBottom: '1px solid #e2e8f0' }}>Score</th>
                            <th style={{ padding: '10px 12px', borderBottom: '1px solid #e2e8f0' }}>Rating</th>
                            <th style={{ padding: '10px 12px', borderBottom: '1px solid #e2e8f0' }}>Respondido</th>
                            <th style={{ padding: '10px 12px', borderBottom: '1px solid #e2e8f0' }}>Enviado</th>
                            <th style={{ padding: '10px 12px', borderBottom: '1px solid #e2e8f0' }}>Status</th>
                            <th style={{ padding: '10px 12px', borderBottom: '1px solid #e2e8f0' }}>Ações</th>
                          </tr>
                        </thead>
                        <tbody>
                          {historicoFiltrado.map((item: any, index: number) => (
                            <tr key={item.id_feedback || `${item.protocolo}-${index}`} style={{ borderBottom: '1px solid #f1f5f9' }}>
                              <td style={{ padding: '10px 12px', fontFamily: 'ui-monospace, SFMono-Regular, Menlo, monospace' }}>{item.protocolo || '-'}</td>
                              <td style={{ padding: '10px 12px' }}>
                                <div style={{ fontWeight: 600 }}>{item.nome_empresa || '-'}</div>
                                <div style={{ color: '#64748b', fontSize: '0.76rem' }}>{item.fornecedor_email || '-'}</div>
                              </td>
                              <td style={{ padding: '10px 12px' }}>{item.score_esg != null ? `${Number(item.score_esg).toFixed(1)}/100` : '-'}</td>
                              <td style={{ padding: '10px 12px' }}>{item.rating_nome || '-'}</td>
                              <td style={{ padding: '10px 12px' }}>{formatarDataHora(item.data_avaliacao)}</td>
                              <td style={{ padding: '10px 12px' }}>{formatarDataHora(item.data_envio)}</td>
                              <td style={{ padding: '10px 12px' }}>{item.status || '-'}</td>
                              <td style={{ padding: '10px 12px' }}>
                                <div style={{ display: 'flex', gap: '6px' }}>
                                  <button
                                    className="module-button secondary"
                                    style={{ fontSize: '0.74rem', padding: '5px 8px' }}
                                    onClick={() => navigator.clipboard.writeText(String(item.protocolo || ''))}
                                  >
                                    Copiar protocolo
                                  </button>
                                </div>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* MODAL DE DETALHES DA AVALIAÇÃO */}
            {detalhesAvaliacaoAberto && avaliacaoSelecionada && (
              <div style={{
                position: 'fixed',
                top: 0,
                right: 0,
                bottom: 0,
                width: '900px',
                backgroundColor: '#fff',
                boxShadow: '-4px 0 16px rgba(0,0,0,0.15)',
                zIndex: 1000,
                overflow: 'auto',
                animation: 'slideInRight 0.3s ease-out'
              }}>
                <div style={{ padding: '16px 18px', borderBottom: '1px solid #e2e8f0', display: 'flex', justifyContent: 'space-between', alignItems: 'center', position: 'sticky', top: 0, backgroundColor: '#fff' }}>
                  <h3 style={{ margin: 0, fontSize: '1.1rem', fontWeight: '700' }}>📋 Avaliação Detalhada - {detalhesAvaliacaoCarregados?.avaliacao?.nome_empresa || avaliacaoSelecionada.nome_empresa}</h3>
                  <button onClick={() => { setDetalhesAvaliacaoAberto(false); setDetalhesAvaliacaoCarregados(null); setAvaliacaoSelecionada(null); }} style={{ background: 'none', border: 'none', cursor: 'pointer', fontSize: '1.5rem' }}>✕</button>
                </div>

                {respostasAvaliacaoCarregando ? (
                  <div style={{ padding: '20px', textAlign: 'center' }}>Carregando detalhes...</div>
                ) : detalhesAvaliacaoCarregados ? (
                  <div style={{ padding: '16px 18px' }}>
                    {/* Informações do fornecedor e scores */}
                    <div style={{ marginBottom: '16px', paddingBottom: '12px', borderBottom: '1px solid #e2e8f0' }}>
                      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr 1fr', gap: '10px', marginBottom: '12px' }}>
                        <div>
                          <div style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: '600', marginBottom: '4px' }}>E-mail</div>
                          <div style={{ fontSize: '0.85rem', fontWeight: '600' }}>{detalhesAvaliacaoCarregados.avaliacao.fornecedor_email}</div>
                        </div>
                        <div>
                          <div style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: '600', marginBottom: '4px' }}>Score ESG</div>
                          <div style={{ fontSize: '1rem', fontWeight: '800', color: '#0f766e' }}>{detalhesAvaliacaoCarregados.avaliacao.score_esg?.toFixed(1) || 0}/100</div>
                        </div>
                        <div>
                          <div style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: '600', marginBottom: '4px' }}>Rating</div>
                          <div style={{ fontSize: '0.9rem', fontWeight: '700' }}>Aguardando Validação</div>
                        </div>
                        <div>
                          <div style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: '600', marginBottom: '4px' }}>Data</div>
                          <div style={{ fontSize: '0.85rem' }}>{String(detalhesAvaliacaoCarregados.avaliacao.data_avaliacao).split('T')[0]}</div>
                        </div>
                      </div>
                      
                      {/* Scores por pilar */}
                      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '8px' }}>
                        <div style={{ backgroundColor: '#e0f2fe', borderRadius: '8px', padding: '10px', textAlign: 'center' }}>
                          <div style={{ fontSize: '0.75rem', color: '#0369a1', fontWeight: '600' }}>🌍 Ambiental</div>
                          <div style={{ fontSize: '1.3rem', fontWeight: '800', color: '#0369a1' }}>{detalhesAvaliacaoCarregados.avaliacao.score_ambiental?.toFixed(1) || 0}</div>
                        </div>
                        <div style={{ backgroundColor: '#fce7f3', borderRadius: '8px', padding: '10px', textAlign: 'center' }}>
                          <div style={{ fontSize: '0.75rem', color: '#be185d', fontWeight: '600' }}>👥 Social</div>
                          <div style={{ fontSize: '1.3rem', fontWeight: '800', color: '#be185d' }}>{detalhesAvaliacaoCarregados.avaliacao.score_social?.toFixed(1) || 0}</div>
                        </div>
                        <div style={{ backgroundColor: '#f3e8ff', borderRadius: '8px', padding: '10px', textAlign: 'center' }}>
                          <div style={{ fontSize: '0.75rem', color: '#7e22ce', fontWeight: '600' }}>⚖️ Governança</div>
                          <div style={{ fontSize: '1.3rem', fontWeight: '800', color: '#7e22ce' }}>{detalhesAvaliacaoCarregados.avaliacao.score_governanca?.toFixed(1) || 0}</div>
                        </div>
                      </div>
                    </div>

                    {/* Abas por pilar */}
                    {(['E', 'S', 'G'] as const).map((pilarKey) => {
                      const pilares: Record<'E' | 'S' | 'G', { icon: string; nome: string; bg: string; borderColor: string }> = {
                        E: { icon: '🌍', nome: 'Ambiental', bg: '#e0f2fe', borderColor: '#0369a1' },
                        S: { icon: '👥', nome: 'Social', bg: '#fce7f3', borderColor: '#be185d' },
                        G: { icon: '⚖️', nome: 'Governança', bg: '#f3e8ff', borderColor: '#7e22ce' }
                      };
                      const pilar = pilares[pilarKey];
                      const respostas = detalhesAvaliacaoCarregados.respostas_por_pilar?.[pilarKey] || [];

                      return (
                        <div key={pilarKey} style={{ marginBottom: '16px', borderRadius: '8px', border: `1px solid ${pilar.borderColor}33`, overflow: 'hidden' }}>
                          <div style={{ backgroundColor: pilar.bg, padding: '12px', borderBottom: `1px solid ${pilar.borderColor}33` }}>
                            <h4 style={{ margin: 0, fontSize: '0.95rem', fontWeight: '700', color: pilar.borderColor }}>{pilar.icon} {pilar.nome}</h4>
                          </div>
                          <div style={{ padding: '12px' }}>
                            {respostas.length === 0 ? (
                              <div style={{ fontSize: '0.84rem', color: '#64748b' }}>Nenhuma resposta para este pilar</div>
                            ) : (
                              respostas.map((resposta: any, idx: number) => (
                                <div key={resposta.codigo} style={{ marginBottom: '12px', paddingBottom: '12px', borderBottom: idx < respostas.length - 1 ? '1px solid #e2e8f0' : 'none' }}>
                                  {(() => {
                                    const exigeValidacao = respostaExigeValidacao(resposta?.resposta);
                                    return (
                                      <>
                                  <div style={{ fontSize: '0.82rem', fontWeight: '700', marginBottom: '6px', color: '#1e293b' }}>
                                    {resposta.pergunta || `Pergunta ${resposta.codigo}`}
                                  </div>
                                  <div style={{ backgroundColor: '#f8fafc', padding: '8px', borderRadius: '6px', marginBottom: '8px', fontSize: '0.82rem', color: '#475569', borderLeft: `3px solid ${pilar.borderColor}` }}>
                                    <strong>Resposta:</strong> {resposta.resposta || '---'}
                                  </div>
                                  {resposta.texto_adicional && (
                                    <div style={{ backgroundColor: '#fef3c7', padding: '8px', borderRadius: '6px', marginBottom: '8px', fontSize: '0.82rem', color: '#78350f', borderLeft: '3px solid #f59e0b' }}>
                                      <strong>Detalhe:</strong> {resposta.texto_adicional}
                                    </div>
                                  )}
                                  {resposta.arquivo_nome && (
                                    <div style={{ backgroundColor: '#f0f9ff', padding: '8px', borderRadius: '6px', marginBottom: '8px', fontSize: '0.82rem', color: '#0c4a6e', borderLeft: '3px solid #0284c7' }}>
                                      📎 <strong>Anexo:</strong> {resposta.arquivo_nome}
                                      {resposta.arquivo_cofre_id ? (
                                        <div style={{ marginTop: '6px' }}>
                                          <button
                                            type="button"
                                            className="module-button secondary"
                                            style={{ fontSize: '0.74rem', padding: '5px 8px' }}
                                            onClick={() => {
                                              if (typeof window !== 'undefined') {
                                                window.open(`/api-proxy/cofre/anexos/${resposta.arquivo_cofre_id}`, '_blank', 'noopener,noreferrer');
                                              }
                                            }}
                                          >
                                            Baixar anexo
                                          </button>
                                        </div>
                                      ) : null}
                                    </div>
                                  )}
                                  {exigeValidacao ? (
                                    <div style={{ display: 'flex', gap: '8px', marginTop: '8px' }}>
                                      <button 
                                        onClick={() => setValidacoesPorCodigo({...validacoesPorCodigo, [resposta.codigo]: 'Aceito'})}
                                        style={{
                                          flex: 1,
                                          padding: '6px 10px',
                                          fontSize: '0.8rem',
                                          backgroundColor: validacoesPorCodigo[resposta.codigo] === 'Aceito' ? '#dcfce7' : '#f1f5f9',
                                          color: validacoesPorCodigo[resposta.codigo] === 'Aceito' ? '#166534' : '#64748b',
                                          border: `1px solid ${validacoesPorCodigo[resposta.codigo] === 'Aceito' ? '#86efac' : '#cbd5e1'}`,
                                          borderRadius: '6px',
                                          cursor: 'pointer',
                                          fontWeight: '600',
                                          transition: 'all 0.2s'
                                        }}
                                      >
                                        ✅ Aceito
                                      </button>
                                      <button 
                                        onClick={() => setValidacoesPorCodigo({...validacoesPorCodigo, [resposta.codigo]: 'Negado'})}
                                        style={{
                                          flex: 1,
                                          padding: '6px 10px',
                                          fontSize: '0.8rem',
                                          backgroundColor: validacoesPorCodigo[resposta.codigo] === 'Negado' ? '#fee2e2' : '#f1f5f9',
                                          color: validacoesPorCodigo[resposta.codigo] === 'Negado' ? '#991b1b' : '#64748b',
                                          border: `1px solid ${validacoesPorCodigo[resposta.codigo] === 'Negado' ? '#fca5a5' : '#cbd5e1'}`,
                                          borderRadius: '6px',
                                          cursor: 'pointer',
                                          fontWeight: '600',
                                          transition: 'all 0.2s'
                                        }}
                                      >
                                        ❌ Negado
                                      </button>
                                    </div>
                                  ) : (
                                    <div style={{ marginTop: '8px', fontSize: '0.78rem', color: '#475569', backgroundColor: '#f8fafc', border: '1px dashed #cbd5e1', borderRadius: '6px', padding: '7px 9px' }}>
                                      Esta resposta é <strong>Não</strong>; não exige validação de Aceito/Negado.
                                    </div>
                                  )}
                                      </>
                                    );
                                  })()}
                                </div>
                              ))
                            )}
                          </div>
                        </div>
                      );
                    })}

                    {/* Botão de confirmar avaliação */}
                    <div style={{ marginTop: '20px', paddingTop: '16px', borderTop: '1px solid #e2e8f0' }}>
                      <button 
                        className="module-button primary" 
                        onClick={handleConfirmarAvaliacaoDetalhada}
                        style={{ width: '100%', padding: '12px 16px', fontSize: '0.95rem', fontWeight: '700' }}
                      >
                        ✅ Confirmar Avaliação
                      </button>
                    </div>
                  </div>
                ) : (
                  <div style={{ padding: '20px', textAlign: 'center', color: '#64748b' }}>Erro ao carregar detalhes</div>
                )}

                <style>{`
                  @keyframes slideInRight {
                    from { transform: translateX(100%); opacity: 0; }
                    to { transform: translateX(0); opacity: 1; }
                  }
                `}</style>
              </div>
            )}

            {detalhesAvaliacaoAberto && (
              <div 
                style={{
                  position: 'fixed',
                  top: 0,
                  left: 0,
                  right: 0,
                  bottom: 0,
                  backgroundColor: 'rgba(0,0,0,0.3)',
                  zIndex: 999
                }}
                onClick={() => { setDetalhesAvaliacaoAberto(false); setDetalhesAvaliacaoCarregados(null); setAvaliacaoSelecionada(null); }}
              />
            )}
          </div>
        );
      }

      case 'feedback-fornecedor':
        const itensValidacao = Array.isArray(feedbackFornecedorSelecionado?.itens_avaliacao)
          ? feedbackFornecedorSelecionado.itens_avaliacao
          : [];
        const itensAceitos = itensValidacao.filter((item: any) => String(item?.validacao || '') === 'Aceito');
        const itensNegados = itensValidacao.filter((item: any) => String(item?.validacao || '') === 'Negado');

        return (
          <div>
            <h3 className="module-section-title">Feedback da Avaliação ESG</h3>
            <p className="module-section-subtitle">Histórico de questionários avaliados pelo colaborador com devolutiva, score e protocolo rastreável.</p>

            <div className="module-section" style={{ marginTop: '12px' }}>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr auto auto', gap: '8px', alignItems: 'center' }}>
                <input
                  className="module-input"
                  placeholder="Buscar por protocolo (ex: ESG-20260406-123000-AB12CD)"
                  value={protocoloFeedbackFornecedorInput}
                  onChange={(e) => setProtocoloFeedbackFornecedorInput(e.target.value)}
                  style={{ fontSize: '0.86rem', padding: '8px' }}
                />
                <button
                  className="module-button secondary"
                  onClick={() => setProtocoloFeedbackFornecedorFiltro(protocoloFeedbackFornecedorInput.trim())}
                >
                  Filtrar
                </button>
                <button
                  className="module-button secondary"
                  onClick={() => {
                    setProtocoloFeedbackFornecedorInput('');
                    setProtocoloFeedbackFornecedorFiltro('');
                  }}
                >
                  Limpar
                </button>
              </div>
            </div>

            <div className="module-section">
              <h3 className="module-section-title">Histórico de Questionários Avaliados</h3>
              <div style={{ overflowX: 'auto', marginTop: '10px' }}>
                <table style={{ width: '100%', borderCollapse: 'separate', borderSpacing: 0, minWidth: '820px', border: '1px solid #e2e8f0', borderRadius: '10px', overflow: 'hidden' }}>
                  <thead>
                    <tr style={{ background: '#f8fafc' }}>
                      <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem', color: '#334155' }}>Protocolo</th>
                      <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem', color: '#334155' }}>Data avaliação</th>
                      <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem', color: '#334155' }}>Score</th>
                      <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem', color: '#334155' }}>Rating</th>
                      <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem', color: '#334155' }}>Status</th>
                      <th style={{ textAlign: 'left', padding: '10px', fontSize: '0.8rem', color: '#334155' }}>Ações</th>
                    </tr>
                  </thead>
                  <tbody>
                    {feedbackRows.length === 0 ? (
                      <tr>
                        <td colSpan={6} style={{ padding: '14px', fontSize: '0.84rem', color: '#64748b' }}>
                          Nenhum questionário avaliado encontrado para o filtro informado.
                        </td>
                      </tr>
                    ) : feedbackRows.slice(0, 50).map((item: any, index: number) => (
                      <tr
                        key={item.id_feedback || index}
                        style={{ borderTop: '1px solid #e2e8f0', cursor: 'pointer', transition: 'background-color 0.2s ease' }}
                        onClick={() => abrirDetalhesValidacaoFeedbackFornecedor(item)}
                        onMouseEnter={(e) => { (e.currentTarget as HTMLTableRowElement).style.backgroundColor = '#f8fafc'; }}
                        onMouseLeave={(e) => { (e.currentTarget as HTMLTableRowElement).style.backgroundColor = 'transparent'; }}
                      >
                        <td style={{ padding: '10px', fontSize: '0.82rem', color: '#0f172a', fontWeight: 700 }}>{item.protocolo || '--'}</td>
                        <td style={{ padding: '10px', fontSize: '0.82rem', color: '#334155' }}>{formatarDataHora(item.data_avaliacao || item.data_envio || item.data_atualizacao)}</td>
                        <td style={{ padding: '10px', fontSize: '0.82rem', color: '#334155' }}>{item.score_esg != null ? `${Number(item.score_esg).toFixed(1)}/100` : '--'}</td>
                        <td style={{ padding: '10px', fontSize: '0.82rem', color: '#334155' }}>{item.rating_nome || '--'}</td>
                        <td style={{ padding: '10px', fontSize: '0.82rem', color: '#334155', textTransform: 'capitalize' }}>{item.status || '--'}</td>
                        <td style={{ padding: '10px' }}>
                          <div style={{ display: 'flex', gap: '8px' }}>
                            <button
                              className="module-button secondary"
                              onClick={(e) => {
                                e.stopPropagation();
                                abrirDetalhesValidacaoFeedbackFornecedor(item);
                              }}
                              style={{ fontSize: '0.78rem', padding: '6px 10px' }}
                            >
                              Ver validações
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {feedbackFornecedorDetalheAberto && feedbackFornecedorSelecionado ? (
              <>
                <div
                  style={{
                    position: 'fixed',
                    top: 0,
                    left: 0,
                    right: 0,
                    bottom: 0,
                    backgroundColor: 'rgba(2, 6, 23, 0.42)',
                    zIndex: 1099,
                  }}
                  onClick={() => {
                    setFeedbackFornecedorDetalheAberto(false);
                    setFeedbackFornecedorSelecionado(null);
                  }}
                />

                <div
                  style={{
                    position: 'fixed',
                    top: '50%',
                    left: '50%',
                    transform: 'translate(-50%, -50%)',
                    width: '980px',
                    maxWidth: '94vw',
                    maxHeight: '86vh',
                    overflowY: 'auto',
                    backgroundColor: '#ffffff',
                    borderRadius: '14px',
                    boxShadow: '0 30px 70px rgba(15, 23, 42, 0.28)',
                    zIndex: 1100,
                    border: '1px solid #e2e8f0',
                  }}
                >
                  <div style={{ padding: '14px 16px', borderBottom: '1px solid #e2e8f0', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                      <div style={{ fontSize: '1rem', fontWeight: 800, color: '#0f172a' }}>Validações do Feedback</div>
                      <div style={{ fontSize: '0.8rem', color: '#64748b', marginTop: '2px' }}>
                        Protocolo: <strong>{String(feedbackFornecedorSelecionado?.protocolo || '--')}</strong> • Score: <strong>{feedbackFornecedorSelecionado?.score_esg != null ? `${Number(feedbackFornecedorSelecionado.score_esg).toFixed(1)}/100` : '--'}</strong>
                      </div>
                    </div>
                    <button
                      onClick={() => {
                        setFeedbackFornecedorDetalheAberto(false);
                        setFeedbackFornecedorSelecionado(null);
                      }}
                      style={{ border: 'none', background: 'none', fontSize: '1.4rem', cursor: 'pointer', color: '#334155' }}
                    >
                      ✕
                    </button>
                  </div>

                  <div style={{ padding: '14px 16px', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                    <div style={{ border: '1px solid #bbf7d0', borderRadius: '10px', backgroundColor: '#f0fdf4' }}>
                      <div style={{ padding: '10px 12px', borderBottom: '1px solid #bbf7d0', fontSize: '0.84rem', fontWeight: 800, color: '#166534' }}>
                        ✅ Perguntas aceitas ({itensAceitos.length})
                      </div>
                      <div style={{ padding: '10px 12px' }}>
                        {itensAceitos.length === 0 ? (
                          <div style={{ fontSize: '0.82rem', color: '#64748b' }}>Nenhuma pergunta foi marcada como aceita neste feedback.</div>
                        ) : (
                          itensAceitos.map((item: any, idx: number) => (
                            <div key={`aceito-${item.codigo}-${idx}`} style={{ borderBottom: idx < itensAceitos.length - 1 ? '1px solid #dcfce7' : 'none', paddingBottom: '8px', marginBottom: '8px' }}>
                              <div style={{ fontSize: '0.78rem', color: '#166534', fontWeight: 700 }}>{item.codigo}</div>
                              <div style={{ fontSize: '0.84rem', color: '#0f172a', fontWeight: 700, marginTop: '2px' }}>{item.pergunta || `Pergunta ${item.codigo}`}</div>
                              <div style={{ fontSize: '0.8rem', color: '#334155', marginTop: '4px' }}><strong>Resposta:</strong> {item.resposta_fornecedor || '--'}</div>
                            </div>
                          ))
                        )}
                      </div>
                    </div>

                    <div style={{ border: '1px solid #fecaca', borderRadius: '10px', backgroundColor: '#fef2f2' }}>
                      <div style={{ padding: '10px 12px', borderBottom: '1px solid #fecaca', fontSize: '0.84rem', fontWeight: 800, color: '#991b1b' }}>
                        ❌ Perguntas negadas ({itensNegados.length})
                      </div>
                      <div style={{ padding: '10px 12px' }}>
                        {itensNegados.length === 0 ? (
                          <div style={{ fontSize: '0.82rem', color: '#64748b' }}>Nenhuma pergunta foi marcada como negada neste feedback.</div>
                        ) : (
                          itensNegados.map((item: any, idx: number) => (
                            <div key={`negado-${item.codigo}-${idx}`} style={{ borderBottom: idx < itensNegados.length - 1 ? '1px solid #fee2e2' : 'none', paddingBottom: '8px', marginBottom: '8px' }}>
                              <div style={{ fontSize: '0.78rem', color: '#991b1b', fontWeight: 700 }}>{item.codigo}</div>
                              <div style={{ fontSize: '0.84rem', color: '#0f172a', fontWeight: 700, marginTop: '2px' }}>{item.pergunta || `Pergunta ${item.codigo}`}</div>
                              <div style={{ fontSize: '0.8rem', color: '#334155', marginTop: '4px' }}><strong>Resposta:</strong> {item.resposta_fornecedor || '--'}</div>
                              {item.texto_adicional ? (
                                <div style={{ fontSize: '0.8rem', color: '#7f1d1d', marginTop: '5px' }}><strong>Detalhe enviado:</strong> {item.texto_adicional}</div>
                              ) : null}
                            </div>
                          ))
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              </>
            ) : null}
          </div>
        );

      case 'ranking-fornecedores':
        return (
          <div>
            <h3 className="module-section-title">Ranking de Fornecedores</h3>
            <p className="module-section-subtitle">Veja sua posição com uma leitura clara de desempenho, risco e evolução.</p>
            <div className="module-list" style={{ marginTop: '12px' }}>
              {rankingRows.slice(0, 12).map((row: any, index: number) => {
                const score = Number(row.score_final || 0);
                const category = score >= 70 ? 'Baixo Risco' : score >= 50 ? 'Médio Risco' : 'Alto Risco';
                const tagClass = score >= 70 ? 'tag-green' : score >= 50 ? 'tag-amber' : 'tag-red';
                const rowClass = index === 0 ? 'module-list-item module-list-item-top' : 'module-list-item';
                const isOwnSupplier = Number(row.id_usuario_fornecedor || 0) === Number(userContext.userId || 0);
                const nomeExibicao = canViewSupplierNames
                  ? row.fornecedor || `Fornecedor #${index + 1}`
                  : isOwnSupplier
                    ? 'Você (Anônimo)'
                    : `Fornecedor #${index + 1}`;
                return (
                  <div key={row.id_usuario_fornecedor || row.fornecedor || index} className={rowClass}>
                    <div>
                      <div className="module-list-title">#{index + 1} {nomeExibicao}</div>
                      <div className="module-pill-row">
                        <span className={`module-pill ${tagClass}`}>{category}</span>
                        <span className="module-pill">{canViewSupplierNames ? row.setor || 'Não informado' : 'Setor oculto'}</span>
                        <span className="module-pill">Atualizado em {String(row.data_avaliacao || '--')}</span>
                      </div>
                    </div>
                    <span className="module-pill" style={{ background: '#E81F3E', color: '#fff' }}>{score.toFixed(1)}</span>
                  </div>
                );
              })}
            </div>
          </div>
        );

      default:
        return (
          <div className="module-section">
            <div className="module-list-item" style={{ alignItems: 'flex-start' }}>
              <div>
                <div className="module-list-title">{module.title}</div>
                <div className="module-list-meta">{module.description}</div>
              </div>
            </div>
          </div>
        );
    }
  };

  return (
    <AppShell title={[
      'colaborador-respostas-fornecedor',
      'gestao-questionarios',
      'usuario-management',
      'plano-acao',
      'auditoria-dashboard',
      'ranking-fornecedores',
      'feedback-fornecedor',
      'questionario-fornecedor',
      'fornecedor-plano-acao',
    ].includes(module.id) ? undefined : module.title}>
      <style>{`
        .module-hero {
          background: linear-gradient(135deg, #E81F3E 0%, #C8102E 100%);
          color: #fff;
          border-radius: 24px;
          padding: 18px 20px;
          box-shadow: 0 24px 52px rgba(232, 31, 62, 0.18);
          margin-bottom: 14px;
          display: flex;
          align-items: flex-start;
          justify-content: space-between;
          gap: 16px;
        }
        .module-hero h1 { margin: 2px 0 6px; font-size: 1.62rem; line-height: 1.08; font-weight: 800; }
        .module-hero p { margin: 0; max-width: 760px; font-size: 0.86rem; line-height: 1.48; color: rgba(255,255,255,0.93); }
        .module-summary-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; margin-bottom: 12px; }
        .module-summary-card { background: linear-gradient(180deg, #ffffff 0%, #fff7f8 100%); border-radius: 18px; border: 1px solid #f3d8de; padding: 13px 14px; box-shadow: 0 14px 28px rgba(232,31,62,0.08); }
        .module-summary-label { font-size: 0.74rem; text-transform: uppercase; color: #64748b; font-weight: 800; letter-spacing: 0.04em; margin-bottom: 6px; }
        .module-summary-value { font-size: 1.48rem; font-weight: 800; color: #111827; line-height: 1; }
        .module-summary-hint { margin-top: 6px; color: #6B7280; font-size: 0.82rem; line-height: 1.38; }
        .module-layout { display: grid; grid-template-columns: 1fr; gap: 12px; align-items: start; }
        .module-panel { background: linear-gradient(180deg, #ffffff 0%, #fffafb 100%); border-radius: 22px; border: 1px solid #f0dce2; box-shadow: 0 18px 36px rgba(232,31,62,0.08); padding: 18px; }
        .module-section-title { font-size: 1rem; font-weight: 800; color: #1F1F1F; margin: 0; }
        .module-section-subtitle { margin: 6px 0 0; color: #667085; line-height: 1.45; font-size: 0.86rem; }
        .module-alert { border-radius: 16px; padding: 12px 14px; margin-bottom: 12px; font-size: 0.88rem; line-height: 1.42; }
        .module-alert.error { background: #FEF2F2; border: 1px solid #FECACA; color: #B91C1C; }
        .module-alert.success { background: #F0FDF4; border: 1px solid #BBF7D0; color: #166534; }
        .module-alert.loading { background: #F8FAFC; border: 1px solid #E2E8F0; color: #334155; }
        .module-section { margin-top: 14px; padding-top: 14px; border-top: 1px solid #EEF2F7; }
        .module-section:first-of-type { margin-top: 0; padding-top: 0; border-top: 0; }
        .module-panel input, .module-panel select, .module-panel textarea {
          width: 100%;
          border: 1px solid #e7c9d1;
          border-radius: 14px;
          padding: 10px 12px;
          font-size: 0.88rem;
          background: #ffffff;
          color: #111827;
          outline: none;
          transition: border-color .15s ease, box-shadow .15s ease;
        }
        .module-panel input:focus, .module-panel select:focus, .module-panel textarea:focus {
          border-color: #D91B3A;
          box-shadow: 0 0 0 4px rgba(217,27,58,0.16);
        }
        .module-panel textarea { min-height: 88px; resize: vertical; }
        .module-panel button {
          border: 0;
          border-radius: 14px;
          padding: 10px 12px;
          font-size: 0.86rem;
          font-weight: 800;
          cursor: pointer;
          transition: transform .15s ease, box-shadow .15s ease, background .15s ease;
        }
        .module-panel button:hover { transform: translateY(-1px); }
        .module-panel .rounded-lg.bg-esg-red, .module-panel .bg-esg-red {
          background: linear-gradient(135deg, #E81F3E 0%, #C8102E 100%) !important;
          color: #fff !important;
          box-shadow: 0 12px 24px rgba(232,31,62,0.18);
        }
        .module-panel .border.border-esg-border, .module-panel .rounded-lg.border {
          background: #fff;
          color: #1F2937;
        }
        .module-list, .module-table { display: grid; gap: 10px; }
        .module-list-item { border: 1px solid #f1d7de; border-radius: 14px; padding: 12px 13px; background: linear-gradient(180deg, #fff 0%, #fff6f8 100%); display: flex; align-items: center; justify-content: space-between; gap: 10px; }
        .module-list-item-top { background: linear-gradient(90deg, rgba(232,31,62,0.08), rgba(255,255,255,1)); border-left: 4px solid #E81F3E; }
        .module-list-title { font-weight: 800; color: #111827; font-size: 0.9rem; }
        .module-list-meta { color: #6b3f4b; font-size: 0.76rem; }
        .module-pill-row { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
        .module-pill { border-radius: 999px; padding: 4px 8px; font-size: 0.7rem; font-weight: 800; background: #ffe9ee; color: #8f1730; border: 1px solid #f4c7d3; }
        .module-preview { margin-top: 14px; border-radius: 16px; border: 1px solid #f2d8df; background: #fff9fb; overflow: hidden; }
        .module-preview summary { cursor: pointer; list-style: none; padding: 11px 14px; font-weight: 800; color: #1F2937; }
        .module-preview summary::-webkit-details-marker { display: none; }
        .module-preview pre { margin: 0; padding: 0 14px 14px; max-height: 300px; overflow: auto; font-size: 0.74rem; color: #1F2937; }
        .module-tab-row { display: flex; flex-wrap: wrap; gap: 8px; }
        .module-tab-button { border: 1px solid #f0c8d3; border-radius: 999px; padding: 8px 14px; font-size: 0.82rem; font-weight: 800; background: #fff3f6; color: #9b1c36; cursor: pointer; transition: all .18s ease; }
        .module-tab-button:hover { border-color: #E81F3E; background: #ffe7ee; }
        .module-tab-button.is-active { background: linear-gradient(135deg, #E81F3E 0%, #C8102E 100%); color: #fff; border-color: #C8102E; box-shadow: 0 10px 20px rgba(232,31,62,0.2); }
        @media (max-width: 1100px) { .module-summary-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
        @media (max-width: 780px) { .module-hero { padding: 16px; flex-direction: column; } .module-hero h1 { font-size: 1.42rem; } .module-summary-grid { grid-template-columns: 1fr; } }
      `}</style>

      <div className="module-hero">
        <div>
          <h1>{module.title}</h1>
          <p>{module.description}</p>
        </div>
      </div>

      {summaryCards.length ? (
        <div className="module-summary-grid">
          {summaryCards.map((card: any) => (
            <div key={card.label} className="module-summary-card">
              <div className="module-summary-label">{card.label}</div>
              <div className="module-summary-value">{card.value}</div>
              <div className="module-summary-hint">{card.hint}</div>
            </div>
          ))}
        </div>
      ) : null}

      {loading ? <div className="module-alert loading">Carregando dados do backend...</div> : null}
      {error ? <div className="module-alert error">❌ {error}</div> : null}
      {success ? <div className="module-alert success">✅ {success}</div> : null}

      <div className="module-layout">
        <div className="module-panel">
          {renderModulePrimary()}
        </div>
      </div>
    </AppShell>
  );
}
