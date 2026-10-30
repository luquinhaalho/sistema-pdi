# Front-end — Monitoramento PDI (UFJ)

SPA em **Vite + React + TypeScript + Tailwind**, consumindo a API FastAPI com **Axios** e JWT **somente em memória** (ao recarregar a página é preciso entrar de novo).

## Identidade

- Cores: azul UFJ (`#003399`), branco e detalhes pretos
- Logo em `src/assets/logo-ufj.png`

## Como subir

1. API em `http://127.0.0.1:8000` (ver `backend/README.md`).
2. No front:

```powershell
cd frontend
copy .env.example .env
npm install
npm run dev
```

Abra `http://127.0.0.1:5173`. Login de seed: `admin@pdi.local` / `Admin@123`.

## Rotas da SPA

| Rota | Função |
|---|---|
| `/login` | Autenticação |
| `/` | Dashboard |
| `/objetivos` | Árvore objetivo → meta → indicador (com edição) |
| `/execucoes` | Lançamento com upload de evidências |
| `/usuarios` | Cadastro (Administrador) |
| `/feedbacks` | Resultados do widget (Administrador) |
| `/senha` | Troca de senha |

Nas páginas autenticadas há um botão flutuante **Feedback** (5 emojis + comentário opcional).

Variável `VITE_API_URL` aponta para a API (padrão `http://127.0.0.1:8000`).
