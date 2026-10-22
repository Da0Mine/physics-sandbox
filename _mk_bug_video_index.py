# -*- coding: utf-8 -*-
"""_mk_bug_video_index.py —— 给 `bug_videos/` 生成一个**逐条点播**的索引页。

读 `bug_videos/_index.json`（渲染器写的账）+ `bug_reports/json/*.json`（用户原话 / 帧数 / 时长）
+ `bug_reports/bug_list.md`（机器预筛档位「是否存在」那一列），写 `bug_videos/index.html`。
只读那几个源，只写这一个 html；不碰产品、不碰渲染器。

## ★★R140：数据源改写（复现台退役）

用户 2026-10-09：「**bug 复现台以后不要了，可以删了，以后就输出视频文件就行了**」。
本页原来读 `_repro_data.js`（复现台的数据文件，3 MB）—— 它随复现台一起退役了。
⇒ 这里改成读**一手来源**：`desc`/`nf`/`dur` 直接来自录屏 JSON，
`judge` 来自 `bug_list.md` 的「是否存在」列（口径与 `_mk_repro_data.py` 的 `note["ex"]` 一致）。
两个源的**语义没变**，只是不再绕经那 3 MB 的中间产物。

用法：
    python _mk_bug_video_index.py            # 用 _index.json 里已渲的条
    python _mk_bug_video_index.py --all-103  # 列出**全部有录屏且未「已修复」**的条，未渲的标「待渲染」
                                             # （旗标名沿用旧称；复现台已经没有了，别再按 103 理解）
"""
import ast
import datetime
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
OUTD = os.path.join(ROOT, "bug_videos")
IDXP = os.path.join(OUTD, "_index.json")
# ★R140：不再读 `_repro_data.js`（已随复现台退役），改读一手来源
JDIR = os.path.join(ROOT, "bug_reports", "json")        # 录屏 JSON（desc / frames）
MD = os.path.join(ROOT, "bug_reports", "bug_list.md")   # 「是否存在」= 机器预筛档位
FIXL = os.path.join(ROOT, "_bugfix_list.js.txt")        # 清单（取「已修复」用作过滤）


def load_scenes():
    """返回 ({short: {desc, judge, nf, dur}}, [short...])。

    · `desc` = 录屏 JSON 顶层的 `desc`（用户原话，一手）；
    · `judge` = `bug_list.md`「是否存在」列（机器预筛档位：存在/疑似存在/待验证/未复现/无录屏）；
    · `nf` / `dur` = 从 `rec.frames` 直接算（与渲染器同一口径）。
    """
    notes = {}
    for ln in io.open(MD, encoding="utf-8"):
        if not ln.startswith("|"):
            continue
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if len(c) != 8:
            continue
        sid = c[1].strip("`")
        if len(sid) == 13 and sid.isdigit():
            notes.setdefault(sid, c[6])
    scenes = {}
    for fn in os.listdir(JDIR):
        if not fn.endswith(".json"):
            continue
        short = fn.split("_")[0]
        d = json.load(io.open(os.path.join(JDIR, fn), encoding="utf-8"))
        fr = ((d.get("rec") or {}).get("frames")) or []
        ts = [f.get("t") or 0 for f in fr]
        dur = ((ts[-1] - ts[0]) / 1000.0) if len(ts) > 1 else 0.0
        scenes[short] = {"desc": d.get("desc") or "", "judge": notes.get(short, "无录屏"),
                         "nf": len(fr), "dur": round(dur, 1)}
    return scenes, sorted(scenes)


def load_fixed():
    """`_bugfix_list.js.txt` 里状态为「已修复」的编号集合（已修复的不再需要看视频）。

    ★用 `ast.literal_eval` 而不是 `json.loads` —— 那份是 Python 生成的 **单引号** 字面量，
      且备注里有中文引号/撇号，字符串替换引号的做法会踩雷（`_mk_repro_data.py` 同口径）。
    """
    if not os.path.isfile(FIXL):
        return set()
    s = io.open(FIXL, encoding="utf-8").read()
    a = s.index("var BUGFIX_LIST=[") + len("var BUGFIX_LIST=")
    rows = ast.literal_eval(s[a:s.rindex("];") + 1])
    return set(r[0] for r in rows if r[2] == "已修复")


def bj(short):
    """编号 = 13 位毫秒时间戳（UTC）⇒ 北京时间 = +8h（显式带 UTC 时区，避开本地时区干扰）。"""
    try:
        dt = datetime.datetime.fromtimestamp(int(short) / 1000.0,
                                            datetime.timezone.utc) \
             + datetime.timedelta(hours=8)
        return dt.strftime("%m-%d %H:%M:%S")
    except Exception:
        return "?"


def mb(n):
    return "%.2f MB" % (n / 1048576.0) if n else "—"


# ★★`recSnap` 不记录 粒子/射弹/尘/火花/光环/**黑洞**/轨迹/墨迹 ⇒ 这些条的「主角」在视频里
#   根本不会出现。必须标出来，否则会被误读成「视频坏了」。
MISS_KW = ("黑洞", "爆炸", "炸", "火花", "光环", "粒子", "轨迹", "墨迹", "笔画")


