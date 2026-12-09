# Indian Currency Intelligence Backend

## Start locally on Windows

```powershell
cd "D:\my code\Fake-Currency-Detection-System-main\Fake-Currency-Detection-System-main\backend"
python -m pip install -r requirements.txt
copy .env.example .env
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```

Open:

- API: `http://127.0.0.1:8000`
- Swagger: `http://127.0.0.1:8000/docs`
- Health: `http://127.0.0.1:8000/api/v1/health`

The application also preserves the original `Project_files` dataset and CV implementation outside this backend package.
