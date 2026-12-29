"""Strict 4-key Steamworks update VDF writer, plain-text changenote converter, and stager."""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from ets2_realism.package.builder import write_deterministic_zip
from ets2_realism.paths import DEFAULT_BASELINE_REL, resolve_bundled_path
from ets2_realism.publish._io import is_dir_junction, write_bytes_atomic
from ets2_realism.registry.models import Season
from ets2_realism.validate.models import PackageProfile
from ets2_realism.validate.workshop import validate_workshop_package
from ets2_realism.vfs.types import normalize_vfs_path

StagingLayout = Literal["dir", "zip"]

ETS2_APP_ID: Final[Literal[227300]] = 227300
MAX_CHANGENOTE_UTF8_BYTES: Final[int] = 8_000
ALLOWED_UPDATE_VDF_KEYS: Final[tuple[str, str, str, str]] = (
    "appid",
    "publishedfileid",
    "contentfolder",
    "changenote",
)
FORBIDDEN_UPDATE_VDF_KEYS: Final[frozenset[str]] = frozenset(
    {"title", "description", "previewfile", "visibility"}
)

_VALID_PACKAGE_PROFILES: Final[frozenset[str]] = frozenset({"core", "promods", "combo"})

_SHA256_PATTERN: Final[str] = r"^[0-9a-f]{64}$"
_MD_LINK_RE: Final[re.Pattern[str]] = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
_MD_HEADING_RE: Final[re.Pattern[str]] = re.compile(r"^\s*#{1,6}\s+(.*?)(?:\s+#+\s*)?$")
_MD_BLOCKQUOTE_RE: Final[re.Pattern[str]] = re.compile(r"^\s*>\s?")
_MD_BULLET_RE: Final[re.Pattern[str]] = re.compile(r"^\s*[*+]\s+")
_MD_BOLD_ASTERISK_RE: Final[re.Pattern[str]] = re.compile(
    r"(?<![/\\])\*\*((?![\s/\\])(?:(?!\*\*).)+?(?<=[^\s/\\])|\s+)\*\*(?![/\\])"
)
_MD_BOLD_UNDERSCORE_RE: Final[re.Pattern[str]] = re.compile(r"__(?=\S)(.+?)(?<=\S)__")
_MD_ITALIC_ASTERISK_RE: Final[re.Pattern[str]] = re.compile(
    r"(?<![\w/\\*-])\*(?![\s.])([^*\n]+?)(?<=[^\s/\\*])\*(?![\w/\\*-]|\.\w)"
)
_EXCESS_BLANK_LINES_RE: Final[re.Pattern[str]] = re.compile(r"\n{3,}")

__all__ = [
    "ALLOWED_UPDATE_VDF_KEYS",
    "ETS2_APP_ID",
    "FORBIDDEN_UPDATE_VDF_KEYS",
    "MAX_CHANGENOTE_UTF8_BYTES",
    "PreparedSteamCmdUpload",
    "StagingLayout",
    "WorkshopUpdateVdfSpec",
    "assert_vdf_outside_contentfolder",
    "escape_vdf_value",
    "format_plain_text_changenote",
    "parse_vdf_publishedfileid",
    "prepare_steamcmd_upload",
    "render_update_vdf",
    "stage_workshop_contentfolder",
    "write_update_vdf",
]


def _normalize_newlines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _validate_no_disallowed_controls(text: str) -> None:
    for ch in text:
        code = ord(ch)
        if code == 0x7F or (code < 0x20 and ch != "\n"):
            raise ValueError(f"Disallowed control character U+{code:04X} in VDF string value")


def escape_vdf_value(value: str) -> str:
    """Normalize newlines, reject non-LF control characters, and escape ``\\`` and ``\"``."""
    normalized = _normalize_newlines(value)
    _validate_no_disallowed_controls(normalized)
    return normalized.replace("\\", "\\\\").replace('"', '\\"')


