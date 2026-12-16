"""可选浏览器回归检查。在装有 Playwright 和 Chromium 的环境运行 python3 tools/check_panel_layout.py。"""
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from playwright.sync_api import expect, sync_playwright

SKILL = Path(__file__).resolve().parents[1] / "xgteacher-self-study-skills"
PRACTICE = {"node": "math_3a_rjb_cpt26", "step": "practice", "items": [
    {"type": "fill", "q": "八分之三的分子是多少？", "answer": "3", "hint": "看分数线上面的数。"},
    {"type": "fill", "q": "3/8 读作什么？", "answer": "八分之三"},
    {"type": "choice", "q": "哪个分数最大？", "options": ["1/8", "1/3", "1/2", "1/4"], "answer": 2},
    {"type": "truefalse", "q": "任意切成三块，每块都是三分之一。", "answer": False},
    {"type": "multi", "q": "哪些分数大于 1/4？", "options": ["1/8", "1/3", "1/2", "1/5"], "answer": [1, 2]},
    {"type": "match", "q": "把分数与读法连起来。", "pairs": [["1/2", "二分之一"], ["2/3", "三分之二"]]},
    {"type": "order", "q": "从小到大排序。", "items": ["1/8", "1/4", "1/2"]},
]}


def build(home, source, script="practice"):
    cmd = [sys.executable, "-B", SKILL / f"scripts/{script}.py", "build"]
    if script == "demo":
        cmd.append("--file")
    cmd.extend([source, "--home", home])
    result = subprocess.run(cmd, cwd=home, text=True, capture_output=True, env=dict(os.environ, XG_UPDATE_OFF="1"))
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return Path(json.loads(result.stdout)["page"]).as_uri()


def button(page, selector, label, anchor=None):
    # 在 click 自动滚动前检查整个按钮的位置和中心点是否可以点击。
    answering = selector in ("#okBtn", "#nextBtn")
    target = page.locator(("#card .qbtns " if answering else ".qbtns ") + selector)
    assert target.is_visible() and target.is_enabled(), f"{selector} 不可用"
    if label:
        assert target.inner_text().strip() == label, f"{selector} 应为「{label}」"
    rect = target.bounding_box()
    x, y, w, h = (rect[k] for k in ("x", "y", "width", "height"))
    view = page.viewport_size
    assert h == 44 and 0 <= x <= view["width"] - w and 0 <= y <= view["height"] - h, (selector, rect)
    if answering:
        card = page.locator("#card").bounding_box()
        top = y - card["y"]
        right = card["x"] + card["width"] - (x + w)
        assert w == 112 and abs(top - 9) <= 1 and 13 <= right <= 29, \
            f"{selector} 应固定在题卡右上角，实测宽 {w}、距顶 {top}、距右 {right}"
    else:
        assert 0 <= view["height"] - (y + h) <= 80, f"{selector} 未固定在底部 {rect}"
    assert target.evaluate("""el => {
        const r = el.getBoundingClientRect();
        return !scrollY && el.contains(document.elementFromPoint(r.x + r.width/2, r.y + r.height/2));
    }"""), f"{selector} 被遮挡或整页发生滚动"
    if anchor:
        assert all(abs(anchor[k] - rect[k]) <= 1 for k in rect), f"{selector} 移位 {anchor} → {rect}"
    return rect


def answer(page, it):
    kind, value = it["type"], it.get("answer")
    if kind == "fill":
        if str(value).isdigit():
            for digit in value:
                page.locator(f'[data-pad="{digit}"]').click()
        else:
            page.locator("#fillIn").fill(value)
    elif kind == "solve":
        page.locator("#workIn").fill("\n".join(it["steps"]))
        if value is not None:
            page.locator("#fillIn").fill(value)
    elif kind in ("choice", "truefalse", "multi"):
        for key in value if kind == "multi" else [value]:
            page.locator(f'#area .opt[data-k="{str(key).lower()}"]').click()
    elif kind == "match":
        for i in range(len(it["pairs"])):
            for side in ("L", "R"):
                page.locator(f'[data-side="{side}"][data-k="{i}"]').click()
    elif kind == "order":
        for i in range(len(it["items"])):
            page.locator(f'[data-pool="{i}"]').click()


