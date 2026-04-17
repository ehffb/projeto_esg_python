# Backend Service (FastAPI)

Esta pasta representa o backend ativo do projeto.

Estado atual:
- A API roda em `services/backend/app/api_app.py`.
- Cliente HTTP usado pelo frontend roda em `services/backend/app/api_client.py`.
- A pasta `backend/` foi mantida com wrappers de compatibilidade.

Migracao recomendada (sem quebra):
1. Manter wrappers temporarios em `backend/` importando da nova localizacao.
2. Atualizar scripts e CI para caminhos `services/backend/app`.
3. Rodar smoke test E2E completo.
4. Remover wrappers legados quando o checklist estiver 100% validado.
