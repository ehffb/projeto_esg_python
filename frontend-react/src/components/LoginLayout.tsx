import { ReactNode } from 'react';

interface LoginLayoutProps {
  children: ReactNode;
}

export default function LoginLayout({ children }: LoginLayoutProps) {
  return (
    <div className="min-h-screen bg-esg-bg flex items-center justify-center p-6">
      <div className="w-full max-w-5xl">
        <div className="flex flex-col md:flex-row gap-0 bg-white rounded-2xl shadow-2xl overflow-hidden min-h-[550px]">
          {/* Left Panel - Red Brand */}
          <div className="w-full md:w-5/12 bg-gradient-to-br from-esg-red to-esg-red-dark text-white p-10 flex flex-col justify-between">
            {/* Top Content */}
            <div>
              <div className="mb-6">
                <div className="text-4xl mb-4">🛡️</div>
                <h1 className="text-3xl font-bold mb-2">Portal ESG</h1>
                <p className="text-sm font-light leading-relaxed opacity-95">
                  Plataforma de Gestão de Sustentabilidade
                </p>
              </div>
            </div>

            {/* Bottom Features */}
            <div className="space-y-4 text-sm">
              <div className="flex gap-2">
                <div className="text-2xl flex-shrink-0">🔒</div>
                <div>
                  <h3 className="font-bold text-sm mb-1">Autenticação Segura</h3>
                  <p className="text-xs font-light opacity-90">
                    Proteção com criptografia
                  </p>
                </div>
              </div>

              <div className="flex gap-2">
                <div className="text-2xl flex-shrink-0">🛡️</div>
                <div>
                  <h3 className="font-bold text-sm mb-1">Conformidade LGPD</h3>
                  <p className="text-xs font-light opacity-90">
                    Dados protegidos
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* Right Panel - Form */}
          <div className="w-full md:w-7/12 p-10 bg-white overflow-y-auto">
            {children}
          </div>
        </div>
      </div>
    </div>
  );
}
