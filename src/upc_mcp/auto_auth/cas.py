"""Unified CAS session storage with fail-closed closed-source auth stubs."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
import time
from dataclasses import dataclass, field
from http.cookiejar import Cookie, CookieJar
from pathlib import Path
from typing import NoReturn
from urllib.parse import parse_qs, urlsplit

import httpx

from ..errors import CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE
from .credentials import Binding, Credential, _protect, _restrict, _unprotect
from .errors import AutoAuthError
from .locks import FileLock

MAX_CAS_COOKIES = 256
MAX_CHECKPOINT_BYTES = 64 * 1024
MAX_CHECKPOINT_META_BYTES = 8 * 1024


def _closed_source() -> NoReturn:
    raise AutoAuthError(CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE)


def _safe_domain(domain: object) -> bool:
    if not isinstance(domain, str):
        return False
    cleaned = domain.strip().lstrip(".").lower()
    if not cleaned or len(cleaned) > 253 or "." not in cleaned:
        return False
    return not any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in cleaned)


def _validate_cas_cookies(cookies: object) -> list[dict]:
    if not isinstance(cookies, list) or not 1 <= len(cookies) <= MAX_CAS_COOKIES:
        raise ValueError
    for item in cookies:
        if not isinstance(item, dict):
            raise ValueError
        for name, maximum in (("name", 128), ("value", 8192), ("path", 1024)):
            value = item.get(name)
            if not isinstance(value, str) or not 1 <= len(value) <= maximum:
                raise ValueError
            if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
                raise ValueError
        if not _safe_domain(item.get("domain")):
            raise ValueError
        if not item["path"].startswith("/"):
            raise ValueError
        if any(
            key in item and not isinstance(item[key], bool)
            for key in ("secure", "http_only", "host_only")
        ):
            raise ValueError
        expires = item.get("expires")
        if expires is not None and (type(expires) is not int or expires <= 0):
            raise ValueError
    return cookies


@dataclass
class CasForm:
    action: str
    fields: dict[str, str] = field(repr=False)
    captcha_required: bool
    error_text: str | None = field(repr=False)
    has_password: bool
    has_sms_or_qr: bool

    def public(self) -> dict:
        return {
            "action_host": urlsplit(self.action).hostname,
            "field_names": sorted(self.fields),
            "execution_len": len(self.fields.get("execution", "")),
            "captcha_required": self.captcha_required,
            "error_present": bool(self.error_text),
            "error_sha256_12": hashlib.sha256((self.error_text or "").encode()).hexdigest()[:12]
            if self.error_text
            else None,
            "has_password": self.has_password,
            "has_sms_or_qr": self.has_sms_or_qr,
        }


@dataclass
class CasTicket:
    system: str
    url: str = field(repr=False)
    ticket_len: int
    source: str = "sso"
    issued_at: float = field(default_factory=time.time)

    def public(self) -> dict:
        parts = urlsplit(self.url)
        return {
            "system": self.system,
            "host": parts.hostname,
            "path": parts.path,
            "ticket_present": "ticket" in parse_qs(parts.query),
            "ticket_len": self.ticket_len,
            "source": self.source,
        }


@dataclass
class CasRoundTrip:
    ticket: CasTicket
    cookies: list[dict] = field(repr=False)
    elapsed_ms: int


def parse_login_form(page: str, page_url: str) -> CasForm:
    _closed_source()


def classify_login_page(form: CasForm) -> str:
    _closed_source()


def cookies_from_client(client: httpx.Client) -> list[dict]:
    items = []
    for cookie in client.cookies.jar:
        items.append({
            "name": cookie.name,
            "value": cookie.value or "",
            "domain": cookie.domain,
            "path": cookie.path or "/",
            "secure": bool(cookie.secure),
            "expires": cookie.expires,
        })
    return items


def jar_from_cookies(
    cookies: list[dict], *, allowed_domains: set[str] | None = None
) -> httpx.Cookies:
    jar = CookieJar()
    for item in cookies:
        domain = str(item.get("domain", "")).lstrip(".").lower()
        if allowed_domains is not None and domain not in allowed_domains:
            continue
        jar.set_cookie(Cookie(
            version=0,
            name=item["name"],
            value=item["value"],
            port=None,
            port_specified=False,
            domain=item["domain"],
            domain_specified=True,
            domain_initial_dot=str(item["domain"]).startswith("."),
            path=item.get("path") or "/",
            path_specified=True,
            secure=bool(item.get("secure", False)),
            expires=item.get("expires"),
            discard=item.get("expires") is None,
            comment=None,
            comment_url=None,
            rest={"HttpOnly": None} if item.get("http_only") else {},
            rfc2109=False,
        ))
    wrapped = httpx.Cookies()
    wrapped.jar = jar
    return wrapped


def validate_cas_url(url: str, system: str) -> str:
    _closed_source()


def bounded_request(
    client: httpx.Client, method: str, url: str, **kwargs
) -> httpx.Response:
    _closed_source()


def prepare_library_entry(
    transport: httpx.BaseTransport | None = None,
) -> tuple[str, list[dict]]:
    _closed_source()


class CasAuth:
    """Fail-closed placeholder for closed-sourced CAS authentication."""

    def __init__(self, transport: httpx.BaseTransport | None = None, timeout: float = 10.0):
        self.transport = transport
        self.timeout = timeout

    @staticmethod
    def login_url(system: str) -> str:
        _closed_source()

    def get_ticket_at(
        self, cas_url: str, system: str, cas_cookies: list[dict]
    ) -> CasTicket | None:
        _closed_source()

    def probe(self, system: str, cas_cookies: list[dict]) -> CasTicket | None:
        _closed_source()

    def password_login_at(
        self, cas_url: str, system: str, credential: Credential
    ) -> CasRoundTrip:
        _closed_source()

    def password_login(self, system: str, credential: Credential) -> CasRoundTrip:
        _closed_source()


class CasSessionStore:
    """DPAPI CAS checkpoint bound to one credential generation/account."""

    def __init__(self, directory: Path):
        self.directory = directory
        self.path = directory / "cas-session.dpapi"
        self.meta_path = directory / "cas-session-meta.json"
        self.lock_path = directory / "cas-session.lock"

    def _read_meta(self) -> dict | None:
        if not self.meta_path.exists():
            return None
        try:
            if self.meta_path.stat().st_size > MAX_CHECKPOINT_META_BYTES:
                raise ValueError
            data = json.loads(self.meta_path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or data.get("version") != 1:
                raise ValueError
            generation = data.get("generation")
            account = data.get("account_hash")
            if isinstance(generation, bool) or not isinstance(generation, int) or generation < 0:
                raise ValueError
            if not isinstance(account, str) or len(account) != 64:
                raise ValueError
            return data
        except (OSError, ValueError, TypeError):
            raise AutoAuthError(
                "cas_checkpoint_corrupt",
                "本机 CAS 检查点元数据损坏；未尝试登录，请重新配置或采用。",
                action="credential_clear_cas",
            ) from None

    def load(self, binding: Binding) -> list[dict] | None:
        with FileLock(self.lock_path, timeout=5.0).held():
            meta = self._read_meta()
            has_file = self.path.is_file()
            if meta is None and not has_file:
                return None
            if meta is None or not has_file:
                raise AutoAuthError(
                    "cas_checkpoint_corrupt",
                    "本机 CAS 检查点不完整；未尝试登录。",
                    action="credential_clear_cas",
                )
            if (
                meta["generation"] != binding.generation
                or meta["account_hash"] != binding.account_hash
            ):
                return None
            try:
                if self.path.stat().st_size > MAX_CHECKPOINT_BYTES:
                    raise ValueError
                payload = json.loads(_unprotect(self.path.read_bytes()))
                if not isinstance(payload, dict) or payload.get("version") != 1:
                    raise ValueError
                if (
                    payload.get("credential_generation") != binding.generation
                    or payload.get("account_hash") != binding.account_hash
                ):
                    raise ValueError
                cookies = _validate_cas_cookies(payload.get("cookies"))
                return cookies
            except AutoAuthError:
                raise
            except (OSError, ValueError, TypeError):
                raise AutoAuthError(
                    "cas_checkpoint_corrupt",
                    "本机 CAS 检查点无法读取；未尝试登录。",
                    action="credential_clear_cas",
                ) from None

    def save(
        self, cookies: list[dict], binding: Binding, *, require_absent: bool = False
    ) -> None:
        if not binding.configured or not binding.account_hash:
            raise AutoAuthError("credential_missing", "没有可用于保存 CAS 检查点的账户绑定。")
        try:
            _validate_cas_cookies(cookies)
        except (ValueError, TypeError, AttributeError):
            raise AutoAuthError(
                "cas_checkpoint_corrupt", "CAS Cookie 数据格式无效；未保存。"
            ) from None
        payload = json.dumps({
            "version": 1, "cookies": cookies, "account_hash": binding.account_hash,
            "credential_generation": binding.generation,
        }, ensure_ascii=False).encode("utf-8")
        if len(payload) > MAX_CHECKPOINT_BYTES:
            raise AutoAuthError("cas_checkpoint_corrupt", "CAS 检查点超过本地大小限制。")
        encrypted = _protect(payload)
        if len(encrypted) > MAX_CHECKPOINT_BYTES:
            raise AutoAuthError("cas_checkpoint_corrupt", "CAS 检查点超过本地大小限制。")
        with FileLock(self.lock_path, timeout=5.0).held():
            if require_absent and (self.path.exists() or self.meta_path.exists()):
                raise AutoAuthError("already_configured", "已有 CAS 检查点；未覆盖。")
            _restrict(self.directory, directory=True)
            fd, name = tempfile.mkstemp(prefix=".cas-session-", dir=self.directory)
            try:
                with os.fdopen(fd, "wb") as output:
                    output.write(encrypted)
                    output.flush()
                    os.fsync(output.fileno())
                os.replace(name, self.path)
            finally:
                Path(name).unlink(missing_ok=True)
            _restrict(self.path)
            meta = {
                "version": 1,
                "generation": binding.generation,
                "account_hash": binding.account_hash,
                "saved_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            }
            fd, name = tempfile.mkstemp(prefix=".cas-session-meta-", dir=self.directory)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as output:
                    json.dump(meta, output)
                    output.flush()
                    os.fsync(output.fileno())
                os.replace(name, self.meta_path)
            finally:
                Path(name).unlink(missing_ok=True)
            _restrict(self.meta_path)

    def clear(self) -> None:
        with FileLock(self.lock_path, timeout=5.0).held():
            self.path.unlink(missing_ok=True)
            self.meta_path.unlink(missing_ok=True)

    def adopt_from(self, source: Path, binding: Binding) -> None:
        if self.path.exists() or self.meta_path.exists():
            raise AutoAuthError(
                "already_configured",
                "生产状态目录已有 CAS 检查点；未覆盖，请先显式清除。",
                action="credential_clear_cas",
            )
        source = source.resolve()
        try:
            valid = (
                source.is_file()
                and source.suffix.lower() == ".dpapi"
                and source.stat().st_size <= MAX_CHECKPOINT_BYTES
            )
        except OSError:
            valid = False
        if not valid:
            raise AutoAuthError("invalid_input", "请选择本机 DPAPI 研究 CAS 检查点。")
        try:
            payload = json.loads(_unprotect(source.read_bytes()))
            if not isinstance(payload, dict) or payload.get("version") not in (None, 1):
                raise ValueError
            cookies = payload.get("cookies")
            if not isinstance(cookies, list) or not cookies:
                raise ValueError
        except AutoAuthError:
            raise
        except (OSError, ValueError, TypeError):
            raise AutoAuthError("invalid_input", "研究 CAS 检查点格式无效。") from None
        source_account = payload.get("account_hash")
        if source_account != binding.account_hash:
            raise AutoAuthError(
                "candidate_mismatch",
                "研究 CAS 检查点属于另一账户；未采用。",
            )
        self.save(cookies, binding, require_absent=True)
