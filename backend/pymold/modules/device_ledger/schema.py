from typing import Optional

from pymold.core.schema import BaseSchema, BaseTreeSchema


class DeviceCategorySchema(BaseTreeSchema):
    """设备分类树表 DTO."""

    code: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None


class DeviceAssetSchema(BaseSchema):
    """设备台账表 DTO."""

    category_id: Optional[int] = None
    code: Optional[str] = None
    name: Optional[str] = None
    model_no: Optional[str] = None
    workshop: Optional[str] = 'WORKSHOP_A'
    run_status: Optional[str] = 'RUNNING'
    owner_name: Optional[str] = None
    category_name: Optional[str] = None
