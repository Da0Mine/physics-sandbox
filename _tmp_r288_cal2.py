# -*- coding: utf-8 -*-
"""A27/A28 阈值标定（先量后改）—— **无粒子污染的解析量法**。

★第一版量法错在哪（`_tmp_r288_cal.py` v1）：用「canvas 全屏近黑像素 bbox」当分数线宽，
  但 `bossBurst()` 会同时撒 240 颗粒子，粒子 bbox 从 15px 膨胀到 441px
  ⇒ 量到的根本不是分数线。**这是量尺缺陷，不是产品缺陷**。

★本版量法（解析、绝对量、无污染）：
  ① 不启动 boss，只造一个 Ek（`spawnWhole`）。
  ② **手动注入 `Ek.pop`**（模拟 `bossBurst` 的脉冲），tick 1 帧。
  ③ 量「Ek 质心 ±8px 水平条带内的最长连续近黑行程」= 分数线宽。
     —— 该条带内除了分数线只有极少量字形笔画，取**最长行程**即分数线。
  ④ 同时量 DOM 字形并集 ink 宽，做交叉验证。
  预期：分数线宽 / 字形带高 应与 `popScale(pop)` 同比例收缩。

跑法：
  python _tmp_r288_cal2.py backups/index_2026-10-01_R132-4_post_portal.html  # 改前（应"不缩"）
  python _tmp_r288_cal2.py index.html                                        # 改后（应"缩"）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig              # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

FIX_EK = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  var ps=null;
  for(var k=0;k<WHOLE_PRESETS.length;k++){
    var q=WHOLE_PRESETS[k];
    if(q.mem&&q.mem.length===3&&!/frac/.test(String(q.tex))&&q.mem[0]===HALF
       &&q.mem[1]==='v'&&q.mem[2]==='v'){ps=q;break;}
  }
  if(!ps)return {found:false};
  var Ek=spawnWhole(ps,700,420);
  window.__Ek=Ek;
  return {found:true};}"""

# 量：质心水平条带里最长的连续近黑行程（= 分数线宽）+ 字形并集 box + popScale 期望
JM = r"""()=>{
  var Ek=window.__Ek;
  if(!Ek)return null;
  var cvs=document.getElementById('cv');
  var ctx=cvs.getContext('2d'),Wc=cvs.width,Hc=cvs.height;
  var img=ctx.getImageData(0,0,Wc,Hc).data;
  function dark(x,y){var o=((y|0)*Wc+(x|0))*4;
    return img[o+3]>200&&img[o]<80&&img[o+1]<80&&img[o+2]<80;}
  /* 条带 = 质心 y ± 8px，全部行里最长的连续行程 */
  var best=0,besty=-1,bx0=-1;
  for(var dy=-8;dy<=8;dy++){
    var y=Math.round(Ek.y+dy);
    if(y<0||y>=Hc)continue;
    var run=0,start=-1;
    for(var x=0;x<Wc;x++){
      if(dark(x,y)){
        if(run===0)start=x;
        run++;
        if(run>best){best=run;besty=y;bx0=start;}
      } else run=0;
    }
  }
  /* 字形 DOM 并集 */
  var g0=1e9,g1=-1,gt=1e9,gb=-1,gn=0;
  for(var i=0;i<Ek.glyphs.length;i++){
    var g=Ek.glyphs[i];
    if(!g||g.dead||!g.el)continue;
    if(g.el.style.display==='none')continue;
    var r=g.el.getBoundingClientRect();
    if(r.width<0.05)continue;
    gn++;
    if(r.left<g0)g0=r.left;if(r.right>g1)g1=r.right;
    if(r.top<gt)gt=r.top;if(r.bottom>gb)gb=r.bottom;
  }
  /* popScale 解析值（复刻产品公式） */
  function popScale(p){var x=1-Math.max(0,Math.min(1,p));
    var c1=1.70158,c3=c1+1;
    var v=1+c3*Math.pow(x-1,3)+c1*Math.pow(x-1,2);return 0.25+0.75*v;}
  return {pop:+(Ek.pop||0).toFixed(3),
          barW:best,bary:besty,barx0:bx0,
          glyW:(g1>g0?+(g1-g0).toFixed(1):-1),glyH:(gb>gt?+(gb-gt).toFixed(1):-1),
          gn:gn,EkSc:Ek.sc,EkY:+Ek.y.toFixed(1),
          want:+popScale(Ek.pop||0).toFixed(4)};}"""

print("=" * 100)
print("A27/A28 标定 v2（注入 pop，无粒子）：%s" % HTML)
print("=" * 100)

with Rig(html=HTML, viewport=(1400, 900), headless=True) as r:
    pg = r.page
    r.build(FIX_EK)

    def measure(tag, pop):
        # 注入 pop（顺手把衰减暂停：直接每帧重设）
        pg.evaluate("(p)=>{window.__Ek.pop=p;window.__EkPause=p;return 1;}", pop)
        r.tick(1)
        pg.evaluate("(p)=>{window.__Ek.pop=p;return 1;}", pop)   # 抗一帧衰减
        d = r.probe(JM)
        print("  %-22s pop=%.3f  popScale期望=%.4f  分数线宽=%-5s  字形并集=%sx%s (n=%s)"
              % (tag, d["pop"], d["want"], d["barW"], d["glyW"], d["glyH"], d["gn"]))
        return d

    print("\n  --- 基线（pop=0，无脉冲）---")
    d0 = measure("基线", 0.0)
    base_bar = d0["barW"]
    base_glyh = d0["glyH"]

    print("\n  --- 注入脉冲 pop=0.9（== bossBurst 的取值）---")
    d9 = measure("脉冲 0.9", 0.9)
    print("\n  --- 注入脉冲 pop=0.5 ---")
    d5 = measure("脉冲 0.5", 0.5)

    print("\n" + "=" * 100)
    if base_bar > 0:
        print("  分数线宽  pop=0 → %s   pop=0.9 → %s"
              % (base_bar, d9["barW"]))
        print("  实测收缩比 = %.4f" % (d9["barW"] / base_bar))
        print("  popScale 期望 = %.4f" % d9["want"])
        print("  |实测 − 期望| = %.4f   ← ★改后应 ≈0（同口径）；改前应 ≈ %.2f"
              % (abs(d9["barW"] / base_bar - d9["want"]),
                 abs(1.0 - d9["want"])))
    if base_glyh:
        print("\n  字形并集高  pop=0 → %s   pop=0.9 → %s  收缩比 %.4f"
              % (base_glyh, d9["glyH"], d9["glyH"] / base_glyh))
