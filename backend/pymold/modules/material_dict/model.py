from decimal import Decimal
from typing import Optional

from sqlalchemy import Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from pymold.core.model import BasePO


class MaterialDict(BasePO):
    """物料标准字典表"""

    __tablename__ = "t_material_dict"
    __table_args__ = {"comment": "物料标准字典表"}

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
    category: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default='RAW',
        index=True,
        comment="物料分类",
    )
    unit: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default='kg',
        comment="计量单位",
    )
    spec: Mapped[Optional[str]] = mapped_column(
        String(128),
        nullable=True,
        comment="规格型号",
    )
    unit_price: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        default=Decimal("0"),
        comment="参考单价",
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default='ACTIVE',
        index=True,
        comment="业务状态",
    )
