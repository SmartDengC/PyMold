<script setup>
import { ref } from "vue";
import SinglePage from "@/templates/SinglePage.vue";
import { useValidateUnique } from "@/hooks/useRule";

const SERVICE = "MaterialDict";
const currentEditId = ref(null);

const searchItems = [
  {
    "key": "keyword",
    "type": "input",
    "placeholder": "搜索物料编码 / 物料名称 / 规格型号",
    "keywordFields": [
      "code",
      "name",
      "spec"
    ]
  },
  {
    "key": "category",
    "type": "select",
    "label": "物料分类",
    "placeholder": "请选择物料分类",
    "options": [
      {
        "label": "原材料",
        "value": "RAW"
      },
      {
        "label": "半成品",
        "value": "SEMI"
      },
      {
        "label": "成品",
        "value": "FINISHED"
      },
      {
        "label": "辅料耗材",
        "value": "AUX"
      }
    ]
  },
  {
    "key": "status",
    "type": "select",
    "label": "状态",
    "placeholder": "请选择状态",
    "options": [
      {
        "label": "启用",
        "value": "ACTIVE"
      },
      {
        "label": "草稿",
        "value": "DRAFT"
      },
      {
        "label": "停用",
        "value": "DISABLED"
      }
    ]
  }
];
const keywordFields = ["code", "name", "spec"];
const columns = [
  {
    "key": "code",
    "title": "物料编码",
    "minWidth": 115
  },
  {
    "key": "name",
    "title": "物料名称",
    "minWidth": 140
  },
  {
    "key": "category",
    "title": "物料分类",
    "minWidth": 115,
    "options": [
      {
        "label": "原材料",
        "value": "RAW"
      },
      {
        "label": "半成品",
        "value": "SEMI"
      },
      {
        "label": "成品",
        "value": "FINISHED"
      },
      {
        "label": "辅料耗材",
        "value": "AUX"
      }
    ]
  },
  {
    "key": "spec",
    "title": "规格型号",
    "minWidth": 140
  },
  {
    "key": "unit",
    "title": "计量单位",
    "minWidth": 115
  },
  {
    "key": "unitPrice",
    "title": "参考单价(元)",
    "minWidth": 115
  },
  {
    "key": "status",
    "title": "状态",
    "minWidth": 115,
    "options": [
      {
        "label": "启用",
        "value": "ACTIVE"
      },
      {
        "label": "草稿",
        "value": "DRAFT"
      },
      {
        "label": "停用",
        "value": "DISABLED"
      }
    ]
  },
  {
    "key": "createTime",
    "title": "创建时间",
    "width": 172
  }
];
const formItems = [
  {
    "key": "code",
    "label": "物料编码",
    "type": "input",
    "placeholder": "如 MAT-AL-001",
    "required": true,
    "unique": true
  },
  {
    "key": "name",
    "label": "物料名称",
    "type": "input",
    "placeholder": "请输入物料名称",
    "required": true,
    "unique": false
  },
  {
    "key": "category",
    "label": "物料分类",
    "type": "select",
    "placeholder": "请选择物料分类",
    "required": true,
    "unique": false,
    "options": [
      {
        "label": "原材料",
        "value": "RAW"
      },
      {
        "label": "半成品",
        "value": "SEMI"
      },
      {
        "label": "成品",
        "value": "FINISHED"
      },
      {
        "label": "辅料耗材",
        "value": "AUX"
      }
    ]
  },
  {
    "key": "spec",
    "label": "规格型号",
    "type": "input",
    "placeholder": "如 6061-T6 Φ20mm",
    "required": false,
    "unique": false
  },
  {
    "key": "unit",
    "label": "计量单位",
    "type": "input",
    "placeholder": "如 kg / pcs / m",
    "required": true,
    "unique": false
  },
  {
    "key": "unitPrice",
    "label": "参考单价(元)",
    "type": "inputNumber",
    "placeholder": "请输入参考单价(元)",
    "required": false,
    "unique": false,
    "attrs": {
      "min": 0,
      "precision": 2
    }
  },
  {
    "key": "status",
    "label": "状态",
    "type": "select",
    "placeholder": "请选择状态",
    "required": true,
    "unique": false,
    "options": [
      {
        "label": "启用",
        "value": "ACTIVE"
      },
      {
        "label": "草稿",
        "value": "DRAFT"
      },
      {
        "label": "停用",
        "value": "DISABLED"
      }
    ]
  },
  {
    "key": "sequence",
    "label": "排序号",
    "type": "inputNumber",
    "placeholder": "请输入排序号",
    "required": false,
    "unique": false
  },
  {
    "key": "remark",
    "label": "备注",
    "type": "textarea",
    "placeholder": "请输入备注",
    "required": false,
    "unique": false
  }
];
const defaultForm = {
  "code": "",
  "name": "",
  "category": "RAW",
  "spec": "",
  "unit": "kg",
  "unitPrice": 0,
  "status": "ACTIVE",
  "sequence": 0,
  "remark": ""
};

const formRules = {
  code: [
    {
      required: true,
      message: "请输入物料编码",
      trigger: "blur",
    },
    {
      validator: useValidateUnique("code", SERVICE, currentEditId, {}, true, "物料编码已存在"),
      trigger: "blur",
    },
  ],
  name: [
    {
      required: true,
      message: "请输入物料名称",
      trigger: "blur",
    },
  ],
  category: [
    {
      required: true,
      message: "请选择物料分类",
      trigger: "change",
    },
  ],
  unit: [
    {
      required: true,
      message: "请输入计量单位",
      trigger: "blur",
    },
  ],
  status: [
    {
      required: true,
      message: "请选择状态",
      trigger: "change",
    },
  ],
};

const handleOpenForm = (row) => {
  currentEditId.value = row?.id ?? null;
};
</script>

<template>
  <SinglePage
    title="物料标准字典"
    subtitle="物料标准字典表"
    :service="SERVICE"
    :search-items="searchItems"
    :keyword-fields="keywordFields"
    :columns="columns"
    :form-items="formItems"
    :default-form="defaultForm"
    :form-rules="formRules"
    @open-form="handleOpenForm"
  />
</template>
