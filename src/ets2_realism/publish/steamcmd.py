"""Dual-mode sanitized SteamCMD Workshop runner, runscript builder, and receipt serializer."""

from __future__ import annotations

import base64
import binascii
import contextlib
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Final, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field

from ets2_realism.publish.totp import (
    DEFAULT_MIN_REMAINING_SECONDS,
    decode_shared_secret,
    mint_steam_totp,
)
from ets2_realism.publish.vdf import StagingLayout, parse_vdf_publishedfileid
from ets2_realism.registry.models import Season

SteamAuthMode = Literal["totp", "config_vdf"]

DEFAULT_BOOTSTRAP_TIMEOUT_SECONDS: Final[float] = 180.0
DEFAULT_UPLOAD_TIMEOUT_SECONDS: Final[float] = 300.0
MAX_DIAGNOSTIC_LINES: Final[int] = 40
REDACTED_TOKEN: Final[str] = "[REDACTED]"

_LINE_SUCCESS_RE: Final[re.Pattern[str]] = re.compile(r"(?m)^\s*Success\.\s*$")
_LOGIN_LINE_RE: Final[re.Pattern[str]] = re.compile(r"(?im)^(\s*(?:Steam>\s*)?login\b).*$")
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
    r"|\bAccess Denied\b"
    r"|\bRate Limit Exceeded\b"
    r"|\bCached credentials not found\b"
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
    "classify_auth_failure",
    "decode_config_vdf_b64",
    "evaluate_steamcmd_output",
    "extract_allowlisted_diagnostics",
    "load_publish_receipt",
    "render_steamcmd_runscript",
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


class SteamCmdCredentials(BaseModel):
    """Secret-redacting SteamCMD credentials container for ``totp`` or ``config_vdf`` auth."""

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
    payload_sha256: str | None = None
    package_version: str | None = None
    diagnostics: list[str] = Field(default_factory=list)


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


def scrub_steamcmd_output(text: str, *, secrets: Iterable[str] = ()) -> str:
    """Scrub literal secrets (longest-first), ConnectCache, login lines, and >=32-char hex."""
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


def classify_auth_failure(scrubbed_output: str) -> str | None:
    """Classify known SteamCMD authentication failure signatures (implemented in Task 3)."""
    _ = scrubbed_output
    return None


def evaluate_steamcmd_output(
    scrubbed_stdout: str,
    scrubbed_stderr: str,
    *,
    exit_code: int,
    expected_publishedfileid: int,
) -> tuple[bool, bool, str | None, str | None]:
    """Evaluate scrubbed SteamCMD output for explicit success and ``publishedfileid`` match."""
    _ = scrubbed_stderr
    success_confirmed = exit_code == 0 and bool(_LINE_SUCCESS_RE.search(scrubbed_stdout))
    id_pattern = re.compile(rf"(?<!\d){expected_publishedfileid}(?!\d)")
    publishedfileid_confirmed = bool(id_pattern.search(scrubbed_stdout))
    error_summary = None if (success_confirmed and publishedfileid_confirmed) else "SteamCMD failed"
    return success_confirmed, publishedfileid_confirmed, None, error_summary


def serialize_receipt_bytes(receipt: SteamCmdPublishReceipt) -> bytes:
    """Serialize ``SteamCmdPublishReceipt`` to canonical UTF-8 no-BOM LF sorted JSON bytes."""
    payload: object = receipt.model_dump(mode="json")
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return text.encode("utf-8")


def write_publish_receipt(receipt: SteamCmdPublishReceipt, path: Path) -> bytes:
    """Write ``SteamCmdPublishReceipt`` atomically to ``path`` (implemented in Task 3)."""
    _ = (receipt, path)
    raise NotImplementedError("write_publish_receipt implemented in Task 3")


