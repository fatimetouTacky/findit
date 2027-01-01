# FindIt: technical specification (version 1)

This file is the build reference for the 4 groups and their AI coding agents. It follows the FindIt cahier des charges v3. Presentation: 18 January 2027. Feature freeze: 13 January.

## 0. Rules for everyone (humans and agents)

1. Names, paths, fields and enum values in this file are binding. To change one, open a pull request that edits this file, approved by the four group leads.
2. Work only inside your group's folder, except for an agreed change to this file.
3. Never commit secrets, `.env`, SSH keys, real identity documents or real personal data.
4. JSON and database use `snake_case`. Ids are UUID v4. Timestamps are UTC ISO 8601.
5. Every user-facing string comes from a translation file (`fr`, `ar`, `en`).
6. Only free services that need no bank card.
7. A feature is done when its acceptance checks pass and a teammate has reviewed it.

## 1. Stack

| Part | Choice |
| --- | --- |
| Frontend | Next.js 15, React 19, TypeScript, Tailwind CSS v4, shadcn/ui, next-intl, next-themes, TanStack Query, React Hook Form, Zod |
| Backend | Python 3.12, Django 5.2, Django REST Framework, simplejwt, django-allauth, drf-spectacular, Channels, Daphne, Celery, django-storages, pywebpush, argon2-cffi |
| AI | FastAPI, sentence-transformers, OpenCV, EasyOCR |
| Data | PostgreSQL 16 with pgvector, Redis 7, MinIO |
| Run | Docker Compose, Caddy, Cloudflare quick tunnel, Mailpit (dev), Brevo (demo) |

Pin exact versions in `requirements.txt` and `package-lock.json` on first install.

## 2. Repository

```
findit/
├── frontend/
│   ├── src/app/[locale]/...     screens
│   ├── src/components/
│   ├── src/lib/api/             generated types and client
│   └── messages/{fr,ar,en}.json
├── backend/
│   ├── config/                  settings, urls, asgi, celery
│   └── apps/{accounts,organisations,posts,matching,claims,notifications,moderation}/
├── ai/
│   ├── app/{main,embed,redact,assistant}.py
│   └── tests/fixtures/
├── infra/
│   ├── docker-compose.yml
│   └── Caddyfile
├── docs/                        SPEC.md, DESIGN.md
├── .env.example
└── README.md
```

## 3. Running the app

One public address serves everything, so there is no CORS to configure.

| Path | Goes to |
| --- | --- |
| `/api/*`, `/admin/*`, `/static/*`, `/ws/*` | backend:8000 |
| everything else | frontend:3000 |

`infra/Caddyfile`:

```
:80 {
    @backend path /api/* /admin/* /static/* /ws/*
    reverse_proxy @backend backend:8000
    reverse_proxy frontend:3000
}
```

`infra/docker-compose.yml`:

```yaml
services:
  db:
    image: pgvector/pgvector:pg16
    env_file: ../.env
    volumes: [pgdata:/var/lib/postgresql/data]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $$POSTGRES_USER -d $$POSTGRES_DB"]
      interval: 5s
      retries: 10
  redis:
    image: redis:7-alpine
  storage:
    image: minio/minio
    command: server /data
    env_file: ../.env
    volumes: [files:/data]
  mail:
    image: axllent/mailpit
    ports: ["8025:8025"]
  ai:
    build: ../ai
    env_file: ../.env
    volumes: [models:/root/.cache]
  backend:
    build: ../backend
    command: daphne -b 0.0.0.0 -p 8000 config.asgi:application
    env_file: ../.env
    depends_on:
      db: {condition: service_healthy}
      redis: {condition: service_started}
      storage: {condition: service_started}
  worker:
    build: ../backend
    command: celery -A config worker -B -l info
    env_file: ../.env
    depends_on: [backend, ai]
  frontend:
    build: ../frontend
  proxy:
    image: caddy:2-alpine
    ports: ["8080:80"]
    volumes: [./Caddyfile:/etc/caddy/Caddyfile:ro]
    depends_on: [backend, frontend]
  tunnel:
    image: cloudflare/cloudflared
    command: tunnel --no-autoupdate --url http://proxy:80
    profiles: [demo]
    depends_on: [proxy]
volumes:
  pgdata:
  files:
  models:
```

