import Link from 'next/link';
import { useRouter } from 'next/router';
import { ReactNode, useEffect, useMemo, useState } from 'react';
import { MODULES } from '@/lib/moduleRegistry';

type AppShellProps = {
  children: ReactNode;
  title?: string;
};

export default function AppShell({ children, title }: AppShellProps) {
  const router = useRouter();
  const [userType, setUserType] = useState<'admin' | 'fornecedor'>('admin');
  const [userRole, setUserRole] = useState('');
  const [permissions, setPermissions] = useState<string[]>([]);

  useEffect(() => {
    const stored = localStorage.getItem('userType');
    const rawUser = localStorage.getItem('user');
    if (rawUser) {
      try {
        const parsed = JSON.parse(rawUser);
        setUserRole(String(parsed?.papel || parsed?.nome_papel || '').trim());
        setPermissions(Array.isArray(parsed?.permissoes) ? parsed.permissoes : []);
      } catch {
        setUserRole('');
        setPermissions([]);
      }
    }
    if (stored === 'fornecedor') {
      setUserType('fornecedor');
      return;
    }
    setUserType('admin');
  }, []);

  const modules = useMemo(() => {
    const hasPermission = (perm: string) => permissions.includes(perm);
    const supplierOrder = ['fornecedor-dashboard', 'questionario-fornecedor', 'ranking-fornecedores', 'feedback-fornecedor', 'fornecedor-plano-acao'];

    let allowedIds: string[] = [];
    if (userType === 'fornecedor') {
      allowedIds = supplierOrder;
    } else {
      const isAuditor = userRole === 'Auditor';
      const canViewRanking = hasPermission('ver_ranking_geral') || isAuditor;
      const canViewLogs = hasPermission('ver_logs') || isAuditor;

      if (canViewRanking) {
        allowedIds.push('dashboard', 'ranking-fornecedores');
      }
      if (canViewLogs) {
        allowedIds.push('auditoria-dashboard');
      }
      if (!isAuditor) {
        if (hasPermission('gestao_questionarios')) {
          allowedIds.push('gestao-questionarios');
        }
        if (hasPermission('ver_questionarios_recebidos')) {
          allowedIds.push('colaborador-respostas-fornecedor');
        }
        if (hasPermission('criar_usuario') || hasPermission('gestao_usuarios')) {
          allowedIds.push('usuario-management');
        }
        if (hasPermission('gestao_plano_acao')) {
          allowedIds.push('plano-acao');
        }
      }

      if (!allowedIds.length) {
        allowedIds = ['dashboard'];
      }
    }

    return allowedIds.map((id) => MODULES.find((module) => module.id === id)).filter(Boolean) as typeof MODULES;
  }, [userType, userRole, permissions]);

  const sidebarLabel = (moduleId: string) => {
    if (userType === 'fornecedor') {
      const labels: Record<string, string> = {
        'fornecedor-dashboard': 'Dashboard',
        'questionario-fornecedor': 'Questionário',
        'ranking-fornecedores': 'Ranking',
        'feedback-fornecedor': 'Feedback',
        'fornecedor-plano-acao': 'Plano de Ação',
      };
      return labels[moduleId] || moduleId;
    }

    const labels: Record<string, string> = {
      dashboard: 'Dashboard Geral',
      'ranking-fornecedores': 'Scoreboard Geral',
      'auditoria-dashboard': 'Logs de Auditoria',
      'gestao-questionarios': 'Gestão de Perguntas',
      'colaborador-respostas-fornecedor': 'Questionários Recebidos',
      'usuario-management': 'Gestão de Usuários',
      'plano-acao': 'Plano de Ação',
    };
    return labels[moduleId] || moduleId;
  };

  return (
    <div className="min-h-screen bg-esg-bg flex">
      <aside className="w-[210px] h-screen sticky top-0 bg-black text-white hidden md:flex md:flex-col border-r border-[#141414] overflow-hidden">
        <div className="px-3 pt-4 pb-3 border-b border-white/10">
          <div className="flex items-start gap-2.5">
            <div className="mt-0.5 text-[18px]">🛡️</div>
            <div>
              <h1 className="text-[0.98rem] font-extrabold leading-[1.15]">Portal ESG</h1>
              <p className="text-[0.72rem] font-semibold text-white/80 mt-1">Frontend React - Migracao Completa</p>
            </div>
          </div>
          <p className="mt-2 text-[0.78rem] text-white/70">Olá, {userType === 'fornecedor' ? 'Fornecedor' : 'Usuário'}</p>
        </div>

        <nav className="mt-2 flex-1 overflow-y-auto px-2 py-1 space-y-1 pb-3">
          {modules.map((item) => {
            const active = router.pathname === item.path;
            return (
              <Link
                key={item.id}
                href={item.path}
                className={`flex items-center gap-2 rounded-[10px] px-2.5 py-2 text-[0.82rem] font-medium transition-all border border-transparent ${
                  active ? 'bg-esg-red text-white shadow-[0_8px_18px_rgba(232,31,62,0.24)] border-[#E81F3E]' : 'text-white/85 hover:bg-white/5 hover:border-white/10 hover:text-white'
                }`}
              >
                <span className="text-[0.8rem] leading-none">{item.icon}</span>
                <span>{sidebarLabel(item.id)}</span>
              </Link>
            );
          })}
        </nav>

        <button
          type="button"
          onClick={() => {
            localStorage.removeItem('token');
            localStorage.removeItem('user');
            localStorage.removeItem('isAuthenticated');
            localStorage.removeItem('pendingAuth');
            router.push('/login');
          }}
          className="w-[calc(100%-1rem)] mx-2 mb-3 mt-2 rounded-lg bg-esg-red hover:bg-[#C8102E] text-white text-xs font-semibold py-2.5 border border-[#E81F3E] transition-all shadow-[0_8px_16px_rgba(232,31,62,0.24)] shrink-0"
        >
          Sair
        </button>
      </aside>

      <main className="flex-1 px-4 py-4 md:px-6 md:py-5">
        {title ? (
          <div className="mb-5">
            <h2 className="text-[1.25rem] md:text-[1.55rem] font-extrabold tracking-[-0.02em] text-esg-text-dark">{title}</h2>
          </div>
        ) : null}
        {children}
      </main>
    </div>
  );
}
