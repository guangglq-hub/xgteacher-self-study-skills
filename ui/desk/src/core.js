// 地图数据的纯逻辑：关卡状态、先修、解锁、下一关、要发给 AI 的话。不碰页面。
// 数据（XG）来自 scripts/learner.py map_data：{books, maps, progress, subjectName, version, update, bg}

export const CN = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十", "十一", "十二"];

export function bookOf(id) {
  const m = String(id).match(/^(.*?_rjb)/);
  return m ? m[1] : "";
}
export const isDone = (s) => s === "mastered" || s === "default";
export const isDoing = (s) => s === "explained" || s === "practiced";
export const starCount = (s) => ({ explained: 1, practiced: 2, mastered: 3, default: 3 })[s] || 0;
export const byPath = (a, b) => a.layer - b.layer || a.order - b.order;

export const STEPS = ["听讲解", "自己讲", "练习", "举一反三"];
export const STEP_DONE = { none: 0, explained: 2, practiced: 3, mastered: 4, default: 4 };

export const EMPTY_XG = { books: [], maps: {}, progress: { learner: {}, defaultBooks: [], items: {} }, bg: [] };

/** 绑定一份地图数据，返回所有查询函数。数据换了（学习台刷新）就重新建一个。 */
export function makeCore(XG, inPanel) {
  XG = XG || EMPTY_XG;
  const BOOKS = XG.books || [];
  const DATA = XG.maps || {};
  const P = XG.progress || EMPTY_XG.progress;
  const learner = P.learner || {};

  function state(id) {
    const it = P.items && P.items[id];
    if (it && it.state) return it.state;
    return (P.defaultBooks || []).indexOf(bookOf(id)) >= 0 ? "default" : "none";
  }
  function uniqueStages(book) {
    const seen = {}, out = [];
    (book.chapters || []).forEach((c) => c.stages.forEach((s) => { if (!seen[s.id]) { seen[s.id] = 1; out.push(s); } }));
    return out;
  }
  function tally(stages) {
    const t = { total: stages.length, mastered: 0, def: 0, doing: 0 };
    stages.forEach((s) => {
      const st = state(s.id);
      if (st === "mastered") t.mastered++; else if (st === "default") t.def++; else if (isDoing(st)) t.doing++;
    });
    t.done = t.mastered + t.def;
    return t;
  }
  function bookRank(b) {
    for (let i = 0; i < BOOKS.length; i++) if (BOOKS[i][0] === b) return i;
    return 999;
  }
  // 一个关卡的全部先修：本单元里的，加上同一册或更早学期的（图谱里个别"以后学期的知识是先修"属于数据噪声，忽略）
  function prereqsOf(ch, id) {
    const st = ch.stages.find((x) => x.id === id) || {};
    const here = bookRank(bookOf(ch.id));
    return ch.roads.filter((r) => r[1] === id).map((r) => r[0])
      .concat((st.needs || []).filter((n) => bookRank(bookOf(n)) <= here));
  }
  const unlocked = (ch, id) => prereqsOf(ch, id).every((p) => isDone(state(p)));
  // 在已加载的各册里找一个知识点（优先它自己那一册）
  function findStage(id) {
    const order = [bookOf(id)].concat(BOOKS.map((b) => b[0]));
    for (const b of order) {
      const bk = DATA[b];
      if (!bk) continue;
      for (const c of bk.chapters) {
        const x = c.stages.find((y) => y.id === id);
        if (x) return { s: x, ch: c, book: bk };
      }
    }
    return null;
  }

  const who = () => (learner.nickname || "我") + "（" + (learner.grade || "") + "）";
  const where = (hit) => "人教版" + (XG.subjectName || "") + hit.book.name + " 第" + CN[hit.ch.order - 1] + "单元《" + hit.ch.name + "》";
  function pointsOf(s) {
    let t = (s.text || "").replace(/\s+/g, "");
    if (t.length > 80) t = t.slice(0, 78) + "…";
    return (t || s.name) + (s.formula ? "；公式：" + s.formula : "");
  }
  const prereqNames = (hit) => prereqsOf(hit.ch, hit.s.id)
    .map((id) => { const h = findStage(id); return h ? "「" + h.s.name + "」" : ""; }).filter(Boolean).join("、");

  // 练习做完怎么回到对话：地图在右侧面板里打开的，说明面板接好了，就请 AI 也在右侧打开练习（做完自动发回）
  const backLine = () => inPanel
    ? "练习请用 xg_open_practice 在右侧面板打开，我做完会自动把学习记录发给你，不用复制粘贴；"
    : "我做完会点「复制学习记录」粘贴给你；";

  // 学一整个单元：从这个单元里第一关还没学会、已经解锁的开始
  function unitPrompt(ch) {
    const order = ch.stages.slice().sort(byPath);
    const start = order.find((s) => !isDone(state(s.id)) && unlocked(ch, s.id)) || order.find((s) => !isDone(state(s.id)));
    const tu = tally(ch.stages);
    const hit = start ? findStage(start.id) : null;
    return "【xgteacher 自学闯关 · 学一个单元】\n请用 xgteacher-self-study-skills 技能带我学这个单元。\n" +
      "单元：" + (hit ? where(hit) : "第" + CN[ch.order - 1] + "单元《" + ch.name + "》") + "（共 " + tu.total + " 关，已点亮 " + tu.done + " 关）\n" +
      "学习者：" + who() + "\n" +
      (start ? "从这一关开始：" + start.id + "（" + start.name + "）\n" : "") +
      "这一步请你：\n1. 按闯关地图的顺序，一关一关带我学，每一关都走 讲解 → 我用自己的话讲一遍 → 练习 → 举一反三。\n" +
      "2. " + backLine() + "\n3. 每过一关就更新我的闯关地图，告诉我下一关是什么；一次不要学太多，我说累了就停。";
  }

  // ---------- 单元小结：单元复习（随时，点亮过几关就能复习）、深入探究（这个单元全部点亮以后）
  const unitMarks = (chId) => ((P.units || {})[chId]) || {};
  function unitHead(ch, kind, step) {
    const lit = ch.stages.filter((s) => isDone(state(s.id))), tu = tally(ch.stages);
    const hit = ch.stages[0] ? findStage(ch.stages[0].id) : null;
    return "【xgteacher 自学闯关 · " + kind + "】\n请用 xgteacher-self-study-skills 技能给我做这个单元的" + kind + "。\n阶段：" + kind + "（" + step + "）\n" +
      "单元编号：" + ch.id + "\n单元：" + (hit ? where({ ...hit, ch }) : "第" + CN[ch.order - 1] + "单元《" + ch.name + "》") + "（共 " + tu.total + " 关，已点亮 " + tu.done + " 关）\n" +
      "学习者：" + who() + "\n" +
      "已经点亮的关卡：" + (lit.map((s) => s.id + "（" + s.name + "）").join("、") || "还没有") + "\n";
  }
  function unitReviewPrompt(ch) {
    return unitHead(ch, "单元复习", "review") + "这一步请你：\n" +
      "1. 按 learn/unit.md 出一组单元复习题：把上面已经点亮的知识点混在一起考，基础和中等都有，至少一道生活里的应用题。\n" +
      "2. " + backLine() + "\n3. 告诉我这个单元哪几个知识点最稳、哪几个要再练一练。复习不加星，过了在单元小结上记一笔。";
  }
  function unitExplorePrompt(ch) {
    return unitHead(ch, "深入探究", "explore") + "这一步请你：\n" +
      "1. 按 learn/unit.md 出 3–5 道深入探究题：综合用到这个单元和以前学过的知识，放在生活里的真实问题里，要想好几步。\n" +
      "2. 解答题我会把解题过程说出来或写下来，你看我的过程，告诉我哪一步想得好、哪一步缺了。\n" +
      "3. " + backLine() + "探究不加星，过了给我这个单元的探究徽章。";
  }

  // 根据孩子在这一关走到哪一步，生成下一步要发给 AI 的话
  function promptFor(hit) {
    const s = hit.s, st = state(s.id);
    const head = "知识点编号：" + s.id + "（" + s.name + "）\n位置：" + where(hit) + "\n学习者：" + who() + "\n";
    const pre = prereqNames(hit);
    if (st === "none") return {
      title: "下一步：听讲解，再用自己的话讲一遍",
      text: "【xgteacher 自学闯关 · 开始新的一关】\n请用 xgteacher-self-study-skills 技能带我学这一关。\n阶段：讲解和复述（explain）\n" + head +
        "我现在：这一关还没学过\n这一步请你：\n" +
        "1. 按我的年龄和年级，用我听得懂的话讲「" + s.name + "」，多用生活里的例子，一定要配示意图或演示动画让我看见；我说听不懂，就换一种更简单的讲法。\n" +
        "2. 讲完让我用自己的话讲一遍，对照这些要点检查我讲全了没有：" + pointsOf(s) + "。漏了哪一点就提醒我、引导我补上。\n" +
        "3. 关键定义让我自己背一遍。\n" +
        "4. 我讲对了，就把这一关记成「讲过」，更新我的闯关地图。",
    };
    if (st === "explained") return {
      title: "下一步：练习闯关",
      text: "【xgteacher 自学闯关 · 练习关】\n请用 xgteacher-self-study-skills 技能继续这一关。\n阶段：练习（practice）\n" + head +
        "我现在：已经听过讲解、也用自己的话讲过了（一颗星）\n这一步请你：\n" +
        "1. 用练习网页模板给我出一组闯关练习，题目要覆盖这些要点：" + pointsOf(s) + "。\n" +
        "2. " + backLine() + "你读取记录，告诉我哪里对、哪里错，错的是为什么。\n" +
        "3. 练习通过就把这一关记成「练习通过」。没通过就换一种更简单的讲法再讲一次" +
        (pre ? "；还是不行，就带我回去补先修" + pre : "") + "。",
    };
    if (st === "practiced") return {
      title: "下一步：举一反三",
      text: "【xgteacher 自学闯关 · 举一反三】\n请用 xgteacher-self-study-skills 技能继续这一关。\n阶段：举一反三（transfer）\n" + head +
        "我现在：练习已经通过了（两颗星）\n这一步请你：\n" +
        "1. 出几道换了情境、比练习稍难一点的题，看我能不能把「" + s.name + "」用到新问题上。\n" +
        "2. " + backLine() + "你给我反馈：哪里想对了、卡在哪里、还可以怎么想。\n" +
        "3. 通过了就把这一关点亮成三颗星，并告诉我下一关可以去哪；没通过就带我回到练习关再补一补。",
    };
    return null;
  }

  // 「我已经会了」：不讲解，直接出一组更难的题，过了就点亮（learn/skip.md）
  function skipPrompt(hit) {
    const s = hit.s;
    return "【xgteacher 自学闯关 · 跳关挑战】\n请用 xgteacher-self-study-skills 技能给我做这一关的跳关挑战。\n阶段：跳关（skip）\n" +
      "知识点编号：" + s.id + "（" + s.name + "）\n位置：" + where(hit) + "\n学习者：" + who() + "\n" +
      "我现在：我觉得这一关我已经会了，不想从头学\n这一步请你：\n" +
      "1. 不用讲解，直接出一组比练习难一点的题（至少 5 道，覆盖这些要点：" + pointsOf(s) + "；其中 1–2 道举一反三）。\n" +
      "2. " + backLine() + "\n" +
      "3. 过了就把这一关直接点亮成三颗星；没过就告诉我哪里不会，再从讲解开始学这一关。";
  }

  // 这一关已经点亮时，推荐接着去哪一关
  function nextAfter(hit) {
    const ch = hit.ch, id = hit.s.id;
    const pick = (list) => list.find((x) => { const f = findStage(x); return !isDone(state(x)) && (f ? unlocked(f.ch, x) : false); });
    const inner = ch.roads.filter((r) => r[0] === id).map((r) => r[1]);
    const same = ch.stages.slice().sort(byPath).map((x) => x.id);
    const here = bookRank(bookOf(ch.id));
    const far = (hit.s.unlocksFar || []).filter((x) => bookRank(bookOf(x)) >= here);
    const n = pick(inner) || pick(same) || pick(far);
    return n ? findStage(n) : null;
  }

  // 打开一册时停在哪个单元：正在学的那关所在单元，否则第一个还没学完的
  function startChapter(bookId) {
    const book = DATA[bookId];
    const cur = book.chapters.find((c) => c.stages.some((s) => s.id === P.current));
    const firstOpen = book.chapters.find((c) => c.stages.some((s) => !isDone(state(s.id))));
    return (cur || firstOpen || book.chapters[0]).id;
  }

  return {
    XG, BOOKS, DATA, P, learner, inPanel: !!inPanel,
    state, uniqueStages, tally, bookRank, prereqsOf, unlocked, findStage,
    where, pointsOf, unitPrompt, promptFor, skipPrompt, nextAfter, startChapter, unitMarks, unitReviewPrompt, unitExplorePrompt,
  };
}
