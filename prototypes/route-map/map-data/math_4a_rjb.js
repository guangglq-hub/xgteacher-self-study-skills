window.MAP_DATA = window.MAP_DATA || {};
window.MAP_DATA["math_4a_rjb"] = {
 "id": "math_4a_rjb",
 "name": "四年级上册",
 "subject": "数学",
 "chapters": [
  {
   "id": "math_4a_rjb_ch1",
   "order": 1,
   "name": "大数的认识",
   "stages": [
    {
     "id": "math_4a_rjb_cpt1",
     "kind": "concept",
     "name": "计数单位",
     "text": "表示数量大小的基本单位，包括个、十、百、千、万、亿等，相邻两个计数单位之间的进率是10。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt2",
     "kind": "concept",
     "name": "数位",
     "text": "在数字中，各计数单位按一定顺序排列的位置称为数位，如个位、十位、百位、千位等。",
     "formula": "",
     "layer": 1,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt3",
     "kind": "concept",
     "name": "数级",
     "text": "多位数按照万、亿等分成的等级，每级含有四个数位（千、百、十、个）。",
     "formula": "",
     "layer": 2,
     "order": 2,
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
     "order": 3,
     "needs": [],
     "unlocksFar": [
      "math_1b_rjb_cpt17",
      "math_6b_rjb_cpt25"
     ]
    },
    {
     "id": "math_4a_rjb_cpt4",
     "kind": "concept",
     "name": "多位数的读法",
     "text": "读多位数时，从高位到低位按数级依次读，每级按个级的读法读，万级末尾加“万”、亿级末尾加“亿”。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt5",
     "kind": "concept",
     "name": "多位数的写法",
     "text": "写多位数时先确定数级，再填写各数位，哪个数位上没有单位就写0。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt6",
     "kind": "concept",
     "name": "比较数的大小",
     "text": "比较多位数时先比位数，位数相同则从最高位开始逐位比较。",
     "formula": "",
     "layer": 1,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt7",
     "kind": "concept",
     "name": "四舍五入",
     "text": "求近似数的方法：看被省略部分最高位数字，小于5舍去，等于或大于5则进一。",
     "formula": "",
     "layer": 0,
     "order": 7,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_skl1",
     "kind": "skill",
     "name": "分级读数法",
     "text": "将多位数按个级、万级、亿级进行分级，再逐级阅读，有助于准确快速读数。",
     "formula": "",
     "layer": 3,
     "order": 8,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_skl2",
     "kind": "skill",
     "name": "分级写数法",
     "text": "将需要写的多位数先按数级分结构，再依次填写各数位，确保写法正确。",
     "formula": "",
     "layer": 3,
     "order": 9,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_4a_rjb_cpt1",
     "math_4a_rjb_cpt2"
    ],
    [
     "math_4a_rjb_cpt2",
     "math_4a_rjb_cpt3"
    ],
    [
     "math_4a_rjb_cpt3",
     "math_4a_rjb_skl1"
    ],
    [
     "math_4a_rjb_cpt3",
     "math_4a_rjb_skl2"
    ],
    [
     "math_4a_rjb_cpt4",
     "math_4a_rjb_cpt6"
    ],
    [
     "math_4a_rjb_cpt7",
     "math_4a_rjb_cpt6"
    ]
   ],
   "next": [
    {
     "id": "math_6b_rjb_ch6",
     "name": "整理和复习",
     "book": "六年级下册"
    }
   ]
  },
  {
   "id": "math_4a_rjb_ch2",
   "order": 2,
   "name": "公顷和平方千米",
   "stages": [
    {
     "id": "math_4a_rjb_cpt8",
     "kind": "concept",
     "name": "公顷",
     "text": "公顷是常用来计量较大土地面积的单位，等于10000平方米。",
     "formula": "1公顷 = 10000平方米",
     "layer": 1,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt9",
     "kind": "concept",
     "name": "平方千米",
     "text": "平方千米是计量更大面积（如国家、省区面积）常用的单位，等于100公顷或1000000平方米。",
     "formula": "1平方千米 = 100公顷 = 1000000平方米",
     "layer": 1,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt10",
     "kind": "concept",
     "name": "面积单位换算",
     "text": "不同面积单位之间的换算，如公顷与平方米、平方千米与公顷之间的换算。",
     "formula": "",
     "layer": 1,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3b_rjb_cpt19",
     "kind": "concept",
     "name": "面积",
     "text": "表示物体或区域在平面上所占的大小，如土地面积、场地面积等。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": [
      "math_3b_rjb_cpt25"
     ]
    },
    {
     "id": "math_4a_rjb_cpt11",
     "kind": "concept",
     "name": "亩",
     "text": "中国传统的土地面积单位，约等于667平方米，目前不是法定计量单位。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_skl3",
     "kind": "skill",
     "name": "面积单位换算方法",
     "text": "根据单位间的倍数关系进行换算，如平方千米、公顷、平方米之间的换算。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_3b_rjb_cpt19",
     "math_4a_rjb_cpt8"
    ],
    [
     "math_3b_rjb_cpt19",
     "math_4a_rjb_cpt9"
    ],
    [
     "math_4a_rjb_skl3",
     "math_4a_rjb_cpt10"
    ]
   ],
   "next": []
  },
  {
   "id": "math_4a_rjb_ch3",
   "order": 3,
   "name": "角的度量",
   "stages": [
    {
     "id": "math_2a_rjb_cpt4",
     "kind": "concept",
     "name": "线段",
     "text": "由两个端点确定、具有固定长度的线，是直线的一部分。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": [
      "math_2a_rjb_skl1",
      "math_7a_rjb_cpt67"
     ]
    },
    {
     "id": "math_4a_rjb_cpt12",
     "kind": "concept",
     "name": "直线",
     "text": "把线段向两端无限延伸得到的图形，没有端点，是无限长的。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": [
      "math_7a_rjb_cpt65"
     ]
    },
    {
     "id": "math_4a_rjb_cpt13",
     "kind": "concept",
     "name": "射线",
     "text": "从一个端点开始向一方向无限延伸的线，是直线的一部分。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt9",
     "kind": "concept",
     "name": "角",
     "text": "有公共端点的两条射线组成的图形叫做角，这个公共端点是角的顶点，这两条射线是角的两条边。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [
      "math_2a_rjb_skl6"
     ],
     "unlocksFar": [
      "math_7a_rjb_cpt74"
     ]
    },
    {
     "id": "math_4a_rjb_cpt14",
     "kind": "concept",
     "name": "度（角的单位）",
     "text": "将圆平均分成360份，其中1份所对的角为1度。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt15",
     "kind": "concept",
     "name": "量角器",
     "text": "把半圆分成180等份制成的测量角大小的工具。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt12",
     "kind": "concept",
     "name": "直角",
     "text": "与三角尺上直角一样大的角。",
     "formula": "",
     "layer": 0,
     "order": 6,
     "needs": [
      "math_2a_rjb_skl7",
      "math_2a_rjb_skl8"
     ],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt13",
     "kind": "concept",
     "name": "锐角",
     "text": "小于90度的角。",
     "formula": "",
     "layer": 1,
     "order": 7,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_2a_rjb_cpt14",
     "kind": "concept",
     "name": "钝角",
     "text": "大于90度而小于180度的角。",
     "formula": "",
     "layer": 1,
     "order": 8,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt16",
     "kind": "concept",
     "name": "平角",
     "text": "度数为180度的角，由射线旋转半周形成。",
     "formula": "",
     "layer": 0,
     "order": 9,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt17",
     "kind": "concept",
     "name": "周角",
     "text": "度数为360度的角，由射线旋转一周形成。",
     "formula": "",
     "layer": 0,
     "order": 10,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_skl4",
     "kind": "skill",
     "name": "用量角器测量角",
     "text": "将量角器中心与角的顶点重合，0度刻度线与角的一条边重合，读取另一边所对应的刻度。",
     "formula": "",
     "layer": 1,
     "order": 11,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_skl5",
     "kind": "skill",
     "name": "用量角器画角",
     "text": "画一条射线，使量角器中心对准端点，根据给定度数点下标记，再画一条经过标记点的射线。",
     "formula": "",
     "layer": 2,
     "order": 12,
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
     "math_4a_rjb_cpt14",
     "math_4a_rjb_skl4"
    ],
    [
     "math_4a_rjb_skl4",
     "math_4a_rjb_skl5"
    ]
   ],
   "next": [
    {
     "id": "math_7a_rjb_ch4",
     "name": "第四章 几何图形初步",
     "book": "七年级上册"
    }
   ]
  },
  {
   "id": "math_4a_rjb_ch4",
   "order": 4,
   "name": "三位数乘两位数",
   "stages": [
    {
     "id": "math_4a_rjb_cpt18",
     "kind": "concept",
     "name": "三位数乘两位数的笔算",
     "text": "按照个位对齐、从右向左逐位相乘并处理进位，再将部分积相加得到最终乘积的计算方法。",
     "formula": "",
     "layer": 1,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3b_rjb_cpt15",
     "kind": "concept",
     "name": "整十数乘法",
     "text": "一个因数是整十数（如20、30、40等）的乘法，可以先把非整十数部分相乘，再在积的末尾添相应个数的0。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [],
     "unlocksFar": [
      "math_3b_rjb_cpt14"
     ]
    },
    {
     "id": "math_4a_rjb_cpt19",
     "kind": "concept",
     "name": "积的变化规律",
     "text": "一个因数不变，另一个因数乘或除以几（0除外），积也相应乘或除以几。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt20",
     "kind": "concept",
     "name": "单价×数量=总价",
     "text": "已知单价和数量，可以通过乘法求得总价的数量关系。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt21",
     "kind": "concept",
     "name": "速度×时间=路程",
     "text": "已知速度与时间，可通过乘法求路程的数量关系。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3a_rjb_skl11",
     "kind": "skill",
     "name": "笔算乘法",
     "text": "按照从个位起、一位一位相乘、满十进位的规则列竖式并计算。",
     "formula": "",
     "layer": 2,
     "order": 5,
     "needs": [],
     "unlocksFar": [
      "math_3a_rjb_cpt20"
     ]
    },
    {
     "id": "math_4a_rjb_skl6",
     "kind": "skill",
     "name": "运用数量关系解决实际问题",
     "text": "根据题目场景选择适当数量关系（如单价×数量，总价÷单价，速度×时间）求解问题的能力。",
     "formula": "",
     "layer": 0,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_3b_rjb_cpt15",
     "math_4a_rjb_cpt18"
    ],
    [
     "math_4a_rjb_cpt18",
     "math_3a_rjb_skl11"
    ]
   ],
   "next": []
  },
  {
   "id": "math_4a_rjb_ch5",
   "order": 5,
   "name": "平行四边形和梯形",
   "stages": [
    {
     "id": "math_4a_rjb_cpt22",
     "kind": "concept",
     "name": "平行线",
     "text": "在同一平面内，两条不重合且不相交的直线叫做平行线。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt23",
     "kind": "concept",
     "name": "垂直",
     "text": "两条直线相交所成的四个角中任意一个为90°时，这两条直线互相垂直。",
     "formula": "",
     "layer": 0,
     "order": 1,
     "needs": [
      "math_7b_rjb_cpt1"
     ],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt24",
     "kind": "concept",
     "name": "垂足",
     "text": "两条互相垂直的直线的交点叫作垂足。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt25",
     "kind": "concept",
     "name": "点到直线的距离",
     "text": "从直线外一点到这条直线所作的垂线段的长度。",
     "formula": "",
     "layer": 0,
     "order": 3,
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
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt26",
     "kind": "concept",
     "name": "平行四边形的高",
     "text": "从平行四边形一条边上的一点向对边引的垂线段。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt27",
     "kind": "concept",
     "name": "平行四边形的底",
     "text": "垂足所在的那一条边叫作平行四边形的底。",
     "formula": "",
     "layer": 0,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt28",
     "kind": "concept",
     "name": "梯形",
     "text": "只有一组对边平行的四边形叫作梯形。",
     "formula": "",
     "layer": 0,
     "order": 7,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt29",
     "kind": "concept",
     "name": "等腰梯形",
     "text": "两腰相等的梯形叫作等腰梯形。",
     "formula": "",
     "layer": 0,
     "order": 8,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt30",
     "kind": "concept",
     "name": "直角梯形",
     "text": "有一个角是直角的梯形叫作直角梯形。",
     "formula": "",
     "layer": 0,
     "order": 9,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_skl7",
     "kind": "skill",
     "name": "画垂线",
     "text": "利用三角尺或其他工具，过直线上一点或直线外一点画一条与该直线垂直的直线。",
     "formula": "",
     "layer": 1,
     "order": 10,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_skl8",
     "kind": "skill",
     "name": "画平行线",
     "text": "利用三角尺或平行尺画出与已知直线平行的直线。",
     "formula": "",
     "layer": 1,
     "order": 11,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_skl9",
     "kind": "skill",
     "name": "画长方形或正方形",
     "text": "根据长和宽（或边长）画出互相垂直的边，构成长方形或正方形。",
     "formula": "",
     "layer": 0,
     "order": 12,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_4a_rjb_cpt23",
     "math_4a_rjb_skl7"
    ],
    [
     "math_4a_rjb_cpt22",
     "math_4a_rjb_skl8"
    ]
   ],
   "next": [
    {
     "id": "math_7b_rjb_ch5",
     "name": "第五章 相交线与平行线",
     "book": "七年级下册"
    },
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
   "id": "math_4a_rjb_ch6",
   "order": 6,
   "name": "除数是两位数的除法",
   "stages": [
    {
     "id": "math_4a_rjb_cpt31",
     "kind": "concept",
     "name": "除数是两位数的除法",
     "text": "用两位数作除数进行整数除法的计算方法，包括口算、笔算及试商技巧。",
     "formula": "",
     "layer": 2,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt32",
     "kind": "concept",
     "name": "试商",
     "text": "根据除数和被除数的大小关系，估计商的大小并写在相应数位上的方法。",
     "formula": "",
     "layer": 1,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt33",
     "kind": "concept",
     "name": "四舍五入试商法",
     "text": "把除数看作与它最接近的整十数，通过四舍五入估计商的方法。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt34",
     "kind": "concept",
     "name": "商的变化规律",
     "text": "被除数和除数同时乘或除以相同的数，商保持不变；被除数乘几，商也乘几；除数乘几，商就除以几。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_skl10",
     "kind": "skill",
     "name": "口算两位数除法",
     "text": "通过整十数关系或商的变化规律快速算两位数除法。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_skl11",
     "kind": "skill",
     "name": "笔算两位数除法",
     "text": "从高位起试商、乘除结合、逐步求余的笔算方法。",
     "formula": "",
     "layer": 1,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_3b_rjb_skl5",
     "kind": "skill",
     "name": "估算商",
     "text": "通过把被除数取近似值或比较接近的整十、整百数来估计商的大小，而不需要精确计算。",
     "formula": "",
     "layer": 0,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_4a_rjb_cpt32",
     "math_4a_rjb_cpt31"
    ],
    [
     "math_4a_rjb_cpt33",
     "math_4a_rjb_cpt32"
    ],
    [
     "math_4a_rjb_skl10",
     "math_4a_rjb_cpt31"
    ],
    [
     "math_4a_rjb_skl11",
     "math_4a_rjb_cpt31"
    ],
    [
     "math_3b_rjb_skl5",
     "math_4a_rjb_skl11"
    ]
   ],
   "next": []
  },
  {
   "id": "math_4a_rjb_ch7",
   "order": 7,
   "name": "条形统计图",
   "stages": [
    {
     "id": "math_2b_rjb_cpt2",
     "kind": "concept",
     "name": "统计表",
     "text": "用行和列组成的表格来整理和表达数据，使信息更加清晰、便于比较。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [
      "math_2b_rjb_cpt1",
      "math_2b_rjb_cpt3",
      "math_3b_rjb_cpt13"
     ],
     "unlocksFar": [
      "math_3b_rjb_cpt12",
      "math_4a_rjb_skl16"
     ]
    },
    {
     "id": "math_4a_rjb_cpt35",
     "kind": "concept",
     "name": "条形统计图",
     "text": "用长度不同的条形表示数量多少的统计图，便于比较数据的大小。",
     "formula": "",
     "layer": 1,
     "order": 1,
     "needs": [
      "math_4a_rjb_cpt38",
      "math_4a_rjb_skl17"
     ],
     "unlocksFar": [
      "math_4a_rjb_skl16"
     ]
    },
    {
     "id": "math_4a_rjb_cpt36",
     "kind": "concept",
     "name": "每格表示的数量",
     "text": "条形统计图中一格所代表的实际数量，需要根据数据大小合理选择。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt37",
     "kind": "concept",
     "name": "比较数据",
     "text": "利用表或统计图比较不同类别数据的多少、最大最小等信息。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_skl12",
     "kind": "skill",
     "name": "选择合适的统计方式",
     "text": "根据数据特点选择使用统计表或条形统计图等方式进行呈现。",
     "formula": "",
     "layer": 0,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_skl13",
     "kind": "skill",
     "name": "根据任务时间安排顺序（优化）",
     "text": "根据任务之间的依赖关系和可并行性，合理安排顺序节省时间。",
     "formula": "",
     "layer": 0,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_skl14",
     "kind": "skill",
     "name": "任务并行处理",
     "text": "在可能的情况下同时做多项任务以提高效率。",
     "formula": "",
     "layer": 1,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_2b_rjb_cpt2",
     "math_4a_rjb_cpt35"
    ],
    [
     "math_4a_rjb_cpt36",
     "math_4a_rjb_cpt35"
    ],
    [
     "math_4a_rjb_skl13",
     "math_4a_rjb_skl14"
    ]
   ],
   "next": [
    {
     "id": "math_4a_rjb_ch8",
     "name": "数学广角——优化",
     "book": "四年级上册"
    },
    {
     "id": "math_4a_rjb_ch9",
     "name": "总复习",
     "book": "四年级上册"
    },
    {
     "id": "math_5b_rjb_ch7",
     "name": "折线统计图",
     "book": "五年级下册"
    },
    {
     "id": "math_6a_rjb_ch7",
     "name": "扇形统计图",
     "book": "六年级上册"
    }
   ]
  },
  {
   "id": "math_4a_rjb_ch8",
   "order": 8,
   "name": "数学广角——优化",
   "stages": [
    {
     "id": "math_2b_rjb_cpt2",
     "kind": "concept",
     "name": "统计表",
     "text": "用行和列组成的表格来整理和表达数据，使信息更加清晰、便于比较。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [
      "math_2b_rjb_cpt1",
      "math_2b_rjb_cpt3",
      "math_3b_rjb_cpt13"
     ],
     "unlocksFar": [
      "math_3b_rjb_cpt12"
     ]
    },
    {
     "id": "math_4a_rjb_cpt35",
     "kind": "concept",
     "name": "条形统计图",
     "text": "用长度不同的条形表示数量多少的统计图，便于比较数据的大小。",
     "formula": "",
     "layer": 1,
     "order": 1,
     "needs": [
      "math_4a_rjb_cpt36",
      "math_4a_rjb_skl17"
     ],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt38",
     "kind": "concept",
     "name": "统计单位（每格表示的数量）",
     "text": "在条形统计图中，每格代表的具体数量，需根据数据大小选择合适的单位。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt39",
     "kind": "concept",
     "name": "优化",
     "text": "在给定条件下，使所需时间最短或效率最高的安排方式。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_skl15",
     "kind": "skill",
     "name": "合理安排任务顺序",
     "text": "根据任务间的先后依赖关系及可并行性，安排顺序使总时间最短。",
     "formula": "",
     "layer": 1,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_skl16",
     "kind": "skill",
     "name": "选择合适的统计图与单位",
     "text": "根据数据量大小和比较需求，选择统计表、条形统计图以及恰当的每格代表数量。",
     "formula": "",
     "layer": 2,
     "order": 5,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_2b_rjb_cpt2",
     "math_4a_rjb_cpt35"
    ],
    [
     "math_4a_rjb_cpt38",
     "math_4a_rjb_cpt35"
    ],
    [
     "math_4a_rjb_cpt39",
     "math_4a_rjb_skl15"
    ],
    [
     "math_2b_rjb_cpt2",
     "math_4a_rjb_skl16"
    ],
    [
     "math_4a_rjb_cpt35",
     "math_4a_rjb_skl16"
    ]
   ],
   "next": [
    {
     "id": "math_4a_rjb_ch9",
     "name": "总复习",
     "book": "四年级上册"
    },
    {
     "id": "math_5b_rjb_ch7",
     "name": "折线统计图",
     "book": "五年级下册"
    },
    {
     "id": "math_6a_rjb_ch7",
     "name": "扇形统计图",
     "book": "六年级上册"
    }
   ]
  },
  {
   "id": "math_4a_rjb_ch9",
   "order": 9,
   "name": "总复习",
   "stages": [
    {
     "id": "math_4a_rjb_cpt40",
     "kind": "concept",
     "name": "数的数级与数位",
     "text": "按照“亿级—万级—个级”将大数分级，并根据从高到低的数位（千亿位、百亿位……个位）理解每个数字所表示的具体数量。",
     "formula": "",
     "layer": 0,
     "order": 0,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt41",
     "kind": "concept",
     "name": "大数的读法与写法",
     "text": "根据数级、数位读出或写出较大的整数，包括将数改写成以“万”或“亿”为单位。",
     "formula": "",
     "layer": 1,
     "order": 1,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt42",
     "kind": "concept",
     "name": "两位数乘法",
     "text": "乘数或被乘数中有两位数的笔算乘法。",
     "formula": "",
     "layer": 0,
     "order": 2,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt43",
     "kind": "concept",
     "name": "两位数除法",
     "text": "除数为两位数时的笔算除法方法与步骤。",
     "formula": "",
     "layer": 0,
     "order": 3,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt44",
     "kind": "concept",
     "name": "积和商的变化规律",
     "text": "乘法和除法中因数或除数放大或缩小10、100、1000倍时，积或商的相应变化规律。",
     "formula": "",
     "layer": 1,
     "order": 4,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt35",
     "kind": "concept",
     "name": "条形统计图",
     "text": "用长度不同的条形表示数量多少的统计图，便于比较数据的大小。",
     "formula": "",
     "layer": 1,
     "order": 5,
     "needs": [
      "math_2b_rjb_cpt2",
      "math_4a_rjb_cpt36",
      "math_4a_rjb_cpt38"
     ],
     "unlocksFar": [
      "math_4a_rjb_skl16"
     ]
    },
    {
     "id": "math_1b_rjb_cpt4",
     "kind": "concept",
     "name": "平行四边形",
     "text": "一组对边互相平行且相等的四边形叫平行四边形。",
     "formula": "",
     "layer": 0,
     "order": 6,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_cpt28",
     "kind": "concept",
     "name": "梯形",
     "text": "只有一组对边平行的四边形叫作梯形。",
     "formula": "",
     "layer": 0,
     "order": 7,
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
     "order": 8,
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
     "order": 9,
     "needs": [],
     "unlocksFar": [
      "math_1b_rjb_skl2"
     ]
    },
    {
     "id": "math_4a_rjb_skl17",
     "kind": "skill",
     "name": "整理与分类信息",
     "text": "根据给定表格或图形统计数据，提取、比较并分析数据之间的关系。",
     "formula": "",
     "layer": 0,
     "order": 10,
     "needs": [],
     "unlocksFar": []
    },
    {
     "id": "math_4a_rjb_skl18",
     "kind": "skill",
     "name": "单位转换",
     "text": "在万、亿之间进行单位换算或将数改写为以万、亿为单位的数。",
     "formula": "",
     "layer": 0,
     "order": 11,
     "needs": [],
     "unlocksFar": []
    }
   ],
   "roads": [
    [
     "math_4a_rjb_cpt40",
     "math_4a_rjb_cpt41"
    ],
    [
     "math_4a_rjb_cpt42",
     "math_4a_rjb_cpt44"
    ],
    [
     "math_4a_rjb_cpt43",
     "math_4a_rjb_cpt44"
    ],
    [
     "math_4a_rjb_skl18",
     "math_4a_rjb_cpt41"
    ],
    [
     "math_4a_rjb_skl17",
     "math_4a_rjb_cpt35"
    ]
   ],
   "next": [
    {
     "id": "math_8b_rjb_ch18",
     "name": "第十八章 平行四边形",
     "book": "八年级下册"
    },
    {
     "id": "math_5b_rjb_ch7",
     "name": "折线统计图",
     "book": "五年级下册"
    },
    {
     "id": "math_6a_rjb_ch7",
     "name": "扇形统计图",
     "book": "六年级上册"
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
  "math_2a_rjb_skl6": {
   "name": "画角的方法",
   "book": "math_2a_rjb",
   "bookName": "二年级上册",
   "ch": "math_2a_rjb_ch3",
   "chName": "角的初步认识"
  },
  "math_2a_rjb_skl7": {
   "name": "用三角尺判断直角",
   "book": "math_2a_rjb",
   "bookName": "二年级上册",
   "ch": "math_2a_rjb_ch3",
   "chName": "角的初步认识"
  },
  "math_2a_rjb_skl8": {
   "name": "比较角的大小",
   "book": "math_2a_rjb",
   "bookName": "二年级上册",
   "ch": "math_2a_rjb_ch3",
   "chName": "角的初步认识"
  },
  "math_2b_rjb_cpt1": {
   "name": "数据收集",
   "book": "math_2b_rjb",
   "bookName": "二年级下册",
   "ch": "math_2b_rjb_ch1",
   "chName": "数据收集和整理"
  },
  "math_2b_rjb_cpt2": {
   "name": "统计表",
   "book": "math_2b_rjb",
   "bookName": "二年级下册",
   "ch": "math_2b_rjb_ch1",
   "chName": "数据收集和整理"
  },
  "math_2b_rjb_cpt3": {
   "name": "正字记录法",
   "book": "math_2b_rjb",
   "bookName": "二年级下册",
   "ch": "math_2b_rjb_ch1",
   "chName": "数据收集和整理"
  },
  "math_3a_rjb_cpt20": {
   "name": "多位数乘一位数",
   "book": "math_3a_rjb",
   "bookName": "三年级上册",
   "ch": "math_3a_rjb_ch6",
   "chName": "多位数乘一位数"
  },
  "math_3b_rjb_cpt12": {
   "name": "复式统计表",
   "book": "math_3b_rjb",
   "bookName": "三年级下册",
   "ch": "math_3b_rjb_ch3",
   "chName": "复式统计表"
  },
  "math_3b_rjb_cpt13": {
   "name": "数据整理",
   "book": "math_3b_rjb",
   "bookName": "三年级下册",
   "ch": "math_3b_rjb_ch3",
   "chName": "复式统计表"
  },
  "math_3b_rjb_cpt14": {
   "name": "乘法的分配律（整数范围）",
   "book": "math_3b_rjb",
   "bookName": "三年级下册",
   "ch": "math_3b_rjb_ch4",
   "chName": "两位数乘两位数"
  },
  "math_3b_rjb_cpt25": {
   "name": "长方形面积公式",
   "book": "math_3b_rjb",
   "bookName": "三年级下册",
   "ch": "math_3b_rjb_ch5",
   "chName": "面积"
  },
  "math_4a_rjb_cpt36": {
   "name": "每格表示的数量",
   "book": "math_4a_rjb",
   "bookName": "四年级上册",
   "ch": "math_4a_rjb_ch7",
   "chName": "条形统计图"
  },
  "math_4a_rjb_cpt38": {
   "name": "统计单位（每格表示的数量）",
   "book": "math_4a_rjb",
   "bookName": "四年级上册",
   "ch": "math_4a_rjb_ch8",
   "chName": "数学广角——优化"
  },
  "math_4a_rjb_skl16": {
   "name": "选择合适的统计图与单位",
   "book": "math_4a_rjb",
   "bookName": "四年级上册",
   "ch": "math_4a_rjb_ch8",
   "chName": "数学广角——优化"
  },
  "math_4a_rjb_skl17": {
   "name": "整理与分类信息",
   "book": "math_4a_rjb",
   "bookName": "四年级上册",
   "ch": "math_4a_rjb_ch9",
   "chName": "总复习"
  },
  "math_6b_rjb_cpt25": {
   "name": "数位与计数单位",
   "book": "math_6b_rjb",
   "bookName": "六年级下册",
   "ch": "math_6b_rjb_ch6",
   "chName": "整理和复习"
  },
  "math_7a_rjb_cpt65": {
   "name": "两点确定一条直线",
   "book": "math_7a_rjb",
   "bookName": "七年级上册",
   "ch": "math_7a_rjb_ch4",
   "chName": "第四章 几何图形初步"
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
  "math_7b_rjb_cpt1": {
   "name": "相交线",
   "book": "math_7b_rjb",
   "bookName": "七年级下册",
   "ch": "math_7b_rjb_ch5",
   "chName": "第五章 相交线与平行线"
  }
 }
};
