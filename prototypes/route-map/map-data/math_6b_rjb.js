window.MAP_DATA = window.MAP_DATA || {};
window.MAP_DATA["math_6b_rjb"] = {
 "id": "math_6b_rjb",
 "name": "六年级下册",
 "subject": "数学",
 "chapters": [
  {
   "id": "math_6b_rjb_ch1",
   "order": 1,
   "name": "负数",
   "stages": [
    {
     "id": "math_6b_rjb_cpt1",
     "kind": "concept",
     "name": "正数与负数",
     "text": "用“+”表示的数是正数（一般省略“+”），用“-”表示的数是负数。0既不是正数，也不是负数。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt2",
     "kind": "concept",
     "name": "相反意义的量的表示",
     "text": "表示相反意义的量（如零上与零下温度、收入与支出、向东与向西等），可以分别用正数和负数表示。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt3",
     "kind": "concept",
     "name": "温度的正负表示法",
     "text": "比0℃高的温度用正数表示，比0℃低的温度用负数表示。0℃是冰水混合物在标准大气压下的温度。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt4",
     "kind": "concept",
     "name": "数轴上正数和负数的位置",
     "text": "在带箭头的直线上，0右边的数是正数，0左边的数是负数。",
     "formula": "",
     "layer": 1,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt5",
     "kind": "concept",
     "name": "负数的读法",
     "text": "负数读作“负××”，如-3读作负三，-3/8读作负八分之三。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_skl1",
     "kind": "skill",
     "name": "根据情境判断正负方向",
     "text": "根据实际情境中量的相反意义确定正方向与负方向，如向东为正、向西为负；收入为正、支出为负。",
     "formula": "",
     "layer": 1,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_skl2",
     "kind": "skill",
     "name": "在数轴上定位数",
     "text": "将给定的正数或负数正确标注在数轴对应的位置。",
     "formula": "",
     "layer": 2,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_6b_rjb_cpt1",
     "math_6b_rjb_cpt4"
    ],
    [
     "math_6b_rjb_cpt2",
     "math_6b_rjb_skl1"
    ],
    [
     "math_6b_rjb_cpt4",
     "math_6b_rjb_skl2"
    ]
   ],
   "next": []
  },
  {
   "id": "math_6b_rjb_ch2",
   "order": 2,
   "name": "百分数（二）",
   "stages": [
    {
     "id": "math_6b_rjb_cpt6",
     "kind": "concept",
     "name": "折扣",
     "text": "折扣表示按原价的百分之几十出售，如“九折”表示按原价的90%出售。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt7",
     "kind": "concept",
     "name": "成数",
     "text": "成数表示一个数是另一个数的十分之几，如“一成”表示10%。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt8",
     "kind": "concept",
     "name": "税率",
     "text": "税率是应纳税额与应纳税收入部分的比率。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt9",
     "kind": "concept",
     "name": "利率",
     "text": "利率是单位时间内利息与本金的比率。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt10",
     "kind": "concept",
     "name": "利息",
     "text": "利息是存入银行的本金在一定时间后增加的金额，计算公式为：利息=本金×利率×存期。",
     "formula": "",
     "layer": 1,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_skl3",
     "kind": "skill",
     "name": "应用百分数解决实际问题",
     "text": "在生活情境中用百分数表示变化、计算折扣、税费、利息等，并能根据题意建立表达式求解。",
     "formula": "",
     "layer": 1,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_6b_rjb_cpt9",
     "math_6b_rjb_cpt10"
    ],
    [
     "math_6b_rjb_cpt6",
     "math_6b_rjb_skl3"
    ],
    [
     "math_6b_rjb_cpt8",
     "math_6b_rjb_skl3"
    ]
   ],
   "next": []
  },
  {
   "id": "math_6b_rjb_ch3",
   "order": 3,
   "name": "圆柱与圆锥",
   "stages": [
    {
     "id": "math_1a_rjb_cpt16",
     "kind": "concept",
     "name": "圆柱",
     "text": "由两个相等的圆形底面和一个曲面围成的立体图形，底面圆心之间的距离叫作高。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt11",
     "kind": "concept",
     "name": "圆柱的侧面展开图",
     "text": "将圆柱的侧面沿高剪开并展开得到一个长方形，其长等于圆柱底面周长，宽等于圆柱高。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt12",
     "kind": "concept",
     "name": "圆柱侧面积",
     "text": "圆柱侧面展开后形成的长方形的面积，等于底面周长乘高。",
     "formula": "侧面积=2πrh",
     "layer": 1,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt13",
     "kind": "concept",
     "name": "圆柱表面积",
     "text": "圆柱的侧面积与两个底面积之和。",
     "formula": "表面积=2πrh+2πr²",
     "layer": 2,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt14",
     "kind": "concept",
     "name": "圆柱体积",
     "text": "圆柱的底面积与高的乘积。",
     "formula": "V=Sh=πr²h",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt15",
     "kind": "concept",
     "name": "圆锥",
     "text": "由一个圆形底面和一个侧面组成的立体图形，从顶点到底面圆心的距离为高。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt16",
     "kind": "concept",
     "name": "圆锥体积",
     "text": "圆锥的体积等于与其等底等高的圆柱体积的三分之一。",
     "formula": "V=1/3·Sh=1/3πr²h",
     "layer": 1,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_skl4",
     "kind": "skill",
     "name": "通过展开理解立体图形",
     "text": "将立体图形展开为平面图形，以理解其表面结构与面积关系。",
     "formula": "",
     "layer": 0,
     "order": 7,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_skl5",
     "kind": "skill",
     "name": "转化求体积",
     "text": "将复杂或不规则的立体图形转化为规则图形，通过体积不变性求解体积。",
     "formula": "",
     "layer": 0,
     "order": 8,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_6b_rjb_cpt11",
     "math_6b_rjb_cpt12"
    ],
    [
     "math_6b_rjb_cpt12",
     "math_6b_rjb_cpt13"
    ],
    [
     "math_6b_rjb_cpt14",
     "math_6b_rjb_cpt16"
    ]
   ],
   "next": [
    {
     "id": "math_bx2_rjb_ch8",
     "name": "第八章 立体几何初步",
     "book": "必修二"
    }
   ]
  },
  {
   "id": "math_6b_rjb_ch4",
   "order": 4,
   "name": "比例",
   "stages": [
    {
     "id": "math_6b_rjb_cpt17",
     "kind": "concept",
     "name": "比例",
     "text": "表示两个比相等的式子叫作比例，可写成 a:b = c:d 或 a/b = c/d。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt18",
     "kind": "concept",
     "name": "比例的项、内项和外项",
     "text": "组成比例的四个数叫比例的项，两端的两项是外项，中间的两项是内项。",
     "formula": "",
     "layer": 1,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt19",
     "kind": "concept",
     "name": "比例的基本性质",
     "text": "在比例 a:b = c:d 中，外项的积等于内项的积，即 ad = bc。",
     "formula": "ad = bc",
     "layer": 1,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt20",
     "kind": "concept",
     "name": "解比例",
     "text": "根据比例的基本性质，用已知的三项求比例中的未知项。",
     "formula": "",
     "layer": 2,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt21",
     "kind": "concept",
     "name": "正比例",
     "text": "两种相关联的量，相对应的两个数的比值一定，称为正比例关系。",
     "formula": "y/x = k",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt22",
     "kind": "concept",
     "name": "反比例",
     "text": "两种相关联的量，相对应的两个数的乘积一定，称为反比例关系。",
     "formula": "xy = k",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6a_rjb_cpt7",
     "kind": "concept",
     "name": "比例尺",
     "text": "表示图上距离与实际距离的比值，如“1cm表示100km”，用于根据图上距离推算实际距离。",
     "formula": "",
     "layer": 1,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_skl6",
     "kind": "skill",
     "name": "根据比例解实际问题",
     "text": "识别题中不变量，建立正比例或反比例关系，用解比例方法求未知量。",
     "formula": "",
     "layer": 1,
     "order": 7,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_skl7",
     "kind": "skill",
     "name": "将情境转换为比例表达",
     "text": "从文字叙述中提取量与量的关系，写出对应的比例形式。",
     "formula": "",
     "layer": 0,
     "order": 8,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_6b_rjb_cpt17",
     "math_6b_rjb_cpt18"
    ],
    [
     "math_6b_rjb_cpt17",
     "math_6b_rjb_cpt19"
    ],
    [
     "math_6b_rjb_cpt19",
     "math_6b_rjb_cpt20"
    ],
    [
     "math_6b_rjb_cpt17",
     "math_6a_rjb_cpt7"
    ],
    [
     "math_6b_rjb_cpt21",
     "math_6b_rjb_skl6"
    ],
    [
     "math_6b_rjb_cpt22",
     "math_6b_rjb_skl6"
    ]
   ],
   "next": []
  },
  {
   "id": "math_6b_rjb_ch5",
   "order": 5,
   "name": "数学广角——鸽巢问题",
   "stages": [
    {
     "id": "math_6b_rjb_cpt23",
     "kind": "concept",
     "name": "抽屉原理",
     "text": "如果把 n+1 个或更多的对象放入 n 个抽屉中，那么至少有一个抽屉中包含不少于 2 个对象。",
     "formula": "",
     "layer": 1,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt24",
     "kind": "concept",
     "name": "抽屉原理的推广形式",
     "text": "如果将 m 个对象放入 n 个抽屉中，则至少有一个抽屉中包含不少于 ⌈m/n⌉ 个对象。",
     "formula": "",
     "layer": 1,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_skl8",
     "kind": "skill",
     "name": "用极端思维分析数量分配",
     "text": "通过假设每个分类容器所能容纳的最大数量，推断在超出该数量时必然出现的重叠情况。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_skl9",
     "kind": "skill",
     "name": "用平均分配判断最少重叠量",
     "text": "通过 m÷n 的商和余数估计某一类别中至少出现的数量，从而应用抽屉原理。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_6b_rjb_skl8",
     "math_6b_rjb_cpt23"
    ],
    [
     "math_6b_rjb_skl9",
     "math_6b_rjb_cpt24"
    ]
   ],
   "next": []
  },
  {
   "id": "math_6b_rjb_ch6",
   "order": 6,
   "name": "整理和复习",
   "stages": [
    {
     "id": "math_1b_rjb_cpt16",
     "kind": "concept",
     "name": "十进制计数法",
     "text": "以十为进位单位的计数方法，数位从右向左按个位、十位、百位等顺序排列，每相邻数位之间的进率是10。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": [
      "math_1b_rjb_cpt17"
     ]
    },
    {
     "id": "math_6b_rjb_cpt25",
     "kind": "concept",
     "name": "数位与计数单位",
     "text": "数位表示数字在数中的位置，计数单位表示该数位所代表的单位，如个位的计数单位是一，十位的计数单位是十。",
     "formula": "",
     "layer": 1,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt26",
     "kind": "concept",
     "name": "因数与倍数",
     "text": "如果a÷b=c（a、b、c均为整数且b≠0），则b和c是a的因数，a是b和c的倍数。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt27",
     "kind": "concept",
     "name": "分数、小数、百分数的互化",
     "text": "分数、小数、百分数可相互转化，用于统一度量同一数量。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2b_rjb_cpt19",
     "kind": "concept",
     "name": "四则混合运算顺序",
     "text": "在没有括号的算式里，如果同时含有乘、除和加、减，要先算乘除，再算加减。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [
      "math_2b_rjb_cpt17",
      "math_2b_rjb_cpt18"
     ],
     "unlocksFar": [
      "math_2b_rjb_cpt20"
     ]
    },
    {
     "id": "math_6b_rjb_cpt28",
     "kind": "concept",
     "name": "运算律",
     "text": "包括加法交换律、加法结合律、乘法交换律、乘法结合律、乘法分配律，用于简化计算。",
     "formula": "",
     "layer": 1,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_5a_rjb_cpt24",
     "kind": "concept",
     "name": "方程",
     "text": "含有未知数的等式，由已知数与用字母表示的未知数组成，表达数量之间的相等关系。",
     "formula": "",
     "layer": 2,
     "order": 6,
     "needs": [
      "math_5a_rjb_cpt21",
      "math_7a_rjb_cpt44"
     ],
     "unlocksFar": [
      "math_7a_rjb_cpt41"
     ]
    },
    {
     "id": "math_6b_rjb_cpt29",
     "kind": "concept",
     "name": "比和比例",
     "text": "比表示两个数的相除关系，比例表示两个比相等的关系。",
     "formula": "",
     "layer": 1,
     "order": 7,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt30",
     "kind": "concept",
     "name": "正比例与反比例",
     "text": "两个量同时增大或减小且成固定比值是正比例，一个量增大另一个按一定规律减小是反比例。",
     "formula": "",
     "layer": 0,
     "order": 8,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt31",
     "kind": "concept",
     "name": "周长与面积",
     "text": "周长是图形各边长的总和，面积是图形所占平面区域的大小。",
     "formula": "",
     "layer": 0,
     "order": 9,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt32",
     "kind": "concept",
     "name": "立体图形的表面积与体积",
     "text": "立体图形的表面积是各面的面积之和，体积表示其所占空间的大小。",
     "formula": "",
     "layer": 0,
     "order": 10,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt33",
     "kind": "concept",
     "name": "轴对称、平移、旋转",
     "text": "轴对称、平移、旋转属于保持图形形状和大小不变的图形运动。",
     "formula": "",
     "layer": 0,
     "order": 11,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt34",
     "kind": "concept",
     "name": "统计图与数据分析",
     "text": "通过统计表、条形图、折线图、扇形图等展示数据，并进行比较、分析和推断。",
     "formula": "",
     "layer": 0,
     "order": 12,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_6b_rjb_cpt35",
     "kind": "concept",
     "name": "平均数、众数、可能性",
     "text": "平均数是反映数据集中趋势的量，众数为数据出现最多的值，可能性用于描述事件发生的可能程度。",
     "formula": "",
     "layer": 0,
     "order": 13,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_1b_rjb_cpt16",
     "math_6b_rjb_cpt25"
    ],
    [
     "math_6b_rjb_cpt26",
     "math_6b_rjb_cpt29"
    ],
    [
     "math_2b_rjb_cpt19",
     "math_6b_rjb_cpt28"
    ],
    [
     "math_6b_rjb_cpt28",
     "math_5a_rjb_cpt24"
    ],
    [
     "math_6b_rjb_cpt33",
     "math_6b_rjb_cpt25"
    ]
   ],
   "next": [
    {
     "id": "math_7a_rjb_ch3",
     "name": "第三章 一元一次方程",
     "book": "七年级上册"
    }
   ]
  }
 ],
 "refs": {
  "math_1b_rjb_cpt17": {
   "name": "数的读法和写法",
   "book": "math_1b_rjb",
   "bookName": "一年级下册",
   "ch": "math_1b_rjb_ch4",
   "chName": "100以内数的认识"
  },
  "math_2b_rjb_cpt17": {
   "name": "加减法的运算顺序",
   "book": "math_2b_rjb",
   "bookName": "二年级下册",
   "ch": "math_2b_rjb_ch5",
   "chName": "混合运算"
  },
  "math_2b_rjb_cpt18": {
   "name": "乘除法的运算顺序",
   "book": "math_2b_rjb",
   "bookName": "二年级下册",
   "ch": "math_2b_rjb_ch5",
   "chName": "混合运算"
  },
  "math_2b_rjb_cpt20": {
   "name": "括号的作用",
   "book": "math_2b_rjb",
   "bookName": "二年级下册",
   "ch": "math_2b_rjb_ch5",
   "chName": "混合运算"
  },
  "math_5a_rjb_cpt21": {
   "name": "用字母表示数",
   "book": "math_5a_rjb",
   "bookName": "五年级上册",
   "ch": "math_5a_rjb_ch5",
   "chName": "简易方程"
  },
  "math_7a_rjb_cpt41": {
   "name": "一元一次方程",
   "book": "math_7a_rjb",
   "bookName": "七年级上册",
   "ch": "math_7a_rjb_ch3",
   "chName": "第三章 一元一次方程"
  },
  "math_7a_rjb_cpt44": {
   "name": "等式",
   "book": "math_7a_rjb",
   "bookName": "七年级上册",
   "ch": "math_7a_rjb_ch3",
   "chName": "第三章 一元一次方程"
  }
 }
};
