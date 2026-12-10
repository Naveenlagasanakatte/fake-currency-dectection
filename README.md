<p align="center">
  <img src="docs/assets/indian-currency-intelligence.svg" alt="Indian Currency Intelligence logo: a white rupee symbol on a blue rounded square" width="112">
</p>

<h1 align="center">Indian Currency Intelligence System</h1>

<p align="center">
  <a href="https://fake-currency-detection-yugu.onrender.com/">Open the live project</a>
  &nbsp;·&nbsp;
  <a href="https://github.com/Naveenlagasanakatte/fake-currency-dectection">GitHub repository</a>
</p>

<p align="center">
  A Python-powered web application for experimental visual screening of Indian ₹500 banknote images, combining legacy ORB, SSIM, bleed-line and number-panel methods with a FastAPI backend and responsive browser interface.
</p>

> **Important:** This is not an official banknote authentication service. Its similarity scores are not calibrated probabilities of authenticity. Do not rely on this tool as the sole basis for accepting or rejecting currency.

## Features

- Upload and analyse JPG, JPEG, PNG, WEBP and BMP images.
- Upload PDFs for bounded page rendering and page-specific screening.
- Upload MP4, MOV and AVI videos for bounded sampled-frame screening.
- Capture and analyse a browser webcam frame (localhost or HTTPS).
- Review scan history, database-backed dashboard statistics and feature findings.
- Download a PDF report and inspect saved annotations and extracted media frames.
- SQLite persistence through SQLAlchemy, with Alembic migrations.

The analysis currently supports ₹500 notes. The presence of ₹2,000 source images in the preserved dataset does not mean ₹2,000 analysis is implemented.

## Requirements

- Python 3.10 or later
- Windows, macOS or Linux
- A modern browser; webcam access requires localhost or HTTPS

## Run locally on Windows

Open PowerShell at the repository root:

```powershell
cd .\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

```powershell
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```

Open:

- Web application: <https://fake-currency-detection-yugu.onrender.com/>
- Swagger API documentation: <https://fake-currency-detection-yugu.onrender.com/docs>
- Health check: <https://fake-currency-detection-yugu.onrender.com/api/v1/health>

The browser app does not require an API key in this demo configuration. API-key checks can be enabled for API clients by setting `AUTH_ENABLED=true` and configuring a private `API_KEY`.

## Deploy to Render

The repository includes a Render Blueprint in `render.yaml`. In Render, choose **New > Blueprint**, connect this repository, and apply the blueprint. The demo is configured for public, key-free access.

The included free service uses local SQLite and temporary instance storage. Scan history and uploaded files can be lost when the service restarts or redeploys. Everyone can upload and analyze files, view the same scan history, and delete scans. Do not upload sensitive files. Add user authentication and per-user authorization before using this for private or multi-user workloads. See [deployment notes](docs/DEPLOYMENT.md).

## API overview

All endpoints are under `/api/v1`.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | API, database and CV-template status |
| POST | `/upload/image` | Store an image for analysis |
| POST | `/upload/pdf` | Process bounded PDF pages |
| POST | `/upload/video` | Process sampled video frames |
| POST | `/camera/analyze` | Analyse a captured browser frame |
| POST | `/analyze/{scan_id}` | Analyse an uploaded image |
| GET | `/scans` | Search and paginate scan history |
| GET | `/scans/{scan_id}` | Read scan and analysis details |
| DELETE | `/scans/{scan_id}` | Delete a scan and its associated files |
| GET | `/scans/{scan_id}/preview` | Retrieve original uploaded media |
| GET | `/scans/{scan_id}/annotations` | Retrieve saved image annotation |
| GET | `/scans/{scan_id}/frames` | List PDF page/video frame artifacts |
| GET | `/scans/{scan_id}/report` | Generate/download a PDF report |
| GET | `/dashboard/stats` | Read database-derived dashboard counts |

The Render demo API is public and does not require an `X-API-Key` header. For other deployments, set `AUTH_ENABLED=true` and `API_KEY` to protect API endpoints; the health endpoint and Swagger schema remain public. See [API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md) for request and response details.

## Configuration

`backend/.env.example` lists supported settings, including:

- `DATABASE_URL` and `UPLOAD_DIR`
- `AUTH_ENABLED`, `API_KEY` and `ALLOWED_ORIGINS`
- Image, PDF and video upload/processing limits
- Video sampling interval and maximum sampled frames
- PDF page limit and render resolution
- Logging level and upload retention period

The SQLite database and uploaded files are created under `backend/data/` by default and are excluded from Git.

## Tests

From the repository root:

```powershell
python -m pip install -r .\Project_files\requirements.txt
python -m pip install -r .\backend\requirements.txt
python -m pytest .\Project_files\tests .\backend\tests -q
```

The test suites cover the computer-vision engine, API validation, real dataset image analysis, PDF/video/camera workflows, reports, preview, scan history and database relationships.

## Project layout

- `backend/` — FastAPI application, SQLAlchemy models, migrations and API tests
- `frontend/` — HTML, CSS and vanilla JavaScript web interface
- `Project_files/currency_intelligence/` — independent CV engine
- `Project_files/Dataset/` — preserved reference and note datasets
- `Project_files/Fake Notes/` — preserved fake-note examples
- `docs/` — technical assessment, API, deployment and implementation documentation

The original Tkinter scripts are preserved for reference and are separate from the web application's analysis workflow.

## Limitations and responsible use

- The CV thresholds are historical project values and have not been calibrated as authenticity probabilities.
- The reference dataset is limited and is not sufficient to establish scientific accuracy.
- PDF analysis processes bounded pages; video analysis processes sampled frames. Neither implies complete document/video authentication.
- Character-like regions in the number panel do not establish that a serial number is genuine.
- Local single-user access uses one configured API key, not individual accounts or per-user ownership. Do not expose this deployment to an untrusted network without adding proper user authentication and authorization.
- PDF/video work is synchronous and subject to configured size, duration, resolution, page and frame limits.

For production, configure HTTPS, restrictive CORS origins, persistent database/storage paths and a production ASGI deployment. See [DEPLOYMENT.md](docs/DEPLOYMENT.md).
