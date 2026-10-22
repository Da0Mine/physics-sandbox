# -*- coding: utf-8 -*-
"""R143-b 删前取证：确认要清的那 15 条在本地归档里**真的可解析、且不是空壳**。

R137D 的教训（写进 OPS §B）：
  · 首轮备份用 curl 逐条写 jsonl 时**静默截断** —— 17 条里 4 条 JSON 坏、1 条完全没下，
    总字节记成 36.8 MB（实为 82.6 MB）⇒ 必须先 `json.loads` 逐条对账再删。
  · 后端 `metadata.b` 是 **UTF-16 码元数**、不是 UTF-8 字节数 ⇒ 直接拿 `getsize()` 比会假红。

本脚本只读（读 `bug_reports/json/` + `_tmp_recycle_now.json`），不删任何东西。
判据：15/15 能 json.loads 且 `rec` 帧数 > 0 ⇒ 输出 `R143B_ARCH_OK: True`。
"""
import io, os, json, sys

HERE = os.path.dirname(os.path.abspath(__file__))
JDIR = os.path.join(HERE, "bug_reports", "json")

IDS = ["1791043250702", "1791127892592", "1791280171429", "1791296117687", "1791304787274",
       "1791305111884", "1791343434232", "1791279970830", "1791305916635", "1791306247429",
       "1791307989577", "1791308239180", "1791308255483", "1791295184655", "1791304943366"]
assert len(IDS) == 15

# 远端元数据（管理页解析结果）—— 用于「谁在回收站」的对账
rec = json.load(io.open(os.path.join(HERE, "_tmp_recycle_now.json"), encoding="utf-8"))
rid = {r["id"]: r for r in rec}
assert all(i in rid for i in IDS), "有 id 不在回收站列表里：%s" % [i for i in IDS if i not in rid]

files = os.listdir(JDIR)
tot = 0
bad = []
for cid in IDS:
    cand = [f for f in files if f.startswith(cid + "_")]
    if len(cand) != 1:
        bad.append((cid, "归档件数 = %d（应为 1）" % len(cand)))
        continue
    p = os.path.join(JDIR, cand[0])
    raw = io.open(p, "rb").read()
    tot += len(raw)
    try:
        d = json.loads(raw.decode("utf-8"))
    except Exception as ex:
        bad.append((cid, "json.loads 失败：%s" % ex))
        continue
    # ★归档结构（实测）：`{desc: str, rec: {v, kind, savedAt, meta, env, init, dropped,
    #   initT, frames: [...], events: [...]}}` —— **`rec` 是 dict 不是 list**，
    #   帧数在 `rec.frames`。（首版按 `{"rec": [...]}` 猜 ⇒ 15/15 判成 `-1`，是**尺子错不是数据错**。）
    r = d.get("rec") if isinstance(d, dict) else None
    frames = r.get("frames") if isinstance(r, dict) else None
    n = len(frames) if isinstance(frames, list) else -1
    if n <= 0:
        bad.append((cid, "rec.frames = %s" % n))
        continue
    # UTF-16 码元数（与后端 metadata.b 同口径）对账 —— 只在能整段 decode 时算
    u16 = len(raw.decode("utf-8").encode("utf-16-le")) // 2
    print("OK   %s  %9d B  rec=%4d 帧  u16码元=%9d  远端=%s  说明=%s"
          % (cid, len(raw), n, u16, rid[cid]["size"], (rid[cid]["d"] or "")[:24].replace("\n", " ")))

print("\n合计 %d 条 / %.2f MB" % (len(IDS), tot / 1048576.0))
if bad:
    print("!! 异常 %d 条：" % len(bad))
    for x in bad:
        print("   ", x)
print("R143B_ARCH_OK: %s" % (not bad))
sys.exit(0 if not bad else 1)
