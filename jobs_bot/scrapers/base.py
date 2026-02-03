from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List

import aiohttp

from ..models import Job


@dataclass(frozen=True)
class ScrapeResult:
    version: str
    jobs: List[Job]


@dataclass(frozen=True)
class ScraperConfig:
    name: str
    channel_id: int
    role_ids: tuple[int, ...]
    display_name: str = ""
    legacy_unscoped_keys: bool = False


class ScraperStrategy(ABC):
    def __init__(self, config: ScraperConfig) -> None:
        self.config = config

    @property
    def id(self) -> str:
        return self.config.name

    @property
    def display_name(self) -> str:
        return self.config.display_name or self.config.name

    @abstractmethod
    async def fetch(self, session: aiohttp.ClientSession) -> ScrapeResult:
        raise NotImplementedError
