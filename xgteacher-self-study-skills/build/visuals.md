# 练习题的动画示意图组件

练习网页（`practice.py build`）里的题目可以配图。优先用下面的组件：只写参数，页面画出带入场动画的 SVG，风格统一。组件画不了的再自己写 `svg`。

（讲解时的示意图不用这些组件，直接用 WorkBuddy 自己的能力在对话里画，见 [../learn/explain.md](../learn/explain.md)。）

## 用法

题目里加一个 `visual` 字段：

```json
{"type": "choice", "q": "涂色部分是这个圆的几分之几？",
 "visual": {"type": "fraction", "shape": "circle", "parts": 4, "shade": 1, "label": false},
 "options": ["1/2", "1/3", "1/4"], "answer": 2}
```

**别让图泄露答案**：`fraction`、`array`、`groups`、`counters` 默认在图下方印一行算式或分数。

| 题目问的是 | 怎么写 | 图下方印出 |
|---|---|---|
| 算式本身（"哪个算式对""列出算式"）、分数本身（"涂色是几分之几"） | `"label": false` | 什么都不印 |
| 得数（"一共几个"） | `"showAnswer": false`（或 `"label": false`） | `3 × 5 = ?` |
| 不考这张图（只是帮孩子理解） | 不写 | 完整算式 |

`showAnswer: false` **只把得数换成 ?，算式还在**：问"哪个算式是对的"时用它，等于把正确选项印在图上。`practice.py build` 会检查，图上印着答案就报错。

**图和题干要说同一件事**：
- 题干里的数字和图上的一致（"4 盘、每盘 2 个"就画 `groups: 4, each: 2`）。
- 不要用"左边 / 右边"指代图里的东西：线段图 `bars` 的各行**永远上下排**；`groups` 超过 4 组会换行；点阵、计数按行排，屏幕变窄时整张图只缩小不旋转。用图上的名字、颜色、标签指代（"小明那一行""红色的盘子"）。线段图每行写 `label`，题干用这些名字。

## 8 种组件

| type | 参数 | 适合出什么题 |
|---|---|---|
| `fraction` | `shape`: circle / bar / rect，`parts` 平均分几份，`shade` 涂几份，`label`: false 不显示分数 | 看图写分数、比较分数 |
| `array` | `rows`、`cols`，`item`，`showAnswer`: false 显示"= ?" | 看图列乘法算式 |
| `groups` | `groups` 几组、`each` 每组几个，`item`，`mode`: multiply（默认）/ add（连加）/ divide（平均分），`showAnswer` | 乘法的含义、除法、平均分 |
| `numberline` | `from`、`to`、`step`，`jumps`: [[起, 止], …]（可加第三项自定义标签），`marks`: [要标红点的数] | 加减法、连续跳、数的大小 |
| `clock` | `h`、`m`，`showDigits`: true 显示数字时间（考认钟时别开） | 认识钟表、经过时间 |
| `bars` | `rows`: [{`label`, `value`（未知写 null）, `guess`（未知时的长度）, `parts`（平均分段）}]，`unit`，`total`（数值或 "?"） | 应用题线段图：比多少、和差、倍数 |
| `shape` | `kind`: rect / square / triangle / circle，`w`、`h`（格数），`unit`，`labels`，`show`: perimeter（描边）/ area（铺方格）/ none | 周长、面积、图形认识 |
| `counters` | `count`，`take`（划掉几个）或 `add`（再来几个），`item`，`perRow` | 10 以内、20 以内加减法 |

`item` 可选：`apple` 苹果、`star` 星星、`flower` 花、`candy` 糖果、`block` 方块、`dot` 圆点（默认）。

## 自己画 svg 的要求

组件覆盖不到的（物理受力、化学装置、生物结构、几何……）：

- 所有文字和图形都要画在 `viewBox` 里面，留 10 以上的边；中文字按每个字宽约等于字号估算。超出的部分会被裁掉（`build` 会检查文字、矩形、圆是否越界）。
- 题干里说"左边 / 上面"的，图里必须真是这样摆。

- 以 `<svg` 开头，写 `viewBox`，宽 200–400；不要 `<script>`、事件、外链图片（会被自动删掉）。
- 和官网一致：线条 `#071a3a`（深蓝），强调色 `#ffd447`（黄），要区分时再用 `#1f7a6d`（青）、`#b7791f`（赭）、`#a53b32`（砖红）、`#3d6d9e`（蓝灰）；不用渐变；文字至少 14px。
- 不用 emoji；JSON 里 SVG 属性用单引号，省得转义。

## 品牌（硬性要求）

练习页和闯关地图都由模板生成，模板自带小高老师 logo 和"小高老师 · AI 自学 skill"标识，脚本会检查标识是否还在。**不要手写这些页面**。
