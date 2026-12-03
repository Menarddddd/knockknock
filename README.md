# knock-knock

A webhook delivery service. A client posts an event; the service fans it out to every active endpoint subscribed to that event type, signs each request with HMAC-SHA256, and retries failures with exponential backoff.

FastAPI · PostgreSQL · Redis · Celery · Docker

## Live demo

API docs: https://knockknock-menard.fly.dev/docs

Worker is stopped to keep costs down, so deliveries queue but do not send.<br>
Message me to see one end to end, or run `docker compose up` locally.

## Quick start

```bash
cp .env.example .env
docker compose up
```

- API: `http://localhost:8000`
- Docs: `http://localhost:8000/docs`

## How it works

```
POST /events
  -> event stored
  -> one Delivery row per matching active endpoint
  -> one Celery task per delivery
                          |
          worker signs and POSTs to the endpoint URL
                          |
   2xx -> SUCCESS      failure -> RETRYING (10s, 20s, 40s, 80s, 160s)
                          |
                  6 attempts -> FAILED (recoverable via retry endpoint)
```

Four models: `Account` (API key), `Endpoint` (URL, signing secret, subscribed events), `Event` (type, payload), `Delivery` (one per endpoint, carrying status and retry state).

## API

| Method | Path | Notes |
|---|---|---|
| POST | `/accounts` | returns API key once |
| GET, PATCH, DELETE | `/accounts/me` | |
| POST | `/accounts/me/rotate-key` | returns new key once |
| POST, GET | `/endpoints` | secret returned once at creation |
| GET, PATCH, DELETE | `/endpoints/{id}` | duplicate active URLs rejected |
| POST, GET | `/events` | `202`, triggers fan-out |
| GET | `/deliveries` | filter by `status` or `event_id` |
| GET | `/deliveries/{id}` | |
| POST | `/deliveries/{id}/retry` | failed or stale-pending only |

All routes are under `/api/v1` and require `Authorization: Bearer <api_key>`. Full OpenAPI docs at `/docs`.

## Design decisions

- **API keys are hashed, webhook secrets are stored raw.** Signing requires the plaintext secret; verifying an API key only requires a comparison.
- **Secrets are returned once, at creation.** The webhook secret never travels over the wire. Receivers get `X-Webhook-Signature`, `X-Webhook-Timestamp`, and `X-Webhook-Event-ID` and rebuild the HMAC themselves.
- **Cross-tenant access returns 404, not 403.** A 403 confirms the resource exists; a 404 does not. Every query is scoped by account.
- **Delivery is at-least-once.** A scheduled retry can overlap a manual retry, so a receiver may see the same event twice. Dedupe on `X-Webhook-Event-ID`, which is why that header carries the event ID and not the delivery ID.
- **Endpoint URLs are checked against private address ranges.** Validated when an endpoint is created or updated, and again before each send. `ALLOW_LOCAL_ENDPOINTS` (default `true`) permits loopback targets for local development; set it to `false` when deployed.
- **No caching.** Delivery status is read-your-writes; any TTL would serve a stale `PENDING` to a client actively polling.
- **`subscribed_events: []` means every event type.** An empty list is the wildcard.

## Deliberately not built

- No idempotency key on ingestion. A retried `POST /events` creates a second event.
- `attempt_count` resets on manual retry; there is no cumulative attempt counter.
- No cursor pagination. `limit` (max 200) only.
- No email delivery. Webhooks are HTTP calls by definition.

## Configuration

Runtime config comes from environment variables. `.env.example` lists the expected keys; `.env` is gitignored. Connection strings target service names (`postgres`, `redis`) inside Compose, and `127.0.0.1` for host-side development.