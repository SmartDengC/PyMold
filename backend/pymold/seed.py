from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from pymold.modules.device_ledger.service import DeviceAssetService, DeviceCategoryService
from pymold.modules.material_dict.service import MaterialDictService
from pymold.modules.process_route.service import ProcessRouteService, ProcessStepService


async def seed_demo_data(session: AsyncSession) -> None:
    """Idempotently populate demo data when tables are empty."""
    # 1. Single-table demo: MaterialDict
    mat_svc = MaterialDictService(session)
    if await mat_svc.count_by_obj({}) == 0:
        materials = [
            {
                "code": "MAT-AL-6061",
                "name": "6061-T6 航空铝合金棒材",
                "category": "RAW",
                "spec": "Φ60mm × 3000mm",
                "unit": "kg",
                "unitPrice": Decimal("36.50"),
                "status": "ACTIVE",
                "sequence": 10,
                "remark": "主力壳体机加原材料",
            },
            {
                "code": "MAT-SS-304",
                "name": "304 不锈钢冷轧板",
                "category": "RAW",
                "spec": "2.0mm × 1220 × 2440",
                "unit": "张",
                "unitPrice": Decimal("420.00"),
                "status": "ACTIVE",
                "sequence": 20,
                "remark": "防护罩钣金用料",
            },
            {
                "code": "MAT-SEMI-HS01",
                "name": "精密伺服电机外壳半成品",
                "category": "SEMI",
                "spec": "HS-80B 粗加工件",
                "unit": "件",
                "unitPrice": Decimal("185.00"),
                "status": "ACTIVE",
                "sequence": 30,
                "remark": "待阳极氧化处理",
            },
            {
                "code": "MAT-FIN-SV80",
                "name": "SV-80 高响应伺服驱动总成",
                "category": "FINISHED",
                "spec": "750W / 220V / IP65",
                "unit": "台",
                "unitPrice": Decimal("1680.00"),
                "status": "ACTIVE",
                "sequence": 40,
                "remark": "标准出货成品",
            },
            {
                "code": "MAT-AUX-OIL05",
                "name": "全合成微乳切削液",
                "category": "AUX",
                "spec": "20L/桶",
                "unit": "桶",
                "unitPrice": Decimal("310.00"),
                "status": "DRAFT",
                "sequence": 50,
                "remark": "CNC 中心辅料耗材",
            },
        ]
        await mat_svc.save_batch_data(materials)

    # 2. Left-tree / Right-table demo: DeviceCategory + DeviceAsset
    cat_svc = DeviceCategoryService(session)
    asset_svc = DeviceAssetService(session)
    if await cat_svc.count_by_obj({}) == 0:
        root_machining = await cat_svc.save_data(
            {"code": "CAT-MACH", "name": "金属切削设备", "parentId": 0, "description": "各类 CNC 与精密机床"}
        )
        root_inspect = await cat_svc.save_data(
            {"code": "CAT-INSP", "name": "精密检测设备", "parentId": 0, "description": "几何量与性能检测仪器"}
        )
        cat_cnc = await cat_svc.save_data(
            {
                "code": "CAT-CNC5",
                "name": "五轴加工中心",
                "parentId": root_machining.id,
                "description": "高精度复杂曲面加工",
            }
        )
        cat_lathe = await cat_svc.save_data(
            {
                "code": "CAT-LATHE",
                "name": "数控车铣复合",
                "parentId": root_machining.id,
                "description": "轴类与盘类零件一次装夹成型",
            }
        )
        cat_cmm = await cat_svc.save_data(
            {
                "code": "CAT-CMM",
                "name": "三坐标测量机",
                "parentId": root_inspect.id,
                "description": "微米级形位公差检测",
            }
        )

        if await asset_svc.count_by_obj({}) == 0:
            await asset_svc.save_batch_data(
                [
                    {
                        "categoryId": cat_cnc.id,
                        "code": "DEV-CNC-001",
                        "name": "德马吉五轴加工中心 #1",
                        "modelNo": "DMG DMU-50 3rd Gen",
                        "workshop": "WORKSHOP_A",
                        "runStatus": "RUNNING",
                        "ownerName": "林致远",
                        "sequence": 10,
                        "remark": "主轴转速 20000rpm",
                    },
                    {
                        "categoryId": cat_cnc.id,
                        "code": "DEV-CNC-002",
                        "name": "马扎克立式五轴中心 #2",
                        "modelNo": "Mazak VARIAXIS i-600",
                        "workshop": "WORKSHOP_A",
                        "runStatus": "IDLE",
                        "ownerName": "林致远",
                        "sequence": 20,
                        "remark": "待换刀调试",
                    },
                    {
                        "categoryId": cat_lathe.id,
                        "code": "DEV-LTH-001",
                        "name": "津上精密车铣复合机",
                        "modelNo": "TSUGAMI B0326-III",
                        "workshop": "WORKSHOP_B",
                        "runStatus": "RUNNING",
                        "ownerName": "周明轩",
                        "sequence": 30,
                        "remark": "连续班次运行",
                    },
                    {
                        "categoryId": cat_cmm.id,
                        "code": "DEV-CMM-001",
                        "name": "蔡司高精度三坐标仪",
                        "modelNo": "ZEISS CONTURA 9/12/8",
                        "workshop": "LAB_C",
                        "runStatus": "MAINTENANCE",
                        "ownerName": "陈思琪",
                        "sequence": 40,
                        "remark": "年度探针校准中",
                    },
                ]
            )

    # 3. Top-Bottom master-detail demo: ProcessRoute + ProcessStep
    route_svc = ProcessRouteService(session)
    step_svc = ProcessStepService(session)
    if await route_svc.count_by_obj({}) == 0:
        r1 = await route_svc.save_data(
            {
                "code": "RT-SV80-HS",
                "name": "伺服电机壳体精密加工路线",
                "productCode": "MAT-SEMI-HS01",
                "version": "V2.1",
                "status": "ACTIVE",
                "ownerName": "张工",
                "sequence": 10,
                "remark": "量产标准工艺路线",
            }
        )
        r2 = await route_svc.save_data(
            {
                "code": "RT-SV80-ASM",
                "name": "伺服驱动总成装配与老化路线",
                "productCode": "MAT-FIN-SV80",
                "version": "V1.4",
                "status": "ACTIVE",
                "ownerName": "王工",
                "sequence": 20,
                "remark": "含高低温老化测试",
            }
        )

        await step_svc.save_batch_data(
            [
                {
                    "routeId": r1.id,
                    "stepNo": 10,
                    "stepName": "基准面粗铣与开粗",
                    "workCenter": "CNC_CENTER",
                    "stdMinutes": Decimal("18.50"),
                    "qcRequired": "YES",
                    "sequence": 10,
                    "remark": "留精加工余量 0.3mm",
                },
                {
                    "routeId": r1.id,
                    "stepNo": 20,
                    "stepName": "去应力时效热处理",
                    "workCenter": "HEAT_TREAT",
                    "stdMinutes": Decimal("45.00"),
                    "qcRequired": "NO",
                    "sequence": 20,
                    "remark": "180°C 保温 45 分钟",
                },
                {
                    "routeId": r1.id,
                    "stepNo": 30,
                    "stepName": "轴承孔精镗与端面精铣",
                    "workCenter": "CNC_CENTER",
                    "stdMinutes": Decimal("24.00"),
                    "qcRequired": "YES",
                    "sequence": 30,
                    "remark": "同轴度 ≤ 0.008mm",
                },
                {
                    "routeId": r1.id,
                    "stepNo": 40,
                    "stepName": "三坐标全尺寸终检",
                    "workCenter": "QC_STATION",
                    "stdMinutes": Decimal("12.00"),
                    "qcRequired": "YES",
                    "sequence": 40,
                    "remark": "出具数字化质检报告",
                },
                {
                    "routeId": r2.id,
                    "stepNo": 10,
                    "stepName": "定转子压装与绕组绝缘测试",
                    "workCenter": "SURFACE_LINE",
                    "stdMinutes": Decimal("20.00"),
                    "qcRequired": "YES",
                    "sequence": 10,
                    "remark": "耐压 1500V 无击穿",
                },
                {
                    "routeId": r2.id,
                    "stepNo": 20,
                    "stepName": "满载动平衡与出厂终检",
                    "workCenter": "QC_STATION",
                    "stdMinutes": Decimal("30.00"),
                    "qcRequired": "YES",
                    "sequence": 20,
                    "remark": "连续满载跑合 30 分钟",
                },
            ]
        )
