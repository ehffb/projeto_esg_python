# 📝 Guia: Atualizar Banco de Dados para Cadastro Completo de Fornecedor

## ⚙️ Pré-requisito

O formulário de criação de fornecedores foi atualizado com novos campos:
- ✅ Razão Social e Nome Fantasia
- ✅ CNPJ
- ✅ Quantos colaboradores?
- ✅ Faturamento médio anual
- ✅ Nome do Contato (Respondente)
- ✅ Cargo ou Função do Contato
- ✅ E-mail Corporativo

Para que esses dados sejam salvos no banco de dados, você precisa atualizar a estrutura da tabela `Usuario_Fornecedor`.

## 🔧 Como Atualizar (3 Opções)

### **Opção 1: Executar Script SQL Direto (Recomendado)**

#### Via MySQL Workbench:
1. Abra MySQL Workbench
2. Pressione `Ctrl+O` e abra o arquivo: `database/migrations/001_add_fornecedor_cadastro_campos.sql`
3. Pressione `Ctrl+Enter` para executar

#### Via Command Line:
```bash
mysql -u seu_usuario -p seu_banco < database/migrations/001_add_fornecedor_cadastro_campos.sql
```

### **Opção 2: Executar via Python Script**

```bash
python scripts/utils/aplicar_migracao.py
```

*(Este script ainda não existe, será criado em breve)*

### **Opção 3: Manualmente no MySQL CLI**

```sql
-- Abrir MySQL
mysql -u seu_usuario -p seu_banco

-- Copiar e colar os comandos abaixo:
ALTER TABLE Usuario_Fornecedor
ADD COLUMN IF NOT EXISTS contato_nome VARCHAR(255),
ADD COLUMN IF NOT EXISTS contato_cargo VARCHAR(150),
ADD COLUMN IF NOT EXISTS num_colaboradores VARCHAR(100),
ADD COLUMN IF NOT EXISTS faturamento_anual VARCHAR(100);

-- Pressionar ENTER
```

## ✅ Validar Atualização

Para confirmar que as colunas foram adicionadas com sucesso:

```sql
DESCRIBE Usuario_Fornecedor;
```

Você deve ver as 4 novas colunas listadas.

## 🚨 Se Houver Erro

Se você tentar criar um fornecedor **sem** executar essa migração, verá a mensagem:

```
⚠️ As colunas de dados cadastrais ainda não foram criadas no banco. 
Entre em contato com o administrador para atualizar a estrutura.
```

Nesse caso:
1. Execute o script SQL acima
2. Tente criar o fornecedor novamente

## 📚 Referência das Colunas

| Coluna | Tipo | Descrição |
|--------|------|-----------|
| `contato_nome` | VARCHAR(255) | Nome completo do responsável |
| `contato_cargo` | VARCHAR(150) | Cargo/função do respondente |
| `num_colaboradores` | VARCHAR(100) | Faixa de colaboradores (ex: "1-10 colaboradores") |
| `faturamento_anual` | VARCHAR(100) | Faixa de faturamento (ex: "R$ 360 mil - R$ 4.8 milhões") |

## 💾 Backup (Importante!)

Antes de fazer alterações no banco:

```sql
-- Fazer backup da tabela
CREATE TABLE Usuario_Fornecedor_backup AS SELECT * FROM Usuario_Fornecedor;

-- Depois execute a migração
```

## 📞 Suporte

Se encontrar problemas:
1. Verifique se tem permissões ALTER TABLE no banco
2. Confirme que está usando o banco de dados correto (`USE seu_banco;`)
3. Execute `SHOW COLUMNS FROM Usuario_Fornecedor;` para ver o estado atual
