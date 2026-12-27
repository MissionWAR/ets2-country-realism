"""Dual-mode sanitized SteamCMD Workshop runner, runscript builder, and receipt serializer."""

from __future__ import annotations

import base64
import binascii
import contextlib
import json
import math
import os
import re
import shutil
import stat
import subprocess
import tempfile
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Final, Literal, Protocol, cast

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ets2_realism.publish._io import write_bytes_atomic
from ets2_realism.publish.smoke_probe import (
    DEFAULT_SMOKE_PROBE_TIMEOUT_SECONDS,
    SmokeProbeResult,
    SteamWebApiPostTransport,
    query_published_file_details,
    run_post_upload_smoke_probe,
)
from ets2_realism.publish.totp import (
    DEFAULT_MIN_REMAINING_SECONDS,
    decode_shared_secret,
    mint_steam_totp,
)
from ets2_realism.publish.vdf import StagingLayout, parse_vdf_publishedfileid
from ets2_realism.registry.models import Season

SteamAuthMode = Literal["totp", "config_vdf", "cached_login"]

DEFAULT_BOOTSTRAP_TIMEOUT_SECONDS: Final[float] = 180.0
DEFAULT_UPLOAD_TIMEOUT_SECONDS: Final[float] = 300.0
MAX_DIAGNOSTIC_LINES: Final[int] = 40
REDACTED_TOKEN: Final[str] = "[REDACTED]"
_CACHED_LOGIN_REFRESH_HINT: Final[str] = (
    "Refresh the local cached session once interactively with "
    "`steamcmd.exe +login <user>` and retry."
)
_SHA256_PATTERN: Final[str] = r"^[0-9a-f]{64}$"
_SHA256_RE: Final[re.Pattern[str]] = re.compile(_SHA256_PATTERN)

_SUCCESS_MARKER_RE: Final[re.Pattern[str]] = re.compile(
    r"(?:Committing update\.\.\.\s*Success\.|^\s*Success\.\s*$|\bSuccess\.(?:\s|\(|$))",
    re.MULTILINE,
)
_ERROR_MARKER_RE: Final[re.Pattern[str]] = re.compile(
    r"(?:^|\s|\.{2,})(?:ERROR!|FAILED\s*\()",
    re.MULTILINE,
)
_COMMAND_ECHO_LINE_RE: Final[re.Pattern[str]] = re.compile(
    r"^\s*(?:Steam>\s*)?(?:workshop_build_item|login|@|\+runscript)\b",
    re.IGNORECASE,
)
_AUTH_FAILURE_PATTERNS: Final[tuple[tuple[re.Pattern[str], str], ...]] = (
    (re.compile(r"Invalid Login Auth Code", re.IGNORECASE), "invalid_auth_code"),
    (re.compile(r"Two-factor code mismatch", re.IGNORECASE), "invalid_auth_code"),
    (re.compile(r"Access Denied", re.IGNORECASE), "access_denied"),
    (re.compile(r"Rate Limit Exceeded", re.IGNORECASE), "rate_limit_exceeded"),
    (re.compile(r"Cached credentials not found", re.IGNORECASE), "cached_credentials_missing"),
    (re.compile(r"No cached credentials", re.IGNORECASE), "cached_credentials_missing"),
)
_LOGIN_FAILURE_PATTERNS: Final[tuple[re.Pattern[str], ...]] = (
    re.compile(r"FAILED login with result code 5", re.IGNORECASE),
    re.compile(r"Login Failure", re.IGNORECASE),
)
_USER_STATUS_NAME_RE: Final[re.Pattern[str]] = re.compile(
    r"(?i)(\b(?:Logging in|for)\s+user\s+['\"])[^'\"\n]+(['\"])"
)
_LOGIN_LINE_RE: Final[re.Pattern[str]] = re.compile(
    r"(?im)^(\s*(?:Steam>\s*)?login\b)(?!\s+failure\b).*$"
)
_PLUS_LOGIN_RE: Final[re.Pattern[str]] = re.compile(r"(?i)(\+login\b)[^\n]*")
_CONNECT_CACHE_BLOCK_RE: Final[re.Pattern[str]] = re.compile(r'(?is)"?ConnectCache"?\s*\{[^}]*\}')
_CONNECT_CACHE_INLINE_RE: Final[re.Pattern[str]] = re.compile(
    r'(?i)("?ConnectCache"?\s*[:=]?\s*)"?[^\s"{}]+"?'
)
_CONNECT_CACHE_QUOTED_VAL_RE: Final[re.Pattern[str]] = re.compile(r'"[^"]+"\s+"([^"]+)"')
_HEX_TOKEN_RE: Final[re.Pattern[str]] = re.compile(
    r"(?<![0-9a-fA-F])[0-9a-fA-F]{32,}(?![0-9a-fA-F])"
)
_ALLOWLISTED_DIAGNOSTIC_RE: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:"
    r"^\s*Redirecting stderr\b"
    r"|^\s*Steam Console Client\b"
    r"|^\s*Loading Steam API\b"
    r"|^\s*Logging in user\b"
    r"|^\s*Logged in OK\b"
    r"|^\s*Waiting for user info\b"
    r"|^\s*Preparing update\b"
    r"|^\s*Preparing content\b"
    r"|^\s*Uploading content\b"
    r"|^\s*Uploading preview\b"
    r"|^\s*Committing update\b"
    r"|^\s*Success\."
    r"|^\s*ERROR!"
    r"|\bFAILED\s*\("
    r"|\bInvalid Login Auth Code\b"
    r"|\bTwo-factor code mismatch\b"
    r"|\bAccess Denied\b"
    r"|\bRate Limit Exceeded\b"
    r"|\bCached credentials not found\b"
    r"|\bNo cached credentials\b"
    r"|\bFAILED login with result code 5\b"
    r"|\bLogin Failure\b"
    r"|\bPublishedFileID\b"
    r"|\bpublishedfileid\b"
    r"|\bWorkshop item\b"
    r"|\bSteamCMD timed out\b"
    r"|\bSteamCMD execution failed\b"
    r")"
)