def assert_vdf_outside_contentfolder(vdf_path: Path, contentfolder: Path) -> None:
    """Assert ``vdf_path`` resolves strictly outside ``contentfolder`` (prevents SCS 00003)."""
    resolved_vdf = vdf_path.resolve()
    resolved_content = contentfolder.resolve()
    if resolved_vdf == resolved_content or resolved_vdf.is_relative_to(resolved_content):
        raise ValueError(
            f"VDF path {resolved_vdf} must be strictly outside contentfolder {resolved_content} "
            "(avoids SCS Workshop error 00003)"
        )


class WorkshopUpdateVdfSpec(BaseModel):
    """Strict 4-key Steamworks ``workshop_build_item`` update VDF specification (D-05)."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    appid: Literal[227300] = ETS2_APP_ID
    publishedfileid: int = Field(gt=0)
    contentfolder: Path
    changenote: str = Field(min_length=1)

    @field_validator("contentfolder")
    @classmethod
    def _resolve_contentfolder(cls, value: Path) -> Path:
        if not str(value).strip():
            raise ValueError("contentfolder must not be empty")
        return value.resolve()

    @field_validator("changenote")
    @classmethod
    def _validate_changenote(cls, value: str) -> str:
        normalized = _normalize_newlines(value)
        _validate_no_disallowed_controls(normalized)
        if not normalized.strip():
            raise ValueError("changenote must not be empty or whitespace-only")
        encoded_len = len(normalized.encode("utf-8"))
        if encoded_len > MAX_CHANGENOTE_UTF8_BYTES:
            raise ValueError(
                f"changenote UTF-8 byte length {encoded_len} exceeds limit "
                f"{MAX_CHANGENOTE_UTF8_BYTES}"
            )
        return normalized


class PreparedSteamCmdUpload(BaseModel):
    """Validated, staged SteamCMD upload bundle and strict 4-key VDF metadata."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    edition: Season
    layout: StagingLayout
    profile: PackageProfile = "core"
    publishedfileid: int = Field(gt=0)
    contentfolder: Path
    vdf_path: Path
    changenote_bytes: int = Field(ge=1, le=MAX_CHANGENOTE_UTF8_BYTES)
    changenote_truncated: bool
    staged_file_count: int = Field(ge=1)
    universal_zip_sha256: str | None = Field(default=None, pattern=_SHA256_PATTERN)
    validation_ok: Literal[True] = True


def _strip_disallowed_controls(text: str) -> str:
    return "".join(ch for ch in text if ch == "\n" or (ord(ch) >= 0x20 and ord(ch) != 0x7F))


def _truncate_utf8_prefix(text: str, max_bytes: int) -> str:
    if max_bytes <= 0:
        return ""
    raw = text.encode("utf-8")
    if len(raw) <= max_bytes:
        return text
    return raw[:max_bytes].decode("utf-8", errors="ignore").rstrip()


def format_plain_text_changenote(
    markdown_text: str,
    *,
    max_bytes: int = MAX_CHANGENOTE_UTF8_BYTES,
) -> tuple[str, bool]:
    """Convert Markdown release notes to Steam-safe plain text capped at ``max_bytes`` UTF-8."""
    if max_bytes <= 0:
        raise ValueError(f"max_bytes must be positive, got {max_bytes}")

    normalized = _strip_disallowed_controls(_normalize_newlines(markdown_text))
    cleaned_lines: list[str] = []
    for raw_line in normalized.split("\n"):
        line = _MD_LINK_RE.sub(r"\1 (\2)", raw_line)
        line = _MD_BLOCKQUOTE_RE.sub("", line)
        heading_match = _MD_HEADING_RE.match(line)
        if heading_match is not None:
            line = heading_match.group(1)
        else:
            line = _MD_BULLET_RE.sub("- ", line)
        line = line.replace("`", "")
        line = _MD_BOLD_ASTERISK_RE.sub(r"\1", line)
        line = _MD_ITALIC_ASTERISK_RE.sub(r"\1", line)
        line = _MD_BOLD_UNDERSCORE_RE.sub(r"\1", line)
        cleaned_lines.append(line.rstrip())

    plain = _EXCESS_BLANK_LINES_RE.sub("\n\n", "\n".join(cleaned_lines)).strip()
    if not plain:
        raise ValueError("Changenote must not be empty or whitespace-only")

    if len(plain.encode("utf-8")) <= max_bytes:
        return plain, False

    full_suffix = f"... (truncated to {max_bytes:,}-byte Steam limit)"
    suffix = full_suffix if len(full_suffix.encode("utf-8")) + 2 <= max_bytes else "..."
    suffix_bytes = len(suffix.encode("utf-8"))
    if suffix_bytes >= max_bytes:
        return _truncate_utf8_prefix("...", max_bytes), True

    # Budget available for body lines preceding "\n" + suffix.
    body_budget = max_bytes - suffix_bytes - 1
    selected_lines: list[str] = []
    used_bytes = 0
    for line in plain.split("\n"):
        line_bytes = len(line.encode("utf-8"))
        separator_bytes = 1 if selected_lines else 0
        if used_bytes + separator_bytes + line_bytes <= body_budget:
            selected_lines.append(line)
            used_bytes += separator_bytes + line_bytes
        else:
            break

    while selected_lines and not selected_lines[-1].strip():
        selected_lines.pop()

    if selected_lines:
        result = "\n".join(selected_lines) + "\n" + suffix
    else:
        first_line = plain.split("\n", 1)[0]
        trimmed = _truncate_utf8_prefix(first_line, max(body_budget, 0))
        result = f"{trimmed}\n{suffix}" if trimmed else suffix

    return result, True


