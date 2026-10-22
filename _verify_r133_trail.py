# -*- coding: utf-8 -*-
"""一次性：R133「物体运动轨迹显示」新功能验收。只读产品，不写任何产品文件。

★实验设计（为什么这样量）：
  轨迹是**画在 canvas 最底层**的一层像素，直接去数「画布上的深色像素」会被物体本身
  与字母污染。所以一律用**同页面内的 A/B 像素差**：
    ① 让唯一的运动体（`spawnWhole(WHOLE_PRESETS[0])` = mg，自由落体）先落完并**静止**；
    ② 此后全程物体不再移动 ⇒ 任何两张快照的差异**只可能来自轨迹层**；
    ③ 基线快照 = 「关掉轨迹」那一张，其余各张与它逐像素比。
  ⇒ 这同时排除了「物体位移」这个最大混淆项，也顺带证明轨迹确实画出来（而不是改了
     物体本身的画法）。

判据（全部末态 + 绝对量，逐条对齐用户原话）：
  A 默认关闭          : 加载后 `TRAIL_CFG.on === false`
  B 静止不显示轨迹     : 开轨迹后静止 1s，点数不增长
  C 运动→有轨迹        : 运动体的 trail 点数 > 5；且 开/关 轨迹两张快照的差异像素 >> 0
  D 固定物体不显示     : 传送带（天然 fixed）trail 点数 == 0，而其 frozen 标志为 true
  E 颜色可调          : 改成红色后，差异像素平均色显著偏红；蓝色同理
  F 实线 / 虚线        : 同一行程下「实线差异像素」> 「虚线差异像素」
  G 多久消失          : life=0.3 静止 0.8s 后差异 ≈ 0；life=8 时差异 >> 0
  H 是否消失          : **同为 life=0.3**，fade=false 时静止 0.8s 后差异仍 >> 0
  I 逐物体隔离         : 全局开 + 其中一个体 trailOn=2 ⇒ 它 0 点，另一个 > 0
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

JS_HELPERS = r"""
()=>{
  window.__snapShot=function(key){
    /* ★采样窗只取**轨迹所在的那块**（左侧 x:60~620, y:20~800）。
       全场取数会把传送带（x≈760）的滚动带面动画一起算进来 —— 首轮噪声基线 1044
       就是这么来的，占了「有轨迹」信号(≈1600) 的大半，判据被稀释。 */
    var d=cvx.getImageData(60,20,560,780);
    window['__P_'+key]=d.data;
    window['__PW_'+key]=d.width;          // ★R133f：`__snapDiff` 算外接框要用行宽
    return {w:d.width,h:d.height,px:d.data.length/4};
  };
  window.__snapDiff=function(a,b){
    var A=window['__P_'+a],B=window['__P_'+b];
    if(!A||!B||A.length!==B.length)return {err:'no-snap'};
    var n=0,rs=0,gs=0,bs=0;
    /* ★R133f：顺手给出**差异像素的外接框与质心**（采样窗内坐标，原点是 (60,20)）——
       排查「哪个东西在动/在画」时，位置比数量有用得多。 */
    var W=window['__PW_'+a]||560, x0=1e9,y0=1e9,x1=-1,y1=-1,sx=0,sy=0;
    for(var i=0;i<A.length;i+=4){
      var d=Math.abs(A[i]-B[i])+Math.abs(A[i+1]-B[i+1])+Math.abs(A[i+2]-B[i+2]);
      if(d>24){
        n++;rs+=B[i];gs+=B[i+1];bs+=B[i+2];
        var px=(i/4)%W, py=Math.floor((i/4)/W);
        if(px<x0)x0=px; if(px>x1)x1=px; if(py<y0)y0=py; if(py>y1)y1=py;
        sx+=px; sy+=py;
      }
    }
    return {diff:n,avgR:n?Math.round(rs/n):0,avgG:n?Math.round(gs/n):0,avgB:n?Math.round(bs/n):0,
            bbox:n?[x0,y0,x1,y1]:null, cen:n?[Math.round(sx/n),Math.round(sy/n)]:null};
  };
  window.__pts=function(){return (window.__W&&window.__W.trail)?window.__W.trail.length:0;};
  window.__beltPts=function(){return (window.__BELT&&window.__BELT.trail)?window.__BELT.trail.length:0;};
  /* ★夹具的「显式静定」：把运动体钉死在给定位置并清零速度。
     为什么不靠「等它自己停」：`spawnWhole` 造的体**没有 Matter 刚体**，位置由产品自己的
     `B.vx/vy` 积分驱动，落到地面附近仍在持续运动（首轮实测末态 v=1705px/s），
     于是「老点过龄淡出」的前提永远不成立 —— 判据会红，但红的是夹具不是产品。
     ★这里**不能**用 `B.fixed=true`：那条会同时命中 `trailFrozen()`，
       既停止采样、也停止绘制，就测不到「淡出」了。逐帧复位位置+清零速度才是
       「物理上静止、但仍是普通（非固定）物体」的正确夹具。 */
  window.__pin=function(B,x,y){
    window.__pinB=B;window.__pinX=x;window.__pinY=y;
    if(window.__pinLoop)return true;
    window.__pinLoop=true;
    (function loop(){
      var b=window.__pinB;
      if(b){b.x=window.__pinX;b.y=window.__pinY;b.vx=0;b.vy=0;b.av=0;}
      requestAnimationFrame(loop);
    })();
    return true;
  };
  return true;
}
"""

JS_MAKE = r"""
()=>{
  var belt=makeBelt(760,300);                     // 传送带 = 产品里天然的「固定物体」
  var w=spawnWhole(WHOLE_PRESETS[0],300,110);     // mg：自由落体，天然「运动的物体」
  window.__W=w; window.__BELT=belt;
  TRAIL_CFG.on=true;                              // 让下落过程就留下轨迹
  TRAIL_CFG.color='#111111'; TRAIL_CFG.dash=false;
  TRAIL_CFG.fade=true; TRAIL_CFG.life=8;          // 长寿：保证后面所有快照里轨迹都还在
  return {beltFrozen:trailFrozen(belt), wholeFrozen:trailFrozen(w),
          beltFixed:!!belt.fixed, wholeFixed:!!w.fixed};
}
"""

JS_DIAG = r"""
()=>{
  var L=(window.__W&&__W.trail)||[], ages=[];
  for(var i=0;i<L.length;i++)ages.push(+(trailTime-L[i].t).toFixed(3));
  /* ★R133f：G 从红变绿的关键是「**每个**会画轨迹的持有者」分别是什么状态 ——
     只看 `__W` 会把「另一个人还在画」误判成「淡出失效」。这里把三类持有者全列出来：
     已退役实体（retiredTrails）/ 自由字母（freeL）/ 运动体（__W），各自点数 + 最新点年龄。 */
  var lasts=[];
  function push(o,arr){var l=o&&o.trail;if(!l||!l.length)return;arr.push(+(trailTime-l[l.length-1].t).toFixed(2));}
  var retN=-1, retAges=[], freeAges=[], freeN=[];
  if(typeof retiredTrails!=='undefined'){
    retN=retiredTrails.length;
    for(var k=0;k<retiredTrails.length;k++)push(retiredTrails[k],retAges);
  }
  var drawnFree=0;
  for(var j=0;j<freeL.length;j++){
    var d=freeL[j];freeN.push((d&&d.trail)?d.trail.length:0);
    if(d&&!d.inBody&&!d.body){drawnFree++;push(d,freeAges);}
  }
  return {trailTime:+trailTime.toFixed(2), n:L.length,
          ageMin:ages.length?Math.min.apply(null,ages):null,
          ageMax:ages.length?Math.max.apply(null,ages):null,
          life:TRAIL_CFG.life, fade:!!TRAIL_CFG.fade,
          entCfg:(window.__W&&__W.trailCfg)||null,
          on:!!TRAIL_CFG.on, pts:__pts(), pinned:!!window.__pinB,
          retiredN:retN, retAges:retAges, freeN:freeN, freeAges:freeAges, drawnFree:drawnFree};
}
"""

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 860})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))

    def twait(sec, timeout=90000):
        """按**产品自己的时间轴**等待，而不是墙钟。
        ★为什么必须这样：`frame()` 里 `dtReal=Math.min(0.033,…)` 是**防卡顿上限**，
          headless 下帧率远低于 60fps ⇒ 墙钟 1s 里 trailTime 只推进约 1/3s。
          拿墙钟去等「多久消失」会把「时间还没到」误判成「淡出失效」（首轮就是这样红的）。
          真实浏览器 60fps 时 dt≈0.0167 不触发 clamp，两个口径一致。"""
        pg.evaluate("s=>{window.__T1=trailTime+s;}", float(sec))
        pg.wait_for_function("()=>trailTime>=window.__T1", timeout=timeout)

    pg.goto(URL)
    pg.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
    pg.wait_for_timeout(600)

    ok = {}

    # ---------------- A 默认关闭 ----------------
    a = pg.evaluate("()=>({on:TRAIL_CFG.on, live:typeof window.__trailStats})")
    ok["A"] = (a["on"] is False) and a["live"] == "function"
    print("A 默认关闭            : %s  on=%s 探针口=%s" % ("✅" if ok["A"] else "❌", a["on"], a["live"]))

    pg.evaluate(JS_HELPERS)

    # ---------------- B 静止不显示轨迹 ----------------
    # 先造一个「已经静止」的物体：直接把它放在地面上，等它稳定。
    pg.evaluate("""()=>{
      var w=spawnWhole(WHOLE_PRESETS[0],300,groundY-14);
      window.__W=w; TRAIL_CFG.on=true; TRAIL_CFG.life=8;
      return true;}""")
    twait(1.2)
    p0 = pg.evaluate("()=>__pts()")
    twait(1.0)
    p1 = pg.evaluate("()=>__pts()")
    ok["B"] = (p1 - p0) <= 0          # 静止 ⇒ 不再长点（阈值 2px 挡住原地微抖）
    print("B 静止不长点          : %s  1.2s=%d → 2.2s=%d" % ("✅" if ok["B"] else "❌", p0, p1))

    # ---------------- 干净重开：一次运动，之后全程静止 ----------------
    pg.goto(URL)
    pg.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
    pg.wait_for_timeout(600)
    pg.evaluate(JS_HELPERS)
    mk = pg.evaluate(JS_MAKE)
    print("   夹具：传送带 frozen=%s fixed=%s ｜ mg frozen=%s fixed=%s"
          % (mk["beltFrozen"], mk["beltFixed"], mk["wholeFrozen"], mk["wholeFixed"]))
    twait(2.2)                         # 先让它真的落一段、留下轨迹
    pg.evaluate("()=>__pin(__W,__W.x,__W.y)")   # ★显式静定：钉在末位置（其后全程不动）
    twait(0.5)
    st = pg.evaluate("()=>({x:Math.round(__W.x),y:Math.round(__W.y),pts:__pts()})")
    st2 = pg.evaluate("()=>__pts()")
    twait(0.5)
    st3 = pg.evaluate("()=>__pts()")
    print("   夹具：运动体已钉死 %s，点数 %d → %d（应不变）" % (st, st2, st3))
    ok["B2"] = (st3 == st2)

    # ---------------- C 运动→有轨迹 ----------------
    npts = pg.evaluate("()=>__pts()")
    pg.evaluate("()=>{TRAIL_CFG.on=false;}")      # 关轨迹 ⇒ 基线（物体已在最终位置）
    twait(0.25)
    pg.evaluate("()=>__snapShot('base')")
    pg.evaluate("()=>{TRAIL_CFG.on=true;}")       # 再开 ⇒ 画轨迹
    twait(0.25)
    pg.evaluate("()=>__snapShot('solid')")
    d_solid = pg.evaluate("()=>__snapDiff('base','solid')")
    ok["C"] = (npts > 5) and (d_solid.get("diff", 0) > 300)
    print("C 运动→有轨迹         : %s  点数=%d 差异像素=%s" % ("✅" if ok["C"] else "❌", npts, d_solid))

    # ---------------- D 固定物体不显示 ----------------
    bp = pg.evaluate("()=>__beltPts()")
    bfz = pg.evaluate("()=>trailFrozen(__BELT)")
    ok["D"] = (bp == 0) and (bfz is True)
    print("D 固定物体不显示      : %s  传送带点数=%d frozen=%s" % ("✅" if ok["D"] else "❌", bp, bfz))

    # ---------------- E 颜色可调 ----------------
    pg.evaluate("()=>{TRAIL_CFG.color='#ff0000';}")
    twait(0.25)
    pg.evaluate("()=>__snapShot('red')")
    d_red = pg.evaluate("()=>__snapDiff('base','red')")
    e1 = d_red.get("avgR", 0) - max(d_red.get("avgG", 0), d_red.get("avgB", 0)) > 40
    pg.evaluate("()=>{TRAIL_CFG.color='#0000ff';}")
    twait(0.25)
    pg.evaluate("()=>__snapShot('blue')")
    d_blue = pg.evaluate("()=>__snapDiff('base','blue')")
    e2 = d_blue.get("avgB", 0) - max(d_blue.get("avgR", 0), d_blue.get("avgG", 0)) > 40
    ok["E"] = e1 and e2
    print("E 颜色可调            : %s  红=%s 蓝=%s" % ("✅" if ok["E"] else "❌", d_red, d_blue))

    # ---------------- F 实线 vs 虚线 ----------------
    pg.evaluate("()=>{TRAIL_CFG.color='#111111';TRAIL_CFG.dash=true;}")
    twait(0.25)
    pg.evaluate("()=>__snapShot('dash')")
    d_dash = pg.evaluate("()=>__snapDiff('base','dash')")
    ok["F"] = d_dash.get("diff", 0) > 0 and d_solid.get("diff", 0) > d_dash.get("diff", 0)
    print("F 实线/虚线           : %s  实线=%d 虚线=%d"
          % ("✅" if ok["F"] else "❌", d_solid.get("diff", 0), d_dash.get("diff", 0)))
    pg.evaluate("()=>{TRAIL_CFG.dash=false;}")

    # ---------------- G 多久消失 ----------------
    # ★先量「环境噪声基线」：同样关掉轨迹、同样间隔 0.9s 的两张快照本来就有多少差异。
    #   画布上除了轨迹还有别的会变的东西（光标/悬浮/物理残余抖动），不扣掉它，
    #   「轨迹已淡出」就永远测不出 0（首轮 G 红 1002 就是这个噪声，不是淡出失效）。
    pg.evaluate("()=>{TRAIL_CFG.on=false;}")
    twait(0.25)
    pg.evaluate("()=>__snapShot('nb1')")
    twait(0.9)
    pg.evaluate("()=>__snapShot('nb2')")
    d_noise = pg.evaluate("()=>__snapDiff('nb1','nb2')")
    print("   [噪声基线] 关轨迹 0.9s 间隔固有差异 = %s" % d_noise)
    pg.evaluate("()=>{TRAIL_CFG.on=true;TRAIL_CFG.life=8;}")
    twait(0.25)
    pg.evaluate("()=>__snapShot('life8')")
    d_l8 = pg.evaluate("()=>__snapDiff('base','life8')")
    pg.evaluate("()=>{TRAIL_CFG.life=0.3;}")
    twait(0.9)                            # ★按产品时间轴等 0.9s > life=0.3 ⇒ 老点应全部过龄
    print("   [诊断·life0.3] %s" % pg.evaluate(JS_DIAG))
    pg.evaluate("()=>__snapShot('life03')")
    d_l03 = pg.evaluate("()=>__snapDiff('base','life03')")
    thr = max(80, int(d_noise.get("diff", 0) * 1.3))
    ok["G"] = d_l8.get("diff", 0) > 300 and d_l03.get("diff", 0) <= thr
    print("G 多久消失            : %s  life=8→%d  life=0.3(静止0.9s)→%d（阈值≤%d，含噪声基线）"
          % ("✅" if ok["G"] else "❌", d_l8.get("diff", 0), d_l03.get("diff", 0), thr))
    print("   [G 差异都在哪] life=8 bbox=%s cen=%s ｜ life=0.3 bbox=%s cen=%s"
          " ｜ 噪声 bbox=%s（窗内坐标，原点=(60,20)）"
          % (d_l8.get("bbox"), d_l8.get("cen"), d_l03.get("bbox"), d_l03.get("cen"),
             d_noise.get("bbox")))

    # ---------------- H 是否消失 ----------------
    pg.evaluate("()=>{TRAIL_CFG.life=0.3;TRAIL_CFG.fade=false;}")   # 同 life，只关淡出
    twait(0.9)
    pg.evaluate("()=>__snapShot('nofade')")
    d_nofade = pg.evaluate("()=>__snapDiff('base','nofade')")
    ok["H"] = d_nofade.get("diff", 0) > 300
    print("H 是否消失(不淡出)    : %s  同 life=0.3 静止0.9s 后差异=%d"
          % ("✅" if ok["H"] else "❌", d_nofade.get("diff", 0)))
    pg.evaluate("()=>{TRAIL_CFG.fade=true;TRAIL_CFG.on=true;TRAIL_CFG.life=8;}")

    # ---------------- I 逐物体开关隔离 ----------------
    pg.evaluate("""()=>{
      var w2=spawnWhole(WHOLE_PRESETS[0],620,110);
      w2.trailOn=2;                       // 强制关闭：即使全局开着也不显示
      window.__W2=w2;
      return true;}""")
    twait(2.2)                            # 让它也落完
    iso = pg.evaluate("""()=>{
      TRAIL_CFG.on=true;
      return {a:__pts(), b:(window.__W2.trail?window.__W2.trail.length:0),
              aOn:__W.trailOn, bOn:__W2.trailOn};}""")
    ok["I"] = (iso["a"] > 5) and (iso["b"] == 0)
    print("I 逐物体隔离          : %s  普通体点数=%d(开关=%s)  强制关体点数=%d(开关=%s)"
          % ("✅" if ok["I"] else "❌", iso["a"], iso["aOn"], iso["b"], iso["bOn"]))

    print()
    print("PAGEERRORS:", errs if errs else "无")
    allok = all(ok.values()) and not errs
    print("判据汇总:", " ".join("%s=%s" % (k, "✅" if v else "❌") for k, v in sorted(ok.items())))
    print("TRAIL_ALL_OK: %s" % allok)
    b.close()
