import asyncio
import json
import logging
import random
import re
from dataclasses import dataclass
from pathlib import Path

import aiohttp

from vagudle_bot.config import Config

logger = logging.getLogger(__name__)

_SOURCE_FILES = {
    "normal": "normalWords.ts",
    "hard": "hardWords.ts",
    "full": "validGuesses.ts",
}

_MIN_WORDS = {
    "normal": 1000,
    "hard": 10000,
    "full": 10000,
}

_CACHE_PATH = Path(__file__).parent.parent / ".word_cache" / "word_lists.json"
_REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=30)
_WORD_PATTERN = re.compile(r'"([^"\\]*)"')


@dataclass(frozen=True)
class WordLists:
    sets: dict[str, frozenset[str]]
    by_length: dict[str, dict[int, tuple[str, ...]]]


_current: WordLists | None = None


def _parse(text: str) -> list[str]:
    start = text.index("[")
    end = text.rindex("]")
    return _WORD_PATTERN.findall(text[start:end])


def _check_size(name: str, words: list[str]) -> None:
    if len(words) < _MIN_WORDS[name]:
        raise ValueError(
            f"{name} list has {len(words)} words, expected at least {_MIN_WORDS[name]}"
        )


async def _fetch_list(session: aiohttp.ClientSession, name: str) -> list[str]:
    url = f"{Config.WORDS_BASE_URL}/{_SOURCE_FILES[name]}"
    async with session.get(url, timeout=_REQUEST_TIMEOUT) as response:
        response.raise_for_status()
        text = await response.text()
    words = _parse(text)
    _check_size(name, words)
    return words


async def _fetch_all(session: aiohttp.ClientSession) -> dict[str, list[str]]:
    names = list(_SOURCE_FILES)
    results = await asyncio.gather(*(_fetch_list(session, name) for name in names))
    return dict(zip(names, results))


def _write_cache(raw: dict[str, list[str]]) -> None:
    _CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp_path = _CACHE_PATH.with_suffix(".tmp")
    temp_path.write_text(json.dumps(raw, separators=(",", ":")))
    temp_path.replace(_CACHE_PATH)


def _read_cache() -> dict[str, list[str]]:
    raw = json.loads(_CACHE_PATH.read_text())
    result = {name: list(raw[name]) for name in _SOURCE_FILES}
    for name, words in result.items():
        _check_size(name, words)
    return result


def _build(raw: dict[str, list[str]]) -> WordLists:
    sets: dict[str, frozenset[str]] = {}
    by_length: dict[str, dict[int, tuple[str, ...]]] = {}
    for name, words in raw.items():
        unique = tuple(dict.fromkeys(word.lower() for word in words))
        sets[name] = frozenset(unique)
        grouped: dict[int, list[str]] = {}
        for word in unique:
            grouped.setdefault(len(word), []).append(word)
        by_length[name] = {length: tuple(group) for length, group in grouped.items()}
    return WordLists(sets=sets, by_length=by_length)


async def load_word_lists(session: aiohttp.ClientSession) -> str:
    global _current

    try:
        raw = await _fetch_all(session)
    except Exception as e:
        logger.warning(f"load_word_lists: remote fetch failed: {e}")
        if _current is not None:
            return "unchanged"
        try:
            raw = await asyncio.to_thread(_read_cache)
        except Exception as cache_error:
            raise RuntimeError(
                "Word lists are unavailable from both the remote source and the local cache"
            ) from cache_error
        _current = await asyncio.to_thread(_build, raw)
        logger.info("load_word_lists: loaded word lists from local cache")
        return "cache"

    try:
        await asyncio.to_thread(_write_cache, raw)
    except OSError as e:
        logger.warning(f"load_word_lists: could not write cache: {e}")

    _current = await asyncio.to_thread(_build, raw)
    logger.info(
        "load_word_lists: loaded word lists from remote "
        f"({', '.join(f'{name}={len(words)}' for name, words in raw.items())})"
    )
    return "remote"


def _get() -> WordLists:
    if _current is None:
        raise RuntimeError("Word lists have not been loaded")
    return _current


def contains(dict_type: str, word: str) -> bool:
    return word.lower() in _get().sets[dict_type]


def random_word(dict_type: str, length: int) -> str | None:
    pool = _get().by_length[dict_type].get(length)
    if not pool:
        return None
    return random.choice(pool)