def render_update_vdf(spec: WorkshopUpdateVdfSpec) -> str:
    """Render a strict 4-key Steamworks update VDF (UTF-8 LF, omitting metadata keys)."""
    rows: tuple[tuple[str, str], ...] = (
        ("appid", str(spec.appid)),
        ("publishedfileid", str(spec.publishedfileid)),
        ("contentfolder", escape_vdf_value(str(spec.contentfolder))),
        ("changenote", escape_vdf_value(spec.changenote)),
    )
    body = "\n".join(f'\t"{key}"\t\t"{val}"' for key, val in rows)
    return f'"workshopitem"\n{{\n{body}\n}}\n'


def write_update_vdf(spec: WorkshopUpdateVdfSpec, vdf_path: Path) -> Path:
    """Write a strict 4-key update VDF atomically strictly outside ``spec.contentfolder``."""
    assert_vdf_outside_contentfolder(vdf_path, spec.contentfolder)
    raw = render_update_vdf(spec).encode("utf-8")
    write_bytes_atomic(vdf_path, raw)
    return vdf_path.resolve()


def _tokenize_vdf(vdf_text: str) -> list[tuple[Literal["str", "lbrace", "rbrace"], str]]:
    tokens: list[tuple[Literal["str", "lbrace", "rbrace"], str]] = []
    idx = 0
    length = len(vdf_text)
    while idx < length:
        ch = vdf_text[idx]
        if ch.isspace():
            idx += 1
            continue
        if ch == "{":
            tokens.append(("lbrace", "{"))
            idx += 1
            continue
        if ch == "}":
            tokens.append(("rbrace", "}"))
            idx += 1
            continue
        if ch == '"':
            idx += 1
            buf: list[str] = []
            closed = False
            while idx < length:
                cur = vdf_text[idx]
                if cur == "\\":
                    if idx + 1 >= length:
                        raise ValueError("Unterminated escape sequence in VDF string")
                    nxt = vdf_text[idx + 1]
                    if nxt in {'"', "\\"}:
                        buf.append(nxt)
                    else:
                        buf.append("\\")
                        buf.append(nxt)
                    idx += 2
                    continue
                if cur == '"':
                    closed = True
                    idx += 1
                    break
                buf.append(cur)
                idx += 1
            if not closed:
                raise ValueError("Unterminated quoted string in VDF")
            tokens.append(("str", "".join(buf)))
            continue
        raise ValueError(f"Unexpected character {ch!r} in VDF at offset {idx}")
    return tokens


