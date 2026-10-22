# -*- coding: utf-8 -*-
"""把 bug 录制 JSON 翻成：世界清单 + 复现动作序列 + 异常证据。v2

★R132-10v：三个路径改成**可用环境变量覆盖**，一份分析器跑两批（不复制夹具逻辑）：
    AN_LIST  待分析清单（默认 `_buglist.json`；第二批用 `_buglist2.json`）
    AN_DIR   录屏 JSON 目录（默认 `_bugjson`；两批实际都在 `bug_reports/json`）
    AN_OUT   结果 JSON（默认 `_buganalysis.json`；第二批用 `_buganalysis2.json`）
  ★清单里 `id` 必须是**文件名主干**：第一批是 `编号_uuid`，第二批同样传完整 id。
"""
import io, json, os, math

OUT = os.environ.get("AN_DIR", "_bugjson")
L = json.load(io.open(os.environ.get("AN_LIST", "_buglist.json"), "r", encoding="utf-8"))
RESULT = os.environ.get("AN_OUT", "_buganalysis.json")

TOOLN = {None: "指", "null": "指", "brush": "画笔", "shape": "形状", "device": "器件"}
KIN = {"W": "墨迹体", "S": "弹簧/绳/铰链", "T": "杆", "B": "磁场源", "E": "电场源",
       "q": "电荷源", "I": "电流源"}


def num(x):
    return isinstance(x, (int, float)) and not (isinstance(x, float) and (math.isnan(x) or math.isinf(x)))


def tl(s):
    if not s:
        return "?"
    m, _, sh = str(s).partition("/")
    n = TOOLN.get(m, m)
    if m in ("shape", "device") and sh and sh != "null":
        n += "[" + sh + "]"
    return n


def tool_at(frames, t):
    if not frames:
        return None
    lo, hi = 0, len(frames) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if frames[mid]["t"] < t:
            lo = mid + 1
        else:
            hi = mid
    return frames[max(0, lo - 1)].get("tool")


def inv(f):
    """一帧的世界清单"""
    d = {}
    for b in f.get("bs") or []:
        k = b.get("k") or "?"
        key = KIN.get(k, k) + (("·" + str(b.get("s"))) if b.get("s") else "")
        d[key] = d.get(key, 0) + 1
    if f.get("sp"):
        d["弹簧/绳明细"] = len(f["sp"])
    if f.get("fl"):
        d["自由字母"] = len(f["fl"])
    return d


