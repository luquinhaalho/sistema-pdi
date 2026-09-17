# Sistema de Gerenciamento e Monitoramento de PDI

Sistema de TCC para acompanhamento do Plano de Desenvolvimento Institucional: cadastro de objetivos, metas e indicadores, lançamento de execução com evidências, autenticação JWT e controle de perfil (RBAC).

## Fonte da verdade do banco

O esquema MySQL está em `database/sql_stagio_2.sql`, gerado a partir do modelo Workbench (`banco_estagio_2.mwb`). **A estrutura do banco não é alterada pelo código da aplicação.** Os modelos SQLAlchemy em `backend/app/models` mapeiam as tabelas exatamente como estão no SQL.

Scripts ETL antigos (`padronizador.py`, `popular.py`) foram **descartados** nesta versão. Um ETL novo, alinhado a este esquema, será feito em etapa posterior (`scripts_etl/`).

## Stack

| Camada | Tecnologia |
|---|---|
| API | FastAPI + Pydantic |
| ORM | SQLAlchemy 2.x |
| Banco | MySQL (`monitoramento_metas`) |
| Auth | JWT + RBAC via `pessoa_login.perfil` |
| Front | React + Tailwind (próxima etapa) |

## Estrutura do repositório

```
sistema-pdi/
  database/          # SQL canônico (não editar a estrutura)
  backend/          # API FastAPI
  frontend/         # SPA React (ainda não iniciado)
  scripts_etl/      # ETL a refazer do zero
```

## Como começar (backend)

1. Crie o schema no MySQL a partir de `database/sql_stagio_2.sql`.
2. Copie `.env.example` para `.env` e ajuste credenciais e `JWT_SECRET_KEY`.
3. Crie um ambiente virtual, instale `backend/requirements.txt` e suba a API (comandos detalhados em `backend/README.md`).

## Autenticação (plano)

Verificação de senha em `pessoa.senha_hash` (VARCHAR 200, bcrypt). Papel de acesso em `pessoa_login.perfil`. A coluna `pessoa_login.senha` (VARCHAR 45) **não** é usada para autenticar: não comporta hash seguro e o hash oficial está em `pessoa`. Detalhes em `backend/README.md`.
