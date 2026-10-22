# -*- coding: utf-8 -*-
"""生成 bug 清单报告（HTML + Markdown）。NOTES 为逐条人工判读。"""
import io, json, os, html

A = json.load(io.open("_buganalysis.json", "r", encoding="utf-8"))

NOTES = {}
try:
    from _bug_notes import NOTES as NOTES2
    NOTES.update(NOTES2)
except Exception:
    pass

EXIST_STYLE = {
    "存在":     ("#B23A2E", "#FBEDEA"),
    "疑似存在": ("#C07A22", "#FCF0DF"),
    "待验证":   ("#8A6D1F", "#FBF5E4"),
    "未复现":   ("#2E7D4F", "#EAF5EE"),
    "无录屏":   ("#6B6259", "#EFEBE3"),
}


def short(idv):
    return idv.split("_", 1)[0]


def exist_of(txt):
    for k in EXIST_STYLE:
        if txt.startswith(k):
            return k
    return "待验证"


def fallback_ev(r):
    """没有量测异常时的客观场景描述，保证每行都有可核对的量。"""
    pk = {k: v for k, v in (r.get("peak") or {}).items() if k != "弹簧/绳明细"}
    parts = []
    if pk:
        parts.append("场景 " + "+".join("%s%d" % (k.split("·")[-1], v) for k, v in pk.items()))
    else:
        parts.append("场景 空")
    parts.append("字母%s×%d" % ("".join(r.get("letters") or []) or "-", r.get("letter0") or 0))
    parts.append("%d 次操作" % (r.get("n_act") or 0))
    sp = r.get("spawn") or {}
    pre = sum(1 for v in sp.values() if v[0] < 0.05)
    if pre and len(sp) >= 3:
        parts.append("%d/%d 个物体在录屏开始前已在场" % (pre, len(sp)))
    parts.append("未量测到异常（≠ 不存在）")
    return "；".join(parts)


rows = []
for i, r in enumerate(A, 1):
    sid = short(r["id"])
    n = NOTES.get(r["id"]) or NOTES.get(sid) or {}
    bug = n.get("bug") or r["desc"]
    rep = n.get("rep") or ""
    ex = n.get("ex") or "待验证"
    if not r.get("ok"):
        ex = "无录屏（未取到 JSON）"
    ev = ""
    if r.get("ok"):
        if r.get("empty"):
            ev = "录屏世界为空，无画面"
        elif r.get("flags"):
            ev = " / ".join(r["flags"])
        else:
            ev = fallback_ev(r)
    rows.append(dict(i=i, r=r, sid=sid, bug=bug, rep=rep, ex=ex, ev=ev))

N = len(A)
os.makedirs("bug_reports", exist_ok=True)

# ---------- Markdown ----------
import collections
_cnt = collections.Counter(exist_of(x["ex"]) for x in rows)
md = ["# 物理沙盒 · 用户反馈 Bug 清单", "",
      "来源：Bug 回收站（共 %d 条）· 原始录屏 JSON 见同目录 `json/`（44 个文件）" % N, "",
      "**判定分布：** " + " · ".join(
          "%s %d" % (k, _cnt[k]) for k in EXIST_STYLE if _cnt[k]), "",
      "> 判定口径：「存在」= 录屏帧序列中确证症状；「疑似存在」= 数据异常明显但成因需人工判断；"
      "「待验证」= 说明模糊 / 录屏不足以判定；「未复现」= 录屏中未出现所述症状；"
      "「无录屏」= 录制内容为空（多为开发者自测）。",
      "> 「录屏客观证据」列只写从 JSON 帧序列里量出来的数，不含推断。", "",
      "| # | 编号 | 提交时间(UTC) | 用户原话 | 是什么 bug | 如何复现 | 是否存在 | 录屏客观证据 |",
      "|---|---|---|---|---|---|---|---|"]
for x in rows:
    r = x["r"]
    md.append("| %d | `%s` | %s | %s | %s | %s | %s | %s |" % (
        x["i"], x["sid"], r["time"].replace(" UTC", ""), r["desc"].replace("|", "\\|"),
        x["bug"].replace("|", "\\|").replace("\n", "<br>"),
        x["rep"].replace("|", "\\|").replace("\n", "<br>"),
        x["ex"].replace("|", "\\|").replace("\n", "<br>"),
        x["ev"].replace("|", "\\|")))
io.open("bug_reports/bug_list.md", "w", encoding="utf-8", newline="\n").write("\n".join(md))

# ---------- HTML ----------
def esc(s):
    return html.escape(str(s)).replace("\n", "<br>")


def stats(r):
    if not r.get("ok"):
        return "—"
    return "%.1fs · %d帧 · %d事件" % (r["dur"], r["nframes"], r["nev"])


