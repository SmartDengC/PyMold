from decimal import Decimal
from typing import Optional

from pymold.core.schema import BaseSchema


class MaterialDictSchema(BaseSchema):
    """物料标准字典表 DTO."""

    code: Optional[str] = None
    name: Optional[str] = None
    category: Optional[str] = 'RAW'
    unit: Optional[str] = 'kg'
    spec: Optional[str] = None
    unit_price: Optional[Decimal] = Decimal("0")
    status: Optional[str] = 'ACTIVE'
