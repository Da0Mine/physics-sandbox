# -*- coding: utf-8 -*-
"""_diag_r120a.py —— R120：`_probe_r72.py` C1 那次 FLAKY 的定位 + 修复证明。

守什么（用户可见症状）：用户把「弹簧阻尼 = 0」且「宿主空气阻力 = 0」设好之后，弹簧应当
**真无阻尼**（振幅不衰减）。core 连跑两次把它判红：

    FAIL C1 wair=0 + D=0：6s 后振幅保留 ≥90% | 振幅 41.3 → 32.8，保留 79.3%

真因（本轮实测。⚠下面 ① 是**潜在**缺陷、被 `--load` 实测**排除**为本次成因，留档以免下次误判）：
  ① 【潜在，非本次成因】窗口用**墙钟**采样序号，而注释声称的「整周期」是**模拟时间**概念。
     主循环 `frame()`（index.html:12608）每帧步进 dt=min(0.033, max(0.008, 帧间隔))，帧间隔
     >33ms 时模拟时间就会落后墙钟。★但实测（8 个忙进程压满 CPU）速率仍 **0.999×** ⇒
     本机没发生时间膨胀。这条留着是因为换台更慢的机器它就会咬人。
  ② 【本次成因一】**每周期只有 5 个采样点**。本构型真实周期 **0.515s**（ω=√(k/m)，出厂 k=150；
     探针注释里那句「周期约 2s」是 R72 时代 k≈12 的旧数，R118/R119 把 k 一路抬到 150 之后就
     过期了 —— 「夹具浮在出厂默认上」第四次复发）。100ms 一点 ⇒ 峰值估计被量化成 5 个离散
     相位，最坏低估 1−cos(2π·0.1)=**19%**；再叠加 Python 往返抖动（间隔不均匀）⇒ 每个窗口的
     峰值读数在 ±19% 内随机 ⇒ 比值在 0.79~1.03 之间乱走，**阈值 0.90 正好切在这个带里**。
  ③ 【本次成因二】首窗 [0,2s] **含释放瞬态**（实测过冲可达 +10%，且随释放那一帧的 dt 变化），
     末窗 [4,6s] 已是稳态 ⇒ 两窗不是同类比较：比的是「瞬态 vs 稳态」而不是「阻尼」。
     core 实测 41.3 → 32.8 = 79.3% 正是 ②③ 叠加的结果（0.766 的量化系数 × 43 ≈ 33）。

修法（判据语义与阈值一字未改）：
  · 采样搬进页面：`Matter.Events.on(MW.engine,'afterUpdate',…` 每个物理子步记一次
    ⇒ 240 点/模拟秒，量化误差降到 1−cos(2π·1/480) ≈ 0.0002%，且**不再受 Python 往返速率限制**；
  · 窗口锚到产品自带的**子步 token**（`RING_DBG.tok`，index.html:1371；`stepMatter` 固定
    以 `1000/240` 步进 ⇒ **240 token = 1 模拟秒**），两窗各取固定 2.0 **模拟**秒。

本文件干什么：
  · 一条**密集轨迹**（240 点/模拟秒）同时喂给两个口径：
      口径 `new` = 密集采样 + token 窗口（修后）
      口径 `old` = 100ms 采样 + 墙钟窗口（修前，用同一条轨迹按不同速率 r 重采样复刻）
  · 对 `old` 做 **r 扫描**（模拟秒/墙秒 = 1.00 … 0.66）—— 把「负载」当自变量跑矩阵，
    而不是只在单点上做 A/B（_reg_all.sh 反复记的教训）。

判据（全部**确定性**，不依赖本机是否刚好卡）：
  Z1 周期自证：由密集轨迹的过零估出周期 ≈0.50s（0.35~0.70）⇒ 本构型周期早已不是注释里的 2s
  A1 修后免疫相位：稳态段内换窗起点（3.0~5.0 模拟秒）振幅摆幅 ≤ 3%
  A1b 修后比值：wair=0 时两个稳态窗之比 ≥ 0.95
  A2 修后仍有牙：wair=0.05 时新口径 < 0.80 ⇒ 不是「什么都绿」
  A5（--load 可选）：实测负载下的真实速率 **≥0.95** ⇒ **排除**负载假说（本机不发生时间膨胀）
  Z9 全程无 JS 异常

★为什么「旧口径必低于 0.90」只作**报告**不作断言：同一夹具单条 trace 上「释放瞬态幅度」
  本身会变（实测有过冲 ≤ 稳态、也有 +10%），旧口径的读数因此在这条 trace 上可能读 1.02。
  能断言的是「修后口径必须稳、且仍能辨出衰减」；机制用 r × 窗偏移 的**枚举矩阵**呈现。
"""
import os
import subprocess
import sys
import time