def main():
    all103 = "--all-103" in sys.argv
    scenes, allshorts = load_scenes()
    # ★R140：已修复的不列（与旧 `_mk_repro_data.py` 的收录口径一致）
    fixed = load_fixed()
    shorts = [s for s in allshorts if s not in fixed]
    idx = []
    if os.path.isfile(IDXP):
        idx = json.load(io.open(IDXP, encoding="utf-8")) or []
    done = {}
    ghost = []
    for r in idx:
        # ★★R140 修：`_index.json` 是**渲染器的账**，它不保证 mp4 实体还在（成片可能已被清掉，
        #   实测账 32 条 / 磁盘 27 个）⇒ 只认**磁盘上真的存在**的成片，
        #   否则点播页会出现 5 个「点开是空的」播放器。
        if os.path.isfile(os.path.join(OUTD, "%s.mp4" % r["short"])):
            done[r["short"]] = r
        else:
            ghost.append(r["short"])

    order = shorts if all103 else sorted(done)
    tot_f = sum(r["frames"] for r in done.values())
    tot_b = sum(r["bytes"] for r in done.values())
    tot_s = sum(r["sec"] for r in done.values())

    rows = []
    for i, s in enumerate(order, 1):
        sc = scenes.get(s) or {}
        v = done.get(s)
        desc = (sc.get("desc") or "").strip() or "（无描述）"
        chk = sc.get("judge")
        chk = chk.strip() if isinstance(chk, str) else ""
        if v:
            player = ('<video controls preload="metadata" src="%s.mp4"></video>' % s)
            meta = ("%d 帧 · 成片 %.1fs（源 %.1fs）· %d×%d · %s"
                    % (v["frames"], v["sec"], v.get("sec_src") or 0,
                       v.get("w") or 0, v.get("h") or 0, mb(v["bytes"])))
            cls = "ok"
        else:
            player = '<div class="pending">待渲染</div>'
            meta = "%s 帧 · %.1fs" % (sc.get("nf") or 0, sc.get("dur") or 0)
            cls = "pd"
        warn = ""
        if any(k in desc for k in MISS_KW) or any(k in chk for k in MISS_KW):
            warn = ('<div class="warn">此类主角（黑洞/爆炸/粒子/光环…）不在录屏数据里，'
                    '视频只还原被录到的物体与字母</div>')
        rows.append(
            '<section class="card %s">'
            '<div class="hd"><span class="no">%d</span><b>%s</b>'
            '<span class="t">%s</span></div>'
            '<div class="ds">%s</div>'
            '<div class="mt">%s</div>%s%s</section>'
            % (cls, i, desc, bj(s), ("判定：%s" % chk) if chk else "", meta, warn, player))

    html = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>bug 录屏视频</title>
<style>
:root{--bg:#f4f1ea;--card:#fff;--ink:#2b2a27;--dim:#8a8578;--line:#e2ddd0;--hi:#3a6ea5}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
 font:14px/1.6 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif}
header{position:sticky;top:0;z-index:9;background:rgba(244,241,234,.94);
 backdrop-filter:blur(6px);border-bottom:1px solid var(--line);padding:12px 20px}
h1{margin:0;font-size:16px;font-weight:600}
.sum{color:var(--dim);font-size:12.5px;margin-top:3px}
main{max-width:1040px;margin:0 auto;padding:16px 20px 60px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;
 padding:12px 14px;margin:0 0 12px}
.card.pd{opacity:.55}
.hd{display:flex;align-items:baseline;gap:8px}
.no{color:var(--dim);font-variant-numeric:tabular-nums;font-size:12px;min-width:22px}
.hd b{font-weight:600;font-size:14.5px}
.hd .t{margin-left:auto;color:var(--dim);font-size:12px;
 font-variant-numeric:tabular-nums;white-space:nowrap}
.ds{margin:6px 0 2px;white-space:pre-wrap;word-break:break-word}
.ds:empty{display:none}
.mt{color:var(--dim);font-size:12px}
.warn{margin-top:7px;padding:6px 9px;border-radius:6px;font-size:12px;
 background:#fdf3e3;border:1px solid #f0dcb4;color:#8a6d2f}
video{width:100%;margin-top:9px;border-radius:7px;background:#000;display:block}
.pending{margin-top:9px;padding:14px;text-align:center;color:var(--dim);
 border:1px dashed var(--line);border-radius:7px;font-size:12.5px}
</style></head><body>
<header><h1>bug 录屏视频</h1>
<div class="sum">__SUM__</div></header>
<main>
__ROWS__
</main></body></html>
"""
    # ★模板里有 CSS 的 `100%` 等百分号 ⇒ 不能用 `%` 格式化（踩过：`unsupported format
    #   character ';'`）。用占位符替换。
    # ★★R140：计数改用**实际列出的**条数（账里的幽灵条不算进「已渲染」）。
    n_ok = sum(1 for s in order if s in done)
    html = html.replace("__SUM__", "已渲染 %d 条 · 合计 %d 帧 · 成片共 %.1f 分钟 · 共 %.1f MB%s"
                        % (n_ok, tot_f, tot_s / 60.0, tot_b / 1048576.0,
                           "" if all103 else "（有录屏且未「已修复」的 %d 条中已渲部分）" % len(shorts)))
    html = html.replace("__ROWS__", "\n".join(rows))

    out = os.path.join(OUTD, "index.html")
    io.open(out, "w", encoding="utf-8").write(html)
    print("写出 %s（%d 条，%.1f KB）" % (out, len(order), len(html) / 1024.0))
    if ghost:
        print("★ 跳过 %d 条「账上有、成片不在磁盘」的幽灵条：%s" % (len(ghost), " ".join(ghost)))
    print("INDEX_DONE: True")


main()
