# -*- coding: utf-8 -*-
"""第七批子目标③：量「M 是 m 的三倍质量 ⇒ 撞过去的动能更大」。

用户原话：「然后增加一个效果，M 是 m 的三倍质量，所以撞过去的动能也会更大」。

★★为什么必须先跑这个脚本（而不是直接改代码）：
   `B.mass` 在主程序里**早就是** m⇒1 / M⇒3（index.html 5594：`B.mass=(B.massG.type==='M')?3:1`），
   但**弹丸路径完全不读它** —— `tryLaunch()` 用同一个 `LAUNCH_K` 打出去、`impact()` 用同一个
   `TUNE.knock` 推方块，两条路径上**没有任何一处提到质量**。
   ⇒ 预期"改前"读数：m 与 M **逐位相同**（比值 1.00）。这个 1.00 就是本轮的**坏样本基准**：
      尺子先在它上面证明"它真的量得出差异"（若改前就报 >1，说明尺子读到了别的层）。
   改后 M 应当显著大于 m；m 的读数必须**与改前一致**（质量倍率对 m 恒为 1.0，表达式原样）。

量什么（全部取产品侧真值，夹具只读不写）：
  ① `peakBlkVx` —— 采样器逐帧取「存活可碎方块」的最大 |vx|（px/s）。
     ★这是"撞过去的动能"最直接的落点：方块被推走多快。**采样走 rAF，不是 50ms 轮询**
       （轮询会漏掉撞击那一帧的峰值，与 `_gm_q_smash.py` 里 `shotMaxX` 同一个坑）。
  ② `shotKE` —— 弹丸入射动能 ½·m·v²（m 取产品口径 1/3）。★这是"它自己带的动能"。
  ③ `impLog` 的逐次命中 + 按列位移（复用 `_gm_q_smash.py` 的列口径）。
  ④ 保留下来的 v1（撞碎后弹丸还剩多少）—— 质量若只影响"给对方多少"，这一项**不该变**。

用法：
  D:/python3.12.1/python.exe _gm_q_massimp.py --tag R7C              # 跑 m 与 M 两发，出对照表
  D:/python3.12.1/python.exe _gm_q_massimp.py --tag BAD --url <改前备份>
"""
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import argparse
import pathlib

from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()

# ★★Windows 文件系统**大小写不敏感** ⇒ 截图不能用 `_m/_M` 区分（实测：`_M.png` 把
#   `_m.png` 覆盖掉了，两张末态图只剩一张 —— 而打印照样说"两张都存了"，是假绿）。
SLUG = {"m": "little_m", "M": "big_M"}

ap = argparse.ArgumentParser()
ap.add_argument("--dx", type=float, default=-130.0, help="拉伸向量 x（-130 = 满拉）")
ap.add_argument("--dy", type=float, default=48.0, help="拉伸向量 y（+y 向下；48 ⇒ 仰角 ≈20°）")
ap.add_argument("--tag", default="MASS")
ap.add_argument("--wait", type=int, default=2600, help="松手后观察窗口（ms）")
ap.add_argument("--url", default=None, help="默认跑同目录 index.html；可指向备份/变异体")
ap.add_argument("--cut", type=float, default=1.05,
                help="判据：peakBlkVx 的 M/m 比值下限（改前应 ≈1.00 ⇒ 报 FAIL）")
ap.add_argument("--shot", default=None, help="存末态截图到 <路径>_little_m.png / <路径>_big_M.png")
A = ap.parse_args()
if A.url:
    URL = A.url

REST_JS = """()=>{const g=window.__game;
  return {restX:g.sl.rx-g.CAM.x, restY:g.sl.ry, W:innerWidth,
          V:Math.round(g.V_SMASH), TUNE:g.TUNE, MAXP:g.MAX_PULL, K:g.LAUNCH_K,
          mass:g.shotMass?{m:g.shotMass('m'),M:g.shotMass('M')}:null};}"""
