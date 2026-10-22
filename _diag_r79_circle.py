# -*- coding: utf-8 -*-
"""R79 / Task #135 先量诊断：圆在凹槽里「越滑越低」的**残留**到底还剩什么。

只打印数据，不改产品。复用 R76-D 的夹具（_diag_r75_live.py 的 JS_SETUP，页面真实循环、
Python 只读采样），额外做三件 R76 没做的事：

  ① 逐帧读出球-槽那一对的**接触几何**：Matter 报出的接触法线 n、接触点（在槽上）cv，
     以及 r = cv − 球心。真圆的理想关系是 `r == −R·n`（接触点落在球心沿 −n 方向 R 处），
     于是「法线偏离径向」的角度 = acos(r̂·n) 相对 π 的偏差，**力臂** = |r × n|。
     —— 48 边形是内接多边形，任一接触法线都是**面法线**，与真实径向最多差 π/48 = 3.75°，
        力臂最多 R·sin(3.75°) ≈ 1.46px。这就是「虚假角冲量」的定量来源。
  ② 把 |Δω| 按「这一帧有没有接触」拆开累计 —— 若虚假自旋假定成立，增量应几乎全部落在
     有接触的帧里（R76 在 24 边上量到 Σ|Δω|=0.2413 全在有接触的子步）。
  ③ 同时给出槽的**弧面离散**（29 段弦）留下的几何量：球心到理想圆弧的距离 vs 到实际
     多边形面的距离之差 —— 用来判断残留里有多少是「球的多边形化」、有多少是「槽的多边形化」，
     因为 #135 只修前者。

运行：D:/python3.12.1/python.exe _diag_r79_circle.py [index.html]
"""
import os
import sys
from playwright.sync_api import sync_playwright

URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html").replace("\\", "/")
VW, VH = 1400, 900

LIVE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "_diag_r75_live.py"),
            encoding="utf-8").read()
LIVE_SETUP = LIVE.split('JS_SETUP = r"""', 1)[1].split('"""', 1)[0]

