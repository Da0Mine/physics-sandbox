# -*- coding: utf-8 -*-
"""_diag_r97d_rodlen.py —— 量「改杆长后，Matter 镜像碰撞板的实际宽度」是否跟着变。

背景（R97d 轻质杆器件动工前的先量后改）：
  杆的 Matter 镜像 `B.mb` 在 stepMatter(8422) 里**只建一次**，宽度 = `max(8,B.len)`；
  之后每子步只 `setPosition/setAngle`（8672 / 8460 附近），**没有**像 springMirror(1872)
  那样「长度漂移超容差就重建」。
  ⇒ 疑问：现有的右键参数 `rodlen`（applyParam 4861：`B.len=clamp(...); refresh(B)`）
    改完，**画面上的杆**（按 B.len 画）变长了，但**碰撞板**（B.mb）还是旧宽度吗？
    若是，那是「看得见摸不着」的隐性 bug —— 我正要做的「两端长度手柄」也会踩同一个坑。

本脚本只测量、不改产品：
  M1 造一条 th=0 的杆，读 B.len / mb.bounds.width / 顶点 x 跨度 —— 建立基线（应相等）。
  M2 走**产品自己的** applyParam('rodlen', 300) 改长度，再读一次，看 bounds 跟不跟。
  M3 直接改 B.len=380 + refresh，再读（对照 M2，排除 applyParam 里别的手脚）。
  M4 跑若干帧（等 stepMatter 重建时机），再读 —— 看是否有「延迟重建」。

━━ 实测结论（本轮跑出来的，R98 轻质杆动工的前置发现）━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  M1 基线：{len:170, hw:87, boundsW:170, vSpanX:170}            —— th=0 时板宽==len，正常
  M2 applyParam('rodlen',300)：立即 {len:300, hw:152, boundsW:170, vSpanX:170}
                            0.7s 后 {len:300, hw:152, boundsW:170, vSpanX:170}   ← 仍不变
  M3 直接 B.len=380+refresh：立即/0.7s 后 boundsW/vSpanX **恒为 170**
  ⇒ **证实既有 bug**：改杆长只动画面（B.len/B.hw），**碰撞镜像板不跟着变**。
    根因：`B.mb` 在 stepMatter(8422) 只建一次（宽度=max(8,B.len)），之后每子步只 setPosition/setAngle；
    refresh→layoutField 的 T 分支(2462) 只设 hw/hh，不碰 mb。与 springMirror(1872) 的
    「漂移超 SPR_MIRROR_TOL 就重建」形成对照 —— 杆缺这一环。
  ⇒ 修法（R98）：加 **setRodLen(B,len,force)** 咽喉，仿 springMirror 用 `B._mlen` 记账 + 容差重建；
    建板处(8422)记 `B._mlen=B.len`。rodlen 参数与「两端长度手柄」都走它。
    force=true（参数面板/松手对齐）无条件清 mb；force=false（拖动中）只在漂移>TOL 时清，避免造体风暴。
    清 mb 靠 stepMatter 的懒建（`!B.mb` 分支）按新 len 下一帧重建。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

MEASURE = """()=>{
  var B=window.__rod;
  if(!B)return {err:'no __rod'};
  var mb=B.mb;
  var r={len:B.len, hw:B.hw, hasMb:!!mb};
  if(mb){
    r.boundsW=+(mb.bounds.max.x-mb.bounds.min.x).toFixed(1);
    r.boundsH=+(mb.bounds.max.y-mb.bounds.min.y).toFixed(1);
    // 顶点 x 跨度（th=0 时即板长）
    var vs=mb.vertices, xs=vs.map(function(v){return v.x;});
    r.vSpanX=+(Math.max.apply(null,xs)-Math.min.apply(null,xs)).toFixed(1);
  }
  return r;
}"""

with Suite(viewport=(1400, 900)) as s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(900)
    pg.evaluate("()=>{window.__G=GRAV;GRAV=0;}")   # 关重力：只量几何，不让杆落

    print("\n---- M1 造杆基线（th=0，len=170）----")
    pg.evaluate("""()=>{ensureMatter&&ensureMatter();
      clearAll(); window.__rod=makeRod(600,400,0,0); window.__rod.th=0;
      if(window.__rod.mb){Matter.Body.setAngle(window.__rod.mb,0);}}""")
    pg.wait_for_timeout(500)
    print("  %s" % pg.evaluate(MEASURE))

    print("\n---- M2 产品 applyParam('rodlen',300) 改长 ----")
    pg.evaluate("""()=>{applyParam(window.__rod,PARAM_DEFS.rodlen,300);}""")
    pg.wait_for_timeout(60)
    print("  立即：%s" % pg.evaluate(MEASURE))
    pg.wait_for_timeout(700)   # 跑若干帧
    print("  0.7s 后：%s" % pg.evaluate(MEASURE))

    print("\n---- M3 直接 B.len=380 + refresh（对照）----")
    pg.evaluate("""()=>{window.__rod.len=380; refresh(window.__rod);}""")
    pg.wait_for_timeout(60)
    print("  立即：%s" % pg.evaluate(MEASURE))
    pg.wait_for_timeout(700)
    print("  0.7s 后：%s" % pg.evaluate(MEASURE))

    print("\n  pageerror: %s" % (s.pageerrors[:2] if s.pageerrors else "无"))
