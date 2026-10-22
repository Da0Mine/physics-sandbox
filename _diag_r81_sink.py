# -*- coding: utf-8 -*-
"""R81 诊断（**只打印数据，不改产品**）：用户两条反馈的现状测量。

用户原话（2026-09-17）：
 ①「这个球在凹槽和圆弧里来回滑动，开启高中模式下还是越来越低啊」
 ②「还有其他物体怎么拖不到圆内物体不能自主进入球内，但是鼠标拖动物体的话可以无视阻碍啊，
    那些圆都是空心的不是？」

夹具版本说明（**必读，否则会重犯**）：
  初版把球放在「y 最大的那一点」，结果拿到的是 tub 矩形**底边两角** (1020,620)，
  球被放到右壁**外侧**、直接掉到地面 y=698（= groundY 720 − 22.325），
  2s 窗最高点从第二窗起恒为 698 ⇒ **根本没在振荡**，整轮等于没测。
  正解：用 `shapeOutline(...)` 返回的 **arcs 元数据**取弧上的真实点，圆心取 `arcs[].cx/cy`，
  球放在该点**朝圆心一侧** `rad` 处（凹侧 = 槽内）。并加夹具自证：落地后 y 必须显著小于地面线。

用法：  D:/python3.12.1/python.exe _diag_r81_sink.py [index.html]
"""
import sys

from _harness import Suite

# ------------------------------------------------------------------ A 夹具
A_SETUP = r"""(cfg)=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  var w=cfg.w,h=cfg.h,cx=cfg.cx,cy=cfg.cy;
  var x0=cx-w/2,y0=cy-h/2,x1=cx+w/2,y1=cy+h/2;
  var o=null,shape=cfg.shape;
  if(shape==='tub')o=shapeOutline('tub',x0,y0,x1,y1);
  else if(shape==='trough')o=shapeOutline('trough',x0,y0,x1,y1);
  else if(shape==='arc')o=shapeOutline('arc',cx,cy,w,w);
  if(!o)return {err:'no-outline'};
  var host=mkBoundary(o.pts,{shape:shape,closed:true,arcs:o.arcs});
  if(!host)return {err:'no-host'};
  host.fixed=true;
  if(host.mb)Matter.Body.setStatic(host.mb,true);

  // ---- 在**弧**上取一点：用 o.arcs（世界坐标圆心 + 点在 o.pts 里的下标区间）
  var ar=(o.arcs&&o.arcs.length)?o.arcs[0]:null;
  for(var z=1;o.arcs&&z<o.arcs.length;z++)if(o.arcs[z].r>ar.r)ar=o.arcs[z];
  var P=null,C=null,onArc=false;
  if(ar&&ar.i1>ar.i0){
    // 在弧的采样点里挑 x 最接近「圆心左移 offX」的那一个（offX=0 时就是弧底）
    var want=ar.cx-cfg.offX,bd=1e9;
    for(var k=ar.i0;k<=ar.i1;k++){
      var d=Math.abs(o.pts[k][0]-want);
      if(d<bd){bd=d;P=o.pts[k];}
    }
    C={x:ar.cx,y:ar.cy};onArc=true;
  }else{
    // 无弧元数据（如单段圆弧无 arcs）：取 y 最大的点，直接在其正上方放球
    var fy=-1e9;
    for(var k2=0;k2<o.pts.length;k2++)if(o.pts[k2][1]>fy){fy=o.pts[k2][1];P=o.pts[k2];}
  }
  if(!P)return {err:'no-launch'};
  var ux=0,uy=1;
  if(C){var dd=Math.hypot(P[0]-C.x,P[1]-C.y);if(dd>1e-6){ux=(P[0]-C.x)/dd;uy=(P[1]-C.y)/dd;}}
  var rad=cfg.rad;
  // 球心 = 弧点 − u·rad（u 由圆心指向弧点 ⇒ 减掉它就往圆心方向挪 = 挪进槽内）
  var bx=P[0]-ux*rad, by=P[1]-uy*rad-cfg.drop;
  var p=[],kk,aa;
  for(kk=0;kk<40;kk++){aa=kk/40*6.2832;p.push([bx+rad*Math.cos(aa),by+rad*Math.sin(aa)]);}
  var ball=mkBoundary(p,{shape:'circle',rad:rad,closed:true});
  if(!ball)return {err:'no-ball'};
  Matter.Body.setVelocity(ball.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(ball.mb,0);
  Matter.Sleeping.set(ball.mb,false);
  window.__g={ball:ball,host:host};
  return {mode:PHYS_MODE,shape:shape,onArc:onArc,
          arcC:C?[Math.round(C.x),Math.round(C.y)]:null,
          arcPt:[Math.round(P[0]),Math.round(P[1])],
          ball0:[Math.round(bx),Math.round(by)],rad:rad,drop:cfg.drop,
          hostMu:wEffMu(host),ballMu:wEffMu(ball),
          hostMbMu:host.mb?host.mb.friction:null,ballMbMu:ball.mb?ball.mb.friction:null,
          ballRest:ball.mb?ball.mb.restitution:null,
          hostRest:host.mb?host.mb.restitution:null,
          air:ball.mb?ball.mb.frictionAir:null,
          circleR:(ball.mb&&ball.mb._circleR)?ball.mb._circleR:null,
          verts:ball.mb?ball.mb.vertices.length:null,groundY:groundY};
}"""

