import re

import discord

from .models import Job


def role_mention(role_id: int) -> str:
    return f"<@&{role_id}>" if role_id else ""


def nice_location(loc: str) -> str:
    if not loc:
        return "—"
    loc = loc.strip()
    loc = loc.replace("SF", "San Francisco").replace("NYC", "New York City")
    return loc


def nice_category(cat: str) -> str:
    return cat.strip() if cat else "—"


def nice_company(value: str) -> str:
    return (value or "").strip()


def nice_role(value: str) -> str:
    return (value or "").strip()


def short_host(url: str) -> str:
    try:
        host = re.sub(r"^https?://", "", url).split("/", 1)[0]
        host = host.replace("www.", "")
        if host.endswith("job-boards.greenhouse.io"):
            return "greenhouse.io"
        if host.endswith("boards.greenhouse.io"):
            return "greenhouse.io"
        if "lever.co" in host:
            return "lever.co"
        if "workday" in host:
            return "workday"
        return host
    except Exception:
        return "link"


def build_job_embed(job: Job, *, idx: int, total: int, source_label: str) -> discord.Embed:
    company = nice_company(job.company)
    role = nice_role(job.role)

    title = role or company or "New internship"
    apply_host = short_host(job.apply_url)

    embed = discord.Embed(
        title=title,
        url=job.apply_url,
        color=discord.Color.teal(),
    )

    if company and role:
        embed.description = f"**{company}**"

    embed.add_field(name="📍 Location", value=nice_location(job.location), inline=True)
    embed.add_field(name="🏷️ Category", value=nice_category(job.category), inline=True)
    embed.add_field(name="🔗 Apply", value=f"[{apply_host}]({job.apply_url})", inline=True)

    embed.set_footer(text=f"{source_label} • Batch {idx}/{total}")
    embed.timestamp = discord.utils.utcnow()
    return embed
