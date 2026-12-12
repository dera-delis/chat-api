# Real-Time Chat API

[![FastAPI](https://img.shields.io/badge/FastAPI-0.104-005571?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon-316192?logo=postgresql&logoColor=white)](https://neon.tech/)
[![Redis](https://img.shields.io/badge/Redis-Upstash-red?logo=redis&logoColor=white)](https://upstash.com/)
[![Vercel](https://img.shields.io/badge/Deployed%20on-Vercel-000000?logo=vercel&logoColor=white)](https://chat-api-pi-lemon.vercel.app)
[![CI](https://img.shields.io/badge/CI-GitHub%20Actions-blue?logo=githubactions&logoColor=white)](./.github/workflows/ci.yml)
[![Status](https://img.shields.io/badge/Status-Portfolio_Project-green)](#)

A production-ready real-time chat API built with FastAPI, WebSockets, Redis, and PostgreSQL. Supports authenticated users, public and private chat rooms, invite links with approval, real-time messaging, presence tracking, typing indicators, and persistent chat history.

> ✅ **Tests on every push** · ▲ **Vercel FastAPI + WebSockets** · 🐘 **Neon PostgreSQL** · 🔴 **Upstash Redis** · 🔐 **JWT Auth**

[![Live Deployment](https://img.shields.io/badge/Live%20Deployment-Open-2ea44f?style=for-the-badge)](https://chat-api-pi-lemon.vercel.app)
[![Open Docs](https://img.shields.io/badge/Open%20Docs-Swagger-05998b?style=for-the-badge&logo=fastapi&logoColor=white)](https://chat-api-pi-lemon.vercel.app/docs)

---

## Table of Contents
- [Architecture](#architecture)
- [CI Pipeline](#ci-pipeline)
- [CD Pipeline (Vercel)](#cd-pipeline-vercel)
- [Environment Variables](#environment-variables)
- [Setup](#setup)
- [API Endpoints](#api-endpoints)
- [WebSocket Usage](#websocket-usage)
- [Database Migrations](#database-migrations)
- [Rollback](#rollback)
- [License](#license)
- [Contact](#contact)

---

## Architecture

Flow: **GitHub → GitHub Actions (CI) & Vercel (CD) → Neon PostgreSQL + Upstash Redis**

- **Pull Requests** → GitHub Actions runs `pytest` + Vercel creates an isolated **Preview** deployment
- **Push to `main`** → GitHub Actions runs `pytest` + Vercel deploys to **Production**

```mermaid
graph TD
  Dev[Developer Push]
  GH[GitHub Repo]
  CI[GitHub Actions CI - pytest]
  VPR[Vercel Preview]
  VPROD[Vercel Production]
  DB[(Neon PostgreSQL)]
  REDIS[(Upstash Redis)]

  Dev --> GH
  GH --> CI
  GH -->|PR| VPR
  GH -->|main| VPROD
  VPR --> DB
  VPROD --> DB
  VPR --> REDIS
  VPROD --> REDIS
```

```
┌─────────────┐
│   Client    │
│  (Browser)  │
└──────┬──────┘
       │ HTTP / WebSocket
┌──────▼─────────────────────────────────────┐
│         FastAPI on Vercel (Fluid)           │
│  REST: /auth /rooms /messages /presence     │
│  WS:   /ws/chat/{room_id}?token=JWT         │
└──────┬──────────────────┬──────────────────┘
       │                  │
┌──────▼──────┐    ┌──────▼──────┐
│ Neon Postgres│    │ Upstash Redis│
│ Users/Rooms/ │    │ Pub/Sub +    │
│ Messages     │    │ Presence     │
└─────────────┘    └──────────────┘
```

### Tech Stack
- **FastAPI** + **WebSockets** (Fluid Compute on Vercel)
- **Neon PostgreSQL** + SQLAlchemy + Alembic
- **Upstash Redis** Pub/Sub for horizontal fan-out
- **JWT** authentication
- **Docker Compose** for local Postgres/Redis
- **pytest** + **GitHub Actions** CI

### Project Structure
```
chat-api/
├── app/                    # FastAPI app (Vercel entry: app/main.py)
├── alembic/                # Database migrations
├── tests/                  # pytest suite
├── .github/workflows/      # CI
├── vercel.json             # Function maxDuration (WebSockets)
├── Dockerfile              # Optional container local/prod
├── docker-compose.yml
├── DEPLOYMENT.md
└── README.md
```

---

## CI Pipeline

Workflow: [`.github/workflows/ci.yml`](./.github/workflows/ci.yml)

- Runs on every **push** and **pull request**
- Python **3.11**, installs `requirements.txt`
- Runs `pytest`
- Fails fast on any error

---

## CD Pipeline (Vercel)

Vercel is connected directly to [`dera-delis/chat-api`](https://github.com/dera-delis/chat-api):

- **Preview:** automatic deployment for every pull request / branch push
- **Production:** automatic deployment on push to `main`
- **Config:** `vercel.json` sets `maxDuration: 300` on `app/main.py` for long-lived WebSockets

WebSocket connections close when the function hits `maxDuration` (Hobby: 300s). Clients should reconnect and resubscribe.

Full guide: [`DEPLOYMENT.md`](./DEPLOYMENT.md)

---

## Environment Variables

Configured in Vercel Project Settings (`production` and `preview`):

| Variable | Description |
|---|---|
| `DATABASE_URL` | Neon PostgreSQL connection string |
| `KV_URL` / `REDIS_URL` | Upstash Redis URL (`rediss://…`) |
| `SECRET_KEY` | JWT signing secret |
| `ALGORITHM` | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` |
| `ENVIRONMENT` | `production` / `preview` / `development` |

Local example: see [`.env.example`](./.env.example)

---

## Setup

### Prerequisites
- Python 3.11+
- Docker (optional, for local Postgres/Redis)
- [Vercel CLI](https://vercel.com/docs/cli) (for `vercel dev` / deploy)

### Quick Start with Docker
```bash
docker-compose up -d --build
```

App: `http://localhost:8000` · Docs: `http://localhost:8000/docs`  
Migrations run on container start (`scripts/entrypoint.sh`).

### Local Development
```bash
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

### Vercel Local Dev
```bash
vercel link --yes --project chat-api
vercel env pull .env.local
vercel dev
```

---

## API Endpoints

### Authentication
#### POST `/auth/signup`
```json
{ "username": "johndoe", "email": "john@example.com", "password": "securepassword123" }
```

#### POST `/auth/login`
```json
{ "email": "john@example.com", "password": "securepassword123" }
```

#### GET `/auth/me`
Current authenticated user.

### Rooms
- `POST /rooms` — create room
- `GET /rooms` — rooms the user belongs to
- `GET /rooms/public` — public rooms
- `POST /rooms/{room_id}/join` / `leave`
- `DELETE /rooms/{room_id}` — creator only

#### Private Room Invites
- `POST /rooms/{room_id}/invites` → invite token
- `POST /rooms/invites/{token}/request` → join request
- `GET /rooms/{room_id}/requests` — pending (creator)
- `POST /rooms/{room_id}/requests/{request_id}/approve|reject`

### Messages
#### GET `/rooms/{room_id}/messages`
Query: `skip`, `limit` (max 100)

### Presence
#### GET `/presence/{room_id}`
Online users in a room.

### Health
#### GET `/health` → `{ "status": "healthy" }`

---

## WebSocket Usage

```
wss://<host>/ws/chat/{room_id}?token={JWT_TOKEN}
```

Local: `ws://localhost:8000/ws/chat/{room_id}?token={JWT_TOKEN}`

### Client → Server
```json
{ "type": "message", "content": "Hello, everyone!" }
{ "type": "edit", "message_id": 123, "content": "Updated message" }
{ "type": "typing", "is_typing": true }
```

### Server → Client
```json
{ "type": "message", "id": 123, "room_id": 1, "user_id": 1, "username": "johndoe", "content": "Hello", "timestamp": "2024-01-15T10:30:00Z" }
{ "type": "connected", "message": "Successfully connected to room", "room_id": 1, "room_name": "General", "username": "johndoe" }
```

---

## Database Migrations

Run against the configured `DATABASE_URL` (not automatic on Vercel):

```bash
alembic upgrade head
alembic revision --autogenerate -m "Description of changes"
alembic downgrade -1
```

---

## Testing
```bash
pytest
```

---

## Rollback

Vercel keeps immutable deployments. Roll back from the dashboard or:

```bash
vercel rollback
```

---

## License
MIT

## Contact
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-0A66C2?style=for-the-badge&logo=linkedin)](https://www.linkedin.com/in/dera-delis)
[![GitHub](https://img.shields.io/badge/GitHub-Profile-181717?style=for-the-badge&logo=github)](https://github.com/dera-delis)