A_SAMPLE = r"""()=>{var b=window.__g.ball.mb;
  return [b.position.x,b.position.y,b.velocity.x,b.velocity.y,b.angularVelocity];}"""

# 接触统计：包在 Matter.Collision.collides 上，只在球参与的接触里累计
A_ARM = r"""()=>{
  if(window.__arm&&window.__arm.on)return {on:true};
  window.__arm={on:true,n:0,maxLev:0,ana:0,sat:0};
  var orig=Matter.Collision.collides;
  window.__armOrig=orig;
  Matter.Collision.collides=function(a,b,pairs){
    var c=orig(a,b,pairs);
    try{
      var A=window.__g&&window.__g.ball&&window.__g.ball.mb;
      if(c&&c.collided&&A&&(c.bodyA===A||c.bodyB===A)){
        var st=window.__arm;st.n++;
        if(c._circleX)st.ana++;else st.sat++;
        var q=c.supports&&c.supports[0];
        if(q){
          var lev=Math.abs((q.x-A.position.x)*c.normal.y-(q.y-A.position.y)*c.normal.x);
          if(lev>st.maxLev)st.maxLev=lev;
        }
      }
    }catch(e){window.__arm.err=(window.__arm.err||0)+1;}
    return c;
  };
  return {on:true};
}"""

A_ARM_READ = r"""()=>{var s=window.__arm||{};
  if(window.__armOrig)Matter.Collision.collides=window.__armOrig;
  window.__arm=null;
  return s;}"""

# ------------------------------------------------------------------ B 实心/空心
B_SETUP = r"""()=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  var R=90,cx=700,cy=430,p=[],k,a;
  for(k=0;k<40;k++){a=k/40*6.2832;p.push([cx+R*Math.cos(a),cy+R*Math.sin(a)]);}
  var ring=mkBoundary(p,{shape:'circle',rad:R,closed:true});
  if(!ring)return {err:'no-ring'};
  ring.fixed=true;Matter.Body.setStatic(ring.mb,true);
  var s=28,q=[[cx-s/2,cy-s/2],[cx+s/2,cy-s/2],[cx+s/2,cy+s/2],[cx-s/2,cy+s/2]];
  var box=mkBoundary(q,{shape:'rect',closed:true});
  if(!box)return {err:'no-box'};
  Matter.Body.setVelocity(box.mb,{x:0,y:0});Matter.Body.setAngularVelocity(box.mb,0);
  window.__b={ring:ring,box:box,cx:cx,cy:cy,R:R,
              boxX0:box.mb.position.x,boxY0:box.mb.position.y};
  return {circleR:ring.mb._circleR,verts:ring.mb.vertices.length,
          circleRadius:(ring.mb.circleRadius!=null)?ring.mb.circleRadius:null,
          boxX0:box.mb.position.x,boxY0:box.mb.position.y,cx:cx,cy:cy,R:R};
}"""

B_SAMPLE = r"""()=>{var g=window.__b,mb=g.box.mb;
  var d=Math.hypot(mb.position.x-g.cx,mb.position.y-g.cy);
  return {x:mb.position.x,y:mb.position.y,d:d,inside:(d<g.R),
          dx:mb.position.x-g.boxX0,dy:mb.position.y-g.boxY0};}"""

