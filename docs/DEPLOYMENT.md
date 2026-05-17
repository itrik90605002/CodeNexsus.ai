# Deployment Guide

## Local Development

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
flask --app run.py run --debug
```

## Linux Server

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
gunicorn "run:app" --bind 0.0.0.0:8000 --workers 2 --timeout 180
```

Put Nginx or a cloud load balancer in front of Gunicorn and terminate HTTPS there.

## Environment Variables

| Variable | Purpose |
| --- | --- |
| `OPENAI_API_KEY` | Enables LLM, vision, transcription, TTS, and image edit adapters. |
| `DATABASE_URL` | Full SQLAlchemy DB URL. Takes priority over MySQL fields. |
| `USE_MYSQL` | Set to `true` to build URL from MySQL fields. |
| `MAX_CONTENT_LENGTH_MB` | Upload limit. |

## MySQL Production URL

```env
DATABASE_URL=mysql+pymysql://nova_user:strong_password@mysql-host:3306/nova_ai?charset=utf8mb4
```

## Security Checklist

- Add login/authentication.
- Enforce per-user authorization on sessions and uploads.
- Validate file extensions and MIME types per feature.
- Add antivirus scanning before processing uploads.
- Add rate limiting.
- Store generated media in object storage.
- Keep `.env` out of git.
- Disable Flask debug mode in production.
- Use migrations for schema changes.
