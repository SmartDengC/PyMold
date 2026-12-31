<script setup>
import { ref } from "vue";
import TbPage from "@/templates/TbPage.vue";
import { useValidateUnique } from "@/hooks/useRule";

const TOP_SERVICE = "ProcessRoute";
const BOTTOM_SERVICE = "ProcessStep";
const FOREIGN_KEY = "routeId";

const topEditId = ref(null);
const bottomEditId = ref(null);

const topSearchItems = [
  {
    "key": "keyword",
    "type": "input",
    "placeholder": "搜索路线编码 / 路线名称 / 适用产品编码",
    "keywordFields": [
      "code",
      "name",
      "productCode"
    ]
  },
  {
    "key": "status",
    "type": "select",
    "label": "发布状态",
    "placeholder": "请选择发布状态",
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
const topKeywordFields = ["code", "name", "productCode"];
const topColumns = [
  {
    "key": "code",
    "title": "路线编码",
    "minWidth": 115
  },
  {
    "key": "name",
    "title": "路线名称",
    "minWidth": 140
  },
  {
    "key": "productCode",
    "title": "适用产品编码",
    "minWidth": 115
  },
  {
    "key": "version",
    "title": "工艺版本",
    "minWidth": 115
  },
  {
    "key": "status",
    "title": "发布状态",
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
    "key": "ownerName",
    "title": "工艺负责人",
    "minWidth": 115
  },
  {
    "key": "createTime",
    "title": "创建时间",
    "width": 172
  }
];
const topFormItems = [
  {
    "key": "code",
    "label": "路线编码",
    "type": "input",
    "placeholder": "如 RT-HOUSING-01",
    "required": true,
    "unique": true
  },
  {
    "key": "name",
    "label": "路线名称",
    "type": "input",
    "placeholder": "请输入工艺路线名称",
    "required": true,
    "unique": false
  },
  {
    "key": "productCode",
    "label": "适用产品编码",
    "type": "input",
    "placeholder": "如 PRD-2026-A1",
    "required": true,
    "unique": false
  },
  {
    "key": "version",
    "label": "工艺版本",
    "type": "input",
    "placeholder": "如 V1.0",
    "required": true,
    "unique": false
  },
  {
    "key": "status",
    "label": "发布状态",
    "type": "select",
    "placeholder": "请选择发布状态",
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
    "key": "ownerName",
    "label": "工艺负责人",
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
const topDefaultForm = {
  "code": "",
  "name": "",
  "productCode": "",
  "version": "V1.0",
  "status": "ACTIVE",
  "ownerName": "",
  "sequence": 0,
  "remark": ""
};
const topFormRules = {
  code: [
    {
      required: true,
      message: "请输入路线编码",
      trigger: "blur",
    },
    {
      validator: useValidateUnique("code", TOP_SERVICE, topEditId, {}, true, "路线编码已存在"),
      trigger: "blur",
    },
  ],
  name: [
    {
      required: true,
      message: "请输入路线名称",
      trigger: "blur",
    },
  ],
  productCode: [
    {
      required: true,
      message: "请输入适用产品编码",
      trigger: "blur",
    },
  ],
  version: [
    {
      required: true,
      message: "请输入工艺版本",
      trigger: "blur",
    },
  ],
  status: [
    {
      required: true,
      message: "请选择发布状态",
      trigger: "change",
    },
  ],
};

const bottomSearchItems = [
  {
    "key": "keyword",
    "type": "input",
    "placeholder": "搜索工序名称",
    "keywordFields": [
      "stepName"
    ]
  },
  {
    "key": "workCenter",
    "type": "select",
    "label": "工作中心",
    "placeholder": "请选择工作中心",
    "options": [
      {
        "label": "CNC 加工中心",
        "value": "CNC_CENTER"
      },
      {
        "label": "热处理工段",
        "value": "HEAT_TREAT"
      },
      {
        "label": "表面处理线",
        "value": "SURFACE_LINE"
      },
      {
        "label": "精密质检台",
        "value": "QC_STATION"
      }
    ]
  },
  {
    "key": "qcRequired",
    "type": "select",
    "label": "首件检验",
    "placeholder": "请选择首件检验",
    "options": [
      {
        "label": "需要检验",
        "value": "YES"
      },
      {
        "label": "免检",
        "value": "NO"
      }
    ]
  }
];
const bottomKeywordFields = ["stepName"];
const bottomColumns = [
  {
    "key": "stepNo",
    "title": "工序号",
    "minWidth": 115
  },
  {
    "key": "stepName",
    "title": "工序名称",
    "minWidth": 115
  },
  {
    "key": "workCenter",
    "title": "工作中心",
    "minWidth": 115,
    "options": [
      {
        "label": "CNC 加工中心",
        "value": "CNC_CENTER"
      },
      {
        "label": "热处理工段",
        "value": "HEAT_TREAT"
      },
      {
        "label": "表面处理线",
        "value": "SURFACE_LINE"
      },
      {
        "label": "精密质检台",
        "value": "QC_STATION"
      }
    ]
  },
  {
    "key": "stdMinutes",
    "title": "标准工时(分)",
    "minWidth": 115
  },
  {
    "key": "qcRequired",
    "title": "首件检验",
    "minWidth": 115,
    "options": [
      {
        "label": "需要检验",
        "value": "YES"
      },
      {
        "label": "免检",
        "value": "NO"
      }
    ]
  },
  {
    "key": "remark",
    "title": "备注",
    "minWidth": 160
  }
];
const bottomFormItems = [
  {
    "key": "stepNo",
    "label": "工序号",
    "type": "inputNumber",
    "placeholder": "请输入工序号",
    "required": true,
    "unique": false,
    "attrs": {
      "min": 0,
      "precision": 0
    }
  },
  {
    "key": "stepName",
    "label": "工序名称",
    "type": "input",
    "placeholder": "如 粗铣外形 / 精镗内孔 / 三坐标检测",
    "required": true,
    "unique": false
  },
  {
    "key": "workCenter",
    "label": "工作中心",
    "type": "select",
    "placeholder": "请选择工作中心",
    "required": true,
    "unique": false,
    "options": [
      {
        "label": "CNC 加工中心",
        "value": "CNC_CENTER"
      },
      {
        "label": "热处理工段",
        "value": "HEAT_TREAT"
      },
      {
        "label": "表面处理线",
        "value": "SURFACE_LINE"
      },
      {
        "label": "精密质检台",
        "value": "QC_STATION"
      }
    ]
  },
  {
    "key": "stdMinutes",
    "label": "标准工时(分)",
    "type": "inputNumber",
    "placeholder": "请输入标准工时(分)",
    "required": false,
    "unique": false,
    "attrs": {
      "min": 0,
      "precision": 2
    }
  },
  {
    "key": "qcRequired",
    "label": "首件检验",
    "type": "select",
    "placeholder": "请选择首件检验",
    "required": false,
    "unique": false,
    "options": [
      {
        "label": "需要检验",
        "value": "YES"
      },
      {
        "label": "免检",
        "value": "NO"
      }
    ]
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
const bottomDefaultForm = {
  "routeId": null,
  "stepNo": 10,
  "stepName": "",
  "workCenter": "CNC_CENTER",
  "stdMinutes": 15,
  "qcRequired": "YES",
  "remark": ""
};
const bottomFormRules = {
  stepNo: [
    {
      required: true,
      message: "请输入工序号",
      trigger: "blur",
    },
  ],
  stepName: [
    {
      required: true,
      message: "请输入工序名称",
      trigger: "blur",
    },
  ],
  workCenter: [
    {
      required: true,
      message: "请选择工作中心",
      trigger: "change",
    },
  ],
};
</script>

<template>
  <TbPage
    title="工艺路线管理"
    top-title="工艺路线主表"
    bottom-title="工序明细子表"
    :top-service="TOP_SERVICE"
    :bottom-service="BOTTOM_SERVICE"
    :foreign-key="FOREIGN_KEY"
    top-label-field="name"
    :top-search-items="topSearchItems"
    :top-keyword-fields="topKeywordFields"
    :top-columns="topColumns"
    :top-form-items="topFormItems"
    :top-default-form="topDefaultForm"
    :top-form-rules="topFormRules"
    :bottom-search-items="bottomSearchItems"
    :bottom-keyword-fields="bottomKeywordFields"
    :bottom-columns="bottomColumns"
    :bottom-form-items="bottomFormItems"
    :bottom-default-form="bottomDefaultForm"
    :bottom-form-rules="bottomFormRules"
    @open-top-form="(row) => (topEditId = row?.id ?? null)"
    @open-bottom-form="(row) => (bottomEditId = row?.id ?? null)"
  />
</template>
