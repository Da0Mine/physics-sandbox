# -*- coding: utf-8 -*-
"""R88-D5 负对照的诊断：**先量后改**。

问题（core 回归 mVj3zW）：D5 负对照 ppTail=8.976px，判据 > 20.0 红。而文件头注释记录的历史实测是
431.6 / 94.2px，差 4 个量级。同一个夹具、同一个判据，读数从 431→94→9 掉了两个量级 —— 要么
① 负对照的振幅本身随时间变化（指数增长/衰减 ⇒ 读数 = 过去了多长时间 ⇒ 载荷相关 = 假红）；
② 尾巴 40 帧覆盖不到振荡周期（周期太长 ⇒ 读数 = 相位相关 = 假红）；
③ 球睡着了（Matter.Sleeping）⇒ S.cur 冻住，读数偶然很小。

本诊断只打印，不改产品、不改探针。做法：NEGCTRL 之后**连续采样 1500 帧**，把 d=S.cur−S.len
序列分 15 段打印峰峰/均值的**包络**，同时打印球的速度（真值）、睡眠标志、以及解析周期估计。

用法： D:/python3.12.1/python.exe _diag_r88r_negctrl.py [index.html]
"""
import sys, os, json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

# ── 夹具：抄 _probe_r88.py 的 SPR_FIX / SPR_NEGCTRL（逐字，只加导出）───────────
SPR_FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  var cx=700,ay=150.0,by=500.0,rb=20,ha=10,nsp=cfg.nsp||1;
  var anc=mkBoundary([[cx-ha,ay-ha],[cx+ha,ay-ha],[cx+ha,ay+ha],[cx-ha,ay+ha]],
                     {shape:'poly',closed:true});
  anc.fixed=true;Matter.Body.setStatic(anc.mb,true);
  var bp=[],k,a;
  for(k=0;k<40;k++){a=k/40*6.2832;bp.push([cx+Math.cos(a)*rb,by+Math.sin(a)*rb]);}
  var ball=mkBoundary(bp,{shape:'circle',rad:rb,closed:true});
  var S=[],i;
  for(i=0;i<nsp;i++){
    var Si=makeSpring(cx+i*0.001,ay,cx+i*0.001,by);
    Si.anc[0]={B:anc};springAnchorOffset(Si,0);
    Si.anc[1]={B:ball};springAnchorOffset(Si,1);
    applyParam(Si,PARAM_DEFS.sk,cfg.ks);
    refreshSpringGeom(Si);S.push(Si);
  }
  Matter.Body.setVelocity(ball.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(ball.mb,0);
  Matter.Sleeping.set(ball.mb,false);
  window.__S=S[0];window.__Slist=S;window.__ball=ball;window.__anc=anc;
  var ks0=springKEff(S[0].ks);
  return {ks:S[0].ks,keff:ks0,nsp:nsp,GRAV:GRAV,dampEff:springDamp(S[0]),
          gainAcc:springAccGain(ks0),fmax:springFMax(ks0),len:S[0].len,
          mass:ball.mb.mass,invMass:ball.mb.invMass,ballY:ball.y,
          restitution:ball.mb.restitution,frictionAir:ball.mb.frictionAir,
          sleepingEnabled:!!(MW&&MW.engine&&MW.engine.enableSleeping),ballMassProp:ball.mass};}"""

SPR_NEGCTRL = r"""()=>{
  var S=window.__S,ball=window.__ball,i;
  for(i=0;i<(window.__Slist||[]).length;i++){
    if(typeof applyParam==='function'&&PARAM_DEFS.sdamp)applyParam(window.__Slist[i],PARAM_DEFS.sdamp,0);
    window.__Slist[i].damp=0;
  }
  ball.y-=20;
  if(ball.mb&&Matter.Body.setPosition)Matter.Body.setPosition(ball.mb,{x:ball.x,y:ball.y});
  if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);
  return {damp:S.damp,ballY:ball.y};}"""

# ── 连续采样 1500 帧：原始 d 序列 + 速度 + 睡眠标志 ────────────────────────────
TRACE = r"""(nFrames)=>{
  var S=window.__S,ball=window.__ball,d=[],v=[],slp=[],t=[];
  return new Promise(function(res){
    var nf=0,t0=null;
    function loop(ts){
      if(t0===null)t0=ts;
      d.push(S.cur-S.len);
      var mb=ball.mb;
      v.push(mb?mb.velocity.y*240:0);   // MU-01：属性值 = prop，×240 = 真值×4
      slp.push(mb?!!mb.isSleeping:null);
      t.push(ts-t0);
      nf++;
      if(nf<nFrames)requestAnimationFrame(loop);
      else res({d:d,v:v,slp:slp,t:t,len:S.len,kTot:Math.min(springKEff(S.ks),SPR_K_MAX),
                keff:springKEff(S.ks)});
    }
    requestAnimationFrame(loop);
  });
}"""


def pp(a):
    return max(a) - min(a)


# ── 负对照 v2：把「挪开 20px」做成**确定量** ────────────────────────────────
# v1 的缺陷：`Matter.Body.setPosition` 默认不更新 `positionPrev`，Matter 的 Verlet 积分
#   于是把这一跳读成「瞬时速度 = 20px / 该帧 delta」。帧 delta 随会话负载浮动 ⇒ **踢入的能量
#   本身就是载荷相关的**（实测球 |v|max 2409 ~ 11700 px/s，4.9 倍散布）。负对照的振幅因此
#   在 24~153px 之间乱跳，8.976 只是同一分布落在低端的另一次抽样 —— 判据 >20 只剩 1.2 倍余量。
# v2：挪开之后显式把速度置 0（Matter.Body.setVelocity 会把 positionPrev 一起摆正）⇒ 初态是
#   「离平衡 20px、速度 0」，振幅有**解析期望**：pp = 2×20 = 40px，与负载无关。
SPR_NEGCTRL2 = r"""()=>{
  var S=window.__S,ball=window.__ball,i;
  for(i=0;i<(window.__Slist||[]).length;i++){
    if(typeof applyParam==='function'&&PARAM_DEFS.sdamp)applyParam(window.__Slist[i],PARAM_DEFS.sdamp,0);
    window.__Slist[i].damp=0;
  }
  var d0=S.cur-S.len;                 // 挪之前离自然长的偏差
  ball.y-=20;
  if(ball.mb&&Matter.Body.setPosition)Matter.Body.setPosition(ball.mb,{x:ball.x,y:ball.y});
  if(ball.mb&&Matter.Body.setVelocity)Matter.Body.setVelocity(ball.mb,{x:0,y:0});
  if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);
  var mb=ball.mb;
  return {damp:S.damp,d0:d0,d1:S.cur-S.len,
          vyProp:mb?mb.velocity.y:null,
          ppvPrev:mb?Math.hypot(mb.position.x-mb.positionPrev.x,mb.position.y-mb.positionPrev.y):null};}"""


# ── 负对照 v3：把「挪开」做成**大而确定**的位移（100px）+ 显式静止 ─────────────
# v1/v2 的病根不在仪器而在**物理量的选取**：damp=0 时这套夹具是**数值不稳定**的
#   （实测 25s 内振幅 90 → 587px 单调增长，球速真值到 1.9e4 px/s），于是「t 时刻的振幅」
#   这个量本身就随「物理上过去了多久」乱变；而物理时长由 MW.acc 的墙钟累加器决定
#   （stepMatter：MW.acc+=dt，每帧最多补 4 个 1/60 ⇒ 负载重时物理走慢动作）⇒
#   「固定 3000ms 后量一次」= 载荷相关。实测 10 次抽样：9 次 24~595px，1 次 8.976px。
# v3 的三条改动一起把读数钉住：
#   ① 位移 20 → 100px（振幅的**解析期望 pp = 200px**，比 20px 时大一个量级）；
#   ② 挪完显式清零速度（setVelocity 会把 positionPrev 一并摆正）⇒ 初态定义明确；
#   ③ 判据不再取「某一时刻的读数」，改取**帧预算内滑窗最大值**（见 LOUDSCAN）。
SPR_NEGCTRL3 = r"""(dx)=>{
  var S=window.__S,ball=window.__ball,i;
  for(i=0;i<(window.__Slist||[]).length;i++){
    if(typeof applyParam==='function'&&PARAM_DEFS.sdamp)applyParam(window.__Slist[i],PARAM_DEFS.sdamp,0);
    window.__Slist[i].damp=0;
  }
  var d0=S.cur-S.len;
  ball.y-=(dx||100);
  if(ball.mb&&Matter.Body.setPosition)Matter.Body.setPosition(ball.mb,{x:ball.x,y:ball.y});
  if(ball.mb&&Matter.Body.setVelocity)Matter.Body.setVelocity(ball.mb,{x:0,y:0});
  if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);
  return {dampEff:(typeof springDamp==='function')?springDamp(S):null,d0:d0,d1:S.cur-S.len,
          len:S.len,cur:S.cur,kick:dx||100};}"""

# ── 帧预算内的**滑窗最响**扫描：不碰墙钟、不碰固定帧号 ────────────────────────
# 判据的形状从「第 N 帧那一瞬间有多响」换成「预算内**有没有响过**」——后者与负载无关：
# 负载重只可能让同一帧预算覆盖的物理时间变短，而 ① 起振的头 40 帧本身就是最响的（位移给定），
# ② 预算给到 420 帧（≈7s）足以把整段增长都扫到。
LOUDSCAN = r"""(budget)=>{
  var S=window.__S,d=[],t=[],nf=0;
  return new Promise(function(res){
    function loop(ts){
      d.push(S.cur-S.len);t.push(ts);nf++;
      if(nf<(budget||420))requestAnimationFrame(loop);else{
        function pp(a){var lo=1e9,hi=-1e9;for(var q=0;q<a.length;q++){if(a[q]<lo)lo=a[q];if(a[q]>hi)hi=a[q];}return hi-lo;}
        var W=40,best=-1,at=-1,i;
        for(i=0;i+W<=d.length;i++){var v=pp(d.slice(i,i+W));if(v>best){best=v;at=i;}}
        res({maxPP40:best,argmax:at,ppFirst40:pp(d.slice(0,W)),
             ppTail:pp(d.slice(d.length-W)),n:d.length,
             wallMs:(t.length>1)?(t[t.length-1]-t[0]):0});}
    }
    requestAnimationFrame(loop);
  });
}"""


# ── 复刻探针 D5 的**时序**：goto → 600 → SPR_FIX → NEGCTRL → 3000 → SPR_SAMPLE ──
# 目的：同一个夹具、同一个判据，为什么读数会从 431 → 94 → 9 掉两个量级。
# 关键区分：若「负对照写入了 damp=0，但窗口恰好落在**增长尚未起来**的那一段」⇒ 载荷相关假红；
#           若「damp=0 根本没写进去（产品自己仍按 7.1 计阻尼）」⇒ 那是**负对照本身失效**，
#           读数会随时间衰减，同样是载荷相关。
DAMPREAD = r"""()=>{
  var S=window.__S;
  return {objDamp:S.damp, effDamp:(typeof springDamp==='function')?springDamp(S):null,
          paramDampDef:(typeof PARAM_DEFS!=='undefined'&&PARAM_DEFS.sdamp)?PARAM_DEFS.sdamp.def:null,
          cur:S.cur,len:S.len,d:S.cur-S.len,
          vy:window.__ball.mb?window.__ball.mb.velocity.y*240:null,
          sleep:!!(window.__ball.mb&&window.__ball.mb.isSleeping)};}"""


def main():
    print("=" * 78)
    print("R88-D5 负对照诊断  基线 = %s" % HTML)
    print("=" * 78)
    with Suite(viewport=(1500, 1000), html=HTML) as s:
        pg = s.page
        pg.goto(s.url); pg.wait_for_timeout(700)
        st = pg.evaluate(SPR_FIX, {"ks": 5000, "nsp": 1})
        print("\n[夹具] " + json.dumps({k: st[k] for k in
              ("ks", "keff", "len", "GRAV", "dampEff", "gainAcc", "fmax",
               "mass", "frictionAir", "restitution",
               "sleepingEnabled", "ballY", "ballMassProp")},
              ensure_ascii=False, indent=2))
        pg.wait_for_timeout(3000)
        q0 = pg.evaluate(DAMPREAD)
        print("\n[负对照前 · 正常工况末态] " + json.dumps(q0, ensure_ascii=False))
        n = pg.evaluate(SPR_NEGCTRL)
        print("[NEGCTRL] " + json.dumps(n, ensure_ascii=False))
        print("[NEGCTRL 之后 · 产品自己的阻尼账本] " + json.dumps(pg.evaluate(DAMPREAD), ensure_ascii=False))

        tr = pg.evaluate(TRACE, 1500)
        d, v, slp, t = tr["d"], tr["v"], tr["slp"], tr["t"]
        print("\n采样 %d 帧，时长 %.2fs（%.1f fps）" % (len(d), t[-1] / 1000.0,
                                                  len(d) / (t[-1] / 1000.0)))
        print("\n[包络：每 100 帧一段]  d=S.cur−S.len")
        print("  %6s %9s %9s %9s %9s  %s" % ("帧段", "均值", "峰峰", "最小", "最大", "睡眠帧数"))
        for i in range(0, len(d), 100):
            seg_d = d[i:i + 100]
            seg_s = slp[i:i + 100]
            print("  %6s %9.3f %9.3f %9.3f %9.3f  %d"
                  % ("%d-%d" % (i, i + len(seg_d)), sum(seg_d) / len(seg_d),
                     pp(seg_d), min(seg_d), max(seg_d),
                     sum(1 for x in seg_s if x)))
        # 与探针同口径的 150 帧窗：尾巴 40 帧，按不同起点重复，暴露相位/时间依赖
        print("\n[同口径 150 帧窗 · 尾巴 40 帧峰峰，起点扫描]  （探针 D5 只跑一次 ⇒ 相当于随机落一个起点）")
        print("  %8s %10s %10s %10s" % ("起点帧", "全窗峰峰", "尾40峰峰", "窗内末值"))
        tails = []
        for st0 in range(0, max(1, len(d) - 150), 75):
            w = d[st0:st0 + 150]
            if len(w) < 150:
                break
            tl = pp(w[-40:])
            tails.append(tl)
            print("  %8d %10.3f %10.3f %10.3f" % (st0, pp(w), tl, w[-1]))
        if tails:
            print("\n  ⇒ 尾40峰峰：最小 %.3f  最大 %.3f  中位 %.3f  （判据 >20px ⇒ %s）"
                  % (min(tails), max(tails), sorted(tails)[len(tails) // 2],
                     "可能假红" if min(tails) < 20 else "稳"))
        # 周期估计：数 d 过零次数
        cross = sum(1 for i in range(1, len(d)) if (d[i - 1] < 0) != (d[i] < 0))
        mean0 = sum(d) / len(d)
        crossm = sum(1 for i in range(1, len(d)) if (d[i - 1] - mean0 < 0) != (d[i] - mean0 < 0))
        dur = t[-1] / 1000.0
        print("\n[周期/稳定性] 过零 %d 次（绕均值过零 %d 次）⇒ 周期≈%.3fs；"
              "振幅首段 %.2fpx → 末段 %.2fpx（比 %.3f）"
              % (cross, crossm, (2 * dur / crossm if crossm else -1),
                 pp(d[:100]), pp(d[-100:]),
                 (pp(d[-100:]) / pp(d[:100])) if pp(d[:100]) > 0 else -1))
        print("        球 y 向速度真值：|v|max=%.1fpx/s  |v|均值=%.1fpx/s；睡眠帧 %d/%d"
              % (max(abs(x) for x in v), sum(abs(x) for x in v) / len(v),
                 sum(1 for x in slp if x), len(slp)))
        print("\n[页内错误] %s" % (s.pageerrors or "无"))

        # ── 复刻探针 D5 的真实时序（含 goto 重载），连做 5 次看散布 ──────────────
        print("\n" + "=" * 78)
        print("复刻探针 D5 时序（goto→600→FIX→NEGCTRL→3000→150帧窗），连做 5 次")
        print("=" * 78)
        print("  %4s %9s %9s %9s %9s %9s %9s  %s"
              % ("#", "dampEff", "全窗pp", "尾40", "mean", "球|v|max", "睡眠帧", "判定(>20)"))
        tails = []
        for it in range(5):
            pg.goto(s.url); pg.wait_for_timeout(600)
            t0 = pg.evaluate(SPR_FIX, {"ks": 5000, "nsp": 1})
            pg.evaluate(SPR_NEGCTRL)
            dd = pg.evaluate(DAMPREAD)
            pg.wait_for_timeout(3000)
            tr2 = pg.evaluate(TRACE, 150)
            d2, v2, sl2 = tr2["d"], tr2["v"], tr2["slp"]
            tl = pp(d2[-40:])
            tails.append(tl)
            print("  %4d %9s %9.3f %9.3f %9.3f %9.1f %9d  %s"
                  % (it + 1, dd["effDamp"], pp(d2), tl, sum(d2) / len(d2),
                     max(abs(x) for x in v2), sum(1 for x in sl2 if x),
                     "过" if tl > 20 else "**假红**"))
            sys.stdout.flush()
        print("\n  ⇒ 5 次尾40峰峰：min %.3f  max %.3f（判据 >20 ⇒ 最坏情形 %s）"
              % (min(tails), max(tails), "假红" if min(tails) <= 20 else "稳定"))
        print("\n[页内错误] %s" % (s.pageerrors or "无"))

        # ── v1（setPosition 裸调用）vs v2（显式清零速度）交替，各 4 次 ────────────
        print("\n" + "=" * 78)
        print("负对照 v1 vs v2 交替各 4 次（v2 初态有解析期望：离平衡 20px、速度 0 ⇒ pp=40px）")
        print("=" * 78)
        print("  %3s %4s %10s %10s %10s %10s %10s %10s  %s"
              % ("#", "版", "d0→d1", "ppvPrev", "全窗pp", "前半pp", "尾40", "球|v|max", "判定(>20)"))
        res = {"v1": [], "v2": []}
        for it in range(4):
            for ver, js in (("v1", SPR_NEGCTRL), ("v2", SPR_NEGCTRL2)):
                pg.goto(s.url); pg.wait_for_timeout(600)
                pg.evaluate(SPR_FIX, {"ks": 5000, "nsp": 1})
                pg.evaluate(js)
                dd = pg.evaluate(DAMPREAD)
                pg.wait_for_timeout(3000)
                tr3 = pg.evaluate(TRACE, 150)
                d3, v3, sl3 = tr3["d"], tr3["v"], tr3["slp"]
                h = len(d3) // 2
                tl = pp(d3[-40:])
                res[ver].append(tl)
                print("  %3d %4s %10s %10s %10.3f %10.3f %10.3f %10.1f  %s"
                      % (it + 1, ver, "→%.2f" % dd["d"] if ver == "v2" else "-",
                         "-", pp(d3), pp(d3[:h]), tl, max(abs(x) for x in v3),
                         "过" if tl > 20 else "**假红**"))
                sys.stdout.flush()
        print("\n  v1 尾40：%s   （散布 %.1f 倍）"
              % (["%.1f" % x for x in res["v1"]],
                 max(res["v1"]) / max(1e-9, min(res["v1"]))))
        print("  v2 尾40：%s   （散布 %.1f 倍）"
              % (["%.1f" % x for x in res["v2"]],
                 max(res["v2"]) / max(1e-9, min(res["v2"]))))
        print("  解析期望 pp = 2×20 = 40px；v2 实测中位 %.1f ⇒ %s"
              % (sorted(res["v2"])[len(res["v2"]) // 2],
                 "与推导相符" if abs(sorted(res["v2"])[len(res["v2"]) // 2] - 40) < 16 else "**与推导不符，需再查**"))
        print("\n[页内错误] %s" % (s.pageerrors or "无"))

        # ── v3：100px 位移 + 帧预算内滑窗最响（判据的新形状）────────────────────
        print("\n" + "=" * 78)
        print("v3：位移 100px（解析 pp=200px）+ 帧预算 420 的滑窗最响扫描，连做 5 次")
        print("=" * 78)
        print("  %3s %9s %9s %10s %10s %10s %10s %9s  %s"
              % ("#", "d0→d1", "maxPP40", "出现帧", "首40pp", "末40pp", "帧数", "墙钟ms", "判定(>20)"))
        loud = []
        for it in range(5):
            pg.goto(s.url); pg.wait_for_timeout(600)
            pg.evaluate(SPR_FIX, {"ks": 5000, "nsp": 1})
            k = pg.evaluate(SPR_NEGCTRL3, 100)
            pg.wait_for_timeout(3000)
            sc = pg.evaluate(LOUDSCAN, 420)
            loud.append(sc["maxPP40"])
            print("  %3d %9s %9.3f %10d %10.3f %10.3f %10d %9.0f  %s"
                  % (it + 1, "%.1f→%.1f" % (k["d0"], k["d1"]), sc["maxPP40"], sc["argmax"],
                     sc["ppFirst40"], sc["ppTail"], sc["n"], sc["wallMs"],
                     "过" if sc["maxPP40"] > 20 else "**假红**"))
            sys.stdout.flush()
        print("\n  ⇒ 5 次滑窗最响：min %.1f  max %.1f（判据 >20 ⇒ 最坏余量 %.1f 倍）"
              % (min(loud), max(loud), min(loud) / 20.0))
        print("  解析期望 200px ⇒ 实测最差 %.1f 与推导比 %.2f 倍"
              % (min(loud), min(loud) / 200.0))
        print("\n[页内错误] %s" % (s.pageerrors or "无"))
    print("=" * 78)


if __name__ == "__main__":
    main()
