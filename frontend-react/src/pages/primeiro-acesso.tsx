import { useRouter } from 'next/router';
import { useEffect, useState } from 'react';
import LoginLayout from '@/components/LoginLayout';
import { firstAccess, firstAccessComplete, firstAccessStart, firstAccessValidate } from '@/lib/api';

type UserType = 'admin' | 'fornecedor';

export default function PrimeiroAcessoPage() {
  const router = useRouter();
  const [tipo, setTipo] = useState<UserType>('admin');
  const [email, setEmail] = useState('');
  const [idUsuario, setIdUsuario] = useState<number | null>(null);
  const [codigo, setCodigo] = useState('');
  const [novaSenha, setNovaSenha] = useState('');
  const [confirmarSenha, setConfirmarSenha] = useState('');
  const [etapa, setEtapa] = useState<1 | 2 | 3>(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [info, setInfo] = useState('');
  const [fluxoPosLogin, setFluxoPosLogin] = useState(false);

  useEffect(() => {
    const rawPending = typeof window !== 'undefined' ? localStorage.getItem('pendingAuth') : null;
    if (!rawPending) return;

    try {
      const pending = JSON.parse(rawPending);
      const forcePasswordChange = Boolean(pending?.user?.force_password_change);
      if (!forcePasswordChange) return;

      setFluxoPosLogin(true);
      setTipo(pending?.userType === 'fornecedor' ? 'fornecedor' : 'admin');
      setEmail(String(pending?.user?.email || ''));
      setIdUsuario(Number(pending?.user?.id || pending?.user?.id_usuario || 0));
      setEtapa(3);
      setInfo('Defina sua nova senha para concluir o primeiro acesso.');
    } catch {
      setFluxoPosLogin(false);
    }
  }, []);

  const iniciar = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setInfo('');

    if (!email.trim()) {
      setError('Informe o e-mail cadastrado.');
      return;
    }

    setLoading(true);
    try {
      const response = await firstAccessStart({ tipo, email: email.trim() });
      setIdUsuario(Number(response?.id_usuario));
      setEtapa(2);
      setInfo('Código de primeiro acesso enviado para seu e-mail.');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Não foi possível enviar o código.');
    } finally {
      setLoading(false);
    }
  };

  const validarCodigo = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setInfo('');

    if (!idUsuario) {
      setError('Usuário não identificado para validar código.');
      return;
    }

    if (!/^\d{6}$/.test(codigo)) {
      setError('Informe o código com 6 dígitos.');
      return;
    }

    setLoading(true);
    try {
      const response = await firstAccessValidate({ tipo, id_usuario: idUsuario, codigo });
      if (response?.ok) {
        setEtapa(3);
        setInfo('Código validado. Agora defina sua nova senha.');
      } else {
        const motivo = response?.motivo || 'codigo_invalido';
        const mapa: Record<string, string> = {
          codigo_invalido: 'Código inválido.',
          codigo_expirado: 'Código expirado.',
          primeiro_acesso_ja_concluido: 'Primeiro acesso já foi concluído para este usuário.',
        };
        setError(mapa[motivo] || 'Não foi possível validar o código.');
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Erro ao validar código.');
    } finally {
      setLoading(false);
    }
  };

  const concluir = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setInfo('');

    if (!idUsuario) {
      setError('Usuário não identificado para concluir primeiro acesso.');
      return;
    }

    if (!novaSenha || !confirmarSenha) {
      setError('Preencha os dois campos de senha.');
      return;
    }

    setLoading(true);
    try {
      if (fluxoPosLogin) {
        await firstAccess({
          tipo,
          id_usuario: idUsuario,
          nova_senha: novaSenha,
          confirmar_senha: confirmarSenha,
        });

        const rawPending = localStorage.getItem('pendingAuth');
        if (rawPending) {
          const pending = JSON.parse(rawPending);
          localStorage.setItem('token', pending?.token || 'legacy-session');
          localStorage.setItem('user', JSON.stringify({ ...(pending?.user || {}), force_password_change: false }));
          localStorage.setItem('userType', pending?.userType || tipo);
          localStorage.setItem('isAuthenticated', 'true');
          localStorage.removeItem('pendingAuth');
        }

        setInfo('Senha criada com sucesso. Redirecionando...');
        setTimeout(() => router.push('/dashboard'), 800);
      } else {
        await firstAccessComplete({
          tipo,
          id_usuario: idUsuario,
          codigo,
          nova_senha: novaSenha,
          confirmar_senha: confirmarSenha,
        });
        setInfo('Senha criada com sucesso. Faça login com sua nova senha.');
        setTimeout(() => router.push('/login'), 1000);
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Não foi possível concluir primeiro acesso.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <LoginLayout>
      <div className="w-full max-w-md mx-auto">
        <h2 className="text-3xl font-bold text-esg-text-dark mb-1">Primeiro Acesso</h2>
        <p className="text-sm text-esg-text-muted mb-6">
          {fluxoPosLogin ? 'Crie sua nova senha para finalizar o primeiro acesso.' : 'Informe e-mail + código e crie sua nova senha.'}
        </p>

        <div className="mb-4 flex gap-2">
          <button
            type="button"
            className={`flex-1 py-2 rounded-lg text-sm font-semibold ${tipo === 'admin' ? 'bg-esg-red text-white' : 'bg-gray-100 text-esg-text-dark'}`}
            onClick={() => setTipo('admin')}
            disabled={loading || fluxoPosLogin}
          >
            Colaborador
          </button>
          <button
            type="button"
            className={`flex-1 py-2 rounded-lg text-sm font-semibold ${tipo === 'fornecedor' ? 'bg-esg-red text-white' : 'bg-gray-100 text-esg-text-dark'}`}
            onClick={() => setTipo('fornecedor')}
            disabled={loading || fluxoPosLogin}
          >
            Fornecedor
          </button>
        </div>

        {error ? (
          <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700">❌ {error}</div>
        ) : null}
        {info ? (
          <div className="mb-4 p-3 bg-green-50 border border-green-200 rounded-lg text-sm text-green-700">✅ {info}</div>
        ) : null}

        {etapa === 1 && !fluxoPosLogin ? (
          <form onSubmit={iniciar} className="space-y-4">
            <div>
              <label className="block text-sm font-semibold text-esg-text-dark mb-1.5">E-mail cadastrado</label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full px-4 py-2.5 border border-gray-300 rounded-lg text-sm"
                placeholder="seu@email.com"
                disabled={loading}
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 bg-esg-red text-white font-bold rounded-lg text-sm hover:bg-esg-red-dark transition-all disabled:opacity-50"
            >
              {loading ? 'Enviando código...' : 'Enviar código de primeiro acesso'}
            </button>
          </form>
        ) : null}

        {etapa === 2 && !fluxoPosLogin ? (
          <form onSubmit={validarCodigo} className="space-y-4">
            <div>
              <label className="block text-sm font-semibold text-esg-text-dark mb-1.5">Código de primeiro acesso</label>
              <input
                type="text"
                maxLength={6}
                value={codigo}
                onChange={(e) => setCodigo(e.target.value.replace(/\D/g, ''))}
                className="w-full px-4 py-2.5 border border-gray-300 rounded-lg text-sm tracking-[0.3em] font-bold text-center"
                placeholder="000000"
                disabled={loading}
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 bg-esg-red text-white font-bold rounded-lg text-sm hover:bg-esg-red-dark transition-all disabled:opacity-50"
            >
              {loading ? 'Validando...' : 'Validar código'}
            </button>
          </form>
        ) : null}

        {etapa === 3 ? (
        <form onSubmit={concluir} className="space-y-4">
          <div>
            <label className="block text-sm font-semibold text-esg-text-dark mb-1.5">Nova senha</label>
            <input
              type="password"
              value={novaSenha}
              onChange={(e) => setNovaSenha(e.target.value)}
              className="w-full px-4 py-2.5 border border-gray-300 rounded-lg text-sm"
              disabled={loading}
            />
          </div>
          <div>
            <label className="block text-sm font-semibold text-esg-text-dark mb-1.5">Confirmar senha</label>
            <input
              type="password"
              value={confirmarSenha}
              onChange={(e) => setConfirmarSenha(e.target.value)}
              className="w-full px-4 py-2.5 border border-gray-300 rounded-lg text-sm"
              disabled={loading}
            />
          </div>

          <div className="p-3 rounded-lg bg-gray-50 border border-gray-200 text-xs text-esg-text-muted leading-5">
            <div className="font-semibold text-esg-text-dark mb-1">Requisitos da senha:</div>
            <div>• Mínimo 12 caracteres</div>
            <div>• Pelo menos 1 letra maiúscula</div>
            <div>• Pelo menos 1 número</div>
            <div>• Pelo menos 1 símbolo</div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 bg-esg-red text-white font-bold rounded-lg text-sm hover:bg-esg-red-dark transition-all disabled:opacity-50"
          >
            {loading ? 'Salvando...' : 'Concluir primeiro acesso'}
          </button>
        </form>
        ) : null}
      </div>
    </LoginLayout>
  );
}
