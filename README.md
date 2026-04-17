# Plataforma ESG Edenred

Plataforma ESG com frontend em Next.js (Node.js) e backend em FastAPI.

## Arquitetura Atual

- Frontend web: `frontend-react/` (Next.js + TypeScript)
- Backend API: `services/backend/app/api_app.py` (FastAPI)
- Banco: MySQL

## Pre-requisitos

- Python 3.10+
- Node.js 18+
- MySQL 8+

## Execucao Rapida

### 1) Backend

```bash
uvicorn services.backend.app.api_app:app --reload --port 8000
```

Backend: `http://localhost:8000`

### 2) Frontend

```bash
cd frontend-react
npm install
npm run dev
```

Frontend: `http://localhost:3000`

## Execucao Completa no Windows

Use o atalho:

```bat
iniciar_plataforma_esg.bat
```

Esse script abre dois terminais:
- FastAPI na porta 8000
- Next.js na porta 3000

## Estrutura

```text
projeto_esg_python/
|- frontend-react/
|  |- src/
|  |- package.json
|- services/
|  |- backend/
|     |- app/
|        |- api_app.py
|        |- security.py
|        |- db.py
|- database/
|- scripts/
```

## Seguranca

- MFA para fluxos suportados
- RBAC (Admin Master, Gestor, Auditor, Fornecedor)
- Hash de senhas
- Auditoria de eventos

## Publicacao no GitHub (seguranca)

- Nunca publique `.env` com credenciais reais.
- Use `.env.example` como modelo e mantenha os valores reais apenas no ambiente local.
- Chaves e certificados locais ficam fora do versionamento via `.gitignore` raiz.

## O que subir no GitHub

Suba a pasta completa `projeto_esg_python/` (backend, frontend, scripts e docs), com os arquivos de segredos fora do versionamento.

Ja protegido neste projeto:
- `.env` nao sobe (somente `.env.example`).
- chaves/certificados locais nao sobem.
- artefatos locais (`.venv`, cache, build) nao sobem.

## Passo a passo para publicar

No PowerShell, na raiz do projeto:

```powershell
git init
git add .
git status
git commit -m "chore: preparar projeto para publicacao"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/SEU_REPOSITORIO.git
git push -u origin main
```

Se o repositorio remoto ja existir com historico (README inicial no GitHub), rode antes do push:

```powershell
git pull origin main --allow-unrelated-histories
git push -u origin main
```

## LDAP/Kerberos e Docker

Este repositorio contem a integracao de autenticacao LDAP/Kerberos no codigo da aplicacao e nas variaveis de ambiente.
Nao ha, dentro deste repositorio, arquivos `docker-compose.yml`/Dockerfile para subir o servidor LDAP/Kerberos.

Em pratica:
- A aplicacao ESG pode ir para o GitHub agora (recomendado).
- O LDAP/Kerberos deve ser tratado como infraestrutura separada.

Opcoes recomendadas para o LDAP:
- Melhor para producao: usar LDAP corporativo existente (AD/OpenLDAP gerenciado), sem subir um LDAP proprio no repo da app.
- Melhor para laboratorio/demo: manter um projeto separado de infraestrutura Docker (ex.: `ldap_esg`) e versionar em outro repositorio.
- Se quiser tudo junto: incluir a infraestrutura como submodulo Git e documentar como subir os containers.

Quando vale a pena subir LDAP em Docker junto:
- Sim, para ambiente de desenvolvimento, QA e demonstracao reproduzivel.
- Nao, para producao (risco operacional e de seguranca maior do que usar servico corporativo).

## Checklist rapido antes do push

- Confirmar que `.env` nao esta staged (`git status`).
- Confirmar que somente `.env.example` esta versionado.
- Confirmar que nao ha chaves/certs reais staged.
- Rodar backend e frontend localmente uma ultima vez.
- Fazer push para `main`.

## Suporte

Para operacao local, inicie backend e frontend conforme secoes acima.
