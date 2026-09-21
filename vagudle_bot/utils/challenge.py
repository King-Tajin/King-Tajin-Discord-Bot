import json
from functools import cache
from pathlib import Path
from typing import Literal, Optional, TypedDict

from vagudle_bot.utils.encoding import generate_id, aes_gcm_encode

ChallengeDict = Literal["normal", "hard", "full"]

DICT_ORDER: list[ChallengeDict] = ["normal", "hard", "full"]


class DictHints(TypedDict):
    found_in: Optional[ChallengeDict]
    easier_than: Optional[ChallengeDict]


DICT_LABELS = {
    "normal": "Normal",
    "hard": "Hard",
    "full": "Extreme",
}

DICT_DESCRIPTIONS = {
    "normal": "Common English words",
    "hard": "Uncommon English words",
    "full": "Full Scrabble dictionary",
}

_WORDS_DIR = Path(__file__).parent


@cache
def _load_sets() -> tuple[set[str], set[str], set[str]]:
    normal = set(json.loads((_WORDS_DIR / "words_normal.json").read_text()))
    hard = set(json.loads((_WORDS_DIR / "words_hard.json").read_text()))
    full = set(json.loads((_WORDS_DIR / "words_full.json").read_text()))
    return normal, hard, full


def is_word_in_dict(word: str, dict_type: ChallengeDict) -> bool:
    normal_set, hard_set, full_set = _load_sets()
    w = word.lower()
    if dict_type == "normal":
        return w in normal_set
    if dict_type == "hard":
        return w in hard_set
    return w in full_set


def get_dict_hints(word: str, selected: ChallengeDict) -> DictHints:
    if not is_word_in_dict(word, selected):
        for candidate in DICT_ORDER:
            if candidate != selected and is_word_in_dict(word, candidate):
                return {"found_in": candidate, "easier_than": None}
        return {"found_in": None, "easier_than": None}

    for candidate in DICT_ORDER[: DICT_ORDER.index(selected)]:
        if is_word_in_dict(word, candidate):
            return {"found_in": None, "easier_than": candidate}
    return {"found_in": None, "easier_than": None}


def encode_challenge(
    word: str, dict_type: ChallengeDict, guesses: int
) -> tuple[str, str]:
    challenge_id = generate_id()
    config = {
        "word": word.upper(),
        "dict": dict_type,
        "guesses": guesses,
        "length": len(word),
        "id": challenge_id,
    }
    encoded = aes_gcm_encode(json.dumps(config, separators=(",", ":")))
    return encoded, challenge_id


def build_challenge_url(base_url: str, encoded: str) -> str:
    base = base_url.rstrip("/")
    return f"{base}/?challenge={encoded}"
