# -*- coding: utf-8 -*-
"""R81-B 诊断：锁定「高中模式仍然越滑越低」的耗散通道（**只打印数据，不改产品**）。

背景（R76 已把同一现象的机制写进产品注释，见 index.html 6699-6704）：
  曲面滑移时 Matter 每子步把接触**法向**接近速度按 e=0 直接杀掉 —— 凹槽实测残余损耗
  ~0.28/子步，球「越滑越低」。修法落在**体级 restitution 提前置 1**（新 pair 创建时
  Matter 取双方 max 就带上 1，子步内直接弹性求解，无损耗可补），但**仅限 wMuIdeal**
  （用户**显式**声明 wFrict===0）。高中模式的默认 μ=0 是「教学默认值」，被显式排除
  （effRest 注释：「不能顺带把体级 e 抬到 1，否则 R74-D/J 的『高中模式默认弹性全 0』当场失效」）。

可证伪假设 H：
  高中模式默认 μ=0 时 wFrict==null ⇒ wMuIdeal 假 ⇒ effRest = wEffE = 0
  ⇒ 补偿机器两条通道（EL：声明 e≥1；EL_Z：显式 μ=0）**都不进门**
  ⇒ 法向通道照旧每子步吃能量 ⇒ 球越滑越低。

本实验：**同一个有效 tub 夹具、同一初态，只改一个旋钮**，页内 rAF 60Hz 采样，
量「每个顶点（turn-around）的下沉量」。哪个 arm 把下沉压到 ~0，哪个就是真通道。
  ⚠ 采样率：顶点间隔 ~1.0-1.6s，Python 侧 200ms 往返只有 5-8 采样/周期（顶点幅度被低估）
    ⇒ 必须页内 rAF 采样（60 采样/周期），一次性读回。

夹具：tub（全凹槽/碗）640x380 @ (700,430)，球 r=20 放在弧上 x=弧心-150 处、再抬高 40px。
      trough（四分之一弧滑梯）开口在一端、球必然滑出去 ⇒ 只量**滑出前**的一小段。
      arc 无 arcs 元数据 ⇒ 本轮不测（单列）。夹具自证：球最低点必须显著高于地面线。

用法： D:/python3.12.1/python.exe _diag_r81b.py [index.html]
"""
import sys

from _harness import Suite

