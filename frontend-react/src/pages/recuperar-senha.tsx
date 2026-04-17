import { useState } from 'react';
import { useRouter } from 'next/router';
import LoginLayout from '@/components/LoginLayout';
import { passwordResetComplete, passwordResetStart, passwordResetValidate } from '@/lib/api';

type UserType = 'admin' | 'fornecedor';

export default function RecuperarSenhaPage() {
  const router = useRouter();
  const [tipo, setTipo] = useState<UserType>('admin');
  const [email, setEmail] = useState('');
  const [idUsuario, setIdUsuario] = useState<number | null>(null);
  const [codigo, setCodigo] = useState('');
  const [novaSenha, setNovaSenha] = useState('');
  const [confirmarSenha, setConfirmarSenha] = useState('');
  const [etapa, setEtapa] = useState<1 | 2 | 3>(1);
  const [error, setError] = useState('');
  const [info, setInfo] = useState('');
  const [loading, setLoading] = useState(false);

  const iniciar = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setInfo('');
    setLoading(true);
    try {
      const response = await passwordResetStart({ tipo, email });
      setIdUsuario(response?.id_usuario);
      setEtapa(2);
      setInfo('Codigo de recuperacao gerado. Verifique seu e-mail.');
    } catch (err: any) {
      setError(err.response?.data?.detail || err.response?.data?.motivo || 'Erro ao iniciar recuperacao.');
    } finally {
      setLoading(false);
    }
  };

  const validarCodigo = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!idUsuario) {
      setError('Usuario nao identificado para validar codigo.');
      return;
    }
    setError('');
    setInfo('');
    setLoading(true);
    try {
      const response = await passwordResetValidate({
        tipo,
        id_usuario: idUsuario,
        codigo,
      });
      if (response?.ok) {
        setEtapa(3);
        setInfo('Codigo validado. Defina sua nova senha.');
      } else {
        setError(response?.motivo || 'Codigo invalido.');
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || err.response?.data?.motivo || 'Erro ao validar codigo.');
    } finally {
      setLoading(false);
    }
  };

  const concluir = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!idUsuario) {
      setError('Usuario nao identificado para concluir recuperacao.');
      return;
    }
    setError('');
    setInfo('');
    setLoading(true);
    try {
      await passwordResetComplete({
        tipo,
        id_usuario: idUsuario,
        codigo,
        nova_senha: novaSenha,
        confirmar_senha: confirmarSenha,
      });
      setInfo('Senha redefinida com sucesso. Faca login novamente.');
      setTimeout(() => router.push('/login'), 1100);
    } catch (err: any) {
      setError(err.response?.data?.detail || err.response?.data?.motivo || 'Erro ao redefinir senha.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <LoginLayout>
      <div className="w-full max-w-md mx-auto">
        <h2 className="text-3xl font-bold text-esg-text-dark mb-1">Recuperar Senha</h2>
        <p className="text-sm text-esg-text-muted mb-6">Fluxo completo para recuperacao segura de senha.</p>

        <div className="mb-4 flex gap-2">
          <button
            type="button"
            className={`flex-1 py-2 rounded-lg text-sm font-semibold ${tipo === 'admin' ? 'bg-esg-red text-white' : 'bg-gray-100 text-esg-text-dark'}`}
            onClick={() => setTipo('admin')}
            disabled={loading}
          >
            Colaborador
          </button>
          <button
            type="button"
            className={`flex-1 py-2 rounded-lg text-sm font-semibold ${tipo === 'fornecedor' ? 'bg-esg-red text-white' : 'bg-gray-100 text-esg-text-dark'}`}
            onClick={() => setTipo('fornecedor')}
            disabled={loading}
          >
            Fornecedor
          </button>
        </div>

        {error ? <div className="mb-3 p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700">❌ {error}</div> : null}
        {info ? <div className="mb-3 p-3 bg-green-50 border border-green-200 rounded-lg text-sm text-green-700">✅ {info}</div> : null}

        {etapa === 1 ? (
          <form onSubmit={iniciar} className="space-y-4">
            <input
              type="email"
              placeholder="seu@email.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-4 py-2.5 border border-gray-300 rounded-lg text-sm"
              disabled={loading}
            />
            <button type="submit" className="w-full py-2.5 bg-esg-red text-white rounded-lg font-bold" disabled={loading}>
              {loading ? 'Enviando...' : 'Enviar codigo'}
            </button>
          </form>
        ) : null}

        {etapa === 2 ? (
          <form onSubmit={validarCodigo} className="space-y-4">
            <input
              type="text"
              placeholder="Codigo de 6 digitos"
              value={codigo}
              onChange={(e) => setCodigo(e.target.value)}
              className="w-full px-4 py-2.5 border border-gray-300 rounded-lg text-sm"
              disabled={loading}
            />
            <button type="submit" className="w-full py-2.5 bg-esg-red text-white rounded-lg font-bold" disabled={loading}>
              {loading ? 'Validando...' : 'Validar codigo'}
            </button>
          </form>
        ) : null}

        {etapa === 3 ? (
          <form onSubmit={concluir} className="space-y-4">
            <input
              type="password"
              placeholder="Nova senha"
              value={novaSenha}
              onChange={(e) => setNovaSenha(e.target.value)}
              className="w-full px-4 py-2.5 border border-gray-300 rounded-lg text-sm"
              disabled={loading}
            />
            <input
              type="password"
              placeholder="Confirmar nova senha"
              value={confirmarSenha}
              onChange={(e) => setConfirmarSenha(e.target.value)}
              className="w-full px-4 py-2.5 border border-gray-300 rounded-lg text-sm"
              disabled={loading}
            />
            <button type="submit" className="w-full py-2.5 bg-esg-red text-white rounded-lg font-bold" disabled={loading}>
              {loading ? 'Salvando...' : 'Redefinir senha'}
            </button>
          </form>
        ) : null}
      </div>
    </LoginLayout>
  );
}
