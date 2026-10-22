# -*- coding: utf-8 -*-
"""_tmp_r319_boss.py —— R132-9 新平台模型（2 行 · 同一条带 · 跨行传送）量测。

用户四条（2026-10-01，**先量后改**的判据来源）：
  ① 「以 mv²/2 为基准，逐步显示出周围的表达式…其他的字母应该是围绕它**左右两边**补全」
  ② 「那些数字怎么高低不平的」
  ③ 「后面的展开项太多了…从 mv²/2 在屏幕中间开始，下面一行，再加上半行左右就够了」
  ④ 「屏幕左右两边边界的传送好像不太对…我要的是**右边出去就立马从下面的左面边界出来**」

用法： /d/python3.12.1/python.exe -u _tmp_r319_boss.py [index.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
SHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_shot_r319")
if not os.path.isdir(SHOT):
    os.makedirs(SHOT)

FIX = r"""()=>{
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
  BOSS={n:3,ek:Ek,ph:'rise',t:0,live:600};
  BOSS.x0=Ek.x;BOSS.y0=Ek.y;BOSS.x1=Math.round(W/2);BOSS.y1=Math.max(150,Math.round(H*0.22));
  Ek._bossFrozen=true;
  return {found:true};}"""

MEAS = r"""()=>{
  var B=BOSS;if(!B||!B.rows)return {err:'no rows'};
  var Wv=W,P=(B.cycleW!=null?B.cycleW:W);
  var out={ph:B.ph,W:Wv,H:H,cycleW:P,rowW:B.rowW,off:+B.off.toFixed(2),
           nRows:B.rows.length,m:(B.terms||[]).length,chars:(B.chars||[]).length,
           charDt:+(B.charDt||0).toFixed(6),baseY:B.baseY,gap:+(B.gap||0).toFixed(3)};
  var sw=0;for(var q=0;q<B.terms.length;q++)sw+=B.terms[q].wUse;
  out.sumW=+sw.toFixed(2);
  out.eq=+(sw+B.terms.length*B.gap).toFixed(2);
  out.rows=[];
  for(var i=0;i<B.rows.length;i++){
    var R=B.rows[i],rr=R.el.getBoundingClientRect();
    var all=R.el.querySelectorAll('.bossterm'),vis=[];
    for(var a=0;a<all.length;a++){
      var b=all[a].getBoundingClientRect();
      if(b.right<=0.5||b.left>=Wv-0.5)continue;
      var bars=all[a].querySelectorAll('.fracbar'),by=null;
      if(bars.length){var br=bars[0].getBoundingClientRect();by=+(br.top+br.height/2).toFixed(2);}
      vis.push({ti:a%(B.terms.length||1),tex:(all[a].textContent||'').slice(0,12),
                mid:+((b.top+b.bottom)/2).toFixed(2),barY:by,
                left:+b.left.toFixed(1),right:+b.right.toFixed(1)});
    }
    vis.sort(function(x,y){return x.left-y.left;});
    out.rows.push({y:+rr.top.toFixed(2),nVis:vis.length,vis:vis});
  }
  out.anchor=null;
  for(var r2=0;r2<out.rows.length;r2++)
    for(var v2=0;v2<out.rows[r2].vis.length;v2++){
      var it=out.rows[r2].vis[v2];
      if(it.ti===0)out.anchor={row:r2,x:+((it.left+it.right)/2).toFixed(1),y:it.mid};
    }
  var c=B.chars&&B.chars[0];
  out.chStyles=c?{tf:getComputedStyle(c).transform,
                  tr:getComputedStyle(c).transitionProperty}:null;
  return out;}"""

ANCHOR_AT_BUILD = r"""()=>{
  var B=BOSS;if(!B||!B.rows)return {err:'no rows'};
  var m=B.terms.length;
  for(var i=0;i<B.rows.length;i++){
    var all=B.rows[i].el.querySelectorAll('.bossterm');
    for(var a=0;a<all.length;a++){
      if(a%m!==1)continue;
      var r=all[a].getBoundingClientRect();
      if(r.right<=0.5||r.left>=W-0.5)continue;
      return {row:i,x:+((r.left+r.right)/2).toFixed(1),y:+(r.top+r.bottom)/2,off:+B.off.toFixed(1)};
    }
  }
  return null;}"""


def main():
    print("=" * 112)
    print("_tmp_r319_boss —— R132-9 新平台模型量测（#23）")
    print("=" * 112)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        print("[fix] %s" % r.build(FIX))

        # ---- 建行（build 起点）那一刻：½mv² 是否在屏幕正中 ----
        for _ in range(600):
            if pg.evaluate("()=>BOSS?BOSS.ph:null") == "build":
                break
            r.tick(1)
        pg.wait_for_timeout(60)
        anc = pg.evaluate(ANCHOR_AT_BUILD)
        print("\n【V3 build 起点 ½mv² 的屏幕位置】%s" % anc)

        for _ in range(600):
            if pg.evaluate("()=>BOSS?BOSS.ph:null") == "platform":
                break
            r.tick(2)
        pg.wait_for_timeout(1400)

        g = pg.evaluate(MEAS)
        if g.get("err"):
            print("量测失败: %s" % g)
            return
        print("\n【V1 结构】行数=%s  相位=%s  条带周期=%s（= %s×W）  单行宽=%s"
              % (g["nRows"], g["ph"], g["cycleW"], g["cycleW"] // g["W"], g["rowW"]))
        print("【V2 条带】项数 m=%s  ΣwUse=%s  等间隙 g=%s  ΣwUse+m·g=%s（应 == %s）"
              % (g["m"], g["sumW"], g["gap"], g["eq"], g["cycleW"]))
        print("【V6 项数】墨迹 ΣwUse/W = %.2f 行（上限 1.75）  字符数=%s  charDt=%ss"
              % (g["sumW"] / g["W"], g["chars"], g["charDt"]))
        for i, R in enumerate(g["rows"]):
            bars = [it["barY"] for it in R["vis"] if it["barY"] is not None]
            mids = [it["mid"] for it in R["vis"]]
            print("\n【V4 行%d】行顶 y=%.1f  可见项=%d  x 区间=[%.1f, %.1f]"
                  % (i, R["y"], R["nVis"], R["vis"][0]["left"], R["vis"][-1]["right"]))
            print("        分数线 y 极差 = %.2f px（应≤0.5）  项盒中线极差 = %.2f px"
                  % ((max(bars) - min(bars)) if bars else -1,
                     (max(mids) - min(mids)) if len(mids) > 1 else -1))
            print("        前 3 项：%s" % [(it["tex"], it["left"]) for it in R["vis"][:3]])
        cs = g["chStyles"]
        print("\n【V7 逐字符效果】首个 .bcharg：transition-property=%s  计算 transform=%s"
              % (cs and cs["tr"], cs and cs["tf"]))

        # ---------------- V5 跨行传送（解析扫掠） ----------------
        sweep = pg.evaluate("""()=>{
          var B=BOSS;if(!B||!B.rows)return null;
          var m=B.terms.length,TI=5,P=B.cycleW,Wv=W,out=[],save=B.off;
          for(var o=0;o<=P;o+=70){
            B.off=o;bossPlatLayout();
            var f=null,dup=0;
            for(var i=0;i<B.rows.length;i++){
              var all=B.rows[i].el.querySelectorAll('.bossterm');
              for(var a=0;a<all.length;a++){
                if(a%m!==TI)continue;
                var r=all[a].getBoundingClientRect();
                if(r.right<=0.5||r.left>=Wv-0.5)continue;
                if(f)dup++; else f={row:i,x:+r.left.toFixed(2)};
              }
            }
            out.push({o:o,f:f,dup:dup});
          }
          B.off=save;bossPlatLayout();
          return {P:P,TI:TI,seq:out};}""")
        jumps = []
        prev = None
        dupn = 0
        for st in (sweep["seq"] if sweep else []):
            dupn += st["dup"]
            f = st["f"]
            if f is None:
                prev = None
                continue
            if prev is not None and prev["row"] == 0 and f["row"] == 1:
                jumps.append((prev["x"], f["x"], prev["o"], st["o"]))
            prev = {"row": f["row"], "x": f["x"], "o": st["o"]}
        print("\n[V5] offset sweep step=70, term #%s: row0->row1 jumps=%d, duplicate-visible=%d"
              % (sweep and sweep["TI"], len(jumps), dupn))
        for c in jumps[:6]:
            print("      row0 x=%.1f (off=%s) -> row1 x=%.1f (off=%s)  dx=%.2f"
                  % (c[0], c[2], c[1], c[3], c[1] - c[0]))
        if jumps:
            errs = [abs((c[1] - c[0]) + g["W"]) for c in jumps]
            print("      => |dx + W| max = %.2f px (same phase => ~0, tol 3)" % max(errs))

        # ---------------- 截图 ----------------
        if pg.evaluate("()=>!!BOSS"):
            pg.evaluate("()=>{BOSS.ph='platform';BOSS.reveal=99999;"
                        "for(var i=0;i<BOSS.chars.length;i++)BOSS.chars[i].classList.add('on');"
                        "bossPlatLayout();return 1;}")
            pg.wait_for_timeout(700)
            for name, extra in [("p1_platform", 0), ("p2_off_plus900", 900)]:
                if extra:
                    pg.evaluate("([d])=>{BOSS.off+=d;bossPlatLayout();return 1;}", [extra])
                    pg.wait_for_timeout(200)
                pth = os.path.join(SHOT, name + ".png")
                pg.screenshot(path=pth)
                print("  [shot] %s" % pth)
        else:
            print("  !! BOSS gone, skip screenshots")
        print("\n[errors] %s" % r.errors())
    print("\nTMP_R319_DONE")


main()
