# feature-flag-service

A small self-hosted feature flag service, kind of a mini LaunchDarkly. Ship code dark, then turn it on for 10% of users, for one country, or for your own account first, without redeploying.

Built with FastAPI and SQLite, plus a tiny stdlib-only Python SDK.

## Features

- **Flags API**: create, list, update and delete flags over REST
- **Percentage rollouts**: users are hashed into a stable 0-99 bucket per flag, so the same user always gets the same answer and raising the rollout from 10% to 20% only adds users
- **Targeting rules**: force a flag on for users whose attribute matches, e.g. `plan in [pro]` or `id in [u1, u2]` for internal testers
- **API key on writes**: anyone with the URL can evaluate flags, only key holders can change them
- **Python SDK**: caches results per user with a TTL and keeps serving the last known values if the service goes down
- Tests, Dockerfile and GitHub Actions CI

## How evaluation works

For a flag and a user context like `{"id": "u42", "plan": "pro"}`:

1. Flag disabled → `false`
2. Any rule matches the user → `true`
3. Otherwise `sha256("<flag-key>:<user-id>") % 100 < rollout`

Hashing with the flag key means a user who lands in the first 10% of one flag isn't automatically in the first 10% of every flag.

## Running it

```bash
pip install -r requirements.txt
export FLAGS_API_KEY=change-me   # writes are locked until this is set
uvicorn app.main:app --reload
```

Or with Docker:

```bash
docker build -t feature-flags .
docker run -p 8000:8000 -e FLAGS_API_KEY=change-me -v flags-data:/data feature-flags
```

Interactive API docs are at http://localhost:8000/docs.

## API

| Method | Path | Auth | What it does |
|---|---|---|---|
| GET | `/health` | | Health check |
| GET | `/flags` | | List flags |
| GET | `/flags/{key}` | | Get one flag |
| POST | `/flags` | key | Create a flag |
| PATCH | `/flags/{key}` | key | Update any of `description`, `enabled`, `rollout`, `rules` |
| DELETE | `/flags/{key}` | key | Delete a flag |
| POST | `/evaluate` | | Evaluate every flag for a user |

Create a flag at 25% that's always on for pro users:

```bash
curl -X POST localhost:8000/flags \
  -H "X-API-Key: change-me" -H "Content-Type: application/json" \
  -d '{"key": "new-checkout", "enabled": true, "rollout": 25,
       "rules": [{"attribute": "plan", "values": ["pro"]}]}'
```

Evaluate for a user:

```bash
curl -X POST localhost:8000/evaluate -H "Content-Type: application/json" \
  -d '{"user": {"id": "u42", "plan": "free"}}'
# {"new-checkout": false}
```

## Using the SDK

`sdk/flagclient.py` has no dependencies, so you can drop it into any project.

```python
from sdk.flagclient import FlagClient

flags = FlagClient("http://localhost:8000", ttl=30)

if flags.is_enabled("new-checkout", {"id": user.id, "plan": user.plan}):
    show_new_checkout()
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Project layout

```
app/
  main.py       routes and api key check
  evaluate.py   rollout hashing and rule matching
  models.py     request validation
  db.py         sqlite schema and connection
sdk/
  flagclient.py python client with ttl cache
tests/
```

## What I'd add next

- Audit log of who changed which flag
- Separate read keys per environment (dev / staging / prod)
- Streaming updates to the SDK instead of polling
