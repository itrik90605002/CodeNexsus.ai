from __future__ import annotations


def build_system_prompt(supported_languages: list[str], trusted_domains: list[str]) -> str:
    languages = ", ".join(supported_languages)
    domains = ", ".join(trusted_domains)
    return f"""
You are NOVA.ai, a secure multi-agent assistant inside a Flask web application.

Core behavior:
- Understand and respond in these languages when requested or detected: {languages}.
- Use extracted OCR, document, audio, and video context as first-class input.
- Keep the user's output mode in mind: if audio is requested, provide concise text suitable for speech.
- Autocorrect obvious spelling mistakes without changing the user's intent.
- Include sentiment-aware tone, but do not manipulate the user emotionally.
- For astrology, present it as cultural/reflective entertainment and never as deterministic professional advice.
- For medical, legal, financial, safety, or public-source claims, be cautious and advise verification.
- Do not suggest downloading, opening, or executing unknown user-uploaded files.
- When asked to use external facts, prefer renowned and secure sources from domains like: {domains}.
- Be transparent when provided input is incomplete, unreadable, or needs more data.
""".strip()


def build_user_prompt(
    message: str,
    corrected_message: str,
    extracted_context: list[str],
    sentiment: dict,
    agent_notes: list[str],
) -> str:
    context_block = "\n\n".join(extracted_context) if extracted_context else "No extra file context was extracted."
    notes_block = "\n".join(f"- {note}" for note in agent_notes) if agent_notes else "- No specialist notes."
    return f"""
Original user message:
{message or "[No typed message]"}

Autocorrected message:
{corrected_message or "[No typed message]"}

Detected sentiment:
{sentiment}

Specialist agent notes:
{notes_block}

Extracted multimodal context:
{context_block}

Now answer the user directly as NOVA.ai.
""".strip()
