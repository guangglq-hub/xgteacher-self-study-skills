# 练习操作记录（xg-trace/2）

孩子做完后，完成页有一个大按钮「复制学习记录」：把下面这份完整记录压缩成一段 `XGR1.` 开头的文字（`XGR1.<练习编号>~<数据的字符数>~<crc32(JSON 的 UTF-8)>~<base64url(deflate-raw(JSON))>`；不支持压缩的浏览器用 `XGR0.`，数据是 base64url(JSON)；旧页面没有中间三段），孩子粘贴回 WorkBuddy，用 `practice.py result` 解开。字符数和校验码用来分清"被截断"和"有字抄错"，练习编号用来在抄坏时去自动存档找完整记录；中间被折成几行也能解。右侧面板里不用这段：完整记录直接存进档案，并写成 `学习档案/练习记录/<练习编号>.md`（每问的题目、标准答案、每次作答、过程、操作时间线），消息只带这份 MD 的路径，用 `practice.py review <练习编号>` 读。每次存档（`result`、`review`、学习台）都会写这份 MD。

这样不依赖下载文件——在 WorkBuddy 的内置预览里打开网页时，下载的文件不会存到"下载"文件夹。页面同时仍会尝试下载 `xg-<编号>-<阶段>-<练习编号>.json`，并显示一个简短结果码 `XG-<编号尾4位>-<总题数>-<一次答对>-<最后答对>-<提示次数>` 作为最后的兜底（只有汇总）。

网页本身只显示对错，**这一关算不算通过由你读记录后判断**。

```json
{
  "schema": "xg-trace/2",
  "session": "p202611291432a1b2",
  "archiveId": "3f9c0a1b2c3d4e5f",
  "node": "math_3a_rjb_cpt26",
  "step": "practice",
  "startedAt": "2026-11-29T06:32:05.000Z",
  "finishedAt": "2026-11-29T06:41:40.000Z",
  "items": [
    {
      "qid": "q1", "type": "choice", "node": "math_3a_rjb_cpt26",
      "attempts": [ {"t": 8200, "answer": "A", "correct": false}, {"t": 15100, "answer": "C", "correct": true} ],
      "hints": 1, "timeMs": 15100, "firstTry": false, "finalCorrect": true,
      "ops": [ {"t": 4100, "op": "pick", "v": "A 二分之一"}, {"t": 8200, "op": "submit", "v": "A", "ok": false},
               {"t": 9800, "op": "hint"}, {"t": 15100, "op": "submit", "v": "C", "ok": true} ]
    },
    {
      "qid": "q2", "type": "fill", "node": "math_3a_rjb_cpt26",
      "attempts": [ {"t": 6000, "answer": "1", "correct": true} ],
      "hints": 0, "timeMs": 6000, "firstTry": true, "finalCorrect": true, "keys": 3, "dels": 1, "awayMs": 12000,
      "ops": [ {"t": 3200, "op": "type", "v": "2"}, {"t": 3500, "op": "away", "ms": 12000},
               {"t": 5100, "op": "type", "v": "1"}, {"t": 6000, "op": "submit", "v": "1", "ok": true} ]
    }
  ],
  "summary": { "total": 8, "firstTryCorrect": 5, "finalCorrect": 7, "hints": 2, "durationMs": 575000,
               "byNode": { "math_3a_rjb_cpt26": {"total": 8, "firstTry": 5, "final": 7} } },
  "resultCode": "XG-A1B2-8-5-7-2"
}
```

- `attempts[].t`：从题目出现到这次作答的毫秒数；`answer` 是孩子作答的可读形式（选项字母、填的内容、连线结果、排序结果）。
- 机会：判断题 1 次，其他 2 次（题目里写了 `tries` 就按它）；用完都错 `finalCorrect` 为 false，页面会给出正确答案和讲解。
- 分问题（apply）拆成几道连着的题，`qid` 是 `q3a`、`q3b`，记录里带 `no`（第几大题）、`part`（第几问）。
- 解答题（solve）多 `work`（孩子写 / 说的过程，每行一步）、`workMath`（页面转成的算式），每次提交的 `attempts[].work` 是当时的过程；没有标准答案、交给老师批改的题 `pending: true`，不算进 `summary.total`，`summary.teacher` 是这种题有几道。

## 操作流水 `ops`（提交之前的过程）

每题按时间记下孩子在网页里的操作，`t` 是从题目出现算起的毫秒数，每题最多 300 条（超出记 `opsCut: true`）。

