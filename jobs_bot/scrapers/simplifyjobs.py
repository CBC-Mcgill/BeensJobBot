import aiohttp

from ..config import GITHUB_TOKEN
from ..github_api import fetch_text, github_get_readme_sha_and_raw_url
from ..parsers.simplify import SimplifyMarkdownParser
from .base import ScrapeResult, ScraperStrategy


class SimplifyJobsScraper(ScraperStrategy):
    OWNER = "SimplifyJobs"
    REPO = "Summer2026-Internships"
    BRANCH = "dev"
    README_PATH = "README.md"

    def __init__(self, config) -> None:
        super().__init__(config)
        self.parser = SimplifyMarkdownParser()

    async def fetch(self, session: aiohttp.ClientSession) -> ScrapeResult:
        sha, raw_url = await github_get_readme_sha_and_raw_url(
            session,
            owner=self.OWNER,
            repo=self.REPO,
            branch=self.BRANCH,
            readme_path=self.README_PATH,
            token=GITHUB_TOKEN,
        )
        markdown = await fetch_text(session, raw_url)
        jobs = self.parser.parse(markdown)
        return ScrapeResult(version=sha, jobs=jobs)
