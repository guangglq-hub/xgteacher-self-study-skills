window.MAP_DATA = window.MAP_DATA || {};
window.MAP_DATA["math_2a_rjb"] = {
 "id": "math_2a_rjb",
 "name": "二年级上册",
 "subject": "数学",
 "chapters": [
  {
   "id": "math_2a_rjb_ch1",
   "order": 1,
   "name": "长度单位",
   "stages": [
    {
     "id": "math_2a_rjb_cpt1",
     "kind": "concept",
     "name": "长度单位",
     "text": "用于测量长度的标准单位体系，包括米、千米、厘米、毫米、英寸等。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": [
      "math_2a_rjb_cpt44",
      "math_7a_rjb_skl18"
     ]
    },
    {
     "id": "math_2a_rjb_cpt2",
     "kind": "concept",
     "name": "厘米",
     "text": "常用的较小的长度单位，通常用于测量较短的物体，符号为cm。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [
      "math_3a_rjb_cpt9"
     ],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt3",
     "kind": "concept",
     "name": "米",
     "text": "较大的长度单位，常用于测量较长的物体，符号为m。1米=100厘米。",
     "formula": "",
     "layer": 1,
     "order": 2,
     "needs": [],
     "unlocksFar": [
      "math_3a_rjb_cpt11"
     ]
    },
    {
     "id": "math_2a_rjb_cpt4",
     "kind": "concept",
     "name": "线段",
     "text": "由两个端点确定、具有固定长度的线，是直线的一部分。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": [
      "math_7a_rjb_cpt67"
     ]
    },
    {
     "id": "math_2a_rjb_skl1",
     "kind": "skill",
     "name": "使用尺子测量长度",
     "text": "将尺子的0刻度对准物体的一端，读取另一端所对应的刻度，得到物体的长度。",
     "formula": "",
     "layer": 1,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_skl2",
     "kind": "skill",
     "name": "估测长度",
     "text": "根据生活经验或参照物，对物体的长度进行大致判断。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_2a_rjb_cpt2",
     "math_2a_rjb_cpt3"
    ],
    [
     "math_2a_rjb_cpt2",
     "math_2a_rjb_skl1"
    ],
    [
     "math_2a_rjb_cpt4",
     "math_2a_rjb_skl1"
    ]
   ],
   "next": [
    {
     "id": "math_3a_rjb_ch3",
     "name": "测量",
     "book": "三年级上册"
    },
    {
     "id": "math_7a_rjb_ch4",
     "name": "第四章 几何图形初步",
     "book": "七年级上册"
    },
    {
     "id": "math_2a_rjb_ch9",
     "name": "总复习",
     "book": "二年级上册"
    },
    {
     "id": "math_4a_rjb_ch3",
     "name": "角的度量",
     "book": "四年级上册"
    }
   ]
  },
  {
   "id": "math_2a_rjb_ch2",
   "order": 2,
   "name": "100以内的加法和减法（二）",
   "stages": [
    {
     "id": "math_2a_rjb_cpt5",
     "kind": "concept",
     "name": "两位数加法的竖式计算",
     "text": "把加数按照数位对齐，从个位加起，满十向十位进1的加法计算方法。",
     "formula": "",
     "layer": 1,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt6",
     "kind": "concept",
     "name": "两位数减法的竖式计算",
     "text": "把被减数和减数按照数位对齐，从个位减起，不够减向十位借1的减法计算方法。",
     "formula": "",
     "layer": 1,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt7",
     "kind": "concept",
     "name": "进位加法",
     "text": "相加个位满十，需要向十位进1的加法。",
     "formula": "",
     "layer": 2,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_1b_rjb_cpt7",
     "kind": "concept",
     "name": "退位减法",
     "text": "当被减数个位不够减时，需要向十位借1再进行减法的计算方法。",
     "formula": "（借1当10）(a1*10 + a0) - b = (a1-1)*10 + (a0+10-b)",
     "layer": 2,
     "order": 3,
     "needs": [
      "math_1b_rjb_cpt9"
     ],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt8",
     "kind": "concept",
     "name": "加减混合运算",
     "text": "在一道题里既有加法又有减法，按照从左到右的顺序进行计算。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_skl3",
     "kind": "skill",
     "name": "数位对齐",
     "text": "笔算加减法时，所有数必须按个位对齐，十位在十位上，保证计算准确。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_skl4",
     "kind": "skill",
     "name": "从个位算起",
     "text": "竖式加减法统一从个位开始计算，符合数位大小顺序。",
     "formula": "",
     "layer": 0,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_skl5",
     "kind": "skill",
     "name": "画图理解数量关系",
     "text": "通过条形图、示意图帮助理解“多多少”、“少多少”等数量关系。",
     "formula": "",
     "layer": 0,
     "order": 7,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_2a_rjb_cpt5",
     "math_2a_rjb_cpt7"
    ],
    [
     "math_2a_rjb_cpt6",
     "math_1b_rjb_cpt7"
    ],
    [
     "math_2a_rjb_skl3",
     "math_2a_rjb_cpt5"
    ],
    [
     "math_2a_rjb_skl3",
     "math_2a_rjb_cpt6"
    ],
    [
     "math_2a_rjb_skl4",
     "math_2a_rjb_cpt5"
    ],
    [
     "math_2a_rjb_skl4",
     "math_2a_rjb_cpt6"
    ]
   ],
   "next": []
  },
  {
   "id": "math_2a_rjb_ch3",
   "order": 3,
   "name": "角的初步认识",
   "stages": [
    {
     "id": "math_2a_rjb_cpt9",
     "kind": "concept",
     "name": "角",
     "text": "有公共端点的两条射线组成的图形叫做角，这个公共端点是角的顶点，这两条射线是角的两条边。",
     "formula": "",
     "layer": 1,
     "order": 0,
     "needs": [],
     "unlocksFar": [
      "math_7a_rjb_cpt74"
     ]
    },
    {
     "id": "math_2a_rjb_cpt10",
     "kind": "concept",
     "name": "角的顶点",
     "text": "角的两条边相交的点。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt11",
     "kind": "concept",
     "name": "角的边",
     "text": "从顶点出发的两条线段构成角的边。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt12",
     "kind": "concept",
     "name": "直角",
     "text": "与三角尺上直角一样大的角。",
     "formula": "",
     "layer": 1,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt13",
     "kind": "concept",
     "name": "锐角",
     "text": "小于90度的角。",
     "formula": "",
     "layer": 2,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt14",
     "kind": "concept",
     "name": "钝角",
     "text": "大于90度而小于180度的角。",
     "formula": "",
     "layer": 2,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_skl6",
     "kind": "skill",
     "name": "画角的方法",
     "text": "先画一个点作为顶点，再从这个点向两个不同方向画两条直线即可画出一个角。",
     "formula": "",
     "layer": 0,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_skl7",
     "kind": "skill",
     "name": "用三角尺判断直角",
     "text": "将三角尺上的直角与要判断的角进行比较，以确定该角是否是直角。",
     "formula": "",
     "layer": 0,
     "order": 7,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_skl8",
     "kind": "skill",
     "name": "比较角的大小",
     "text": "通过与基准直角对比或拼接三角尺的方法判断角的大小关系。",
     "formula": "",
     "layer": 0,
     "order": 8,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_2a_rjb_cpt12",
     "math_2a_rjb_cpt13"
    ],
    [
     "math_2a_rjb_cpt12",
     "math_2a_rjb_cpt14"
    ],
    [
     "math_2a_rjb_skl6",
     "math_2a_rjb_cpt9"
    ],
    [
     "math_2a_rjb_skl7",
     "math_2a_rjb_cpt12"
    ],
    [
     "math_2a_rjb_skl8",
     "math_2a_rjb_cpt12"
    ]
   ],
   "next": [
    {
     "id": "math_4a_rjb_ch3",
     "name": "角的度量",
     "book": "四年级上册"
    },
    {
     "id": "math_7a_rjb_ch4",
     "name": "第四章 几何图形初步",
     "book": "七年级上册"
    }
   ]
  },
  {
   "id": "math_2a_rjb_ch4",
   "order": 4,
   "name": "表内乘法（一）",
   "stages": [
    {
     "id": "math_2a_rjb_cpt15",
     "kind": "concept",
     "name": "乘法",
     "text": "求几个相同加数的和的简便运算叫作乘法。",
     "formula": "",
     "layer": 1,
     "order": 0,
     "needs": [],
     "unlocksFar": [
      "math_4b_rjb_skl1"
     ]
    },
    {
     "id": "math_2a_rjb_cpt16",
     "kind": "concept",
     "name": "加法的重复相加",
     "text": "把同一个加数连续相加若干次。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt17",
     "kind": "concept",
     "name": "乘法算式",
     "text": "用“×”把两个乘数连接起来求积的算式。",
     "formula": "",
     "layer": 1,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt18",
     "kind": "concept",
     "name": "乘号（×）",
     "text": "表示乘法运算的符号。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt19",
     "kind": "concept",
     "name": "乘数和积",
     "text": "乘法算式中相乘的数叫乘数，计算的结果叫积。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt20",
     "kind": "concept",
     "name": "1～6 的乘法口诀",
     "text": "记忆 1到6 的乘法基本算式及其读法的方法。",
     "formula": "",
     "layer": 2,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_skl9",
     "kind": "skill",
     "name": "用图示理解乘法",
     "text": "通过摆小棒、画圈、阵列图等方式理解“几个几”的含义。",
     "formula": "",
     "layer": 0,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_skl10",
     "kind": "skill",
     "name": "用加法转化为乘法",
     "text": "把相同加数的加法表示成乘法算式，提高计算效率。",
     "formula": "",
     "layer": 0,
     "order": 7,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_skl11",
     "kind": "skill",
     "name": "根据情境建模乘法",
     "text": "根据生活场景中的“每…有…，一共有多少”建立乘法算式。",
     "formula": "",
     "layer": 0,
     "order": 8,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_2a_rjb_cpt16",
     "math_2a_rjb_cpt15"
    ],
    [
     "math_2a_rjb_cpt17",
     "math_2a_rjb_cpt20"
    ],
    [
     "math_2a_rjb_skl9",
     "math_2a_rjb_cpt15"
    ],
    [
     "math_2a_rjb_skl10",
     "math_2a_rjb_cpt17"
    ],
    [
     "math_2a_rjb_skl11",
     "math_2a_rjb_cpt15"
    ]
   ],
   "next": [
    {
     "id": "math_4b_rjb_ch1",
     "name": "四则运算",
     "book": "四年级下册"
    }
   ]
  },
  {
   "id": "math_2a_rjb_ch5",
   "order": 5,
   "name": "观察物体（一）",
   "stages": [
    {
     "id": "math_2a_rjb_cpt21",
     "kind": "concept",
     "name": "从不同方向观察物体",
     "text": "观察同一物体时，从不同方向看到的形状可能不同。",
     "formula": "",
     "layer": 1,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt22",
     "kind": "concept",
     "name": "立体图形的面",
     "text": "立体图形由若干平面组成，不同位置的面形状可能不同。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt23",
     "kind": "concept",
     "name": "7的乘法口诀",
     "text": "表示7与1到9相乘的乘法结果的口诀集合，如“一七得七”到“七七四十九”。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": [
      "math_2a_rjb_skl15"
     ]
    },
    {
     "id": "math_2a_rjb_cpt24",
     "kind": "concept",
     "name": "8的乘法口诀",
     "text": "表示8与1到9相乘结果的乘法口诀，如“一八得八”到“八八六十四”。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": [
      "math_2a_rjb_skl15"
     ]
    },
    {
     "id": "math_2a_rjb_cpt25",
     "kind": "concept",
     "name": "9的乘法口诀",
     "text": "表示9与1到9相乘的乘法口诀，如“一九得九”到“九九八十一”。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": [
      "math_2a_rjb_skl15"
     ]
    },
    {
     "id": "math_2a_rjb_skl12",
     "kind": "skill",
     "name": "从多角度观察物体",
     "text": "通过从前、后、左、右、上等不同方向观察物体，以获得更全面的信息。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_skl13",
     "kind": "skill",
     "name": "用乘法解决实际问题",
     "text": "根据情境，确定单位数量与组数，用乘法求总量。",
     "formula": "",
     "layer": 2,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_skl14",
     "kind": "skill",
     "name": "使用乘法口诀进行快速计算",
     "text": "根据记忆的乘法口诀直接得出乘法结果。",
     "formula": "",
     "layer": 1,
     "order": 7,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_2a_rjb_skl12",
     "math_2a_rjb_cpt21"
    ],
    [
     "math_2a_rjb_cpt23",
     "math_2a_rjb_skl14"
    ],
    [
     "math_2a_rjb_cpt24",
     "math_2a_rjb_skl14"
    ],
    [
     "math_2a_rjb_cpt25",
     "math_2a_rjb_skl14"
    ],
    [
     "math_2a_rjb_skl14",
     "math_2a_rjb_skl13"
    ]
   ],
   "next": [
    {
     "id": "math_2a_rjb_ch6",
     "name": "表内乘法（二）",
     "book": "二年级上册"
    }
   ]
  },
  {
   "id": "math_2a_rjb_ch6",
   "order": 6,
   "name": "表内乘法（二）",
   "stages": [
    {
     "id": "math_2a_rjb_cpt23",
     "kind": "concept",
     "name": "7的乘法口诀",
     "text": "表示7与1到9相乘的乘法结果的口诀集合，如“一七得七”到“七七四十九”。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": [
      "math_2a_rjb_skl14"
     ]
    },
    {
     "id": "math_2a_rjb_cpt24",
     "kind": "concept",
     "name": "8的乘法口诀",
     "text": "表示8与1到9相乘结果的乘法口诀，如“一八得八”到“八八六十四”。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": [
      "math_2a_rjb_skl14"
     ]
    },
    {
     "id": "math_2a_rjb_cpt25",
     "kind": "concept",
     "name": "9的乘法口诀",
     "text": "表示9与1到9相乘的乘法口诀，如“一九得九”到“九九八十一”。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": [
      "math_2a_rjb_skl14"
     ]
    },
    {
     "id": "math_2a_rjb_cpt26",
     "kind": "concept",
     "name": "乘法意义",
     "text": "表示几个相同加数的和，例如“3个8元就是8×3”。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_skl15",
     "kind": "skill",
     "name": "利用乘法口诀快速计算",
     "text": "根据熟记的乘法口诀直接得出乘法算式结果，提高计算速度。",
     "formula": "",
     "layer": 1,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_skl16",
     "kind": "skill",
     "name": "根据情境建立乘法算式",
     "text": "根据生活情境中的“相同数量的重复”建立相应的乘法算式解决问题。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt27",
     "kind": "concept",
     "name": "node_8",
     "text": "",
     "formula": "",
     "layer": 0,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt28",
     "kind": "concept",
     "name": "node_9",
     "text": "",
     "formula": "",
     "layer": 0,
     "order": 7,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt29",
     "kind": "concept",
     "name": "node_10",
     "text": "",
     "formula": "",
     "layer": 0,
     "order": 8,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_2a_rjb_cpt23",
     "math_2a_rjb_skl15"
    ],
    [
     "math_2a_rjb_cpt24",
     "math_2a_rjb_skl15"
    ],
    [
     "math_2a_rjb_cpt25",
     "math_2a_rjb_skl15"
    ]
   ],
   "next": []
  },
  {
   "id": "math_2a_rjb_ch7",
   "order": 7,
   "name": "认识时间",
   "stages": [
    {
     "id": "math_2a_rjb_cpt30",
     "kind": "concept",
     "name": "时",
     "text": "表示时间的单位，1时等于60分。在钟面上时针从一个数字走到下一个数字表示1小时。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt31",
     "kind": "concept",
     "name": "分",
     "text": "表示时间的单位，1小时等于60分。分针从一个小格到下一个小格表示1分。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt32",
     "kind": "concept",
     "name": "半小时",
     "text": "30分可以表示为半小时。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt33",
     "kind": "concept",
     "name": "整点与几时几分",
     "text": "由时针和分针共同表示的时间格式，如4时30分、7:15等。",
     "formula": "",
     "layer": 1,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt34",
     "kind": "concept",
     "name": "钟面读时",
     "text": "通过观察时针所在的大致位置和分针所在的小刻度，确定当前时间的时和分。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_skl17",
     "kind": "skill",
     "name": "读取钟面时间",
     "text": "根据时针位置确定小时，并从分针起点12开始数小格确定分钟，得出具体时间。",
     "formula": "",
     "layer": 1,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_skl18",
     "kind": "skill",
     "name": "时间单位换算",
     "text": "能够在小时与分钟之间正确换算，如1时=60分、半小时=30分。",
     "formula": "",
     "layer": 0,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_2a_rjb_cpt30",
     "math_2a_rjb_cpt33"
    ],
    [
     "math_2a_rjb_cpt31",
     "math_2a_rjb_cpt33"
    ],
    [
     "math_2a_rjb_cpt30",
     "math_2a_rjb_skl17"
    ],
    [
     "math_2a_rjb_cpt31",
     "math_2a_rjb_skl17"
    ]
   ],
   "next": []
  },
  {
   "id": "math_2a_rjb_ch8",
   "order": 8,
   "name": "数学广角——搭配（一）",
   "stages": [
    {
     "id": "math_2a_rjb_cpt35",
     "kind": "concept",
     "name": "搭配问题",
     "text": "在若干选项中按照一定规则进行选择、组合或配对，从而统计所有可能情形的问题。",
     "formula": "",
     "layer": 1,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt36",
     "kind": "concept",
     "name": "不重不漏地列举",
     "text": "按照一定顺序将所有可能情况系统地列出来，既不重复也不遗漏。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt37",
     "kind": "concept",
     "name": "顺序是否影响结果",
     "text": "在计数时判断顺序是否产生不同结果；如果顺序不同但结果相同，则只算一种情况。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt38",
     "kind": "concept",
     "name": "加法交换律",
     "text": "两个数相加，交换加数的位置，和不变，即 a + b = b + a。",
     "formula": "a + b = b + a",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": [
      "math_4b_rjb_skl5"
     ]
    },
    {
     "id": "math_2a_rjb_skl19",
     "kind": "skill",
     "name": "列表法",
     "text": "用表格方式逐一列出各种可能的搭配或组合情况，便于观察是否重复或遗漏。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_2a_rjb_cpt36",
     "math_2a_rjb_cpt35"
    ],
    [
     "math_2a_rjb_cpt37",
     "math_2a_rjb_cpt35"
    ],
    [
     "math_2a_rjb_skl19",
     "math_2a_rjb_cpt35"
    ]
   ],
   "next": [
    {
     "id": "math_4b_rjb_ch3",
     "name": "运算律",
     "book": "四年级下册"
    },
    {
     "id": "math_7a_rjb_ch1",
     "name": "第一章 有理数",
     "book": "七年级上册"
    },
    {
     "id": "math_3b_rjb_ch8",
     "name": "数学广角——搭配（二）",
     "book": "三年级下册"
    }
   ]
  },
  {
   "id": "math_2a_rjb_ch9",
   "order": 9,
   "name": "总复习",
   "stages": [
    {
     "id": "math_2a_rjb_cpt39",
     "kind": "concept",
     "name": "乘法的含义",
     "text": "用几个相同加数相加可以用乘法算式表示，例如2+2+2+2+2+2+2+2=16可以写成2×8=16。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt40",
     "kind": "concept",
     "name": "乘法口诀",
     "text": "表示两个数相乘得积的基本算式，用于快速记忆和计算乘法结果。",
     "formula": "",
     "layer": 1,
     "order": 1,
     "needs": [],
     "unlocksFar": [
      "math_2b_rjb_skl7"
     ]
    },
    {
     "id": "math_2a_rjb_cpt41",
     "kind": "concept",
     "name": "角的分类",
     "text": "根据角的大小可以将角分为锐角、直角和钝角。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt42",
     "kind": "concept",
     "name": "笔算加法",
     "text": "用竖式进行两位数加法计算的方法，需要注意进位。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt43",
     "kind": "concept",
     "name": "笔算减法",
     "text": "用竖式进行两位数减法计算的方法，需要注意退位。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt1",
     "kind": "concept",
     "name": "长度单位",
     "text": "用于测量长度的标准单位体系，包括米、千米、厘米、毫米、英寸等。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": [
      "math_7a_rjb_skl18"
     ]
    },
    {
     "id": "math_2a_rjb_cpt44",
     "kind": "concept",
     "name": "时间单位",
     "text": "表示时间的单位，如时、分。",
     "formula": "",
     "layer": 1,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt45",
     "kind": "concept",
     "name": "观察物体",
     "text": "通过不同视角观察物体，理解物体在不同方向看到的形状或特征。",
     "formula": "",
     "layer": 0,
     "order": 7,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_skl20",
     "kind": "skill",
     "name": "使用竖式计算",
     "text": "将两位数加减法写成竖式，按列对齐，并进行进位或退位运算。",
     "formula": "",
     "layer": 1,
     "order": 8,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_skl21",
     "kind": "skill",
     "name": "估计与测量",
     "text": "先对长度进行估计，再使用工具测量出实际长度。",
     "formula": "",
     "layer": 0,
     "order": 9,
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
     "order": 10,
     "needs": [],
     "unlocksFar": [
      "math_1b_rjb_cpt50"
     ]
    }
   ],
   "roads": [
    [
     "math_2a_rjb_cpt39",
     "math_2a_rjb_cpt40"
    ],
    [
     "math_2a_rjb_cpt42",
     "math_2a_rjb_skl20"
    ],
    [
     "math_2a_rjb_cpt1",
     "math_2a_rjb_cpt44"
    ]
   ],
   "next": [
    {
     "id": "math_2b_rjb_ch4",
     "name": "表内除法（二）",
     "book": "二年级下册"
    },
    {
     "id": "math_7a_rjb_ch4",
     "name": "第四章 几何图形初步",
     "book": "七年级上册"
    }
   ]
  }
 ],
 "refs": {
  "math_1b_rjb_cpt50": {
   "name": "按规律填数",
   "book": "math_1b_rjb",
   "bookName": "一年级下册",
   "ch": "math_1b_rjb_ch8",
   "chName": "总复习"
  },
  "math_1b_rjb_cpt9": {
   "name": "比较多少（求差）",
   "book": "math_1b_rjb",
   "bookName": "一年级下册",
   "ch": "math_1b_rjb_ch2",
   "chName": "20以内的退位减法"
  },
  "math_2a_rjb_cpt44": {
   "name": "时间单位",
   "book": "math_2a_rjb",
   "bookName": "二年级上册",
   "ch": "math_2a_rjb_ch9",
   "chName": "总复习"
  },
  "math_2a_rjb_skl14": {
   "name": "使用乘法口诀进行快速计算",
   "book": "math_2a_rjb",
   "bookName": "二年级上册",
   "ch": "math_2a_rjb_ch5",
   "chName": "观察物体（一）"
  },
  "math_2a_rjb_skl15": {
   "name": "利用乘法口诀快速计算",
   "book": "math_2a_rjb",
   "bookName": "二年级上册",
   "ch": "math_2a_rjb_ch6",
   "chName": "表内乘法（二）"
  },
  "math_2b_rjb_skl7": {
   "name": "根据乘法口诀进行除法计算",
   "book": "math_2b_rjb",
   "bookName": "二年级下册",
   "ch": "math_2b_rjb_ch4",
   "chName": "表内除法（二）"
  },
  "math_3a_rjb_cpt11": {
   "name": "千米",
   "book": "math_3a_rjb",
   "bookName": "三年级上册",
   "ch": "math_3a_rjb_ch3",
   "chName": "测量"
  },
  "math_3a_rjb_cpt9": {
   "name": "毫米",
   "book": "math_3a_rjb",
   "bookName": "三年级上册",
   "ch": "math_3a_rjb_ch3",
   "chName": "测量"
  },
  "math_4b_rjb_skl1": {
   "name": "根据四则运算关系进行逆向求解",
   "book": "math_4b_rjb",
   "bookName": "四年级下册",
   "ch": "math_4b_rjb_ch1",
   "chName": "四则运算"
  },
  "math_4b_rjb_skl5": {
   "name": "运用运算律进行简便计算",
   "book": "math_4b_rjb",
   "bookName": "四年级下册",
   "ch": "math_4b_rjb_ch3",
   "chName": "运算律"
  },
  "math_7a_rjb_cpt67": {
   "name": "线段比较",
   "book": "math_7a_rjb",
   "bookName": "七年级上册",
   "ch": "math_7a_rjb_ch4",
   "chName": "第四章 几何图形初步"
  },
  "math_7a_rjb_cpt74": {
   "name": "角的比较",
   "book": "math_7a_rjb",
   "bookName": "七年级上册",
   "ch": "math_7a_rjb_ch4",
   "chName": "第四章 几何图形初步"
  },
  "math_7a_rjb_skl18": {
   "name": "长度测量技能",
   "book": "math_7a_rjb",
   "bookName": "七年级上册",
   "ch": "math_7a_rjb_ch4",
   "chName": "第四章 几何图形初步"
  }
 }
};
