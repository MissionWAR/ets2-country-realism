"""Clean-room cross-platform ETS2 VFS subsystem."""

from __future__ import annotations

from ets2_realism.vfs.cityhash import cityhash64, hash_vfs_path
from ets2_realism.vfs.dir_archive import DirectoryArchive
from ets2_realism.vfs.hashfs import (
    HashFsV1Archive,
    HashFsV2Archive,
    ProtectedArchiveStub,
    detect_3nk,
    open_archive,
)
from ets2_realism.vfs.stack import (
    EffectiveVfsEntry,
    VfsLayer,
    VfsStack,
    classify_mount_path,
    is_empty_sii_stub,
)
from ets2_realism.vfs.types import (
    DEFAULT_STREAM_CHUNK_BYTES,
    ArchiveDiagnostic,
    CompressionKind,
    DiagnosticKind,
    ProtectedPayloadError,
    UnsupportedCompressionError,
    VfsArchive,
    VfsEntryMeta,
    normalize_vfs_path,
    read_stream_bounded,
)
from ets2_realism.vfs.zip_archive import ZipArchive

__all__ = [
    "DEFAULT_STREAM_CHUNK_BYTES",
    "ArchiveDiagnostic",
    "CompressionKind",
    "DiagnosticKind",
    "DirectoryArchive",
    "EffectiveVfsEntry",
    "HashFsV1Archive",
    "HashFsV2Archive",
    "ProtectedArchiveStub",
    "ProtectedPayloadError",
    "UnsupportedCompressionError",
    "VfsArchive",
    "VfsEntryMeta",
    "VfsLayer",
    "VfsStack",
    "ZipArchive",
    "cityhash64",
    "classify_mount_path",
    "detect_3nk",
    "hash_vfs_path",
    "is_empty_sii_stub",
    "normalize_vfs_path",
    "open_archive",
    "read_stream_bounded",
]
