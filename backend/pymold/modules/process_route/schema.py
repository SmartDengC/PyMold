from decimal import Decimal
from typing import Optional

from pymold.core.schema import BaseSchema


class ProcessRouteSchema(BaseSchema):
    """工艺路线主表 DTO."""

    code: Optional[str] = None
    name: Optional[str] = None
    product_code: Optional[str] = None
    version: Optional[str] = 'V1.0'
    status: Optional[str] = 'ACTIVE'
    owner_name: Optional[str] = None


class ProcessStepSchema(BaseSchema):
    """工艺路线工序子表 DTO."""

    route_id: Optional[int] = None
    step_no: Optional[int] = 10
    step_name: Optional[str] = None
    work_center: Optional[str] = 'CNC_CENTER'
    std_minutes: Optional[Decimal] = Decimal("15")
    qc_required: Optional[str] = 'YES'
