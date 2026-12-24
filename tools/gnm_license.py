"""Keep the pinned Google GNM license and its MIT notice byte-for-byte.

The license is supplied from the trusted local source checkout, never fetched
by this module. A source license hash identifies the text, not mesh provenance
or legal clearance for a particular use.
"""

from __future__ import annotations

import hashlib
from pathlib import Path


GNM_SOURCE_REVISION = "69a73d4e70c0daacdb2af9e71cc8e52260868781"
GNM_LICENSE_BLOB_SHA1 = "4a7b3523e1405d867e2fc65e3d58c3346b565236"
GNM_LICENSE_BYTES = 12823
LICENSE_NAME = "LICENSE.GNM.txt"

_LEGACY_REMINDER = (
    b"GNM Body mesh data exported from google/GNM.\n"
    b"Copyright Google LLC.\n"
    b"Licensed under the Apache License, Version 2.0.\n"
    b"https://github.com/google/GNM\n"
    b"https://www.apache.org/licenses/LICENSE-2.0\n"
)
REMINDER = _LEGACY_REMINDER + (
    b"Before redistribution, include the complete upstream LICENSE, "
    b"including its third-party MIT notice.\n"
)


def is_official_license(data: bytes) -> bool:
    if len(data) != GNM_LICENSE_BYTES:
        return False
    # This is the Git blob identity of LICENSE at the pinned source revision,
    # not a general-purpose SHA-1 security mechanism.
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data, usedforsecurity=False).hexdigest() == GNM_LICENSE_BLOB_SHA1


def _read_license_file(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise SystemExit("GNM license is missing or not a regular file")
    try:
        with path.open("rb") as stream:
            data = stream.read(GNM_LICENSE_BYTES + 1)
    except OSError as exc:
        raise SystemExit("Could not read the local GNM license") from exc
    if not data or len(data) > GNM_LICENSE_BYTES:
        raise SystemExit("GNM license is empty or larger than the pinned license")
    return data


def select_export_license(path: Path | None = None) -> bytes:
    if path is None:
        return REMINDER
    data = _read_license_file(path)
    if not is_official_license(data):
        raise SystemExit(
            "GNM LICENSE does not match the pinned source blob; "
            "use the exact unmodified LICENSE bytes from the official checkout"
        )
    return data


def read_bundled_license(path: Path) -> bytes:
    data = _read_license_file(path)
    # Older development packs, including Windows checkouts, may have only the
    # historical short attribution. Preserve it, but never call it complete.
    if not is_official_license(data) and data.replace(b"\r\n", b"\n") not in (
        _LEGACY_REMINDER, REMINDER,
    ):
        raise SystemExit("Unrecognized GNM license; re-export with the official LICENSE file")
    return data


def license_metadata(data: bytes) -> dict[str, str]:
    metadata = {
        "licenseFile": LICENSE_NAME,
        "licenseStatus": "attribution-reminder-only",
    }
    if is_official_license(data):
        metadata.update({
            "licenseStatus": "upstream-license-verified",
            "licenseSourceRevision": GNM_SOURCE_REVISION,
            "licenseSourceBlobSha1": GNM_LICENSE_BLOB_SHA1,
        })
    return metadata
