from __future__ import annotations


class AutoCorrectAgent:
    name = "AutoCorrectAgent"

    COMMON_FIXES = {
        "teh": "the",
        "recieve": "receive",
        "resposibilty": "responsibility",
        "fron": "front",
        "modals": "models",
        "langauge": "language",
        "databse": "database",
        "analysing": "analyzing",
    }

    def __init__(self, enabled: bool = True):
        self.enabled = enabled

    def correct(self, text: str) -> str:
        if not self.enabled or not text:
            return text
        corrected_words = []
        for word in text.split():
            prefix = ""
            suffix = ""
            core = word
            while core and not core[0].isalnum():
                prefix += core[0]
                core = core[1:]
            while core and not core[-1].isalnum():
                suffix = core[-1] + suffix
                core = core[:-1]
            fixed = self.COMMON_FIXES.get(core.lower(), core)
            if core.istitle():
                fixed = fixed.title()
            corrected_words.append(f"{prefix}{fixed}{suffix}")
        return " ".join(corrected_words)
