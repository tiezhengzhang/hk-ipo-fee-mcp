from __future__ import annotations
import json, pathlib, time
from typing import Optional
from .models import IPO
from .sources.base import Source, ComplianceError, norm_code

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_CACHE = ROOT / "data" / "cache" / "ipos.json"
DEFAULT_CURATED = ROOT / "data" / "curated"

class HKIPOData:
    """Facade: merges sources (later sources in `sources` override earlier ones),
    caches to JSON so downstream products (API/MCP/site/report) don't re-hit sources."""
    def __init__(self, sources: Optional[list[Source]] = None, cache_path=DEFAULT_CACHE,
                 ttl_seconds: int = 6 * 3600):
        if sources is None:
            from .sources.wikidata import WikidataSource
            from .sources.curated import CuratedSource
            sources = [WikidataSource(), CuratedSource(DEFAULT_CURATED)]
        self.sources = sources
        self.cache_path = pathlib.Path(cache_path) if cache_path else None
        self.ttl = ttl_seconds
        self._ipos: Optional[dict[str, IPO]] = None

    # ---------- loading ----------
    def refresh(self) -> dict[str, IPO]:
        merged: dict[str, IPO] = {}
        for src in self.sources:
            for ipo in src.list_ipos():
                if ipo.stock_code in merged:
                    merged[ipo.stock_code].merge(ipo, overwrite=True)
                else:
                    merged[ipo.stock_code] = ipo
        today = time.strftime("%Y-%m-%d")
        for i in merged.values():
            ld = i.get("listing_date")
            if ld and "status" not in i.facts:
                i.set("status", "listed" if ld <= today else "upcoming",
                      source="derived", note="derived from listing_date vs today")
        self._ipos = merged
        if self.cache_path:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            self.cache_path.write_text(json.dumps(
                {"generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                 "sources": [s.name for s in self.sources],
                 "ipos": [i.to_dict() for i in merged.values()]}, ensure_ascii=False, indent=1), "utf-8")
        return merged

    def _load(self) -> dict[str, IPO]:
        if self._ipos is not None:
            return self._ipos
        if self.cache_path and self.cache_path.exists() and \
                time.time() - self.cache_path.stat().st_mtime < self.ttl:
            d = json.loads(self.cache_path.read_text("utf-8"))
            self._ipos = {x["stock_code"]: IPO.from_dict(x) for x in d["ipos"]}
            return self._ipos
        return self.refresh()

    # ---------- queries ----------
    def list_ipos(self, since: Optional[str] = None, until: Optional[str] = None,
                  status: Optional[str] = None, limit: Optional[int] = None,
                  require_listing_date: bool = True) -> list[IPO]:
        res = list(self._load().values())
        if require_listing_date or since or until:
            res = [i for i in res if i.get("listing_date")]
        if since: res = [i for i in res if i.get("listing_date") >= since]
        if until: res = [i for i in res if i.get("listing_date") <= until]
        if status: res = [i for i in res if i.get("status") == status]
        res.sort(key=lambda i: (i.get("listing_date") or "", i.stock_code), reverse=True)
        return res[:limit] if limit else res

    def get_ipo(self, code) -> Optional[IPO]:
        return self._load().get(norm_code(code))

    def search(self, q: str, limit: int = 20) -> list[IPO]:
        q = q.lower().strip()
        out = [i for i in self._load().values()
               if q in i.stock_code or q in (i.get("name_en") or "").lower() or q in (i.get("name_zh") or "")]
        return sorted(out, key=lambda i: i.get("listing_date") or "", reverse=True)[:limit]

    def search_announcements(self, **kw):
        for s in self.sources:
            try:
                return s.search_announcements(**kw)
            except NotImplementedError:
                continue
        raise ComplianceError(
            "No announcement source is available: this package does not access HKEX/HKEXnews.")