- Development: `docker compose -f infra/docker-compose.yml up --build`, then open `http://localhost:8080`.
- Demo: add `--profile demo`; read the public address with `docker compose -f infra/docker-compose.yml logs tunnel`.
- The backend creates the `S3_BUCKET` bucket at startup if it is missing, and serves `/static/` with WhiteNoise. Both belong to the backend's first tasks.
- Django: `ALLOWED_HOSTS` includes `localhost`, `backend` and `.trycloudflare.com`; `CSRF_TRUSTED_ORIGINS` includes `https://*.trycloudflare.com`.

`.env.example` (copy to `.env`; generate each secret with `openssl rand -hex 32`):

```
POSTGRES_USER=findit
POSTGRES_PASSWORD=
POSTGRES_DB=findit
DATABASE_URL=            # postgresql://findit:<password>@db:5432/findit
REDIS_URL=redis://redis:6379/0
DJANGO_SECRET_KEY=
DOC_HMAC_KEY=            # never change it once documents are stored
MINIO_ROOT_USER=findit
MINIO_ROOT_PASSWORD=
S3_BUCKET=findit
AI_SERVICE_URL=http://ai:8000
AI_SERVICE_KEY=
MATCH_THRESHOLD_PHOTO=0.75   # starting value, calibrate by 6 January
MATCH_THRESHOLD_TEXT=0.85    # starting value, calibrate by 6 January
EMAIL_HOST=mail
EMAIL_PORT=1025
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=
DEFAULT_FROM_EMAIL=
PUBLIC_URL=http://localhost:8080
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
FACEBOOK_APP_ID=
FACEBOOK_APP_SECRET=
VAPID_PUBLIC_KEY=        # npx web-push generate-vapid-keys
VAPID_PRIVATE_KEY=
LLM_API_KEY=
LLM_MODEL=
```

## 4. Data model

All models have `id` (UUID) and `created_at`. The first migration runs `VectorExtension()`.

**accounts.User** (custom user, set `AUTH_USER_MODEL` before the first migration): `email` unique, `full_name`, `email_verified`, `language` (`fr|ar|en`), `is_staff`, `is_active`.

**accounts.PushSubscription:** `user`, `endpoint` unique, `p256dh`, `auth`.

**organisations.Organisation:** `name`, `invite_code` unique.
**organisations.Membership:** `organisation`, `user`, `role` (`admin|member`); unique per pair.

**posts.Post**

| Field | Type / values |
| --- | --- |
| user | FK |
| organisation | FK, null means public |
| type | `lost`, `found` |
| category | `objects`, `animals`, `documents` |
| subcategory | see below |
| title, description | text (description up to 1000 characters) |
| district | see below |
| landmark | text, optional |
| event_date | date, not in the future |
| photo_key | original file, private |
| redacted_key | blurred copy, documents only |
| image_vector, text_vector | VectorField(512), null |
| doc_fingerprint, doc_masked, holder_initials | documents only |
| secret_question, secret_answer | found objects and animals only |
| status | `open`, `claimed`, `resolved`, `hidden` |

Subcategories:
- objects: `phone`, `wallet`, `keys`, `bag`, `laptop`, `watch`, `other`
- animals: `cat`, `dog`, `dromedary`, `goat`, `sheep`, `bird`, `other`
- documents: `national_id`, `passport`, `driver_license`, `residence_card`, `carte_grise`, `diploma`, `other`

Districts: `nktt-tevragh-zeina`, `nktt-ksar`, `nktt-arafat`, `nktt-dar-naim`, `nktt-teyarett`, `nktt-sebkha`, `nktt-el-mina`, `nktt-toujounine`, `nktt-riyadh`, `nouadhibou`, `rosso`, `atar`, `kaedi`, `kiffa`, `zouerat`, `nema`.

**matching.Match:** `lost_post`, `found_post` (unique pair), `similarity`, `rank_score`.

**claims.Claim:** `found_post`, `lost_post`, `claimant`, `answer`, `proof_key` (optional), `status` (`pending|approved|rejected|disputed`); unique (`claimant`, `found_post`).

**claims.Message:** `claim`, `sender`, `body` (up to 1000 characters).

**notifications.Notification:** `user`, `kind` (`match|claim_received|claim_approved|claim_rejected|message`), `target_id`, `is_read`.

