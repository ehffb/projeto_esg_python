import { useRouter } from 'next/router';
import { useEffect, useState } from 'react';
import LoginLayout from '@/components/LoginLayout';
import { verifyMfa } from '@/lib/api';

type PendingAuth = {
  token?: string;
  user: any;
  userType: 'admin' | 'fornecedor';
  mfaSessionId: string;
};

export default function MfaPage() {
  const router = useRouter();
  const [codigo, setCodigo] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [pendingAuth, setPendingAuth] = useState<PendingAuth | null>(null);

  useEffect(() => {
    const raw = localStorage.getItem('pendingAuth');
    if (!raw) {
      router.push('/login');
      return;
    }
    try {
      setPendingAuth(JSON.parse(raw));
    } catch {
      localStorage.removeItem('pendingAuth');
      router.push('/login');
    }
  }, [router]);

  const confirmarMfa = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (!/^\d{6}$/.test(codigo)) {
      setError('Informe o codigo MFA com 6 digitos.');
      return;
    }

    if (!pendingAuth) {
      setError('Sessao MFA invalida. Faca login novamente.');
      return;
    }

    setLoading(true);
    try {
      const mfaResponse = await verifyMfa({
        mfa_session_id: pendingAuth.mfaSessionId,
        codigo,
      });

      if (!mfaResponse?.ok) {
        const motivo = mfaResponse?.motivo || 'codigo_invalido';
        const mapa: Record<string, string> = {
          sessao_invalida: 'Sessao MFA invalida. Faca login novamente.',
          codigo_expirado: 'Codigo expirado. Solicite um novo login.',
          limite_tentativas: 'Limite de tentativas excedido. Faca login novamente.',
          codigo_invalido: 'Codigo incorreto. Tente novamente.',
        };
        setError(mapa[motivo] || 'Falha na validacao MFA.');
        return;
      }

      const user = mfaResponse?.usuario || mfaResponse?.user || pendingAuth.user;
      const userType = (mfaResponse?.tipo || pendingAuth.userType) as 'admin' | 'fornecedor';
      const token = mfaResponse?.token || pendingAuth.token || 'legacy-session';

      localStorage.setItem('token', token);
      if (user?.force_password_change) {
        router.push('/primeiro-acesso?from=login');
        return;
      }

      localStorage.setItem('user', JSON.stringify(user));
      localStorage.setItem('userType', userType);
      localStorage.setItem('isAuthenticated', 'true');
      localStorage.removeItem('pendingAuth');

      router.push(userType === 'fornecedor' ? '/fornecedor-dashboard' : '/dashboard');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Erro ao validar MFA.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <LoginLayout>
      <div className="w-full max-w-md mx-auto">
        <h2 className="text-3xl font-bold text-esg-text-dark mb-1">Autenticacao Multifator</h2>
        <p className="text-sm text-esg-text-muted mb-6">Digite o codigo de 6 digitos enviado para seu e-mail.</p>

        {error ? (
          <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700">❌ {error}</div>
        ) : null}

        <form onSubmit={confirmarMfa} className="space-y-4">
          <div>
            <label className="block text-sm font-semibold text-esg-text-dark mb-1.5">Codigo MFA</label>
            <input
              type="text"
              maxLength={6}
              value={codigo}
              onChange={(e) => setCodigo(e.target.value.replace(/\D/g, ''))}
              className="w-full px-4 py-2.5 border border-gray-300 rounded-lg text-sm tracking-[0.4em] font-bold text-center focus:outline-none focus:border-esg-red focus:ring-2 focus:ring-esg-red/20"
              placeholder="000000"
              disabled={loading}
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 bg-esg-red text-white font-bold rounded-lg text-sm hover:bg-esg-red-dark transition-all disabled:opacity-50"
          >
            {loading ? 'Validando...' : 'Validar e Entrar'}
          </button>

          <button
            type="button"
            onClick={() => {
              localStorage.removeItem('pendingAuth');
              router.push('/login');
            }}
            className="w-full py-2.5 border border-esg-border text-esg-text-dark font-semibold rounded-lg text-sm hover:bg-esg-bg transition-all"
            disabled={loading}
          >
            Voltar ao login
          </button>
        </form>
      </div>
    </LoginLayout>
  );
}
