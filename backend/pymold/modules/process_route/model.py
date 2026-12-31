from decimal import Decimal
from typing import Optional

from sqlalchemy import Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from pymold.core.model import BasePO, PrimaryKeyType


class ProcessRoute(BasePO):
    """工艺路线主表"""

    __tablename__ = "t_process_route"
    __table_args__ = {"comment": "工艺路线主表"}

    code: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
        comment="业务唯一编码",
    )
    name: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        comment="名称",
    )
    product_code: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
        comment="适用产品编码",
    )
    version: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default='V1.0',
        comment="版本号",
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default='ACTIVE',
        index=True,
        comment="业务状态",
    )
    owner_name: Mapped[Optional[str]] = mapped_column(
        String(64),
        nullable=True,
        comment="负责人姓名",
    )


class ProcessStep(BasePO):
    """工艺路线工序子表"""

    __tablename__ = "t_process_step"
    __table_args__ = {"comment": "工艺路线工序子表"}

    route_id: Mapped[int] = mapped_column(
        PrimaryKeyType,
        nullable=False,
        index=True,
        comment="所属工艺路线ID",
    )
    step_no: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=10,
        comment="工序顺序号",
    )
    step_name: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        comment="工序名称",
    )
    work_center: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default='CNC_CENTER',
        comment="工作中心",
    )
    std_minutes: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 2),
        nullable=True,
        default=Decimal("15"),
        comment="标准工时(分钟)",
    )
    qc_required: Mapped[Optional[str]] = mapped_column(
        String(16),
        nullable=True,
        default='YES',
        comment="是否需要首件检验",
    )