def check_demo_width(page):
    # 重置按钮一旦越过右边界，Playwright 会在点击时自动横向滚动，掩盖窄屏溢出。
    width = page.evaluate("document.documentElement.scrollWidth")
    assert width <= page.viewport_size["width"], f"画板横向溢出，视口 {page.viewport_size}，页面宽 {width}"
    expect(page.locator("#reset")).to_be_in_viewport(ratio=1)


def check_demo(page, url):
    page.goto(url)
    check_demo_width(page)
    slider = page.locator("#range-index")
    slider.press("End")
    minus = page.locator(".rail button").first
    box = minus.bounding_box()
    assert box["width"] == box["height"] == 44
    assert page.locator("#reset").bounding_box()["height"] == 36
    assert page.locator("#note").inner_text()
    # 每次都点同一对坐标，避免 locator.click 自动跟随按钮，漏掉说明文字引起的位移。
    for index in ("2", "1"):
        page.mouse.click(box["x"] + 22, box["y"] + 22)
        assert slider.input_value() == index and not page.locator("#note").inner_text()
        assert minus.bounding_box() == box
    page.locator("#reset").click()
    assert slider.input_value() == "0"
    return page.locator(".sheet").bounding_box()


def check_fraction(page, shape):
    check_demo_width(page)
    parts = page.locator("#plot [data-part]")
    expect(parts).to_have_count(8)
    # data-part 由图号和份号组成。单图是第 0 组，重置后 Tab 应落在第 0 份。
    keys = [f"0-{i}" for i in range(8)]
    assert not page.locator("input[type=range]:visible, #controls button:visible").count()
    board = page.locator("#board").bounding_box()
    x, y, w, h = (board[k] for k in ("x", "y", "width", "height"))

    def point(i):
        if shape == "bar":
            b = page.locator(f'#plot [data-part="{keys[i]}"]').bounding_box()
            return b["x"] + b["width"] / 2, b["y"] + b["height"] / 2
        # 圆饼从十二点钟方向顺时针编号。取扇区内部，避开边界和圆心。
        angle = (i + .5) * math.tau / 8
        r = (min(w, h) / 2 - 15) * .7
        return x + w / 2 + r * math.sin(angle), y + h / 2 - r * math.cos(angle)

    def shaded(indices):
        actual = parts.evaluate_all("""els => Object.fromEntries(els.map(
            el => [el.dataset.part, el.getAttribute('aria-pressed')]))""")
        assert actual == {key: str(i in indices).lower() for i, key in enumerate(keys)}, (shape, indices, actual)
        assert f"{len(indices)}/8" in page.locator("#value").inner_text()

    shaded({0})
    page.mouse.click(x + 3, y + 3)
    shaded({0})
    page.mouse.click(*point(5))
    shaded({0, 5})
    page.mouse.click(*point(5))
    shaded({0})
    page.mouse.click(*point(3))
    # 中间已有颜色，划过它时仍然沿用起点的涂色或擦除动作。
    for start, end, expected in [(2, 4, {0, 2, 3, 4}), (4, 2, {0})]:
        page.mouse.move(*point(start))
        page.mouse.down()
        page.mouse.move(*point(3), steps=5)
        page.mouse.move(*point(end), steps=5)
        page.mouse.up()
        shaded(expected)
    page.mouse.click(*point(6))
    shaded({0, 6})
    page.locator("#reset").click()
    shaded({0})
    page.keyboard.press("Tab")
    focused = page.locator("#plot [data-part]:focus")
    expect(focused).to_have_attribute("data-part", keys[0])
    page.keyboard.press("ArrowRight")
    expect(focused).to_have_attribute("data-part", keys[1])
    shaded({0})
    page.keyboard.press("Space")
    shaded({0, 1})
    page.keyboard.press("Enter")
    shaded({0})
    page.keyboard.press("ArrowLeft")
    expect(focused).to_have_attribute("data-part", keys[0])
    shaded({0})


def check_fractions(home, browser):
    for shape in ("bar", "circle"):
        source = home / f"fraction-{shape}.json"
        source.write_text(json.dumps({"node": "math_3a_rjb_cpt26", "type": "fraction", "title": "八等份",
                                      "parts": 8, "shade": 1, "shape": shape}), encoding="utf-8")
        url = build(home, source, "demo")
        for width, height in ((320, 432), (700, 712)):
            print(f"检查分数涂色 {shape} {width} × {height}", flush=True)
            page = browser.new_page(viewport={"width": width, "height": height})
            page.set_default_timeout(4000)
            page.goto(url)
            check_fraction(page, shape)
            page.close()


