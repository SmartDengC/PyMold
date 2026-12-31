from pymold.core.controller import BaseController, BaseTreeController
from pymold.modules.device_ledger.service import DeviceCategoryService, DeviceAssetService

class DeviceCategoryController(BaseTreeController[DeviceCategoryService]):
    prefix = "/DeviceCategory"
    service_class = DeviceCategoryService
    tags = ["设备台账管理"]


class DeviceAssetController(BaseController[DeviceAssetService]):
    prefix = "/DeviceAsset"
    service_class = DeviceAssetService
    tags = ["设备台账管理"]


devicecategory_controller = DeviceCategoryController()
deviceasset_controller = DeviceAssetController()

routers = [
    devicecategory_controller.router,
    deviceasset_controller.router,
]
