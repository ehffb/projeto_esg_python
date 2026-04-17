# Relatorio IAM - Plataforma ESG

Data: 2026-04-01
Escopo: Validacao de Gerenciamento de Identidade e Acesso (LDAP3, Kerberos, TGT, RBAC e validacao no backend).

## 1. Objetivo
Documentar como o fluxo de autenticacao/autorizacao funciona na plataforma e como verificar, em execucao real, que cada camada esta operando.

## 2. Fluxo padrao esperado
1. Usuario envia login e senha na aplicacao.
2. Aplicacao autentica no Kerberos e exige emissao de TGT.
3. Aplicacao consulta LDAP para carregar/confirmar identidade do usuario.
4. Aplicacao verifica se o usuario existe no backend (MySQL).
5. Aplicacao aplica RBAC e libera apenas permissoes do papel.

## 3. Evidencias de implementacao no codigo
- Ordem de autenticacao corporativa antes da consulta no backend em frontend-react/src/pages/login.tsx.
- Fluxo Kerberos + LDAP implementado em services/backend/app/enterprise_auth.py.
- RBAC por papel em services/backend/app/rbac.py.

## 4. Evidencias de execucao coletadas
### 4.1 Stack IAM ativo (Docker)
Resultado observado:
- esg_ldap: Up
- esg_kdc: Up
- esg_kerberos_client: Up
- esg_phpldapadmin: Up

### 4.2 LDAP funcionando (consulta de usuario)
Consulta executada no container LDAP retornou:
- dn: uid=admin,ou=People,dc=suaempresa,dc=local
- uid: admin
- mail: admin@edenred.com

### 4.3 Kerberos funcionando (TGT emitido)
Teste executado no cliente Kerberos com kinit/klist retornou TGT valido:
- Default principal: admin.edenred@SUAEMPRESA.LOCAL
- Service principal: krbtgt/SUAEMPRESA.LOCAL@SUAEMPRESA.LOCAL
- Ticket cache ativo

### 4.4 Fluxo corporativo da aplicacao
Teste de authenticate_enterprise_user:
- admin@edenred.com -> True, Kerberos + LDAP concluidos com sucesso.
- contato@verde.com -> False, falha na autenticacao Kerberos (sem principal correspondente).

### 4.5 Verificacao de existencia no backend
Consulta em MySQL confirmou existencia:
- Usuario_Colaborador: admin@edenred.com existe.
- Usuario_Fornecedor: contato@verde.com existe.

### 4.6 RBAC validado
Para admin@edenred.com:
- Papel: Admin Master
- Permissoes retornadas: criar_usuario, ver_logs, ver_ranking_geral

## 5. Comandos de verificacao (runbook)
Executar na maquina host (PowerShell):

### 5.1 Verificar containers
```powershell
Set-Location 'C:\caminho\para\ldap_esg'
docker compose ps
```

### 5.2 Verificar LDAP (usuario existe)
```powershell
# Substitua `SENHA_LDAP_ADMIN` pela senha real do ambiente local (não comitar).
docker exec esg_ldap ldapsearch -x -LLL -H ldap://localhost:389 -D 'cn=admin,dc=suaempresa,dc=local' -w SENHA_LDAP_ADMIN -b 'dc=suaempresa,dc=local' '(mail=admin@edenred.com)' dn uid mail
```

### 5.3 Verificar Kerberos/TGT
```powershell
docker exec esg_kerberos_client sh -lc "kdestroy >/dev/null 2>&1 || true; printf 'SENHA_DO_PRINCIPAL\n' | kinit admin.edenred@SUAEMPRESA.LOCAL && klist"
```

### 5.4 Verificar autenticao corporativa da app
```powershell
Set-Location 'C:\caminho\para\projeto_esg_python'
c:/caminho/para/projeto_esg_python/.venv/Scripts/python.exe -c "from backend.enterprise_auth import authenticate_enterprise_user; print(authenticate_enterprise_user('admin@edenred.com','SENHA_DO_PRINCIPAL'))"
```