def check_diagram_bounds(home, browser):
    """复现右侧 iframe。读数改变高度、视口缩窄或滑块拉到端点时，图形本身不能被 SVG 裁掉。"""
    cases = [
        ({"type": "concept", "node": "chemistry_9a_rjb_cpt3", "with": ["chemistry_9a_rjb_cpt5"]}, []),
        ({"type": "pulley", "node": "physics_8b_rjb_cpt90", "kind": "block2"}, [{"kind": 3}]),
        ({"type": "angle", "node": "math_4a_rjb_cpt1", "mode": "measure"}, [{"a": 270}]),
        ({"type": "angle", "node": "math_4a_rjb_cpt1", "mode": "parallel"},
         [{"t": 30, "tilt": 20}, {"t": 90, "tilt": -20}, {"t": 150, "tilt": -20}]),
        ({"type": "spring", "node": "physics_8b_rjb_cpt17"}, [{"n": 10}]),
        ({"type": "friction", "node": "physics_8b_rjb_cpt26"}, [{"F": 12}]),
        ({"type": "ohm", "node": "physics_9_rjb_cpt76", "mode": "rheostat"}, []),
        ({"type": "reaction", "node": "chemistry_9a_rjb_cpt3", "reaction": "ch4"}, [{"k0": 9}]),
    ]
    wrapper = home / "diagram-frame.html"
    wrapper.write_text('<style>body {margin:0} iframe {width:100vw;height:100vh;border:0}</style><iframe></iframe>')
    p = browser.new_page()
    p.set_default_timeout(4000)
    p.goto(wrapper.as_uri())
    frame = p.frames[1]
    for spec, changes in cases:
        source = home / "diagram.json"
        source.write_text(json.dumps(dict(spec, title="检查画板")), encoding="utf-8")
        frame.goto(build(home, source, "demo"))
        # 同一张图在宽、窄视口间切换，列数变化时也要重新给卡片留位。
        for width, height in ((980, 432), (320, 432), (540, 650)):
            p.set_viewport_size({"width": width, "height": height})
            frame.locator("#reset").click()
            for change in [{}, *changes]:
                clipped = frame.evaluate("""async change => {
                    for (const [key, value] of Object.entries(change)) {
                        const slider = document.getElementById("range-" + key);
                        slider.value = value;
                        slider.dispatchEvent(new Event("input", {bubbles: true}));
                    }
                    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
                    const board = document.getElementById("board").getBoundingClientRect();
                    const plot = document.getElementById("plot");
                    const box = plot.getBoundingClientRect();
                    if (!box.width || !box.height) return ["空图"];
                    return [...plot.querySelectorAll("text, [data-handle], rect")].filter(el => {
                        if (el.closest("defs, clipPath")) return false;
                        const r = el.getBoundingClientRect();
                        return r.left < board.left - 1 || r.right > board.right + 1 ||
                            r.top < board.top - 1 || r.bottom > board.bottom + 1;
                    }).map(el => el.textContent || el.getAttribute("aria-label") || el.tagName);
                }""", change)
                assert not clipped, (spec, width, height, change, clipped)
            if spec["type"] == "concept":
                last = frame.locator("#plot [data-card]").last
                last.click()
                expect(last).to_have_attribute("aria-pressed", "true")
    p.close()
    print("窄屏卡片、物理演示、角度标注和配平表通过")