# ------------------------------------------------------------------ C 拖拽
C_SETUP = r"""(cfg)=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  var R=cfg.R,cx=cfg.cx,cy=cfg.cy,p=[],k,a;
  for(k=0;k<40;k++){a=k/40*6.2832;p.push([cx+R*Math.cos(a),cy+R*Math.sin(a)]);}
  var ring=mkBoundary(p,{shape:'circle',rad:R,closed:true});
  if(!ring)return {err:'no-ring'};
  ring.fixed=true;Matter.Body.setStatic(ring.mb,true);
  var s=cfg.s;
  var q=[[cfg.bx-s/2,cfg.by-s/2],[cfg.bx+s/2,cfg.by-s/2],[cfg.bx+s/2,cfg.by+s/2],[cfg.bx-s/2,cfg.by+s/2]];
  var box=mkBoundary(q,{shape:'rect',closed:true});
  if(!box)return {err:'no-box'};
  window.__c={ring:ring,box:box,cx:cx,cy:cy,R:R,boxX0:box.mb.position.x,boxY0:box.mb.position.y};
  return {ok:true,cx:cx,cy:cy,R:R,bx0:box.mb.position.x,by0:box.mb.position.y,GRAV:GRAV};
}"""

C_SAMPLE = r"""()=>{var g=window.__c,mb=g.box.mb;
  var d=Math.hypot(mb.position.x-g.cx,mb.position.y-g.cy);
  return {x:mb.position.x,y:mb.position.y,d:d,
          dx:mb.position.x-g.boxX0,dy:mb.position.y-g.boxY0,
          grabKind:(typeof grab!=='undefined')?grab.kind:null};}"""


def sec(t):
    print("\n" + "=" * 78)
    print(t)
    print("=" * 78)