def parse_vdf_publishedfileid(vdf_text: str) -> int:
    """Parse and validate a single positive integer ``publishedfileid`` from a workshop VDF."""
    tokens = _tokenize_vdf(vdf_text)
    if len(tokens) < 4 or tokens[0] != ("str", "workshopitem") or tokens[1][0] != "lbrace":
        raise ValueError("VDF must begin with a 'workshopitem' object block")

    found_ids: list[str] = []
    idx = 2
    closed_root = False
    while idx < len(tokens):
        kind, val = tokens[idx]
        if kind == "rbrace":
            closed_root = True
            idx += 1
            break
        if kind != "str":
            raise ValueError(f"Expected quoted key in VDF block, got {val!r}")
        if idx + 1 >= len(tokens) or tokens[idx + 1][0] != "str":
            raise ValueError(f"Expected quoted string value for VDF key {val!r}")
        key = val
        value = tokens[idx + 1][1]
        if key == "publishedfileid":
            found_ids.append(value)
        idx += 2

    if not closed_root or idx != len(tokens):
        raise ValueError("Malformed or trailing tokens outside 'workshopitem' VDF block")
    if len(found_ids) != 1:
        raise ValueError(
            f"Expected strictly 1 'publishedfileid' entry in VDF, found {len(found_ids)}"
        )
    raw_id = found_ids[0].strip()
    if not raw_id.isascii() or not raw_id.isdigit():
        raise ValueError(f"Invalid non-numeric 'publishedfileid' in VDF: {raw_id!r}")
    parsed = int(raw_id)
    if parsed <= 0:
        raise ValueError(f"'publishedfileid' in VDF must be > 0, got {parsed}")
    return parsed


def _assert_safe_source_path(path: Path, resolved_root: Path, label: str) -> None:
    if path.is_symlink() or is_dir_junction(path):
        raise ValueError(
            f"Symlinks or directory junctions are not allowed in Workshop payload ({label}): {path}"
        )
    if not path.resolve().is_relative_to(resolved_root):
        raise ValueError(f"Workshop payload entry escapes source root ({label}): {path}")


def _collect_universal_entries(
    resolved_src: Path,
    universal_src: Path,
) -> list[tuple[str, Path]]:
    _assert_safe_source_path(universal_src, resolved_src, "universal/")
    if not universal_src.is_dir():
        raise FileNotFoundError(f"Missing universal/ in source Workshop root: {universal_src}")

    entries: list[tuple[str, Path]] = []
    for dirpath_str, dirnames, filenames in os.walk(universal_src, followlinks=False):
        cur_dir = Path(dirpath_str)
        for dname in list(dirnames):
            _assert_safe_source_path(cur_dir / dname, resolved_src, "directory")
        dirnames.sort()

        for fname in sorted(filenames):
            src_file = cur_dir / fname
            _assert_safe_source_path(src_file, resolved_src, "file")
            if not src_file.is_file():
                continue
            rel_posix = normalize_vfs_path(src_file.relative_to(universal_src).as_posix())
            entries.append((rel_posix, src_file))

    entries.sort(key=lambda item: item[0])
    if not entries:
        raise ValueError(f"Source Workshop universal/ directory is empty: {universal_src}")
    return entries