def load_publish_receipt(path: Path) -> SteamCmdPublishReceipt:
    """Load and validate a ``SteamCmdPublishReceipt`` JSON file (implemented in Task 3)."""
    _ = path
    raise NotImplementedError("load_publish_receipt implemented in Task 3")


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
    payload_sha256: str | None = None,
    package_version: str | None = None,
    min_totp_remaining_seconds: float = DEFAULT_MIN_REMAINING_SECONDS,
    bootstrap_timeout_seconds: float = DEFAULT_BOOTSTRAP_TIMEOUT_SECONDS,
    upload_timeout_seconds: float = DEFAULT_UPLOAD_TIMEOUT_SECONDS,
    on_dynamic_secret: Callable[[str], None] | None = None,
    runner: SubprocessRunner = subprocess.run,
    clock: Callable[[], float] = time.time,
    sleeper: Callable[[float], None] = time.sleep,
) -> SteamCmdPublishReceipt:
    """Execute sanitized SteamCMD upload (bootstrap ``+quit`` -> auth -> ``+runscript``)."""
    if isinstance(publishedfileid, bool) or publishedfileid <= 0:
        raise ValueError(f"publishedfileid must be a positive integer, got {publishedfileid!r}")

    validate_runscript_token(credentials.username, field_name="username")
    validate_runscript_token(str(vdf_path.resolve()), field_name="vdf_path")

    config_vdf_bytes: bytes | None = None
    secrets_to_scrub: list[str] = [credentials.username]

    if auth_mode == "totp":
        if credentials.password is None:
            raise ValueError("password is required for auth_mode='totp'")
        validate_runscript_token(credentials.password, field_name="password")
        if credentials.shared_secret_b64 is None:
            raise ValueError("shared_secret_b64 is required for auth_mode='totp'")
        decode_shared_secret(credentials.shared_secret_b64)
        secrets_to_scrub.extend([credentials.password, credentials.shared_secret_b64])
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

    base_temp = _resolve_temp_base(temp_root)
    base_temp.mkdir(parents=True, exist_ok=True)
    work_dir = Path(tempfile.mkdtemp(prefix="ets2r-steamcmd-", dir=base_temp))
    with contextlib.suppress(OSError):
        os.chmod(work_dir, 0o700)

    shred_targets: list[Path] = []
    child_env = dict(os.environ)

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
            _write_secret_file_0600(xdg_cfg_path, config_vdf_bytes)
            _write_secret_file_0600(legacy_cfg_path, config_vdf_bytes)
            shred_targets.extend([xdg_cfg_path, legacy_cfg_path])

            child_env["HOME"] = str(tmp_home)
            child_env["XDG_DATA_HOME"] = str(xdg_data_home)

        try:
            bootstrap_proc = runner(
                [str(steamcmd_executable), "+quit"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=bootstrap_timeout_seconds,
                env=child_env,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            partial_out = scrub_steamcmd_output(
                f"{_coerce_subprocess_stream(exc.stdout)}\n{_coerce_subprocess_stream(exc.stderr)}",
                secrets=secrets_to_scrub,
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
            )
        except OSError as exc:
            msg = scrub_steamcmd_output(str(exc), secrets=secrets_to_scrub)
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
        _write_secret_file_0600(runscript_path, runscript_text.encode("utf-8"))
        shred_targets.append(runscript_path)

        try:
            upload_proc = runner(
                [str(steamcmd_executable), "+runscript", str(runscript_path)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=upload_timeout_seconds,
                env=child_env,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            partial_out = scrub_steamcmd_output(
                f"{_coerce_subprocess_stream(exc.stdout)}\n{_coerce_subprocess_stream(exc.stderr)}",
                secrets=secrets_to_scrub,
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
            )
        except OSError as exc:
            msg = scrub_steamcmd_output(str(exc), secrets=secrets_to_scrub)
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
            )

        scrubbed_stdout = scrub_steamcmd_output(upload_proc.stdout or "", secrets=secrets_to_scrub)
        scrubbed_stderr = scrub_steamcmd_output(upload_proc.stderr or "", secrets=secrets_to_scrub)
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
        )
        post_vdf_id = parse_vdf_publishedfileid(vdf_path.read_text("utf-8"))
        vdf_matched = post_vdf_id == publishedfileid
        ok = (
            bootstrap_proc.returncode == 0
            and upload_proc.returncode == 0
            and success_confirmed
            and publishedfileid_confirmed
            and vdf_matched
        )
        diagnostics = extract_allowlisted_diagnostics(f"{scrubbed_stdout}\n{scrubbed_stderr}")
        return SteamCmdPublishReceipt(
            edition=edition,
            auth_mode=auth_mode,
            layout=layout,
            publishedfileid=publishedfileid,
            ok=ok,
            exit_code=upload_proc.returncode,
            bootstrap_exit_code=bootstrap_proc.returncode,
            success_confirmed=success_confirmed,
            publishedfileid_confirmed=publishedfileid_confirmed,
            vdf_publishedfileid_matched=vdf_matched,
            auth_failure_reason=auth_failure_reason,
            error_summary=error_summary,
            payload_sha256=payload_sha256,
            package_version=package_version,
            diagnostics=diagnostics,
        )
    finally:
        for target in shred_targets:
            with contextlib.suppress(OSError):
                secure_shred_file(target)
        shutil.rmtree(work_dir, ignore_errors=True)
