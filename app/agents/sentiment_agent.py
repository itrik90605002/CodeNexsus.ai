from __future__ import annotations


class SentimentAgent:
    name = "SentimentAgent"

    POSITIVE = {
        "good",
        "great",
        "excellent",
        "happy",
        "love",
        "thanks",
        "best",
        "awesome",
        "amazing",
        "धन्यवाद",
        "अच्छा",
        "શુભ",
        "સરસ",
    }
    NEGATIVE = {
        "bad",
        "sad",
        "angry",
        "hate",
        "worried",
        "problem",
        "issue",
        "error",
        "गलत",
        "दुख",
        "गुस्सा",
        "ખોટું",
        "દુખ",
    }

    def analyze(self, text: str) -> dict:
        tokens = {token.strip(".,!?;:()[]{}\"'").lower() for token in text.split()}
        positive = len(tokens & self.POSITIVE)
        negative = len(tokens & self.NEGATIVE)
        score = positive - negative
        if score > 0:
            label = "positive"
        elif score < 0:
            label = "negative"
        else:
            label = "neutral"
        return {"label": label, "score": score, "positive_hits": positive, "negative_hits": negative}