### 5.5 Verificar existencia no backend e RBAC
```powershell
Set-Location 'C:\caminho\para\projeto_esg_python'
c:/caminho/para/projeto_esg_python/.venv/Scripts/python.exe -c "from backend.db import get_db_connection; from backend.rbac import obter_permissoes_usuario, obter_nome_papel; conn=get_db_connection(); cur=conn.cursor(dictionary=True); cur.execute(\"SELECT id_usuario FROM Usuario_Colaborador WHERE LOWER(email)=LOWER(%s)\", ('admin@edenred.com',)); u=cur.fetchone(); print(u); print(obter_nome_papel(u['id_usuario'])); print(obter_permissoes_usuario(u['id_usuario'],'colaborador')); cur.close(); conn.close()"
```

## 6. Conclusao
Status geral: Parcialmente aprovado com fluxo corporativo funcional para usuarios com principal Kerberos provisionado.

- LDAP: OK
- Kerberos (kinit/klist e TGT): OK
- Integracao Kerberos + LDAP na aplicacao: OK para usuario com principal
- Verificacao de existencia no backend: OK
- RBAC: OK

Pendencia para fechamento completo:
- Provisionar principals Kerberos para todos os usuarios que devem usar o fluxo corporativo (ex.: fornecedores), mantendo sincronismo com LDAP e backend.

## 7. Recomendacoes de seguranca
1. Nao manter senha de teste em producao.
2. Eliminar fallback inseguro para LDAP sem TLS fora de ambiente local.
3. Registrar auditoria com correlacao do principal Kerberos e id do usuario backend.
4. Formalizar processo de onboarding: criar principal Kerberos + entrada LDAP + usuario backend no mesmo fluxo transacional.

## 8. Implementacao OAuth/OIDC (Seguranca)
Foi implementada autenticacao SSO corporativa baseada em OAuth 2.0 + OpenID Connect com foco em hardening.

### 8.1 Itens de seguranca implementados
1. Authorization Code Flow (response_type=code).
2. PKCE S256 habilitado por padrao.
3. Protecao anti-CSRF com state aleatorio por sessao.
4. Protecao anti-replay com nonce validado no ID Token.
5. Validacao criptografica do ID Token com JWKS do provedor.
6. Validacao de issuer e audience esperados.
7. Validacao de exp/iat e assinatura do token.
8. Verificacao opcional de email_verified no token.
9. Timeout de fluxo OAuth (janela curta de 5 minutos).
10. Limpeza de segredos temporarios da sessao apos callback.
11. TLS verification configuravel (producao: obrigatorio true).
12. Regra de usuario local obrigatorio para manter RBAC e governanca interna.
13. MFA local opcional quando nao confiar no MFA do IdP.

### 8.2 Arquivos alterados para OAuth
- services/backend/app/oauth_auth.py: modulo dedicado de fluxo OIDC seguro.
- frontend-react/src/pages/login.tsx: botao SSO, processamento de callback e mapeamento para usuario local/RBAC.
- config.py: bloco OAUTH_CONFIG com controles de seguranca.
- .env: parametros de configuracao OAuth/OIDC.
- requirements.txt: requests e PyJWT[crypto].

### 8.3 Variaveis de seguranca adicionadas
- OAUTH_ENABLED
- OAUTH_ISSUER / OAUTH_METADATA_URL
- OAUTH_CLIENT_ID / OAUTH_CLIENT_SECRET
- OAUTH_REDIRECT_URI
- OAUTH_SCOPE
- OAUTH_REQUIRE_PKCE
- OAUTH_VALIDATE_TLS
- OAUTH_EXPECTED_AUDIENCE
- OAUTH_FORCE_EMAIL_VERIFIED
- OAUTH_REQUIRE_LOCAL_USER
- OAUTH_TRUST_IDP_MFA

### 8.4 Comportamento de autorizacao apos OAuth
1. Usuario autentica no provedor SSO.
2. Aplicacao valida o ID Token (assinatura + claims obrigatorias).
3. Aplicacao busca o usuario no backend local por e-mail.
4. RBAC local continua sendo a fonte de permissao/menu.
5. Sem usuario local, acesso negado (controle explicito de governanca).
