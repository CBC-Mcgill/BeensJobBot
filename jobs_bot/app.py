import asyncio
from typing import Optional

import aiohttp
import discord
from discord.ext import tasks

from .config import DISCORD_TOKEN, MAX_SEND, POLL_SECONDS, ROLE_ID_LOVES
from .db import db_filter_new, db_get_state, db_init, db_mark_seen, db_set_state
from .formatting import build_job_embed, role_mention
from .scrapers import build_scrapers


class InternshipBot(discord.Client):
    def __init__(self, *, conn, **kwargs):
        super().__init__(**kwargs)
        self.conn = conn
        self.http_session: Optional[aiohttp.ClientSession] = None

    async def setup_hook(self) -> None:
        self.http_session = aiohttp.ClientSession()
        poll_loop.start()

    async def close(self) -> None:
        if self.http_session:
            await self.http_session.close()
        await super().close()


intents = discord.Intents.default()
client = InternshipBot(conn=db_init(), intents=intents)
SCRAPERS = build_scrapers()


@tasks.loop(seconds=POLL_SECONDS)
async def poll_loop() -> None:
    if not client.is_ready():
        return

    assert client.http_session is not None
    session = client.http_session

    for scraper in SCRAPERS:
        try:
            await _run_scraper(scraper, session)
        except Exception as exc:
            print(f"[poll_loop:{scraper.id}] error: {exc}")


@poll_loop.before_loop
async def before_poll_loop() -> None:
    await client.wait_until_ready()


def _state_key(source_id: str, key: str) -> str:
    return f"{source_id}:{key}"


async def _run_scraper(scraper, session: aiohttp.ClientSession) -> None:
    channel = client.get_channel(scraper.config.channel_id)
    if channel is None:
        try:
            channel = await client.fetch_channel(scraper.config.channel_id)
        except Exception:
            return

    result = await scraper.fetch(session)
    last_version = db_get_state(client.conn, _state_key(scraper.id, "version"))
    backfill_pending = db_get_state(client.conn, _state_key(scraper.id, "backfill_pending")) == "1"

    print(
        "scraper:",
        scraper.id,
        "version:",
        result.version,
        "last_version:",
        last_version,
        "backfill_pending:",
        backfill_pending,
    )
    if last_version == result.version and not backfill_pending:
        return

    new_jobs = db_filter_new(
        client.conn,
        result.jobs,
        scraper.id,
        legacy_unscoped_keys=scraper.config.legacy_unscoped_keys,
    )
    if not new_jobs:
        db_set_state(client.conn, _state_key(scraper.id, "version"), result.version)
        db_set_state(client.conn, _state_key(scraper.id, "backfill_pending"), "0")
        return

    batch = new_jobs[:MAX_SEND]

    db_mark_seen(client.conn, [job.key for job in batch], scraper.id)
    db_set_state(client.conn, _state_key(scraper.id, "version"), result.version)
    db_set_state(
        client.conn,
        _state_key(scraper.id, "backfill_pending"),
        "1" if len(new_jobs) > len(batch) else "0",
    )

    allowed = discord.AllowedMentions(roles=True, users=False, everyone=False)

    total = len(batch)
    embeds = [
        build_job_embed(job, idx=i, total=total, source_label=scraper.display_name)
        for i, job in enumerate(batch, start=1)
    ]
    # Discord allows up to 10 embeds per message.
    for i in range(0, len(embeds), 10):
        await channel.send(embeds=embeds[i : i + 10], allowed_mentions=allowed)
        await asyncio.sleep(1)

    ping_roles = [role_mention(ROLE_ID_LOVES)]
    ping_roles.extend(role_mention(role_id) for role_id in scraper.config.role_ids)
    ping_text = " ".join(filter(None, ping_roles)).strip()

    if ping_text:
        await channel.send(
            content=f"{ping_text} **{total}** new posting(s) above. ",
            allowed_mentions=allowed,
        )


def run() -> None:
    if not DISCORD_TOKEN:
        raise SystemExit("Missing DISCORD_TOKEN")
    if not SCRAPERS:
        raise SystemExit("No scrapers configured. Set at least one channel ID.")

    client.run(DISCORD_TOKEN)
