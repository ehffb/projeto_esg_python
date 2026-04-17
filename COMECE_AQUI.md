# Comece Aqui

## Passo 1 - Backend

No terminal na raiz do projeto:

```bash
uvicorn services.backend.app.api_app:app --reload --port 8000
```

## Passo 2 - Frontend Node.js

Em outro terminal:

```bash
cd frontend-react
npm install
npm run dev
```

## Passo 3 - Abrir no navegador

Acesse:

- `http://localhost:3000` (frontend)
- `http://localhost:8000/docs` (documentacao da API)

## Atalho Windows

Se preferir, execute:

```bat
iniciar_plataforma_esg.bat
```

Esse atalho inicia backend e frontend automaticamente.
