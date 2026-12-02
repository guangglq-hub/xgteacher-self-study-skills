# 小高老师 · AI 自学 skill（xgteacher-self-study-skills）

给孩子在 AI Agent（WorkBuddy 等）里自学校内理科用的技能包：数学、物理、化学、生物，小学到高中，以小学为主。用 [K12-KGraph](https://github.com/haolpku/K12-KGraph) 课程知识图谱当地图，一关一个知识点，按 **讲解 → 用自己的话讲 → 练习网页 → 举一反三** 往前走，每一步都留下学习记录。

- **三条路线**：没方向时建档摸底、画学期闯关地图；基础弱时拿错题对到知识点、沿先修往回补；学得好时拿一道题深挖、一题多解。
- **闯关地图**：一学期一张，点亮已经会的关卡，点任意一关就知道下一步做什么。
- **练习网页**：六种题型（单选、多选、判断、填空、连线、排序），带动画示意图；记录每道题怎么答、改了几次、看没看提示，AI 据此讲评。
- **右侧互动面板（可选）**：在支持 MCP Apps 的 Agent 里，地图和练习页在右边那一栏打开，做完自动交给 AI，不用复制粘贴；页面按栏宽自动换成竖屏 / 方形 / 宽屏三种排法。

## 安装

1. 打包：`python3 tools/package.py`（先构建页面、再跑测试，通过才打包），得到 `dist/xgteacher-self-study-skills.zip`。构建页面要本机有 Node；装技能的人不需要。
2. WorkBuddy 里：**专家·技能·连接器 → 技能 → 添加技能 → 上传技能**，选这个 zip。
3. 给孩子建一个文件夹当工作空间，在里面开始。

家长使用说明见 [xgteacher-self-study-skills/使用说明书.md](xgteacher-self-study-skills/使用说明书.md)。

## 目录

| 位置 | 内容 |
|---|---|
| `xgteacher-self-study-skills/` | 技能包本体：`SKILL.md` 入口、`routes/` 三条路线、`learn/` 学习循环、`build/` 出网页的规范、`scripts/` 脚本（只用 Python 标准库）、`assets/` 页面模板、`data/kgraph/` 图谱数据 |
| `ui/` | 页面源码（Vue 3 + Vite）：`desk/` 是学习台（闯关地图），`npm run build` 打成单个 HTML 放到 `assets/map/map.html`；改学习台改这里，不要直接改 map.html |
| `tests/` | 测试：`python3 -m unittest discover -s tests` |
| `tools/` | 打包、从原始数据重建图谱、右侧面板的三栏模拟测试页（`panel_harness.py`） |
| `prototypes/` | 闯关地图原型 |
| `docs/plans/` | 设计文档 |

原始 K12-KGraph 数据不放在仓库里，用 `tools/fetch_kgraph.sh` 下载后由 `tools/build_kgraph.py` 生成 `data/kgraph/`。

## 许可

- **代码**（脚本、页面模板、文档等）：[MIT](LICENSE)，可以自由使用、修改、商用，保留版权声明即可。
- **图谱数据**（`xgteacher-self-study-skills/data/kgraph/` 以及由它生成的地图数据）：不适用 MIT，见下。

## 数据来源与许可

图谱数据改编自 **K12-KGraph**（北京大学 PKU-DCAI 团队，NeurIPS 2026 Evaluations & Datasets Track），按 **CC BY-NC-SA 4.0** 发布：可以署名、相同方式共享地使用，**不可用于商业目的**。改动说明见 [xgteacher-self-study-skills/data/kgraph/README.md](xgteacher-self-study-skills/data/kgraph/README.md)。
