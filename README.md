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
  backend/          # API FastAPI (+ Dockerfile)
  frontend/         # SPA React + Tailwind (+ Dockerfile, nginx.conf)
  docker/mysql/     # init.sh: aplica database/*.sql na criação do banco
  docker-compose.yml       # ambiente de desenvolvimento
  docker-compose.prod.yml  # ambiente de produção
  scripts_etl/      # ETL a refazer do zero
```

## Início rápido com Docker (recomendado)

Único pré-requisito: [Docker Desktop](https://www.docker.com/products/docker-desktop/) (ou Docker Engine + Compose v2). Não é preciso instalar Python, Node nem MySQL.

```bash
docker compose up --build
```

Na primeira execução o Compose cria o MySQL, aplica os scripts de `database/` na ordem certa (`docker/mysql/init.sh`), cria o usuário administrador (serviço `seed`) e sobe API e front com **hot reload**: editar arquivos em `backend/` ou `frontend/` recarrega automaticamente.

| Serviço | URL | Observação |
|---|---|---|
| Front (Vite) | http://localhost:5173 | |
| API (FastAPI) | http://localhost:8000 | Swagger em `/docs` |
| MySQL | `localhost:3307` | usuário `root`, senha `pdi_dev_password`, banco `monitoramento_metas` |

Login inicial: `admin@pdi.local` / `Admin@123` (apenas desenvolvimento).

### Comandos do dia a dia

```bash
docker compose up -d                       # sobe em segundo plano
docker compose logs -f backend             # logs da API (troque por frontend, db)
docker compose exec backend pytest         # testes do backend
docker compose exec frontend npm run lint  # lint do front
docker compose exec frontend npx tsc -b    # checagem de tipos do front
docker compose exec db mysql -uroot -ppdi_dev_password monitoramento_metas   # console SQL
docker compose down                        # para tudo, mantém os dados
docker compose down -v                     # para tudo e APAGA o banco (recria do zero no próximo up)
```

- Mudou `package.json` ou `requirements*.txt`? Rode `docker compose up --build -V` para reinstalar dependências.
- Os scripts de `database/` só rodam quando o volume do MySQL está vazio. Alterou algum `.sql`? Use `docker compose down -v` e suba de novo.
- Portas ocupadas? Defina `BACKEND_PORT`, `FRONTEND_PORT` ou `DB_PUBLISH_PORT` (veja `.env.example`) antes do `up`.
- No Windows, mantenha o repositório em um disco local (não em pasta de rede) e os arquivos `*.sh` com final de linha LF (o `.gitattributes` já cuida disso).

### Produção (`docker-compose.prod.yml`)

Imagens enxutas: API sem reload, com usuário não-root e healthcheck; front compilado e servido por nginx. Segredos são obrigatórios e não têm valor padrão.

```bash
export DB_PASSWORD='senha-forte' JWT_SECRET_KEY="$(openssl rand -hex 32)"
export PUBLIC_API_URL=https://api.exemplo.edu.br PUBLIC_FRONTEND_URL=https://pdi.exemplo.edu.br
docker compose -f docker-compose.prod.yml up -d --build

# cria o primeiro administrador (uma vez):
docker compose -f docker-compose.prod.yml exec backend python -m scripts.seed_admin
```

`PUBLIC_API_URL` é gravado no bundle do front durante o build; se mudar, reconstrua com `--build`.

## Como começar (backend, sem Docker)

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
