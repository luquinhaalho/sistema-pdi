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

## Plano de JWT e Swagger (próxima etapa de código)

Não é um middleware cego em todas as rotas (isso quebra `/docs` e `/health`). O padrão FastAPI:

1. `POST /api/v1/auth/login` — e-mail + senha. Conferir **`pessoa.senha_hash`** (bcrypt). Recusar se não houver linha em **`pessoa_login`**.
2. Access token HS256, claims `sub` = `id_pessoa` e `perfil` = valor de `pessoa_login.perfil`. `exp` curto (`JWT_ACCESS_TOKEN_EXPIRE_MINUTES`).
3. Dependências `get_current_user` e `require_perfil(...)` nas rotas. 401 token inválido/expirado; 403 perfil insuficiente. Mensagens iguais para e-mail inexistente e senha errada no login.
4. No Swagger: `HTTPBearer` em *Authorize*. Rotas públicas (`/health`, `/docs`, login) sem cadeado.
5. Coluna `pessoa_login.senha` (VARCHAR 45) **não** entra na verificação.

Envelope de erro já usado:

```json
{ "error": { "code": "CODIGO", "message": "texto para o front" } }
```

422 / 409 / 503 / 500 não incluem stack trace. Logs do servidor ficam só no processo, não na resposta.

## ETL

`padronizador.py` e `popular.py` foram descartados. Um ETL novo vai em `scripts_etl/` depois.