# 逐帧采样器：包住 stepMatter（frame() 里每帧调一次、且在 render 之前），
# 此刻 MW.engine.pairs 反映的就是本帧积分后的接触状态。
INSTALL = r"""()=>{
  window.__R=[];
  if(!window.__patchedSM){
    var _sm=window.stepMatter;
    window.stepMatter=function(dt){
      _sm(dt);
      var g=window.__g;
      // ⚠ clearAll() 会把 B.mb 置 null，而 __g 还指着旧对象 —— 不挡这一下，
      //   采样器会每帧抛异常把 frame() 从中间截断（只剩 stepMatter 跑、渲染/弹簧全没跑），
      //   而现象会伪装成「产品坏了」（初版就这样误判了一轮 16% 下沉）。
      if(!g||!g.ball||!g.host||!g.ball.mb||!g.host.mb)return;
      var ball=g.ball.mb,host=g.host.mb;
      var rec={y:ball.position.y,x:ball.position.x,
               w:ball.angularVelocity,vx:ball.velocity.x,vy:ball.velocity.y,
               has:0,nx:0,ny:0,dep:0,rr:0,ang:0,lev:0,dev:0,isB:0};
      var list=MW.engine.pairs.list,i;
      for(i=0;i<list.length;i++){
        var p=list[i];if(!p.isActive)continue;
        // ⚠ Matter 的 pair 挂在**部件**上：复合体（凹槽是逐段矩形拼的）的每个 part 各成一对。
        //   拿 p.bodyA/p.bodyB 直接和球/槽比是比不中的（第一次写就踩了这个，733 帧全 0 接触）。
        //   必须走 parent 反查。
        var ca=p.bodyA,cb=p.bodyB;
        var pa=(ca&&ca.parent)||ca, pb=(cb&&cb.parent)||cb;
        if((pa!==ball&&pb!==ball)||(pa!==host&&pb!==host))continue;
        if((ca!==ball&&cb!==ball))continue;
        var col=p.collision;
        if(!col||!col.normal)continue;
        // 统一法线指向「host -> ball」
        var sgn=((cb===ball)||(pb===ball))?1:-1;
        var nx=col.normal.x*sgn,ny=col.normal.y*sgn;
        var cv=p.contacts&&p.contacts[0]?p.contacts[0].vertex:null;
        rec.has=1;rec.nx=nx;rec.ny=ny;rec.dep=col.depth;
        if(cv){
          var rx=cv.x-ball.position.x,ry=cv.y-ball.position.y;
          var rr=Math.hypot(rx,ry)||1e-9;
          var cosang=(rx*nx+ry*ny)/rr;
          // Matter 的 normal 由 B 指向 A（源码 `若为正则取反` ⇒ normal·(B−A) ≤ 0）。
          // 球是 B 时 r̂ 与 n 同向（cos=+1），球是 A 时反向（cos=−1）—— 理想都对应 dev=0。
          var isB=((cb===ball)||(pb===ball))?1:0;
          rec.isB=isB;
          rec.rr=rr;
          rec.ang=Math.acos(Math.max(-1,Math.min(1,isB?cosang:-cosang)));
          rec.dev=rec.ang*180/Math.PI;
          rec.lev=Math.abs(rx*ny-ry*nx);               // |r × n|（力臂）
        }
        break;
      }
      window.__R.push(rec);
      // ---- 与「pair 存不存在」无关的**几何间隙**：球心到宿主各 part 边界的最短距离 − R。
      //      gap<0 而 has=0 ⇒ 漏接触（真 bug）；gap>0 ⇒ 球真腾空。只有它能区分这两件事。
      var best=1e9, hp=host.parts||[host], h0=(hp.length>1)?1:0;
      for(var hk=h0;hk<hp.length;hk++){
        var pv=hp[hk].vertices;if(!pv)continue;
        for(var vk=0;vk<pv.length;vk++){
          var a2=pv[vk], b2=pv[(vk+1)%pv.length];
          var ex2=b2.x-a2.x,ey2=b2.y-a2.y,L22=ex2*ex2+ey2*ey2;
          var t2=L22>0?((ball.position.x-a2.x)*ex2+(ball.position.y-a2.y)*ey2)/L22:0;
          t2=t2<0?0:(t2>1?1:t2);
          var qx2=a2.x+ex2*t2,qy2=a2.y+ey2*t2;
          var dd=Math.hypot(ball.position.x-qx2,ball.position.y-qy2);
          if(dd<best)best=dd;
        }
      }
      var R2=(ball._circleR>0)?ball._circleR:22.325;
      rec.gap=best-R2;
      rec.miss=(rec.gap<-0.05&&!rec.has)?1:0;
    };
    window.__patchedSM=true;
  }
  return true;
}"""

# 静态几何：48 边形的面法线相对径向的**理论上限**，以及槽弧 29 段弦的弦高。
GEOM = r"""()=>{
  var g=window.__g,ball=g.ball.mb,host=g.host.mb;
  var N=(typeof CIRCLE_SIDES!=='undefined')?CIRCLE_SIDES:0;
  var R=ball.circleRadius||0;
  // 内接多边形：面法线与顶点径向的夹角上限 = π/N
  var worst=N>0?Math.PI/N:0;
  // 用球的真实顶点实测一次：每个面中点方向的"到多边形边界距离" vs R
  var vs=ball.vertices,mx=1e9,mn=-1e9;
  for(var i=0;i<vs.length;i++){
    var a=vs[i],b=vs[(i+1)%vs.length];
    var mxx=(a.x+b.x)/2-ball.position.x,myy=(a.y+b.y)/2-ball.position.y;
    var d=Math.hypot(mxx,myy);                    // 面中点到球心 = 内接多边形的边心距
    if(d<mx)mx=d;if(d>mn)mn=d;
  }
  return {N:N,R:R,worstAngleDeg:worst*180/Math.PI,
          apothemMin:mx,apothemMax:mn,
          sag: R-mx,                                  // 面中点相对真圆的最大欠覆盖（= 弦高）
          rVert:mn};
}"""

