import { useState } from 'react';
import { useRouter } from 'next/router';
import Link from 'next/link';
import LoginLayout from '@/components/LoginLayout';
import LoginForm from '@/components/LoginForm';
import { createAuditLog, loginRequest, startMfa } from '@/lib/api';

export default function LoginPage() {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [userType, setUserType] = useState<'admin' | 'fornecedor'>('admin');

  const isTimeoutError = (err: any) => {
    const message = String(err?.message || '').toLowerCase();
    return err?.code === 'ECONNABORTED' || message.includes('timeout');
  };

  const withTimeoutRetry = async <T,>(operation: () => Promise<T>): Promise<T> => {
    try {
      return await operation();
    } catch (err: any) {
      if (isTimeoutError(err)) {
        return await operation();
      }
      throw err;
    }
  };

  const handleLogin = async (identificador: string, senha: string) => {
    setLoading(true);
    setError('');
    localStorage.removeItem('pendingAuth');

    try {
      const response = await withTimeoutRetry(() =>
        loginRequest({
          identificador,
          senha,
          tipo_esperado: userType,
        })
      );

      const autenticado = Boolean(response?.autenticado);
      const usuario = response?.user || response?.usuario;
      const token = response?.token || 'legacy-session';

      if (autenticado && usuario) {
        if (response?.mfa_required && response?.mfa_session_id) {
          localStorage.setItem(
            'pendingAuth',
            JSON.stringify({
              user: usuario,
              userType,
              mfaSessionId: response.mfa_session_id,
            })
          );

          void createAuditLog({
            action: 'LOGIN',
            user_id: Number(usuario?.id || usuario?.id_usuario || 0),
            details: `Acesso como ${userType} (MFA servidor)`,
          }).catch((auditErr) => {
            console.warn('Auditoria não registrada:', auditErr);
          });

          router.push('/mfa');
          return;
        }

        const userId = Number(usuario?.id || usuario?.id_usuario || 0);
        const userEmail = String(usuario?.email || identificador || '').trim();
        const mfaStart = await withTimeoutRetry(() =>
          startMfa({
            id_usuario: userId,
            tipo: userType,
            email: userEmail,
          })
        );

        if (!mfaStart?.ok || !mfaStart?.mfa_session_id) {
          setError('Nao foi possivel iniciar a autenticacao multifator.');
          return;
        }

        localStorage.setItem(
          'pendingAuth',
          JSON.stringify({
            token,
            user: usuario,
            userType,
            mfaSessionId: mfaStart.mfa_session_id,
          })
        );
        
        // Registrar auditoria sem bloquear o fluxo de login/MFA.
        void createAuditLog({
          action: 'LOGIN',
          user_id: userId,
          details: `Acesso como ${userType}`,
        }).catch((auditErr) => {
          console.warn('Auditoria não registrada:', auditErr);
        });
        
        router.push('/mfa');
      } else {
        setError(response?.motivo || response?.detail || 'Credenciais inválidas ou perfil sem acesso');
      }
    } catch (err: any) {
      const errorMsg = isTimeoutError(err)
        ? 'Servidor demorou para responder no login. Tente novamente em alguns segundos.'
        : err.response?.data?.detail || 
                       err.response?.data?.motivo ||
                       err.response?.data?.message || 
                       err.message || 
                       'Erro ao conectar com o servidor';
      setError(errorMsg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <LoginLayout>
      <div>
        <LoginForm
          onSubmit={handleLogin}
          loading={loading}
          error={error}
          userType={userType}
          onUserTypeChange={setUserType}
        />
        <div className="mt-4 text-center">
          <Link href="/recuperar-senha" className="text-sm font-semibold text-esg-red hover:text-esg-red-dark">
            Esqueci minha senha
          </Link>
        </div>
      </div>
    </LoginLayout>
  );
}