TPL = """<!doctype html><html lang="zh"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>物理沙盒 · 用户反馈 Bug 清单</title><style>
 body{margin:0;padding:28px 22px 60px;background:#F4F1EA;color:#26221C;
   font:14px/1.65 -apple-system,'Segoe UI',Georgia,serif}
 .wrap{max-width:1600px;margin:0 auto}
 h1{font-size:20px;margin:0 0 6px;color:#B08948;letter-spacing:1px}
 p.sub{margin:0 0 14px;color:rgba(38,34,28,.55);font-size:13px}
 p.legend{margin:0 0 16px;font-size:12.5px;color:rgba(38,34,28,.6);line-height:2}
 p.legend b{margin-right:4px}
 table{border-collapse:separate;border-spacing:0;width:100%;background:rgba(255,255,255,.72);
   border-radius:14px;overflow:hidden;box-shadow:0 6px 26px rgba(38,34,28,.10)}
 th,td{text-align:left;padding:10px 12px;border-bottom:1px solid rgba(38,34,28,.09);
   vertical-align:top;font-size:13px}
 th{position:sticky;top:0;background:#EDE7DB;font-size:11.5px;letter-spacing:.7px;
   color:rgba(38,34,28,.62);font-weight:700;z-index:2}
 tr:last-child td{border-bottom:none}
 tr:hover td{background:rgba(201,168,106,.07)}
 td.n{color:rgba(38,34,28,.4);font-size:12px;text-align:right;width:32px}
 td.id{font:11.5px ui-monospace,Consolas,monospace;color:rgba(38,34,28,.5);width:120px}
 td.t{white-space:nowrap;font-size:12px;color:rgba(38,34,28,.62);width:104px}
 td.q{color:#26221C;font-weight:600;width:158px}
 td.b{width:225px}
 td.p{width:335px;font-size:12.5px;color:rgba(38,34,28,.86)}
 td.e{width:112px;white-space:nowrap}
 td.v{font-size:12px;color:rgba(38,34,28,.6)}
 .tag{display:inline-block;padding:2px 9px;border-radius:20px;font-size:11.5px;
   font-weight:700;letter-spacing:.4px}
 code{font:11.5px ui-monospace,Consolas,monospace;background:rgba(38,34,28,.06);
   padding:1px 5px;border-radius:5px}
 .st{margin:0 0 18px;display:flex;gap:10px;flex-wrap:wrap}
 .st span{background:rgba(255,255,255,.75);border-radius:10px;padding:7px 14px;
   font-size:12.5px;box-shadow:0 2px 8px rgba(38,34,28,.06)}
 .st b{font-size:16px;margin-left:5px}
</style></head><body><div class="wrap">
<h1>物理沙盒 · 用户反馈 Bug 清单</h1>
<p class="sub">来源：Bug 回收站（共 __N__ 条）· 原始录屏 JSON 已下载至同目录 <code>json/</code> ·
每条含「是什么 bug / 如何复现 / 是否存在」，最后一列为录屏的客观量测证据（保留一位小数/科学计数法原值）</p>
<div class="st">__STATS__</div>
<p class="legend"><b>判定口径：</b>
__LEGEND__</p>
<table><thead><tr><th>#</th><th>编号</th><th>提交时间</th><th>用户原话</th><th>是什么 bug</th>
<th>如何复现</th><th>是否存在</th><th>录屏客观证据</th></tr></thead><tbody>
__ROWS__
</tbody></table></div></body></html>"""

import collections
cnt = collections.Counter(exist_of(x["ex"]) for x in rows)
STATS = "".join(
    "<span>%s<b style='color:%s'>%d</b></span>" % (k, EXIST_STYLE[k][0], cnt[k])
    for k in EXIST_STYLE if cnt[k])

LEGEND = " ".join(
    "<span class='tag' style='color:%s;background:%s'>%s</span>&nbsp;%s" % (
        EXIST_STYLE[k][0], EXIST_STYLE[k][1], k, d)
    for k, d in [
        ("存在", "录屏帧序列中确证症状"),
        ("疑似存在", "数据异常明显但成因需人工判断"),
        ("待验证", "说明模糊 / 录屏不足以判定"),
        ("未复现", "录屏中未出现所述症状"),
        ("无录屏", "录制内容为空"),
    ])

BODY = []
for x in rows:
    r = x["r"]
    k = exist_of(x["ex"])
    c, bg = EXIST_STYLE[k]
    BODY.append(
        "<tr><td class='n'>%d</td><td class='id'>%s</td><td class='t'>%s</td><td class='q'>%s</td>"
        "<td class='b'>%s</td><td class='p'>%s</td>"
        "<td class='e'><span class='tag' style='color:%s;background:%s'>%s</span></td>"
        "<td class='v'>%s<br>%s</td></tr>" % (
            x["i"], x["sid"], esc(r["time"].replace(" UTC", "")), esc(r["desc"]),
            esc(x["bug"]), esc(x["rep"]), c, bg, esc(x["ex"]), esc(stats(r)), esc(x["ev"])))

h = (TPL.replace("__N__", str(N)).replace("__STATS__", STATS)
        .replace("__LEGEND__", LEGEND).replace("__ROWS__", "\n".join(BODY)))
io.open("bug_reports/bug_list.html", "w", encoding="utf-8", newline="\n").write(h)
print("wrote bug_reports/bug_list.html + bug_list.md, rows=%d, notes=%d" % (len(rows), len(NOTES)))
print("stat:", dict(cnt))
