"""Wikipedia (CC BY-SA 4.0): returns IPO-related sentences with a permanent revision link.
We do NOT auto-extract numbers into facts (too error-prone); sentences are evidence
for a human curator, who writes data/curated/<code>.json with citations."""
from __future__ import annotations
import re
from typing import Optional
from ..http import PoliteSession, WIKIMEDIA_UA

API = "https://{lang}.wikipedia.org/w/api.php"
PAT = re.compile(r"(initial public offering|\bIPO\b|HK\$|oversubscri|first day of trading|上市|招股|公開發售|首日)", re.I)

class WikipediaSource:
    name = "Wikipedia"
    license = "CC BY-SA 4.0"
    def __init__(self, session: Optional[PoliteSession] = None):
        self.http = session or PoliteSession(min_interval=1.0, respect_robots=False, user_agent=WIKIMEDIA_UA)  # API use per Wikimedia API:Etiquette

    def ipo_evidence(self, title: str, lang: str = "en") -> dict:
        r = self.http.get(API.format(lang=lang), params=dict(
            action="query", prop="extracts|revisions", rvprop="ids|timestamp",
            explaintext=1, format="json", redirects=1, titles=title))
        page = next(iter(r.json()["query"]["pages"].values()))
        text = page.get("extract", "") or ""
        sents = re.split(r"(?<=[.。])\s+(?=[A-Z\u4e00-\u9fff])", text)
        hits = [s.strip() for s in sents if PAT.search(s)]
        rev = (page.get("revisions") or [{}])[0].get("revid")
        return {"title": page.get("title"), "revid": rev,
                "url": f"https://{lang}.wikipedia.org/w/index.php?oldid={rev}" if rev else None,
                "license": self.license, "sentences": hits}
