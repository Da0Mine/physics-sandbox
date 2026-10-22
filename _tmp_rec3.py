# -*- coding: utf-8 -*-
"""_tmp_rec3.py —— REC1 逐帧追踪（S1 创建 → 旋转手柄 → 飞散）。只读。"""
import json, math

p = "D:/111临时文件/rec_2026-09-30-12-52-42.json"
d = json.load(open(p, encoding="utf-8"))
fr = d["frames"]
ev = d["events"]

print("frames=%d" % len(fr))


def gb(f):
    return {b["i"]: b for b in f.get("bs", [])}


# 1) 物体出现/消失时间线
seen = {}
for i, f in enumerate(fr):
    for b in f.get("bs", []):
        seen.setdefault(b["i"], []).append(i)
for i in sorted(seen):
    idx = seen[i]
    b = gb(fr[idx[0]])[i]
    print("B[%s] k=%s 出现帧 %d..%d（共%d帧）" % (i, b.get("k"), idx[0], idx[-1], len(idx)))

# 2) 每帧 dv 事件
print("\n--- events ---")
for e in ev:
    print("  t=%.1f ty=%-5s x=%s y=%s el=%s btn=%s" % (e.get("t"), e.get("ty"), e.get("x"), e.get("y"),
          (e.get("el") or "")[:24], e.get("btn")))

# 3) 关键帧逐帧
print("\n--- 逐帧 (i, t, W0, S1, SP1) ---")
prev = {}
for i, f in enumerate(fr):
    if i < 295 or i > 380:
        continue
    B = gb(f)
    out = ["f%03d t=%.1f" % (i, f.get("t"))]
    for k in sorted(B):
        b = B[k]
        out.append("B%s(k=%s) p=(%.2f,%.2f) v=(%.2f,%.2f) w=%+.4f a=%+.4f"
                   % (k, b.get("k"), b.get("x"), b.get("y"), b.get("vx"), b.get("vy"),
                      b.get("w") or 0, b.get("a") or 0))
    for s in f.get("sp", []):
        out.append("SP%s ks=%s len=%s cur=%s th=%+.4f e0=%s e1=%s"
                   % (s.get("i"), s.get("ks"), s.get("len"), s.get("cur"), s.get("th") or 0,
                      s.get("e0"), s.get("e1")))
    if f.get("pt"):
        out.append("pt=%s" % (f.get("pt"),))
    print("  " + " | ".join(out))

print("\nTMP_REC3_DONE")
