<script setup>
import { ref } from "vue";
import LrPage from "@/templates/LrPage.vue";
import { useValidateUnique } from "@/hooks/useRule";

const ASIDE_SERVICE = "DeviceCategory";
const TABLE_SERVICE = "DeviceAsset";
const FOREIGN_KEY = "categoryId";

const asideEditId = ref(null);
const tableEditId = ref(null);

const asideFormItems = [
  {
    "key": "code",
    "label": "分类编码",
    "type": "input",
    "placeholder": "如 CAT-CNC",
    "required": true,
    "unique": true
  },
  {
    "key": "name",
    "label": "分类名称",
    "type": "input",
    "placeholder": "请输入设备分类名称",
    "required": true,
    "unique": false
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
    "key": "description",
    "label": "分类说明",
    "type": "textarea",
    "placeholder": "请输入详细描述",
    "required": false,
    "unique": false
  }
];
const asideDefaultForm = {
  "code": "",
  "name": "",
  "sequence": 0,
  "description": ""
};
const asideFormRules = {
  code: [
    {
      required: true,
      message: "请输入分类编码",
      trigger: "blur",
    },
    {
      validator: useValidateUnique("code", ASIDE_SERVICE, asideEditId, {}, true, "分类编码已存在"),
      trigger: "blur",
    },
  ],
  name: [
    {
      required: true,
      message: "请输入分类名称",
      trigger: "blur",
    },
  ],
};

const searchItems = [
  {
    "key": "keyword",
    "type": "input",
    "placeholder": "搜索设备编号 / 设备名称 / 设备型号",
    "keywordFields": [
      "code",
      "name",
      "modelNo"
    ]
  },
  {
    "key": "workshop",
    "type": "select",
    "label": "所在车间",
    "placeholder": "请选择所在车间",
    "options": [
      {
        "label": "一号精加工车间",
        "value": "WORKSHOP_A"
      },
      {
        "label": "二号装配车间",
        "value": "WORKSHOP_B"
      },
      {
        "label": "三号质检实验室",
        "value": "LAB_C"
      }
    ]
  },
  {
    "key": "runStatus",
    "type": "select",
    "label": "运行状态",
    "placeholder": "请选择运行状态",
    "options": [
      {
        "label": "运行中",
        "value": "RUNNING"
      },
      {
        "label": "待机",
        "value": "IDLE"
      },
      {
        "label": "维护中",
        "value": "MAINTENANCE"
      }
    ]
  }
];
const keywordFields = ["code", "name", "modelNo"];
const columns = [
  {
    "key": "code",
    "title": "设备编号",
    "minWidth": 115
  },
  {
    "key": "name",
    "title": "设备名称",
    "minWidth": 140
  },
  {
    "key": "categoryName",
    "title": "设备分类",
    "minWidth": 130
  },
  {
    "key": "modelNo",
    "title": "设备型号",
    "minWidth": 115
  },
  {
    "key": "workshop",
    "title": "所在车间",
    "minWidth": 115,
    "options": [
      {
        "label": "一号精加工车间",
        "value": "WORKSHOP_A"
      },
      {
        "label": "二号装配车间",
        "value": "WORKSHOP_B"
      },
      {
        "label": "三号质检实验室",
        "value": "LAB_C"
      }
    ]
  },
  {
    "key": "runStatus",
    "title": "运行状态",
    "minWidth": 115,
    "options": [
      {
        "label": "运行中",
        "value": "RUNNING"
      },
      {
        "label": "待机",
        "value": "IDLE"
      },
      {
        "label": "维护中",
        "value": "MAINTENANCE"
      }
    ]
  },
  {
    "key": "ownerName",
    "title": "责任工程师",
    "minWidth": 115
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
    "label": "设备编号",
    "type": "input",
    "placeholder": "如 DEV-CNC-001",
    "required": true,
    "unique": true
  },
  {
    "key": "name",
    "label": "设备名称",
    "type": "input",
    "placeholder": "请输入设备名称",
    "required": true,
    "unique": false
  },
  {
    "key": "modelNo",
    "label": "设备型号",
    "type": "input",
    "placeholder": "如 DMG-DMU50",
    "required": false,
    "unique": false
  },
  {
    "key": "workshop",
    "label": "所在车间",
    "type": "select",
    "placeholder": "请选择所在车间",
    "required": false,
    "unique": false,
    "options": [
      {
        "label": "一号精加工车间",
        "value": "WORKSHOP_A"
      },
      {
        "label": "二号装配车间",
        "value": "WORKSHOP_B"
      },
      {
        "label": "三号质检实验室",
        "value": "LAB_C"
      }
    ]
  },
  {
    "key": "runStatus",
    "label": "运行状态",
    "type": "select",
    "placeholder": "请选择运行状态",
    "required": true,
    "unique": false,
    "options": [
      {
        "label": "运行中",
        "value": "RUNNING"
      },
      {
        "label": "待机",
        "value": "IDLE"
      },
      {
        "label": "维护中",
        "value": "MAINTENANCE"
      }
    ]
  },
  {
    "key": "ownerName",
    "label": "责任工程师",
    "type": "input",
    "placeholder": "请输入负责人",
    "required": false,
    "unique": false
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
  "categoryId": null,
  "code": "",
  "name": "",
  "modelNo": "",
  "workshop": "WORKSHOP_A",
  "runStatus": "RUNNING",
  "ownerName": "",
  "sequence": 0,
  "remark": ""
};
const formRules = {
  code: [
    {
      required: true,
      message: "请输入设备编号",
      trigger: "blur",
    },
    {
      validator: useValidateUnique("code", TABLE_SERVICE, tableEditId, {}, true, "设备编号已存在"),
      trigger: "blur",
    },
  ],
  name: [
    {
      required: true,
      message: "请输入设备名称",
      trigger: "blur",
    },
  ],
  runStatus: [
    {
      required: true,
      message: "请选择运行状态",
      trigger: "change",
    },
  ],
};
</script>

<template>
  <LrPage
    title="设备台账管理"
    left-title="设备分类树"
    right-title="设备台账列表"
    aside-type="tree"
    aside-label-field="name"
    :aside-service="ASIDE_SERVICE"
    :table-service="TABLE_SERVICE"
    :foreign-key="FOREIGN_KEY"
    :aside-form-items="asideFormItems"
    :aside-default-form="asideDefaultForm"
    :aside-form-rules="asideFormRules"
    :search-items="searchItems"
    :keyword-fields="keywordFields"
    :columns="columns"
    :form-items="formItems"
    :default-form="defaultForm"
    :form-rules="formRules"
    @open-aside-form="(row) => (asideEditId = row?.id ?? null)"
    @open-table-form="(row) => (tableEditId = row?.id ?? null)"
  />
</template>
