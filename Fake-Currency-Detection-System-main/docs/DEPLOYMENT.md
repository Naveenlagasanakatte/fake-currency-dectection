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

## Authentication Decision

No authentication is enabled for the initial local single-user deployment. The database and API do not establish per-user scan ownership. Do not expose this instance on an untrusted network until authentication and authorization are implemented.