__all__ = [
    "DEFAULT_BOOTSTRAP_TIMEOUT_SECONDS",
    "DEFAULT_UPLOAD_TIMEOUT_SECONDS",
    "MAX_DIAGNOSTIC_LINES",
    "REDACTED_TOKEN",
    "SteamAuthMode",
    "SteamCmdCredentials",
    "SteamCmdPublishReceipt",
    "SubprocessRunner",
    "SubprocessRunnerWithCwd",
    "classify_auth_failure",
    "decode_config_vdf_b64",
    "evaluate_steamcmd_output",
    "extract_allowlisted_diagnostics",
    "load_publish_receipt",
    "render_steamcmd_runscript",
    "resolve_steamcmd_executable",
    "run_steamcmd_publish",
    "scrub_steamcmd_output",
    "secure_shred_file",
    "serialize_receipt_bytes",
    "validate_runscript_token",
    "write_publish_receipt",
]


class SubprocessRunner(Protocol):
    """Structural protocol matching ``subprocess.run`` for offline-injectable execution."""

    def __call__(
        self,
        args: Sequence[str],
        *,
        capture_output: bool = ...,
        text: bool = ...,
        encoding: str | None = ...,
        errors: str | None = ...,
        timeout: float | None = ...,
        env: Mapping[str, str] | None = ...,
        check: bool = ...,
    ) -> subprocess.CompletedProcess[str]: ...


class SubprocessRunnerWithCwd(Protocol):
    """Subprocess runner protocol supporting optional ``cwd`` propagation."""

    def __call__(
        self,
        args: Sequence[str],
        *,
        capture_output: bool = ...,
        text: bool = ...,
        encoding: str | None = ...,
        errors: str | None = ...,
        timeout: float | None = ...,
        env: Mapping[str, str] | None = ...,
        cwd: str | Path | None = ...,
        check: bool = ...,
    ) -> subprocess.CompletedProcess[str]: ...


class SteamCmdCredentials(BaseModel):
    """Secret-redacting SteamCMD credentials for ``totp``, ``config_vdf``, or ``cached_login``."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    username: str
    password: str | None = None
    shared_secret_b64: str | None = None
    config_vdf_b64: str | None = None

    def __repr__(self) -> str:
        pw_repr = repr(REDACTED_TOKEN) if self.password is not None else "None"
        secret_repr = repr(REDACTED_TOKEN) if self.shared_secret_b64 is not None else "None"
        vdf_repr = repr(REDACTED_TOKEN) if self.config_vdf_b64 is not None else "None"
        return (
            f"SteamCmdCredentials("
            f"username={REDACTED_TOKEN!r}, "
            f"password={pw_repr}, "
            f"shared_secret_b64={secret_repr}, "
            f"config_vdf_b64={vdf_repr})"
        )

    def __str__(self) -> str:
        return self.__repr__()


class SteamCmdPublishReceipt(BaseModel):
    """Sanitized, deterministic outcome receipt for a single SteamCMD Workshop upload."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    schema_version: Literal[1] = 1
    edition: Season
    auth_mode: SteamAuthMode
    layout: StagingLayout
    publishedfileid: int = Field(gt=0)
    ok: bool
    exit_code: int
    bootstrap_exit_code: int
    success_confirmed: bool
    publishedfileid_confirmed: bool
    vdf_publishedfileid_matched: bool
    auth_failure_reason: str | None = None
    error_summary: str | None = None
    payload_sha256: str | None = Field(default=None, pattern=_SHA256_PATTERN)
    package_version: str | None = Field(default=None, min_length=1)
    diagnostics: list[str] = Field(default_factory=list)
    smoke_probe: SmokeProbeResult | None = None

    @model_validator(mode="after")
    def _validate_ok_invariants(self) -> SteamCmdPublishReceipt:
        if self.ok and (
            self.bootstrap_exit_code != 0
            or self.exit_code != 0
            or not self.success_confirmed
            or not self.publishedfileid_confirmed
            or not self.vdf_publishedfileid_matched
            or self.auth_failure_reason is not None
        ):
            raise ValueError(
                "SteamCmdPublishReceipt with ok=True requires zero exit codes, "
                "all proof flags True, and auth_failure_reason=None"
            )
        if (
            self.ok
            and self.smoke_probe is not None
            and self.smoke_probe.strict
            and not self.smoke_probe.verified
        ):
            raise ValueError(
                "SteamCmdPublishReceipt with ok=True cannot have a strict unverified smoke_probe"
            )
        if (
            self.smoke_probe is not None
            and self.smoke_probe.publishedfileid != self.publishedfileid
        ):
            raise ValueError(
                f"SteamCmdPublishReceipt.smoke_probe.publishedfileid "
                f"({self.smoke_probe.publishedfileid}) does not match "
                f"receipt.publishedfileid ({self.publishedfileid})"
            )
        return self