def apexes(Y, tol=1.5):
    """取 y 的局部极小（屏幕坐标 y 小 = 高 = 顶点）。返回 [序号, y] 列表。"""
    out = []
    for i in range(2, len(Y) - 2):
        if Y[i] <= Y[i - 1] and Y[i] <= Y[i + 1] and Y[i] < Y[i - 2] and Y[i] < Y[i + 2]:
            if out and abs(Y[i] - out[-1][1]) < tol:
                out[-1] = [i, min(out[-1][1], Y[i])]
            else:
                out.append([i, Y[i]])
    return out


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html) as s:
        pg = s.page

        # ------------------------------------------------------------ A
        for mode in ("uni", "high"):
            for shape in ("tub", "trough", "arc"):
                sec("A  来回滑动/越来越低？ mode=%-5s shape=%-7s（页面自跑 60fps，只读采样）"
                    % (mode, shape))
                pg.goto(s.url); pg.wait_for_timeout(700)
                pg.evaluate("(m)=>{PHYS_MODE=m;}", mode)
                # tub 用 640x380（弧 R=275），球放在弧底左偏 150px 处 → 有落差才会来回滑
                cfg = {"shape": shape, "w": 640, "h": 380, "cx": 700, "cy": 430,
                       "rad": 20, "drop": 40, "offX": 150}
                if shape == "arc":
                    cfg["offX"] = 30          # 四分之一弧较短，偏太多会跑到弧外
                st = pg.evaluate(A_SETUP, cfg)
                if "err" in st:
                    print("  [skip] %s" % st); continue
                pg.evaluate(A_ARM)
                print("  弧: 圆心=%s 取点=%s(在弧上=%s) | 球起点=%s r=%s 落差=%s | 地面线=%.0f"
                      % (st["arcC"], st["arcPt"], st["onArc"], st["ball0"], st["rad"],
                         st["drop"], st["groundY"]))
                print("  模式=%s hostμ=%s(体%s) ballμ=%s(体%s) rest host=%s ball=%s air=%s "
                      "_circleR=%s 顶点=%s"
                      % (st["mode"], st["hostMu"], st["hostMbMu"], st["ballMu"],
                         st["ballMbMu"], st["hostRest"], st["ballRest"], st["air"],
                         round(st["circleR"], 3), st["verts"]))
                Y, W = [], []
                for i in range(70):                  # 200ms × 70 ≈ 14s 物理时间
                    pg.wait_for_timeout(200)
                    x, y, vx, vy, w = pg.evaluate(A_SAMPLE)
                    Y.append(y); W.append(abs(w))
                arm = pg.evaluate(A_ARM_READ)
                win = [round(sum(Y[i * 10:(i + 1) * 10]) / 10) for i in range(7)]
                ap = apexes(Y)
                print("  2s窗 y 均值 = %s" % win)
                print("  顶点序列（y 越小越高）= %s" % [[i, round(v, 1)] for i, v in ap])
                if len(ap) >= 3:
                    h = [v for _, v in ap]
                    print("    相邻顶点差（正 = 变低）= %s"
                          % [round(h[i + 1] - h[i], 1) for i in range(len(h) - 1)])
                print("  |ω| 全局 max = %.4f   y 全局 max(最低点) = %.1f" % (max(W), max(Y)))
                print("  球参与的接触 %s 条（解析 %s / SAT %s）力臂 max=%s"
                      % (arm.get("n"), arm.get("ana"), arm.get("sat"),
                         None if arm.get("maxLev") is None else "%.3e" % arm["maxLev"]))
                stay = max(Y) < st["groundY"] - 40
                print("  夹具自证：球最低点 %.1f vs 地面 %.0f ⇒ %s"
                      % (max(Y), st["groundY"],
                         "停在槽内（有效）" if stay else "★掉到地面 ⇒ 本轮无效"))

        # ------------------------------------------------------------ B
        sec("B  圆的物理体是实心还是空心？把方块**直接放在圆心**")
        pg.goto(s.url); pg.wait_for_timeout(700)
        rb = pg.evaluate(B_SETUP)
        if "err" in rb:
            print("  [skip] %s" % rb)
        else:
            print("  圆：_circleR=%s  Matter 顶点数=%s  circleRadius=%s"
                  % (round(rb["circleR"], 3), rb["verts"], rb["circleRadius"]))
            print("  方块初位 (%.1f,%.1f) = 圆心 (%.1f,%.1f)，R=%.1f"
                  % (rb["boxX0"], rb["boxY0"], rb["cx"], rb["cy"], rb["R"]))
            for i in range(8):
                pg.wait_for_timeout(250)
                r = pg.evaluate(B_SAMPLE)
                print("   t=%.1fs 位置=(%.1f,%.1f) 到圆心=%.1f 位移=(%+.1f,%+.1f) %s"
                      % (0.25 * (i + 1), r["x"], r["y"], r["d"], r["dx"], r["dy"],
                         "在圆内" if r["inside"] else "被推出圆外"))

        # ------------------------------------------------------------ C
        sec("C  拖拽是否「无视阻碍」？真鼠标把方块从圆外拖到圆心")
        pg.goto(s.url); pg.wait_for_timeout(700)
        cfg = {"R": 110, "cx": 700, "cy": 430, "s": 30, "bx": 700, "by": 260}
        rc = pg.evaluate(C_SETUP, cfg)
        if "err" in rc:
            print("  [skip] %s" % rc)
        else:
            print("  圆：圆心(%.0f,%.0f) R=%.0f 固定；方块 %.0fpx 起始 (%.0f,%.0f)（圆**外**上方）"
                  % (cfg["cx"], cfg["cy"], cfg["R"], cfg["s"], rc["bx0"], rc["by0"]))
            pg.mouse.move(rc["bx0"], rc["by0"])
            pg.wait_for_timeout(120)
            pg.mouse.down()
            pg.wait_for_timeout(160)
            mid = pg.evaluate(C_SAMPLE)
            print("  按下后：grab=%s  方块=(%.1f,%.1f)" % (mid["grabKind"], mid["x"], mid["y"]))
            steps = 24
            for i in range(1, steps + 1):
                t = i / steps
                pg.mouse.move(rc["bx0"] + (cfg["cx"] - rc["bx0"]) * t,
                              rc["by0"] + (cfg["cy"] - rc["by0"]) * t)
                pg.wait_for_timeout(25)
            drag = pg.evaluate(C_SAMPLE)
            print("  拖到圆心时：方块=(%.1f,%.1f) 到圆心=%.1f ⇒ %s（grab=%s）"
                  % (drag["x"], drag["y"], drag["d"],
                     "已进入圆内" if drag["d"] < cfg["R"] else "仍在圆外", drag["grabKind"]))
            pg.mouse.up()
            pg.wait_for_timeout(1200)
            after = pg.evaluate(C_SAMPLE)
            print("  松手 1.2s 后：方块=(%.1f,%.1f) 到圆心=%.1f 位移=(%+.1f,%+.1f) ⇒ %s"
                  % (after["x"], after["y"], after["d"], after["dx"], after["dy"],
                     "留在圆内" if after["d"] < cfg["R"] else "在圆外"))

        print("\nPAGEERRORS:", s.pageerrors[:5])


if __name__ == "__main__":
    main()
