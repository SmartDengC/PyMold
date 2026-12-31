from pymold.core.controller import BaseController
from pymold.modules.process_route.service import ProcessRouteService, ProcessStepService

class ProcessRouteController(BaseController[ProcessRouteService]):
    prefix = "/ProcessRoute"
    service_class = ProcessRouteService
    tags = ["工艺路线管理"]


class ProcessStepController(BaseController[ProcessStepService]):
    prefix = "/ProcessStep"
    service_class = ProcessStepService
    tags = ["工艺路线管理"]


processroute_controller = ProcessRouteController()
processstep_controller = ProcessStepController()

routers = [
    processroute_controller.router,
    processstep_controller.router,
]
