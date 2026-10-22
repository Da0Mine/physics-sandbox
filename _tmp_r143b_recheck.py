# -*- coding: utf-8 -*-
"""R143-b 清理后的**独立对账**（只读重拉，不删任何东西）。

首版 `_tmp_r143b_purge_recycle.py` 的「误伤」定义写错了：
    误伤 = 删后 ∩ ¬(删前 − 目标)
这会把**删除与重拉之间新提交进来的条目**误判成「本不该动的条目消失」。
（R143-b 现场就撞上：`1791983308694` 于两分钟内新提交 ⇒ 差值 14 而不是 15，判据假红。）

正确的三分解（互斥且完备）：
    · 删前 − 目标 − 删后  = **误伤**（本该还在、却没了）  ⇒ 必须为空
    · 目标 ∩ 删后         = **残留**（该删没删掉）        ⇒ 必须为空
    · 删后 − 删前         = **新增**（其间新提交）        ⇒ 允许非空，逐条报出
恒等式：删前 − 删后 = |目标| − |新增|
"""
import io, os, json, re, urllib.request, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
TOKEN = io.open(os.path.join(HERE, "bug_backend", ".admin_token.txt"), encoding="utf-8").read().strip()
BASE = "https://sandbox-bug-api.pages.dev"
UA = {"User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                     "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
      "Referer": BASE + "/", "Accept": "text/html,application/xhtml+xml"}

IDS = ["1791043250702", "1791127892592", "1791280171429", "1791296117687", "1791304787274",
       "1791305111884", "1791343434232", "1791279970830", "1791305916635", "1791306247429",
       "1791307989577", "1791308239180", "1791308255483", "1791295184655", "1791304943366"]

before = {r["id"]: r for r in json.load(
    io.open(os.path.join(HERE, "bug_reports", "recycle_before_r143b.json"), encoding="utf-8"))}

req = urllib.request.Request(BASE + "/admin?k=" + TOKEN, headers=UA)
raw = urllib.request.urlopen(req, timeout=90).read().decode("utf-8", "replace")
ROW = re.compile(r'<td class="id"><a href="[^"]*?id=([0-9]{13})_([0-9a-f\-]+)">.*?'
                 r'<td class="t">([^<]*)</td><td class="d">([^<]*)</td><td class="s">([^<]*)</td>', re.S)
import html as _h
after = {m.group(1): {"id": m.group(1), "t": _h.unescape(m.group(3)).strip(),
                      "d": _h.unescape(m.group(4)).strip()[:30], "size": _h.unescape(m.group(5)).strip()}
         for m in ROW.finditer(raw)}

T = set(IDS)
still = sorted(T & set(after))
hurt = sorted((set(before) - T) - set(after))
new = sorted(set(after) - set(before))

print("删前 %d ｜ 删后 %d ｜ 目标 %d" % (len(before), len(after), len(T)))
print("① 残留（该删没删）     = %d -> %s" % (len(still), still))
print("② 误伤（本该还在却没了） = %d -> %s" % (len(hurt), hurt))
print("③ 新增（其间新提交）    = %d -> %s" % (len(new), new))
for i in new:
    ms = int(i)
    t = (datetime.datetime(1970, 1, 1) + datetime.timedelta(milliseconds=ms)
         + datetime.timedelta(hours=8)).strftime("%Y-%m-%d %H:%M")
    print("      %s  北京 %s  %s  %s" % (i, t, after[i]["size"], after[i]["d"]))
lhs = len(before) - len(after)
print("\n恒等式：删前−删后 = %d ；|目标|−|新增| = %d − %d = %d  ⇒ %s"
      % (lhs, len(T), len(new), len(T) - len(new), lhs == len(T) - len(new)))
ok = (not still) and (not hurt) and lhs == len(T) - len(new)
print("R143B_PURGE_RECHECK_OK: %s" % ok)
