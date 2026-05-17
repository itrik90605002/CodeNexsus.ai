from __future__ import annotations

from urllib.parse import urlparse


class ResearchGuard:
    name = "ResearchGuard"

    def __init__(self, trusted_domains: list[str]):
        self.trusted_domains = trusted_domains

    def is_trusted_url(self, url: str) -> bool:
        host = urlparse(url).netloc.lower()
        return any(host == domain or host.endswith(f".{domain}") for domain in self.trusted_domains)

    def instruction(self) -> str:
        return "Use trusted domains only: " + ", ".join(self.trusted_domains)
