"""Fail-closed service portal adapter stub for closed-sourced school interfaces."""

from __future__ import annotations

from datetime import datetime
from typing import Any, NoReturn

import httpx

from .errors import CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE

DEFAULT_TIMEOUT = httpx.Timeout(connect=5.0, read=15.0, write=15.0, pool=5.0)
MAX_PAGE = 50
MAX_PAGE_SIZE = 50


class ServicePortalError(Exception):
    """Fixed, credential-free error safe for the CLI/MCP boundary."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        action: str | None = None,
        details: dict[str, Any] | None = None,
    ):
        self.code = code
        self.action = action
        self.details = details or {}
        super().__init__(message)

    def payload(self) -> dict:
        safe_messages = {
            CLOSED_SOURCE_CODE: CLOSED_SOURCE_MESSAGE,
            "auth_required": "e站通需要本人登录；请先完成统一认证。",
            "auth_expired": "e站通会话已失效；请重试自动认证。",
            "credential_changed": "统一凭据已更换或清除；本次结果未采用。",
            "identity_mismatch": "现有 e站通会话与统一凭据不一致；请先清除该会话。",
            "user_action_required": "e站通要求二次验证；请完成官方交互后重试。",
            "auth_in_progress": "另一次 e站通认证正在进行；本次未重复认证。",
            "access_denied": "e站通拒绝访问当前事项或账号。",
            "service_timeout": "e站通请求超时。",
            "service_network_error": "e站通网络请求失败。",
            "service_upstream_error": "e站通服务暂时不可用。",
            "schema_changed": "e站通响应结构不符合已验证契约。",
            "unexpected_redirect": "e站通返回了非预期跳转。",
            "invalid_input": "e站通请求参数无效。",
            "upstream_error": "e站通返回了未识别的业务状态。",
            "unsupported": "本机不支持 e站通会话存储。",
            "local_error": "本地 e站通服务异常。",
        }
        error: dict[str, Any] = {
            "message": safe_messages.get(
                self.code, "e站通请求失败；未输出上游原始内容。"
            )
        }
        if self.action:
            error["action"] = self.action
        for key in ("kind", "retry_after_seconds", "upstream_code"):
            if key in self.details:
                error[key] = self.details[key]
        return {
            "status": self.code,
            "source_system": "service_portal",
            "session_ref": "self",
            "error": error,
        }


def now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _closed_source() -> NoReturn:
    raise ServicePortalError(CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE)


def parse_envelope(raw: bytes) -> dict:
    _closed_source()


def parse_catalog(body: dict) -> dict:
    _closed_source()


def parse_search(body: dict, *, page: int, page_size: int) -> dict:
    _closed_source()


def parse_guide(body: dict, service_id: int, *, department: str | None) -> dict:
    _closed_source()


def parse_todo(body: dict, account_hash: str | None, *, page: int, page_size: int) -> dict:
    _closed_source()


def parse_applications(
    body: dict, account_hash: str | None, *, page: int, page_size: int
) -> dict:
    _closed_source()


class ServicePortalClient:
    """Fail-closed placeholder for closed-sourced service portal client."""

    def __init__(
        self,
        cookies: httpx.Cookies | None = None,
        *,
        transport: httpx.BaseTransport | None = None,
        timeout: httpx.Timeout | None = None,
    ):
        self.cookies = cookies
        self.transport = transport
        self.timeout = timeout or DEFAULT_TIMEOUT

    def close(self) -> None:
        return None

    def __enter__(self) -> ServicePortalClient:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def search(self, *, keyword: str | None, page: int, page_size: int) -> dict:
        _closed_source()

    def catalog(self) -> dict:
        _closed_source()

    def catalog_search(
        self, *, keyword: str | None, page: int, page_size: int
    ) -> tuple[dict, dict[int, str]]:
        _closed_source()

    def guide(self, service_id: int, *, department: str | None) -> dict:
        _closed_source()

    def todos(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        account_hash: str | None = None,
    ) -> dict:
        _closed_source()

    def applications(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        account_hash: str | None = None,
    ) -> dict:
        _closed_source()

    def verify(self) -> dict:
        _closed_source()
