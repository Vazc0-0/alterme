# ADR 0008 — Deploy gratuito: Neon + Azure Container Apps + EAS

**Status:** aceita · **Data:** 2026-11-27

## Decisão
- **Banco:** Postgres serverless da Neon. Mesmo código do SQLite (SQLModel); só muda a `DATABASE_URL`. A URL é normalizada para o driver `psycopg` 3 e o pool testa conexões antes de usar (a Neon fecha conexões ociosas). Validado contra um Postgres 16 real.
- **Backend:** imagem Docker publicada no GHCR por GitHub Actions a cada tag; roda no Azure Container Apps com `min-replicas 0` (desliga sem uso → grátis; primeira chamada leva ~15 s).
- **Segredos:** só como *secrets* do Container App. O token do Google vai em `GOOGLE_TOKEN_JSON` (aceita base64) porque na nuvem não existe `token.json`; o token renovado fica em memória.
- **Produção endurecida:** `AMBIENTE=prod` desliga `/docs`, `/openapi.json` e o CORS de desenvolvimento; logs em JSON.
- **App:** APK pelo EAS (perfil `preview`), sem custo de loja.

## Consequências
- O deploy depende de contas que só o dono pode criar (Azure, Neon, Expo); tudo está documentado em `docs/deploy.md`.
- Sem migrações ainda (as tabelas são criadas no start). Quando o esquema mudar com dados reais, entra Alembic.
- Notificações push ficam para a v1.1, porque exigem o APK instalado (o Expo Go não suporta push remoto).