def analyze(rec):
    frames = rec.get("frames") or []
    events = rec.get("events") or []
    meta = rec.get("meta") or {}
    W = meta.get("W") or 1400
    H = meta.get("H") or 900
    r = {"meta": {k: meta.get(k) for k in ("W", "H", "groundY", "PHYS_MODE", "GRAV")}}
    r["nframes"] = len(frames)
    r["nev"] = len(events)
    r["dur"] = round(frames[-1]["t"] / 1000.0, 1) if frames else 0
    # --- 世界清单 ---
    peak = {}
    for f in frames:
        for k, v in inv(f).items():
            if v > peak.get(k, 0):
                peak[k] = v
    r["peak"] = dict(sorted(peak.items(), key=lambda x: -x[1]))
    r["inv_first"] = inv(frames[0]) if frames else {}
    r["inv_last"] = inv(frames[-1]) if frames else {}
    r["empty"] = not peak
    # --- 体-id 出现/消失 ---
    seen = {}
    for idx, f in enumerate(frames):
        cur = {b.get("i") for b in (f.get("bs") or [])}
        for i in list(seen):
            if i not in cur:
                seen[i][1] = f["t"] / 1000.0
                if seen[i][1] - seen[i][0] > 0.3:
                    pass
        for i in cur:
            if i not in seen:
                seen[i] = [f["t"] / 1000.0, None]
    r["spawn"] = {str(k): v for k, v in sorted(seen.items())}
    # --- 异常检测 ---
    flags = []
    oob, spins, nan = set(), [], 0
    for f in frames:
        for b in f.get("bs") or []:
            x, y = b.get("x"), b.get("y")
            if x is None or y is None:
                nan += 1
                continue
            if x < -160 or x > W + 160 or y < -400 or y > H + 400:
                oob.add(b.get("i"))
            w = abs(b.get("w") or 0)
            if w > 3000:
                spins.append((round(f["t"] / 1000.0, 1), b.get("i"), round(w)))
    if nan:
        flags.append("空/NaN 坐标 ×%d" % nan)
    if oob:
        flags.append("飞出画面: 体#%s" % sorted(oob))
    if spins:
        flags.append("超高速自旋(rad/s): %s" % spins[:2])
    # 逐体速率序列
    ids = sorted({b.get("i") for f in frames for b in (f.get("bs") or [])})
    spd = {}
    for i in ids:
        vv = []
        for f in frames:
            for b in f.get("bs") or []:
                if b.get("i") == i:
                    vx, vy = b.get("vx") or 0, b.get("vy") or 0
                    vv.append((f["t"] / 1000.0, (vx * vx + vy * vy) ** 0.5,
                               (b.get("x"), b.get("y"))))
        if vv:
            spd[i] = vv
    perp = []
    for i, vv in spd.items():
        if len(vv) < 60:
            continue
        s = [x[1] for x in vv]
        n = len(s)
        mx = max(s)
        tail = max(s[int(n * 0.8):])
        if mx > 120 and tail > mx * 0.85 and r["dur"] > 8:
            perp.append("体#%d 末段速率仍 %.0fpx/s（峰值 %.0f，占 %.0f%%）"
                        % (i, tail, mx, 100 * tail / mx))
    if perp:
        flags.append("速率不衰减(疑似永动): " + "; ".join(perp[:2]))
    # 能量泵：位置单调上移
    for i, vv in spd.items():
        if len(vv) < 90:
            continue
        ys = [p[2][1] for p in vv if p[2][1] is not None]
        if len(ys) < 90:
            continue
        n = len(ys)
        if ys[-1] < ys[0] - 150 and min(ys[-n // 3:]) < min(ys[:n // 3]) - 120:
            flags.append("体#%d 持续上飞 Δy=%.0f" % (i, ys[-1] - ys[0]))
    # 抖动：高频大振幅
    for i, vv in spd.items():
        ys = [p[2][1] for p in vv if p[2][1] is not None]
        if len(ys) < 120:
            continue
        d1 = [abs(ys[k + 1] - ys[k]) for k in range(len(ys) - 1)]
        big = sum(1 for d in d1 if d > 12)
        if big > len(d1) * 0.45:
            flags.append("体#%d 逐帧抖动（%.0f%% 帧位移>12px）" % (i, 100 * big / len(d1)))
    # --- 自由字母序列 ---
    lc = [(round(f["t"] / 1000.0, 1), len(f.get("fl") or [])) for f in frames]
    r["letter_max"] = max((c for _, c in lc), default=0)
    r["letter_min_last"] = lc[-1][1] if lc else 0
    r["letter0"] = lc[0][1] if lc else 0
    # 字母消失（吞噬）
    drops = [(lc[k][0], lc[k][1], lc[k + 1][1]) for k in range(len(lc) - 1)
             if lc[k + 1][1] < lc[k][1]]
    if drops:
        r["letter_drops"] = drops[:12]
        if r["letter0"] > 0 and lc[-1][1] == 0:
            flags.append("场上字母 %d → 0（全部消失/被吞），末态世界为空" % r["letter0"])
    # 字母乱飞
    flx = {}
    for f in frames:
        for L2 in f.get("fl") or []:
            flx.setdefault(L2.get("ch") or "?", []).append(
                (f["t"] / 1000.0, L2.get("x") or 0, L2.get("y") or 0,
                 L2.get("vx") or 0, L2.get("vy") or 0))
    bad = []
    for ch, vv in flx.items():
        if not vv:
            continue
        mx = max((abs(p[3]) + abs(p[4])) for p in vv)
        ox = max(abs(p[1]) for p in vv)
        oy = max(abs(p[2]) for p in vv)
        if mx > 3000 or ox > W + 200 or oy < -300 or oy > H + 300:
            bad.append("字母 %r 速率峰值%.0f 位置极值(%.0f,%.0f)" % (ch, mx, ox, oy))
    if bad:
        flags.append("字母乱飞: " + "; ".join(bad[:3]))
    r["letters"] = sorted(flx)
    r["flags"] = flags
    # --- 动作 ---
    acts = []
    downs = {}
    for e in events:
        ty = e.get("ty")
        t = e.get("t")
        if ty == "down":
            downs[id(e)] = e
        elif ty == "up":
            d = None
            for k in list(downs):
                if e["t"] - downs[k]["t"] >= 0:
                    d = downs.pop(k)
            if d and e.get("el") and "BUTTON" in (e.get("el") or "") and e.get("x") == d.get("x"):
                acts.append({"t": round(d["t"] / 1000.0, 1), "a": "点按钮",
                             "u": (d.get("txt") or "").strip()[:30], "el": d.get("el")})
            elif d:
                dx = (e.get("x") or 0) - (d.get("x") or 0)
                dy = (e.get("y") or 0) - (d.get("y") or 0)
                acts.append({"t": round(d["t"] / 1000.0, 1), "a": "画布拖动",
                             "from": [d.get("x"), d.get("y")], "to": [e.get("x"), e.get("y")],
                             "dist": round((dx * dx + dy * dy) ** 0.5), "tool": tl(tool_at(frames, d["t"]))})
        elif ty == "key":
            acts.append({"t": round(t / 1000.0, 1), "a": "按键", "key": e.get("key")})
        elif ty in ("input", "change"):
            acts.append({"t": round(t / 1000.0, 1), "a": "改参数", "el": e.get("el"),
                         "v": (e.get("txt") or "").strip()[:18]})
        elif ty == "menu":
            acts.append({"t": round(t / 1000.0, 1), "a": "右键菜单", "x": e.get("x"), "y": e.get("y")})
        elif ty == "wheel":
            acts.append({"t": round(t / 1000.0, 1), "a": "滚轮", "el": e.get("el")})
        elif ty == "down" and False:
            pass
    # down 无 up 的（拖到一半松手/被截断）
    for k in downs:
        d = downs[k]
        acts.append({"t": round(d["t"] / 1000.0, 1), "a": "画布按下(未抬起)",
                     "from": [d.get("x"), d.get("y")], "tool": tl(tool_at(frames, d["t"]))})
    acts.sort(key=lambda a: a["t"])
    r["acts"] = acts
    r["n_act"] = len(acts)
    # 按键汇总
    ks = [a["key"] for a in acts if a["a"] == "按键"]
    r["keys"] = ks[:40]
    return r


res = []
for x in L:
    p = os.path.join(OUT, x["id"] + ".json")
    row = dict(id=x["id"], time=x["t"], size=x["s"], desc=x["d"])
    if os.path.exists(p) and os.path.getsize(p) > 0:
        try:
            d = json.load(io.open(p, "r", encoding="utf-8"))
            row.update(analyze(d.get("rec") or {}))
            row["ok"] = True
        except Exception as e:
            row["ok"] = False
            row["err"] = str(e)[:150]
    else:
        row["ok"] = False
        row["err"] = "not downloaded"
    res.append(row)

io.open(RESULT, "w", encoding="utf-8", newline="\n").write(
    json.dumps(res, ensure_ascii=False, indent=1))

for r in res:
    print("=" * 88)
    print(r["time"], "|", r["size"], "|", r["desc"])
    if not r.get("ok"):
        print("  !!", r.get("err"))
        continue
    print("  %.1fs/%d帧/%d事件 | 峰值 %s" % (r["dur"], r["nframes"], r["nev"], r["peak"]))
    print("  首帧 %s | 末帧 %s" % (r["inv_first"], r["inv_last"]))
    if r.get("letter_max"):
        print("  自由字母: 首%d 峰%d 末%d %s"
              % (r.get("letter0", 0), r["letter_max"], r.get("letter_min_last", 0),
                 r.get("letter_drops", "")))
    if r.get("letters"):
        print("  场上字母集合: %s" % r["letters"])
    if r["empty"]:
        print("  【世界为空 → 录屏里没有画面】")
    if r["flags"]:
        print("  异常: " + " | ".join(r["flags"]))
    else:
        print("  异常: （未自动检出，需人工看）")
    for a in r["acts"][:14]:
        print("   ", json.dumps(a, ensure_ascii=False))
    if len(r["acts"]) > 14:
        print("    …共 %d 个动作" % len(r["acts"]))
print("done", len(res))
