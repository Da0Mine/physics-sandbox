# -*- coding: utf-8 -*-
"""_diag_z_rest2.py —— 形状弹性 0 的**覆盖通道**：μ=0 的极值语义把体级 e 抬到 1。

背景：`applyEffRest` 写的是 `wMuSmooth(B) ? 1 : wEffE(B)`，而 `wMuSmooth(B) = (B.wFrict===0)`
—— **只看摩擦，不看用户有没有设过弹性**。于是「摩擦 0 + 弹性 0」的球：
面板显示 0、`wEffE=0`，但 `mb.restitution` 是 **1** ⇒ 撞上用户画的杆永远完全弹性。
`envRestFix` 只把**引擎自带的地面/墙**从这条通道里摘出去了，**用户画的杆没摘**。

矩阵（全部走面板真实入口 `applyParam(B, PARAM_DEFS[key], v)`）：
  R1 μ=0.08 e=0   落板      → 期望 e_eff 0
  R2 μ=0    e=0   落板      → ★怀疑这里变成 1
  R3 μ=0    e=0   落弧（凹槽一段） → D1 的语义（这条必须保持 1，否则凹槽滚球会下沉）
运行：python _diag_z_rest2.py
"""
import json

from _harness import Suite

SETUP = r"""(cfg)=>{
  clearAll(); ensureMatter(); TIME_SCALE=1; GRAV=2600;
  var cx=700, cy=230, rad=40;
  var P;
  if(cfg.arc){
    /* 凹槽那段先跳过（产品里没有 mkArc 这个入口，弧由工具面板建）⇒ 退回平板 */
  }
  {
    P=mkBoundary([[cx-160,430],[cx+160,430],[cx+160,448],[cx-160,448]],
                 {closed:true,shape:'poly'});
    P.x=cx;P.y=439;
  }
  if(P.mb){Matter.Body.setStatic(P.mb,true);}
  P.fixed=true;
  var B=mkBoundary([[cx,cy-rad],[cx+rad,cy],[cx,cy+rad],[cx-rad,cy]],
                   {closed:true,shape:'circle',rad:rad});
  B.x=cx;B.y=cy;
  if(B.mb){Matter.Body.setPosition(B.mb,{x:cx,y:cy});
           Matter.Body.setVelocity(B.mb,{x:0,y:0});
           Matter.Body.setAngularVelocity(B.mb,0);Matter.Sleeping.set(B.mb,false);}
  /* 面板入口：宿主的 μ/e 先钉成 0，再设球的 */
  applyParam(P,PARAM_DEFS['wfrict'],0);
  applyParam(P,PARAM_DEFS['wbounc'],0);
  applyParam(B,PARAM_DEFS['wfrict'],cfg.mu);
  applyParam(B,PARAM_DEFS['wbounc'],cfg.e);
  window.__R2={B:B,P:P,rad:rad,cx:cx,cy:cy};
  return {plateE:P.mb?+P.mb.restitution.toFixed(3):null,
          ballE:B.mb?+B.mb.restitution.toFixed(3):null,
          ballMu:B.mb?+B.mb.friction.toFixed(3):null,
          ballW:B.wBounc, ballWF:B.wFrict,
          eff:(typeof effRest==='function')?effRest(B):null,
          isArc:!!(P.arcs&&P.arcs.length)};
}"""

READ = r"""()=>{
  var B=window.__R2.B;
  return {y:+B.mb.position.y.toFixed(2), vy:+(B.mb.velocity.y*60).toFixed(1),
          x:+B.mb.position.x.toFixed(1), sleep:!!B.mb.isSleeping};
}"""

s = Suite(viewport=(1400, 900))
with s:
    pg = s.page
    for name, cfg in (("R1 μ=0.08 e=0 平板", dict(mu=0.08, e=0.0, arc=False)),
                      ("R2 μ=0    e=0 平板", dict(mu=0.0, e=0.0, arc=False)),
                      ("R3 μ=0    e=0 凹槽", dict(mu=0.0, e=0.0, arc=True)),
                      ("R4 μ=0    e=NULL 平板", dict(mu=0.0, e=None, arc=False))):
        pg.goto(s.url)
        pg.wait_for_timeout(450)
        # e=None ⇒ 不调弹性旋钮（保持未设）
        c = dict(cfg)
        st = pg.evaluate(SETUP, c) if c["e"] is not None else pg.evaluate(
            SETUP.replace("applyParam(B,PARAM_DEFS['wbounc'],cfg.e);", ""), c)
        rows = []
        for k in range(70):
            rows.append(pg.evaluate(READ))
            pg.wait_for_timeout(20)
        vin = max(r["vy"] for r in rows)
        i = rows.index(max(rows, key=lambda r: r["vy"]))
        vout = min(r["vy"] for r in rows[i:]) if i < len(rows) - 1 else 0
        ys = [r["y"] for r in rows[15:]]
        print("%-22s %s" % (name, json.dumps(st, ensure_ascii=False)))
        print("   → 入速 %+.1f 出速 %+.1f ⇒ e_eff=%.3f ｜ 末段 y 幅 %.2f 睡=%s"
              % (vin, vout, abs(vout) / (abs(vin) or 1), max(ys) - min(ys), rows[-1]["sleep"]))
    print("PAGEERRORS:", s.pageerrors[:3])
