"""hkipo - Hong Kong IPO data core (compliance-first).

Data sources are pluggable. Only sources whose terms allow automated access and
reuse are enabled by default (Wikidata CC0, Wikipedia CC BY-SA, user-curated files).
This package never accesses HKEX/HKEXnews (their terms prohibit automated access).
"""
from .models import IPO, Fact, Announcement, MISSING
from .core import HKIPOData
from . import calc

__version__ = "0.1.0"
__all__ = ["IPO", "Fact", "Announcement", "MISSING", "HKIPOData", "calc"]
