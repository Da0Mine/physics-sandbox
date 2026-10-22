# -*- coding: utf-8 -*-
"""_diag_z_spring0.py —— Z6/Z7 归因：把「弹性参数调成 0 还在弹」拆成可判定的几条通道。

假设（读码得到，尚未证实）：
  H1 `springKEff(ks)` 写的是 `ks>0?ks:SPR_KS_DEF` ⇒ **ks=0 被静默替换成默认 250**，
     所以「劲度系数 = 0」根本没生效（弹簧照旧出力）。
  H2 `SPR_STOP_E=1`（触底挡板=完全弹性）**与 ks / 物体 e 都无关** ⇒ 就算 ks=0，
     只要两端被压到 minLen 以内，挡板照样按 e=1 把球弹回去。
  H3 `springDamp` 也不看 ks ⇒ ks=0 时仍有阻尼力。

夹具（全部 GRAV=2600，球 r=40）：
  S1 天花板 + 弹簧 ks=0  吊球，自由端锚在球上 150px  → 期望：球**自由下落**（ks=0 无支撑）
  S2 同上 ks=250（对照）                             → 期望：球被**吊住**
  S3 弹簧 ks=0、两端**压到 minLen 以内**（板 0 距离） → 期望：不弹（没有弹簧就不该有挡板）
  S4 同上 ks=250                                      → 量触底挡板的实际回弹比
  S5 S3 的球显式 e=0 再跑一遍                        → 与 S3 对比，看「弹性 0」有没有被尊重
运行：python _diag_z_spring0.py
"""
import json

from _harness import Suite

SETUP = r"""(cfg)=>{
  clearAll(); ensureMatter(); TIME_SCALE=1; GRAV=2600;
  var cx=700, cy=300, r=40;
  /* 固定天花板 */
  var C=mkBoundary([[cx-90,80],[cx+90,80],[cx+90,100],[cx-90,100]],{closed:true,shape:'poly'});
  C.x=cx;C.y=90; if(C.mb){Matter.Body.setPosition(C.mb,{x:cx,y:90});Matter.Body.setAngle(C.mb,0);}
  C.fixed=true; if(C.mb)Matter.Body.setStatic(C.mb,true);
  C.wBounc=0; if(typeof applyWBounc==='function')applyWBounc(C);

  /* 球 */
  var by = cy + (cfg.ballDy||0);
  var Ball=mkBoundary([[cx,by-r],[cx+r,by],[cx,by+r],[cx-r,by]],
                      {closed:true,shape:'circle',rad:r});
  Ball.x=cx;Ball.y=by;Ball.th=0;
  if(Ball.mb){Matter.Body.setPosition(Ball.mb,{x:cx,y:by});Matter.Body.setAngle(Ball.mb,0);
              Matter.Body.setVelocity(Ball.mb,{x:0,y:0});Matter.Body.setAngularVelocity(Ball.mb,0);
              Matter.Sleeping.set(Ball.mb,false);}
  Ball.wBounc=(cfg.ballE==null?null:cfg.ballE);
  if(typeof applyWBounc==='function')applyWBounc(Ball);
  if(typeof applyEffRest==='function')applyEffRest(Ball);

  /* 弹簧：从天花板底到球顶 */
  var S=makeSpring(cx,100,cx,by-r);
  S.ks=cfg.ks;
  S.len=(cfg.len==null?150:cfg.len);
  S.damp=(cfg.damp==null?6.8:cfg.damp);
  if(cfg.forceAnc!==false){
    S.anc[0]={B:C};S.anc[1]={B:Ball};
    if(typeof springAnchorOffset==='function'){springAnchorOffset(S,0);springAnchorOffset(S,1);}
  }
  if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);
  window.__T={S:S,B:Ball,C:C,cx:cx,cy:cy,r:r};
  var keff=(typeof springKEff==='function')?springKEff(S.ks):null;
  return {ks:S.ks, keff:keff, minLen:Math.max(8,S.len*0.12), len:S.len,
          ballMBE:Ball.mb?Ball.mb.restitution:null, effE:(typeof effRest==='function')?effRest(Ball):null,
          d0:Math.hypot(S.e1.x-S.e0.x,S.e1.y-S.e0.y), anc:[!!S.anc[0],!!S.anc[1]]};
}"""

READ = r"""()=>{
  var T=window.__T,S=T.S,B=T.B;
  var d=Math.hypot(S.e1.x-S.e0.x,S.e1.y-S.e0.y);
  var minLen=Math.max(8,S.len*0.12);
  return {y:+B.mb.position.y.toFixed(2), vy:+(B.mb.velocity.y*60).toFixed(1),
          d:+d.toFixed(2), minLen:+minLen.toFixed(2), stop:(d<=minLen),
          cur:+(S.cur||0).toFixed(2), sleep:!!B.mb.isSleeping,
          vB:+Math.hypot(B.mb.velocity.x,B.mb.velocity.y).toFixed(4)};
}"""


def run(s, name, cfg, secs=1.2, expect=""):
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(450)
    r = pg.evaluate(SETUP, cfg)
    print("\n%s\n  setup=%s\n  期望：%s" % (name, json.dumps(r, ensure_ascii=False), expect))
    rows = []
    for k in range(int(secs * 50)):
        d = pg.evaluate(READ)
        rows.append(d)
        if k % 6 == 0:
            print("   t=%.2f y=%8.2f vy=%8.1f d=%7.2f minLen=%6.2f stop=%-5s sleep=%s"
                  % (k * 0.02, d["y"], d["vy"], d["d"], d["minLen"], d["stop"], d["sleep"]))
        pg.wait_for_timeout(20)
    ys = [d["y"] for d in rows]
    vys = [d["vy"] for d in rows]
    tail = rows[-25:]
    print("  ⇒ y %.2f..%.2f（幅 %.2f） vy %.1f..%.1f  末0.5s y幅 %.3f vy幅 %.3f  位移 %.2f"
          % (min(ys), max(ys), max(ys) - min(ys), min(vys), max(vys),
             max(d["y"] for d in tail) - min(d["y"] for d in tail),
             max(d["vy"] for d in tail) - min(d["vy"] for d in tail),
             rows[-1]["y"] - rows[0]["y"]))
    return rows


s = Suite(viewport=(1432, 751))
with s:
    run(s, "S1 弹簧 ks=0 吊球（期望自由下落）", dict(ks=0, len=150, ballDy=150),
        expect="球从 y=450 落到地面附近 ⇒ 位移 > 300")
    run(s, "S2 对照 ks=250 吊球（期望被吊住）", dict(ks=250, len=150, ballDy=150),
        expect="球停住、位移 < 40")
    run(s, "S3 ks=0，球贴着天花板（d 远小于 minLen）", dict(ks=0, len=150, ballDy=-100),
        expect="不动（ks=0 没有弹簧，就不该有触底挡板）")
    run(s, "S4 ks=250，球贴着天花板（触底挡板）", dict(ks=250, len=150, ballDy=-100),
        expect="测触底挡板回弹比（SPR_STOP_E 写死 1 ⇒ 期望接近完全弹性）")
    run(s, "S5 S3 + 球显式 e=0", dict(ks=0, len=150, ballDy=-100, ballE=0.0),
        expect="与 S3 相同（不该因为 e=0 就更静）")
    run(s, "S6 ks=250 + 球显式 e=0（触底）", dict(ks=250, len=150, ballDy=-100, ballE=0.0),
        expect="用户把弹性调成 0 ⇒ 触底不该再完全弹性")
    print("\nPAGEERRORS:", s.pageerrors[:4])
