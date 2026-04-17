export type ModuleItem = {
  id: string;
  title: string;
  description: string;
  path: string;
  icon: string;
  audience: 'colaborador' | 'fornecedor' | 'comum';
};

export const MODULES: ModuleItem[] = [
  {
    id: 'dashboard',
    title: 'Dashboard Geral',
    description: 'Visao executiva dos principais indicadores ESG.',
    path: '/dashboard',
    icon: '◧',
    audience: 'comum',
  },
  {
    id: 'auditoria-dashboard',
    title: 'Logs de Auditoria',
    description: 'Rastreamento de eventos e conformidade operacional.',
    path: '/auditoria-dashboard',
    icon: '▤',
    audience: 'colaborador',
  },
  {
    id: 'gestao-questionarios',
    title: 'Gestão de Perguntas',
    description: 'Visualizacao, criacao e edicao de perguntas ESG por pilar.',
    path: '/gestao-questionarios',
    icon: '◫',
    audience: 'colaborador',
  },
  {
    id: 'questionario-esg-abas',
    title: 'Questionario ESG (Abas)',
    description: 'Versao por abas para preenchimento segmentado.',
    path: '/questionario-esg-abas',
    icon: '◫',
    audience: 'colaborador',
  },
  {
    id: 'questionario-esg-completo',
    title: 'Questionario ESG Completo',
    description: 'Fluxo completo de avaliacao ESG em uma unica tela.',
    path: '/questionario-esg-completo',
    icon: '◫',
    audience: 'colaborador',
  },
  {
    id: 'colaborador-respostas-fornecedor',
    title: 'Questionarios Recebidos',
    description: 'Analise e validacao das respostas enviadas por fornecedores.',
    path: '/colaborador-respostas-fornecedor',
    icon: '✉',
    audience: 'colaborador',
  },
  {
    id: 'usuario-management',
    title: 'Gestao de Usuarios',
    description: 'Administracao de contas, papeis e permissoes.',
    path: '/usuario-management',
    icon: '◌',
    audience: 'colaborador',
  },
  {
    id: 'plano-acao',
    title: 'Plano de Acao',
    description: 'Registro, acompanhamento e status de iniciativas ESG.',
    path: '/plano-acao',
    icon: '◎',
    audience: 'colaborador',
  },
  {
    id: 'fornecedor-dashboard',
    title: 'Dashboard',
    description: 'Visao principal do fornecedor com score e pendencias.',
    path: '/fornecedor-dashboard',
    icon: '◧',
    audience: 'fornecedor',
  },
  {
    id: 'fornecedor-dashboard-novo',
    title: 'Dashboard Fornecedor (Novo)',
    description: 'Layout evoluido do painel do fornecedor.',
    path: '/fornecedor-dashboard-novo',
    icon: '◧',
    audience: 'fornecedor',
  },
  {
    id: 'questionario-fornecedor',
    title: 'Questionário',
    description: 'Preenchimento de respostas e envio para avaliacao.',
    path: '/questionario-fornecedor',
    icon: '◫',
    audience: 'fornecedor',
  },
  {
    id: 'ranking-fornecedores',
    title: 'Ranking',
    description: 'Classificacao comparativa baseada em score ESG.',
    path: '/ranking-fornecedores',
    icon: '◎',
    audience: 'comum',
  },
  {
    id: 'feedback-fornecedor',
    title: 'Feedback',
    description: 'Historico de retorno e plano de melhoria orientado.',
    path: '/feedback-fornecedor',
    icon: '✉',
    audience: 'fornecedor',
  },
  {
    id: 'fornecedor-plano-acao',
    title: 'Plano de Ação',
    description: 'Planos enviados para sua empresa com protocolo, prazo e resposta formal.',
    path: '/fornecedor-plano-acao',
    icon: '◎',
    audience: 'fornecedor',
  },
];

export function getModuleById(id: string): ModuleItem | undefined {
  return MODULES.find((item) => item.id === id);
}