def stage_workshop_contentfolder(
    source_workshop_dir: Path,
    staging_dir: Path,
    *,
    layout: StagingLayout = "dir",
) -> tuple[Path, int, str | None]:
    """Stage a Workshop payload into ``staging_dir`` as ``dir`` or ``zip`` layout."""
    if source_workshop_dir.is_symlink() or is_dir_junction(source_workshop_dir):
        raise ValueError(
            f"Symlinks or junctions are not allowed as source Workshop root: {source_workshop_dir}"
        )
    if not source_workshop_dir.is_dir():
        raise FileNotFoundError(f"Source Workshop directory does not exist: {source_workshop_dir}")

    resolved_src = source_workshop_dir.resolve()
    resolved_dst = staging_dir.resolve()
    if (
        resolved_dst == resolved_src
        or resolved_dst.is_relative_to(resolved_src)
        or resolved_src.is_relative_to(resolved_dst)
    ):
        raise ValueError(
            f"staging_dir ({resolved_dst}) must not overlap source_workshop_dir ({resolved_src})"
        )

    versions_src = source_workshop_dir / "versions.sii"
    _assert_safe_source_path(versions_src, resolved_src, "versions.sii")
    if not versions_src.is_file():
        raise FileNotFoundError(f"Missing versions.sii in source Workshop root: {versions_src}")
    versions_bytes = versions_src.read_bytes()
    if not versions_bytes.strip():
        raise ValueError(f"Source Workshop versions.sii is empty: {versions_src}")

    universal_entries = _collect_universal_entries(resolved_src, source_workshop_dir / "universal")

    if staging_dir.is_symlink() or is_dir_junction(staging_dir):
        raise ValueError(f"staging_dir must not be a symlink or junction: {staging_dir}")
    if staging_dir.exists():
        shutil.rmtree(staging_dir)
    staging_dir.mkdir(parents=True, exist_ok=True)

    (staging_dir / "versions.sii").write_bytes(versions_bytes)

    if layout == "zip":
        zip_entries = {
            rel_posix: src_file.read_bytes() for rel_posix, src_file in universal_entries
        }
        zip_sha256 = write_deterministic_zip(staging_dir / "universal.zip", zip_entries)
        return resolved_dst, 2, zip_sha256

    for rel_posix, src_file in universal_entries:
        dest_file = staging_dir / "universal" / rel_posix
        if not dest_file.resolve().is_relative_to(resolved_dst):
            raise ValueError(f"Staged file escapes staging_dir: {dest_file}")
        dest_file.parent.mkdir(parents=True, exist_ok=True)
        dest_file.write_bytes(src_file.read_bytes())

    return resolved_dst, 1 + len(universal_entries), None


def prepare_steamcmd_upload(
    *,
    edition: Season,
    publishedfileid: int,
    source_workshop_dir: Path,
    staging_dir: Path,
    vdf_path: Path,
    changenote_markdown: str,
    layout: StagingLayout = "dir",
    baseline_dir: Path | None = None,
    profile: PackageProfile = "core",
) -> PreparedSteamCmdUpload:
    """Stage, Offline-SCS-Validate, and emit a strict 4-key SteamCMD update VDF."""
    if isinstance(publishedfileid, bool) or publishedfileid <= 0:
        raise ValueError(f"publishedfileid must be a positive integer, got {publishedfileid!r}")
    if profile not in _VALID_PACKAGE_PROFILES:
        raise ValueError(
            f"Unsupported package profile {profile!r}; expected one of "
            f"{sorted(_VALID_PACKAGE_PROFILES)}"
        )

    assert_vdf_outside_contentfolder(vdf_path, staging_dir)
    changenote, truncated = format_plain_text_changenote(changenote_markdown)
    resolved_contentfolder, staged_file_count, zip_sha256 = stage_workshop_contentfolder(
        source_workshop_dir,
        staging_dir,
        layout=layout,
    )

    resolved_baseline_dir = resolve_bundled_path(DEFAULT_BASELINE_REL, explicit=baseline_dir)
    report = validate_workshop_package(
        resolved_contentfolder,
        baseline_dir=resolved_baseline_dir,
        profile=profile,
    )
    if not report.ok or report.error_count > 0 or report.warning_count > 0 or report.issues:
        summary = "; ".join(
            f"[{issue.severity.upper()} {issue.code}] {issue.path or '<root>'}: {issue.detail}"
            for issue in report.issues[:5]
        )
        raise ValueError(
            f"Staged Workshop contentfolder failed Offline SCS Validation "
            f"(profile={profile!r}, {report.error_count} errors, "
            f"{report.warning_count} warnings): {summary}"
        )

    spec = WorkshopUpdateVdfSpec(
        appid=ETS2_APP_ID,
        publishedfileid=publishedfileid,
        contentfolder=resolved_contentfolder,
        changenote=changenote,
    )
    written_vdf = write_update_vdf(spec, vdf_path)
    return PreparedSteamCmdUpload(
        edition=edition,
        layout=layout,
        profile=profile,
        publishedfileid=publishedfileid,
        contentfolder=resolved_contentfolder,
        vdf_path=written_vdf,
        changenote_bytes=len(changenote.encode("utf-8")),
        changenote_truncated=truncated,
        staged_file_count=staged_file_count,
        universal_zip_sha256=zip_sha256,
        validation_ok=True,
    )
