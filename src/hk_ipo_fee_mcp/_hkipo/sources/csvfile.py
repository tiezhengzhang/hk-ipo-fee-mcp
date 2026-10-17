"""Bring-your-own data: a CSV the user is licensed to use (vendor export, own research).
Columns: stock_code + any IPO field names (see models.IPO_FIELDS); optional columns
`source`, `url`, `license` apply to the whole row. Rows without `source` are rejected."""
from __future__ import annotations
import csv, datetime as dt
from ..models import IPO, IPO_FIELDS
from .base import Source, norm_code

NUM = {"offer_price": float, "lot_size": int, "shares_offered": int, "hk_public_shares": int,
       "public_oversubscription": float, "one_lot_success_rate": float, "first_day_close": float}

class CSVSource(Source):
    name = "user CSV"
    def __init__(self, path, default_source=None, default_license=None):
        self.path, self.default_source, self.default_license = path, default_source, default_license
    def list_ipos(self, since=None):
        out = []
        with open(self.path, newline="", encoding="utf-8-sig") as fh:
            for n, r in enumerate(csv.DictReader(fh), 2):
                srcname = r.get("source") or self.default_source
                if not srcname:
                    raise ValueError(f"{self.path}:{n} row has no source - refusing unattributed data")
                ipo = IPO(stock_code=norm_code(r["stock_code"]))
                prov = dict(source=srcname, url=r.get("url") or None, license=r.get("license") or self.default_license,
                            retrieved=dt.date.today().isoformat())
                for k in IPO_FIELDS[1:]:
                    v = (r.get(k) or "").strip()
                    if v:
                        ipo.set(k, NUM[k](v.replace(",", "")) if k in NUM else v, **prov)
                if since and (ipo.get("listing_date") or "") < since: continue
                out.append(ipo)
        return out
