import json
from urllib.parse import quote

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_material_crud_audit_and_exist(client: AsyncClient) -> None:
    # 1. /test & /health
    r_health = await client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json()["code"] == "OK"

    r_test = await client.post("/MaterialDict/test")
    assert r_test.json()["code"] == "OK"
    assert r_test.json()["data"]["service"] == "MaterialDict"

    # 2. Create with CommData header (URL-encoded UTF-8 JSON)
    comm_header = quote(json.dumps({"userCode": "zhangsan", "userName": "张三"}))
    r_create = await client.post(
        "/MaterialDict/saveData",
        headers={"X-Comm-Data": comm_header},
        json={
            "obj": {
                "code": "MAT-001",
                "name": "铝合金棒",
                "category": "RAW",
                "unit": "kg",
                "spec": "6061-T6",
                "unitPrice": 35.5,
                "status": "ACTIVE",
                "sequence": 10,
                "remark": "测试备注",
            }
        },
    )
    body = r_create.json()
    assert body["code"] == "OK"
    created = body["data"]
    assert created["id"] >= 1
    assert created["code"] == "MAT-001"
    assert created["createUser"] == "zhangsan|张三"
    assert created["updateUser"] == "zhangsan|张三"
    assert len(created["createTime"]) == 19  # YYYY-MM-DD HH:mm:ss

    # 3. Update with body commData
    r_update = await client.post(
        "/MaterialDict/saveData",
        json={
            "commData": {"userCode": "lisi", "userName": "李四"},
            "obj": {"id": created["id"], "name": "高强铝合金棒", "unitPrice": 42.0},
        },
    )
    updated = r_update.json()["data"]
    assert updated["name"] == "高强铝合金棒"
    assert updated["createUser"] == "zhangsan|张三"
    assert updated["updateUser"] == "lisi|李四"

    # 4. /exist uniqueness check (create vs edit self vs conflict)
    r_exist_new = await client.post(
        "/MaterialDict/exist", json={"obj": {"id": None, "code": "MAT-001"}}
    )
    assert r_exist_new.json()["data"] is True

    r_exist_self = await client.post(
        "/MaterialDict/exist", json={"obj": {"id": created["id"], "code": "MAT-001"}}
    )
    assert r_exist_self.json()["data"] is False

    r_exist_other = await client.post(
        "/MaterialDict/exist", json={"obj": {"id": 99999, "code": "MAT-001"}}
    )
    assert r_exist_other.json()["data"] is True

    # 5. /upsertData (update existing + insert new)
    r_upsert_update = await client.post(
        "/MaterialDict/upsertData",
        json={
            "obj": {"code": "MAT-001", "name": "铝合金棒-Upsert", "category": "RAW", "unit": "kg", "status": "ACTIVE"},
            "uniqueField": "code",
        },
    )
    assert r_upsert_update.json()["data"]["id"] == created["id"]
    assert r_upsert_update.json()["data"]["name"] == "铝合金棒-Upsert"

    r_upsert_insert = await client.post(
        "/MaterialDict/upsertData",
        json={
            "obj": {"code": "MAT-002", "name": "不锈钢板", "category": "RAW", "unit": "张", "status": "DRAFT"},
            "uniqueField": "code",
            "uniqueFieldValue": "MAT-002",
        },
    )
    second = r_upsert_insert.json()["data"]
    assert second["id"] != created["id"]

    # 6. /getById, /getByIds, /getAll, /getByField, /getBatchByField, /getByObj, /count*
    assert (await client.post("/MaterialDict/getById", json={"id": created["id"]})).json()["data"]["code"] == "MAT-001"
    assert len((await client.post("/MaterialDict/getByIds", json={"ids": [created["id"], second["id"]]})).json()["data"]) == 2
    assert len((await client.post("/MaterialDict/getAll", json={})).json()["data"]) == 2
    assert len((await client.post("/MaterialDict/getByField", json={"field": "status", "value": "DRAFT"})).json()["data"]) == 1
    assert len((await client.post("/MaterialDict/getBatchByField", json={"field": "code", "values": ["MAT-001", "MAT-002"]})).json()["data"]) == 2
    assert len((await client.post("/MaterialDict/getByObj", json={"obj": {"category": "RAW", "status": "ACTIVE"}})).json()["data"]) == 1
    assert (await client.post("/MaterialDict/countByObj", json={"obj": {"category": "RAW"}})).json()["data"] == 2
    assert (await client.post("/MaterialDict/countByField", json={"field": "status", "value": "ACTIVE"})).json()["data"] == 1

    # 7. Select items endpoints
    sel_all = (await client.post("/MaterialDict/getSelectItems", json={"labelField": "name", "valueField": "code"})).json()["data"]
    assert {item["value"] for item in sel_all} == {"MAT-001", "MAT-002"}
    sel_field = (
        await client.post(
            "/MaterialDict/getSelectItemsByField",
            json={"field": "status", "value": "ACTIVE", "labelField": "name", "valueField": "id"},
        )
    ).json()["data"]
    assert len(sel_field) == 1
    sel_obj = (
        await client.post(
            "/MaterialDict/getSelectItemsByObj",
            json={"obj": {"status": "DRAFT"}, "labelField": "code", "valueField": "id"},
        )
    ).json()["data"]
    assert sel_obj[0]["label"] == "MAT-002"

    # 8. Soft delete variants
    assert (await client.post("/MaterialDict/delete", json={"id": second["id"]})).json()["data"] == 1
    assert (await client.post("/MaterialDict/getById", json={"id": second["id"]})).json()["data"] is None
    assert (await client.post("/MaterialDict/countByObj", json={"obj": {}})).json()["data"] == 1
    # Deleted record does not block /exist uniqueness check
    assert (await client.post("/MaterialDict/exist", json={"obj": {"id": None, "code": "MAT-002"}})).json()["data"] is False


