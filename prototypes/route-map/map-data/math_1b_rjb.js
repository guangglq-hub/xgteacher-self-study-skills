window.MAP_DATA = window.MAP_DATA || {};
window.MAP_DATA["math_1b_rjb"] = {
 "id": "math_1b_rjb",
 "name": "一年级下册",
 "subject": "数学",
 "chapters": [
  {
   "id": "math_1b_rjb_ch1",
   "order": 1,
   "name": "认识图形（二）",
   "stages": [
    {
     "id": "math_1b_rjb_cpt1",
     "kind": "concept",
     "name": "三角形",
     "text": "由3条线段围成的图形（每相邻两条线段的端点相连）叫作三角形。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [
      "math_4b_rjb_cpt30",
      "math_8a_rjb_cpt6"
     ],
     "unlocksFar": [
      "math_4b_rjb_cpt27",
      "math_4b_rjb_cpt36"
     ]
    },
    {
     "id": "math_1b_rjb_cpt2",
     "kind": "concept",
     "name": "长方形",
     "text": "有四个角都是直角，对边相等的四边形叫长方形。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt3",
     "kind": "concept",
     "name": "正方形",
     "text": "四条边相等且四个角都是直角的四边形，是矩形和菱形的特例。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt4",
     "kind": "concept",
     "name": "平行四边形",
     "text": "一组对边互相平行且相等的四边形叫平行四边形。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt5",
     "kind": "concept",
     "name": "图形拼组",
     "text": "用已有的平面图形拼成新的图形的活动。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt6",
     "kind": "concept",
     "name": "图形分割",
     "text": "把一个图形剪成若干部分的过程。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl1",
     "kind": "skill",
     "name": "图形组合能力",
     "text": "将简单图形重新组合成新的图形的能力，如用三角形拼出正方形或平行四边形。",
     "formula": "",
     "layer": 1,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl2",
     "kind": "skill",
     "name": "图形分解能力",
     "text": "将复杂图形分解为基本图形，如把正方形剪成两个三角形或长方形。",
     "formula": "",
     "layer": 1,
     "order": 7,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_1b_rjb_cpt1",
     "math_1b_rjb_skl1"
    ],
    [
     "math_1b_rjb_cpt3",
     "math_1b_rjb_skl2"
    ],
    [
     "math_1b_rjb_cpt5",
     "math_1b_rjb_skl1"
    ],
    [
     "math_1b_rjb_cpt6",
     "math_1b_rjb_skl2"
    ]
   ],
   "next": [
    {
     "id": "math_4a_rjb_ch9",
     "name": "总复习",
     "book": "四年级上册"
    },
    {
     "id": "math_3a_rjb_ch7",
     "name": "长方形和正方形",
     "book": "三年级上册"
    },
    {
     "id": "math_8b_rjb_ch18",
     "name": "第十八章 平行四边形",
     "book": "八年级下册"
    },
    {
     "id": "math_4a_rjb_ch5",
     "name": "平行四边形和梯形",
     "book": "四年级上册"
    },
    {
     "id": "math_4b_rjb_ch5",
     "name": "三角形",
     "book": "四年级下册"
    },
    {
     "id": "math_8a_rjb_ch11",
     "name": "第十一章 三角形",
     "book": "八年级上册"
    }
   ]
  },
  {
   "id": "math_1b_rjb_ch2",
   "order": 2,
   "name": "20以内的退位减法",
   "stages": [
    {
     "id": "math_1b_rjb_cpt7",
     "kind": "concept",
     "name": "退位减法",
     "text": "当被减数个位不够减时，需要向十位借1再进行减法的计算方法。",
     "formula": "（借1当10）(a1*10 + a0) - b = (a1-1)*10 + (a0+10-b)",
     "layer": 1,
     "order": 0,
     "needs": [
      "math_2a_rjb_cpt6"
     ],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt8",
     "kind": "concept",
     "name": "用加法检验减法",
     "text": "用‘差 + 减数 = 被减数’来检验减法是否正确。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt9",
     "kind": "concept",
     "name": "比较多少（求差）",
     "text": "比较两个数量的多少，用减法求出它们的差值。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl3",
     "kind": "skill",
     "name": "借位思考模型化",
     "text": "通过把十位拆分成‘十和几个一’，从而理解退位减法的本质，例如把15看成10和5，使学生能通过直观模型完成借位运算。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl4",
     "kind": "skill",
     "name": "数形结合理解减法",
     "text": "通过摆一摆、圈一圈、连一连等图形方式，辅助理解减法意义和计算过程。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_1b_rjb_cpt9",
     "math_1b_rjb_cpt7"
    ]
   ],
   "next": [
    {
     "id": "math_2a_rjb_ch2",
     "name": "100以内的加法和减法（二）",
     "book": "二年级上册"
    }
   ]
  },
  {
   "id": "math_1b_rjb_ch3",
   "order": 3,
   "name": "分类与整理",
   "stages": [
    {
     "id": "math_1b_rjb_cpt10",
     "kind": "concept",
     "name": "分类",
     "text": "根据某种标准把对象分成若干类别的过程。",
     "formula": "",
     "layer": 1,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt11",
     "kind": "concept",
     "name": "分类标准",
     "text": "进行分类时所依据的某一特征或规则。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt12",
     "kind": "concept",
     "name": "分类结果的表示",
     "text": "用表格或图示方式记录分类后的各类数量及类别。",
     "formula": "",
     "layer": 1,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt13",
     "kind": "concept",
     "name": "比较数量",
     "text": "比较不同类或不同组中数量的多少。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl5",
     "kind": "skill",
     "name": "先分后数",
     "text": "先将对象按标准分类，再分别数出各类的数量。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl6",
     "kind": "skill",
     "name": "边数边画记录法",
     "text": "在计数时同步用标记或图画记录数量，避免重复或遗漏。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl7",
     "kind": "skill",
     "name": "用表格整理信息",
     "text": "将分类或统计的结果通过表格形式呈现，使信息更清晰。",
     "formula": "",
     "layer": 0,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt14",
     "kind": "concept",
     "name": "整理数据",
     "text": "可以把分组结果整理在表格中。",
     "formula": "",
     "layer": 2,
     "order": 7,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl8",
     "kind": "skill",
     "name": "按属性进行分类",
     "text": "根据物体的某一属性（如形状、颜色、种类等）将物体分成若干组。",
     "formula": "",
     "layer": 0,
     "order": 8,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl9",
     "kind": "skill",
     "name": "使用表格整理信息",
     "text": "将分类或统计的结果记录在表格中，使信息更加清晰。",
     "formula": "",
     "layer": 1,
     "order": 9,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_1b_rjb_cpt11",
     "math_1b_rjb_cpt10"
    ],
    [
     "math_1b_rjb_skl5",
     "math_1b_rjb_cpt10"
    ],
    [
     "math_1b_rjb_skl6",
     "math_1b_rjb_cpt12"
    ],
    [
     "math_1b_rjb_skl7",
     "math_1b_rjb_cpt12"
    ],
    [
     "math_1b_rjb_cpt10",
     "math_1b_rjb_cpt14"
    ],
    [
     "math_1b_rjb_skl8",
     "math_1b_rjb_skl9"
    ]
   ],
   "next": []
  },
  {
   "id": "math_1b_rjb_ch4",
   "order": 4,
   "name": "100以内数的认识",
   "stages": [
    {
     "id": "math_1b_rjb_cpt15",
     "kind": "concept",
     "name": "数的顺序",
     "text": "按从小到大或从大到小的顺序排列数，例如连续数数二十六、二十七、二十八……",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt16",
     "kind": "concept",
     "name": "十进制计数法",
     "text": "以十为进位单位的计数方法，数位从右向左按个位、十位、百位等顺序排列，每相邻数位之间的进率是10。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": [
      "math_6b_rjb_cpt25"
     ]
    },
    {
     "id": "math_1b_rjb_cpt17",
     "kind": "concept",
     "name": "数的读法和写法",
     "text": "从高位起读写一个数，例如三十三写作33，读作三十三。",
     "formula": "",
     "layer": 1,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt18",
     "kind": "concept",
     "name": "数位概念",
     "text": "从右往左依次是个位、十位、百位，每个数位上的数字表示相应数位上的数量。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt19",
     "kind": "concept",
     "name": "比较大小",
     "text": "通过比较十位或个位的数判断两个数的大小，例如十位相同则比个位。",
     "formula": "",
     "layer": 1,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt20",
     "kind": "concept",
     "name": "按十分组",
     "text": "将若干物体按10个为一组进行计数，例如58里面有5个十和8个一。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt21",
     "kind": "concept",
     "name": "接近整十数",
     "text": "判断一个数更接近哪个整十，例如77更接近80，72更接近70。",
     "formula": "",
     "layer": 0,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl10",
     "kind": "skill",
     "name": "估计数量",
     "text": "通过分组、观察数量特征等方法对物体数量作初步估计。",
     "formula": "",
     "layer": 0,
     "order": 7,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl11",
     "kind": "skill",
     "name": "利用结构化表格寻找规律",
     "text": "通过观察数表、排列表等找出数之间的规律。",
     "formula": "",
     "layer": 0,
     "order": 8,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt22",
     "kind": "concept",
     "name": "按顺序数数（100以内）",
     "text": "一、二、三……二十九添1是三十……一、二、三……五十、五十一……",
     "formula": "",
     "layer": 0,
     "order": 9,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt23",
     "kind": "concept",
     "name": "十进制中的十和一",
     "text": "10个十是一百。七十是7个十。4个十和6个一是四十六。",
     "formula": "",
     "layer": 0,
     "order": 10,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt24",
     "kind": "concept",
     "name": "数的读写（两位数）",
     "text": "读数和写数，都从高位起。从右边起，第一位是个位，第二位是十位。",
     "formula": "",
     "layer": 1,
     "order": 11,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt25",
     "kind": "concept",
     "name": "比较两个两位数大小",
     "text": "先比十位上的数，十位相同再比个位上的数。",
     "formula": "",
     "layer": 2,
     "order": 12,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt26",
     "kind": "concept",
     "name": "按十个一组进行估计与计数",
     "text": "十根十根地数，10个十是一百。",
     "formula": "",
     "layer": 0,
     "order": 13,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt27",
     "kind": "concept",
     "name": "用十进制进行简单分组计算",
     "text": "58里面有5个十和8个一，所以能穿5串，还剩8颗。",
     "formula": "",
     "layer": 0,
     "order": 14,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl12",
     "kind": "skill",
     "name": "按位分析数的结构",
     "text": "把两位数分解成“十位数×10 + 个位数”以便理解、比较和运算。",
     "formula": "",
     "layer": 0,
     "order": 15,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl13",
     "kind": "skill",
     "name": "利用十进制分组策略解决实际问题",
     "text": "通过“每10个一组”进行分组、估计或求数量。",
     "formula": "",
     "layer": 0,
     "order": 16,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_1b_rjb_cpt16",
     "math_1b_rjb_cpt17"
    ],
    [
     "math_1b_rjb_cpt18",
     "math_1b_rjb_cpt19"
    ],
    [
     "math_1b_rjb_cpt23",
     "math_1b_rjb_cpt24"
    ],
    [
     "math_1b_rjb_cpt24",
     "math_1b_rjb_cpt25"
    ]
   ],
   "next": [
    {
     "id": "math_4a_rjb_ch1",
     "name": "大数的认识",
     "book": "四年级上册"
    },
    {
     "id": "math_6b_rjb_ch6",
     "name": "整理和复习",
     "book": "六年级下册"
    }
   ]
  },
  {
   "id": "math_1b_rjb_ch5",
   "order": 5,
   "name": "认识人民币",
   "stages": [
    {
     "id": "math_1b_rjb_cpt28",
     "kind": "concept",
     "name": "人民币",
     "text": "人民币是我国的法定货币，包含纸币和硬币等不同面值形式。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt29",
     "kind": "concept",
     "name": "人民币单位",
     "text": "人民币的基本单位包括元、角、分。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt30",
     "kind": "concept",
     "name": "人民币单位进率",
     "text": "人民币单位之间的进率关系：1元=10角，1角=10分。",
     "formula": "1元=10角; 1角=10分",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt31",
     "kind": "concept",
     "name": "金额表示方法",
     "text": "用元、角、分组合表示具体的钱数，例如3元5角、2元8角等。",
     "formula": "",
     "layer": 1,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt32",
     "kind": "concept",
     "name": "等值交换",
     "text": "不同面值的人民币可以按单位进率进行等值交换。",
     "formula": "",
     "layer": 1,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt33",
     "kind": "concept",
     "name": "正好支付",
     "text": "用给定的钱数刚好能支付商品价格，不多也不少。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl14",
     "kind": "skill",
     "name": "人民币单位换算技能",
     "text": "根据1元=10角、1角=10分进行元、角、分的互相换算。",
     "formula": "",
     "layer": 1,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl15",
     "kind": "skill",
     "name": "金额分解与组合",
     "text": "将金额按元、角、分进行分拆或合并，用于比较、计算和换算。",
     "formula": "",
     "layer": 0,
     "order": 7,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl16",
     "kind": "skill",
     "name": "尝试法求解正好支付问题",
     "text": "通过逐一尝试、比较的方法，找出用某金额能“正好”购买的商品组合。",
     "formula": "",
     "layer": 0,
     "order": 8,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_1b_rjb_cpt30",
     "math_1b_rjb_cpt32"
    ],
    [
     "math_1b_rjb_cpt30",
     "math_1b_rjb_skl14"
    ],
    [
     "math_1b_rjb_cpt29",
     "math_1b_rjb_cpt31"
    ]
   ],
   "next": []
  },
  {
   "id": "math_1b_rjb_ch6",
   "order": 6,
   "name": "100以内的加法和减法（一）",
   "stages": [
    {
     "id": "math_1b_rjb_cpt34",
     "kind": "concept",
     "name": "整十数加法",
     "text": "对10、20、30等整十数进行加法运算，可通过先计算“有几个十”来得出结果。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt35",
     "kind": "concept",
     "name": "整十数减法",
     "text": "对10、20、30等整十数进行减法运算，可通过先比较和相减十位上的数来得出结果。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt36",
     "kind": "concept",
     "name": "两位数加一位数",
     "text": "加法中把两位数与一位数相加，通常先算个位，再得到最后结果。",
     "formula": "",
     "layer": 1,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt37",
     "kind": "concept",
     "name": "两位数加整十数",
     "text": "两位数与整十数相加时，可先相加十位上的整十数。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt38",
     "kind": "concept",
     "name": "两位数减一位数",
     "text": "两位数减一位数时，一般先从个位减起。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt39",
     "kind": "concept",
     "name": "两位数减整十数",
     "text": "两位数减整十数时，只需处理十位上的数。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt40",
     "kind": "concept",
     "name": "连加与连减",
     "text": "多个加法或减法连在一起的计算方法，按顺序依次计算或按需要先选择合适部分计算。",
     "formula": "",
     "layer": 2,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt41",
     "kind": "concept",
     "name": "小括号的作用",
     "text": "带括号的算式要先算括号里的部分，再算括号外的。",
     "formula": "",
     "layer": 3,
     "order": 7,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl17",
     "kind": "skill",
     "name": "按位计算法",
     "text": "加减法时先算个位，再算十位或整十数部分。",
     "formula": "",
     "layer": 0,
     "order": 8,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl18",
     "kind": "skill",
     "name": "拆分运算法",
     "text": "把计算拆成更容易的部分，如先加个位，或把数分成“几十”和“几”。",
     "formula": "",
     "layer": 0,
     "order": 9,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_1b_rjb_cpt34",
     "math_1b_rjb_cpt36"
    ],
    [
     "math_1b_rjb_cpt36",
     "math_1b_rjb_cpt40"
    ],
    [
     "math_1b_rjb_cpt40",
     "math_1b_rjb_cpt41"
    ],
    [
     "math_1b_rjb_skl17",
     "math_1b_rjb_cpt36"
    ]
   ],
   "next": []
  },
  {
   "id": "math_1b_rjb_ch7",
   "order": 7,
   "name": "找规律",
   "stages": [
    {
     "id": "math_1b_rjb_cpt42",
     "kind": "concept",
     "name": "规律",
     "text": "在物体或数字的排列中，通过观察可以发现重复、递增、递减等有序变化的特征。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt43",
     "kind": "concept",
     "name": "重复规律",
     "text": "一组元素按固定顺序不断重复出现的排列规律。",
     "formula": "",
     "layer": 1,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt44",
     "kind": "concept",
     "name": "数字的递增规律",
     "text": "一串数字按照固定的增加量逐个增长。",
     "formula": "",
     "layer": 1,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt45",
     "kind": "concept",
     "name": "数字的递减规律",
     "text": "一串数字按照固定的减少量逐个减少。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl19",
     "kind": "skill",
     "name": "从观测中发现规律",
     "text": "通过观察图形、物体、数字的排列或变化，找出其中的重复、递增、递减等规律。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl20",
     "kind": "skill",
     "name": "根据规律进行填数或继续排列",
     "text": "依据已发现的规律，推断出后续的数字或图形。",
     "formula": "",
     "layer": 1,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_1b_rjb_cpt42",
     "math_1b_rjb_cpt43"
    ],
    [
     "math_1b_rjb_cpt42",
     "math_1b_rjb_cpt44"
    ],
    [
     "math_1b_rjb_skl19",
     "math_1b_rjb_skl20"
    ]
   ],
   "next": []
  },
  {
   "id": "math_1b_rjb_ch8",
   "order": 8,
   "name": "总复习",
   "stages": [
    {
     "id": "math_1b_rjb_cpt46",
     "kind": "concept",
     "name": "100以内的加减法",
     "text": "在0到100的范围内进行加法和减法计算。",
     "formula": "",
     "layer": 1,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt47",
     "kind": "concept",
     "name": "人民币认识",
     "text": "认识常用的人民币单位及其换算关系，如元、角。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt48",
     "kind": "concept",
     "name": "平面图形认识",
     "text": "认识并区分长方形、正方形、三角形、圆等基本图形。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt49",
     "kind": "concept",
     "name": "分类与统计",
     "text": "按照某一标准对事物进行分类，并统计数量。",
     "formula": "",
     "layer": 1,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt50",
     "kind": "concept",
     "name": "按规律填数",
     "text": "根据数列或表格中的变化规律填入缺失的数。",
     "formula": "",
     "layer": 1,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt51",
     "kind": "concept",
     "name": "两位数的组成",
     "text": "理解一个两位数由十位和个位组成。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl21",
     "kind": "skill",
     "name": "按固定间隔数数",
     "text": "按照一定间隔进行跳跃数数，如5个5个数。",
     "formula": "",
     "layer": 0,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl22",
     "kind": "skill",
     "name": "按标准分类",
     "text": "根据颜色、形状等标准对物品进行分类。",
     "formula": "",
     "layer": 0,
     "order": 7,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_skl23",
     "kind": "skill",
     "name": "观察与发现规律",
     "text": "通过观察数据或图形，发现其中的规律，如乘法表中行与列的关系。",
     "formula": "",
     "layer": 0,
     "order": 8,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_1b_rjb_cpt51",
     "math_1b_rjb_cpt46"
    ],
    [
     "math_1b_rjb_skl21",
     "math_1b_rjb_cpt46"
    ],
    [
     "math_1b_rjb_skl22",
     "math_1b_rjb_cpt49"
    ],
    [
     "math_1b_rjb_skl23",
     "math_1b_rjb_cpt50"
    ]
   ],
   "next": [
    {
     "id": "math_2a_rjb_ch9",
     "name": "总复习",
     "book": "二年级上册"
    }
   ]
  }
 ],
 "refs": {
  "math_2a_rjb_cpt6": {
   "name": "两位数减法的竖式计算",
   "book": "math_2a_rjb",
   "bookName": "二年级上册",
   "ch": "math_2a_rjb_ch2",
   "chName": "100以内的加法和减法（二）"
  },
  "math_4b_rjb_cpt27": {
   "name": "三角形的底和高",
   "book": "math_4b_rjb",
   "bookName": "四年级下册",
   "ch": "math_4b_rjb_ch5",
   "chName": "三角形"
  },
  "math_4b_rjb_cpt30": {
   "name": "三角形两边之和大于第三边",
   "book": "math_4b_rjb",
   "bookName": "四年级下册",
   "ch": "math_4b_rjb_ch5",
   "chName": "三角形"
  },
  "math_4b_rjb_cpt36": {
   "name": "三角形的内角和",
   "book": "math_4b_rjb",
   "bookName": "四年级下册",
   "ch": "math_4b_rjb_ch5",
   "chName": "三角形"
  },
  "math_6b_rjb_cpt25": {
   "name": "数位与计数单位",
   "book": "math_6b_rjb",
   "bookName": "六年级下册",
   "ch": "math_6b_rjb_ch6",
   "chName": "整理和复习"
  },
  "math_8a_rjb_cpt6": {
   "name": "三角形的高",
   "book": "math_8a_rjb",
   "bookName": "八年级上册",
   "ch": "math_8a_rjb_ch11",
   "chName": "第十一章 三角形"
  }
 }
};
