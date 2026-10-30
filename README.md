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
| Front | React + TypeScript + Tailwind + Axios (`frontend/`) |

## Estrutura do repositório

```
sistema-pdi/
  database/          # SQL canônico (não editar a estrutura)
  backend/          # API FastAPI
  frontend/         # SPA React + Tailwind
  scripts_etl/      # ETL a refazer do zero
```

## Como começar (backend)

1. Crie o schema no MySQL a partir de `database/sql_stagio_2.sql`.
2. Copie `.env.example` para `.env` e ajuste credenciais e `JWT_SECRET_KEY`.
3. Crie um ambiente virtual, instale `backend/requirements.txt` e suba a API (comandos detalhados em `backend/README.md`).

## Autenticação

Já implementada: `POST /api/v1/auth/login` e `GET /api/v1/auth/me`. Senha em `pessoa.senha_hash` (bcrypt); RBAC em `pessoa_login.perfil`. Detalhes e seed do admin em `backend/README.md`.

## Como começar (frontend)

1. Com a API em `http://127.0.0.1:8000`, entre em `frontend/`.
2. Copie `.env.example` para `.env` (`VITE_API_URL`).
3. `npm install` e `npm run dev` → `http://127.0.0.1:5173`.

O JWT fica só em memória (recarregar a página exige novo login). Detalhes em `frontend/README.md`.
