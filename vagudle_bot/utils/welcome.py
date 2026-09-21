from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING

import discord

from vagudle_bot.utils.embeds import build_welcome_embed

if TYPE_CHECKING:
    from vagudle_bot.main import VagudleBot

logger = logging.getLogger(__name__)

_AUDIT_LOG_DELAY_SECONDS = 2
_AUDIT_LOG_LOOKBACK = 10


async def _find_installer(
    bot: VagudleBot, guild: discord.Guild
) -> discord.User | discord.Member | None:
    bot_user = bot.user
    if bot_user is None:
        return None
    if not guild.me.guild_permissions.view_audit_log:
        logger.info(f"welcome: no View Audit Log permission in guild {guild.id}")
        return None

    await asyncio.sleep(_AUDIT_LOG_DELAY_SECONDS)

    try:
        async for entry in guild.audit_logs(
            limit=_AUDIT_LOG_LOOKBACK, action=discord.AuditLogAction.bot_add
        ):
            target = entry.target
            if target is None or target.id != bot_user.id:
                continue
            user = entry.user
            if user is None or user.bot:
                return None
            return user
    except discord.HTTPException as e:
        logger.info(f"welcome: audit log lookup failed in guild {guild.id}: {e}")
    return None


async def _find_owner(
    bot: VagudleBot, guild: discord.Guild
) -> discord.User | discord.Member | None:
    if guild.owner is not None:
        return guild.owner
    if guild.owner_id is None:
        return None
    try:
        return await bot.fetch_user(guild.owner_id)
    except discord.HTTPException as e:
        logger.info(f"welcome: couldn't fetch owner of guild {guild.id}: {e}")
        return None


async def _send_dm(
    user: discord.User | discord.Member, embed: discord.Embed, guild_id: int
) -> bool:
    try:
        await user.send(embed=embed)
        return True
    except discord.HTTPException as e:
        logger.info(f"welcome: DM to {user.id} failed for guild {guild_id}: {e}")
        return False


async def _send_to_system_channel(guild: discord.Guild, embed: discord.Embed) -> bool:
    channel = guild.system_channel
    if channel is None:
        return False
    permissions = channel.permissions_for(guild.me)
    if not (permissions.send_messages and permissions.embed_links):
        return False
    try:
        await channel.send(embed=embed)
        return True
    except discord.HTTPException as e:
        logger.info(f"welcome: system channel post failed for guild {guild.id}: {e}")
        return False


async def send_welcome_message(bot: VagudleBot, guild: discord.Guild) -> None:
    if bot.kv is None:
        return

    guild_key = str(guild.id)
    if await bot.kv.is_guild_welcomed(guild_key):
        logger.info(f"welcome: guild {guild.id} already welcomed, skipping")
        return

    embed = build_welcome_embed(guild.name)
    delivered_to: str | None = None

    installer = await _find_installer(bot, guild)
    if installer is not None and await _send_dm(installer, embed, guild.id):
        delivered_to = "installer"

    if delivered_to is None:
        owner = await _find_owner(bot, guild)
        already_tried = (
            installer is not None and owner is not None and owner.id == installer.id
        )
        if owner is not None and not already_tried:
            if await _send_dm(owner, embed, guild.id):
                delivered_to = "owner"

    if delivered_to is None and await _send_to_system_channel(guild, embed):
        delivered_to = "system channel"

    if delivered_to is None:
        logger.warning(
            f"welcome: couldn't deliver welcome message for guild {guild.id}"
        )
        return

    logger.info(f"welcome: sent to {delivered_to} for guild {guild.id}")
    await bot.kv.mark_guild_welcomed(guild_key)
