# -*- coding: utf-8 -*-
"""诊断（不入册）：⑥ 「物理参数」折叠块（摩擦系数 / 弹性 / 空气阻力 三行收进一级）。

用户第七批原话：「并且调整形状的那些参数面板，**摩擦系数，弹性，空气阻力**这三项统一再进
一级下拉框，**物理参数**，展开后才显示」

判据（DOM，全部走真点击）：
  A0 前提：W 体面板里出现「物理参数」标题行（`#pphys`）
  A1 默认（收起）⇒ 面板里**没有**「摩擦系数 / 弹性 / 空气阻力」这三行
  A2 点一次「展开 ▾」⇒ 三行出现，且按钮文案变「收起 ▴」
  A3 再点一次 ⇒ 三行消失（回到收起）
  B  负对照：**弹簧**（S）的参数面板里**不该**有「物理参数」（用户说的是"调整形状的"面板）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = os.path.dirname(os.path.abspath(__file__))
VW, VH = 1400, 900

THREE = ["摩擦系数", "弹性", "空气阻力"]

SETUP = r"""(cfg)=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=0;
  var B;
  if(cfg.kind==='S'){
    B=placeDevice('spring',700,400);            /* 弹簧：负对照 */
  }else{
    var r=shapeDefault('rect',700,400);
    B=mkBoundary(r.pts,{shape:'rect',closed:true});
  }
  if(!B)return {err:'no-body'};
  B.__id=cfg.kind;
  window.__B=B;
  if(typeof openParams==='function')openParams(B,null);
  return {ok:true,kind:B.kind,wshape:B.wshape||null,
          on:document.getElementById('pbox').classList.contains('on')};
}"""

READ = r"""()=>{
  var pb=document.getElementById('pbox');
  var labs=[],rows=pb.querySelectorAll('#prows .prow');
  for(var i=0;i<rows.length;i++){
    var l=rows[i].querySelector('.plab');
    labs.push(l?l.textContent.trim():'(无标题行)');
  }
  var sw=pb.querySelector('[data-physsw]');
  var ph=document.getElementById('pphys');
  return {on:pb.classList.contains('on'),labs:labs,
          hasPhys:!!ph, swText:sw?sw.textContent:null,
          hasWfrict:labs.some(function(s){return s.indexOf('摩擦系数')>=0;}),
          hasWbounc:labs.some(function(s){return s.indexOf('弹性')>=0;}),
          hasWair:labs.some(function(s){return s.indexOf('空气阻力')>=0;}),
          nPairRows:pb.querySelectorAll('#prows .pprow').length};}"""


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        # ══ A 组：W 体 ══
        pg.goto(s.url); pg.wait_for_timeout(800)
        st = pg.evaluate(SETUP, {"kind": "W"})
        pg.wait_for_timeout(250)
        r0 = pg.evaluate(READ)
        print("  A0 W 体面板行：%s" % r0["labs"])
        print("     「物理参数」标题存在=%s  按钮文案=%r" % (r0["hasPhys"], r0["swText"]))
        print("     A1 收起时：摩擦=%s 弹性=%s 空气阻力=%s （都应 False）"
              % (r0["hasWfrict"], r0["hasWbounc"], r0["hasWair"]))
        pg.screenshot(path=os.path.join(OUT, "_shot_r143m_phys_collapsed.png"))
        pg.locator("#pphys [data-physsw]").click()
        pg.wait_for_timeout(250)
        r1 = pg.evaluate(READ)
        print("     A2 展开后：摩擦=%s 弹性=%s 空气阻力=%s 按钮=%r"
              % (r1["hasWfrict"], r1["hasWbounc"], r1["hasWair"], r1["swText"]))
        print("        面板行：%s" % r1["labs"])
        pg.screenshot(path=os.path.join(OUT, "_shot_r143m_phys_open.png"))
        pg.locator("#pphys [data-physsw]").click()
        pg.wait_for_timeout(250)
        r2 = pg.evaluate(READ)
        print("     A3 再点收起：摩擦=%s 弹性=%s 空气阻力=%s 按钮=%r"
              % (r2["hasWfrict"], r2["hasWbounc"], r2["hasWair"], r2["swText"]))
        # ══ B 组：弹簧（负对照）══
        pg.goto(s.url); pg.wait_for_timeout(800)
        st2 = pg.evaluate(SETUP, {"kind": "S"})
        pg.wait_for_timeout(250)
        r3 = pg.evaluate(READ)
        print("")
        print("  B 弹簧面板：kind=%s 「物理参数」=%s（应 False） 行=%s"
              % (st2.get("kind"), r3["hasPhys"], r3["labs"]))
        print("")
        print("  判别：A0/A2 出现三行、A1/A3 不出现、B 组无「物理参数」")
        print("页内异常：", s.pageerrors[:3])
        print("R143M_PHYSDD_MEASURED: True")


if __name__ == "__main__":
    main()
