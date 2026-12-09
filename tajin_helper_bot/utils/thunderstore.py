import asyncio
import logging

import aiohttp

logger = logging.getLogger(__name__)

THUNDERSTORE_TEAM = "Yellow_Skipper_Games"
THUNDERSTORE_COMMUNITIES = ["slots-and-daggers"]


async def _fetch_community_packages(
    session: aiohttp.ClientSession, community: str
) -> list:
    url = f"https://thunderstore.io/c/{community}/api/v1/package/"
    async with session.get(
        url,
        headers={"Accept": "application/json", "User-Agent": "king-tajin-discord-bot"},
        timeout=aiohttp.ClientTimeout(total=60),
    ) as response:
        if response.status != 200:
            raise RuntimeError(
                f"Thunderstore returned status {response.status} for {community}"
            )
        return await response.json()


async def get_thunderstore_stats() -> dict | None:
    try:
        async with aiohttp.ClientSession() as session:
            results = await asyncio.gather(
                *(
                    _fetch_community_packages(session, community)
                    for community in THUNDERSTORE_COMMUNITIES
                )
            )

        found = {}
        for community, packages in zip(THUNDERSTORE_COMMUNITIES, results):
            for package in packages:
                if str(package.get("owner", "")).lower() != THUNDERSTORE_TEAM.lower():
                    continue
                full_name = package.get("full_name")
                if full_name in found:
                    continue
                found[full_name] = (community, package)

        if not found:
            logger.warning(
                f"Thunderstore: no packages found for team {THUNDERSTORE_TEAM}"
            )
            return None

        mods = []
        total_downloads = 0
        total_likes = 0

        for community, package in found.values():
            downloads = sum(
                version.get("downloads", 0) for version in package.get("versions", [])
            )
            total_downloads += downloads
            total_likes += package.get("rating_score", 0) or 0
            mods.append(
                {
                    "name": package.get("name", "Unknown"),
                    "downloads": downloads,
                    "url": f"https://thunderstore.io/c/{community}/p/{package.get('owner')}/{package.get('name')}/",
                }
            )

        mods.sort(key=lambda m: m["downloads"], reverse=True)

        first_community = next(iter(found.values()))[0]

        stats = {
            "username": THUNDERSTORE_TEAM,
            "likes": total_likes,
            "project_count": len(mods),
            "total_downloads": total_downloads,
            "profile_url": f"https://thunderstore.io/c/{first_community}/p/{THUNDERSTORE_TEAM}/",
            "mods": mods,
        }

        logger.info(
            f"Thunderstore stats for {THUNDERSTORE_TEAM}: Projects={stats['project_count']}, Downloads={stats['total_downloads']}, Likes={stats['likes']}"
        )
        return stats

    except aiohttp.ClientError as e:
        logger.error(f"Network error fetching Thunderstore data: {e}")
        return None
    except Exception as e:
        logger.error(f"Error fetching Thunderstore data: {e}")
        return None


def format_number(num: int) -> str:
    return "{:,}".format(num)
