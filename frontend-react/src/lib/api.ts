import axios from 'axios';

const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_BASE_URL || '/api-proxy',
  timeout: 30000,
});

api.interceptors.request.use((config) => {
  if (typeof window !== 'undefined') {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers = config.headers || {};
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

export type UserType = 'admin' | 'fornecedor';

export async function loginRequest(payload: { identificador: string; senha: string; tipo_esperado: UserType }) {
  const response = await api.post('/auth/login', payload, { timeout: 60000 });
  return response.data;
}

export async function startMfa(payload: { id_usuario: number; tipo: UserType; email: string }) {
  const response = await api.post('/auth/mfa/start', payload, { timeout: 60000 });
  return response.data;
}

export async function verifyMfa(payload: { mfa_session_id: string; codigo: string }) {
  const response = await api.post('/auth/mfa/verify', payload);
  return response.data;
}

export async function createAuditLog(payload: { action: string; user_id?: number; details?: string }) {
  const response = await api.post('/audit/log', payload);
  return response.data;
}

export async function getAuditLogs(limit = 200) {
  const response = await api.get('/audit/logs', { params: { limit } });
  return response.data;
}

export async function firstAccess(payload: {
  id_usuario: number;
  tipo: UserType;
  nova_senha: string;
  confirmar_senha: string;
}) {
  const response = await api.post('/auth/first-access', payload);
  return response.data;
}

export async function firstAccessStart(payload: { tipo: UserType; email: string }) {
  const response = await api.post('/auth/first-access/start', payload);
  return response.data;
}

export async function firstAccessValidate(payload: { tipo: UserType; id_usuario: number; codigo: string }) {
  const response = await api.post('/auth/first-access/validate', payload);
  return response.data;
}

export async function firstAccessComplete(payload: {
  tipo: UserType;
  id_usuario: number;
  codigo: string;
  nova_senha: string;
  confirmar_senha: string;
}) {
  const response = await api.post('/auth/first-access/complete', payload);
  return response.data;
}

export async function passwordResetStart(payload: { tipo: UserType; email: string }) {
  const response = await api.post('/auth/password-reset/start', payload);
  return response.data;
}

export async function passwordResetValidate(payload: { tipo: UserType; id_usuario: number; codigo: string }) {
  const response = await api.post('/auth/password-reset/validate', payload);
  return response.data;
}

export async function passwordResetComplete(payload: {
  tipo: UserType;
  id_usuario: number;
  codigo: string;
  nova_senha: string;
  confirmar_senha: string;
}) {
  const response = await api.post('/auth/password-reset/complete', payload);
  return response.data;
}

export async function getUsers() {
  const response = await api.get('/users');
  return response.data;
}

export async function createUser(payload: {
  tipo: 'colaborador' | 'fornecedor';
  nome: string;
  email: string;
  documento: string;
  papel?: string;
  setor?: string;
  nome_contato?: string;
  cargo?: string;
  num_colaboradores?: string;
  faturamento_anual?: string;
}) {
  const response = await api.post('/users', payload);
  return response.data;
}

export async function deleteUser(email: string) {
  const response = await api.delete('/users', { params: { email } });
  return response.data;
}

export async function getMetrics() {
  const response = await api.get('/reports/metrics');
  return response.data;
}

export async function getRanking() {
  const response = await api.get('/reports/ranking');
  return response.data;
}

export async function getPerguntasPersonalizadas(idFornecedor: number) {
  const response = await api.get(`/questionarios/perguntas-personalizadas/${idFornecedor}`);
  return response.data;
}

export async function getQuestionarioProgresso(idFornecedor: number) {
  const response = await api.get(`/questionarios/progresso/${idFornecedor}`);
  return response.data;
}

export async function saveQuestionarioProgresso(payload: {
  id_fornecedor: number;
  respostas_atuais: Record<string, unknown>;
  enviado_final?: boolean;
}) {
  const response = await api.post('/questionarios/progresso', payload);
  return response.data;
}

export async function getQuestionarioStatusEnvio(idFornecedor: number) {
  const response = await api.get(`/questionarios/status-envio/${idFornecedor}`);
  return response.data;
}

export async function getFornecedoresGestao() {
  const response = await api.get('/questionarios/gestao/fornecedores');
  return response.data;
}

export async function createPerguntaGestao(payload: {
  texto: string;
  pilar: string;
  peso: string;
  destinatarios: number[];
  id_usuario?: number;
  permite_texto?: boolean;
  permite_anexo?: boolean;
}) {
  const response = await api.post('/questionarios/gestao/perguntas', payload);
  return response.data;
}

export async function updatePerguntaGestao(
  idPergunta: number,
  payload: {
    texto: string;
    pilar: string;
    peso: string;
    destinatarios: number[];
    id_usuario?: number;
    permite_texto?: boolean;
    permite_anexo?: boolean;
  }
) {
  const response = await api.put(`/questionarios/gestao/perguntas/${idPergunta}`, payload);
  return response.data;
}

export async function getPerguntasGestao() {
  const response = await api.get('/questionarios/gestao/perguntas');
  return response.data;
}

export async function deletePerguntaGestao(idPergunta: number) {
  const response = await api.delete(`/questionarios/gestao/perguntas/${idPergunta}`);
  return response.data;
}

export async function getFornecedoresDaPergunta(idPergunta: number) {
  const response = await api.get(`/questionarios/gestao/perguntas/${idPergunta}/fornecedores`);
  return response.data;
}

export async function getFeedbackFornecedor(idFornecedor: number, protocolo?: string) {
  const response = await api.get(`/fornecedor/feedback/${idFornecedor}`, { params: protocolo ? { protocolo } : {} });
  return response.data;
}

export async function markFeedbackAsRead(idFeedback: number) {
  const response = await api.post(`/fornecedor/feedback/${idFeedback}/marcar-lido`);
  return response.data;
}

export async function createPlanoAcao(payload: {
  fornecedor_email: string;
  pilar_esg: string;
  prioridade: string;
  data_prazo: string;
  descricao: string;
  acoes_recomendadas: string;
  id_colaborador_criador?: number;
}) {
  const response = await api.post('/planos-acao', payload);
  return response.data;
}

export async function getPlanosAcao(idFornecedor?: number) {
  const response = await api.get('/planos-acao', { params: idFornecedor ? { id_fornecedor: idFornecedor } : {} });
  return response.data;
}

export async function updatePlanoAcaoStatus(payload: { id_plano: number; status: 'ativo' | 'respondido' | 'inativo' | 'nao_respondido' | 'finalizado' | 'deletado'; id_colaborador?: number }) {
  const response = await api.patch(`/planos-acao/${payload.id_plano}/status`, {
    status: payload.status,
    id_colaborador: payload.id_colaborador,
  });
  return response.data;
}

export async function responderPlanoAcaoFornecedor(payload: { id_plano: number; resposta_fornecedor: string; id_fornecedor?: number }) {
  const response = await api.post(`/planos-acao/${payload.id_plano}/responder`, {
    resposta_fornecedor: payload.resposta_fornecedor,
    id_fornecedor: payload.id_fornecedor,
  });
  return response.data;
}

export async function getAvaliacoesColaborador(idGestor: number) {
  const response = await api.get('/colaborador/avaliacoes', { params: { id_gestor: idGestor } });
  return response.data;
}

export async function getDetalhesAvaliacao(idAvaliacao: number) {
  const response = await api.get(`/colaborador/avaliacoes/${idAvaliacao}/detalhes`);
  return response.data;
}

export async function getFeedbackHistoricoColaborador(idGestor: number, protocolo?: string) {
  const response = await api.get('/colaborador/feedback/historico', {
    params: protocolo ? { id_gestor: idGestor, protocolo } : { id_gestor: idGestor },
  });
  return response.data;
}

export async function saveFeedbackColaborador(payload: {
  id_fornecedor: number;
  id_gestor: number;
  feedback_e?: string;
  feedback_s?: string;
  feedback_g?: string;
  feedback_geral?: string;
  recomendacoes?: string;
  avaliacao_respostas?: Record<string, string>;
  status: 'rascunho' | 'enviado' | 'lido';
}) {
  const response = await api.post('/colaborador/feedback', payload);
  return response.data;
}

export async function submitQuestionario(payload: {
  id_fornecedor: number;
  resultado: Record<string, unknown>;
  respostas: Record<string, unknown>;
  respostas_questao: Record<string, unknown>;
  respostas_personalizadas: Record<string, unknown>;
  anexos?: unknown[];
}) {
  const response = await api.post('/questionarios/submeter', payload);
  return response.data;
}
