from contextvars import ContextVar, Token
from dataclasses import dataclass


@dataclass(frozen=True)
class CommData:
    """Per-request user audit context carried via header or body."""

    user_code: str = "admin"
    user_name: str = "管理员"
    tenant_id: str | None = None

    @property
    def audit_user(self) -> str:
        if self.user_code and self.user_name:
            return f"{self.user_code}|{self.user_name}"
        return self.user_code or self.user_name or "admin|管理员"


DEFAULT_COMM_DATA = CommData()

_comm_data_var: ContextVar[CommData] = ContextVar("pymold_comm_data", default=DEFAULT_COMM_DATA)


def get_comm_data() -> CommData:
    return _comm_data_var.get()


def set_comm_data(data: CommData) -> Token[CommData]:
    return _comm_data_var.set(data)


def reset_comm_data(token: Token[CommData]) -> None:
    _comm_data_var.reset(token)


def parse_comm_data(raw: dict | str | None) -> CommData:
    if raw is None:
        return DEFAULT_COMM_DATA
    if isinstance(raw, str):
        text = raw.strip()
        if not text:
            return DEFAULT_COMM_DATA
        if "|" in text:
            code, name = text.split("|", 1)
            return CommData(user_code=code.strip() or "admin", user_name=name.strip() or "管理员")
        return CommData(user_code=text, user_name=text)
    if isinstance(raw, dict):
        user_code = str(raw.get("userCode") or raw.get("user_code") or "admin")
        user_name = str(raw.get("userName") or raw.get("user_name") or "管理员")
        tenant_id = raw.get("tenantId") or raw.get("tenant_id")
        return CommData(
            user_code=user_code,
            user_name=user_name,
            tenant_id=str(tenant_id) if tenant_id is not None else None,
        )
    return DEFAULT_COMM_DATA
