import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_tree_operations_and_decorate_hook(client: AsyncClient) -> None:
    # 1. /testTree
    r_test = await client.post("/DeviceCategory/testTree")
    assert r_test.json()["code"] == "OK"
    assert r_test.json()["data"]["tree"] is True

    # 2. Build tree: 2 roots + 2 children + 1 grandchild
    root1 = (
        await client.post(
            "/DeviceCategory/saveData",
            json={"obj": {"code": "CAT-A", "name": "金属切削设备", "parentId": 0}},
        )
    ).json()["data"]
    root2 = (
        await client.post(
            "/DeviceCategory/saveData",
            json={"obj": {"code": "CAT-B", "name": "精密检测设备", "parentId": 0}},
        )
    ).json()["data"]
    assert root1["treeCode"] == "001"
    assert root2["treeCode"] == "002"

    child1 = (
        await client.post(
            "/DeviceCategory/saveData",
            json={"obj": {"code": "CAT-A1", "name": "五轴加工中心", "parentId": root1["id"]}},
        )
    ).json()["data"]
    child2 = (
        await client.post(
            "/DeviceCategory/saveData",
            json={"obj": {"code": "CAT-A2", "name": "数控车铣复合", "parentId": root1["id"]}},
        )
    ).json()["data"]
    grandchild = (
        await client.post(
            "/DeviceCategory/saveData",
            json={"obj": {"code": "CAT-A1-1", "name": "高速卧式五轴", "parentId": child1["id"]}},
        )
    ).json()["data"]
    assert child1["treeCode"] == "001001"
    assert child2["treeCode"] == "001002"
    assert grandchild["treeCode"] == "001001001"

    # 3. /getRoots, /getRoot, /getChildren, /getTrees (full & level=1), /getTree, /getTreeById, /getAbsolutePath
    roots = (await client.post("/DeviceCategory/getRoots", json={})).json()["data"]
    assert [r["code"] for r in roots] == ["CAT-A", "CAT-B"]
    assert (await client.post("/DeviceCategory/getRoot", json={})).json()["data"]["id"] == root1["id"]

    children = (await client.post("/DeviceCategory/getChildren", json={"parentId": root1["id"]})).json()["data"]
    assert [c["code"] for c in children] == ["CAT-A1", "CAT-A2"]

    full_trees = (await client.post("/DeviceCategory/getTrees", json={})).json()["data"]
    assert len(full_trees) == 2
    assert len(full_trees[0]["children"]) == 2
    assert full_trees[0]["children"][0]["children"][0]["code"] == "CAT-A1-1"

    level1_trees = (await client.post("/DeviceCategory/getTrees", json={"level": 1})).json()["data"]
    assert level1_trees[0]["children"] == []

    first_tree = (await client.post("/DeviceCategory/getTree", json={})).json()["data"]
    assert first_tree["id"] == root1["id"]

    sub_tree = (await client.post("/DeviceCategory/getTreeById", json={"id": child1["id"]})).json()["data"]
    assert sub_tree["code"] == "CAT-A1"
    assert len(sub_tree["children"]) == 1

    abs_path = (await client.post("/DeviceCategory/getAbsolutePath", json={"id": grandchild["id"]})).json()["data"]
    assert [n["code"] for n in abs_path] == ["CAT-A", "CAT-A1", "CAT-A1-1"]

    # 4. /moveUp & /moveDown sibling reordering
    assert (await client.post("/DeviceCategory/moveUp", json={"id": child2["id"]})).json()["data"] is True
    children_after_up = (await client.post("/DeviceCategory/getChildren", json={"parentId": root1["id"]})).json()["data"]
    assert [c["code"] for c in children_after_up] == ["CAT-A2", "CAT-A1"]

    assert (await client.post("/DeviceCategory/moveDown", json={"id": child2["id"]})).json()["data"] is True
    children_after_down = (await client.post("/DeviceCategory/getChildren", json={"parentId": root1["id"]})).json()["data"]
    assert [c["code"] for c in children_after_down] == ["CAT-A1", "CAT-A2"]

    # Prevent moving node under its own descendant
    r_bad_move = await client.post(
        "/DeviceCategory/saveData",
        json={"obj": {"id": root1["id"], "parentId": grandchild["id"]}},
    )
    assert r_bad_move.json()["code"] == "INVALID_TREE_MOVE"

    # 5. Test DeviceAssetService.decorate() hook fills categoryName automatically
    asset = (
        await client.post(
            "/DeviceAsset/saveData",
            json={
                "obj": {
                    "categoryId": child1["id"],
                    "code": "DEV-001",
                    "name": "德马吉五轴中心",
                    "modelNo": "DMU-50",
                    "workshop": "WORKSHOP_A",
                    "runStatus": "RUNNING",
                }
            },
        )
    ).json()["data"]
    assert asset["categoryName"] == "五轴加工中心"

    queried = (await client.post("/DeviceAsset/customQuery", json={"queryBody": {}})).json()["data"]
    assert queried["records"][0]["categoryName"] == "五轴加工中心"

    # 6. /deleteTree cascades soft-deletion to all descendants
    deleted_count = (await client.post("/DeviceCategory/deleteTree", json={"id": root1["id"]})).json()["data"]
    assert deleted_count == 4  # root1 + child1 + child2 + grandchild
    assert (await client.post("/DeviceCategory/getById", json={"id": grandchild["id"]})).json()["data"] is None
    remaining_roots = (await client.post("/DeviceCategory/getRoots", json={})).json()["data"]
    assert [r["code"] for r in remaining_roots] == ["CAT-B"]

    # /deleteTrees
    assert (await client.post("/DeviceCategory/deleteTrees", json={"ids": [root2["id"]]})).json()["data"] == 1
    assert (await client.post("/DeviceCategory/getTrees", json={})).json()["data"] == []


@pytest.mark.asyncio
async def test_master_detail_delete_sync_hook(client: AsyncClient) -> None:
    # Create master ProcessRoute
    route = (
        await client.post(
            "/ProcessRoute/saveData",
            json={
                "obj": {
                    "code": "RT-TEST-01",
                    "name": "主轴加工路线",
                    "productCode": "PRD-01",
                    "version": "V1.0",
                    "status": "ACTIVE",
                }
            },
        )
    ).json()["data"]

    # Create 2 child ProcessSteps
    steps = (
        await client.post(
            "/ProcessStep/saveBatchData",
            json={
                "objs": [
                    {"routeId": route["id"], "stepNo": 10, "stepName": "粗车", "workCenter": "CNC_CENTER", "stdMinutes": 15},
                    {"routeId": route["id"], "stepNo": 20, "stepName": "精磨", "workCenter": "QC_STATION", "stdMinutes": 25},
                ]
            },
        )
    ).json()["data"]
    assert len(steps) == 2

    # Verify child count before master delete
    before_count = (
        await client.post("/ProcessStep/countByField", json={"field": "routeId", "value": route["id"]})
    ).json()["data"]
    assert before_count == 2

    # Deleting master ProcessRoute triggers delete_sync() in the same transaction
    del_res = await client.post("/ProcessRoute/delete", json={"id": route["id"]})
    assert del_res.json()["code"] == "OK"
    assert del_res.json()["data"] == 1

    # All child steps must now be soft-deleted automatically
    after_count = (
        await client.post("/ProcessStep/countByField", json={"field": "routeId", "value": route["id"]})
    ).json()["data"]
    assert after_count == 0
