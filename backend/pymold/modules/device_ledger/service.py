from pymold.core.service import BaseService, BaseTreeService
from pymold.modules.device_ledger.model import DeviceCategory, DeviceAsset
from pymold.modules.device_ledger.schema import DeviceCategorySchema, DeviceAssetSchema

class DeviceCategoryService(BaseTreeService[DeviceCategory, DeviceCategorySchema]):
    """设备分类树表 业务服务."""

    model = DeviceCategory
    schema = DeviceCategorySchema


class DeviceAssetService(BaseService[DeviceAsset, DeviceAssetSchema]):
    """设备台账表 业务服务."""

    model = DeviceAsset
    schema = DeviceAssetSchema

    async def decorate(self, objs: list[DeviceAssetSchema]) -> list[DeviceAssetSchema]:
        """批量填充左侧分类/主对象展示名称，避免 N+1 查询。"""
        parent_ids = [getattr(obj, "category_id") for obj in objs if getattr(obj, "category_id", None) is not None]
        if not parent_ids:
            return objs
        parent_map = await DeviceCategoryService(self.session).get_identity_map_by_ids(parent_ids)
        for obj in objs:
            ref = parent_map.get(getattr(obj, "category_id"))
            if ref is not None:
                setattr(obj, "category_name", getattr(ref, "name", ""))
        return objs
