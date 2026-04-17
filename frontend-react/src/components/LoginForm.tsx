import { useState } from 'react';

interface LoginFormProps {
  onSubmit: (identificador: string, senha: string) => void;
  loading: boolean;
  error: string;
  userType: 'admin' | 'fornecedor';
  onUserTypeChange: (type: 'admin' | 'fornecedor') => void;
}

export default function LoginForm({
  onSubmit,
  loading,
  error,
  userType,
  onUserTypeChange,
}: LoginFormProps) {
  const [identificador, setIdentificador] = useState('');
  const [senha, setSenha] = useState('');
  const [showPassword, setShowPassword] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!identificador || !senha) {
      alert('Por favor, preencha todos os campos');
      return;
    }
    onSubmit(identificador, senha);
  };

  return (
    <div className="w-full flex flex flex-col h-full">
      {/* Header */}
      <div className="mb-6">
        <h2 className="text-3xl font-bold text-esg-text-dark mb-1">
          Bem-vindo
        </h2>
        <p className="text-sm text-esg-text-muted">Entre com suas credenciais</p>
      </div>

      {/* User Type Selector */}
      <div className="mb-8">
        <p className="text-sm font-semibold text-esg-text-dark mb-3">
          Você é:
        </p>
        <div className="flex gap-4">
          {/* Colaborador Button */}
          <button
            type="button"
            onClick={() => onUserTypeChange('admin')}
            className={`flex-1 px-6 py-3.5 rounded-lg font-semibold text-sm transition-all duration-300 transform hover:scale-105 border-2 flex items-center justify-center gap-2.5 ${
              userType === 'admin'
                ? 'bg-esg-red text-white border-esg-red shadow-xl shadow-esg-red/30'
                : 'bg-white text-esg-text-dark border-gray-200 hover:border-esg-red/30 hover:bg-red-50'
            }`}
          >
            <span className="text-lg">👔</span>
            <span>Colaborador</span>
          </button>

          {/* Fornecedor Button */}
          <button
            type="button"
            onClick={() => onUserTypeChange('fornecedor')}
            className={`flex-1 px-6 py-3.5 rounded-lg font-semibold text-sm transition-all duration-300 transform hover:scale-105 border-2 flex items-center justify-center gap-2.5 ${
              userType === 'fornecedor'
                ? 'bg-esg-red text-white border-esg-red shadow-xl shadow-esg-red/30'
                : 'bg-white text-esg-text-dark border-gray-200 hover:border-esg-red/30 hover:bg-red-50'
            }`}
          >
            <span className="text-lg">🏢</span>
            <span>Fornecedor</span>
          </button>
        </div>
      </div>

      {/* Error Message */}
      {error && (
        <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg">
          <p className="text-sm text-red-700">❌ {error}</p>
        </div>
      )}

      {/* Form */}
      <form onSubmit={handleSubmit} className="space-y-4 flex-1">
        {/* Identificador */}
        <div>
          <label className="block text-sm font-semibold text-esg-text-dark mb-1.5">
            E-mail / Usuário
          </label>
          <input
            type="text"
            value={identificador}
            onChange={(e) => setIdentificador(e.target.value)}
            placeholder="seu@email.com"
            disabled={loading}
            className="w-full px-4 py-2.5 border border-gray-300 rounded-lg text-sm focus:outline-none focus:border-esg-red focus:ring-2 focus:ring-esg-red/20 transition-all disabled:opacity-50"
          />
        </div>

        {/* Senha */}
        <div>
          <label className="block text-sm font-semibold text-esg-text-dark mb-1.5">
            Senha
          </label>
          <p className="text-xs text-esg-text-muted mb-1.5">
            Primeiro acesso: informe aqui o código recebido no e-mail.
          </p>
          <div className="relative">
            <input
              type={showPassword ? 'text' : 'password'}
              value={senha}
              onChange={(e) => setSenha(e.target.value)}
              placeholder="Sua senha"
              disabled={loading}
              className="w-full px-4 py-2.5 border border-gray-300 rounded-lg text-sm focus:outline-none focus:border-esg-red focus:ring-2 focus:ring-esg-red/20 transition-all disabled:opacity-50"
            />
            <button
              type="button"
              onClick={() => setShowPassword(!showPassword)}
              className="absolute right-3 top-3 text-gray-500 hover:text-gray-700 text-sm"
              disabled={loading}
            >
              {showPassword ? '👁️' : '👁️‍🗨️'}
            </button>
          </div>
        </div>

        {/* Submit Button */}
        <button
          type="submit"
          disabled={loading}
          className="w-full py-2.5 mt-4 bg-esg-red text-white font-bold rounded-lg text-sm hover:bg-esg-red-dark transition-all disabled:opacity-50 disabled:cursor-not-allowed shadow-lg hover:shadow-xl"
        >
          {loading ? '🔄 Autenticando...' : 'Entrar'}
        </button>
      </form>

      {/* Footer */}
      <div className="mt-6 pt-4 border-t border-esg-border text-center">
        <p className="text-xs text-esg-text-muted">
          🔐 Ambiente Seguro
        </p>
      </div>
    </div>
  );
}
