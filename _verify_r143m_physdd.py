# -*- coding: utf-8 -*-
"""_verify_r143m_physdd.py —— R143-m ⑥ 守卫：「物理参数」一级折叠（摩擦/弹性/空气阻力）。

用户逐字（2026-10-16 第七批）：
> 「并且调整形状的那些参数面板，**摩擦系数，弹性，空气阻力**这三项统一再进一级下拉框，
>  **物理参数**，展开后才显示」

判据（全部走**真点击**，不看源码）：
  A0 W 体面板里出现「物理参数」标题行（`#pphys`）
  A1 默认（收起）⇒ 面板行里**没有**「摩擦系数 / 弹性 / 空气阻力」这三行
  A2 点一次「展开 ▾」⇒ 三行出现，按钮文案变「收起 ▴」
  A3 再点一次 ⇒ 三行消失，按钮回到「展开 ▾」
  A4 展开时**别的行还在**（折叠不许越界删掉其它参数行）
  A5 重新打开面板 ⇒ 回到**收起**（默认值 == 出生值，`physOpenField` 随 `openParams` 归零）
  B  负对照（不越界）：**弹簧**（S）的参数面板里**不该**有「物理参数」
     —— 用户说的是"调整形状的那些"面板；把弹簧面板也塞进去 = 加了他没要的东西。
  Z  全程无 JS 异常

★负对照（判据的牙）：`backups/index_20261016_R143l_df4de43b_final.html`（改前版本）
  ⇒ `#pphys` 根本不存在 ⇒ A0/A2/A3/A5 全红。

运行：`python _verify_r143m_physdd.py [html]`   末行：`R143M_PHYSDD_ALL_OK: True`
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
          swHref:sw?sw.getAttribute('data-physsw'):null,
          hasWfrict:labs.some(function(s){return s.indexOf('摩擦系数')>=0;}),
          hasWbounc:labs.some(function(s){return s.indexOf('弹性')>=0;}),
          hasWair:labs.some(function(s){return s.indexOf('空气阻力')>=0;})};}"""


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        # ══ A 组：W 体 ══
        pg.goto(s.url); pg.wait_for_timeout(800)
        pg.evaluate(SETUP, {"kind": "W"})
        pg.wait_for_timeout(250)
        r0 = pg.evaluate(READ)
        print("  A0 W 体面板行：%s" % r0["labs"])
        print("     「物理参数」标题存在=%s  按钮文案=%r" % (r0["hasPhys"], r0["swText"]))
        s.chk("A0 W 体面板里有「物理参数」一级（#pphys）", r0["hasPhys"], "labs=%s" % r0["labs"])
        n_rows_collapsed = len(r0["labs"])
        print("     A1 收起时：摩擦=%s 弹性=%s 空气阻力=%s"
              % (r0["hasWfrict"], r0["hasWbounc"], r0["hasWair"]))
        pg.screenshot(path=os.path.join(OUT, "_shot_r143m_phys_collapsed.png"))
        s.chk("A1 收起时三行**都不显示**",
              (not r0["hasWfrict"]) and (not r0["hasWbounc"]) and (not r0["hasWair"]),
              "%.0f/%.0f/%.0f" % (r0["hasWfrict"], r0["hasWbounc"], r0["hasWair"]))

        if not r0["hasPhys"]:
            print("  ！没有 #pphys ⇒ 后面的展开/收起无法测（改前版本应走到这里）")
            for nm in ("A2 展开后三行出现", "A3 再点收起后三行消失",
                       "A4 折叠不越界（别的行还在）", "A5 重开面板回到收起"):
                s.chk(nm, False, "#pphys 不存在")
        else:
            pg.locator("#pphys [data-physsw]").click()
            pg.wait_for_timeout(250)
            r1 = pg.evaluate(READ)
            print("     A2 展开后：摩擦=%s 弹性=%s 空气阻力=%s 按钮=%r"
                  % (r1["hasWfrict"], r1["hasWbounc"], r1["hasWair"], r1["swText"]))
            print("        面板行：%s" % r1["labs"])
            pg.screenshot(path=os.path.join(OUT, "_shot_r143m_phys_open.png"))
            s.chk("A2 展开后三行都出现", r1["hasWfrict"] and r1["hasWbounc"] and r1["hasWair"],
                  "%.0f/%.0f/%.0f" % (r1["hasWfrict"], r1["hasWbounc"], r1["hasWair"]))
            s.chk("A2 按钮文案变「收起 ▴」", "收" in (r1["swText"] or ""), "text=%r" % r1["swText"])
            s.chk("A4 折叠不越界：展开后行数比收起多 3（%d → %d）"
                  % (n_rows_collapsed, len(r1["labs"])), len(r1["labs"]) == n_rows_collapsed + 3,
                  "%d vs %d" % (n_rows_collapsed, len(r1["labs"])))
            # 收起前的行集合必须是展开后行集合的子集（没有别的行被顺手删掉）
            sub = all(l in r1["labs"] for l in r0["labs"])
            s.chk("A4 展开前后的公共行一个不少", sub, "缺=%s"
                  % [l for l in r0["labs"] if l not in r1["labs"]])
            pg.locator("#pphys [data-physsw]").click()
            pg.wait_for_timeout(250)
            r2 = pg.evaluate(READ)
            print("     A3 再点收起：摩擦=%s 弹性=%s 空气阻力=%s 按钮=%r"
                  % (r2["hasWfrict"], r2["hasWbounc"], r2["hasWair"], r2["swText"]))
            s.chk("A3 再点收起 ⇒ 三行消失、文案回到「展开 ▾」",
                  (not r2["hasWfrict"]) and (not r2["hasWbounc"]) and (not r2["hasWair"])
                  and "展" in (r2["swText"] or ""), "text=%r" % r2["swText"])
            # A5：重新打开面板 ⇒ 回收起
            pg.evaluate("()=>{openParams(window.__B,null);}")
            pg.wait_for_timeout(220)
            r5 = pg.evaluate(READ)
            s.chk("A5 重新打开面板 ⇒ 回到收起（默认值 == 出生值）",
                  r5["hasPhys"] and (not r5["hasWfrict"]) and (not r5["hasWbounc"])
                  and (not r5["hasWair"]), "text=%r labels=%s" % (r5["swText"], r5["labs"]))

        # ══ B 组：弹簧（负对照，不越界）══
        pg.goto(s.url); pg.wait_for_timeout(800)
        st2 = pg.evaluate(SETUP, {"kind": "S"})
        pg.wait_for_timeout(250)
        r3 = pg.evaluate(READ)
        print("")
        print("  B 弹簧面板：kind=%s 「物理参数」=%s  行=%s"
              % (st2.get("kind"), r3["hasPhys"], r3["labs"]))
        s.chk("B 弹簧（S）面板里**没有**「物理参数」（用户只要求『调整形状的』面板）",
              st2.get("kind") == "S" and (not r3["hasPhys"]),
              "kind=%s hasPhys=%s" % (st2.get("kind"), r3["hasPhys"]))
        print("")
        s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        if s.failed:
            print("  失败断言：%s" % s.failed)
        print("R143M_PHYSDD_ALL_OK: %s" % (not s.failed))


if __name__ == "__main__":
    main()