CAM_JS = """()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode,x:Math.round(g.CAM.x)}:null;}"""
FRAG_JS = """()=>{
  const out=bodies.filter(b=>b&&!b.dead&&b._fragile)
                  .map(b=>Math.round(b.x)+","+Math.round(b.y));
  return {n:out.length, pts:out};}"""

# 列快照 / 列读回：与 `_gm_q_smash.py` **同一套口径**（身份 = 数组下标，不靠 `_gid`）
PROBE_SNAP_JS = """()=>{
  const arr=bodies.filter(b=>b&&!b.dead&&b._fragile);
  if(!arr.length)return {n:0};
  const xs=[...new Set(arr.map(b=>Math.round(b.x)))].sort((a,b)=>a-b);
  const cx=(xs[0]+xs[xs.length-1])/2;
  window.__pb=arr.map(b=>({b:b,col:(b.x<cx)?0:1,x0:Math.round(b.x),y0:Math.round(b.y)}));
  return {n:arr.length,xs:xs,cx:Math.round(cx),
          rows:window.__pb.map(r=>({col:r.col,x0:r.x0,y0:r.y0}))};}"""
PROBE_READ_JS = """()=>{
  const out=[];
  (window.__pb||[]).forEach(r=>{
    const b=r.b, alive=!!(b&&!b.dead&&bodies.indexOf(b)>=0);
    out.push({col:r.col,y0:r.y0,alive:alive,
              x:alive?Math.round(b.x):null,y:alive?Math.round(b.y):null});
  });
  return out;}"""

# ★★逐帧采样器（**纯读**：只记录，绝不写产品任何字段 —— 纪律「夹具绝不能替产品赋值」）。
#   为什么要 rAF 而不是 50ms 轮询：撞击响应只有几帧，轮询取到的是随机相位
#   （`_gm_q_smash.py` 的 `shotMaxX` 注释里记过同一个坑）。
#   `b.vx` 是产品在 impact() 里写下的 px/s 口径速度（= Matter velocity×60），
#   方块没有 mb 的（公式体）不在 `_fragile` 里，所以直接读 `b.vx` 不会读到 undefined。
SAMPLER_JS = """(rec)=>{
  if(window.__msamp&&window.__msamp.raf)return {again:1};
  const S={peak:0,peakAt:null,frames:0,raf:0,shotPeak:0,shotMass:0,lastShotVx:0};
  window.__msamp=S;
  const tick=()=>{
    S.frames++;
    for(let i=0;i<bodies.length;i++){
      const b=bodies[i];
      if(!b||b.dead||!b._fragile)continue;
      const v=Math.abs(b.vx||0);
      if(v>S.peak){S.peak=v;S.peakAt={x:Math.round(b.x),y:Math.round(b.y)};}
    }
    const g=window.__game;
    if(g&&g.shots&&g.shots.length){
      const P=g.shots[0];
      const sp=Math.hypot(P.gvx||0,P.gvy||0);
      if(sp>S.shotPeak)S.shotPeak=sp;
      S.lastShotVx=Math.round(P.gvx||0);
      S.shotMass=(P.ch==='M')?3:(P.ch==='m'?1:0);
    }
    S.raf=requestAnimationFrame(tick);
  };
  S.raf=requestAnimationFrame(tick);
  return {ok:1};}"""


