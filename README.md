# Backend - FastAPI Chat Moderation API

## Setup Instructions

All APIs run on a single port (8000). No separate ML service is needed.

### Step-by-Step Instructions

1. **Open a terminal/command prompt**

2. **Navigate to the backend directory:**
   ```bash
   cd backend
   ```

3. **Create a virtual environment (if not already done):**
   ```bash
   python -m venv .venv
   ```

4. **Activate the virtual environment:**
   
   **Windows:**
   ```bash
   .venv\Scripts\activate
   ```
   
   **macOS/Linux:**
   ```bash
   source .venv/bin/activate
   ```

5. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

6. **Copy environment configuration:**
   ```bash
   cp .env.example .env
   ```
   
   > **Note:** Edit `.env` to fill in your Supabase credentials (see "Supabase Setup" below).

7. **Start the server:**
   ```bash
   uvicorn app.main:app --reload
   ```
   
   The `--reload` flag enables auto-reload on code changes (for development only).

8. **Access the API:**
   - **Main URL:** <http://localhost:8000>
   - **Swagger Documentation:** <http://localhost:8000/docs>
   - **ReDoc Documentation:** <http://localhost:8000/redoc>

---

## Supabase Setup (Production Database)

The app uses **Supabase PostgreSQL** as its only database in every environment,
including local development.

### 1. Create a Supabase Project

1. Go to <https://supabase.com> and sign in/create an account.
2. Click **New Project**.
3. Choose a name, region, and database password.
4. Wait for the project to provision (1–2 minutes).

### 2. Get Your Credentials

From your Supabase project dashboard:

| Setting | Where to Find It |
|---|---|
| **Project URL** | `Settings > API > Project URL` |
| **Anon/Public Key** | `Settings > API > Project API keys > anon public` |
| **Service Role Key** | `Settings > API > Project API keys > service_role` (keep secret!) |
| **Database URL** | `Settings > Database > Connection string > URI` (or ORM under "Connection parameters") |

> **Important:** Use the **transaction** or **session pooler** connection string. We recommend the **ORM** connection string (it matches SQLAlchemy's expected `postgresql://` format).

Example connection string:

```text
postgresql://postgres.abcdef:your-password@aws-0-us-east-1.pooler.supabase.com:6543/postgres
```

### 3. Run the Migration Script

In your Supabase dashboard:

1. Go to **SQL Editor** → **New query**.
2. Copy the contents of `backend/supabase_migration.sql`.
3. Paste and click **Run**.

This creates the `users`, `chatrooms`, `messages`, and `moderation_logs` tables with indexes.

### 4. Configure `.env`

Update `backend/.env` with your values:

```env
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_KEY=your-anon-or-service-role-key
SUPABASE_DB_URL=postgresql://postgres.abcdef:your-password@aws-0-us-east-1.pooler.supabase.com:6543/postgres
```

The backend always uses `SUPABASE_DB_URL`, including when run locally. SQLite is not supported.

### 5. Run the Backend

```bash
uvicorn app.main:app --reload
```

On startup, the app will:
- Auto-create any missing tables (if you didn't run the SQL script).
- Seed demo users (`alice@example.com`, `bob@example.com`, `charlie@example.com` with password `Password123!`).

---

### Optional: Using the Supabase Client API

If you want to use the Supabase **client** (for auth, storage, realtime, etc.) in addition to PostgreSQL:

1. Set in `.env`:
   ```env
   USE_SUPABASE_CLIENT=true
   SUPABASE_URL=https://your-project-ref.supabase.co
   SUPABASE_KEY=your-anon-key
   ```
2. Use the `get_supabase_client()` helper from `app/database/session.py` in your services.

---
### Available APIs on Port 8000

- **Authentication:** `/auth/register`, `/auth/login`, `/auth/logout`, `/auth/reset-password`
- **Users:** `/users/me`, `/users`
- **Chat Rooms:** `/chatrooms`, `/chatrooms/{id}`
- **Messages:** `/chatrooms/{id}/messages`
- **Moderation:** `/moderate`
- **ML Model:** `/predict`
- **Health:** `/health`
- **Root:** `/`

The ML model (RoBERTa) is loaded automatically on startup for hate speech detection.

## Moderation Demo

Safe message:

```text
Hi, how are you?
```

Blocked demo trigger:

```text
blocked-demo
```

The detector is located at `app/moderation/detector.py`. Replace `predict_hate_speech()` with the trained RoBERTa/Bi-LSTM inference code later.
