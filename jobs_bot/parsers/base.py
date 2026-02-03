from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List

from ..models import Job


class ParserStrategy(ABC):
    @abstractmethod
    def parse(self, payload: str) -> List[Job]:
        raise NotImplementedError
