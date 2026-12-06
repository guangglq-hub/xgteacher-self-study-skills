# 小高老师 · AI 自学 skill（xgteacher-self-study-skills）

给孩子在 WorkBuddy 里自学校内理科用的技能包。学科是数学、物理、化学、生物：数学从一年级起，生物七年级、物理八年级、化学九年级起，一直到高中。

它用 [K12-KGraph](https://github.com/haolpku/K12-KGraph) 课程知识图谱当地图，一关一个知识点，每关按四步走，每一步都留下学习记录：

**听讲解 → 用自己的话讲一遍 → 练习闯关 → 举一反三**

当前版本 **1.5.1**（见 [version.json](xgteacher-self-study-skills/version.json)）。下载安装包和看更新说明：[edu.xgteacher.cn/skills](https://edu.xgteacher.cn/skills)。

## 能做什么

- **三条路线**
  - 没方向：先建档摸底，画出一学期的闯关地图。
  - 基础弱：拿做错的题来对到知识点，单点重学；不牢就顺着先修知识往回补。
  - 学得好：拿一道题弄透，学多种解法，再往后延伸。
- **按内容找单元**：孩子说"我要学除法了""老师在讲分数"，AI 按孩子的年级在地图上找到那个单元，先拿一道代表题问"是像这样的吗？"，确认后把学习台带到那一关。苏教版、北师大版的孩子也能用。
- **三颗星**：讲一遍得第一颗星，练习通过得第二颗，举一反三通过得第三颗，这一关就点亮了。会了的关可以点「我已经会了 · 直接挑战」，做一组更难的题，过了直接三颗星。
- **单元小结**：每个单元的路走到头是单元小结，有两项，都不加星：
  - 单元复习：把这个单元学过的知识点混在一起考一遍。
  - 深入探究：单元全部点亮后解锁，做综合以前所学的更难的题，过了得一枚探究徽章。
- **练习网页**
  - 题型
    - 八种：单选、多选、判断、填空、连线、排序、分问题（一段题干分几问往下推）、解答题。
    - 选择题一律 4 个选项。
    - 判断题 1 次机会，其他题 2 次，靠蒙过不去。
  - 难度
    - 练习是基础，举一反三是中等（要想两步以上），深入探究是挑战。
    - 出题脚本会检查难度、选项、答案，还会拦下有歧义的题。
  - 配图：题目带示意图或动画，几何题要配图。
  - 一二年级：「听题」按钮用电脑自带的中文语音读题目和 A、B、C、D 选项，不联网。
  - 解答题（初中以上）
    - 孩子一行写一步，打字或用自己的语音输入法说都行。
    - 页面马上把口语转成算式给孩子核对，比如"因为角ACB等于角DCE"变成 ∠ACB = ∠DCE，"B 加三的绝对值"变成 |b + 3|。
    - AI 按出题时定好的得分点批改过程。
  - 学习记录：每道题怎么答的、改了几次、看没看提示都记下来，AI 据此讲评。
- **右侧学习台（推荐接上）**
  - 通过 MCP 接进 WorkBuddy，闯关地图和练习页在右边那一栏打开。
  - 孩子做完自动交给 AI，不用复制粘贴；地图上先显示「批改中」，记好成绩后星星飞到那一关。
  - 地图是一条从左到右的路，每个单元一张彩色手绘背景。
- **自动提醒更新**
  - 一天最多查一次网站上的版本信息，有新版只提醒家长，不打断孩子。
  - 家长说"更新技能"就会备份学习档案、下载校验、替换；不合适就说"退回上一版"。

## 安装

1. 到 [edu.xgteacher.cn/skills](https://edu.xgteacher.cn/skills) 下载 `xgteacher-self-study-skills-<版本>.zip`，不用解压。也可以自己打包，见下面「开发」。
2. WorkBuddy 里：**专家·技能·连接器 → 技能 → 添加技能 → 上传技能**，选这个 zip，在「已安装」里确认是开启状态。
3. 给孩子建一个专用文件夹当工作空间，在里面新建任务，说"我想用小高老师自学闯关，开始学数学"。第一次会先建档摸底，约 20 分钟。
4. 推荐接上右侧学习台：对 AI 说"开右侧面板"，或者按图文教程在「连接器 → 自定义连接器」里添加，然后点「信任」。图文教程：[edu.xgteacher.cn/skills/guide](https://edu.xgteacher.cn/skills/guide)。

家长使用说明见 [xgteacher-self-study-skills/使用说明书.md](xgteacher-self-study-skills/使用说明书.md)。

## 目录

| 位置 | 内容 |
|---|---|
| `xgteacher-self-study-skills/` | 技能包本体，下面几行是它里面的内容 |
| `　SKILL.md` | 入口：什么时候走哪条路线、每一步做什么 |
| `　routes/` | 路线：建档规划、补差、深挖一道题、按内容找单元、更新 |
| `　learn/` | 学习循环：讲解、复述、练习、举一反三、跳关挑战、单元小结 |
| `　build/` | 出网页的规范：题型模板、页面规则、示意图、学习记录格式 |
| `　scripts/` | 脚本，只用 Python 标准库：`learner.py` 学习档案、`practice.py` 出题和判分、`itemcheck.py` 查题、`kg.py` 查图谱、`mcp_server.py` 学习台服务、`connect.py` 接学习台、`update.py` 更新 |
| `　assets/` | 页面模板：练习页、学习台（`map/map.html`，由 `ui/` 构建）、品牌图、地图背景 |
| `　data/kgraph/` | 图谱数据 |
| `ui/` | 学习台源码（Vue 3 + Vite），`npm run build` 打成单个 HTML 放到 `assets/map/map.html`。改学习台改这里，不要直接改 map.html |
| `tests/` | 测试 |
| `tools/` | 打包、从原始数据重建图谱、生成地图背景、右侧面板模拟测试页（`panel_harness.py`） |
| `prototypes/` | 闯关地图原型 |
| `docs/plans/` | 设计文档 |

原始 K12-KGraph 数据不放在仓库里，用 `tools/fetch_kgraph.sh` 下载，再由 `tools/build_kgraph.py` 生成 `data/kgraph/`。

## 开发

```bash
python3 -m unittest discover -s tests
```

```bash
python3 tools/package.py
```

`package.py` 先构建页面、再跑测试，都通过了才打包，得到 `dist/xgteacher-self-study-skills.zip`，同时生成网站用的 `latest.json` 和带版本号的 zip。构建页面要本机有 Node，装技能的人不需要。发版时先改 `version.json` 的版本号和更新说明。

## 许可

- **代码**（脚本、页面模板、文档等）：[MIT](LICENSE)，可以自由使用、修改、商用，保留版权声明即可。
- **图谱数据**（`xgteacher-self-study-skills/data/kgraph/` 以及由它生成的地图数据）：不适用 MIT，见下。

## 数据来源与许可

图谱数据改编自 **K12-KGraph**（北京大学 PKU-DCAI 团队，NeurIPS 2026 Evaluations & Datasets Track），按 **CC BY-NC-SA 4.0** 发布：可以署名、相同方式共享地使用，**不可用于商业目的**。改动说明见 [xgteacher-self-study-skills/data/kgraph/README.md](xgteacher-self-study-skills/data/kgraph/README.md)。
