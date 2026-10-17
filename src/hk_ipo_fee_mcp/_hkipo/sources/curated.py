"""User-curated facts: data/curated/<code>.json, each field {"value":..,"source":..,"url":..}.
Use for facts a human verified (e.g. read in a prospectus for personal use, or from a
licensed vendor export). Fields without a citation URL are rejected."""
from __future__ import annotations
import json, pathlib
from ..models import IPO, Fact
from .base import Source, norm_code

class CuratedSource(Source):
    name = "curated"
    def __init__(self, folder):
        self.folder = pathlib.Path(folder)

    def list_ipos(self, since=None):
        out = []
        for p in sorted(self.folder.glob("*.json")):
            d = json.loads(p.read_text("utf-8"))
            ipo = IPO(stock_code=norm_code(d["stock_code"]), ids=d.get("ids", {}))
            for k, f in d.get("facts", {}).items():
                if f.get("value") is None:
                    continue
                if not f.get("url"):
                    raise ValueError(f"{p.name}:{k} has no citation url - refusing uncited data")
                ipo.facts[k] = Fact(**f)
            if since and (ipo.get("listing_date") or "") < since:
                continue
            out.append(ipo)
        return out
