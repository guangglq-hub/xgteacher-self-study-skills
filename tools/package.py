"""把技能包打成 zip，并生成网站上用的版本信息。

    python3 -I tools/package.py           → dist/xgteacher-self-study-skills.zip（家长在 WorkBuddy 上传用）
                                            dist/site/skills/xgteacher-self-study-skills/latest.json + 带版本号的 zip
    python3 -I tools/package.py --site    另外复制到 AIEDU 网站的 web/public/skills/xgteacher-self-study-skills/
                                            （旧版本的 zip 会删掉，只留最新一个），随网站一起发布
    python3 -I tools/package.py --changelog-only [--site]
                                          只重新生成 changelog.json（官网「更新记录」页用），不构建、不打包

changelog.json 按版本列出每次新增的说明：从 git 里 version.json 的历史 + 工作区当前的 version.json 算出来，
notes 里比上一个版本多出来的条目就是这个版本的更新，所以发版时照旧往 notes 里加新条目就行。

发版前先改 xgteacher-self-study-skills/version.json 里的 version、date、notes。
先构建页面（ui/ 里的 Vue 源码 → assets/map/map.html，需要本机有 Node），再跑测试，测试不过不打包。
用户那边拿到的是构建好的单个 HTML，不需要 Node。
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = "xgteacher-self-study-skills"
SKIP_DIRS = {"__pycache__", ".DS_Store"}
# ~/AIEDU-skills/AIEDU-self-study-skills → the website lives in the sibling ~/AIEDU folder.
SITE_PUBLIC = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "AIEDU", "web", "public", "skills", NAME)


def build_zip(src, out):
    n = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for d, dirs, files in os.walk(src):
            dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
            for f in sorted(files):
                if f in SKIP_DIRS or f.endswith(".pyc"):
                    continue
                p = os.path.join(d, f)
                z.write(p, os.path.join(NAME, os.path.relpath(p, src)))
                n += 1
    return n


def build_pages():
    """ui/ 里的 Vue 页面构建成技能包里的单文件 HTML（第一次会先装依赖）。"""
    ui = os.path.join(ROOT, "ui")
    npm = shutil.which("npm")
    if not npm:
        sys.exit("没找到 npm：页面是 Vue 写的，打包前要先构建（装 Node 后再试）")
    if not os.path.isdir(os.path.join(ui, "node_modules")):
        subprocess.run([npm, "ci" if os.path.exists(os.path.join(ui, "package-lock.json")) else "install"], cwd=ui, check=True)
    r = subprocess.run([npm, "run", "build"], cwd=ui, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-2000:], r.stderr[-2000:])
        sys.exit("页面构建失败，不打包")
    print(r.stdout.strip().splitlines()[-1])


VERSION_JSON = f"{NAME}/version.json"

# 1.7.0 发布后的一批开发提交沿用了旧版本号。用官网实际发布的提交固定该版说明，
# 否则这些开发记录会被归入 1.7.0，原有说明又会重复出现在 1.7.1。
PUBLISHED_SNAPSHOTS = {"1.7.0": "9001de211921f562c7ea30628c8586657d79e55b"}


def _version_snapshots():
    """version.json 每次提交的内容（从旧到新），最后加上工作区当前的；没有 git 时只有当前的。"""
    snaps = []
    r = subprocess.run(["git", "log", "--reverse", "--format=%H", "--", VERSION_JSON], cwd=ROOT, capture_output=True, text=True)
    revisions = r.stdout.split() if r.returncode == 0 else []
    pinned = {v: rev for v, rev in PUBLISHED_SNAPSHOTS.items() if rev in revisions}
    for h in revisions:
        s = subprocess.run(["git", "show", f"{h}:{VERSION_JSON}"], cwd=ROOT, capture_output=True, text=True)
        try:
            snapshot = json.loads(s.stdout)
            if pinned.get(snapshot.get("version"), h) == h:
                snaps.append(snapshot)
        except ValueError:
            continue
    with open(os.path.join(ROOT, VERSION_JSON), encoding="utf-8") as f:
        snaps.append(json.load(f))
    return snaps


def build_changelog():
    """按版本整理更新说明，新的在前：{name, releases: [{version, date, notes}]}。"""
    last = {}  # 每个版本最后一次的 version.json
    order = []
    for v in _version_snapshots():
        if v.get("version") not in last:
            order.append(v["version"])
        last[v["version"]] = v
    seen, releases = set(), []
    for version in order:
        v = last[version]
        notes = [n for n in v.get("notes", []) if n not in seen]
        seen.update(v.get("notes", []))
        if notes:
            releases.append({"version": version, "date": v.get("date", ""), "notes": notes})
    return {"name": NAME, "releases": releases[::-1]}


def write_changelog(site):
    path = os.path.join(site, "changelog.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(build_changelog(), f, ensure_ascii=False, indent=1)
    return path


def changelog_only():
    site = os.path.join(ROOT, "dist", "site", "skills", NAME)
    os.makedirs(site, exist_ok=True)
    path = write_changelog(site)
    print(f"更新记录：{path}")
    if "--site" in sys.argv:
        os.makedirs(SITE_PUBLIC, exist_ok=True)
        shutil.copy2(path, os.path.join(SITE_PUBLIC, "changelog.json"))
        print(f"已复制到网站目录：{SITE_PUBLIC}")


def main():
    if "--changelog-only" in sys.argv:
        return changelog_only()
    build_pages()
    # 打包期间创建的临时工作区不计入官网的真实使用量。
    t = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=ROOT,
                       env=dict(os.environ, XG_USAGE_OFF="1"), capture_output=True, text=True)
    if t.returncode != 0:
        print(t.stdout[-2000:], t.stderr[-2000:])
        sys.exit("测试没通过，不打包")
    print("\n".join(t.stderr.strip().splitlines()[-3:]))
    src = os.path.join(ROOT, NAME)
    with open(os.path.join(src, "version.json"), encoding="utf-8") as f:
        ver = json.load(f)
    out_dir = os.path.join(ROOT, "dist")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, NAME + ".zip")
    n = build_zip(src, out)
    data = open(out, "rb").read()

    # 网站上的版本信息：技能每天最多读一次，有新版本就提醒家长
    site = os.path.join(out_dir, "site", "skills", NAME)
    os.makedirs(site, exist_ok=True)
    zname = f"{NAME}-{ver['version']}.zip"
    base = ver["updateUrl"].rsplit("/", 1)[0]
    latest = {"name": NAME, "version": ver["version"], "date": ver["date"], "notes": ver["notes"],
              "url": f"{base}/{zname}", "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}
    for old in os.listdir(site):
        if old.endswith(".zip"):
            os.remove(os.path.join(site, old))
    shutil.copy2(out, os.path.join(site, zname))
    with open(os.path.join(site, "latest.json"), "w", encoding="utf-8") as f:
        json.dump(latest, f, ensure_ascii=False, indent=1)
    write_changelog(site)
    print(f"{out}  v{ver['version']}  {n} 个文件  {len(data) / 1024 / 1024:.1f} MB")
    print(f"网站文件：{site}/latest.json、changelog.json、{zname}")

    if "--site" in sys.argv:
        os.makedirs(SITE_PUBLIC, exist_ok=True)
        for old in os.listdir(SITE_PUBLIC):
            if old.endswith(".zip"):
                os.remove(os.path.join(SITE_PUBLIC, old))
        for f in (zname, "latest.json", "changelog.json"):
            shutil.copy2(os.path.join(site, f), os.path.join(SITE_PUBLIC, f))
        print(f"已复制到网站目录：{SITE_PUBLIC}（随 AIEDU 网站发布后生效：{ver['updateUrl']}）")


if __name__ == "__main__":
    main()
