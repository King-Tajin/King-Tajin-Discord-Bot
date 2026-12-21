import discord
from datetime import datetime, timezone

EMBED_DESCRIPTION_LIMIT = 4000
FIELD_VALUE_LIMIT = 1000


def _text(value, default: str = "unknown", limit: int = 100) -> str:
    if value is None or value == "":
        return default
    text = str(value).replace("`", "'").replace("\n", " ").strip()
    if not text:
        return default
    return text[:limit]


def _parse_dt(value) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def create_feedback_embed(feedback: dict) -> discord.Embed:
    sentiment = feedback.get("sentiment", "unknown")
    category = feedback.get("category", "uncategorized")
    completed = feedback.get("completed", False)

    color = discord.Color.green() if completed else discord.Color.orange()

    try:
        timestamp = datetime.fromisoformat(
            feedback.get("submittedAt", "").replace("Z", "+00:00")
        )
    except (ValueError, AttributeError):
        timestamp = datetime.now(timezone.utc)

    status_text = "Completed" if completed else "Pending"
    embed = discord.Embed(
        title=f"Feedback Details - {status_text}", color=color, timestamp=timestamp
    )

    message = feedback.get("message", "No message provided")
    truncated = (message[:4000] + "…") if len(message) > 4000 else message
    embed.description = f"```{truncated}```"

    embed.add_field(name="Sentiment", value=sentiment.title(), inline=True)
    embed.add_field(name="Category", value=category.title(), inline=True)
    embed.add_field(
        name="Status", value="✓ Completed" if completed else "Pending", inline=True
    )

    if feedback.get("article"):
        embed.add_field(name="Article", value=feedback.get("article"), inline=True)

    if feedback.get("website"):
        embed.add_field(name="Website", value=feedback.get("website"), inline=True)

    if feedback.get("email"):
        embed.add_field(name="Email", value=feedback["email"], inline=True)

    tags = feedback.get("tags", [])
    if tags:
        tags_str = ", ".join(f"`{tag}`" for tag in tags)
        embed.add_field(name="Tags", value=tags_str, inline=False)

    embed.add_field(
        name="Feedback ID", value=f"`{feedback.get('id', 'unknown')}`", inline=False
    )

    if feedback.get("categoryId"):
        embed.add_field(
            name="Category ID", value=f"`{feedback['categoryId']}`", inline=True
        )

    footer_text = f"IP: {feedback.get('ip', 'unknown')}"
    if feedback.get("userAgent"):
        user_agent = (
            feedback["userAgent"][:50] + "..."
            if len(feedback["userAgent"]) > 50
            else feedback["userAgent"]
        )
        footer_text += f" | {user_agent}"

    embed.set_footer(text=footer_text)

    return embed


def create_feedback_list_embed(feedbacks: list) -> discord.Embed:
    embed = discord.Embed(
        title=f"Feedback List ({len(feedbacks)} entries)",
        color=discord.Color.blue(),
        timestamp=datetime.now(timezone.utc),
    )

    if not feedbacks:
        embed.description = "No feedback entries found."
        return embed

    feedbacks_sorted = sorted(
        feedbacks, key=lambda x: str(x.get("submittedAt", "")), reverse=True
    )

    shown = []
    length = 0
    for feedback in feedbacks_sorted:
        feedback_id = _text(feedback.get("id"), limit=60)
        dt = _parse_dt(feedback.get("submittedAt"))
        date_str = dt.strftime("%Y-%m-%d") if dt else "Unknown"
        status = "✅" if feedback.get("completed") is True else "⭕"
        line = f"{status} `{feedback_id}` - {date_str}"

        if length + len(line) + 1 > EMBED_DESCRIPTION_LIMIT - 60:
            break
        shown.append(line)
        length += len(line) + 1

    description = "\n".join(shown)
    remaining = len(feedbacks_sorted) - len(shown)
    if remaining > 0:
        description += f"\n\n... and {remaining} more entries"

    embed.description = description
    embed.set_footer(
        text="Use /view_feedback <id> to view details | ✅ completed ⭕ pending"
    )

    return embed


def create_new_feedback_embed(feedbacks: list) -> discord.Embed:
    count = len(feedbacks)

    embed = discord.Embed(
        title=f"🔔 {count} New Feedback {'Entry' if count == 1 else 'Entries'}",
        color=discord.Color.yellow(),
        timestamp=datetime.now(timezone.utc),
    )

    sentiment_icons = {"positive": "🟢", "negative": "🔴", "neutral": "🟡"}

    lines = []
    length = 0
    for f in feedbacks:
        fid = _text(f.get("id"), limit=60)
        sentiment = _text(f.get("sentiment"), "neutral", 20).lower()
        category = _text(f.get("category"), "uncategorized", 40)
        message = _text(f.get("message"), "", 500)
        preview = (message[:60] + "…") if len(message) > 60 else message
        icon = sentiment_icons.get(sentiment, "⚪")

        dt = _parse_dt(f.get("submittedAt"))
        time_str = dt.strftime("%H:%M UTC") if dt else "??:??"

        line = f"{icon} `{fid}` · {category.title()} · {time_str}\n> {preview}"

        if length + len(line) + 2 > EMBED_DESCRIPTION_LIMIT - 60:
            break
        lines.append(line)
        length += len(line) + 2

    description = "\n\n".join(lines)
    remaining = count - len(lines)
    if remaining > 0:
        description += f"\n\n... and {remaining} more entries, use /list_feedback"

    embed.description = description
    embed.set_footer(text="Use /view_feedback <id> for full details")

    return embed