with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": VW, "height": VH})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_timeout(900)
    pg.evaluate("""()=>{window.__ERRS=[];
      window.addEventListener('error',function(e){
        if(window.__ERRS.length<5)window.__ERRS.push((e.error&&e.error.stack)||e.message);
      });}""")

    def run(tag, analytic):
        """一次 12s 测量。**同一次浏览器会话内切 CIRCLE_ANALYTIC** 做 A/B ——
        跨运行比对在这个项目里已经被证明不可靠（R78：同一夹具同一版本三次给 195/205/165）。"""
        pg.evaluate("(v)=>{CIRCLE_ANALYTIC=v;clearAll();}", analytic)
        pg.wait_for_timeout(250)
        pg.evaluate("(a)=>{window.__LX=a[0];window.__LY=a[1];}", [440.0, 320.0])
        st = pg.evaluate(LIVE_SETUP)
        if "err" in st:
            print("[%s] 夹具失败 %s" % (tag, st)); return None
        pg.evaluate(INSTALL)
        pg.wait_for_timeout(12200)
        rec = pg.evaluate("()=>{var r=window.__R;window.__R=[];return r;}")
        return st, rec

    def report(tag, st, rec):
        if not rec:
            print("[%s] 无采样" % tag); return
        n = len(rec)
        Y = [r["y"] for r in rec]
        I = st["inertia"]
        Er = [0.5 * I * r["w"] ** 2 for r in rec]
        wy = [sum(Y[i * 120:(i + 1) * 120]) / 120 for i in range(n // 120)]
        sink = (wy[-1] - wy[0]) / wy[0]
        hs = [r for r in rec if r["has"] and r["rr"] > 0]
        lev = [r["lev"] for r in hs] or [0]
        dev = [r["dev"] for r in hs] or [0]
        dw_c = dw_n = 0.0
        for a, b in zip(rec, rec[1:]):
            d = abs(b["w"] - a["w"])
            if a["has"] or b["has"]:
                dw_c += d
            else:
                dw_n += d
        print("[%-18s] 帧=%d 球心y窗=%s 下沉=%+.2f%%" % (tag, n, [round(v) for v in wy], 100 * sink))
        print("%22s 转动能峰值=%.3f  |ω|峰值=%.4f  有接触帧=%d" % ("", max(Er), max(abs(r["w"]) for r in rec), len(hs)))
        print("%22s 力臂|r×n| 均值=%.4f 最大=%.4f   法线偏离径向 均值=%.3f° 最大=%.3f°"
              % ("", sum(lev) / len(lev), max(lev), sum(dev) / len(dev), max(dev)))
        print("%22s Σ|Δω| 有接触=%.4f 无接触=%.4f" % ("", dw_c, dw_n))
        # 轨迹摊开（每秒一个点）—— 只有指标看不出「球是不是被弹飞了」，必须看路径本身
        k = 60
        print("%22s y 轨迹(1s): %s" % ("", [round(Y[i * k]) for i in range(n // k)]))
        print("%22s x 轨迹(1s): %s" % ("", [round(rec[i * k]["x"]) for i in range(n // k)]))
        print("%22s |v| 轨迹(1s): %s"
              % ("", [round((rec[i * k]["vx"] ** 2 + rec[i * k]["vy"] ** 2) ** .5, 1) for i in range(n // k)]))
        print("%22s y∈[%d,%d]  接触帧占比=%.1f%%"
              % ("", min(Y), max(Y), 100.0 * len(hs) / n))
        gp = [r.get("gap", 0) for r in rec]
        miss = sum(r.get("miss", 0) for r in rec)
        print("%22s 几何间隙 gap=球心到宿主边界−R: min=%.3f 均值=%.3f  |  漏接触帧(gap<0 且无 pair)=%d"
              % ("", min(gp), sum(gp) / len(gp), miss))
        return sink, max(lev)

    rows = []
    print("=== 同会话 A/B（解析通道 ON vs OFF，各 12s）===")
    for tag, ana in (("ON  解析真圆", True), ("OFF 48 边SAT", False),
                     ("OFF 48 边SAT", False), ("ON  解析真圆", True)):
        r = run(tag, ana)
        if r:
            rows.append((tag, ana) + tuple(report(tag, *r)))
    print("=== 汇总（下沉% / 力臂max）===")
    for tag, ana, sink, lev in rows:
        print("  %-18s 下沉=%+.2f%%  力臂max=%.4f" % (tag, 100 * sink, lev))

    print("PAGEERRORS:", len(errs), errs[:2])
    for e in pg.evaluate("()=>window.__ERRS"):
        print("----STACK----")
        print(e)
    br.close()
