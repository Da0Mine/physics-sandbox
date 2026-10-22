# -*- coding: utf-8 -*-
"""_tmp_r404_bossflow.py —— 验证 R132-10n 注入 PANEL_JS2 后，BOSS 的**完整相位链**是否仍能走完。

背景：_diag_r280.py 的 A16/A17/A20/A21/A26 五条同时红，现象都是「build/platform/fade 观测帧=0」。
根因怀疑：探针把相位映射成 `({repel:0,rise:1,shake:2,build:3,platform:4,fade:5})[B.ph]`，
而 PANEL_JS2 用 `shrapnel`/`assemble` 取代了产品的 `build` ⇒ 返回 undefined→6；
且 1000 帧窗口（16.67s）装不下「shrapnel 1.8s + assemble ~8s + platform 8s」。

本探针只回答一个问题：**注入之后，产品自己的 platform / fade / 清场还能不能到达？**
不判红绿，只报相位序列。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import dock_center  # noqa: E402
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

FIX_EK = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  var ps=null;
  for(var k=0;k<WHOLE_PRESETS.length;k++){
    var q=WHOLE_PRESETS[k];
    if(q.mem&&q.mem.length===3&&q.mem[0]===HALF
       &&q.mem[1]==='v'&&q.mem[2]==='v'){ps=q;break;}
  }
  if(!ps)return {found:false};
  var Ek=spawnWhole(ps,700,420);
  window.__Ek=Ek;
  return {found:true,isEk:bossIsEk(Ek)};
}"""


def light_on(pg):
    c = dock_center(pg, "v")
    if not c:
        return False
    pg.mouse.click(c[0], c[1], button="right")
    pg.wait_for_timeout(220)
    p = pg.evaluate("""()=>{var it=document.querySelector('#menu [data-act="param"]');
        if(!it||it.classList.contains('hide'))return null;
        var r=it.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];}""")
    if not p:
        return False
    pg.mouse.click(p[0], p[1])
    pg.wait_for_timeout(240)
    n = pg.evaluate("""()=>{for(var i=0;i<paramRows.length;i++){
        if(paramRows[i].spec.key==='vsize'){var r=paramRows[i].nu.getBoundingClientRect();
        return [r.x+r.width/2,r.y+r.height/2];}} return null;}""")
    if not n:
        return False
    pg.mouse.click(n[0], n[1])
    pg.keyboard.press("c")
    pg.wait_for_timeout(160)
    return bool(pg.evaluate("()=>!!(vO&&vO.vLight)"))


def drop_v(pg, tx, ty):
    c = dock_center(pg, "v")
    if not c:
        return False
    pg.mouse.move(c[0], c[1])
    pg.wait_for_timeout(50)
    pg.mouse.down()
    pg.wait_for_timeout(50)
    pg.mouse.move((c[0] + tx) / 2, (c[1] + ty) / 2, steps=16)
    pg.mouse.move(tx, ty, steps=16)
    pg.wait_for_timeout(80)
    pg.mouse.up()
    pg.wait_for_timeout(140)
    return True


def main():
    print("=" * 92)
    print("_tmp_r404_bossflow —— 注入 PANEL_JS2 后 BOSS 完整相位链")
    print("=" * 92)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        print("[setup] %s" % r.build(FIX_EK))
        if not light_on(pg):
            print("FAIL: 光速 v 没开起来")
            return
        e = pg.evaluate("()=>[window.__Ek.x,window.__Ek.y]")
        # ★产品设计：光速 v 前两次会被弹开（落点冒 Error），第三次才接受 ⇒ 必须重投
        ph = None
        for attempt in range(1, 6):
            drop_v(pg, e[0], e[1])
            r.tick(6)
            s = pg.evaluate("()=>({ph:BOSS?BOSS.ph:'__null__',"
                            "err:window.__errTipN||0,"
                            "ekAlive:!!(window.__Ek&&!window.__Ek.dead)})")
            print("[drop %d] ph=%s errTipN=%s ekAlive=%s" % (attempt, s["ph"], s["err"], s["ekAlive"]))
            ph = s["ph"]
            if ph not in ("repel", "__null__"):
                break
        if ph in ("repel", "__null__"):
            print("FAIL: 连续 5 次投放都没能让 BOSS 离开 repel（ph=%s）" % ph)
            return

        # 逐帧记录相位，最多 2600 帧（≈43s）
        seq = []
        for i in range(2600):
            r.tick(1)
            s = pg.evaluate("()=>({ph:BOSS?BOSS.ph:'__null__',"
                            "reveal:BOSS?(BOSS.reveal||0):-1,"
                            "fade:(function(){var m=document.getElementById('bossfade');"
                            "return m?+(m.style.opacity||0):-1})()})")
            seq.append((s["ph"], s["reveal"], s["fade"]))
            if s["ph"] == "__null__":
                break

        # 压缩成「相位:帧数」序列
        runs = []
        for ph, _, _ in seq:
            if runs and runs[-1][0] == ph:
                runs[-1][1] += 1
            else:
                runs.append([ph, 1])
        print("\n[相位序列]  总帧数=%d" % len(seq))
        for ph, n in runs:
            print("   %-12s %5d 帧  (%.1fs)" % (ph, n, n / 60.0))

        seen = [x[0] for x in runs]
        print("\n[判定]")
        print("   到过 shrapnel : %s" % ("shrapnel" in seen))
        print("   到过 assemble : %s" % ("assemble" in seen))
        print("   到过 platform : %s" % ("platform" in seen))
        print("   到过 fade     : %s" % ("fade" in seen))
        print("   最终 BOSS=null: %s" % (seq[-1][0] == "__null__"))
        maxfade = max((x[2] for x in seq), default=-1)
        print("   fade 遮罩峰值 : %s" % maxfade)
        print("   reveal 峰值   : %s" % max((x[1] for x in seq), default=-1))


main()
