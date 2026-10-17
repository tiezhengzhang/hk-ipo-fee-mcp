from __future__ import annotations
from typing import Iterable, Optional
from ..models import IPO, Announcement

class ComplianceError(RuntimeError):
    """Raised when a source would be used in a way its terms do not permit."""

class Source:
    name = "base"
    license = None
    def list_ipos(self, since: Optional[str] = None) -> Iterable[IPO]:
        return []
    def search_announcements(self, stock_code=None, from_date=None, to_date=None,
                             category=None, keyword=None) -> list[Announcement]:
        raise NotImplementedError(f"{self.name} does not provide announcements")

def norm_code(code) -> str:
    s = "".join(ch for ch in str(code) if ch.isdigit())
    return s.zfill(5) if s else ""
