from typing import List

from ..config import SIMPLIFY_CHANNEL_ID, SIMPLIFY_ROLE_ID
from .base import ScraperConfig, ScraperStrategy
from .simplifyjobs import SimplifyJobsScraper


def build_scrapers() -> List[ScraperStrategy]:
    scrapers: List[ScraperStrategy] = []

    if SIMPLIFY_CHANNEL_ID:
        config = ScraperConfig(
            name="simplifyjobs",
            display_name="SimplifyJobs",
            channel_id=SIMPLIFY_CHANNEL_ID,
            role_ids=tuple(role_id for role_id in [SIMPLIFY_ROLE_ID] if role_id),
            legacy_unscoped_keys=True,
        )
        scrapers.append(SimplifyJobsScraper(config))

    return scrapers