def validate_runscript_token(value: str, *, field_name: str) -> str:
    """Validate a SteamCMD runscript argument without ever echoing secret values on error."""
    if not value or not value.strip():
        raise ValueError(f"{field_name} must not be empty or whitespace-only")
    for ch in value:
        code = ord(ch)
        if ch in {"\r", "\n", "\x00", '"'} or code < 0x20 or code == 0x7F:
            raise ValueError(f"{field_name} contains disallowed control or quote characters")
    return value


def decode_config_vdf_b64(config_vdf_b64: str) -> bytes:
    """Decode base64-encoded ``STEAM_CONFIG_VDF`` bytes without echoing secret input."""
    cleaned = config_vdf_b64.strip()
    if not cleaned:
        raise ValueError("STEAM_CONFIG_VDF must not be empty or whitespace-only")
    try:
        decoded = base64.b64decode(cleaned.encode("ascii"), validate=True)
    except (UnicodeEncodeError, binascii.Error, ValueError):
        raise ValueError("STEAM_CONFIG_VDF is not valid base64") from None
    if not decoded:
        raise ValueError("STEAM_CONFIG_VDF decoded to empty bytes")
    return decoded


def render_steamcmd_runscript(
    *,
    auth_mode: SteamAuthMode,
    username: str,
    vdf_path: Path,
    password: str | None = None,
    totp_code: str | None = None,
) -> str:
    """Render an LF-only SteamCMD ``+runscript`` with fail-fast and no-prompt directives."""
    clean_user = validate_runscript_token(username, field_name="username")
    clean_vdf = validate_runscript_token(str(vdf_path.resolve()), field_name="vdf_path")

    if auth_mode == "totp":
        if password is None:
            raise ValueError("password is required for auth_mode='totp'")
        if totp_code is None:
            raise ValueError("totp_code is required for auth_mode='totp'")
        clean_pass = validate_runscript_token(password, field_name="password")
        clean_totp = validate_runscript_token(totp_code, field_name="totp_code")
        login_line = f'login "{clean_user}" "{clean_pass}" "{clean_totp}"'
    elif auth_mode == "cached_login":
        if password is not None:
            raise ValueError("password must not be provided for auth_mode='cached_login'")
        if totp_code is not None:
            raise ValueError("totp_code must not be provided for auth_mode='cached_login'")
        login_line = f'login "{clean_user}"'
    else:
        if password is not None:
            clean_pass = validate_runscript_token(password, field_name="password")
            login_line = f'login "{clean_user}" "{clean_pass}"'
        else:
            login_line = f'login "{clean_user}"'

    lines = [
        "@ShutdownOnFailedCommand 1",
        "@NoPromptForPassword 1",
        login_line,
        f'workshop_build_item "{clean_vdf}"',
        "quit",
    ]
    return "\n".join(lines) + "\n"


def secure_shred_file(path: Path) -> None:
    """Overwrite a regular non-symlink file with zero bytes and flush before unlinking."""
    if not path.exists() and not path.is_symlink():
        return
    if path.is_symlink():
        path.unlink(missing_ok=True)
        return
    if path.is_file():
        size = path.stat().st_size
        if size > 0:
            with contextlib.suppress(OSError):
                os.chmod(path, stat.S_IREAD | stat.S_IWRITE)
            with path.open("r+b") as fh:
                fh.write(b"\x00" * size)
                fh.flush()
                with contextlib.suppress(OSError):
                    os.fsync(fh.fileno())
        path.unlink(missing_ok=True)


def _extract_connect_cache_secrets(config_vdf_bytes: bytes) -> list[str]:
    text = config_vdf_bytes.decode("utf-8", errors="ignore")
    extracted: list[str] = []
    for block_match in _CONNECT_CACHE_BLOCK_RE.finditer(text):
        for val_match in _CONNECT_CACHE_QUOTED_VAL_RE.finditer(block_match.group(0)):
            token = val_match.group(1).strip()
            if token:
                extracted.append(token)
    return extracted