# --------------------------------------------------------------------- 夹具 + 变量注入
SETUP = r"""(cfg)=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  if(window.__rec)window.__rec.on=false;
  if(window.__armOrig)Matter.Collision.collides=window.__armOrig;
  window.__g=null;window.__rec=null;window.__arm=null;

  var w=cfg.w,h=cfg.h,cx=cfg.cx,cy=cfg.cy;
  var x0=cx-w/2,y0=cy-h/2,x1=cx+w/2,y1=cy+h/2;
  var o=null;
  if(cfg.shape==='tub')o=shapeOutline('tub',x0,y0,x1,y1);
  else if(cfg.shape==='trough')o=shapeOutline('trough',x0,y0,x1,y1);
  if(!o)return {err:'no-outline'};
  var host=mkBoundary(o.pts,{shape:cfg.shape,closed:true,arcs:o.arcs});
  if(!host)return {err:'no-host'};
  host.fixed=true;
  if(host.mb)Matter.Body.setStatic(host.mb,true);

  // 在**弧**上取一点（用 o.arcs 世界坐标圆心 + 点在 o.pts 里的下标区间）
  var ar=(o.arcs&&o.arcs.length)?o.arcs[0]:null;
  for(var z=1;o.arcs&&z<o.arcs.length;z++)if(o.arcs[z].r>ar.r)ar=o.arcs[z];
  var P=null,C=null,onArc=false;
  if(ar&&ar.i1>ar.i0){
    var want=ar.cx-cfg.offX,bd=1e9;
    for(var k=ar.i0;k<=ar.i1;k++){var d=Math.abs(o.pts[k][0]-want);if(d<bd){bd=d;P=o.pts[k];}}
    C={x:ar.cx,y:ar.cy};onArc=true;
  }
  if(!P)return {err:'no-launch'};
  var ux=0,uy=1;
  if(C){var dd=Math.hypot(P[0]-C.x,P[1]-C.y);if(dd>1e-6){ux=(P[0]-C.x)/dd;uy=(P[1]-C.y)/dd;}}
  var rad=cfg.rad;
  var bx=P[0]-ux*rad, by=P[1]-uy*rad-cfg.drop;
  var p=[],kk,aa;
  for(kk=0;kk<40;kk++){aa=kk/40*6.2832;p.push([bx+rad*Math.cos(aa),by+rad*Math.sin(aa)]);}
  var ball=mkBoundary(p,{shape:'circle',rad:rad,closed:true});
  if(!ball)return {err:'no-ball'};
  Matter.Body.setVelocity(ball.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(ball.mb,0);
  Matter.Sleeping.set(ball.mb,false);

  // ---------------- 变量注入（每个 arm 只改一处）
  var arm=cfg.arm,note='';
  function setRest(B,v){B.mb.restitution=v;var ps=B.mb.parts||[];for(var i=0;i<ps.length;i++)ps[i].restitution=v;}
  if(arm==='mu0'){                       // 用户把摩擦滑块拖到 0：显式声明 ⇒ 进 EL_Z + effRest=1
    host.wFrict=0;applyWFrict(host);ball.wFrict=0;applyWFrict(ball);note='显式 wFrict=0';
  }else if(arm==='e1body'){              // R76 的修法本体：只把**体级** e 置 1，不进门 EL/EL_Z
    setRest(host,1);setRest(ball,1);note='体级 restitution=1（无 EL/EL_Z）';
  }else if(arm==='e1knob'){              // 声明 e=1 旋钮 ⇒ effRest=1 且进 EL（ECF 预算通道）
    host.wBounc=1;applyWBounc(host);ball.wBounc=1;applyWBounc(ball);note='显式 wBounc=1';
  }else if(arm==='slop'){                // 位置修正通道探测：把允许穿透量压到近 0
    function setSlop(B,v){B.mb.slop=v;var ps=B.mb.parts||[];for(var i=0;i<ps.length;i++)ps[i].slop=v;}
    setSlop(host,1e-4);setSlop(ball,1e-4);note='slop 0.02 -> 1e-4';
  }else{note='基线（不改任何旋钮）';}
  refreshAllPairs();

  // ---------------- 记录器：页内 rAF 采样（60Hz，远高于奈奎斯特）
  window.__g={ball:ball,host:host};
  window.__rec={on:true,y:[],wx:0,n:0};
  var f0=bodies.length;
  (function loop(){
    var R=window.__rec;if(!R||!R.on)return;
    var b=window.__g.ball.mb;
    R.y.push(Math.round(b.position.y*100)/100);
    var w=Math.abs(b.angularVelocity);if(w>R.wx)R.wx=w;
    R.n++;R.f0=f0;
    requestAnimationFrame(loop);
  })();
  // 接触统计：球参与的接触里，解析通道 vs SAT、力臂
  window.__arm={on:true,n:0,ana:0,sat:0,maxLev:0};
  var orig=Matter.Collision.collides;window.__armOrig=orig;
  Matter.Collision.collides=function(a,b,pairs){
    var c=orig(a,b,pairs);
    try{
      var A=window.__g&&window.__g.ball&&window.__g.ball.mb;
      if(c&&c.collided&&A&&(c.bodyA===A||c.bodyB===A)){
        var st=window.__arm;st.n++;
        if(c._circleX)st.ana++;else st.sat++;
        var q=c.supports&&c.supports[0];
        if(q){var lev=Math.abs((q.x-A.position.x)*c.normal.y-(q.y-A.position.y)*c.normal.x);
              if(lev>st.maxLev)st.maxLev=lev;}
      }
    }catch(e){window.__arm.err=(window.__arm.err||0)+1;}
    return c;
  };

  return {mode:PHYS_MODE,shape:cfg.shape,arm:arm,note:note,onArc:onArc,
          arcC:C?[Math.round(C.x),Math.round(C.y)]:null,
          arcPt:[Math.round(P[0]),Math.round(P[1])],
          ball0:[Math.round(bx),Math.round(by)],rad:rad,drop:cfg.drop,
          wMuIdealBall:wMuIdeal(ball),wMuIdealHost:wMuIdeal(host),
          wEffMuBall:wEffMu(ball),wEffEBall:wEffE(ball),effRestBall:effRest(ball),
          mbRestBall:ball.mb.restitution,mbRestHost:host.mb.restitution,
          mbMuBall:ball.mb.friction,mbMuHost:host.mb.friction,
          mbSlopBall:ball.mb.slop,air:ball.mb.frictionAir,
          circleR:(ball.mb&&ball.mb._circleR)?ball.mb._circleR:null,
          verts:ball.mb?ball.mb.vertices.length:null,GRAV:GRAV,groundY:groundY};
}"""

READ = r"""()=>{window.__rec.on=false;
  var s=window.__arm||{};
  if(window.__armOrig)Matter.Collision.collides=window.__armOrig;
  var y=window.__rec.y.slice();
  var out={y:y,wx:window.__rec.wx,n:window.__rec.n,
           cn:s.n,ana:s.ana,sat:s.sat,maxLev:s.maxLev,err:s.err};
  var b=window.__g.ball.mb;
  out.endX=b.position.x;out.endY=b.position.y;
  return out;}"""


def sec(t):
    print("\n" + "=" * 78)
    print(t)
    print("=" * 78)


def apexes(Y, tol=0.8):
    """屏幕坐标 y 的局部极小 = 顶点（turn-around）。返回 [(帧号, y)]。"""
    out = []
    for i in range(2, len(Y) - 2):
        if Y[i] <= Y[i - 1] and Y[i] <= Y[i + 1] and Y[i] <= Y[i - 2] and Y[i] <= Y[i + 2]:
            if out and i - out[-1][0] < 8:                 # 同一次顶点的抖动
                if Y[i] < out[-1][1]:
                    out[-1] = (i, Y[i])
            elif out and abs(Y[i] - out[-1][1]) < tol:      # 相邻且几乎同高
                continue
            else:
                out.append((i, Y[i]))
    return out