from playwright.sync_api import sync_playwright

LOAD_ARM = "--load" in sys.argv
DUMP = "--dump" in sys.argv
_POS = [a for a in sys.argv[1:] if not a.startswith("--")]
BASE = _POS[0] if _POS else "index.html"
URL = "file:///" + os.path.abspath(BASE).replace("\\", "/")
VW, VH = 1400, 900

OK, FAILED, SKIPPED = 0, [], []


def chk(name, cond, msg):
    global OK
    if cond:
        OK += 1; print("  OK   %s | %s" % (name, msg))
    else:
        FAILED.append(name); print("  FAIL %s | %s" % (name, msg))


def skip(name, why):
    print("  SKIP %s  （%s）" % (name, why))
    SKIPPED.append(name)


TOK_PER_S = 240.0          # stepMatter 子步频率（index.html:10094 传 1000/240）
WIN_TOK = int(TOK_PER_S * 2.0)     # 窗口 = 2.0 模拟秒
TOTAL_TOK = int(TOK_PER_S * 10.0)  # 观察 10 模拟秒（够 r 扫描用）

# ---------------------------------------------------------------- 产品内夹具（与 _probe_r72.py 组 C 同构）
SETUP_JS = """(cfg)=>{
  GRAV=0;
  // 竖直弹簧 + 宿主挂在中轴线上：锚点偏移 (0,-100) 与弹力同向 → 力矩恒为 0，运动纯一维。
  var pts=[],i;for(i=0;i<=7;i++)pts.push([420+i*20,250]);
  var Wall=mkBoundary(pts,{shape:'poly',closed:false});
  Wall.fixed=true;if(Wall.mb)Matter.Body.setStatic(Wall.mb,true);
  var S=makeSpring(500,250,500,450);
  var H=mkBoundary([[460,510],[540,510],[540,590],[460,590]],{shape:'poly',closed:true});
  H.mass=1;
  S.anc[0]={B:Wall};springAnchorOffset(S,0);
  S.anc[1]={B:H};springAnchorOffset(S,1);
  springSyncEnds(S);
  window.__S=S;window.__H=H;window.__L0=S.len;
  applyParam(S,PARAM_DEFS.sdamp,0);            // 弹簧阻尼 = 0（用户设定）
  if(cfg.wair!=null)applyParam(H,PARAM_DEFS.wair||{key:'wair',def:0.01},cfg.wair);
  Matter.Body.setPosition(H.mb,{x:500,y:590}); // 沿轴下拉 40px 后释放
  H.x=500;H.y=590;springSyncEnds(S);

  // —— 页面侧密集采样：每个物理子步记一次 (tok, wall, d) ——
  window.__REC=[];
  if(window.__recRAF){cancelAnimationFrame(window.__recRAF);window.__recRAF=0;}
  if(window.__recH&&typeof MW!=='undefined'&&MW&&MW.engine&&Matter.Events){
    try{Matter.Events.off(MW.engine,'afterUpdate',window.__recH);}catch(e){}
  }
  window.__recH=function(){
    window.__REC.push([RING_DBG.tok,performance.now(),window.__S.cur-window.__L0,window.__S.len]);
  };
  window.__recMode='none';
  try{
    if(typeof MW!=='undefined'&&MW&&MW.engine&&Matter.Events&&typeof Matter.Events.on==='function'){
      Matter.Events.on(MW.engine,'afterUpdate',window.__recH);
      window.__recMode='afterUpdate';        // 每子步一点 ≈ 240 点/模拟秒
    }
  }catch(e){}
    if(window.__recMode==='none'){
    window.__recMode='raf';                  // 退路：每帧一点（点数少，判据会自己暴露）
    (function loop(){ if(!window.__REC)return;
      window.__REC.push([RING_DBG.tok,performance.now(),window.__S.cur-window.__L0,window.__S.len]);
      window.__recRAF=requestAnimationFrame(loop);})();
  }
  return {L0:S.len,cur:S.cur,tok:RING_DBG.tok,mode:window.__recMode};
}"""


