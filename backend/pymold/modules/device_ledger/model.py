from typing import Optional

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from pymold.core.model import BasePO, BaseTreePO, PrimaryKeyType


class DeviceCategory(BaseTreePO):
    """设备分类树表"""

    __tablename__ = "t_device_category"
    __table_args__ = {"comment": "设备分类树表"}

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
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="详细说明",
    )


class DeviceAsset(BasePO):
    """设备台账表"""

    __tablename__ = "t_device_asset"
    __table_args__ = {"comment": "设备台账表"}

    category_id: Mapped[int] = mapped_column(
        PrimaryKeyType,
        nullable=False,
        index=True,
        comment="所属设备分类ID",
    )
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
    model_no: Mapped[Optional[str]] = mapped_column(
        String(64),
        nullable=True,
        comment="设备型号",
    )
    workshop: Mapped[Optional[str]] = mapped_column(
        String(64),
        nullable=True,
        default='WORKSHOP_A',
        comment="所在车间",
    )
    run_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default='RUNNING',
        index=True,
        comment="运行状态",
    )
    owner_name: Mapped[Optional[str]] = mapped_column(
        String(64),
        nullable=True,
        comment="负责人姓名",
    )
