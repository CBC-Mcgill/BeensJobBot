import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Job:
    company: str
    role: str
    location: str
    apply_url: str
    category: str

    @property
    def key(self) -> str:
        def norm(value: str) -> str:
            return re.sub(r"\s+", " ", value.strip()).lower()

        return "|".join(map(norm, [self.company, self.role, self.location, self.apply_url, self.category]))
