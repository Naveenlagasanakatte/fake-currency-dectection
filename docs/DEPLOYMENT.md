# Local Deployment and Production Notes

## Windows Development

```powershell
cd "D:\my code\Fake-Currency-Detection-System-main\Fake-Currency-Detection-System-main\backend"
python -m pip install -r requirements.txt
copy .env.example .env
python -m alembic upgrade head
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Open `http://127.0.0.1:8000/` for the application and `http://127.0.0.1:8000/docs` for Swagger.

## Production

- Use HTTPS for browser webcam access.
- Set `APP_ENV=production`.
- Set a restrictive `ALLOWED_ORIGINS` list.
- Set persistent absolute `DATABASE_URL` and `UPLOAD_DIR` values.
- Run behind a reverse proxy with upload-size limits.
- Run Uvicorn with a production process manager rather than `--reload`.
- Back up SQLite before migrations or application upgrades.
- Do not publicly expose the upload directory.
- Keep PDF, video, report and annotation limits conservative.

## Render Blueprint

The repository root contains `render.yaml` for a free Render web service. In the Render dashboard, create a Blueprint from the GitHub repository and apply it. The Blueprint installs `backend/requirements.txt`, runs Alembic migrations before starting Uvicorn, checks `/api/v1/health`, and disables API-key checks for this public demo.

The free service stores SQLite data and uploads on the instance's ephemeral filesystem. Restarts and redeploys can remove scan history and files. Anyone can upload and analyze files, view shared scan history, and delete scans. Do not upload sensitive files. Enable authentication and implement per-user authorization before using this for private or multi-user workloads.

## Authentication Decision

API-key authentication is controlled by `AUTH_ENABLED` and defaults to disabled. When enabled, `API_KEY` must be configured and API clients must send it in the `X-API-Key` header. The Render demo sets `AUTH_ENABLED=false` so the browser app works without prompting for a key. This gives every visitor access to the shared API and scan data. Do not expose a key-free instance to untrusted users if its data must remain private.
