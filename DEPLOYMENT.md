# Deployment Guide (Vercel + Neon + Upstash)

This API runs on **Vercel** (native FastAPI / Fluid Compute) with **Neon PostgreSQL** and **Upstash Redis**.

GitHub is connected for continuous deployment. CI runs via GitHub Actions.

## Architecture

```
GitHub push → GitHub Actions (pytest) + Vercel deploy → Neon (Postgres) + Upstash (Redis)
```

- **Preview:** every branch / PR gets a Vercel Preview URL
- **Production:** pushes to `main` deploy to production
- **WebSockets:** served by the same Vercel Function (`/ws/chat/{room_id}`); clients should reconnect when the function `maxDuration` is reached (Hobby: 300s)

## Requirements

- Vercel project linked to `dera-delis/chat-api`
- Neon Postgres (Vercel Marketplace → Storage)
- Upstash Redis (Vercel Marketplace → Storage)
- Fluid Compute enabled (default on new projects)

## Environment Variables

Set in Vercel Project Settings (`production`, `preview`, `development`):

| Variable | Source / notes |
|---|---|
| `DATABASE_URL` | Neon marketplace connection string |
| `KV_URL` / `REDIS_URL` | Upstash Redis URL (`rediss://…`). App prefers `KV_URL` when present |
| `SECRET_KEY` | Strong random JWT secret |
| `ALGORITHM` | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` |
| `ENVIRONMENT` | `production` / `preview` / `development` |

## Local deploy / link

```bash
vercel link --yes --project chat-api
vercel env pull .env.local
vercel dev
```

## Production deploy (CLI)

```bash
vercel deploy --prod --yes
```

## Database Migrations

Migrations are **not** run automatically on Vercel. After the first Neon provision (and after schema changes):

```bash
vercel env pull .env.vercel --environment=production --yes
# load DATABASE_URL from .env.vercel into your shell, then:
alembic upgrade head
```

## Post-deploy Checks

1. `GET /health` → `{ "status": "healthy" }`
2. `GET /docs` loads Swagger UI
3. WebSocket: `wss://<your-domain>/ws/chat/{room_id}?token=<JWT>`

## Production Notes

- Redis is required for presence + Pub/Sub across Fluid Compute instances
- WebSocket connections close at function `maxDuration`; clients must reconnect
- Rate limiting / abuse prevention are planned for production

## Rollback

Vercel keeps immutable deployments. Roll back from the dashboard or:

```bash
vercel rollback
```