def _run(pg, ch, tag2):
    """一整发：等 play → 装填 ch → 列快照 → 开采样器 → 满拉松手 → 等 → 读回。
    返回一个字典（所有数都是产品侧真值）。"""
    # 等开场运镜走完（装填被 CAM.mode!=='play' 门控）
    t = 0
    while t < 15000 and (pg.evaluate(CAM_JS) or {}).get("m") != "play":
        pg.wait_for_timeout(150)
        t += 150
    assert (pg.evaluate(CAM_JS) or {}).get("m") == "play", \
        "开场视角没回到 play：%s" % pg.evaluate(CAM_JS)

    R = pg.evaluate(REST_JS)
    restX, restY = R["restX"], R["restY"]

    # 从面板拖 ch 挂上弹弓（★坐标运行时量，不硬编码 —— 见 `_gm_shot_sling.py` 的坑）
    PM = pg.evaluate("""(c)=>{const els=[...document.querySelectorAll('#panel .char')];
        const e=els.find(x=>x.textContent===c);
        if(!e)return {miss:c,all:els.map(x=>x.textContent).join('')};
        const r=e.getBoundingClientRect();
        return {x:r.left+r.width/2,y:r.top+r.height/2,ch:e.textContent};}""", ch)
    assert not PM.get("miss"), "面板里没有字符 %s（有的：%s）" % (ch, PM.get("all"))
    pg.mouse.move(PM["x"], PM["y"])
    pg.mouse.down()
    for i in range(1, 17):
        pg.mouse.move(PM["x"] + (restX - PM["x"]) * i / 16, PM["y"] + (restY - PM["y"]) * i / 16)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(120)
    st0 = pg.evaluate("()=>{const g=window.__game;return {loaded:!!g.sl.load,"
                      "ch:(g.sl.load&&g.sl.load.ch)||null,kind:g.loadKind?g.loadKind():null};}")
    assert st0.get("loaded"), "%s 没挂上弹弓（%s）" % (ch, st0)

    f0 = pg.evaluate(FRAG_JS)
    snap = pg.evaluate(PROBE_SNAP_JS)
    pre = {"cx": snap.get("cx"), "xs": snap.get("xs"), "rows": snap.get("rows") or []}
    pg.evaluate(SAMPLER_JS, 0)

    # 按 (dx,dy) 拉开 → 松手
    px, py = restX + A.dx, restY + A.dy
    for i in range(1, 14):
        pg.mouse.move(restX + (px - restX) * i / 13, restY + (py - restY) * i / 13)
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(80)
    pg.mouse.up()

    t = 0
    while t < A.wait:
        pg.wait_for_timeout(50)
        t += 50

    f1 = pg.evaluate(FRAG_JS)
    st = pg.evaluate("""()=>{const g=window.__game;const S=window.__msamp||{};
        return {smashed:g.stats.smashed,impacts:g.stats.impacts,maxRel:Math.round(g.stats.maxRel),
                shockN:g.stats.shockN||0,shotMaxX:Math.round(g.stats.shotMaxX),
                launch:g.stats.lastLaunch||null,log:g.stats.impLog,
                peak:S.peak||0,peakAt:S.peakAt||null,frames:S.frames||0,
                shotPeak:S.shotPeak||0,shotMass:S.shotMass||0,lastShotVx:S.lastShotVx||0};}""")
    post = pg.evaluate(PROBE_READ_JS)
    return {"ch": ch, "pre": pre, "post": post, "f0": f0, "f1": f1, "st": st,
            "restX": restX, "restY": restY, "snap": snap}


def _col_dig(pre, post):
    """按键名折成 {列: (存活, 总数, 前移均值, 前移最大, Δy均值)}（与 _gm_q_smash.py 同口径）。"""
    dig = {}
    if not pre or not post:
        return dig
    for c in (0, 1):
        idx = [i for i, r in enumerate(pre["rows"]) if r["col"] == c]
        pairs = [(i, post[i]) for i in idx if i < len(post) and post[i]["alive"]]
        n0, n1 = len(idx), len(pairs)
        if pairs:
            dxs = [post[i]["x"] - pre["rows"][i]["x0"] for i, _ in pairs]
            dys = [post[i]["y"] - pre["rows"][i]["y0"] for i, _ in pairs]
            dig[c] = (n1, n0, sum(dxs) / len(dxs), max(dxs),
                      sum(abs(v) for v in dxs) / len(dxs), sum(dys) / len(dys))
        else:
            dig[c] = (0, n0, None, None, None, None)
    return dig


