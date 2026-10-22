# -*- coding: utf-8 -*-
"""R83-A 诊断：高中模式下「弹簧只能竖直/水平」这条契约，在**连接物体之后**还成立吗？——只打印，不改产品。

用户原话：
  ①「不是说了高中模式下弹簧只能有竖直和水平两个方向吗，怎么弹簧连接物体后，还是可以往其他方向转」
  ②「弹簧在空中固定一个球，让球摆动时也会左右转动」

代码里已知的三处「高中=只有两方向」的作用点：
  · `makeSpring`  1079-1083：**画出来的那一刻**把方向吸附到最近的轴（|dx|≥|dy| 取水平，否则竖直）；
  · `springRotate` 1388：旋转手柄**无条件**吸到 90° 整数倍；
  · `dirLock`（R64 导轨模型）：只有**右键菜单**能设，高模式**不会自动设**。
而 `B.th` 是 `refreshSpringGeom` 从 e0/e1 **派生**的只读量，e0/e1 又由 `springSyncEnds` 按锚点写
⇒ **锚点一动，方向就跟着变**，上面三处都管不到这条通道。本脚本就是要把这条通道量出来。

两个 arm：
  A `hang`  —— 空中一个静止锚块，下面用弹簧吊一个球；把球横向拉开 60px 后放手，看弹簧是否倾斜。
  B `two`   —— 弹簧两端各连一个动态球；把其中一个横向拉开 80px 后放手。
每个子步记录：B.th（方向角）、球心横向偏移、球角速度 ω、球累积转角、B.dirLock 是否存在。
判据（页内先算好）：|sin(th)| 与 |cos(th)| 里**较小的那个** = 偏离轴的度量；竖直/水平时它应为 0。
"""
import sys

from _harness import Suite

FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(window.__colOrig)Matter.Collision.collides=window.__colOrig;
  PHYS_MODE='high';
  if(typeof refreshAllPairs==='function')refreshAllPairs();

  var cx=cfg.cx, ay=cfg.ay, by=cfg.by, rb=cfg.rb;
  function ballAt(x,y){
    var bp=[],k,a;
    for(k=0;k<40;k++){a=k/40*6.2832;bp.push([x+Math.cos(a)*rb,y+Math.sin(a)*rb]);}
    return mkBoundary(bp,{shape:'circle',rad:rb,closed:true});
  }
  var out={ax:cx,ay:ay};

  if(cfg.mode==='hang'){
    // 空中静止锚块（小块，只为当锚点用）
    var ha=10;
    var anc=mkBoundary([[cx-ha,ay-ha],[cx+ha,ay-ha],[cx+ha,ay+ha],[cx-ha,ay+ha]],
                       {shape:'poly',closed:true});
    if(!anc)return {err:'no-anchor'};
    anc.fixed=true;Matter.Body.setStatic(anc.mb,true);
    var ball=ballAt(cx,by);
    if(!ball)return {err:'no-ball'};
    var S=makeSpring(cx,ay,cx,by);
    S.anc[0]={B:anc};  springAnchorOffset(S,0);
    S.anc[1]={B:ball}; springAnchorOffset(S,1);
    refreshAllPairs();
    out.th0=S.th; out.len0=S.len; out.cur0=S.cur;
    out.dirLock0=!!S.dirLock;
    // 横向拉开 cfg.pull 像素再放手（速度清零 ⇒ 纯自由摆）
    Matter.Body.setPosition(ball.mb,{x:cx+cfg.pull,y:by},false);
    Matter.Body.setVelocity(ball.mb,{x:0,y:0});
    Matter.Body.setAngularVelocity(ball.mb,0);
    Matter.Sleeping.set(ball.mb,false);
    window.__g={S:S,ball:ball,anc:anc,cx:cx,ay:ay,by:by,rb:rb};
  }else{
    var b1=ballAt(cx,ay+60), b2=ballAt(cx,by);
    if(!b1||!b2)return {err:'no-balls'};
    var S2=makeSpring(cx,ay+60,cx,by);
    S2.anc[0]={B:b1}; springAnchorOffset(S2,0);
    S2.anc[1]={B:b2}; springAnchorOffset(S2,1);
    refreshAllPairs();
    out.th0=S2.th; out.len0=S2.len; out.cur0=S2.cur;
    out.dirLock0=!!S2.dirLock;
    Matter.Body.setPosition(b2.mb,{x:cx+cfg.pull,y:by},false);
    Matter.Body.setVelocity(b2.mb,{x:0,y:0});
    Matter.Body.setAngularVelocity(b2.mb,0);
    Matter.Sleeping.set(b2.mb,false);
    window.__g={S:S2,ball:b1,ball2:b2,cx:cx,ay:ay,by:by,rb:rb};
  }

  // ---- 逐帧 rAF 采样（60Hz）：th 的偏离量 / 球的横移与自转 ----
  window.__rec={on:true,n:0,rows:[],
                thMax:0,thMin:1e9,devMax:0,omgMax:0,rotAcc:0,rotMin:1e9,rotMax:-1e9,
                latMax:0,dirLockSeen:false};
  (function loop(){
    var R=window.__rec;if(!R||!R.on)return;
    var g=window.__g,S=g.S;
    var th=S.th;
    // 偏离轴的度量：竖直(±90°)时 |cos|=0；水平(0/180°)时 |sin|=0
    var dev=Math.min(Math.abs(Math.sin(th)),Math.abs(Math.cos(th)));
    if(dev>R.devMax)R.devMax=dev;
    if(th>R.thMax)R.thMax=th;
    if(th<R.thMin)R.thMin=th;
    var lat=Math.abs(g.ball.mb.position.x-g.cx);
    if(lat>R.latMax)R.latMax=lat;
    var om=g.ball.mb.angularVelocity;
    if(Math.abs(om)>R.omgMax)R.omgMax=Math.abs(om);
    var ang=g.ball.mb.angle;
    if(ang>R.rotMax)R.rotMax=ang;if(ang<R.rotMin)R.rotMin=ang;
    if(S.dirLock)R.dirLockSeen=true;
    if(R.rows.length<400)R.rows.push([Math.round(th*18000/Math.PI)/100,
                                      Math.round(lat*10)/10,
                                      Math.round(dev*10000)/10000,
                                      Math.round(om*100)/100]);
    R.n++;requestAnimationFrame(loop);
  })();
  return out;
}"""

READ = r"""()=>{window.__rec.on=false;
  var g=window.__g,S=g.S,R=window.__rec;
  return {n:R.n,thMax:R.thMax,thMin:R.thMin,devMax:R.devMax,omgMax:R.omgMax,
          rotRange:[R.rotMin,R.rotMax],latMax:R.latMax,dirLockSeen:R.dirLockSeen,
          rows:R.rows,
          thEnd:S.th,cur:S.cur,len:S.len,dirLock:!!S.dirLock,PHYS_MODE:PHYS_MODE};}"""


def deg(r):
    return r * 180.0 / 3.14159265358979


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html) as s:
        pg = s.page
        for tag, mode, pull in (("A hang 空中吊球", "hang", 60.0), ("B two 两球相连", "two", 80.0)):
            pg.goto(s.url); pg.wait_for_timeout(700)
            st = pg.evaluate(FIX, {"cx": 700, "ay": 200.0, "by": 400.0, "rb": 22.0,
                                   "mode": mode.split()[0], "pull": pull})
            print("\n" + "=" * 96)
            print("arm %s（high 模式，横向拉开 %.0fpx 后放手）" % (tag, pull))
            print("=" * 96)
            if "err" in st:
                print("  建夹具失败:", st)
                continue
            print("  建好时: th0=%.2f° len0=%.1f cur0=%.1f dirLock=%s"
                  % (deg(st["th0"]), st["len0"], st["cur0"], st["dirLock0"]))
            pg.wait_for_timeout(3000)
            r = pg.evaluate(READ)
            print("  采样 %d 帧，PHYS_MODE=%s，采样期内 dirLock=%s"
                  % (r["n"], r["PHYS_MODE"], r["dirLockSeen"]))
            print("  弹簧方向角 th 范围 %.2f° ~ %.2f°（竖直应为 ±90.00°，水平应为 0/180°）"
                  % (deg(r["thMin"]), deg(r["thMax"])))
            print("  偏离轴的度量 max{min(|sin th|,|cos th|)} = %.4f（=0 才是严格竖直/水平；"
                  "≈0.5 表示斜了 45°）" % r["devMax"])
            print("  球心横向偏移 max = %.2f px（竖直弹簧下球被拉开多远）" % r["latMax"])
            print("  球角速度 |ω| max = %.3f rad/帧，累积转角范围 %.3f ~ %.3f rad（%.1f° 幅度）"
                  % (r["omgMax"], r["rotRange"][0], r["rotRange"][1],
                     deg(r["rotRange"][1] - r["rotRange"][0])))
            rows = r["rows"]
            if rows:
                print("  前 12 帧（th°/横移px/偏离/ω）:", rows[:12])
                print("  第 60~72 帧:", rows[60:72] if len(rows) > 60 else "(不足)")
                print("  末 6 帧:", rows[-6:])
            print("  末态: th=%.2f° cur=%.1f len=%.1f dirLock=%s"
                  % (deg(r["thEnd"]), r["cur"], r["len"], r["dirLock"]))
        print("\nPAGEERRORS:", s.pageerrors[:3])


if __name__ == "__main__":
    main()