def scrub_steamcmd_output(
    text: str,
    *,
    secrets: Iterable[str] = (),
    case_insensitive_secrets: Iterable[str] = (),
) -> str:
    """Scrub literal secrets, case-insensitive usernames, ConnectCache, login, and >=32 hex."""
    scrubbed = text.replace("\r\n", "\n").replace("\r", "\n")

    unique_secrets: set[str] = set()
    for secret in secrets:
        if secret:
            unique_secrets.add(secret)
            stripped = secret.strip()
            if stripped:
                unique_secrets.add(stripped)

    for secret in sorted(unique_secrets, key=len, reverse=True):
        scrubbed = scrubbed.replace(secret, REDACTED_TOKEN)

    unique_ci_secrets: set[str] = set()
    for secret in case_insensitive_secrets:
        if secret:
            unique_ci_secrets.add(secret)
            stripped = secret.strip()
            if stripped:
                unique_ci_secrets.add(stripped)

    for secret in sorted(unique_ci_secrets, key=len, reverse=True):
        scrubbed = re.sub(
            re.escape(secret),
            lambda _match: REDACTED_TOKEN,
            scrubbed,
            flags=re.IGNORECASE,
        )

    scrubbed = _USER_STATUS_NAME_RE.sub(rf"\1{REDACTED_TOKEN}\2", scrubbed)
    scrubbed = _LOGIN_LINE_RE.sub(rf"\1 {REDACTED_TOKEN}", scrubbed)
    scrubbed = _PLUS_LOGIN_RE.sub(rf"\1 {REDACTED_TOKEN}", scrubbed)
    scrubbed = _CONNECT_CACHE_BLOCK_RE.sub(
        f'"ConnectCache" {{ {REDACTED_TOKEN} }}',
        scrubbed,
    )
    scrubbed = _CONNECT_CACHE_INLINE_RE.sub(rf"\1{REDACTED_TOKEN}", scrubbed)
    scrubbed = _HEX_TOKEN_RE.sub(REDACTED_TOKEN, scrubbed)
    return scrubbed


def extract_allowlisted_diagnostics(
    scrubbed_output: str,
    *,
    max_lines: int = MAX_DIAGNOSTIC_LINES,
) -> list[str]:
    """Keep strictly allowlisted SteamCMD stage/status lines capped at ``max_lines``."""
    if max_lines <= 0:
        return []
    selected: list[str] = []
    for raw_line in scrubbed_output.splitlines():
        line = raw_line.rstrip()
        if not line.strip():
            continue
        if "connectcache" in line.lower():
            continue
        if _ALLOWLISTED_DIAGNOSTIC_RE.search(line):
            selected.append(line)
            if len(selected) >= max_lines:
                break
    return selected


def classify_auth_failure(
    scrubbed_output: str,
    *,
    auth_mode: SteamAuthMode | None = None,
) -> str | None:
    """Classify known SteamCMD authentication failure signatures without blind retries."""
    for pattern, reason in _AUTH_FAILURE_PATTERNS:
        if pattern.search(scrubbed_output):
            return reason
    for pattern in _LOGIN_FAILURE_PATTERNS:
        if pattern.search(scrubbed_output):
            return "invalid_password" if auth_mode == "totp" else "cached_credentials_missing"
    return None


def evaluate_steamcmd_output(
    scrubbed_stdout: str,
    scrubbed_stderr: str,
    *,
    exit_code: int,
    expected_publishedfileid: int,
    auth_mode: SteamAuthMode | None = None,
) -> tuple[bool, bool, str | None, str | None]:
    """Evaluate scrubbed SteamCMD output for explicit success, ID parity, and auth failures."""
    combined = f"{scrubbed_stdout}\n{scrubbed_stderr}"
    auth_failure_reason = classify_auth_failure(combined, auth_mode=auth_mode)
    has_error_marker = bool(_ERROR_MARKER_RE.search(combined))
    has_success_marker = bool(_SUCCESS_MARKER_RE.search(scrubbed_stdout))

    success_confirmed = (
        exit_code == 0
        and has_success_marker
        and not has_error_marker
        and auth_failure_reason is None
    )

    id_pattern = re.compile(rf"(?<!\d){expected_publishedfileid}(?!\d)")
    publishedfileid_confirmed = any(
        id_pattern.search(line)
        for line in scrubbed_stdout.splitlines()
        if not _COMMAND_ECHO_LINE_RE.match(line)
    )

    if auth_failure_reason is not None:
        error_summary: str | None = f"SteamCMD authentication failed ({auth_failure_reason})"
    elif exit_code != 0:
        error_summary = f"SteamCMD exited with non-zero code {exit_code}"
    elif has_error_marker:
        error_summary = "SteamCMD output contained ERROR! or FAILED marker"
    elif not has_success_marker:
        error_summary = "SteamCMD output missing explicit Success. confirmation"
    elif not publishedfileid_confirmed:
        error_summary = (
            f"SteamCMD output did not confirm publishedfileid {expected_publishedfileid}"
        )
    else:
        error_summary = None

    return success_confirmed, publishedfileid_confirmed, auth_failure_reason, error_summary


def serialize_receipt_bytes(receipt: SteamCmdPublishReceipt) -> bytes:
    """Serialize ``SteamCmdPublishReceipt`` to canonical UTF-8 no-BOM LF sorted JSON bytes."""
    payload: object = receipt.model_dump(mode="json")
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return text.encode("utf-8")


def write_publish_receipt(receipt: SteamCmdPublishReceipt, path: Path) -> bytes:
    """Write ``SteamCmdPublishReceipt`` atomically to ``path`` as canonical UTF-8 LF JSON."""
    raw = serialize_receipt_bytes(receipt)
    write_bytes_atomic(path, raw)
    return raw


