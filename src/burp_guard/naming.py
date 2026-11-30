"""Friendly petname generator and input sanitization for terminal sessions."""

import os
import random
import re
from pathlib import Path
from typing import List, Optional

DEFAULT_ADJECTIVES: List[str] = [
    "amber", "bold", "bright", "calm", "cedar", "clever", "crisp", "eager",
    "frost", "gentle", "golden", "keen", "lunar", "noble", "quiet", "rapid",
    "rustic", "silver", "solar", "subtle", "swift", "tidal", "valiant", "vivid", "warm"
]

DEFAULT_NOUNS: List[str] = [
    "beacon", "canyon", "cliff", "comet", "falcon", "fjord", "forest", "glacier",
    "harbor", "haven", "island", "meadow", "orbit", "peak", "pine", "quarry",
    "ridge", "river", "shadow", "spire", "summit", "tundra", "valley", "voyage", "zephyr"
]


def load_dictionary_words(min_len: int = 4, max_len: int = 8) -> List[str]:
    """Load lowercase alphabetic words from system dictionary if available."""
    candidates = [
        Path("/usr/share/dict/words"),
        Path("/usr/share/dict/american-english"),
    ]
    words: List[str] = []
    for candidate in candidates:
        if candidate.is_file():
            try:
                with open(candidate, "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        w = line.strip().lower()
                        if min_len <= len(w) <= max_len and w.isalpha():
                            words.append(w)
                if len(words) >= 50:
                    return words
            except OSError:
                continue
    return words


def generate_friendly_name() -> str:
    """Generate a human-readable <adjective>-<noun> session identifier."""
    dict_words = load_dictionary_words()
    if len(dict_words) >= 50:
        w1 = random.choice(dict_words)
        w2 = random.choice(dict_words)
        return f"{w1}-{w2}"
    adj = random.choice(DEFAULT_ADJECTIVES)
    noun = random.choice(DEFAULT_NOUNS)
    return f"{adj}-{noun}"


def sanitize_session_name(raw_name: str) -> str:
    """Sanitize user-provided session name to strictly alphanumeric, hyphen, and underscore."""
    cleaned = re.sub(r"[^a-zA-Z0-9_-]", "", raw_name.strip())
    if not cleaned:
        return generate_friendly_name()
    return cleaned
