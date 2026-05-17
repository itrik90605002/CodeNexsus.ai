# NOVA.ai

NOVA.ai is a Flask-based multi-agent AI chatbot starter application with a full frontend, backend, database persistence, OpenAI integration points, and specialist agents for text, OCR, documents, audio, video, media editing, sentiment analysis, and astrology.

It runs locally with SQLite by default and can switch to MySQL by configuration.

## What Is Included

- Responsive HTML5/CSS3/JavaScript chat UI
- Flask backend with JSON and multipart upload APIs
- Chat history stored in SQL via SQLAlchemy
- SQLite local default and MySQL-ready configuration
- OpenAI Responses API integration for LLM reasoning and vision
- OpenAI speech-to-text and text-to-speech adapters
- OCR pipeline using Tesseract first, OpenAI vision fallback second
- Document extraction for `.txt`, `.md`, `.json`, `.csv`, `.pdf`, and `.docx`
- Audio upload and browser voice recording
- Video frame analysis and summary-video generation hooks
- Local photo editing with Pillow and optional OpenAI image editing
- Basic video editing hooks using MoviePy/FFmpeg
- Sentiment analysis agent
- Autocorrect agent
- Astrology specialist agent with safety boundaries
- Trusted-source guardrails for external knowledge prompts

## Architecture

```mermaid
flowchart LR
  UI["HTML/CSS/JS Frontend"] --> API["Flask API"]
  API --> DB["SQL DB: SQLite or MySQL"]
  API --> ORCH["Multi-Agent Orchestrator"]
  ORCH --> AUTO["AutoCorrect Agent"]
  ORCH --> SENT["Sentiment Agent"]
  ORCH --> OCR["OCR Agent"]
  ORCH --> DOC["Document Agent"]
  ORCH --> AUD["Audio Agent"]
  ORCH --> VID["Video Agent"]
  ORCH --> EDIT["Photo/Video Editor Agent"]
  ORCH --> ASTRO["Astrology Agent"]
  ORCH --> LLM["OpenAI Service"]
  LLM --> OAI["Responses, Vision, STT, TTS, Image APIs"]
```

## Project Structure

```text
NOVA.ai/
  app/
    agents/              Multi-agent task handlers
    services/            OpenAI, prompt, and file services
    static/
      css/styles.css     Frontend styling
      js/app.js          Chat UI logic
      uploads/           User uploads
      generated/         Generated audio/video/image outputs
    templates/index.html Main web app
    models.py            SQL tables
    routes.py            Flask routes
  docs/
    ARCHITECTURE.md
    DATASETS.md
    DEPLOYMENT.md
  tests/
    test_smoke.py
  config.py
  run.py
  requirements.txt
  .env.example
```

## Run In VS Code

1. Open this folder in VS Code.
2. Create a virtual environment.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If `py` is not available, install Python 3.11+ and select it in VS Code.

3. Install dependencies.

```powershell
pip install -r requirements.txt
```

4. Create `.env`.

```powershell
Copy-Item .env.example .env
```

5. Add your OpenAI API key in `.env`.

```env
OPENAI_API_KEY=your_key_here
```

6. Start the app.

```powershell
flask --app run.py run --debug
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000).

## MySQL Setup

SQLite works automatically. To use MySQL:

```sql
CREATE DATABASE nova_ai CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Then set:

```env
USE_MYSQL=true
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=nova_ai
```

The app creates tables on startup. For production, replace `db.create_all()` with Flask-Migrate/Alembic migrations.

## Model Defaults

The app defaults to:

- Chat/reasoning: `gpt-5.4-mini`
- Higher-reasoning option: `gpt-5.5`
- Speech-to-text: `gpt-4o-transcribe`
- Text-to-speech: `gpt-4o-mini-tts`
- Image editing: `gpt-image-2`

These are configured in `.env`, so you can change them without editing code.

## Production Notes

- Use HTTPS.
- Store uploads outside the repository or in object storage.
- Run virus scanning for file uploads.
- Add user authentication before public deployment.
- Use migrations instead of automatic table creation.
- Add rate limiting.
- Move long-running video/audio processing to a queue such as Celery or RQ.
- Keep API keys in platform secrets, never in source control.

## Important Limitations

This is a strong production-oriented starter, not a fully trained proprietary LLM. The app integrates external LLMs and provides dataset guidance for future fine-tuning. For high-accuracy Marwari, Sanskrit, and handwritten OCR, you should plan a dataset and evaluation phase before production release.