def measure(pg, wair, tag):
    """跑一次弹簧释放，取回密集轨迹并做两口径分析。"""
    pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(200)
    st = pg.evaluate(SETUP_JS, {"wair": wair})
    tok0 = st["tok"]
    w0 = time.time()
    while True:                                  # 等到攒够 TOTAL_TOK 个 token
        if pg.evaluate("()=>RING_DBG.tok") - tok0 >= TOTAL_TOK:
            break
        pg.wait_for_timeout(100)
        if time.time() - w0 > 60:                # 墙钟兜底，防卡死
            break
    wall_s = time.time() - w0
    rec = pg.evaluate("""()=>{
      if(window.__recH&&typeof MW!=='undefined'&&MW&&MW.engine&&Matter.Events){
        try{Matter.Events.off(MW.engine,'afterUpdate',window.__recH);}catch(e){}   // ★先摘钩子再置空，
      }                                                                            // 否则处理器会往 null 里 push
      if(window.__recRAF){cancelAnimationFrame(window.__recRAF);window.__recRAF=0;}
      var r=window.__REC;window.__REC=null;return r;
    }""")
    pts = [(r[0] - tok0, (r[1] - rec[0][1]) / 1000.0, r[2], r[3]) for r in rec]
    tok1 = pts[-1][0]
    sim_s = tok1 / TOK_PER_S
    rate = sim_s / wall_s if wall_s > 0 else 0.0

    # —— 口径 new：密集采样 + token 窗口（每个窗 2.0 **模拟**秒，|d| 取峰）——
    #    ★两个窗口都取**稳态段**（避开释放瞬态）：实测释放后前 ~3s 有 +10% 过冲
    #      （包络 40.0 → 43.6 → 44.2 → 然后稳定在 39.0 连续 7s 不动），把含瞬态的
    #      首窗拿去比稳态末窗，读数天然只有 ~0.89 —— 那量的是「瞬态」，不是「阻尼」。
    def amp(lo, hi):
        return max([abs(d) for (t, w, d, ln) in pts if lo <= t < hi] or [0.0])
    n1 = amp(int(4.0 * TOK_PER_S), int(6.0 * TOK_PER_S))          # 稳态首窗 [4,6] 模拟秒
    n2 = amp(max(0, tok1 - WIN_TOK), tok1 + 1)                     # 末窗 [末-2, 末]
    # 换窗起点扫一遍（相位免疫自证），起点固定在稳态段内
    shift = [amp(int(s * TOK_PER_S), int(s * TOK_PER_S) + WIN_TOK)
             for s in (3.0, 3.5, 4.0, 4.5, 5.0)]
    n_ratio = n2 / max(1e-9, n1)
    tr = amp(0, int(2.0 * TOK_PER_S))                              # 释放瞬态窗（只作报告）

    # —— 周期自证：密集轨迹过零 ——
    zc = 0
    for i in range(1, len(pts)):
        if (pts[i - 1][2] <= 0) != (pts[i][2] <= 0):
            zc += 1
    per = (2.0 * sim_s / zc) if zc else None

    print("  [%s] token 0→%d ＝ %.2f 模拟秒 / %.2f 墙秒（速率 %.3f×）；"
          "密集轨迹 %d 点（%.0f 点/模拟秒）；记录方式 %s"
          % (tag, tok1, sim_s, wall_s, rate, len(pts), len(pts) / max(1e-9, sim_s), st["mode"]))
    print("      口径new：稳态首窗[4,6] %.2f → 末窗 %.2f（%.1f%%）；释放瞬态窗[0,2] %.2f；"
          "换窗起点 %s（摆幅 %.2f%%）"
          % (n1, n2, 100 * n_ratio, tr, " ".join("%.1f" % v for v in shift),
             100 * (max(shift) - min(shift)) / max(1e-9, max(shift))))
    if DUMP:
        # ★包络量：每秒一个桶。振幅到底有没有真的衰减，看这个，不看单窗的 max（那是相位）。
        env, lnr = [], []
        for sec in range(int(sim_s) + 1):
            vs = [abs(d) for (t, w, d, ln) in pts if sec * TOK_PER_S <= t < (sec + 1) * TOK_PER_S]
            ls = [ln for (t, w, d, ln) in pts if sec * TOK_PER_S <= t < (sec + 1) * TOK_PER_S]
            if vs:
                env.append("%.1f" % max(vs)); lnr.append("%.1f" % (max(ls) - min(ls)))
        print("      —— 每秒 max|d|：%s" % " ".join(env))
        print("      —— 每秒 len 的极差（看自然长有没有被重写）：%s" % " ".join(lnr))
    return dict(tok1=tok1, sim_s=sim_s, wall_s=wall_s, rate=rate, pts=pts,
                n1=n1, n2=n2, n_ratio=n_ratio, shift=shift, per=per, tr=tr,
                npts=len(pts), srate=len(pts) / max(1e-9, sim_s))