def run_arm(pg, s, mode, shape, arm, cfg_over, secs=14, hz=60):
    pg.goto(s.url)
    pg.wait_for_timeout(700)
    pg.evaluate("(m)=>{PHYS_MODE=m;}", mode)
    cfg = {"shape": shape, "w": 640, "h": 380, "cx": 700, "cy": 430,
           "rad": 20, "drop": 40, "offX": 150, "arm": arm}
    cfg.update(cfg_over)
    st = pg.evaluate(SETUP, cfg)
    if "err" in st:
        print("  [skip] %s" % st)
        return None
    print("  arm=%-7s | %s" % (arm, st["note"]))
    print("    μ理想(球/槽)=%s/%s  μ生效(球)=%s  e生效=%s  体e(球/槽)=%s/%s  "
          "体μ(球/槽)=%s/%s  slop(球)=%s air=%s"
          % (st["wMuIdealBall"], st["wMuIdealHost"], st["wEffMuBall"], st["effRestBall"],
             st["mbRestBall"], st["mbRestHost"], st["mbMuBall"], st["mbMuHost"],
             st["mbSlopBall"], st["air"]))
    print("    球起点=%s r=%s 落差=%s | 弧心=%s 取点=%s _circleR=%s 顶点=%s GRAV=%s"
          % (st["ball0"], st["rad"], st["drop"], st["arcC"], st["arcPt"],
             round(st["circleR"], 3) if st["circleR"] else st["circleR"], st["verts"], st["GRAV"]))
    pg.wait_for_timeout(int(secs * 1000))
    r = pg.evaluate(READ)
    Y = r["y"]
    if len(Y) < 50:
        print("    ★采样太少（%d 帧）—— 页面卡住？" % len(Y))
        return None
    ap = apexes(Y)
    print("    采样 %d 帧（≈%.0fHz）|ω|max=%.4f | 终点 y=%.1f"
          % (len(Y), len(Y) / secs, r["wx"], r["endY"]))
    print("    顶点（帧号,y）= %s" % [(i, round(v, 1)) for i, v in ap])
    if len(ap) >= 2:
        h = [v for _, v in ap]
        df = [round(h[i + 1] - h[i], 2) for i in range(len(h) - 1)]
        per = [round((ap[i + 1][0] - ap[i][0]) / hz, 2) for i in range(len(ap) - 1)]
        print("    相邻顶点 y 差（正=变低）= %s" % df)
        print("    相邻顶点间隔(s)         = %s" % per)
        k = min(3, len(h) // 2) or 1
        print("    ▶ 下沉指标 = 末 %d 顶点均值 %.1f − 首 %d 顶点均值 %.1f = %+.1f px"
              % (k, sum(h[-k:]) / k, k, sum(h[:k]) / k, sum(h[-k:]) / k - sum(h[:k]) / k))
        # 每顶点的平均下沉（排除首跳）
        if len(df) >= 2:
            tail = df[1:]
            print("    ▶ 每顶点平均下沉（排除首跳）= %+.2f px" % (sum(tail) / len(tail)))
    print("    球参与的接触 %s 条（解析 %s / SAT %s）力臂 max=%.2e  异常=%s"
          % (r["cn"], r["ana"], r["sat"], r["maxLev"] or 0, r["err"]))
    stay = max(Y) < st["groundY"] - 40
    print("    夹具自证：球最低点 %.1f vs 地面 %.0f ⇒ %s"
          % (max(Y), st["groundY"], "停在槽内（有效）" if stay else "★掉到地面/滑出 ⇒ 仅前半段可用"))
    return dict(arm=arm, mode=mode, st=st, ap=ap, Y=Y, ok=stay)


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    arms = [("high", "tub", "base"), ("high", "tub", "mu0"), ("high", "tub", "e1body"),
            ("high", "tub", "e1knob"), ("high", "tub", "slop"),
            ("uni", "tub", "base"), ("uni", "tub", "mu0")]
    with Suite(html=html) as s:
        pg = s.page
        sec("A  同一 tub 夹具 / 同一初态，每次只改一个旋钮（14s，页内 rAF 采样）")
        res = []
        for mode, shape, arm in arms:
            print("\n  --- mode=%-4s arm=%-7s ---" % (mode, arm))
            r = run_arm(pg, s, mode, shape, arm, {})
            if r:
                res.append(r)
        sec("B  小结：下沉指标（负=变高）")
        for r in res:
            h = [v for _, v in r["ap"]]
            k = min(3, len(h) // 2) or 1
            sink = (sum(h[-k:]) / k - sum(h[:k]) / k) if len(h) >= 2 else float("nan")
            print("  mode=%-4s arm=%-8s 顶点数=%-3d 下沉=%+7.1f px  μ生效=%s e生效=%s 有效=%s"
                  % (r["mode"], r["arm"], len(h), sink, r["st"]["wEffMuBall"],
                     r["st"]["effRestBall"], r["ok"]))
        print("\nPAGEERRORS:", s.pageerrors[:5])


if __name__ == "__main__":
    main()
