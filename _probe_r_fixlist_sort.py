# -*- coding: utf-8 -*-
"""判据：Bug 修复列表的「已修复」分区必须**按提交时间降序**（2026-12-14 用户要求）。

用户原话：「为什么那个bug修复列表里面的已修复里面的没有按照提交时间来排序？」

真因：旧排序对「已修复」优先按 `r[4]`（修复时刻）降序，而 229 条里 **152 条 r[4]=0**
（历史条目没记过修复时刻）⇒ 列表被劈成两段：前段按修复时刻、后段退回按编号，
混在一起看就是「没按提交时间排」。修：三个分区一律按编号（= 提交毫秒时间戳）降序。

判据：
  S1 「已修复」分区严格按编号降序（= 提交时间降序）
  S2 「待提交」分区同样降序
  S3 「未修复」分区同样降序
  S4 三个分区都渲染出来了（不漏区）
  S5 无 JS 异常
"""
import json
import pathlib
import sys

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(r"D:\Workbuddy 工作文件\2026-09-03-15-20-58")
results = []


def ck(name, ok, detail=""):
    results.append((name, ok))
    print(("OK   " if ok else "FAIL ") + name + ("  | " + detail if detail else ""))


# 打开列表并抓每个分区的 id 序列
SCRAPE = """
() => {
  if (typeof openBugFixList === 'function') openBugFixList();
  var tb = document.getElementById('fixrows');
  if (!tb) return { err: 'no #fixrows' };
  var rows = tb.querySelectorAll('tr');
  var sec = null, out = { sections: {}, order: [] };
  for (var i = 0; i < rows.length; i++) {
    var tr = rows[i];
    if (tr.classList.contains('fxsep')) {
      sec = (tr.textContent || '').trim();
      out.sections[sec] = [];
      out.order.push(sec);
      continue;
    }
    var td = tr.querySelector('td.id');
    if (td && sec) out.sections[sec].push((td.textContent || '').trim());
  }
  return out;
}
"""


def is_desc(ids):
    for i in range(1, len(ids)):
        if ids[i] > ids[i - 1]:
            return False
    return True


with sync_playwright() as pw:
    br = pw.chromium.launch()
    pg = br.new_page(viewport={"width": 1432, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto((HERE / "index.html").as_uri())
    pg.wait_for_timeout(1500)

    r = pg.evaluate(SCRAPE)
    if r.get("err"):
        ck("S0 能打开 Bug 修复列表", False, r["err"])
        br.close()
        sys.exit(1)

    secs = r["sections"]
    print("分区顺序:", r["order"])
    for k, v in secs.items():
        print("  %-14s %3d 条  前3=%s" % (k, len(v), v[:3]))

    fix_key = next((k for k in secs if k.startswith("已修复")), None)
    pend_key = next((k for k in secs if k.startswith("待提交")), None)
    other_key = next((k for k in secs if k.startswith("未修复")), None)

    if fix_key:
        ids = secs[fix_key]
        bad = [(i, ids[i - 1], ids[i]) for i in range(1, len(ids)) if ids[i] > ids[i - 1]]
        ck("S1 「已修复」严格按提交时间降序", not bad,
           "共 %d 条；逆序处 %d 个%s" % (len(ids), len(bad), ("：" + str(bad[:3])) if bad else ""))
    else:
        ck("S1 「已修复」分区存在", False, str(list(secs.keys())))

    if pend_key:
        ck("S2 「待提交」按提交时间降序", is_desc(secs[pend_key]),
           "%d 条 前3=%s" % (len(secs[pend_key]), secs[pend_key][:3]))
    else:
        ck("S2 「待提交」分区存在", False, "未找到")

    if other_key:
        ck("S3 「未修复」按提交时间降序", is_desc(secs[other_key]),
           "%d 条 前3=%s" % (len(secs[other_key]), secs[other_key][:3]))
    else:
        ck("S3 「未修复」分区存在", False, "未找到")

    ck("S4 三个分区都渲染出来（顺序：已修复 → 待提交 → 未修复）",
       r["order"] == [k for k in (fix_key, pend_key, other_key) if k],
       json.dumps(r["order"], ensure_ascii=False))

    ck("S5 无 JS 异常", len(errs) == 0, str(errs[:2]))
    br.close()

ok = all(x[1] for x in results)
print("\nFIXLIST_SORT_ALL_OK:", ok)
sys.exit(0 if ok else 1)
