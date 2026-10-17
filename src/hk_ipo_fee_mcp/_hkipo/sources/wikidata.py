"""Wikidata (CC0) - companies with a stock-exchange (P414) = HKEX (Q496672) statement.
Usage policy: https://www.mediawiki.org/wiki/Wikidata_Query_Service/User_Manual#Query_limits
robots.txt on query.wikidata.org disallows /sparql for *crawlers*; Wikimedia's own policies
explicitly allow programmatic API/SPARQL clients that send a descriptive User-Agent with
contact info and keep request rates low:
  https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy
  https://www.mediawiki.org/wiki/Wikidata_Query_Service/User_Manual#Query_limits
So this source uses respect_robots=False deliberately, sends ONE query per refresh, >=2s apart."""
from __future__ import annotations
import datetime as dt
from typing import Optional
from ..http import PoliteSession, WIKIMEDIA_UA
from ..models import IPO
from .base import Source, norm_code

ENDPOINT = "https://query.wikidata.org/sparql"
QUERY = """
SELECT ?c ?enLabel ?zh ?zhhk ?zhhans ?zhcn ?zhtw ?mul ?ticker ?start ?end ?inception ?website ?industryLabel WHERE {
  ?c p:P414 ?st . ?st ps:P414 wd:Q496672 .
  ?st pq:P249 ?ticker .
  OPTIONAL { ?st pq:P580 ?start }
  OPTIONAL { ?st pq:P582 ?end }
  OPTIONAL { ?c wdt:P571 ?inception }
  OPTIONAL { ?c wdt:P856 ?website }
  OPTIONAL { ?c wdt:P452 ?industry . ?industry rdfs:label ?industryLabel FILTER(LANG(?industryLabel)="en") }
  OPTIONAL { ?c rdfs:label ?enLabel FILTER(LANG(?enLabel)="en") }
  OPTIONAL { ?c rdfs:label ?zh FILTER(LANG(?zh)="zh") }
  OPTIONAL { ?c rdfs:label ?zhhk FILTER(LANG(?zhhk)="zh-hk") }
  OPTIONAL { ?c rdfs:label ?zhhans FILTER(LANG(?zhhans)="zh-hans") }
  OPTIONAL { ?c rdfs:label ?zhcn FILTER(LANG(?zhcn)="zh-cn") }
  OPTIONAL { ?c rdfs:label ?zhtw FILTER(LANG(?zhtw)="zh-tw") }
  OPTIONAL { ?c rdfs:label ?mul FILTER(LANG(?mul)="mul") }
}"""

class WikidataSource(Source):
    name = "Wikidata"
    license = "CC0 1.0"

    def __init__(self, session: Optional[PoliteSession] = None):
        self.http = session or PoliteSession(min_interval=2.0, respect_robots=False, user_agent=WIKIMEDIA_UA)

    def fetch_raw(self) -> list[dict]:
        r = self.http.get(ENDPOINT, params={"query": QUERY, "format": "json"},
                          headers={"Accept": "application/sparql-results+json"})
        return r.json()["results"]["bindings"]

    def list_ipos(self, since: Optional[str] = None):
        today = dt.date.today().isoformat()
        # group rows per (code, qid); HK codes get reused, so when several items claim a
        # code, keep the one with the most recent listing start date (= current holder).
        cands: dict[str, dict[str, list]] = {}
        for b in self.fetch_raw():
            v = {k: x["value"] for k, x in b.items()}
            code = norm_code(v.get("ticker"))
            if not code or v.get("end"):
                continue
            qid = v["c"].rsplit("/", 1)[-1]
            cands.setdefault(code, {}).setdefault(qid, []).append(v)
        out = []
        for code, items in cands.items():
            def latest(rows):
                st = [r["start"] for r in rows if r.get("start") and not r["start"].startswith("-")]
                return max(st) if st else ""
            qid, rows = max(items.items(), key=lambda kv: latest(kv[1]))
            url = f"https://www.wikidata.org/wiki/{qid}"
            prov = dict(source="Wikidata", url=url, license="CC0 1.0", retrieved=today)
            ipo = IPO(stock_code=code, ids={"wikidata": qid})
            first = lambda k: next((r[k] for r in rows if r.get(k)), None)
            ipo.set("name_en", first("enLabel") or first("mul"), **prov)
            ipo.set("name_zh", first("zhhk") or first("zh") or first("zhhans") or first("zhcn") or first("zhtw"), **prov)
            if latest(rows):
                ipo.set("listing_date", latest(rows)[:10], **prov,
                        note="Wikidata 'start time' of HKEX listing statement; community-maintained, verify")
            if first("inception"):
                ipo.set("inception", first("inception")[:10], **prov)
            ipo.set("website", first("website"), **prov)
            ipo.set("industry", first("industryLabel"), **prov)
            if len(items) > 1:
                ipo.ids["wikidata_code_collisions"] = ",".join(q for q in items if q != qid)
            out.append(ipo)
        if since:
            out = [i for i in out if (i.get("listing_date") or "") >= since]
        return out
