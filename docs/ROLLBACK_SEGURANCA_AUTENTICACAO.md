# Rollback das melhorias de autenticacao

Este documento descreve como voltar rapidamente para o comportamento anterior,
sem reverter codigo.

## Objetivo

As melhorias implementadas foram:

1. Token JWT para fornecedor somente apos MFA validado no backend.
2. Protecao anti-abuso por IP (rate/lock temporario por falhas).
3. Endurecimento de `SECRET_KEY` (sem fallback inseguro por padrao).

## Rollback completo (modo legado)

Defina no ambiente:

- `AUTH_ROLLBACK_LEGACY=true`
- `AUTH_ALLOW_INSECURE_SECRET_FALLBACK=true`
- `AUTH_ALLOW_WEAK_SECRET_KEY=true`

E reinicie o backend.

Efeito:

- Desativa MFA obrigatorio no backend para fornecedor (volta ao fluxo legado).
- Desativa protecao por IP.
- Restaura lock de conta no limite legado (3 tentativas).
- Permite fallback inseguro da `SECRET_KEY` (nao recomendado em producao).

## Rollback parcial por controle

### 1) Voltar apenas MFA obrigatorio do fornecedor

- `AUTH_REQUIRE_MFA_FOR_FORNECEDOR=false`

### 2) Voltar apenas protecao por IP

- `AUTH_ENABLE_IP_RISK_GUARD=false`

### 3) Ajustar lock de conta para legado

- `AUTH_LOCKOUT_MAX_ATTEMPTS=3`
- `AUTH_LOCKOUT_BLOQUEIO_MINUTOS=20`

### 4) Permitir fallback inseguro de SECRET_KEY (somente emergencia)

- `AUTH_ALLOW_INSECURE_SECRET_FALLBACK=true`
- `AUTH_ALLOW_WEAK_SECRET_KEY=true`

## Configuracao recomendada (segura)

- `AUTH_ROLLBACK_LEGACY=false`
- `AUTH_REQUIRE_MFA_FOR_FORNECEDOR=true`
- `AUTH_ENABLE_IP_RISK_GUARD=true`
- `AUTH_LOCKOUT_MAX_ATTEMPTS=5`
- `AUTH_LOCKOUT_BLOQUEIO_MINUTOS=20`
- `AUTH_IP_FAIL_WINDOW_SECONDS=300`
- `AUTH_IP_MAX_FAILS=12`
- `AUTH_IP_BLOCK_SECONDS=300`
- `AUTH_ALLOW_INSECURE_SECRET_FALLBACK=false`
- `AUTH_ALLOW_WEAK_SECRET_KEY=false`

## Observacao

Em ambiente de producao, sempre defina `SECRET_KEY` forte (>= 32 chars) e unica.