def _print_run(tag, r):
    st, dig = r["st"], _col_dig(r["pre"], r["post"])
    L = st.get("launch") or {}
    m = r["ch"] == "M" and 3 or 1
    v = (L.get("vx") or 0, L.get("vy") or 0)
    ke = 0.5 * m * (v[0] ** 2 + v[1] ** 2) / 1e6        # 只作相对量（1e6 归一）
    print("[%s/%s] 装填 ch=%s | 发射 v=(%s,%s) | 产品质量口径 m=%d | 入射动能(相对) %.3f"
          % (tag, r["ch"], L.get("ch"), v[0], v[1], m, ke))
    print("[%s/%s] ★peakBlkVx=%s px/s%s | 弹丸峰值速度=%s | 采样 %s 帧 | 残留 vx=%s"
          % (tag, r["ch"], round(st.get("peak", 0)), ("@%s" % st["peakAt"]) if st.get("peakAt") else "",
             round(st.get("shotPeak", 0)), st.get("frames"), st.get("lastShotVx")))
    print("[%s/%s] 场上可碎块 %s → %s（碎 %s）| smashed=%s impacts=%s maxRel=%s shockN=%s 最远x=%s"
          % (tag, r["ch"], r["f0"].get("n"), r["f1"].get("n"),
             (r["f0"].get("n", 0) - r["f1"].get("n", 0)), st["smashed"], st["impacts"],
             st["maxRel"], st["shockN"], st["shotMaxX"]))
    for c in (0, 1):
        d = dig.get(c, (0, 0, None, None, None, None))
        name = "第1列(迎弹面)" if c == 0 else "第2列(背面)"
        if d[2] is None:
            print("[%s/%s]   %s：存活 0/%d（整列没了）" % (tag, r["ch"], name, d[1]))
        else:
            print("[%s/%s]   %s：存活 %d/%d | 前移均值 %+.1f 最大 %+.1f | Δy均值 %+.1f"
                  % (tag, r["ch"], name, d[0], d[1], d[2], d[3], d[5]))
    print("[%s/%s] 命中流水（dv=这一次撞击**给方块的速度冲量** px/s ｜ km=动量传递因子）："
          % (tag, r["ch"]))
    for e in st["log"]:
        print("      rel=%-5s sm=%d  v0=%-5s v1=%-5s v1x=%-6s vn=%-6s dv=%-6s km=%-4s @(%s,%s) pen=%s"
              % (e["rel"], e["sm"], e["v0"], e["v1"], e["v1x"], e["vn"],
                 e.get("dv", "-"), e.get("km", "-"), e["bx"], e["by"], e["pen"]))
    return st, dig


def _one_page(br, ch, tag):
    ctx = br.new_context(viewport={"width": 1400, "height": 900}, device_scale_factor=1)
    ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';window.__gmSkipTitle=true;}catch(e){}")
    ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子：绕过待发队列闸门
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_timeout(1500)
    if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
        # ★★探针修缮（2026-10-08）：`TRAY_LOCKED=true` 起 `#panelToggle` 被产品**故意锁死**
        #   （第十五批②「托盘常关 + 点不开」）⇒ 点把手打不开 ⇒ 探针静默空转。
        #   产品侧只写 `touch-panel-folded` 一个类 ⇒ 直接摘类 == 展开。
        pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
        pg.wait_for_timeout(400)
    R0 = pg.evaluate(REST_JS)
    r = _run(pg, ch, tag)
    r["R0"] = R0
    r["errs"] = errs
    d = _print_run(tag, r)
    print("[%s/%s] errors = %s" % (tag, ch, errs[:2] if errs else "无"))
    if A.shot:
        # ★★切到产品自带的**建筑视图**再拍（`towerhold`，理由见 `_gm_q_smash.py` 的同名注释：
        #   play 态每帧把 target 拉回弹弓位，自己写 CAM.x 下一帧就被覆盖）。
        pg.evaluate("()=>{const g=window.__game;if(g&&g.CAM)g.CAM.mode='towerhold';}")
        pg.wait_for_timeout(1500)
        path = A.shot.replace(".png", "_%s.png" % SLUG[ch])
        pg.screenshot(path=path)
        cs = pg.evaluate(CAM_JS) or {}
        print("[%s/%s] 末态截图 %s（CAM.x=%s mode=%s）" % (tag, ch, path, cs.get("x"), cs.get("m")))
    ctx.close()
    return r, d


