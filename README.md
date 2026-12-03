<img width="1028" height="838" alt="Screenshot 2026-12-03 053125" src="https://github.com/user-attachments/assets/9da43cf3-7e76-4ad7-bda5-7e9e051dbb4b" />







<img width="625" height="750" alt="Screenshot 2026-12-03 053137" src="https://github.com/user-attachments/assets/5537ff08-91fb-410d-a672-bb5aaca4d692" />





A small full-stack task management app built for the Web Development Intern assessment.

- **Frontend:** Next.js (App Router, plain CSS)
- **Backend:** Django + Django REST Framework
- **Database:** MongoDB 
- **Auth:** JWT tokens, with rate limiting on the login endpoint

Users log in, see only their own tasks, and can add, edit, delete, and mark tasks
as pending or completed, with a filter for All / Pending / Completed.

---

## Requirements

- Python 3.10+
- Node.js 18+
- MongoDB running locally on `mongodb://localhost:27017`
  (a free MongoDB Atlas cluster works too - just change `MONGODB_URI`)

---

## Setup

### 1. Backend

```bash
cd backend

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env            # Windows: copy .env.example .env

python manage.py seed           # creates the demo user + a few sample tasks
python manage.py runserver      # http://localhost:8000
```

There are no Django migrations to run - MongoDB creates the collections on the
first write, and we are not using Django's ORM at all.

### 2. Frontend

In a second terminal:

```bash
cd frontend

npm install
cp .env.local.example .env.local   # Windows: copy .env.local.example .env.local

npm run dev                        # http://localhost:3000
```

Open http://localhost:3000 and log in.

---

## Test login

| Username   | Password    |
| ---------- | ----------- |
| `testuser` | `Test@1234` |
| `priya`    | `Priya@1234` |

`testuser` is seeded with a few sample tasks. `priya` starts empty - handy for
checking that one user cannot see the other's tasks.

---

## API

Base URL: `http://localhost:8000/api`

| Method | Endpoint        | Auth | Description                                    |
| ------ | --------------- | ---- | ---------------------------------------------- |
| GET    | `/health/`      | no   | Simple health check                            |
| POST   | `/auth/login/`  | no   | Returns a JWT. Rate limited to 5 requests/min  |
| POST   | `/auth/logout/` | yes  | Invalidates the current token                  |
| GET    | `/auth/me/`     | yes  | Current user, used to validate a stored token  |
| GET    | `/tasks/`       | yes  | List tasks. `?status=all\|pending\|completed`  |
| POST   | `/tasks/`       | yes  | Create a task                                  |
| GET    | `/tasks/<id>/`  | yes  | Get one task                                   |
| PATCH  | `/tasks/<id>/`  | yes  | Update title, description or status            |
| DELETE | `/tasks/<id>/`  | yes  | Delete a task                                  |

Protected endpoints expect the token in the header:

```
Authorization: Bearer <token>
```

### Status codes used

| Code | When                                                            |
| ---- | --------------------------------------------------------------- |
| 200  | Successful read or update                                        |
| 201  | Task created                                                     |
| 204  | Task deleted                                                     |
| 400  | Validation failed (missing title, bad status value, bad filter)  |
| 401  | Bad credentials, or a missing / expired / logged-out token       |
| 404  | Task does not exist, or belongs to another user                  |
| 429  | More than 5 login attempts in a minute                           |
| 503  | The database could not be reached                                |

Quick check with curl:

```bash
# login
curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"Test@1234"}'

# list tasks
curl http://localhost:8000/api/tasks/ -H "Authorization: Bearer <token>"
```

---

## How authentication works

1. `POST /api/auth/login/` checks the username and the PBKDF2 password hash.
2. On success the server signs a JWT containing the user id, username, a unique
   token id (`jti`) and an expiry (8 hours by default).
3. The frontend stores the token in `localStorage` and sends it on every request.
4. `JWTAuthentication` (`accounts/authentication.py`) decodes the token, checks it
   has not been logged out, and loads the matching user. Everything downstream
   uses `request.user`, so a view never has to trust an id sent by the client.
5. `POST /api/auth/logout/` stores the token's `jti` in a `blacklisted_tokens`
   collection until the token would have expired anyway, so an already issued
   token stops working. Mongo deletes those documents automatically with a TTL
   index.

**Rate limiting:** `accounts/throttles.py` defines a DRF throttle keyed on the
client IP with a rate of `5/min` (set in `REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]`).
It is applied only to the login view, so a sixth attempt within the same minute
gets a `429` instead of being checked against the database.

---

## Database schema

Two collections, both simple.

**users**

| Field        | Type     | Notes                                |
| ------------ | -------- | ------------------------------------ |
| `_id`        | ObjectId | Primary key                          |
| `username`   | String   | Unique, 3-50 characters              |
| `password`   | String   | PBKDF2 hash - never the raw password |
| `created_at` | DateTime |                                      |

**tasks**

| Field         | Type     | Notes                                        |
| ------------- | -------- | -------------------------------------------- |
| `_id`         | ObjectId | Primary key                                  |
| `owner`       | ObjectId | Reference to a user; deleted with the user   |
| `title`       | String   | Required, up to 200 characters               |
| `description` | String   | Optional, up to 1000 characters              |
| `status`      | String   | `pending` or `completed` (default `pending`) |
| `created_at`  | DateTime |                                              |
| `updated_at`  | DateTime |                                              |

A compound index on `(owner, -created_at)` backs the dashboard query, since tasks
are always listed for one user, newest first.

**Why users only see their own tasks:** every task query filters by
`owner=request.user` rather than fetching the task and comparing afterwards. A
task belonging to someone else returns `404`, so the existence of another user's
task is never revealed.

A third collection, `blacklisted_tokens`, holds logged-out token ids and empties
itself through a TTL index.

---

## Project structure

```
backend/
  config/            Django settings, root URLs
  accounts/          User model, JWT helpers, login/logout, throttle, seed command
  tasks/             Task model, serializers, task views
  manage.py
  requirements.txt

frontend/
  app/
    login/           Login page
    dashboard/       Task dashboard
    globals.css      All the styling
  components/        TaskForm, TaskItem
  lib/
    api.js           fetch wrapper, attaches the token, turns errors into messages
    auth.js          localStorage helpers
```

---


## Notes and known limitations

- The token is kept in `localStorage`, which is simple but readable by any script
  on the page. An httpOnly cookie would be the next step for a real deployment.
- Throttle counters live in Django's in-memory cache, so they reset on restart
  and are per-process. Redis would be the fix if this ran on more than one worker.
- There is no signup endpoint - users are created with `python manage.py seed`,
  which was enough for this assessment.
