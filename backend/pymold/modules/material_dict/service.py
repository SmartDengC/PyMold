from pymold.core.service import BaseService
from pymold.modules.material_dict.model import MaterialDict
from pymold.modules.material_dict.schema import MaterialDictSchema

class MaterialDictService(BaseService[MaterialDict, MaterialDictSchema]):
    """物料标准字典表 业务服务."""

    model = MaterialDict
    schema = MaterialDictSchema
