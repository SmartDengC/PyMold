from pymold.core.service import BaseService
from pymold.modules.process_route.model import ProcessRoute, ProcessStep
from pymold.modules.process_route.schema import ProcessRouteSchema, ProcessStepSchema

class ProcessRouteService(BaseService[ProcessRoute, ProcessRouteSchema]):
    """工艺路线主表 业务服务."""

    model = ProcessRoute
    schema = ProcessRouteSchema

    async def delete_sync(self, objs: list[ProcessRoute]) -> None:
        """删除主表记录前，同一事务内级联逻辑删除关联子表记录。"""
        ids = [obj.id for obj in objs if obj.id is not None]
        if ids:
            await ProcessStepService(self.session).delete_batch_by_field("route_id", ids)


class ProcessStepService(BaseService[ProcessStep, ProcessStepSchema]):
    """工艺路线工序子表 业务服务."""

    model = ProcessStep
    schema = ProcessStepSchema