def create_stats_embed(feedbacks: list) -> discord.Embed:
    total = len(feedbacks)
    sentiments = {"positive": 0, "negative": 0, "neutral": 0}
    categories = {}

    for f in feedbacks:
        sent = _text(f.get("sentiment"), "neutral", 20).lower()
        sentiments[sent] = sentiments.get(sent, 0) + 1

        cat = _text(f.get("category"), "uncategorized", 40).lower()
        categories[cat] = categories.get(cat, 0) + 1

    embed = discord.Embed(
        title="Feedback Statistics",
        color=discord.Color.blue(),
        timestamp=datetime.now(timezone.utc),
    )

    embed.add_field(name="Total Feedback", value=f"**{total}**", inline=False)

    top_sentiments = sorted(
        ((k, v) for k, v in sentiments.items() if v > 0),
        key=lambda x: x[1],
        reverse=True,
    )[:5]
    sentiment_text = "\n".join(
        f"{k.title()}: **{v}** ({v / total * 100:.1f}%)" for k, v in top_sentiments
    )
    embed.add_field(
        name="Sentiments",
        value=sentiment_text[:FIELD_VALUE_LIMIT] or "None",
        inline=False,
    )

    top_categories = sorted(categories.items(), key=lambda x: x[1], reverse=True)[:5]
    category_text = "\n".join(f"{k.title()}: **{v}**" for k, v in top_categories)
    embed.add_field(
        name="Top Categories",
        value=category_text[:FIELD_VALUE_LIMIT] or "None",
        inline=False,
    )

    return embed


def create_order_embed(total: str | None, items: list) -> discord.Embed:
    embed = discord.Embed(
        title="🛒 New Order!",
        color=discord.Color.gold(),
        timestamp=datetime.now(timezone.utc),
    )

    if items:
        lines = [
            f"**{item.get('quantity', 1)}x** {item.get('name', 'Item')}"
            for item in items
        ]
        embed.add_field(name="Items", value="\n".join(lines), inline=False)
    else:
        embed.add_field(name="Items", value="No item details provided", inline=False)

    embed.add_field(
        name="Total", value=f"**{total}**" if total else "Unknown", inline=False
    )
    embed.set_footer(text="Thank you for all the support!")

    return embed


def create_curseforge_embed(stats: dict) -> discord.Embed:
    from tajin_helper_bot.utils.curseforge import format_number

    embed = discord.Embed(
        title=f"CurseForge Stats - {stats['username']}",
        color=discord.Color.from_rgb(240, 84, 44),
        url=f"https://www.curseforge.com/members/{stats['username']}/projects",
        timestamp=datetime.now(timezone.utc),
    )

    embed.add_field(
        name="Followers", value=f"**{format_number(stats['followers'])}**", inline=True
    )
    embed.add_field(name="Projects", value=f"**{stats['project_count']}**", inline=True)
    embed.add_field(
        name="Total Downloads",
        value=f"**{format_number(stats['total_downloads'])}**",
        inline=True,
    )
    embed.set_footer(text="Data from CurseForge API")

    return embed


def create_modrinth_embed(stats: dict) -> discord.Embed:
    from tajin_helper_bot.utils.modrinth import format_number

    embed = discord.Embed(
        title=f"Modrinth Stats - {stats['name']}",
        color=discord.Color.from_rgb(30, 175, 115),
        url=f"https://modrinth.com/organization/{stats['username']}",
        timestamp=datetime.now(timezone.utc),
    )

    embed.add_field(
        name="Followers", value=f"**{format_number(stats['followers'])}**", inline=True
    )
    embed.add_field(name="Projects", value=f"**{stats['project_count']}**", inline=True)
    embed.add_field(
        name="Total Downloads",
        value=f"**{format_number(stats['total_downloads'])}**",
        inline=True,
    )
    embed.set_footer(text="Data from Modrinth API")

    return embed


def create_thunderstore_embed(stats: dict) -> discord.Embed:
    from tajin_helper_bot.utils.thunderstore import format_number

    embed = discord.Embed(
        title=f"Thunderstore Stats - {stats['username']}",
        color=discord.Color.from_rgb(35, 255, 176),
        url=stats["profile_url"],
        timestamp=datetime.now(timezone.utc),
    )

    embed.add_field(
        name="Likes", value=f"**{format_number(stats['likes'])}**", inline=True
    )
    embed.add_field(name="Projects", value=f"**{stats['project_count']}**", inline=True)
    embed.add_field(
        name="Total Downloads",
        value=f"**{format_number(stats['total_downloads'])}**",
        inline=True,
    )
    embed.set_footer(text="Data from Thunderstore API")

    return embed
