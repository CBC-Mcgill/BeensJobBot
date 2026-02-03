import json
from typing import Tuple

import aiohttp

from .config import GITHUB_API


def _github_headers(token: str) -> dict:
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


async def github_get_readme_sha_and_raw_url(
    session: aiohttp.ClientSession,
    *,
    owner: str,
    repo: str,
    branch: str,
    readme_path: str,
    token: str,
) -> Tuple[str, str]:
    url = f"{GITHUB_API}/repos/{owner}/{repo}/contents/{readme_path}?ref={branch}"
    async with session.get(url, headers=_github_headers(token)) as resp:
        data = await resp.json()
        if resp.status != 200:
            raise RuntimeError(f"GitHub API error {resp.status}: {json.dumps(data)[:500]}")
        sha = data.get("sha", "")
        download_url = data.get("download_url", "")
        if not download_url:
            download_url = f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{readme_path}"
        return sha, download_url


async def fetch_text(session: aiohttp.ClientSession, url: str) -> str:
    async with session.get(url) as resp:
        if resp.status != 200:
            raise RuntimeError(f"fail fetch {resp.status}")
        return await resp.text()