| op | 什么时候记 | v |
|---|---|---|
| `key` | 填空：点了页面上的键盘（数字键盘、算式键盘）的一个键，每按一下记一条；`del` 是删除键 | 按的键，如 `8`、`x`、`²`、`del` |
| `type` | 填空：输入停住超过 0.9 秒的内容（连续快速删改合并成一条；页面键盘和电脑键盘都算） | 当时框里的内容 |
| `pick` / `unpick` | 多选：勾上 / 取消一个选项 | 选项字母和文字 |
| `link` / `unlink` | 连线：连上 / 擦掉一根线（包括连到别处时自动拆掉的旧线） | "左 → 右" |
| `add` / `remove` / `move` | 排序：放入 / 退回 / 拖动换位置（`from`、`to` 是第几个） | 卡片文字 |
| `hint` | 点了提示 | — |
| `read` | 点了「听题」小喇叭 | — |
| `work` | 解答题：过程停住超过 1.5 秒的内容 | 当时框里的全部过程 |
| `away` | 离开页面（切窗口、回到 WorkBuddy 对话）超过 2 秒，`ms` 是离开多久 | — |
| `submit` | 提交，`ok` 是对错 | 提交的答案 |

`practice.py review / result` 的 `timeline` 里，连着按的键合成一条，比如「3.2秒 按键 8 x ² 删 ³」，能看出孩子是先写错再删掉、还是一次写对。

填空题另有 `keys`（一共改动了几次）、`dels`（删除了几次）；离开过页面的题有 `awayMs`。单选、判断点一下就提交，所以只有 `submit`。

页面不会显示这些，孩子看不到；它们只给 AI 判断"是自己想通改对的，还是来回猜的"。

旧版页面的记录（`xg-trace/1`）没有 `ops`，照样能读，只是没有过程分析。

## practice.py result / collect 给出的评价

| 字段 | 含义 |
|---|---|
| `firstTryRate` / `finalRate` | 一次答对率 / 最终答对率 |
| `passed` / `rule` | 是否通过、用的规则（练习和举一反三） |
| `knownNodes` / `failedNodes` | 摸底：每个知识点一次答对的题 ≥ 一半算会 |
| `wrongOrSlow` | 错过或用时超过 90 秒的题：题干、每次作答、提示次数、用时 |
| `process` | 提交前的过程有特点的题：`flags`（自己改对 / 犹豫 / 先看提示再答 / 答得太快 / 中途离开页面）、`timeline` 一行时间线、`drafts`（填空停住过的内容）、`revisionsBeforeFirstSubmit`、`firstActionSec`（多久才开始动手）、`longestPauseSec`（最长停顿） |
| `processSummary` | 上面几类各有几道题 |
| `solve` / `solveHow` | 解答题：题目、得分点 `steps`、孩子的过程 `work` / `workMath`、最后结果、`needsTeacher`（要你判的）；`solveHow` 是怎么批改 |
| `unit` / `next` | 单元复习、一道难题：单元编号，过了下一步记什么 |
| `mistakes`（和 `evaluation` 同级） | 错题本：`added` 这次第一次答错、新收进错题本的题（摸底和消错题不收）；消错题时是 `redo`，每道错题过没过。见 [../learn/mistakes.md](../learn/mistakes.md) |

过程分析只用来讲评，**不影响是否通过**。怎么跟孩子说见 [../learn/practice.md](../learn/practice.md) 第 5 步。

## 通过线

| 阶段 | 规则 |
|---|---|
| 练习 practice | 最终答对 ≥ 80% 且一次答对 ≥ 60% |
| 举一反三 transfer | 最终答对 ≥ 70% 且一次答对 ≥ 50% |
| 跳关挑战 skip | 最终答对 ≥ 90% 且一次答对 ≥ 80%，没看提示 |
| 单元复习 review | 最终答对 ≥ 80% 且一次答对 ≥ 60%（不加星，`learner.py unit … reviewed`） |
| 一道难题 explore | 自动判分的题最终答对 ≥ 60%，再看 `solve` 里的过程（不加星，`learner.py unit … explored` 得徽章） |
| 摸底 diagnose | 按知识点：一次答对 ≥ 一半算会 |
| 消错题 redo | 按错题分开判：一道错题的同类题全部一次答对，它就「可以消」（自动写进错题本，结果里的 `mistakes.redo`） |

单元大题按小问记录，保留 `q1a`、`q1b` 等编号。只含待批改问时 `passed` 是 `null`，混合题的自动通过线只计算可判分的小问。AI 核过全部解答过程后再记复习或徽章。

记录文件存进 `学习档案/records/`。摸底和未通过的跳关保留作答、讲评和错题，不挂到知识点的 `evidence` 下。后续摸底可以继续校正这些知识点的预估状态。
