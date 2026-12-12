"""Keeping the SQLite database alive across restarts on free hosting.

Free hosts wipe the disk on every restart, so the bot:
  * copies the database to data/backups every N minutes and keeps the last few,
  * optionally uploads a gzip+base64 snapshot to a GitHub Gist when GIST_ID and
    GITHUB_TOKEN are set,
  * restores the newest snapshot on boot when the database is missing.
"""

from __future__ import annotations

import base64
import gzip
import logging
from pathlib import Path

import httpx

from ..db import Database

logger = logging.getLogger(__name__)

MAX_GIST_BYTES = 900_000  # GitHub rejects larger gist files
KEEP_BACKUPS = 5


def prune_backups(directory: Path, keep: int = KEEP_BACKUPS) -> list[Path]:
    """Delete all but the newest `keep` backups. Returns the files that were removed."""
    if not directory.exists():
        return []
    files = sorted(directory.glob("bot-*.db"), key=lambda path: path.stat().st_mtime)
    removed = files[:-keep] if len(files) > keep else []
    for path in removed:
        try:
            path.unlink()
        except OSError:
            logger.warning("could not delete old backup %s", path)
    return removed


def encode_snapshot(data: bytes) -> str:
    return base64.b64encode(gzip.compress(data, compresslevel=9)).decode("ascii")


def decode_snapshot(payload: str) -> bytes:
    return gzip.decompress(base64.b64decode(payload))


class GistStore:
    """A gist-backed snapshot store. Disabled unless a token and gist id exist.

    A snapshot holds the users table, so the gist must be secret. The store
    checks that before every upload and refuses to write to a public gist.
    """

    def __init__(
        self,
        token: str,
        gist_id: str,
        filename: str = "marwan-ai-bot.db.gz.b64",
        client: object | None = None,
    ) -> None:
        self.token = token
        self.gist_id = gist_id
        self.filename = filename
        self._client = client

    @property
    def enabled(self) -> bool:
        return bool(self.token and self.gist_id)

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    async def is_secret(self) -> bool | None:
        """True/False from the API, or None when we cannot tell."""
        if not self.enabled:
            return None
        try:
            response = await self._request("get", f"https://api.github.com/gists/{self.gist_id}")
            if response.status_code >= 300:
                logger.warning("could not read the gist: %s", response.status_code)
                return None
            return not bool(response.json().get("public", True))
        except Exception as exc:
            logger.warning("could not check gist visibility: %s", exc)
            return None

    async def _request(self, method: str, url: str, **kwargs):
        if self._client is not None:
            return await getattr(self._client, method)(url, headers=self._headers(), **kwargs)
        async with httpx.AsyncClient(timeout=30) as client:
            return await getattr(client, method)(url, headers=self._headers(), **kwargs)

    async def upload(self, path: Path) -> bool:
        if not self.enabled:
            return False
        secret = await self.is_secret()
        if secret is not True:
            logger.error(
                "refusing to upload a snapshot: the gist is public or its visibility is unknown"
            )
            return False
        data = path.read_bytes()
        encoded = encode_snapshot(data)
        if len(encoded) > MAX_GIST_BYTES:
            logger.warning(
                "database snapshot is %s bytes (limit %s); skipping the gist upload",
                len(encoded),
                MAX_GIST_BYTES,
            )
            return False
        payload = {
            "files": {self.filename: {"content": encoded}},
            "description": "MARWAN AI database snapshot",
        }
        try:
            response = await self._request(
                "patch", f"https://api.github.com/gists/{self.gist_id}", json=payload
            )
            if response.status_code >= 300:
                logger.warning("gist upload failed: %s %s", response.status_code, response.text[:200])
                return False
            return True
        except Exception as exc:  # network problems must never kill the bot
            logger.warning("gist upload error: %s", exc)
            return False

    async def download(self, target: Path) -> bool:
        if not self.enabled:
            return False
        try:
            response = await self._request("get", f"https://api.github.com/gists/{self.gist_id}")
            if response.status_code >= 300:
                logger.warning("gist download failed: %s", response.status_code)
                return False
            files = response.json().get("files", {})
            entry = files.get(self.filename)
            if not entry or entry.get("truncated"):
                return False
            content = entry.get("content") or ""
            target.write_bytes(decode_snapshot(content))
            return True
        except Exception as exc:
            logger.warning("gist download error: %s", exc)
            return False


async def create_secret_gist(token: str, description: str = "MARWAN AI database") -> str | None:
    """Create a *secret* gist and return its id. Only run this with the owner's go-ahead."""
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    payload = {
        "public": False,
        "description": description,
        "files": {"README.md": {"content": "MARWAN AI snapshots"}},
    }
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post("https://api.github.com/gists", headers=headers, json=payload)
        if response.status_code >= 300:
            logger.error("creating the gist failed: %s %s", response.status_code, response.text[:200])
            return None
        data = response.json()
        if data.get("public"):
            logger.error("GitHub created a public gist; refusing to use it")
            return None
        return str(data.get("id") or "") or None
    except Exception as exc:
        logger.error("creating the gist failed: %s", exc)
        return None


async def restore_on_boot(db_path: Path, store: GistStore | None) -> bool:
    """If there is no database yet and a snapshot exists, bring it back before opening."""
    if db_path.exists() and db_path.stat().st_size > 0:
        return False
    if store is None or not store.enabled:
        return False
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if not await store.download(db_path):
        return False
    if not Database.is_valid_backup(db_path):
        logger.error("the snapshot downloaded on boot is not a valid database")
        db_path.unlink(missing_ok=True)
        return False
    logger.info("restored the database from the snapshot store")
    return True


async def run_backup(db: Database, backup_dir: Path, store: GistStore | None = None) -> Path | None:
    """One backup round: local copy, prune, optional off-box upload."""
    try:
        path = db.backup_to(backup_dir)
    except Exception as exc:
        logger.warning("local backup failed: %s", exc)
        return None
    prune_backups(backup_dir)
    if store is not None and store.enabled:
        await store.upload(path)
    return path