with sync_playwright() as p:
    br = p.chromium.launch()
    print("=" * 78)
    print("[%s] 目标 URL：%s" % (A.tag, URL))
    rm, dm = _one_page(br, "m", A.tag)
    print("-" * 78)
    rM, dM = _one_page(br, "M", A.tag)
    print("=" * 78)

    g = rm["R0"].get("mass")
    print("[%s] 产品侧质量出口 shotMass(m,M) = %s" % (A.tag, g))
    # ---- 判据：M 的峰值方块速度 / m 的峰值方块速度 ----
    vm, vM = rm["st"].get("peak", 0), rM["st"].get("peak", 0)
    ratio = (vM / vm) if vm > 1e-6 else float("inf")
    lm = (rm["st"].get("launch") or {}).get("vx", 0)
    lM = (rM["st"].get("launch") or {}).get("vx", 0)
    dv = abs(lm - lM) / max(1.0, abs(lm)) * 100
    print("[%s] ★对照：peakBlkVx  m=%s → M=%s  ⇒ 比值 **%.3f×**（判据 ≥ %.2f）"
          % (A.tag, round(vm), round(vM), ratio, A.cut))
    print("[%s] ★前提自检：两发的**入射速度**必须一致（同一次弹弓拉伸）"
          " vx m=%s M=%s 偏差 %.2f%% ⇒ %s"
          % (A.tag, round(lm), round(lM), dv, "OK" if dv < 1.0 else "★不一致，本轮作废"))
    m1 = dm[1].get(0, (0, 0, None))[2]        # dm = (st, dig) ⇒ dig 在 [1]
    M1 = dM[1].get(0, (0, 0, None))[2]
    print("[%s] ★对照：第1列前移均值  m=%s → M=%s" % (A.tag, m1, M1))
    m2 = dm[1].get(1, (0, 0, None))[2]
    M2 = dM[1].get(1, (0, 0, None))[2]
    print("[%s] ★对照：第2列前移均值  m=%s → M=%s" % (A.tag, m2, M2))
    # ★★直传读数：命中流水的第一行 = 打在迎弹面上的那一下（**未受 cascade 污染**）
    lgm = (rm["st"]["log"] or [{}])[0]
    lgM = (rM["st"]["log"] or [{}])[0]
    dvm, dvM = lgm.get("dv"), lgM.get("dv")
    r_dv = (dvM / dvm) if (dvm and dvM) else None
    print("[%s] ★直传冲量 dv（首撞）：m=%s（km=%s） → M=%s（km=%s） ⇒ 比值 **%s**（口径应为 1.500）"
          % (A.tag, dvm, lgm.get("km"), dvM, lgM.get("km"),
             "n/a" if r_dv is None else "%.3f×" % r_dv))
    km_ok = (lgm.get("km") == 1.0) and (lgM.get("km") == 1.5)
    print("[%s] ★因子自检：km(m)=1.0 且 km(M)=1.5 ⇒ %s（唯一真源 `shotMassShare`）"
          % (A.tag, "OK" if km_ok else "★不符，查 SHOT_MASS"))
    # ★★m 路径的零回归硬承诺：m 的因子恒为 1.0 ⇒ 命中流水应与改前**逐字一致**
    print("[%s] ★m 路径零回归自检（应与改前基线逐字相同）：rel/v0/v1/v1x = %s"
          % (A.tag, " ｜ ".join("%s/%s/%s/%s" % (e["rel"], e["v0"], e["v1"], e["v1x"])
                                for e in (rm["st"]["log"] or []))))
    ok = (dv < 1.0) and (ratio >= A.cut)
    print("[%s] MASS_EFFECT: %s（末态峰值比 %.3f；直传比 %s；改前基准则应当 False）"
          % (A.tag, "True" if ok else "False", ratio,
             "n/a" if r_dv is None else "%.3f" % r_dv))
    br.close()
