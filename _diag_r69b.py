# -*- coding: utf-8 -*-
"""_diag_r69b.py —— R69 守卫二轮定位（不入册，末行只报 DONE）
P1 ensureMatter 是否真的建了 MW（hasMW）
P2 手动 Engine.update 一次 ⇒ afterUpdate 是否 +1（区分「事件机制坏」vs「frame 没步进」）
P3 MW.acc 是否增长（frame() 是否真在跑 stepMatter）
P4 双端锚定弹簧（上端静态块）：ext 是否 ≈ GRAV/ks = 17.33
P5 mkBoundary 返回对象是否在 bodies 里 + dead 状态
P6 点 #ttoggle 展开 ⇒ chip rect 是否有尺寸
"""
import os

from playwright.sync_api import sync_playwright

import _diag_r118a as A


def make_url(html):
    return "file:///" + os.path.abspath(html).replace("\\", "/")


P12_SETUP = r"""()=>{
  if(typeof ensureMatter==='function')ensureMatter();
  var hasMW=!!MW;
  window.__P={au:0};
  if(hasMW)Matter.Events.on(MW.engine,'afterUpdate',function(){window.__P.au++;});
  var manualAu=-1;
  if(hasMW){
    Matter.Engine.update(MW.engine,1000/240);   // 手动步进一子步
    manualAu=window.__P.au;
  }
  return {hasMW:hasMW,manualAu:manualAu};
}"""

P3_DUMP = r"""()=>{return {au:window.__P.au,acc:MW?MW.acc.toFixed(4):null};}"""

P4_SETUP = r"""()=>{
  if(typeof ensureMatter==='function')ensureMatter();
  GRAV=2600;
  var an=shapeOutline('rect',360,120,440,160);      // 上端锚块 80×40，中心 (400,140)
  var AN=mkBoundary(an.pts,{shape:'rect',closed:true});
  Matter.Body.setStatic(AN.mb,true);
  var S=makeSpring(400,140,400,250);                // 竖直 len=110，e0 在锚块中心
  S.anc[0]={B:AN}; springAnchorOffset(S,0);
  var o=shapeOutline('rect',360,250,440,330);       // 下挂方块 80×80，顶面中心在 e1
  var Wb=mkBoundary(o.pts,{shape:'rect',closed:true});
  S.anc[1]={B:Wb}; springAnchorOffset(S,1);
  Matter.Sleeping.set(Wb.mb,false);
  window.__P4={S:S,W:Wb,s:[]};
  window.__p4t=setInterval(function(){
    var F=window.__P4;if(!F)return;
    var d=Math.hypot(F.S.e1.x-F.S.e0.x,F.S.e1.y-F.S.e0.y);
    F.s.push([+(performance.now()/1000).toFixed(2),+d.toFixed(2),+F.W.mb.position.y.toFixed(1)]);
  },500);
  return {ok:true,idxAN:bodies.indexOf(AN),idxW:bodies.indexOf(Wb),deadW:!!Wb.dead,
          len:S.len,anc0:!!S.anc[0],anc1:!!S.anc[1],ox1:S.anc[1]?S.anc[1].ox:null};
}"""

P4_DUMP = r"""()=>{clearInterval(window.__p4t);
  var F=window.__P4;
  return {s:F.s,d:Math.hypot(F.S.e1.x-F.S.e0.x,F.S.e1.y-F.S.e0.y).toFixed(2),
          ext:(Math.hypot(F.S.e1.x-F.S.e0.x,F.S.e1.y-F.S.e0.y)-F.S.len).toFixed(3)};}"""

P6 = r"""()=>{
  var t=document.getElementById('ttoggle');
  var r0=t.getBoundingClientRect();
  t.click();                                       // 真实 click（元素内合成）
  var row=document.getElementById('trow');
  var chip=document.querySelector('[data-tool="shape"]');
  var cr=chip?chip.getBoundingClientRect():null;
  return {toggleRect:[r0.x,r0.y,r0.width,r0.height],
          rowDisp:row?getComputedStyle(row).display:'none',
          chipRect:cr?[cr.x,cr.y,cr.width,cr.height]:null};
}"""


def main():
    html = "index.html"
    print("== R69 二轮定位 ==  基线 %s" % os.path.basename(html))
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(make_url(html))
        pg.wait_for_timeout(900)

        d = pg.evaluate(P12_SETUP)
        print("\n[P1/P2] hasMW=%s 手动步进后 afterUpdate 计数=%s" % (d["hasMW"], d["manualAu"]))
        pg.wait_for_timeout(1200)
        d = pg.evaluate(P3_DUMP)
        print("[P3] 1.2s 后：afterUpdate=%s MW.acc=%s" % (d["au"], d["acc"]))

        d = pg.evaluate(P4_SETUP)
        print("\n[P4] 双端锚定：idxAN=%s idxW=%s deadW=%s len=%s anc0=%s anc1=%s ox1=%s"
              % (d["idxAN"], d["idxW"], d["deadW"], d["len"], d["anc0"], d["anc1"], d["ox1"]))
        pg.wait_for_timeout(5200)
        d = pg.evaluate(P4_DUMP)
        print("     （t, 端距, wy）每 500ms：")
        for row in d["s"]:
            print("     %s" % row)
        print("     末态：端距=%s ext=%s（期望 17.333）" % (d["d"], d["ext"]))

        d = pg.evaluate(P6)
        print("\n[P6] ttoggle rect=%s → 点击后 trow display=%s chipRect=%s"
              % (d["toggleRect"], d["rowDisp"], d["chipRect"]))

        print("\n[errs] %s" % (errs[:3] if errs else "无"))
        br.close()
    print("DONE")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
