"""robots.txt: what a response to /robots.txt means, and what it allows.

The rules of the design (architecture, section 7.1):

- 200: the file's rules apply.
- 404 or 410: there is no file, so everything is allowed.
- 401 or 403: treated as "everything is disallowed" (conservative).
- 5xx, a timeout or a connection error: the rules are unknown. Nothing
  is fetched from the host until robots.txt can be read.
"""

from dataclasses import dataclass
from typing import Literal

from protego import Protego

RobotsStatus = Literal["rules", "allow_all", "disallow_all", "unavailable"]


@dataclass(frozen=True)
class RobotsPolicy:
    status: RobotsStatus
    body: str = ""

    def allows(self, url: str, user_agent: str) -> bool:
        if self.status == "allow_all":
            return True
        if self.status in ("disallow_all", "unavailable"):
            return False
        return Protego.parse(self.body).can_fetch(url, user_agent)

    def crawl_delay(self, user_agent: str) -> float | None:
        """Seconds the site asks us to wait between requests, if it says so."""
        if self.status != "rules":
            return None
        delay = Protego.parse(self.body).crawl_delay(user_agent)
        return float(delay) if delay is not None and delay > 0 else None

    def to_cache(self) -> dict[str, str]:
        return {"status": self.status, "body": self.body}

    @classmethod
    def from_cache(cls, data: dict[str, str]) -> "RobotsPolicy":
        return cls(status=data["status"], body=data.get("body", ""))  # type: ignore[arg-type]


def policy_from_response(status_code: int | None, body: str) -> RobotsPolicy:
    """Turn the answer to GET /robots.txt into a policy. None means no answer."""
    if status_code is None or status_code >= 500:
        return RobotsPolicy("unavailable")
    if status_code in (401, 403):
        return RobotsPolicy("disallow_all")
    if 200 <= status_code < 300:
        return RobotsPolicy("rules", body)
    # 404, 410 and the other 4xx: there is no usable file.
    return RobotsPolicy("allow_all")