def check_practice(page, url, sheet):
    page.goto(url)
    items = page.evaluate("window.XG_PRACTICE.items")
    labels = {"practice": "开始闯关", "review": "开始复习", "explore": "开始第 1 问"}
    start = page.locator(".overview .center #startBtn")
    assert start.is_visible() and start.is_enabled() and not page.locator(".qbtns #startBtn").count()
    assert start.inner_text().strip() == labels[page.evaluate("window.XG_PRACTICE.step")]
    # 必须在首次点击之前就完整可见，避免 Playwright 自动滚动掩盖窄屏裁切。
    expect(start).to_be_in_viewport(ratio=1)
    rect = start.bounding_box()
    view = page.viewport_size
    assert abs(rect["x"] + rect["width"] / 2 - view["width"] / 2) <= 1, f"开始按钮未水平居中 {rect}"
    rules = page.locator(".overview .center .rules").bounding_box()
    gap = rect["y"] - rules["y"] - rules["height"]
    assert gap >= 0 and (view["height"] <= 540 or gap <= 40), f"开始按钮应紧跟说明，实测间距 {gap}"
    start.click()
    anchor = None
    for i, it in enumerate(items, 1):
        scroll = page.locator("#questionScroll:not(.slide-out)")
        scroll.wait_for()
        assert scroll.evaluate("el => el.scrollWidth <= el.clientWidth && el.scrollTop === 0"), f"第 {i} 题初始视口溢出或没有回到题首"
        card = page.locator("#card").bounding_box()
        assert abs(card["x"] - sheet["x"]) <= 1 and abs(card["width"] - sheet["width"]) <= 1, \
            f"第 {i} 题与画板没有左右对齐，题卡 {card}，画板 {sheet}"
        assert it["q"] in page.locator(".q").text_content(), f"未切换至第 {i} 题"
        assert not page.locator(".pad-ok, .pad button:text-is('确定')").count(), "键盘不应重复提供确定"
        assert not page.locator("#nextBtn").is_visible()
        auto = it["type"] in ("choice", "truefalse")
        label = "记下过程" if it["type"] == "solve" and "answer" not in it else "确定"
        if auto:
            assert not page.locator("#okBtn").is_visible(), "单选、判断应直接作答"
            assert "自动提交" in page.locator("#card .qbtns").inner_text()
        else:
            anchor = button(page, "#okBtn", label, anchor)
        if it.get("hint"):
            hint = page.locator("#card .qbtns #hintBtn")
            box = hint.bounding_box()
            assert box["height"] == 36
            if not auto:
                gap = anchor["x"] - box["x"] - box["width"]
                assert 0 <= gap <= 12 and abs(box["y"] + 18 - anchor["y"] - 22) <= 1, "提示应紧邻确定按钮左侧"
            hint.click()
            expect(page.locator("#bubble")).to_be_in_viewport()
        if it.get("part") == 4:
            page.locator(".previous summary").click()
            assert scroll.evaluate("""el => {
                el.scrollTop = el.scrollHeight;
                return el.scrollTop > 0 && /auto|scroll/.test(getComputedStyle(el).overflowY);
            }"""), "长题干应能独立滚动"
            button(page, "#okBtn", label, anchor)
        answer(page, it)
        if not auto:
            button(page, "#okBtn", label, anchor)
            page.locator("#okBtn").click()
        assert not page.locator("#okBtn").is_visible()
        next_label = "看结果" if i == len(items) else "下一问" if it.get("part", 0) < it.get("parts", 0) else "下一题"
        anchor = button(page, "#nextBtn", next_label, anchor)
        page.locator("#nextBtn").click()
    end = button(page, "#copyRec", "复制学习记录")
    assert abs(end["x"] + end["width"] - anchor["x"] - anchor["width"]) <= 1, "复制按钮应与答题按钮右对齐"
    scored = sum(it["type"] != "solve" or "answer" in it for it in items)
    assert page.locator(".stats .stat b").first.inner_text() == f"{scored}/{scored}", "客观题应全部一次答对"


def main():
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        home = Path(tmp)
        regular = home / "practice.json"
        regular.write_text(json.dumps(PRACTICE, ensure_ascii=False), encoding="utf-8")
        examples = SKILL / "build/examples"
        urls = [build(home, src) for src in (regular, examples / "junior.json", examples / "review.json")]
        demo = home / "demo.json"
        demo.write_text(json.dumps({
            "node": "biology_7a_rjb_cpt101", "type": "series", "mode": "bar", "title": "种子萌发",
            "xLabel": "天数", "yLabel": "已萌发（粒）", "points": [
                {"x": 1, "y": 0}, {"x": 2, "y": 2}, {"x": 3, "y": 7}, {"x": 4, "y": 9, "note": "还有一粒没有萌发。"}],
        }, ensure_ascii=False), encoding="utf-8")
        demo_url = build(home, demo, "demo")
        browser = pw.chromium.launch()
        check_fractions(home, browser)
        check_diagram_bounds(home, browser)
        for width in (320, 480, 700, 980):
            for height in (432, 712):
                print(f"检查 {width} × {height}", flush=True)
                page = browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
                page.set_default_timeout(4000)
                sheet = check_demo(page, demo_url)
                for url in urls:
                    check_practice(page, url, sheet)
                page.close()
        browser.close()
        print("画板、普通练习、一道难题和复习均通过")


if __name__ == "__main__":
    main()
