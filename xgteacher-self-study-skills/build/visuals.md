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

**别让图泄露答案**：出题时用 `label: false` 或 `showAnswer: false`，把图下方的算式或分数藏起来。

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

- 以 `<svg` 开头，写 `viewBox`，宽 200–400；不要 `<script>`、事件、外链图片（会被自动删掉）。
- 线条 `#2b2a33`，强调色 `#6c5ce7`（紫）、`#f2b33d`（金）、`#2bb3a3`（青）、`#e2553c`（红）；文字至少 14px。
- 不用 emoji；JSON 里 SVG 属性用单引号，省得转义。

## 品牌（硬性要求）

练习页和闯关地图都由模板生成，模板自带小高老师 logo 和"小高老师 · AI 自学 skill"标识，脚本会检查标识是否还在。**不要手写这些页面**。