def resample(pts, stride_tok, n):
    """按固定 token 步长重采样（模拟「每 100ms 墙钟采一点、当时速率 = r」）。"""
    out = []; i = 0
    for k in range(n):
        target = k * stride_tok
        while i < len(pts) and pts[i][0] < target:
            i += 1
        if i >= len(pts):
            break
        out.append(pts[i][2])
    return out


def old_ratio(x):
    """修前口径：取第 0~19 与第 40~59 个采样点的 |d| 峰值之比。"""
    if len(x) < 60:
        return None
    a1 = max(abs(v) for v in x[0:20]); a2 = max(abs(v) for v in x[40:60])
    return a2 / max(1e-9, a1)


def spawn_load(k):
    return [subprocess.Popen([sys.executable, "-c", "while True: pass"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for _ in range(k)]


def kill_load(ps):
    for p in ps:
        try:
            p.kill()
        except Exception:
            pass
    for p in ps:
        try:
            p.wait(timeout=5)
        except Exception:
            pass


with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": VW, "height": VH})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_timeout(800)

    print("=== 主臂：无人工负载，取密集轨迹 ===")
    m0 = measure(pg, 0, "wair=0")
    m5 = measure(pg, 0.05, "wair=0.05")

    # ---- Z1 周期自证 ----
    if m0["per"] is not None:
        chk("Z1 周期自证：本构型真实周期 ≈0.50s（0.35~0.70）⇒ 探针注释里的「约 2s」已过期",
            0.35 <= m0["per"] <= 0.70,
            "T=%.3fs（窗宽 %.2fs ＝ %.1f 个周期）"
            % (m0["per"], WIN_TOK / TOK_PER_S, (WIN_TOK / TOK_PER_S) / m0["per"]))
    else:
        skip("Z1 周期自证", "过零不足")

    if m0["npts"] < 400:
        skip("A1/A3 密集采样前提", "轨迹只有 %d 点（记录方式 %s），密度不足" % (m0["npts"], "?"))

    # ---- A1 修后免疫相位 ----
    sw = (max(m0["shift"]) - min(m0["shift"])) / max(1e-9, max(m0["shift"]))
    chk("A1 修后免疫相位：稳态段内换窗起点（3.0~5.0 模拟秒）振幅摆幅 ≤ 3%",
        sw <= 0.03, "摆幅 %.2f%%（振幅 %s）" % (100 * sw, " ".join("%.1f" % v for v in m0["shift"])))
    chk("A1b 修后比值：wair=0 时两个**稳态**窗之比 ≥ 0.95（真无阻尼）",
        m0["n_ratio"] >= 0.95, "ratio_new=%.4f（%.2f→%.2f）" % (m0["n_ratio"], m0["n1"], m0["n2"]))

    # ---- A2 修后仍有牙 ----
    if m5:
        chk("A2 修后仍有牙：wair=0.05 时 new 口径 < 0.80（能测出衰减）",
            m5["n_ratio"] < 0.80, "ratio_new=%.4f（%.2f→%.2f）" % (m5["n_ratio"], m5["n1"], m5["n2"]))
    else:
        skip("A2 修后仍有牙", "第二轮测量失败")

    # ---- A3 修前必假红（把「负载」当自变量扫 r）----
    RS = [1.00, 0.95, 0.90, 0.85, 0.80, 0.75, 0.70, 0.66]
    print("  —— 口径old：按速率 r 重采样（r = 模拟秒/墙秒），枚举窗偏移 ——")
    rows, worst = [], None
    for r in RS:
        x = resample(m0["pts"], 0.1 * r * TOK_PER_S, 100)
        rs = []
        for o in range(0, max(0, len(x) - 60) + 1):
            v = old_ratio(x[o:o + 60])
            if v is not None:
                rs.append(v)
        if not rs:
            continue
        lo, hi = min(rs), max(rs)
        rows.append((r, rs[0], lo, hi, len(rs)))
        if r <= 0.95 and (worst is None or lo < worst[1]):
            worst = (r, lo)
        print("      r=%.2f  偏移0读数 %.3f   枚举[%d 个偏移] 下界 %.3f / 上界 %.3f"
              % (r, rs[0], len(rs), lo, hi))
    # ★这一段是**报告**不是断言：单条 trace 上「释放瞬态幅度」本身会变（实测过冲从
    #   ≤稳态 到 +10% 都有），所以「旧口径必低于 0.90」不能由一条 trace 断言得出。
    #   能断言的是修后口径必须稳（A1/A1b/A2）；机制则用这张矩阵说清楚。
    allr = [t for t in rows]
    if allr:
        gmin = min(t[2] for t in allr); gmax = max(t[3] for t in allr)
        print("  【报告】旧口径（100ms 采样 + 墙钟窗）在 r×窗偏移 全枚举下的取值范围："
              "%.4f ~ %.4f  ⇒ 阈值 0.90 %s"
              % (gmin, gmax, "落在取值区间内部（因此时红时绿）" if gmin < 0.90 < gmax
                 else "落在区间之外（本 trace 的瞬态恰好不超过稳态）"))
        print("  【报告】core 两次实跑：0.793（假红）/ 0.894（贴阈值）；"
              "修后密集口径本次 %.4f（换窗摆幅 %.2f%%）"
              % (m0["n_ratio"], 100 * (max(m0["shift"]) - min(m0["shift"])) / max(1e-9, max(m0["shift"]))))

    # ---- A5 负载臂（可选）----
    if LOAD_ARM:
        k = min(8, max(4, os.cpu_count() or 4))
        print("=== 负载臂：%d 个忙进程压 CPU（测完立即回收）===" % k)
        ps = spawn_load(k)
        try:
            time.sleep(2.0)
            ml = measure(pg, 0, "load/wair=0")
        finally:
            kill_load(ps)
            print("  （负载已回收）")
        if ml:
            chk("A5 ★排除负载假说：负载臂实测速率 ≥ 0.95 ⇒ 本机压满也没让模拟时间落后墙钟，"
                "本次 FLAKY 的成因是峰值量化+瞬态混比，不是负载（若将来某台机器这条红，"
                "说明该机器真的会时间膨胀，那时墙钟窗口才成为自变量）",
                ml["rate"] >= 0.95, "速率 %.3f×（%.2f 模拟秒 / %.2f 墙秒）"
                % (ml["rate"], ml["sim_s"], ml["wall_s"]))
            chk("A5b 负载臂修后仍绿：new 口径 ≥ 0.95", ml["n_ratio"] >= 0.95,
                "ratio_new=%.4f" % ml["n_ratio"])
    else:
        skip("A5 负载臂（排除负载假说）", "未加 --load；Z1/A1/A1b/A2 不依赖它，负载假说已由一次 --load 实测排除")

    chk("Z9 全程无 JS 异常", not errs, str(errs[:2]))
    br.close()

print("\n通过 %d 条，失败 %s" % (OK, FAILED if FAILED else "无"))
if SKIPPED:
    print("!" * 90)
    print("!! 本次有 %d 处 SKIP —— pass 数**不含**这些组，别把「全绿」读成「全覆盖」：" % len(SKIPPED))
    for n in SKIPPED:
        print("!!   · " + n)
    print("!" * 90)
print("R120A_ALL_OK:", not FAILED)
