import asyncio
import aiohttp
import json
import logging
from urllib.parse import quote
from datetime import datetime, timezone
from typing import Optional, List, Dict
from tajin_helper_bot.config import Config

logger = logging.getLogger(__name__)

FIRST_RUN_LOOKBACK_HOURS = 2
BULK_GET_CHUNK_SIZE = 100
FALLBACK_CONCURRENCY = 10
MAX_RETRIES = 3


class CloudflareKV:
    def __init__(self, session=None):
        self.session = session
        self.account_id = Config.CLOUDFLARE_ACCOUNT_ID
        self.namespace_id = Config.CLOUDFLARE_NAMESPACE_ID
        self.api_token = Config.CLOUDFLARE_API_TOKEN
        self.base_url = f"https://api.cloudflare.com/client/v4/accounts/{self.account_id}/storage/kv/namespaces/{self.namespace_id}"

    @property
    def headers(self):
        return {"Authorization": f"Bearer {self.api_token}"}

    async def _request(self, method: str, url: str, **kwargs):
        for attempt in range(MAX_RETRIES):
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.request(
                        method, url, headers=self.headers, **kwargs
                    ) as response:
                        status = response.status
                        if status == 429:
                            retry_after = response.headers.get("Retry-After", "")
                            delay = (
                                float(retry_after)
                                if retry_after.replace(".", "", 1).isdigit()
                                else 2.0 * (attempt + 1)
                            )
                            logger.warning(
                                f"KV {method} rate limited, retrying in {delay}s"
                            )
                            await asyncio.sleep(delay)
                            continue
                        text = await response.text()
                        return status, text
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                logger.warning(f"KV {method} request error: {e}")
                await asyncio.sleep(1.0 * (attempt + 1))
        return None, ""

    async def get_value(self, key: str) -> Optional[Dict]:
        url = f"{self.base_url}/values/{quote(key, safe='')}"
        status, text = await self._request("GET", url)
        if status == 200:
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                logger.warning(f"KV get_value: invalid JSON for key '{key}'")
                return None
        logger.warning(f"KV get_value: status {status} for key '{key}'")
        return None

    async def put_value(self, key: str, value: Dict) -> bool:
        url = f"{self.base_url}/values/{quote(key, safe='')}"
        status, _ = await self._request("PUT", url, data=json.dumps(value))
        ok = status in [200, 201]
        if not ok:
            logger.warning(f"KV put_value: status {status} for key '{key}'")
        return ok

    async def list_keys(self, prefix: str = "", limit: int = 1000) -> List[Dict]:
        url = f"{self.base_url}/keys"
        all_keys: List[Dict] = []
        cursor = ""

        while True:
            params: dict[str, int | str] = {"limit": limit}
            if prefix:
                params["prefix"] = prefix
            if cursor:
                params["cursor"] = cursor

            status, text = await self._request("GET", url, params=params)
            if status != 200:
                logger.warning(f"KV list_keys: status {status} for prefix='{prefix}'")
                break

            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                logger.warning("KV list_keys: invalid JSON response")
                break

            all_keys.extend(data.get("result", []))
            cursor = (data.get("result_info") or {}).get("cursor") or ""
            if not cursor:
                break

        logger.debug(f"KV list_keys: found {len(all_keys)} keys with prefix='{prefix}'")
        return all_keys

    async def _bulk_get(self, keys: List[str]) -> Optional[Dict[str, Optional[str]]]:
        url = f"{self.base_url}/bulk/get"
        status, text = await self._request("POST", url, json={"keys": keys})
        if status != 200:
            logger.warning(f"KV bulk_get: status {status} for {len(keys)} keys")
            return None
        try:
            data = json.loads(text)
            values = data.get("result", {}).get("values", {})
            return values if isinstance(values, dict) else None
        except (json.JSONDecodeError, AttributeError):
            logger.warning("KV bulk_get: invalid response")
            return None

    @staticmethod
    def _parse_feedback(raw) -> Optional[Dict]:
        if isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except json.JSONDecodeError:
                return None
        return raw if isinstance(raw, dict) else None

    async def _fetch_chunk(self, keys: List[str]) -> List[Dict]:
        values = await self._bulk_get(keys)
        results: List[Dict] = []

        if values is not None:
            for key in keys:
                parsed = self._parse_feedback(values.get(key))
                if parsed:
                    results.append(parsed)
                else:
                    logger.debug(f"KV: skipping unusable entry '{key}'")
            return results

        semaphore = asyncio.Semaphore(FALLBACK_CONCURRENCY)

        async def fetch_one(entry_key: str) -> Optional[Dict]:
            async with semaphore:
                value = await self.get_value(entry_key)
                return value if isinstance(value, dict) else None

        fetched = await asyncio.gather(*(fetch_one(k) for k in keys))
        return [f for f in fetched if f]

    async def get_all_feedbacks(self, prefix: str = "feedback_") -> List[Dict]:
        keys = await self.list_keys(prefix=prefix)
        names = [k["name"] for k in keys if isinstance(k, dict) and k.get("name")]

        feedbacks: List[Dict] = []
        for i in range(0, len(names), BULK_GET_CHUNK_SIZE):
            chunk = names[i : i + BULK_GET_CHUNK_SIZE]
            feedbacks.extend(await self._fetch_chunk(chunk))

        logger.info(
            f"get_all_feedbacks: loaded {len(feedbacks)} usable of {len(names)} keys"
        )
        return feedbacks

    async def get_last_feedback_check(self) -> Optional[datetime]:
        data = await self.get_value("_last_feedback_check")
        if not data or "ts" not in data:
            return None
        try:
            return datetime.fromisoformat(data["ts"])
        except ValueError:
            logger.warning("KV get_last_feedback_check: invalid timestamp format")
            return None

    async def store_last_feedback_check(self, ts: datetime) -> bool:
        ok = await self.put_value("_last_feedback_check", {"ts": ts.isoformat()})
        if ok:
            logger.debug(f"KV stored last feedback check timestamp: {ts.isoformat()}")
        return ok

    async def get_new_feedbacks_since(self, since: datetime) -> List[Dict]:
        all_feedbacks = await self.get_all_feedbacks()
        logger.debug(
            f"get_new_feedbacks_since: checking {len(all_feedbacks)} total feedbacks against since={since.isoformat()}"
        )

        new = []
        skipped = 0
        for f in all_feedbacks:
            submitted = f.get("submittedAt", "")
            if not isinstance(submitted, str) or not submitted:
                skipped += 1
                continue
            try:
                dt = datetime.fromisoformat(submitted.replace("Z", "+00:00"))
                if dt > since:
                    new.append(f)
            except ValueError:
                logger.warning(
                    f"KV get_new_feedbacks_since: unparseable timestamp '{submitted}' in feedback '{f.get('id', '?')}'"
                )
                skipped += 1
                continue

        if skipped:
            logger.warning(
                f"KV get_new_feedbacks_since: skipped {skipped} entries with missing/invalid timestamps"
            )

        logger.info(
            f"get_new_feedbacks_since: found {len(new)} new out of {len(all_feedbacks)} total"
        )
        return sorted(new, key=lambda x: str(x.get("submittedAt", "")))

    async def add_tag(self, key: str, tag: str) -> bool:
        feedback = await self.get_value(key)
        if not feedback:
            return False

        if "tags" not in feedback:
            feedback["tags"] = []

        if tag not in feedback["tags"]:
            feedback["tags"].append(tag)
            return await self.put_value(key, feedback)

        return True

    async def mark_completed(self, key: str, completed: bool = True) -> bool:
        feedback = await self.get_value(key)
        if not feedback:
            return False

        feedback["completed"] = completed
        return await self.put_value(key, feedback)

    async def store_curseforge_stats(self, stats: Dict) -> bool:
        stats_with_timestamp = {
            **stats,
            "last_updated": datetime.now(timezone.utc).isoformat(),
        }
        return await self.put_value("curseforge_stats", stats_with_timestamp)

    async def store_modrinth_stats(self, stats: Dict) -> bool:
        stats_with_timestamp = {
            **stats,
            "last_updated": datetime.now(timezone.utc).isoformat(),
        }
        return await self.put_value("modrinth_stats", stats_with_timestamp)
