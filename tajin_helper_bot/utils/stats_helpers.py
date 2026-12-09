import discord
from typing import Optional

CF_STATS_TITLE = "CurseForge Stats Updated!"
MR_STATS_TITLE = "Modrinth Stats Updated!"
TS_STATS_TITLE = "Thunderstore Stats Updated!"


def fmt_diff(diff: int, format_fn) -> str:
    prefix = "+" if diff > 0 else ""
    return f"{prefix}{format_fn(diff)}"


async def get_last_posted_stats(
    channel: discord.TextChannel,
    bot_user: discord.ClientUser,
    title_prefix: str,
) -> Optional[dict[str, int]]:
    async for message in channel.history(limit=200):
        if message.author != bot_user:
            continue
        for embed in message.embeds:
            if embed.title and embed.title.startswith(title_prefix):
                stats: dict[str, int] = {}
                for field in embed.fields:
                    raw = field.value.replace("**", "").replace(",", "").strip()
                    try:
                        value = int(raw)
                    except ValueError:
                        continue
                    if field.name == "Total Downloads":
                        stats["total_downloads"] = value
                    elif field.name == "Projects":
                        stats["project_count"] = value
                    elif field.name == "Followers":
                        stats["followers"] = value
                    elif field.name == "Likes":
                        stats["likes"] = value
                if stats:
                    return stats
    return None
