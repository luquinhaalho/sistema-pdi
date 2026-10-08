# Back-end FastAPI

API REST do sistema de PDI. O schema MySQL **não é gerado** daqui: aplique `database/sql_stagio_2.sql` antes.

## Estrutura

```
backend/
  app/
    main.py           # FastAPI, CORS, handlers de erro, /docs
    core/             # Settings, envelope de erro; JWT entra aqui
    db/               # Engine e Base (sem create_all)
    models/           # SQLAlchemy 1:1 com o dump
    api/v1/           # APIRouters (ainda vazios)
  uploads/            # evidências (não versionadas)
  requirements.txt
```

## Como rodar

Na raiz do repositório:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r backend\requirements.txt
copy .env.example .env
```

Ajuste `DB_*` e `JWT_SECRET_KEY` no `.env`. Depois:

```bash
cd backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- Swagger: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- Saúde: http://127.0.0.1:8000/health

## Modelos (fonte: SQL)

| Modelo | Tabela |
|---|---|
| `ObjetivoEstrategico` | `objetivos_estrategicos` |
| `ObjetivoMeta` | `objetivo_metas` |
| `Indicador` | `indicadores` |
| `Pessoa` | `pessoa` |
| `PessoaFisica` / `PessoaJuridica` | `pessoa_fisica` / `pessoa_juridica` |
| `PessoaLogin` | `pessoa_login` |
| `IndicadorPessoa` | `indicador_pessoa` |
| `PlanejamentoEstrategico` | `planejamento_estrategico` |
| `PlanejamentoGeralObjetivo` | `planejamento_geral_objetivo` |
| `Notificacao` | `notificacoes` |
| `ExecucaoMeta` | `execucao_meta` |
| `PessoaMetaIndicador` | `pessoa_meta_indicador` |
| `ExecucaoMetaIndicador` | `execucao_meta_indicador` |

`id_unidade` é `INT` sem tabela `unidade`. Responsável/apoio de indicador: `indicador_pessoa.tipo_de_responsabilidade`.

## Autenticação JWT e RBAC

Implementado (dependências FastAPI, não middleware global):

| Método | Rota | Auth |
|---|---|---|
| `POST` | `/api/v1/auth/login` | Pública |
| `GET` | `/api/v1/auth/me` | Bearer JWT |

Regras:

1. Login valida **`pessoa.email`** + **`pessoa.senha_hash`** (bcrypt).
2. É obrigatória uma linha em **`pessoa_login`** (perfil RBAC). Sem perfil → 403.
3. Token HS256 com claims `sub` (`id_pessoa`) e `perfil`. Expiração: `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`.
4. `get_current_user` e `require_perfil(...)` protegem rotas futuras. O perfil efetivo é relido do banco.
5. `pessoa_login.senha` **não** é usada.
6. Credenciais erradas → mesma mensagem (não enumera e-mails).

Envelope de erro:

```json
{ "error": { "code": "CODIGO", "message": "texto para o front" } }
```

### Usuário admin de teste (seed)

Com MySQL no ar e `.env` configurado:

```powershell
cd C:\Users\Luchaos\Documents\workspace\sistema-pdi\backend
C:\Users\Luchaos\Documents\workspace\sistema-pdi\.venv\Scripts\python.exe -m scripts.seed_admin
```

Padrão criado:

- e-mail: `admin@pdi.local`
- senha: `Admin@123`
- perfil: `Administrador`

No Swagger (`/docs`): execute `POST /auth/login` → copie `access_token` → botão **Authorize** → `Bearer <token>` → teste `GET /auth/me`.

## Rotas de negócio

Todas exigem JWT, exceto `POST /api/v1/auth/login` e `GET /health`.

| Área | Prefixo | Quem escreve |
|---|---|---|
| Objetivos | `/api/v1/objetivos` | Administrador, Gestor Estratégico |
| Metas | `/api/v1/metas` | Administrador, Gestor Estratégico |
| Indicadores | `/api/v1/indicadores` | Administrador, Gestor Estratégico |
| Planejamento | `/api/v1/planejamentos` | Administrador, Gestor Estratégico, Gestor de Unidade (própria unidade) |
| Lançamento | `POST /api/v1/execucoes` | Todos, exceto Consulta. Colaborador lança no próprio planejamento ou se for responsável/apoio da meta |
| Evidências | campos `comprovante` e `anexo` no mesmo POST | PDF, imagem, DOCX, XLSX ou TXT |
| Planilha antiga | `POST /api/v1/importacao/planilha` | Administrador, Gestor Estratégico |
| Notificações | `/api/v1/notificacoes` | Leitura no recorte do perfil; `PATCH /{id}/lida` |
| Dashboard | `GET /api/v1/dashboard` | Qualquer autenticado, números de andamento no recorte do perfil |

Consulta só lê. O script em `scripts_etl/` continua para depois; a carga da planilha histórica entra pela rota de importação.

## Testes

```powershell
cd C:\Users\Luchaos\Documents\workspace\sistema-pdi\backend
C:\Users\Luchaos\Documents\workspace\sistema-pdi\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
C:\Users\Luchaos\Documents\workspace\sistema-pdi\.venv\Scripts\python.exe -m pytest
```

Cobrem token ausente/inválido/expirado, perfil sem permissão e falha de banco (resposta 503, sem SQL na mensagem).

## ETL em script

`padronizador.py` e `popular.py` foram descartados. Um ETL novo, em arquivo, vai em `scripts_etl/` depois. A importação operacional da planilha já está em `POST /api/v1/importacao/planilha`.

