# Banco de dados (`monitoramento_metas`)

Este diretório guarda o script **canônico** do MySQL, exportado do modelo Workbench.

- Arquivo: `sql_stagio_2.sql`
- Schema: `monitoramento_metas`
- **Não altere** tabelas, colunas ou chaves. A aplicação se adapta a este arquivo.

## Como criar o schema

No MySQL Workbench ou no cliente `mysql`:

```bash
mysql -u root -p < sql_stagio_2.sql
```

Se o banco já existia sem `nome`/`descricao` em `planejamento_estrategico`:

```bash
mysql -u root -p < alter_planejamento_nome_descricao.sql
```

Ciclos de PDI (tabela `pdi` + `objetivos_estrategicos.id_pdi`) — exceção acordada:

```bash
mysql -u root -p < alter_pdi.sql
```

Isso cria o PDI 2024–2027 e vincula os objetivos já cadastrados a ele.

O dump cria a tabela `planejamento_geral_objetivo`, mas os modelos usam `planejamento_meta`. Em bancos novos, aplique logo após o dump:

```bash
mysql -u root -p < alter_planejamento_meta.sql
```

No Docker, `docker/mysql/init.sh` aplica automaticamente, nesta ordem: `sql_stagio_2.sql`, `alter_planejamento_meta.sql`, `alter_pdi.sql`, `alter_percentual_manual.sql` e `feedback.sql`. (`alter_planejamento_nome_descricao.sql` não entra: o dump já traz essas colunas.) Para um script novo rodar no Docker, acrescente o nome dele na lista de `init.sh`.

## Observações para o ORM (sem mudar o SQL)

- `pessoa.id_unidade` e `planejamento_geral_objetivo.id_unidade` são `INT` **sem** tabela `unidade` e **sem** FK. O código trata como identificador numérico.
- `pessoa_fisica` e `pessoa_juridica` não declaram PRIMARY KEY no dump. O SQLAlchemy usa `pessoa_id` só como identidade do mapeamento; o banco permanece igual.
- `pessoa_login.id_pessoa_login` **não** é `AUTO_INCREMENT`. Quem inserir precisa informar o id.
- A coluna `pessoa_login.senha` (VARCHAR 45) não é usada na autenticação da API. O hash vai em `pessoa.senha_hash`.