**moderation.Report:** `reporter`, `post` or `claim`, `reason`, `status` (`open|closed`).

## 5. Rules the backend enforces

| Data | Who may see it |
| --- | --- |
| Lost post (public space) | Everyone; its document photo only as the blurred copy |
| Found post | Finder, moderator, claimant after approval |
| Organisation post | Members of that organisation |
| `secret_answer` | Finder and moderator |
| Claim `answer`, proof | Claimant, finder, moderator |
| Messages | Claimant and finder, after approval |

- A forbidden object returns `404`, not `403`.
- Only verified emails can post or claim.
- A claim needs an open lost post of the same category, owned by the claimant.
- One claim per found post, 3 claims per day per user.
- Claim: `pending` → `approved` or `rejected` (finder). `rejected` → `disputed` (claimant) → `approved` or `rejected` (moderator).
- Approval sets both posts to `claimed`; "returned" sets them to `resolved`.
- Closed posts and their files are deleted after 90 days (daily Celery task).
- Files are never exposed from MinIO. The backend serves them at `/api/v1/files/{token}`; the token is signed with Django `signing` and expires after 5 minutes.
- Uploads: JPEG, PNG, WebP up to 8 MB (PDF for proofs). Open and re-encode images with Pillow, which removes EXIF.
- Document number: convert Arabic-Indic digits, remove spaces and punctuation, uppercase, then HMAC-SHA256 with `DOC_HMAC_KEY`. Keep only the fingerprint and the last 4 characters (`••••••3421`). Never log the number.
- Rate limits: login and register 5/minute, post creation 10/hour, assistant 20/hour.

## 6. API (`/api/v1`)

Header: `Authorization: Bearer <access>`. Lists: `{"count", "next", "previous", "results"}`, 20 per page. Errors: `{"error": {"code", "message", "details"}}` with codes `validation_error` 400, `unauthenticated` 401, `forbidden` 403, `not_found` 404, `conflict` 409, `file_too_large` 413, `rate_limited` 429, `server_error` 500.

| Method and path | Body or filters | Returns |
| --- | --- | --- |
| POST /auth/register | email, password, full_name, language | 201 |
| POST /auth/verify-email | key | 200 |
| POST /auth/token | email, password | access, refresh |
| POST /auth/token/refresh | refresh | access |
| POST /auth/social/{google or facebook} | provider token | access, refresh |
| GET, PATCH /me | full_name, language | User |
| GET /posts | type, category, subcategory, district, date_from, date_to, q, organisation | visible posts |
| GET /me/posts | | own posts |
| POST /posts | multipart: fields of section 4, `photo`, `document_number`, `holder_name` | 201 Post |
| GET, PATCH, DELETE /posts/{id} | owner can edit and delete | Post |
| GET /found-index | category (required), district | id, category, subcategory, district, event_date, secret_question |
| GET /matches | | Match list |
| POST /posts/{id}/claims | lost_post, answer, document_number, proof | 201 Claim |
| GET /claims | | sent and received |
| POST /claims/{id}/decision | decision: approved, rejected, disputed | Claim |
| POST /claims/{id}/resolve | | Claim |
| GET, POST /claims/{id}/messages | body | Message |
| GET /notifications, PATCH /notifications/{id} | is_read | Notification |
| POST /reports | post or claim, reason | 201 |
| POST /organisations | name | Organisation |
| POST /organisations/join | invite_code | Membership |
| GET /organisations/{id}/members | admin only | list |
| POST /push/subscriptions | endpoint, keys | 201 |
| POST /assistant/chat | message, locale, history | reply, draft |
| GET /files/{token} | | the file |

Post response: `id, type, category, subcategory, title, description, district, landmark, event_date, status, photo_url, organisation, is_mine, created_at`. It never contains the answer, keys, vectors or fingerprint.

**Real-time:** `WS /ws/claims/{id}`. The first client message is `{"type": "auth", "token": "<access>"}`. Then `{"type": "message", "body": "..."}` both ways. Never put the token in the URL.

The OpenAPI schema is at `/api/v1/schema/`. Frontend types: `npx openapi-typescript http://localhost:8080/api/v1/schema/ -o src/lib/api/types.ts`.

## 7. AI service (internal only)

Header `X-Service-Key: <AI_SERVICE_KEY>`. The service stores nothing and has no database access.

