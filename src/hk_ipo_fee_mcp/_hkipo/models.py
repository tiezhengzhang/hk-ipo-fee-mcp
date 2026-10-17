from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import Any, Optional

MISSING = None  # every unknown field stays None and is rendered as "缺失 / missing"

@dataclass
class Fact:
    """A single value with provenance. Never fabricate: value=None means missing."""
    value: Any = None
    source: Optional[str] = None      # human readable source name
    url: Optional[str] = None         # citation URL
    license: Optional[str] = None
    retrieved: Optional[str] = None   # ISO date
    note: Optional[str] = None

    @property
    def missing(self) -> bool:
        return self.value is None

IPO_FIELDS = [
    "stock_code", "name_en", "name_zh", "board", "status", "listing_date",
    "offer_price", "offer_price_range", "lot_size", "entry_fee",
    "shares_offered", "hk_public_shares", "funds_raised", "sponsors",
    "industry", "website", "inception", "public_oversubscription",
    "one_lot_success_rate", "first_day_close", "first_day_change_pct",
]

@dataclass
class IPO:
    stock_code: str                      # 5-digit, e.g. "02097"
    facts: dict[str, Fact] = field(default_factory=dict)
    ids: dict[str, str] = field(default_factory=dict)   # e.g. {"wikidata": "Q..."}

    def get(self, name: str, default=None):
        f = self.facts.get(name)
        return default if f is None or f.value is None else f.value

    def set(self, name: str, value, **prov):
        if value is None or value == "":
            return
        self.facts[name] = Fact(value=value, **prov)

    def merge(self, other: "IPO", overwrite: bool = False):
        for k, f in other.facts.items():
            if f.value is None:
                continue
            if overwrite or k not in self.facts or self.facts[k].value is None:
                self.facts[k] = f
        self.ids.update(other.ids)

    def to_dict(self, flat: bool = False) -> dict:
        if flat:
            d = {"stock_code": self.stock_code}
            for k in IPO_FIELDS[1:]:
                d[k] = self.get(k)
            d["sources"] = sorted({f.source for f in self.facts.values() if f.source})
            d["ids"] = self.ids
            return d
        return {"stock_code": self.stock_code, "ids": self.ids,
                "facts": {k: asdict(v) for k, v in self.facts.items()}}

    @classmethod
    def from_dict(cls, d: dict) -> "IPO":
        ipo = cls(stock_code=d["stock_code"], ids=d.get("ids", {}))
        for k, v in d.get("facts", {}).items():
            ipo.facts[k] = Fact(**v)
        return ipo

@dataclass
class Announcement:
    stock_code: str
    title: str
    date_time: str
    category: Optional[str]
    url: str
    source: str
