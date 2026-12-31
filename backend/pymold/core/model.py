from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, DateTime, Integer, SmallInteger, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def now_local() -> datetime:
    """Naive local datetime without microseconds for clean DB & JSON formatting."""
    return datetime.now().replace(microsecond=0)


# BigInteger on PostgreSQL, INTEGER on SQLite so AUTOINCREMENT works seamlessly in both.
PrimaryKeyType = BigInteger().with_variant(Integer, "sqlite")


STANDARD_BASE_COLUMNS = frozenset(
    {
        "id",
        "enable",
        "sequence",
        "remark",
        "create_time",
        "update_time",
        "create_user",
        "update_user",
        "deleted",
    }
)

STANDARD_TREE_COLUMNS = STANDARD_BASE_COLUMNS | frozenset({"parent_id", "tree_code"})


class Base(DeclarativeBase):
    """SQLAlchemy DeclarativeBase for all PyMold ORM models."""


class BasePO(Base):
    """Standard table base persistent object with audit & logical-delete columns."""

    __abstract__ = True

    id: Mapped[int] = mapped_column(
        PrimaryKeyType,
        primary_key=True,
        autoincrement=True,
        comment="主键ID",
    )
    enable: Mapped[int] = mapped_column(
        SmallInteger,
        default=1,
        server_default="1",
        nullable=False,
        comment="启用状态(1启用/0停用)",
    )
    sequence: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
        comment="排序号",
    )
    remark: Mapped[Optional[str]] = mapped_column(
        String(500),
        default="",
        nullable=True,
        comment="备注",
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime,
        default=now_local,
        nullable=False,
        comment="创建时间",
    )
    update_time: Mapped[datetime] = mapped_column(
        DateTime,
        default=now_local,
        onupdate=now_local,
        nullable=False,
        comment="更新时间",
    )
    create_user: Mapped[str] = mapped_column(
        String(100),
        default="admin|管理员",
        nullable=False,
        comment="创建人",
    )
    update_user: Mapped[str] = mapped_column(
        String(100),
        default="admin|管理员",
        nullable=False,
        comment="更新人",
    )
    deleted: Mapped[int] = mapped_column(
        SmallInteger,
        default=0,
        server_default="0",
        nullable=False,
        index=True,
        comment="逻辑删除(0正常/1已删)",
    )


class BaseTreePO(BasePO):
    """Standard tree table base persistent object with parent_id and 3-digit tree_code."""

    __abstract__ = True

    parent_id: Mapped[int] = mapped_column(
        PrimaryKeyType,
        default=0,
        server_default="0",
        nullable=False,
        index=True,
        comment="父节点ID(根节点为0)",
    )
    tree_code: Mapped[str] = mapped_column(
        String(255),
        default="",
        server_default="",
        nullable=False,
        index=True,
        comment="树路径编码(每级3位数字)",
    )