| Route | Input | Output |
| --- | --- | --- |
| POST /embed | image_url (optional), text | image_vector or null, text_vector (normalized, 512) |
| POST /redact | image_url | image_base64 (JPEG), faces, text_zones |
| POST /assistant | message, locale, history | reply, draft |
| GET /health | | status |

- Images: `sentence-transformers/clip-ViT-B-32`. Text: `sentence-transformers/clip-ViT-B-32-multilingual-v1`.
- Redaction: blur every detected face and text zone (EasyOCR `ar`, `fr`, `en`). If nothing is detected, or on any error, return an error: the photo stays hidden.
- `draft` keys: `type, category, subcategory, title, description, district, landmark, event_date`; unknown values are null.
- Before calling the language model, remove any run of 6 or more digits from the message and history. Send no photos or secret answers.

## 8. Matching (Celery task in the backend)

1. Triggered after a post is created or edited. Retries if the AI service is down.
2. Candidates: opposite type, same category, same space, status `open`.
3. Documents: match when subcategory and `doc_fingerprint` are equal; similarity 1.
4. Others, both with photos: `similarity = 0.75 × image cosine + 0.25 × text cosine`, threshold `MATCH_THRESHOLD_PHOTO`.
5. Otherwise: `similarity = text cosine`, threshold `MATCH_THRESHOLD_TEXT`.
6. `rank_score = 0.8 × similarity + 0.1 × (same district) + 0.1 × (dates within 7 days)`.
7. Save the top 5 and notify the lost post's owner.

## 9. Frontend

Screens: home, register, login, verify email, post list and filters, post detail, declare lost, declare found, my posts, matches, found index, claim form, claims, chat, notifications, organisations, assistant, settings (language, theme).

- Locales in the URL (`/fr`, `/ar`, `/en`); `dir="rtl"` for Arabic; use logical CSS classes (`ms-`, `me-`, `ps-`, `pe-`).
- Light app: first page under 500 KB and usable in under 5 s on 3G; resize photos in the browser to 1600 px and under 500 KB; lazy-load chat and assistant; load one language at a time.
- PWA: manifest, icons, service worker caching the app shell only. Never cache private API responses or files.
- Until the backend is ready, build against mock data with the same field names as section 6.

## 10. Plan and first tasks

| Dates | Goal |
| --- | --- |
| 1–3 January | Skeleton runs with one command, login, translations, first AI tests |
| 4–6 January | Objects and animals, matching, claims, moderation, thresholds |
| 7–10 January | Documents, Arabic, English, dark mode, real-time chat |
| 11–12 January | Organisation spaces, push, assistant |
| 13 January | Freeze |
| 14–16 January | Testing, security checks, report, slides |
| 17 January | Rehearsal |

First tasks, 1–3 January:

**Frontend**
- [ ] Move the existing prototype into `frontend/` and add its Dockerfile
- [ ] Set up next-intl with three locales and right-to-left layout
- [ ] Build register, login and both declaration forms on mock data

**Backend**
- [ ] Create the Django project, custom User and all models with migrations
- [ ] Register, email verification, JWT, `GET /posts`, `POST /posts`
- [ ] Publish the schema

**AI**
- [ ] FastAPI service with `/health` and `/embed`, plus Dockerfile
- [ ] Photograph at least 30 lost and found pairs of objects and animals
- [ ] Measure similarities on those pairs and on wrong pairs

**Database, DevOps and quality**
- [ ] Commit `infra/`, `.env.example` and the README
- [ ] CI with GitHub Actions: backend tests, frontend build
- [ ] Start the whole stack and the tunnel on the demo laptop

## 11. Git workflow

```
git switch main && git pull
git switch -c backend/register
# work, then:
git add . && git commit -m "feat(backend): register endpoint"
git push -u origin backend/register
```

Open a pull request, get 1 approval, merge. Branch names: `frontend/...`, `backend/...`, `ai/...`, `infra/...`, `docs/...`. Commit types: `feat`, `fix`, `docs`, `test`, `chore`. Keep pull requests small and merge every day.

## 12. Prompt for an AI coding agent

> Read `docs/SPEC.md`. I am in the [your group] group. Work only in our folder. Do the next unchecked first task from section 10, following sections 0 to 9 exactly. Show me your plan before writing code, add tests, and tell me if the specification is unclear instead of inventing a name.
