# NOVA.ai Architecture

## Goal

NOVA.ai accepts text, images, handwritten content, audio, video, and documents, then routes the work through specialist backend agents. The user sees one chat interface, while the server uses multiple task-specific agents.

## Request Flow

1. Frontend sends `multipart/form-data` to `/api/chat`.
2. Flask saves uploads safely under `app/static/uploads`.
3. Chat session and user message are stored in SQL.
4. `MultiAgentOrchestrator` classifies input and invokes agents.
5. Extracted text/context is merged into one prompt.
6. OpenAI service generates the final assistant response when configured.
7. The response is stored in SQL and returned to the frontend.
8. If audio output is requested, TTS creates an MP3 under `app/static/generated`.
9. If video summarization is requested, the video agent attempts to create a short summary MP4.

## Agents

| Agent | Responsibility |
| --- | --- |
| `AutoCorrectAgent` | Corrects common spelling mistakes before reasoning. |
| `SentimentAgent` | Detects positive/negative/neutral sentiment. |
| `OCRAgent` | Extracts typed or handwritten text from images. |
| `DocumentAgent` | Extracts content from text, PDF, DOCX, JSON, CSV, and similar files. |
| `AudioAgent` | Transcribes voice/audio files. |
| `VideoAgent` | Extracts frames, summarizes video content, and creates summary videos. |
| `MediaEditorAgent` | Performs local image/video edits and optional OpenAI image edits. |
| `AstrologyAgent` | Handles astrology/kundli/rashifal-style queries safely. |
| `ResearchGuard` | Adds trusted-source constraints to prompts. |

## Data Model

| Table | Purpose |
| --- | --- |
| `chat_sessions` | One row per conversation. |
| `chat_messages` | User and assistant messages with metadata and output URLs. |
| `uploaded_assets` | File metadata for each upload. |
| `agent_runs` | Reserved table for deeper tracing and analytics. |

## Recommended Production Upgrade Path

1. Add authentication and user accounts.
2. Add Alembic/Flask-Migrate.
3. Move uploads to S3, Azure Blob, or GCS.
4. Add Celery/RQ for video and OCR jobs.
5. Add Redis for job status and streaming.
6. Add moderation and malware scanning.
7. Add RAG with vector search for trusted-source documents.
8. Add evaluation datasets per language and task.
9. Add observability: traces, metrics, and audit logs.
