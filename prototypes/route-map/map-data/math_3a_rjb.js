window.MAP_DATA = window.MAP_DATA || {};
window.MAP_DATA["math_3a_rjb"] = {
 "id": "math_3a_rjb",
 "name": "三年级上册",
 "subject": "数学",
 "chapters": [
  {
   "id": "math_3a_rjb_ch1",
   "order": 1,
   "name": "时、分、秒",
   "stages": [
    {
     "id": "math_3a_rjb_cpt1",
     "kind": "concept",
     "name": "秒",
     "text": "计量很短时间常用的时间单位，钟表滴答一声是1秒。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt2",
     "kind": "concept",
     "name": "分钟",
     "text": "常用的时间单位，1分钟=60秒。",
     "formula": "1分=60秒",
     "layer": 1,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt3",
     "kind": "concept",
     "name": "小时",
     "text": "时间单位，1小时=60分钟。",
     "formula": "1时=60分",
     "layer": 2,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt4",
     "kind": "concept",
     "name": "时间单位的换算",
     "text": "包括秒、分、时之间的进率换算：1分钟=60秒、1小时=60分钟。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_skl1",
     "kind": "skill",
     "name": "利用钟表读时间",
     "text": "通过观察钟面上时针、分针、秒针的位置读出时间。",
     "formula": "",
     "layer": 1,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_skl2",
     "kind": "skill",
     "name": "时间的估计",
     "text": "根据经验估计某段时间的长度，如估计30秒或1分钟。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_skl3",
     "kind": "skill",
     "name": "时间的加减计算",
     "text": "根据已知时间通过加减法求经过的时间或结束时间。",
     "formula": "",
     "layer": 2,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_3a_rjb_cpt1",
     "math_3a_rjb_cpt2"
    ],
    [
     "math_3a_rjb_cpt2",
     "math_3a_rjb_cpt3"
    ],
    [
     "math_3a_rjb_cpt1",
     "math_3a_rjb_skl1"
    ],
    [
     "math_3a_rjb_cpt2",
     "math_3a_rjb_skl3"
    ],
    [
     "math_3a_rjb_cpt4",
     "math_3a_rjb_skl3"
    ]
   ],
   "next": []
  },
  {
   "id": "math_3a_rjb_ch2",
   "order": 2,
   "name": "万以内的加法和减法（一）",
   "stages": [
    {
     "id": "math_3a_rjb_cpt5",
     "kind": "concept",
     "name": "两位数加法的口算方法",
     "text": "利用加数按十位与个位拆分，先加整十数再加个位数，完成两位数加法的口算。",
     "formula": "",
     "layer": 1,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt6",
     "kind": "concept",
     "name": "两位数减法的口算方法",
     "text": "利用被减数或减数按十位和个位拆分，先减整十数，再减个位数的方法。",
     "formula": "",
     "layer": 1,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt7",
     "kind": "concept",
     "name": "整十数加减整十数",
     "text": "对几十、几百几十的数进行整十整百计算的方法。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt8",
     "kind": "concept",
     "name": "估算",
     "text": "对加减法运算进行大致的数值判断，通过把数取整来快速估计结果。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_skl4",
     "kind": "skill",
     "name": "口算拆分法",
     "text": "把数拆分成十位与个位（或百位与十位），分步进行简单加减，再组合得出结果。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_skl5",
     "kind": "skill",
     "name": "估算策略应用",
     "text": "对数进行取整或近似判断，通过比较量级快速判断结果是否合理。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_3a_rjb_cpt7",
     "math_3a_rjb_cpt5"
    ],
    [
     "math_3a_rjb_cpt7",
     "math_3a_rjb_cpt6"
    ]
   ],
   "next": []
  },
  {
   "id": "math_3a_rjb_ch3",
   "order": 3,
   "name": "测量",
   "stages": [
    {
     "id": "math_3a_rjb_cpt9",
     "kind": "concept",
     "name": "毫米",
     "text": "用于测量较短物体长度或需要较精确测量时使用的长度单位。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt2",
     "kind": "concept",
     "name": "厘米",
     "text": "常用的较小的长度单位，通常用于测量较短的物体，符号为cm。",
     "formula": "",
     "layer": 1,
     "order": 1,
     "needs": [],
     "unlocksFar": [
      "math_2a_rjb_skl1"
     ]
    },
    {
     "id": "math_3a_rjb_cpt10",
     "kind": "concept",
     "name": "分米",
     "text": "长度单位，1分米等于10厘米。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt3",
     "kind": "concept",
     "name": "米",
     "text": "较大的长度单位，常用于测量较长的物体，符号为m。1米=100厘米。",
     "formula": "",
     "layer": 2,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt11",
     "kind": "concept",
     "name": "千米",
     "text": "用于测量较长距离的长度单位，1千米=1000米。",
     "formula": "",
     "layer": 3,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2b_rjb_cpt35",
     "kind": "concept",
     "name": "千克",
     "text": "千克是计量比较重的物品常用的质量单位，符号为kg。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": [
      "math_2b_rjb_cpt36"
     ]
    },
    {
     "id": "math_3a_rjb_cpt12",
     "kind": "concept",
     "name": "吨",
     "text": "较大的质量单位，1吨=1000千克。",
     "formula": "",
     "layer": 0,
     "order": 6,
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
     "order": 7,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_skl6",
     "kind": "skill",
     "name": "单位换算",
     "text": "根据单位之间的关系进行长度或质量单位的换算。",
     "formula": "",
     "layer": 0,
     "order": 8,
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
     "math_3a_rjb_cpt9",
     "math_2a_rjb_cpt2"
    ],
    [
     "math_2a_rjb_cpt3",
     "math_3a_rjb_cpt11"
    ]
   ],
   "next": []
  },
  {
   "id": "math_3a_rjb_ch4",
   "order": 4,
   "name": "万以内的加法和减法（二）",
   "stages": [
    {
     "id": "math_3a_rjb_cpt13",
     "kind": "concept",
     "name": "万以内加法的竖式计算",
     "text": "按照数位对齐，从个位加起，满十向前一位进1的加法计算方法。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt14",
     "kind": "concept",
     "name": "万以内减法的竖式计算",
     "text": "按照数位对齐，从个位减起，不够减向前一位退1的减法计算方法。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt15",
     "kind": "concept",
     "name": "加法验算",
     "text": "用交换加数的位置或用减法检查加法结果是否正确的方法。",
     "formula": "",
     "layer": 1,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt16",
     "kind": "concept",
     "name": "减法验算",
     "text": "用加法或用被减数减去差检查减法是否正确的方法。",
     "formula": "",
     "layer": 1,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_skl7",
     "kind": "skill",
     "name": "根据数位分析计算",
     "text": "在加减法中根据个位、十位、百位的特征判断是否需要进退位并选择合适策略。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_skl8",
     "kind": "skill",
     "name": "选择合适的计算策略解决实际问题",
     "text": "根据情境需要选择估算、笔算或口算等不同计算方式。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_3a_rjb_cpt13",
     "math_3a_rjb_cpt15"
    ],
    [
     "math_3a_rjb_cpt14",
     "math_3a_rjb_cpt16"
    ]
   ],
   "next": []
  },
  {
   "id": "math_3a_rjb_ch5",
   "order": 5,
   "name": "倍的认识",
   "stages": [
    {
     "id": "math_3a_rjb_cpt17",
     "kind": "concept",
     "name": "倍的意义",
     "text": "表示一个数量是另一个数量的多少倍，即比较两个数量之间包含与被包含的关系。通常是求“较大的数量中有几个较小的数量”。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt18",
     "kind": "concept",
     "name": "用除法求倍数",
     "text": "在已知两个数量中较大数和较小数时，用较大数除以较小数可以求出倍数。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt19",
     "kind": "concept",
     "name": "用乘法求倍量",
     "text": "已知一个数量和倍数时，用乘法求另一个数量。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_skl9",
     "kind": "skill",
     "name": "画示意图理解倍的关系",
     "text": "通过绘制简单图形或线段图，将两个数量的包含关系直观表示出来，以帮助判断和计算倍数。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_skl10",
     "kind": "skill",
     "name": "根据情境提出倍数问题",
     "text": "根据图形或具体场景，提出与倍数关系相关的数学问题。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [],
   "next": []
  },
  {
   "id": "math_3a_rjb_ch6",
   "order": 6,
   "name": "多位数乘一位数",
   "stages": [
    {
     "id": "math_3a_rjb_cpt20",
     "kind": "concept",
     "name": "多位数乘一位数",
     "text": "用一个一位数去乘多位数，从个位起依次与多位数的每一位相乘，满十进位。",
     "formula": "",
     "layer": 1,
     "order": 0,
     "needs": [],
     "unlocksFar": [
      "math_3a_rjb_cpt43"
     ]
    },
    {
     "id": "math_3a_rjb_cpt21",
     "kind": "concept",
     "name": "整十整百整千数乘一位数的口算",
     "text": "利用整十、整百、整千数末尾含有0的特点，先算有效数字部分再添0。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt22",
     "kind": "concept",
     "name": "0 的乘法特性",
     "text": "0与任何数相乘都得0。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_skl11",
     "kind": "skill",
     "name": "笔算乘法",
     "text": "按照从个位起、一位一位相乘、满十进位的规则列竖式并计算。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [
      "math_4a_rjb_cpt18"
     ],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_skl12",
     "kind": "skill",
     "name": "估算",
     "text": "将数字取近似值进行大致计算，用于判断结果范围是否合理。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_3a_rjb_cpt21",
     "math_3a_rjb_cpt20"
    ],
    [
     "math_3a_rjb_cpt22",
     "math_3a_rjb_cpt20"
    ],
    [
     "math_3a_rjb_skl11",
     "math_3a_rjb_cpt20"
    ],
    [
     "math_3a_rjb_skl12",
     "math_3a_rjb_cpt20"
    ]
   ],
   "next": [
    {
     "id": "math_3a_rjb_ch10",
     "name": "总复习",
     "book": "三年级上册"
    },
    {
     "id": "math_4a_rjb_ch4",
     "name": "三位数乘两位数",
     "book": "四年级上册"
    }
   ]
  },
  {
   "id": "math_3a_rjb_ch7",
   "order": 7,
   "name": "长方形和正方形",
   "stages": [
    {
     "id": "math_3a_rjb_cpt23",
     "kind": "concept",
     "name": "四边形",
     "text": "由4条直的边围成的封闭图形，具有4条直边和4个角。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": []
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
     "unlocksFar": [
      "math_1b_rjb_skl2"
     ]
    },
    {
     "id": "math_3a_rjb_cpt24",
     "kind": "concept",
     "name": "封闭图形",
     "text": "各边首尾相连围成的图形。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt25",
     "kind": "concept",
     "name": "周长",
     "text": "封闭图形一周的长度。",
     "formula": "",
     "layer": 1,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_skl13",
     "kind": "skill",
     "name": "测量长度",
     "text": "使用直尺等工具测量边的长度，用于计算图形的周长。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_skl14",
     "kind": "skill",
     "name": "在方格纸上画图形",
     "text": "利用方格纸根据长度要求画出长方形和正方形等图形。",
     "formula": "",
     "layer": 0,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_3a_rjb_cpt24",
     "math_3a_rjb_cpt25"
    ],
    [
     "math_3a_rjb_skl13",
     "math_3a_rjb_cpt25"
    ]
   ],
   "next": [
    {
     "id": "math_4a_rjb_ch9",
     "name": "总复习",
     "book": "四年级上册"
    },
    {
     "id": "math_8b_rjb_ch18",
     "name": "第十八章 平行四边形",
     "book": "八年级下册"
    }
   ]
  },
  {
   "id": "math_3a_rjb_ch8",
   "order": 8,
   "name": "分数的初步认识",
   "stages": [
    {
     "id": "math_3a_rjb_cpt26",
     "kind": "concept",
     "name": "分数",
     "text": "表示把一个整体平均分成若干份后，其中若干份所占的部分的数。写作 a/b。",
     "formula": "",
     "layer": 1,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt27",
     "kind": "concept",
     "name": "分子",
     "text": "分数中上面的数，表示取了几份。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt28",
     "kind": "concept",
     "name": "分母",
     "text": "分数中下面的数，表示平均分成的份数。",
     "formula": "",
     "layer": 1,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt29",
     "kind": "concept",
     "name": "同分母分数加法",
     "text": "分母相同的两个分数相加，只需要分子相加，分母不变。",
     "formula": "a/b + c/b = (a+c)/b",
     "layer": 2,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt30",
     "kind": "concept",
     "name": "同分母分数减法",
     "text": "分母相同的两个分数相减，只需要分子相减，分母不变。",
     "formula": "a/b - c/b = (a-c)/b",
     "layer": 2,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_skl15",
     "kind": "skill",
     "name": "将整体平均分",
     "text": "把一个物体或数量平均分成若干份，用以理解分母与单位“1”。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_skl16",
     "kind": "skill",
     "name": "用图形表示分数",
     "text": "通过涂色或分割图形来表示一个分数，帮助理解分子、分母的意义。",
     "formula": "",
     "layer": 0,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_skl17",
     "kind": "skill",
     "name": "根据分数求具体数量",
     "text": "已知整体数量及其某个分数部分，通过“先求1份，再乘相应份数”求具体数量。",
     "formula": "",
     "layer": 2,
     "order": 7,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_3a_rjb_cpt26",
     "math_3a_rjb_cpt29"
    ],
    [
     "math_3a_rjb_cpt26",
     "math_3a_rjb_cpt30"
    ],
    [
     "math_3a_rjb_skl15",
     "math_3a_rjb_cpt28"
    ],
    [
     "math_3a_rjb_skl16",
     "math_3a_rjb_cpt26"
    ],
    [
     "math_3a_rjb_cpt26",
     "math_3a_rjb_skl17"
    ]
   ],
   "next": [
    {
     "id": "math_7a_rjb_ch1",
     "name": "第一章 有理数",
     "book": "七年级上册"
    }
   ]
  },
  {
   "id": "math_3a_rjb_ch9",
   "order": 9,
   "name": "数学广角——集合",
   "stages": [
    {
     "id": "math_3a_rjb_cpt31",
     "kind": "concept",
     "name": "集合",
     "text": "把具有某种共同特征的对象组成的一个整体称为集合。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": [
      "math_bx1_rjb_cpt3",
      "math_bx1_rjb_cpt4"
     ]
    },
    {
     "id": "math_3a_rjb_cpt32",
     "kind": "concept",
     "name": "集合的元素",
     "text": "集合中的每一个具体对象叫做集合的元素。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt33",
     "kind": "concept",
     "name": "交集",
     "text": "由所有属于集合A且属于集合B的元素组成的集合，记作A ∩ B。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": [
      "math_bx1_rjb_cpt13"
     ]
    },
    {
     "id": "math_3a_rjb_cpt34",
     "kind": "concept",
     "name": "用图表示集合（维恩图）",
     "text": "用相交或不相交的圆圈来表示集合及其之间的关系。",
     "formula": "",
     "layer": 1,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_skl18",
     "kind": "skill",
     "name": "通过画图分析集合关系",
     "text": "用画集合图的方法找出不同集合之间的重叠部分，帮助理解交集及总体数量的计算。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_skl19",
     "kind": "skill",
     "name": "列式解决集合问题",
     "text": "根据集合关系，用加、减等算式求出总体数量或交集数量。",
     "formula": "",
     "layer": 1,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_3a_rjb_cpt31",
     "math_3a_rjb_cpt34"
    ],
    [
     "math_3a_rjb_cpt33",
     "math_3a_rjb_skl19"
    ]
   ],
   "next": [
    {
     "id": "math_bx1_rjb_ch1",
     "name": "第一章 集合与常用逻辑用语",
     "book": "必修一"
    }
   ]
  },
  {
   "id": "math_3a_rjb_ch10",
   "order": 10,
   "name": "总复习",
   "stages": [
    {
     "id": "math_3a_rjb_cpt35",
     "kind": "concept",
     "name": "分数的基本认识",
     "text": "认识几分之一，理解把整体平均分成若干份，每份表示为几分之一。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt36",
     "kind": "concept",
     "name": "同分母分数加减法",
     "text": "分子相加减，分母不变，用于计算同分母分数的加减。",
     "formula": "",
     "layer": 1,
     "order": 1,
     "needs": [],
     "unlocksFar": [
      "math_5b_rjb_cpt35"
     ]
    },
    {
     "id": "math_3a_rjb_cpt37",
     "kind": "concept",
     "name": "长方形和正方形的特征",
     "text": "认识长方形和正方形的边及特征，能区分两者形状。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt38",
     "kind": "concept",
     "name": "周长的计算",
     "text": "图形各边长度的总和。长方形周长等于（长+宽）×2，正方形周长等于边长×4。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt39",
     "kind": "concept",
     "name": "时间单位换算",
     "text": "时、分、秒之间可以按1时=60分、1分=60秒进行换算。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": [
      "math_3b_rjb_cpt32"
     ]
    },
    {
     "id": "math_3a_rjb_cpt40",
     "kind": "concept",
     "name": "长度单位换算",
     "text": "掌握米、分米、厘米、毫米之间的进率换算。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2b_rjb_cpt36",
     "kind": "concept",
     "name": "质量单位换算",
     "text": "克与千克之间的基本换算关系是1千克=1000克。",
     "formula": "1kg = 1000g",
     "layer": 0,
     "order": 6,
     "needs": [
      "math_2b_rjb_cpt34",
      "math_2b_rjb_cpt35"
     ],
     "unlocksFar": [
      "math_2b_rjb_skl17"
     ]
    },
    {
     "id": "math_3a_rjb_cpt41",
     "kind": "concept",
     "name": "多位数加减法",
     "text": "在万以内进行加减法，注意进位和退位。",
     "formula": "",
     "layer": 0,
     "order": 7,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt20",
     "kind": "concept",
     "name": "多位数乘一位数",
     "text": "用一个一位数去乘多位数，从个位起依次与多位数的每一位相乘，满十进位。",
     "formula": "",
     "layer": 0,
     "order": 8,
     "needs": [
      "math_3a_rjb_cpt21",
      "math_3a_rjb_cpt22",
      "math_3a_rjb_skl11",
      "math_3a_rjb_skl12"
     ],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt42",
     "kind": "concept",
     "name": "倍数关系",
     "text": "描述一个量是另一个量的几倍。",
     "formula": "",
     "layer": 0,
     "order": 9,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_cpt43",
     "kind": "concept",
     "name": "简单的实际问题建模",
     "text": "用加、减、乘等数学知识解决生活中的数量关系问题。",
     "formula": "",
     "layer": 1,
     "order": 10,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_skl20",
     "kind": "skill",
     "name": "数形结合",
     "text": "通过将代数数量与图形性质结合，辅助理解圆、弧、扇形及其公式的推导。",
     "formula": "",
     "layer": 0,
     "order": 11,
     "needs": [],
     "unlocksFar": [
      "math_9a_rjb_cpt68"
     ]
    },
    {
     "id": "math_3a_rjb_skl21",
     "kind": "skill",
     "name": "估算能力",
     "text": "在计算前对结果进行合理的估计，用于快速判断量的大小及答案范围。",
     "formula": "",
     "layer": 0,
     "order": 12,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_3a_rjb_cpt35",
     "math_3a_rjb_cpt36"
    ],
    [
     "math_3a_rjb_cpt40",
     "math_3a_rjb_cpt43"
    ],
    [
     "math_3a_rjb_cpt41",
     "math_3a_rjb_cpt43"
    ],
    [
     "math_3a_rjb_cpt20",
     "math_3a_rjb_cpt43"
    ]
   ],
   "next": [
    {
     "id": "math_3b_rjb_ch6",
     "name": "年、月、日",
     "book": "三年级下册"
    },
    {
     "id": "math_5b_rjb_ch6",
     "name": "分数的加法和减法",
     "book": "五年级下册"
    },
    {
     "id": "math_9a_rjb_ch24",
     "name": "第二十四章 圆",
     "book": "九年级上册"
    },
    {
     "id": "math_xzxbx1_rjb_ch3",
     "name": "第三章 圆锥曲线的方程",
     "book": "选择性必修一"
    }
   ]
  }
 ],
 "refs": {
  "math_1b_rjb_skl2": {
   "name": "图形分解能力",
   "book": "math_1b_rjb",
   "bookName": "一年级下册",
   "ch": "math_1b_rjb_ch1",
   "chName": "认识图形（二）"
  },
  "math_2a_rjb_skl1": {
   "name": "使用尺子测量长度",
   "book": "math_2a_rjb",
   "bookName": "二年级上册",
   "ch": "math_2a_rjb_ch1",
   "chName": "长度单位"
  },
  "math_2b_rjb_cpt34": {
   "name": "克",
   "book": "math_2b_rjb",
   "bookName": "二年级下册",
   "ch": "math_2b_rjb_ch8",
   "chName": "克和千克"
  },
  "math_2b_rjb_cpt35": {
   "name": "千克",
   "book": "math_2b_rjb",
   "bookName": "二年级下册",
   "ch": "math_2b_rjb_ch8",
   "chName": "克和千克"
  },
  "math_2b_rjb_cpt36": {
   "name": "质量单位换算",
   "book": "math_2b_rjb",
   "bookName": "二年级下册",
   "ch": "math_2b_rjb_ch8",
   "chName": "克和千克"
  },
  "math_2b_rjb_skl17": {
   "name": "比较质量",
   "book": "math_2b_rjb",
   "bookName": "二年级下册",
   "ch": "math_2b_rjb_ch8",
   "chName": "克和千克"
  },
  "math_3a_rjb_cpt21": {
   "name": "整十整百整千数乘一位数的口算",
   "book": "math_3a_rjb",
   "bookName": "三年级上册",
   "ch": "math_3a_rjb_ch6",
   "chName": "多位数乘一位数"
  },
  "math_3a_rjb_cpt22": {
   "name": "0 的乘法特性",
   "book": "math_3a_rjb",
   "bookName": "三年级上册",
   "ch": "math_3a_rjb_ch6",
   "chName": "多位数乘一位数"
  },
  "math_3a_rjb_cpt43": {
   "name": "简单的实际问题建模",
   "book": "math_3a_rjb",
   "bookName": "三年级上册",
   "ch": "math_3a_rjb_ch10",
   "chName": "总复习"
  },
  "math_3a_rjb_skl11": {
   "name": "笔算乘法",
   "book": "math_3a_rjb",
   "bookName": "三年级上册",
   "ch": "math_3a_rjb_ch6",
   "chName": "多位数乘一位数"
  },
  "math_3a_rjb_skl12": {
   "name": "估算",
   "book": "math_3a_rjb",
   "bookName": "三年级上册",
   "ch": "math_3a_rjb_ch6",
   "chName": "多位数乘一位数"
  },
  "math_3b_rjb_cpt32": {
   "name": "时间间隔计算",
   "book": "math_3b_rjb",
   "bookName": "三年级下册",
   "ch": "math_3b_rjb_ch6",
   "chName": "年、月、日"
  },
  "math_4a_rjb_cpt18": {
   "name": "三位数乘两位数的笔算",
   "book": "math_4a_rjb",
   "bookName": "四年级上册",
   "ch": "math_4a_rjb_ch4",
   "chName": "三位数乘两位数"
  },
  "math_5b_rjb_cpt35": {
   "name": "异分母分数加减法",
   "book": "math_5b_rjb",
   "bookName": "五年级下册",
   "ch": "math_5b_rjb_ch6",
   "chName": "分数的加法和减法"
  },
  "math_9a_rjb_cpt68": {
   "name": "扇形面积",
   "book": "math_9a_rjb",
   "bookName": "九年级上册",
   "ch": "math_9a_rjb_ch24",
   "chName": "第二十四章 圆"
  },
  "math_bx1_rjb_cpt13": {
   "name": "基数的加法公式",
   "book": "math_bx1_rjb",
   "bookName": "必修一",
   "ch": "math_bx1_rjb_ch1",
   "chName": "第一章 集合与常用逻辑用语"
  },
  "math_bx1_rjb_cpt3": {
   "name": "列举法",
   "book": "math_bx1_rjb",
   "bookName": "必修一",
   "ch": "math_bx1_rjb_ch1",
   "chName": "第一章 集合与常用逻辑用语"
  },
  "math_bx1_rjb_cpt4": {
   "name": "描述法",
   "book": "math_bx1_rjb",
   "bookName": "必修一",
   "ch": "math_bx1_rjb_ch1",
   "chName": "第一章 集合与常用逻辑用语"
  }
 }
};
