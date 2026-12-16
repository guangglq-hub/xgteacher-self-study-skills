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
  // 先找刚选的单元，共享关卡没有指定单元才按它自己的册查。
  function findStage(id, chapterId) {
    if (chapterId) {
      const book = DATA[bookOf(chapterId)];
      const ch = book?.chapters.find((c) => c.id === chapterId);
      const s = ch?.stages.find((x) => x.id === id);
      if (s) return { s, ch, book };
    }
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
  // 这句话是以孩子的名义发给 AI 的，分量比技能里的规则重：有专门画板的要写成「主动开」，不能写成「需要时才用」
  // （以前写「需要看变化时才用右侧画板」，AI 就总等孩子开口才开图）。s.demo 是按知识点名字配上的专门画板；
  // s.demoMaybe 是按小节、单元名字配上的，不一定贴合，让 AI 先判断；都没有就以对话为主。
  const explainLine = (s) => "按 learn/explain.md 在对话里和我一问一答，每次问一句就停，等我回答，也让我随时追问。" +
    (/^[一二三四1-4]年级$/.test(learner.grade) ? "每次只讲一个点，最多两个相关的点。" : "") +
    (s && s.demo ? "这一关有现成的「" + s.demo + "」画板：一开始讲就在右侧打开它（参数用 kg.py node 返回的 demo，先核对初始数值合不合这一关和我的年级，不合就改），让我边动手边回答，不用等我要。"
     : s && s.demoMaybe ? "图谱给这一关配了一张「" + s.demoMaybe + "」画板，但不一定贴合：你先判断它能不能帮我看懂，合适再打开，不合适就在对话里一问一答。"
     : "这一关没有专门的画板，我们主要在对话里一问一答；图确实能帮上忙时你再打开。") +
    "沿用同一张图，不在画板上答题。听出我明白了就擦掉这张图。";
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

  // 同一个知识点可以属于不同章节。先确定孩子点的单元，再在单元里挑起点。
  function unitLocation(ch) {
    const book = DATA[bookOf(ch.id)], tu = tally(ch.stages);
    return "单元编号：" + ch.id + "\n单元：" + (book ? where({ book, ch }) : "第" + CN[ch.order - 1] + "单元《" + ch.name + "》") + "（共 " + tu.total + " 关，已点亮 " + tu.done + " 关）\n";
  }
  // 学一整个单元：从这个单元里第一关还没学会、已经解锁的开始
  function unitPrompt(ch) {
    const order = ch.stages.slice().sort(byPath);
    const start = order.find((s) => !isDone(state(s.id)) && unlocked(ch, s.id)) || order.find((s) => !isDone(state(s.id)));
    return "【xgteacher 自学闯关 · 学一个单元】\n请用 xgteacher-self-study-skills 技能带我学这个单元。\n" +
      unitLocation(ch) +
      "学习者：" + who() + "\n" +
      (start ? "从这一关开始：" + start.id + "（" + start.name + "）\n" : "") +
      "这一步请你：\n1. 按闯关地图的顺序，一关一关带我学，每一关都走 讲解 → 我用自己的话讲一遍 → 练习 → 举一反三。\n" +
      explainLine(start) + "\n2. " + backLine() + "\n3. 每过一关就更新我的闯关地图，告诉我下一关是什么；一次不要学太多，我说累了就停。";
  }

  // ---------- 单元小结：复习从第一关点亮起开放，全部点亮后可挑战一道难题
  const unitMarks = (chId) => ((P.units || {})[chId]) || {};
  function unitHead(ch, kind, step) {
    const lit = ch.stages.filter((s) => isDone(state(s.id)));
    return "【xgteacher 自学闯关 · " + kind + "】\n请用 xgteacher-self-study-skills 技能带我做" + kind + "。\n阶段：" + kind + "（" + step + "）\n" +
      unitLocation(ch) +
      "学习者：" + who() + "\n" +
      "已经点亮的关卡：" + (lit.map((s) => s.id + "（" + s.name + "）").join("、") || "还没有") + "\n" +
      "先读 learn/unit.md，用 kg.py scope " + ch.id + " 核对出题范围。发题前请只看题面和图，逐问检查有没有第二种合理读法，消除歧义后再发给我。\n";
  }
  function unitReviewPrompt(ch) {
    return unitHead(ch, "单元复习", "review") + "这一步请你：\n" +
      "1. 出 3–5 道挑战题（全部 level 3），主考本单元已点亮的知识点，覆盖至少 reviewMinNodes 个。至少两道用分问或写过程的形式，至少一半综合多个知识点。\n" +
      "2. " + backLine() + "\n3. 告诉我这个单元哪几个知识点最稳、哪几个要再练一练。复习不加星，过了在单元小结上记一笔。";
  }
  function unitExplorePrompt(ch) {
    return unitHead(ch, "一道难题", "explore") + "这一步请你：\n" +
      "1. 只出一道压轴大题（1 道 apply，level 3），同一个题干下有 2–5 个层层递进的小问，后面用到前面的结论，最后一问最难。\n" +
      "2. 围绕本单元综合多个知识点，可以用同科以前单元和以前册的知识，不用以后才学的内容。按我的年级出题，做完逐问讲评。\n" +
      "3. " + backLine() + "难题不加星，过了给我这个单元的难题徽章。";
  }

  // ---------- 科目弹窗：从头开始学 / 学过了直接摸底，发给 AI 的话（kind: start | diagnose）
  function subjectPrompt(t, kind) {
    const head = "【xgteacher 自学闯关 · " + (kind === "start" ? "从头开始学" : "摸底") + "】\n学科：" + t.name + "（" + t.id + "）\n学习者：" + who() + "\n";
    if (kind === "start") return head + "我想从头开始学" + t.name + "（" + (t.state === "later" ? t.startText + "，提前学" : "还没学过") + "）。\n这一步请你：\n" +
      "1. 用 learner.py add-subject --subject " + t.id + " --from-start 从第一册第一单元开始，不用摸底；\n" +
      "2. 带我从第一关开始，先讲讲" + t.name + "是学什么的；\n3. " + backLine();
    return head + "我" + (t.state === "later" ? "自学过" : "学过一些") + t.name + "，想直接摸底。\n这一步请你：\n" +
      "1. 先问我" + t.name + "学到哪一册的第几单元；\n" +
      "2. " + (t.state === "diagnose" ? "（" + t.name + "已经在档案里）" : "用 learner.py add-subject 加上" + t.name + "（--book、--unit 按我说的），") + "再按 routes/plan.md 的 B 节只考学过的单元；\n" +
      "3. 做完告诉我从哪一关接着学，带我回学习台看" + t.name + "地图。";
  }

  // ---------- 错题本：消错题（再挑战 / 再练一组）、录入卷子上的错题；网页文件里改错因、消掉也走复制
  const subjName = () => XG.subjectName || "";
  const mqText = (m) => ((m.q && ((m.q.scene ? m.q.scene + " " : "") + (m.q.q || ""))) || "").replace(/\s+/g, " ").slice(0, 60);
  function mistakeRedoPrompt(list) {
    return "【xgteacher 自学闯关 · 消错题】\n请用 xgteacher-self-study-skills 技能给我出消错题的同类题。\n学科：" + subjName() + "\n学习者：" + who() + "\n" +
      "错题编号：" + list.map((m) => m.id).join(",") + "\n" +
      list.map((m, k) => (k + 1) + ". " + (m.nodeName || "（还没对到知识点）") + "：" + mqText(m) + "（错因：" + ((XG.mistakes && XG.mistakes.causes[m.cause]) || "待分析") + "）").join("\n") + "\n" +
      "这一步请你：\n1. 用 mistakes.py show --ids 看原题和错因，按 learn/mistakes.md 每道错题出 2 道同类题（同一个知识点、同一种题型，换数字或换情境，针对我的错因）。\n" +
      "2. " + backLine() + "\n3. 一道错题的同类题全部一次做对，它就可以消了，我自己决定消不消。";
  }
  // f：表单（题目、过程、正确答案、来源）；photos：学习台存好的照片（{ path, abs }），小高老师打开 abs 看
  function mistakeEntryPrompt(f, photos) {
    const ps = photos || [], models = ((XG.mistakes && XG.mistakes.models) || []).join("、");
    return "【xgteacher 自学闯关 · 录入错题】\n请用 xgteacher-self-study-skills 技能帮我分析一道错题，登记进错题本。\n学科：" + subjName() + "\n学习者：" + who() + "\n" +
      (f.source ? "来源：" + f.source + "\n" : "") +
      (ps.length ? "题目照片（" + ps.length + " 张，请打开看）：\n" + ps.map((p) => p.abs).join("\n") + "\n" : "") +
      "题目：" + (f.q.trim() ? "\n" + f.q.trim() : "见照片") + "\n我的解题过程和答案：\n" + (f.work.trim() || (ps.length ? "（见照片）" : "（没写）")) + "\n" +
      "正确答案：" + (f.answer.trim() || "（不知道，请你算）") + "\n" +
      "这一步请你：\n" +
      (ps.length ? "0. 先把照片里的题目和我写的过程转成文字给我核对；看不清就告诉我哪里看不清，我重拍。\n" : "") +
      "1. 按 routes/remedy.md，先问我当时是怎么想的，再对到知识点、判断错因（审题不清 / 概念误解 / 思路错误 / 方法不对 / 计算粗心 / 未思考）。\n" +
      "2. 先顺着我的过程告诉我错在哪一步，再给完整的解法；我用的是别的解法，就先帮我把我的路走完。\n" +
      "3. 用 mistakes.py add 登记进错题本" + (ps.length ? "（photos 写上面的照片路径）" : "") + "。" +
      (models ? "\n4. 这道题如果是几何压轴、要好几步推理的难题，先提醒我可以把模型换成 " + models + " 这类高等级模型再算。" : "");
  }
  function mistakeEditPrompt(m, action, cause) {
    return "【xgteacher 自学闯关 · 错题本】\n学科：" + subjName() + "\n学习者：" + who() + "\n错题编号：" + m.id + "（" + mqText(m) + "）\n" +
      (action === "clear" ? "这道题的同类题我已经全部做对了，请用 mistakes.py clear --id " + m.id + " 把它消掉。"
        : "这道题我觉得错因是「" + XG.mistakes.causes[cause] + "」，请用 mistakes.py cause --id " + m.id + " --cause " + cause + " --by child 改一下。");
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
        "1. 按我的年龄和年级，用我听得懂的话讲「" + s.name + "」。" + explainLine(s) + "我说听不懂，就换一种更简单的讲法。\n" +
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
    const pick = (list) => list.find((x) => { const f = findStage(x, ch.id); return !isDone(state(x)) && (f ? unlocked(f.ch, x) : false); });
    const inner = ch.roads.filter((r) => r[0] === id).map((r) => r[1]);
    const same = ch.stages.slice().sort(byPath).map((x) => x.id);
    const here = bookRank(bookOf(ch.id));
    const far = (hit.s.unlocksFar || []).filter((x) => bookRank(bookOf(x)) >= here);
    const n = pick(inner) || pick(same) || pick(far);
    return n ? findStage(n, ch.id) : null;
  }

  // 打开一册时停在哪个单元：正在学的那关所在单元，否则第一个还没学完的
  function startChapter(bookId) {
    const book = DATA[bookId];
    const cur = book.chapters.find((c) => P.currentChapter ? c.id === P.currentChapter : c.stages.some((s) => s.id === P.current));
    const firstOpen = book.chapters.find((c) => c.stages.some((s) => !isDone(state(s.id))));
    return (cur || firstOpen || book.chapters[0]).id;
  }

  return {
    XG, BOOKS, DATA, P, learner, inPanel: !!inPanel,
    state, uniqueStages, tally, bookRank, prereqsOf, unlocked, findStage,
    where, pointsOf, unitPrompt, promptFor, skipPrompt, nextAfter, startChapter, unitMarks, unitReviewPrompt, unitExplorePrompt, subjectPrompt,
    mistakeRedoPrompt, mistakeEntryPrompt, mistakeEditPrompt,
  };
}
