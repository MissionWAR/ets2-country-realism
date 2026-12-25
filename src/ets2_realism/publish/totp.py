"""Zero-dependency Python 3.12 stdlib Steam Guard 5-char HMAC-SHA1 TOTP generator."""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import math
import struct
import time
from collections.abc import Callable
from typing import Final

from pydantic import BaseModel, ConfigDict, Field

STEAM_TOTP_ALPHABET: Final[str] = "23456789BCDFGHJKMNPQRTVWXY"
STEAM_TOTP_DIGITS: Final[int] = 5
STEAM_TOTP_PERIOD_SECONDS: Final[int] = 30
DEFAULT_MIN_REMAINING_SECONDS: Final[float] = 5.0
BOUNDARY_SAFETY_MARGIN_SECONDS: Final[float] = 0.25

__all__ = [
    "BOUNDARY_SAFETY_MARGIN_SECONDS",
    "DEFAULT_MIN_REMAINING_SECONDS",
    "STEAM_TOTP_ALPHABET",
    "STEAM_TOTP_DIGITS",
    "STEAM_TOTP_PERIOD_SECONDS",
    "SteamTotpResult",
    "decode_shared_secret",
    "generate_steam_totp_code",
    "mint_steam_totp",
]


class SteamTotpResult(BaseModel):
    """Result of minting a 5-character Steam Guard TOTP authentication code."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    code: str = Field(min_length=STEAM_TOTP_DIGITS, max_length=STEAM_TOTP_DIGITS)
    timestamp: int = Field(ge=0)
    seconds_remaining: float = Field(gt=0.0, le=float(STEAM_TOTP_PERIOD_SECONDS))
    waited_for_boundary: bool


def decode_shared_secret(shared_secret_b64: str) -> bytes:
    """Decode a base64 ``STEAM_SHARED_SECRET`` without ever echoing secret material in errors."""
    cleaned = shared_secret_b64.strip()
    if not cleaned:
        raise ValueError("STEAM_SHARED_SECRET must not be empty or whitespace-only")
    try:
        decoded = base64.b64decode(cleaned.encode("ascii"), validate=True)
    except (UnicodeEncodeError, binascii.Error, ValueError):
        raise ValueError("STEAM_SHARED_SECRET is not valid base64") from None
    if not decoded:
        raise ValueError("STEAM_SHARED_SECRET decoded to empty bytes")
    return decoded


def _validate_timestamp(ts: float) -> float:
    if isinstance(ts, bool):
        raise ValueError(f"timestamp must be finite and >= 0.0, got {ts!r}")
    try:
        value = float(ts)
    except OverflowError:
        raise ValueError(f"timestamp exceeds 64-bit TOTP counter range, got {ts!r}") from None
    if not math.isfinite(value) or value < 0.0:
        raise ValueError(f"timestamp must be finite and >= 0.0, got {ts!r}")
    if int(value) // STEAM_TOTP_PERIOD_SECONDS >= (1 << 64):
        raise ValueError(f"timestamp exceeds 64-bit TOTP counter range, got {ts!r}")
    return value


def _validate_min_remaining_seconds(value: float) -> float:
    period = float(STEAM_TOTP_PERIOD_SECONDS)
    if isinstance(value, bool) or not math.isfinite(value) or not (0.0 <= value < period):
        raise ValueError(
            f"min_remaining_seconds must be finite and in [0.0, {period}), got {value!r}"
        )
    return float(value)


def generate_steam_totp_code(
    shared_secret_b64: str,
    *,
    timestamp: float | None = None,
) -> str:
    """Generate a 5-character Steam Guard TOTP code for ``timestamp`` (default: current time)."""
    secret = decode_shared_secret(shared_secret_b64)
    ts = _validate_timestamp(time.time() if timestamp is None else timestamp)
    counter = int(ts) // STEAM_TOTP_PERIOD_SECONDS
    msg = struct.pack(">Q", counter)
    digest = hmac.new(secret, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF

    alphabet_len = len(STEAM_TOTP_ALPHABET)
    chars: list[str] = []
    for _ in range(STEAM_TOTP_DIGITS):
        chars.append(STEAM_TOTP_ALPHABET[code_int % alphabet_len])
        code_int //= alphabet_len
    return "".join(chars)


def mint_steam_totp(
    shared_secret_b64: str,
    *,
    min_remaining_seconds: float = DEFAULT_MIN_REMAINING_SECONDS,
    clock: Callable[[], float] = time.time,
    sleeper: Callable[[float], None] = time.sleep,
) -> SteamTotpResult:
    """Mint a 5-char Steam Guard TOTP code, waiting across ``<min_remaining_seconds`` boundaries."""
    decode_shared_secret(shared_secret_b64)
    threshold = _validate_min_remaining_seconds(min_remaining_seconds)
    period = float(STEAM_TOTP_PERIOD_SECONDS)

    now = _validate_timestamp(clock())
    remaining = period - (now % period)
    waited = False
    if remaining < threshold:
        sleeper(remaining + BOUNDARY_SAFETY_MARGIN_SECONDS)
        waited = True
        now = _validate_timestamp(clock())
        remaining = period - (now % period)

    code = generate_steam_totp_code(shared_secret_b64, timestamp=now)
    return SteamTotpResult(
        code=code,
        timestamp=int(now),
        seconds_remaining=remaining,
        waited_for_boundary=waited,
    )