@pytest.mark.asyncio
async def test_query_body_operators_pagination_and_security(client: AsyncClient) -> None:
    batch = [
        {"code": "M-100", "name": "Alpha 钢材", "category": "RAW", "unit": "kg", "spec": "S1", "unitPrice": 10, "status": "ACTIVE", "sequence": 1},
        {"code": "M-200", "name": "Beta 铜材", "category": "SEMI", "unit": "kg", "spec": "S2", "unitPrice": 50, "status": "ACTIVE", "sequence": 2},
        {"code": "M-300", "name": "Gamma 壳体", "category": "FINISHED", "unit": "pcs", "spec": None, "unitPrice": 120, "status": "DRAFT", "sequence": 3},
        {"code": "M-400", "name": "Delta 润滑油", "category": "AUX", "unit": "L", "spec": "S4", "unitPrice": 200, "status": "DISABLED", "sequence": 4},
    ]
    res = await client.post("/MaterialDict/saveBatchData", json={"objs": batch})
    assert res.json()["code"] == "OK"
    assert len(res.json()["data"]) == 4

    async def q(query_body: dict) -> dict:
        r = await client.post("/MaterialDict/customQuery", json={"queryBody": query_body})
        payload = r.json()
        assert payload["code"] == "OK", payload
        return payload["data"]

    # eq & ne
    assert (await q({"conditions": [{"field": "category", "type": "eq", "value": "RAW"}]}))["totalRecord"] == 1
    assert (await q({"conditions": [{"field": "status", "type": "ne", "value": "ACTIVE"}]}))["totalRecord"] == 2

    # gt, ge, lt, le, between
    assert (await q({"conditions": [{"field": "unitPrice", "type": "gt", "value": 50}]}))["totalRecord"] == 2
    assert (await q({"conditions": [{"field": "unitPrice", "type": "ge", "value": 50}]}))["totalRecord"] == 3
    assert (await q({"conditions": [{"field": "unitPrice", "type": "lt", "value": 120}]}))["totalRecord"] == 2
    assert (await q({"conditions": [{"field": "unitPrice", "type": "le", "value": 120}]}))["totalRecord"] == 3
    assert (await q({"conditions": [{"field": "unitPrice", "type": "between", "value": [20, 150]}]}))["totalRecord"] == 2

    # like, llike, rlike
    assert (await q({"conditions": [{"field": "name", "type": "like", "value": "材"}]}))["totalRecord"] == 2
    assert (await q({"conditions": [{"field": "code", "type": "llike", "value": "M-2"}]}))["totalRecord"] == 1
    assert (await q({"conditions": [{"field": "name", "type": "rlike", "value": "壳体"}]}))["totalRecord"] == 1

    # in, notIn, isNull, isNotNull
    assert (await q({"conditions": [{"field": "category", "type": "in", "value": ["RAW", "AUX"]}]}))["totalRecord"] == 2
    assert (await q({"conditions": [{"field": "category", "type": "notIn", "value": ["RAW", "AUX"]}]}))["totalRecord"] == 2
    assert (await q({"conditions": [{"field": "spec", "type": "isNull"}]}))["totalRecord"] == 1
    assert (await q({"conditions": [{"field": "spec", "type": "isNotNull"}]}))["totalRecord"] == 3

    # keyword OR search across keywordFields
    kw_res = await q({"keyword": "S2", "keywordFields": ["code", "name", "spec"]})
    assert kw_res["totalRecord"] == 1
    assert kw_res["records"][0]["code"] == "M-200"

    # orderBy + pageBy pagination
    page1 = await q(
        {
            "orderBy": [{"field": "unitPrice", "order": "desc"}],
            "pageBy": {"pageNum": 1, "pageSize": 2},
        }
    )
    assert page1["totalRecord"] == 4
    assert page1["totalPage"] == 2
    assert [r["code"] for r in page1["records"]] == ["M-400", "M-300"]

    page2 = await q(
        {
            "orderBy": ["-unitPrice"],
            "pageBy": {"pageNum": 2, "pageSize": 2},
        }
    )
    assert [r["code"] for r in page2["records"]] == ["M-200", "M-100"]

    # getSelectItemsByCustomQuery
    sel_cq = (
        await client.post(
            "/MaterialDict/getSelectItemsByCustomQuery",
            json={
                "labelField": "name",
                "valueField": "code",
                "queryBody": {"conditions": [{"field": "status", "type": "eq", "value": "ACTIVE"}]},
            },
        )
    ).json()["data"]
    assert len(sel_cq) == 2

    # SQL-injection / unknown field rejection
    r_bad = await client.post(
        "/MaterialDict/customQuery",
        json={"queryBody": {"conditions": [{"field": "1=1; DROP TABLE t_material_dict", "type": "eq", "value": "x"}]}},
    )
    assert r_bad.json()["code"] == "INVALID_FIELD"

    # Remaining delete variants: deleteByField, deleteBatchByField, deleteByQueryObj, deleteObjs
    assert (await client.post("/MaterialDict/deleteByField", json={"field": "code", "value": "M-400"})).json()["data"] == 1
    assert (await client.post("/MaterialDict/deleteBatchByField", json={"field": "code", "values": ["M-300"]})).json()["data"] == 1
    assert (await client.post("/MaterialDict/deleteByQueryObj", json={"obj": {"code": "M-200"}})).json()["data"] == 1
    remaining = (await client.post("/MaterialDict/getAll", json={})).json()["data"]
    assert len(remaining) == 1
    assert (await client.post("/MaterialDict/deleteObjs", json={"objs": remaining})).json()["data"] == 1
    assert (await client.post("/MaterialDict/countByObj", json={"obj": {}})).json()["data"] == 0
