from pymold.core.controller import BaseController
from pymold.modules.material_dict.service import MaterialDictService

class MaterialDictController(BaseController[MaterialDictService]):
    prefix = "/MaterialDict"
    service_class = MaterialDictService
    tags = ["物料标准字典"]


materialdict_controller = MaterialDictController()

routers = [
    materialdict_controller.router,
]
router = routers[0]