def load_publish_receipt(path: Path) -> SteamCmdPublishReceipt:
    """Load and strictly validate a ``SteamCmdPublishReceipt`` UTF-8 no-BOM LF JSON file."""
    if not path.is_file():
        raise FileNotFoundError(f"Publish receipt does not exist: {path}")
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"Publish receipt must not contain a UTF-8 BOM: {path}")
    if b"\r" in raw:
        raise ValueError(f"Publish receipt must use LF line endings only: {path}")
    return SteamCmdPublishReceipt.model_validate_json(raw.decode("utf-8"))


def _write_secret_file_0600(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY
    fd = os.open(path, flags, 0o600)
    try:
        fh = os.fdopen(fd, "wb")
    except BaseException:
        os.close(fd)
        raise
    with fh:
        fh.write(data)
        fh.flush()
    os.chmod(path, 0o600)


def _mkdir_0700(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    with contextlib.suppress(OSError):
        os.chmod(path, 0o700)


def _coerce_subprocess_stream(raw: bytes | str | None) -> str:
    if raw is None:
        return ""
    if isinstance(raw, bytes):
        return raw.decode("utf-8", errors="replace")
    return raw


def _resolve_temp_base(temp_root: Path | None) -> Path:
    if temp_root is not None:
        return temp_root
    runner_temp = os.environ.get("RUNNER_TEMP", "").strip()
    if runner_temp:
        return Path(runner_temp)
    return Path(tempfile.gettempdir())


def _validate_positive_timeout(value: float, *, field_name: str) -> float:
    if isinstance(value, bool) or not math.isfinite(value) or value <= 0.0:
        raise ValueError(f"{field_name} must be finite and > 0.0, got {value!r}")
    return float(value)


def resolve_steamcmd_executable(executable: Path) -> Path:
    """Resolve a SteamCMD executable path (including bare PATH names) to an absolute path."""
    if len(executable.parts) == 1 and not executable.exists():
        found = shutil.which(str(executable))
        if found is not None:
            return Path(found).resolve()
    return executable.resolve()


def _invoke_runner(
    runner: SubprocessRunner | SubprocessRunnerWithCwd,
    args: Sequence[str],
    *,
    timeout: float,
    env: Mapping[str, str],
    working_dir: Path | None,
) -> subprocess.CompletedProcess[str]:
    if working_dir is not None:
        cwd_runner = cast(SubprocessRunnerWithCwd, runner)
        return cwd_runner(
            args,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=env,
            cwd=str(working_dir),
            check=False,
        )
    return runner(
        args,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env,
        check=False,
    )


def _make_skipped_smoke_probe(
    publishedfileid: int,
    *,
    strict: bool,
    pre_time_updated: int | None,
) -> SmokeProbeResult:
    return SmokeProbeResult(
        publishedfileid=publishedfileid,
        status="skipped",
        verified=False,
        strict=strict,
        pre_time_updated=pre_time_updated,
        post_time_updated=None,
        attempts=0,
        http_status=None,
        steam_result=None,
        detail="Skipped post-upload smoke probe because SteamCMD upload did not succeed.",
    )


def run_steamcmd_publish(
    *,
    steamcmd_executable: Path,
    vdf_path: Path,
    edition: Season,
    publishedfileid: int,
    auth_mode: SteamAuthMode,
    credentials: SteamCmdCredentials,
    layout: StagingLayout = "dir",
    temp_root: Path | None = None,
    working_dir: Path | None = None,
    payload_sha256: str | None = None,
    package_version: str | None = None,
    min_totp_remaining_seconds: float = DEFAULT_MIN_REMAINING_SECONDS,
    bootstrap_timeout_seconds: float = DEFAULT_BOOTSTRAP_TIMEOUT_SECONDS,
    upload_timeout_seconds: float = DEFAULT_UPLOAD_TIMEOUT_SECONDS,
    on_dynamic_secret: Callable[[str], None] | None = None,
    runner: SubprocessRunner | SubprocessRunnerWithCwd = subprocess.run,
    clock: Callable[[], float] = time.time,
    sleeper: Callable[[float], None] = time.sleep,
    smoke_probe: bool = False,
    strict_smoke_probe: bool = False,
    smoke_probe_transport: SteamWebApiPostTransport | None = None,
) -> SteamCmdPublishReceipt:
    """Execute sanitized SteamCMD upload (bootstrap ``+quit`` -> auth -> ``+runscript``)."""
    if strict_smoke_probe and not smoke_probe:
        raise ValueError("strict_smoke_probe=True requires smoke_probe=True")
    if isinstance(publishedfileid, bool) or publishedfileid <= 0:
        raise ValueError(f"publishedfileid must be a positive integer, got {publishedfileid!r}")
    validated_bootstrap_timeout = _validate_positive_timeout(
        bootstrap_timeout_seconds,
        field_name="bootstrap_timeout_seconds",
    )
    validated_upload_timeout = _validate_positive_timeout(
        upload_timeout_seconds,
        field_name="upload_timeout_seconds",
    )
    if payload_sha256 is not None and _SHA256_RE.fullmatch(payload_sha256) is None:
        raise ValueError(
            "payload_sha256 must be a lowercase 64-character hex SHA-256 digest, "
            f"got {payload_sha256!r}"
        )
    if package_version is not None and len(package_version) == 0:
        raise ValueError("package_version must be a non-empty string when provided")

    effective_steamcmd = (
        resolve_steamcmd_executable(steamcmd_executable)
        if (working_dir is not None and not steamcmd_executable.is_absolute())
        else steamcmd_executable
    )

    validate_runscript_token(credentials.username, field_name="username")
    validate_runscript_token(str(vdf_path.resolve()), field_name="vdf_path")

    config_vdf_bytes: bytes | None = None
    secrets_to_scrub: list[str] = [credentials.username]
    case_insensitive_secrets_to_scrub: tuple[str, ...] = (credentials.username,)

    if auth_mode == "totp":
        if credentials.password is None:
            raise ValueError("password is required for auth_mode='totp'")
        validate_runscript_token(credentials.password, field_name="password")
        if credentials.shared_secret_b64 is None:
            raise ValueError("shared_secret_b64 is required for auth_mode='totp'")
        decode_shared_secret(credentials.shared_secret_b64)
        secrets_to_scrub.extend([credentials.password, credentials.shared_secret_b64])
    elif auth_mode == "cached_login":
        if credentials.password is not None:
            raise ValueError("password must not be provided for auth_mode='cached_login'")
        if credentials.shared_secret_b64 is not None:
            raise ValueError("shared_secret_b64 must not be provided for auth_mode='cached_login'")
        if credentials.config_vdf_b64 is not None:
            raise ValueError("config_vdf_b64 must not be provided for auth_mode='cached_login'")
    else:
        if credentials.config_vdf_b64 is None:
            raise ValueError("config_vdf_b64 is required for auth_mode='config_vdf'")
        config_vdf_bytes = decode_config_vdf_b64(credentials.config_vdf_b64)
        secrets_to_scrub.append(credentials.config_vdf_b64)
        secrets_to_scrub.extend(_extract_connect_cache_secrets(config_vdf_bytes))
        if credentials.password is not None:
            validate_runscript_token(credentials.password, field_name="password")
            secrets_to_scrub.append(credentials.password)

    pre_vdf_id = parse_vdf_publishedfileid(vdf_path.read_text("utf-8"))
    if pre_vdf_id != publishedfileid:
        raise ValueError(
            f"Pre-run VDF publishedfileid {pre_vdf_id} does not match expected {publishedfileid}"
        )

    pre_time_updated: int | None = None
    upload_started_epoch: int | None = None
    if smoke_probe:
        pre_probe = query_published_file_details(
            publishedfileid,
            timeout_seconds=DEFAULT_SMOKE_PROBE_TIMEOUT_SECONDS,
            transport=smoke_probe_transport,
        )
        pre_time_updated = pre_probe.post_time_updated if pre_probe.verified else None
        upload_started_epoch = int(clock())

    base_temp = _resolve_temp_base(temp_root)
    base_temp.mkdir(parents=True, exist_ok=True)
    work_dir = Path(tempfile.mkdtemp(prefix="ets2r-steamcmd-", dir=base_temp))
    with contextlib.suppress(OSError):
        os.chmod(work_dir, 0o700)

    shred_targets: list[Path] = []
    child_env = dict(os.environ)

    upload_exit_code = -1
    bootstrap_exit_code = -1
    success_confirmed = False
    publishedfileid_confirmed = False
    vdf_matched = False
    auth_failure_reason: str | None = None
    error_summary: str | None = None
    steamcmd_ok = False
    diagnostics: list[str] = []

    try:
        if auth_mode == "config_vdf" and config_vdf_bytes is not None:
            tmp_home = work_dir / "home"
            _mkdir_0700(tmp_home)
            xdg_data_home = tmp_home / ".local" / "share"
            xdg_cfg_dir = xdg_data_home / "Steam" / "config"
            legacy_cfg_dir = tmp_home / "Steam" / "config"
            _mkdir_0700(xdg_cfg_dir)
            _mkdir_0700(legacy_cfg_dir)

            xdg_cfg_path = xdg_cfg_dir / "config.vdf"
            legacy_cfg_path = legacy_cfg_dir / "config.vdf"
            shred_targets.extend([xdg_cfg_path, legacy_cfg_path])
            _write_secret_file_0600(xdg_cfg_path, config_vdf_bytes)
            _write_secret_file_0600(legacy_cfg_path, config_vdf_bytes)

            child_env["HOME"] = str(tmp_home)
            child_env["XDG_DATA_HOME"] = str(xdg_data_home)

        try:
            bootstrap_proc = _invoke_runner(
                runner,
                [str(effective_steamcmd), "+quit"],
                timeout=validated_bootstrap_timeout,
                env=child_env,
                working_dir=working_dir,
            )
        except subprocess.TimeoutExpired as exc:
            partial_out = scrub_steamcmd_output(
                f"{_coerce_subprocess_stream(exc.stdout)}\n{_coerce_subprocess_stream(exc.stderr)}",
                secrets=secrets_to_scrub,
                case_insensitive_secrets=case_insensitive_secrets_to_scrub,
            )
            return SteamCmdPublishReceipt(
                edition=edition,
                auth_mode=auth_mode,
                layout=layout,
                publishedfileid=publishedfileid,
                ok=False,
                exit_code=-1,
                bootstrap_exit_code=-1,
                success_confirmed=False,
                publishedfileid_confirmed=False,
                vdf_publishedfileid_matched=False,
                auth_failure_reason=None,
                error_summary="SteamCMD timed out during bootstrap (+quit)",
                payload_sha256=payload_sha256,
                package_version=package_version,
                diagnostics=extract_allowlisted_diagnostics(partial_out),
                smoke_probe=(
                    _make_skipped_smoke_probe(
                        publishedfileid,
                        strict=strict_smoke_probe,
                        pre_time_updated=pre_time_updated,
                    )
                    if smoke_probe
                    else None
                ),
            )
        except OSError as exc:
            msg = scrub_steamcmd_output(
                str(exc),
                secrets=secrets_to_scrub,
                case_insensitive_secrets=case_insensitive_secrets_to_scrub,
            )
            return SteamCmdPublishReceipt(
                edition=edition,
                auth_mode=auth_mode,
                layout=layout,
                publishedfileid=publishedfileid,
                ok=False,
                exit_code=-1,
                bootstrap_exit_code=-1,
                success_confirmed=False,
                publishedfileid_confirmed=False,
                vdf_publishedfileid_matched=False,
                auth_failure_reason=None,
                error_summary=f"SteamCMD execution failed during bootstrap: {msg}",
                payload_sha256=payload_sha256,
                package_version=package_version,
                diagnostics=[],
                smoke_probe=(
                    _make_skipped_smoke_probe(
                        publishedfileid,
                        strict=strict_smoke_probe,
                        pre_time_updated=pre_time_updated,
                    )
                    if smoke_probe
                    else None
                ),
            )

        if bootstrap_proc.returncode != 0:
            boot_combined = scrub_steamcmd_output(
                f"{bootstrap_proc.stdout or ''}\n{bootstrap_proc.stderr or ''}",
                secrets=secrets_to_scrub,
                case_insensitive_secrets=case_insensitive_secrets_to_scrub,
            )
            boot_auth_failure = classify_auth_failure(boot_combined, auth_mode=auth_mode)
            boot_error_summary = (
                f"SteamCMD bootstrap (+quit) exited with non-zero code {bootstrap_proc.returncode}"
            )
            if auth_mode == "cached_login" and boot_auth_failure is not None:
                boot_error_summary = f"{boot_error_summary}. {_CACHED_LOGIN_REFRESH_HINT}"
            return SteamCmdPublishReceipt(
                edition=edition,
                auth_mode=auth_mode,
                layout=layout,
                publishedfileid=publishedfileid,
                ok=False,
                exit_code=bootstrap_proc.returncode,
                bootstrap_exit_code=bootstrap_proc.returncode,
                success_confirmed=False,
                publishedfileid_confirmed=False,
                vdf_publishedfileid_matched=False,
                auth_failure_reason=boot_auth_failure,
                error_summary=boot_error_summary,
                payload_sha256=payload_sha256,
                package_version=package_version,
                diagnostics=extract_allowlisted_diagnostics(boot_combined),
                smoke_probe=(
                    _make_skipped_smoke_probe(
                        publishedfileid,
                        strict=strict_smoke_probe,
                        pre_time_updated=pre_time_updated,
                    )
                    if smoke_probe
                    else None
                ),
            )

        totp_code: str | None = None
        if auth_mode == "totp":
            assert credentials.shared_secret_b64 is not None
            totp_result = mint_steam_totp(
                credentials.shared_secret_b64,
                min_remaining_seconds=min_totp_remaining_seconds,
                clock=clock,
                sleeper=sleeper,
            )
            totp_code = totp_result.code
            secrets_to_scrub.append(totp_code)
            if on_dynamic_secret is not None:
                on_dynamic_secret(totp_code)

        runscript_text = render_steamcmd_runscript(
            auth_mode=auth_mode,
            username=credentials.username,
            password=credentials.password,
            totp_code=totp_code,
            vdf_path=vdf_path,
        )
        runscript_path = work_dir / "upload.runscript"
        shred_targets.append(runscript_path)
        _write_secret_file_0600(runscript_path, runscript_text.encode("utf-8"))

        try:
            upload_proc = _invoke_runner(
                runner,
                [str(effective_steamcmd), "+runscript", str(runscript_path)],
                timeout=validated_upload_timeout,
                env=child_env,
                working_dir=working_dir,
            )
        except subprocess.TimeoutExpired as exc:
            partial_out = scrub_steamcmd_output(
                f"{_coerce_subprocess_stream(exc.stdout)}\n{_coerce_subprocess_stream(exc.stderr)}",
                secrets=secrets_to_scrub,
                case_insensitive_secrets=case_insensitive_secrets_to_scrub,
            )
            return SteamCmdPublishReceipt(
                edition=edition,
                auth_mode=auth_mode,
                layout=layout,
                publishedfileid=publishedfileid,
                ok=False,
                exit_code=-1,
                bootstrap_exit_code=bootstrap_proc.returncode,
                success_confirmed=False,
                publishedfileid_confirmed=False,
                vdf_publishedfileid_matched=False,
                auth_failure_reason=None,
                error_summary="SteamCMD timed out during upload (+runscript)",
                payload_sha256=payload_sha256,
                package_version=package_version,
                diagnostics=extract_allowlisted_diagnostics(partial_out),
                smoke_probe=(
                    _make_skipped_smoke_probe(
                        publishedfileid,
                        strict=strict_smoke_probe,
                        pre_time_updated=pre_time_updated,
                    )
                    if smoke_probe
                    else None
                ),
            )
        except OSError as exc:
            msg = scrub_steamcmd_output(
                str(exc),
                secrets=secrets_to_scrub,
                case_insensitive_secrets=case_insensitive_secrets_to_scrub,
            )
            return SteamCmdPublishReceipt(
                edition=edition,
                auth_mode=auth_mode,
                layout=layout,
                publishedfileid=publishedfileid,
                ok=False,
                exit_code=-1,
                bootstrap_exit_code=bootstrap_proc.returncode,
                success_confirmed=False,
                publishedfileid_confirmed=False,
                vdf_publishedfileid_matched=False,
                auth_failure_reason=None,
                error_summary=f"SteamCMD execution failed during upload: {msg}",
                payload_sha256=payload_sha256,
                package_version=package_version,
                diagnostics=[],
                smoke_probe=(
                    _make_skipped_smoke_probe(
                        publishedfileid,
                        strict=strict_smoke_probe,
                        pre_time_updated=pre_time_updated,
                    )
                    if smoke_probe
                    else None
                ),
            )

        scrubbed_stdout = scrub_steamcmd_output(
            upload_proc.stdout or "",
            secrets=secrets_to_scrub,
            case_insensitive_secrets=case_insensitive_secrets_to_scrub,
        )
        scrubbed_stderr = scrub_steamcmd_output(
            upload_proc.stderr or "",
            secrets=secrets_to_scrub,
            case_insensitive_secrets=case_insensitive_secrets_to_scrub,
        )
        (
            success_confirmed,
            publishedfileid_confirmed,
            auth_failure_reason,
            error_summary,
        ) = evaluate_steamcmd_output(
            scrubbed_stdout,
            scrubbed_stderr,
            exit_code=upload_proc.returncode,
            expected_publishedfileid=publishedfileid,
            auth_mode=auth_mode,
        )
        try:
            post_vdf_id = parse_vdf_publishedfileid(vdf_path.read_text("utf-8"))
            vdf_matched = post_vdf_id == publishedfileid
        except (OSError, ValueError):
            vdf_matched = False

        if not vdf_matched and error_summary is None:
            error_summary = f"Post-run VDF publishedfileid did not match expected {publishedfileid}"

        if auth_mode == "cached_login" and auth_failure_reason is not None:
            assert error_summary is not None
            error_summary = f"{error_summary}. {_CACHED_LOGIN_REFRESH_HINT}"

        upload_exit_code = upload_proc.returncode
        bootstrap_exit_code = bootstrap_proc.returncode
        steamcmd_ok = (
            bootstrap_exit_code == 0
            and upload_exit_code == 0
            and success_confirmed
            and publishedfileid_confirmed
            and vdf_matched
            and auth_failure_reason is None
        )
        diagnostics = extract_allowlisted_diagnostics(f"{scrubbed_stdout}\n{scrubbed_stderr}")
    finally:
        for target in shred_targets:
            with contextlib.suppress(OSError):
                secure_shred_file(target)
        shutil.rmtree(work_dir, ignore_errors=True)

    probe_result: SmokeProbeResult | None = None
    final_ok = steamcmd_ok
    final_error_summary = error_summary

    if smoke_probe:
        if not steamcmd_ok:
            probe_result = _make_skipped_smoke_probe(
                publishedfileid,
                strict=strict_smoke_probe,
                pre_time_updated=pre_time_updated,
            )
        else:
            probe_result = run_post_upload_smoke_probe(
                publishedfileid,
                pre_time_updated=pre_time_updated,
                upload_started_epoch=upload_started_epoch,
                strict=strict_smoke_probe,
                transport=smoke_probe_transport,
                clock=clock,
                sleeper=sleeper,
            )
            if strict_smoke_probe and not probe_result.verified:
                final_ok = False
                if probe_result.detail:
                    final_error_summary = (
                        f"Strict smoke probe failed ({probe_result.status}): {probe_result.detail}"
                    )
                else:
                    final_error_summary = f"Strict smoke probe failed ({probe_result.status})"

    return SteamCmdPublishReceipt(
        edition=edition,
        auth_mode=auth_mode,
        layout=layout,
        publishedfileid=publishedfileid,
        ok=final_ok,
        exit_code=upload_exit_code,
        bootstrap_exit_code=bootstrap_exit_code,
        success_confirmed=success_confirmed,
        publishedfileid_confirmed=publishedfileid_confirmed,
        vdf_publishedfileid_matched=vdf_matched,
        auth_failure_reason=auth_failure_reason,
        error_summary=final_error_summary,
        payload_sha256=payload_sha256,
        package_version=package_version,
        diagnostics=diagnostics,
        smoke_probe=probe_result,
    )
