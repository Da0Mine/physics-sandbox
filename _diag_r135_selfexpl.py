# -*- coding: utf-8 -*-
"""只读取证：对指定录屏 JSON，逐帧算「体数 / 最大速率 / 越界数 / NaN / 字母数」。

目的：判断第三批候选族里那些「零操作自炸」「物件飞出」的条目，**客观量**长什么样。
★不碰产品、不写任何产品文件；只报 DONE。
★口径（来自 VIDEO_TOOLING.md，原名 REPRO_TOOLING.md）：`recSnap` 记 `vx = mb.velocity.x * 60`
  ⇒ 单位 px/s，直接可用。
"""
import io
import json
import os
import sys
import math
import glob

ROOT = os.path.dirname(os.path.abspath(__file__))
JSDIR = os.path.join(ROOT, "bug_reports", "json")


def byid(bid):
    hits = glob.glob(os.path.join(JSDIR, bid + "_*.json"))
    if not hits:
        hits = glob.glob(os.path.join(JSDIR, bid + ".json"))
    return hits[0] if hits else None


def spd(o):
    vx = o.get("vx") or 0
    vy = o.get("vy") or 0
    try:
        return math.hypot(float(vx), float(vy))
    except Exception:
        return 0.0


def scan(bid, topk=6):
    p = byid(bid)
    if not p:
        print("== %s : NO JSON" % bid)
        return
    raw = json.load(io.open(p, encoding="utf-8"))
    rec = raw.get("rec") or {}
    frames = rec.get("frames") or []
    meta = rec.get("meta") or {}
    init = rec.get("init") or {}
    evs = rec.get("events") or []
    W = meta.get("w") or meta.get("W") or 0
    H = meta.get("h") or meta.get("H") or 0
    gy = meta.get("groundY") or 0

    ety = {}
    for e in evs:
        ety[e.get("ty")] = ety.get(e.get("ty"), 0) + 1

    ib = init.get("bs") or []
    kn = {}
    for b in ib:
        k = b.get("k")
        kn[k] = kn.get(k, 0) + 1

    print("== %s" % bid)
    print("   desc   : %s" % (raw.get("desc") or "")[:70])
    print("   meta   : w=%s h=%s groundY=%s mode=%s tool=%s" % (W, H, gy, init.get("mode"), init.get("tool")))
    print("   init   : n=%d  kinds=%s" % (len(ib), kn))
    print("   events : n=%d  byType=%s" % (len(evs), ety))
    print("   frames : n=%d" % len(frames))
    if not frames:
        print()
        return

    rows = []
    for i, f in enumerate(frames):
        bs = f.get("bs") or []
        fl = f.get("fl") or []
        mx = 0.0
        nan = 0
        oob = 0
        for b in bs:
            v = spd(b)
            if v != v:
                nan += 1
            else:
                mx = max(mx, v)
            x, y = b.get("x") or 0, b.get("y") or 0
            if x != x or y != y:
                nan += 1
            elif W and (x < -50 or x > W + 50 or y > (gy + 50 if gy else H + 50) or y < -3000):
                oob += 1
        rows.append((i, round((f.get("t") or 0) / 1000.0, 2), len(bs) + len(f.get("sp") or []), len(fl), mx, oob, nan))

    print("   idx     t(s)   nB   nL   maxV(px/s)  oob  nan")
    show = rows[:3] + rows[len(rows) // 2:len(rows) // 2 + 2] + rows[-3:]
    seen = set()
    for r in show:
        if r[0] in seen:
            continue
        seen.add(r[0])
        print("   %-6d %6.2f %4d %4d %12.1f %4d %4d" % r)

    # 峰值
    pk = max(rows, key=lambda r: r[4])
    print("   PEAK maxV = %.3g px/s @idx=%d t=%.2fs ; oob_max=%d ; nan_max=%d"
          % (pk[4], pk[0], pk[1], max(r[5] for r in rows), max(r[6] for r in rows)))
    print("   nB 首/末 = %d -> %d ; nL 首/末 = %d -> %d"
          % (rows[0][2], rows[-1][2], rows[0][3], rows[-1][3]))
    # 前 8 个最大速率抽样（末帧）
    last = frames[-1].get("bs") or []
    top = sorted(last, key=lambda b: -spd(b))[:topk]
    print("   末帧速率 top%d: %s" % (topk, ", ".join(
        "#%s(k=%s) v=%.3g" % (b.get("i"), b.get("k"), spd(b)) for b in top)))
    print()


def main():
    ids = sys.argv[1:] or [
        "1791305916635", "1791299136159",
        "1791308255483", "1791308239180", "1791307989577",
        "1791295184655", "1791279286977",
        "1791305111884",
    ]
    for bid in ids:
        try:
            scan(bid)
        except Exception as e:
            print("== %s : ERR %s" % (bid, e))
    print("DONE")


if __name__ == "__main__":
    main()
