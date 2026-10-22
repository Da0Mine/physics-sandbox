# -*- coding: utf-8 -*-
"""诊断：④ 的最小夹具 —— 「方块 + 轻质杆」复摆 vs「方块 + 轻绳」单摆，量**振幅包络**。

用户第八批原话：
> 「这个杆的拖动有问题吧，怎么连接这个画笔的图形后，**越摆越快了，能量不但不减少，还增加了**？
>   而且有时的运动摆动也相当离谱，比如**哪边原来位于低点，但却突然无故翘起来了**」

为什么不用录屏那个画笔图形做定量：它的 78 点轮廓在录屏里被**抽稀成 21 点**，
质量/惯量都对不上；而且「速度」字段里混着约束瞬移的尖峰 ⇒ 能量账算不准。
⇒ 本探针换成**单体方块**（质量/惯量都是解析值），只做定量的"振幅有没有长大"。

四档（同一构型、同一初始摆角 70°、无阻尼）：
  R  绳单摆        —— 对照组：绳是同一套约束语义，但它**不是**杆，用来分辨"是不是杆特有"
  T1 杆复摆(默认 tq=1)
  T0 杆复摆(tq=0)
  T2 杆复摆(tq=2)
量什么（逐帧 rAF，一次 evaluate 取全）：
  · 摆角 φ = 锚点→质心 的方向 与 竖直向下 的夹角（度）
  · 每 1 秒窗口的 **|φ| 峰**（振幅包络）——**"越摆越快" = 它单调上涨**
  · 每 1 秒窗口末的 **E = ½m|v|² + ½Iω² − m·g·y**（等效高度 px，参考无关）
  · 单帧 Δφ 峰（抓"突然翘起"）

末行：`R143N_PEND_MEASURED: True`
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1400, 900

SETUP = r"""(cfg)=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=1;PHYS_MODE='uni';
  if(cfg.tq!=null&&typeof ROD_HINGE_TORQUE!=='undefined')ROD_HINGE_TORQUE=cfg.tq;

  var PX=cfg.px||600, PY=cfg.py||180;          /* 枢轴 */
  var H=60, DROP=cfg.rodlen||200;              /* 方块半高 60、连杆长 200 */
  /* 静止枢轴（一块小方块，fixed） */
  var anc=mkBoundary([[PX-16,PY-16],[PX+16,PY-16],[PX+16,PY+16],[PX-16,PY+16]],
                     {shape:'poly',closed:true});
  if(!anc)return {err:'anchor null'};
  anc.fixed=true;Matter.Body.setStatic(anc.mb,true);
  /* 载荷方块：从枢轴沿 φ0 方向摆开 */
  var a0=(cfg.phi0||70)*Math.PI/180.0;
  var bx=PX+DROP*Math.sin(a0), by=PY+DROP*Math.cos(a0);
  var box=mkBoundary([[bx-H,by-H],[bx+H,by-H],[bx+H,by+H],[bx-H,by+H]],
                     {shape:'poly',closed:true});
  if(!box)return {err:'box null'};

  var L=null;
  if(cfg.kind==='rope'){
    L=makeRope(PX,PY,bx,by);
    if(!L)return {err:'rope null'};
    L.len=DROP;
    L.anc[0]={B:anc};springAnchorOffset(L,0);
    L.anc[1]={B:box};springAnchorOffset(L,1);
    refreshSpringGeom(L);
    initRopeNodes(L);
  }else{
    L=makeRod((PX+bx)/2,(PY+by)/2,0,0);
    if(!L)return {err:'rod null'};
    L.len=DROP;
    L.x=(PX+bx)/2;L.y=(PY+by)/2;L.th=Math.atan2(by-PY,bx-PX);
    L.anc[0]={B:box};springAnchorOffset(L,0);   /* 载荷端 */
    L.anc[1]={B:anc};springAnchorOffset(L,1);   /* 枢轴端 */
    rodResyncRodPose(L);
  }
  Matter.Body.setVelocity(box.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(box.mb,0);
  if(L.mb){Matter.Body.setVelocity(L.mb,{x:0,y:0});Matter.Body.setAngularVelocity(L.mb,0);}

  window.__BOX=box;window.__L=L;window.__PIV=[PX,PY];
  window.__EN=[];window.__EON=false;
  function tick(){
    if(window.__EON){
      var B=window.__BOX,mb=B.mb;
      var vx=mb.velocity.x,vy=mb.velocity.y,om=mb.angularVelocity||0;
      var m=mb.mass,I=mb.inertia;
      var ek=0.5*m*(vx*vx+vy*vy)+0.5*I*om*om;
      var ep=-m*(GRAV||0)*mb.position.y;
      var dx=mb.position.x-window.__PIV[0],dy=mb.position.y-window.__PIV[1];
      /* φ = 与"竖直向下"的夹角（度）；0 = 正下方 */
      var phi=Math.atan2(dx,dy)*180/Math.PI;
      var rr=Math.hypot(dx,dy);
      window.__EN.push([+(performance.now()).toFixed(1),phi,ek,ep,ek+ep,om,rr]);
    }
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
  return {ok:true,d0:Math.hypot(bx-PX,by-PY),mass:box.mb.mass,inertia:box.mb.inertia,
          kind:cfg.kind||'rod',tq:(typeof ROD_HINGE_TORQUE!=='undefined')?ROD_HINGE_TORQUE:null,
          boxP:[+box.x.toFixed(1),+box.y.toFixed(1)]};
}"""


def sample(s, pg, ms):
    pg.evaluate("()=>{window.__EN=[];window.__EON=true;}")
    pg.wait_for_timeout(ms)
    en = pg.evaluate("()=>{window.__EON=false;return window.__EN;}")
    return en if (en and len(en) >= 100) else None


def report(tag, st, en, phase):
    n = len(en)
    segs = []
    for k in range(8):
        seg = en[k * n // 8:(k + 1) * n // 8]
        if seg:
            segs.append(max(abs(r[1]) for r in seg))
    ref = en[0][4]
    scale = st["mass"] * 2600.0
    dE = [(r[4] - ref) / scale for r in en]
    dphi = [abs(en[i + 1][1] - en[i][1]) for i in range(n - 1)]
    print("  %s kind=%s m=%.2f I=%.0f ｜ %s ｜ 帧=%d"
          % (tag, st["kind"], st["mass"], st["inertia"], phase, n))
    print("        ★|φ| 八段峰（振幅包络，度）：%s" % " ".join("%.1f" % v for v in segs))
    print("         臂长 r：首 %.1f 末 %.1f（应恒 200）｜ 单帧 Δφ 峰 %.2f°"
          % (en[0][6], en[-1][6], max(dphi)))
    print("         能量漂移（等效高度 px）：末 %+.2f ｜ max %+.2f ｜ min %+.2f"
          % (dE[-1], max(dE), min(dE)))
    return segs


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        base = dict(px=600, py=180, rodlen=200, phi0=70)
        arms = [("R  绳单摆       ", dict(base, kind="rope", tq=None)),
                ("T1 杆复摆(tq=1) ", dict(base, kind="rod", tq=None)),
                ("T0 杆复摆(tq=0) ", dict(base, kind="rod", tq=0)),
                ("T2 杆复摆(tq=2) ", dict(base, kind="rod", tq=2))]
        print("=" * 108)
        print("最小夹具：方块（120×120）+ 连杆长 200 ／ 枢轴固定 ／ 初始摆角 70° ／ 无阻尼")
        print("=" * 108)
        res = {}
        for tag, cfg in arms:
            pg.goto(s.url); pg.wait_for_timeout(750)
            st = pg.evaluate(SETUP, cfg)
            if st.get("err"):
                print("  %s 夹具失败：%s" % (tag, st["err"])); continue
            pg.wait_for_timeout(250)
            en = sample(s, pg, 8000)
            if en is None:
                print("  %s 采样太少" % tag); continue
            res[tag] = report(tag, st, en, "静止释放")
        print("")
        print("  ── 拖动档：真鼠标抓住方块甩 2s 再松手（用户的『杆的拖动』）──")
        res2 = {}
        for tag, cfg in (("D1 杆+拖动 ", dict(base, kind="rod", tq=None)),
                         ("D0 绳+拖动 ", dict(base, kind="rope", tq=None))):
            pg.goto(s.url); pg.wait_for_timeout(750)
            st = pg.evaluate(SETUP, cfg)
            if st.get("err"):
                print("  %s 夹具失败：%s" % (tag, st["err"])); continue
            pg.wait_for_timeout(250)
            pg.evaluate("()=>{window.__EN=[];window.__EON=true;}")
            gp = pg.evaluate("()=>[window.__BOX.x,window.__BOX.y]")
            pg.mouse.move(gp[0], gp[1]); pg.wait_for_timeout(80)
            pg.mouse.down(); pg.wait_for_timeout(60)
            for i in range(1, 91):
                ang = 1.2 + (i / 90.0) * 5.0
                pg.mouse.move(600 + 190 * math.sin(ang), 180 + 190 * math.cos(ang))
                pg.wait_for_timeout(20)
            pg.wait_for_timeout(120); pg.mouse.up()
            pg.wait_for_timeout(4000)
            en = pg.evaluate("()=>{window.__EON=false;return window.__EN;}")
            if en is None or len(en) < 100:
                print("  %s 采样太少" % tag); continue
            res2[tag] = report(tag, st, en, "拖动+松手")
        print("")
        print("  判别：**振幅包络应单调不增**；若某档明显上涨 ⇒ 该档在注能。")
        for tag, v in list(res.items()) + list(res2.items()):
            print("     %-14s 首段 %.1f° → 末段 %.1f°   Δ=%+.1f°" % (tag, v[0], v[-1], v[-1] - v[0]))
        print("页内异常：", s.pageerrors[:3])
        print("R143N_PEND_MEASURED: True")


if __name__ == "__main__":
    main()
