# -*- coding: utf-8 -*-
"""R143-b：从线上 bug 回收站 KV 清掉**本次处理过的 15 条**（用户 2026-10-14 拍板：
   「清本次处理过的 15 条」= 13 条已修复 + 2 条待提交；★不是「只清已修复」、也不是「清空 120 条」）。

安全链（照 R137D 的教训，一步都不省）：
  ① **删前取证**：15 条在 `bug_reports/json/` 的归档**逐条 `json.loads` 成功 ∧ `rec.frames` > 0**
     （`_tmp_r143b_arch_verify.py` ⇒ `R143B_ARCH_OK: True`；合计 30.30 MB），
     且「本地字节 ↔ 后端 `metadata.b`（**UTF-16 码元数**）」逐条同式对得上 ⇒ 归档 ≡ 远端原文。
  ② 把当前回收站列表（120 条元数据）另存 `bug_reports/recycle_before_r143b.json` 留档。
  ③ 逐条 `DELETE /item/<full>?k=<TOKEN>`（幂等路由；`RATE_MAX` 只管 `POST /submit`，这里不限速）。
  ④ ★★**判据一律用「删后重拉列表逐条对账」** —— `DELETE` 返回的 `existed` 是**假负来源**
     （KV 边缘缓存最终一致，R137D 实测 2 条回报 `existed=false` 但其实删掉了）。
     期望：120 − 15 = **105**；15 个 id 全不在；其它 105 条**一个不少**（无误伤）。
"""
import io, os, json, urllib.request, urllib.parse, urllib.error, time

HERE = os.path.dirname(os.path.abspath(__file__))
TOKEN = io.open(os.path.join(HERE, "bug_backend", ".admin_token.txt"), encoding="utf-8").read().strip()
BASE = "https://sandbox-bug-api.pages.dev"
UA = {"User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                     "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
      "Referer": BASE + "/",
      "Accept": "text/html,application/xhtml+xml,application/json"}

IDS = ["1791043250702", "1791127892592", "1791280171429", "1791296117687", "1791304787274",
       "1791305111884", "1791343434232", "1791279970830", "1791305916635", "1791306247429",
       "1791307989577", "1791308239180", "1791308255483", "1791295184655", "1791304943366"]
assert len(IDS) == 15

# ---------- ② 留档当前列表 ----------
cur = json.load(io.open(os.path.join(HERE, "_tmp_recycle_now.json"), encoding="utf-8"))
bak = os.path.join(HERE, "bug_reports", "recycle_before_r143b.json")
io.open(bak, "w", encoding="utf-8", newline="\n").write(
    json.dumps(cur, ensure_ascii=False, indent=1))
print("① 删前列表已留档：%s（%d 条）" % (os.path.basename(bak), len(cur)))

before = {r["id"]: r for r in cur}
missing = [i for i in IDS if i not in before]
assert not missing, "有 id 不在当前回收站列表里，中止：%s" % missing
n_before = len(cur)

# ---------- ③ 逐条 DELETE ----------
print("③ 开始删除 %d 条 …" % len(IDS))
res = []
for cid in IDS:
    full = before[cid]["full"]
    url = "%s/item/%s?k=%s" % (BASE, urllib.parse.quote(full, safe=""), TOKEN)
    req = urllib.request.Request(url, method="DELETE", headers=UA)
    try:
        body = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
        j = json.loads(body)
        res.append((cid, j.get("ok"), j.get("existed")))
        print("   DEL %s  ok=%s existed=%s" % (cid, j.get("ok"), j.get("existed")))
    except Exception as ex:
        res.append((cid, False, "ERR:%s" % ex))
        print("   DEL %s  !! %s" % (cid, ex))
    time.sleep(0.25)

# ---------- ④ 删后重拉列表对账（★唯一真判据） ----------
time.sleep(2.0)
req = urllib.request.Request(BASE + "/admin?k=" + TOKEN, headers=UA)
raw = urllib.request.urlopen(req, timeout=90).read().decode("utf-8", "replace")
import re, html as _html
ROW = re.compile(r'<td class="id"><a href="[^"]*?id=([0-9]{13})_([0-9a-f\-]+)">.*?'
                 r'<td class="t">([^<]*)</td><td class="d">([^<]*)</td><td class="s">([^<]*)</td>', re.S)
after = [{"id": m.group(1), "full": m.group(1) + "_" + m.group(2)} for m in ROW.finditer(raw)]
after_ids = set(r["id"] for r in after)
print("\n④ 删后重拉：%d 条（删前 %d）" % (len(after), n_before))

still = sorted(set(IDS) & after_ids)
gone_extra = sorted(after_ids - (set(before) - set(IDS)))

print("   目标 15 条仍残留 = %d -> %s" % (len(still), still))
print("   误伤（本不该动的条目消失） = %d -> %s" % (len(gone_extra), gone_extra))
print("   差值 = %d（期望 15）" % (n_before - len(after)))
print("   返回 ok 的条数 = %d / %d" % (sum(1 for _, ok, _ in res if ok is True), len(IDS)))
ex_false = [c for c, ok, ex in res if ok is True and ex is False]
if ex_false:
    print("   ★ existed=false 的 %d 条（KV 假负，勿据此判失败）：%s" % (len(ex_false), ex_false))

ok = (not still) and (not gone_extra) and (n_before - len(after) == 15)
print("\nR143B_PURGE_OK: %s" % ok)
