# -*- coding: utf-8 -*-
"""_diag_z_rest.py —— 形状（W 圆）的**弹性系数**到底有没有写到 Matter 体上。

用户澄清（2026-10-19）：「我说的一直都不是弹簧的弹性，我说的是**小球这些形状的弹性系数**的弹性」。

历史坑（R143-k）：面板读的是 `effRest`（用户旋钮值），而 Matter 碰撞用的是
`mb.restitution`（体级）。两者不同源 ⇒ 面板显示 0、世界跑别的数。

本脚本走**面板真实入口** `applyParam('wbounc', v)`，逐步核对四个读数是否同步：
  `B.wBounc`（旋钮）/ `wEffE(B)`（生效旋钮）/ `mb.restitution`（Matter 体级）/ 配对行的 e。
再把它丢到一块板上量**实际回弹比**，与旋钮值对比。
"""
import json

from _harness import Suite

SETUP = r"""()=>{
  clearAll(); ensureMatter(); TIME_SCALE=1; GRAV=2600;
  var cx=700, cy=230, rad=40;
  /* 板（固定） */
  var P=mkBoundary([[cx-160,420],[cx+160,420],[cx+160,438],[cx-160,438]],
                   {closed:true,shape:'poly'});
  P.x=cx;P.y=429;
  if(P.mb){Matter.Body.setPosition(P.mb,{x:cx,y:429});Matter.Body.setAngle(P.mb,0);}
  P.fixed=true; if(P.mb)Matter.Body.setStatic(P.mb,true);
  P.wBounc=0; if(typeof applyWBounc==='function')applyWBounc(P);
  /* 球 */
  var B=mkBoundary([[cx,cy-rad],[cx+rad,cy],[cx,cy+rad],[cx-rad,cy]],
                   {closed:true,shape:'circle',rad:rad});
  B.x=cx;B.y=cy;
  if(B.mb){Matter.Body.setPosition(B.mb,{x:cx,y:cy});Matter.Body.setAngle(B.mb,0);
           Matter.Body.setVelocity(B.mb,{x:0,y:0});Matter.Body.setAngularVelocity(B.mb,0);
           Matter.Sleeping.set(B.mb,false);}
  window.__R={B:B,P:P,cx:cx,cy:cy,rad:rad};
  return {before:{wBounc:B.wBounc, wEffE:(typeof wEffE==='function')?wEffE(B):null,
                  mbRest:B.mb?+B.mb.restitution.toFixed(3):null,
                  eff:(typeof effRest==='function')?effRest(B):null,
                  panel:(typeof paramV==='function')?paramV(B,'wbounc'):null}};
}"""

APPLY = r"""(v)=>{
  var B=window.__R.B;
  /* ★按面板真实入口：applyParam(B, spec, val)，spec 从 PARAM_DEFS 取 */
  applyParam(B,PARAM_DEFS['wbounc'],v);
  var pw=null;
  try{pw=(typeof paramV==='function')?paramV(B,'wbounc'):null;}catch(e){}
  return {set:v, wBounc:B.wBounc, wEffE:(typeof wEffE==='function')?wEffE(B):null,
          mbRest:B.mb?+B.mb.restitution.toFixed(3):null,
          eff:(typeof effRest==='function')?effRest(B):null, panel:pw,
          wFrict:B.wFrict, mu:(typeof wEffMu==='function')?wEffMu(B):null};
}"""

DROP = r"""()=>{
  var R=window.__R,B=R.B;
  if(B.mb){Matter.Body.setPosition(B.mb,{x:R.cx,y:R.cy});
           Matter.Body.setVelocity(B.mb,{x:0,y:0});
           Matter.Body.setAngularVelocity(B.mb,0);
           Matter.Sleeping.set(B.mb,false);}
  return {y:+B.mb.position.y.toFixed(1)};
}"""

READ = r"""()=>{
  var B=window.__R.B;
  return {y:+B.mb.position.y.toFixed(2), vy:+(B.mb.velocity.y*60).toFixed(1),
          sleep:!!B.mb.isSleeping,
          pairs:(function(){var o=[];var pl=(MW&&MW.engine&&MW.engine.pairs)?MW.engine.pairs.list:[];
            for(var i=0;i<pl.length;i++){var p=pl[i];
              if(p.bodyA!==B.mb&&p.bodyB!==B.mb)continue;
              o.push({e:+(p.restitution||0).toFixed(3),mu:+(p.friction||0).toFixed(3),act:!!p.isActive});}
            return o;})()};
}"""

s = Suite(viewport=(1400, 900))
with s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(500)
    st = pg.evaluate(SETUP)
    print("初始（没动过旋钮）：", json.dumps(st, ensure_ascii=False))
    for v in (0.0, 0.8, 0.0):
        r = pg.evaluate(APPLY, v)
        print("applyParam(wbounc=%.2f) →" % v, json.dumps(r, ensure_ascii=False))
    # 面板设 0 后实测回弹比
    pg.evaluate(APPLY, 0.0)
    pg.evaluate(DROP)
    rows = []
    for k in range(60):
        rows.append(pg.evaluate(READ))
        pg.wait_for_timeout(20)
    vin = max(x["vy"] for x in rows)
    i = rows.index(max(rows, key=lambda x: x["vy"]))
    vout = min(x["vy"] for x in rows[i:]) if i < len(rows) - 1 else 0
    print("\n面板=0 落板实测：入速 %+.1f 出速 %+.1f ⇒ e_eff=%.3f（应 0）"
          % (vin, vout, abs(vout) / (abs(vin) or 1)))
    print("  末态：%s" % json.dumps(rows[-1], ensure_ascii=False))
    print("PAGEERRORS:", s.pageerrors[:3])
