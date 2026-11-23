"""Ephemeral SQLite sandboxes for sales demos."""

from __future__ import annotations

import shutil
import sqlite3
import threading
import uuid
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.db import close_old_connections, connections
from django.utils import timezone

_local = threading.local()


def get_sandbox_dir() -> Path:
    raw = getattr(settings, "DEMO_SANDBOX_DIR", None)
    if raw:
        path = Path(raw)
    else:
        db_name = settings.DATABASES["default"]["NAME"]
        path = Path(db_name).resolve().parent / "sandboxes"
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_main_db_path() -> Path:
    return Path(settings.DATABASES["default"]["NAME"]).resolve()


def active_sandbox_token() -> str | None:
    return getattr(_local, "sandbox_token", None)


def activate_sandbox_db(db_path: str | Path, *, token: str | None = None) -> None:
    """Point the default connection at a sandbox SQLite file for this thread."""
    path = str(Path(db_path).resolve())
    conn = connections["default"]
    current = str(Path(conn.settings_dict["NAME"]).resolve())
    if current == path and getattr(_local, "sandbox_path", None) == path:
        _local.sandbox_token = token
        return
    close_old_connections()
    conn.close()
    conn.settings_dict["NAME"] = path
    _local.sandbox_path = path
    _local.sandbox_token = token
    _local.original_db = getattr(_local, "original_db", None) or current


def restore_main_db() -> None:
    original = getattr(_local, "original_db", None)
    if not original:
        _local.sandbox_path = None
        _local.sandbox_token = None
        return
    conn = connections["default"]
    current = str(Path(conn.settings_dict["NAME"]).resolve())
    if current != original:
        close_old_connections()
        conn.close()
        conn.settings_dict["NAME"] = original
    _local.sandbox_path = None
    _local.sandbox_token = None
    _local.original_db = None


def wipe_expired_sandboxes() -> int:
    """Delete expired sandbox files and mark rows wiped. Returns count wiped."""
    from crm.models import SandboxSession

    now = timezone.now()
    qs = SandboxSession.objects.filter(wiped_at__isnull=True, expires_at__lte=now)
    count = 0
    for session in qs:
        try:
            Path(session.db_path).unlink(missing_ok=True)
        except OSError:
            pass
        session.wiped_at = now
        session.save(update_fields=["wiped_at"])
        count += 1
    return count


def active_sandbox_count() -> int:
    from crm.models import SandboxSession

    return SandboxSession.objects.filter(
        wiped_at__isnull=True, expires_at__gt=timezone.now()
    ).count()


def _read_owner_token(db_path: Path) -> str:
    """Read authtoken_token.key for the admin user inside a cloned DB."""
    con = sqlite3.connect(str(db_path))
    try:
        cur = con.cursor()
        cur.execute(
            """
            SELECT t.key FROM authtoken_token t
            INNER JOIN auth_user u ON u.id = t.user_id
            WHERE u.username = ?
            LIMIT 1
            """,
            ("admin",),
        )
        row = cur.fetchone()
        if row and row[0]:
            return row[0]
        cur.execute("SELECT key FROM authtoken_token LIMIT 1")
        row = cur.fetchone()
        return row[0] if row else ""
    finally:
        con.close()


def mint_sandbox(*, label: str = "", ttl_hours: int | None = None) -> dict:
    """
    Clone the showcase SQLite into sandbox_<token>.sqlite and register metadata.
    Must be called against the main (showcase) database connection.
    """
    from crm.models import SandboxSession

    wipe_expired_sandboxes()
    max_active = int(getattr(settings, "DEMO_SANDBOX_MAX", 20))
    if active_sandbox_count() >= max_active:
        raise RuntimeError(
            f"Достигнут лимит песочниц ({max_active}). Дождитесь истечения или очистите старые."
        )

    src = get_main_db_path()
    token = uuid.uuid4().hex
    dest = get_sandbox_dir() / f"sandbox_{token}.sqlite"

    if src.exists() and src.is_file():
        # Ensure source is not mid-write: quick checkpoint if possible.
        try:
            con = sqlite3.connect(str(src))
            con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            con.close()
        except sqlite3.Error:
            pass
        shutil.copy2(src, dest)
        for suffix in ("-wal", "-shm"):
            Path(str(dest) + suffix).unlink(missing_ok=True)
    else:
        # In-memory / non-file SQLite (tests): serialize via iterdump.
        close_old_connections()
        django_conn = connections["default"]
        django_conn.ensure_connection()
        source = django_conn.connection
        script = "\n".join(source.iterdump())
        dest_con = sqlite3.connect(str(dest))
        try:
            dest_con.executescript(script)
            dest_con.commit()
        finally:
            dest_con.close()

    auth_token = _read_owner_token(dest)
    hours = ttl_hours if ttl_hours is not None else int(
        getattr(settings, "DEMO_SANDBOX_TTL_HOURS", 48)
    )
    expires_at = timezone.now() + timedelta(hours=hours)
    session = SandboxSession.objects.create(
        token=token,
        db_path=str(dest),
        auth_token=auth_token,
        expires_at=expires_at,
        label=label or "",
    )
    return {
        "token": session.token,
        "auth_token": session.auth_token,
        "expires_at": session.expires_at.isoformat(),
        "url_path": f"/sandbox/{session.token}",
        "label": session.label,
        "ttl_hours": hours,
    }
