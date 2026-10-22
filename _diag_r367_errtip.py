# -*- coding: utf-8 -*-
"""_diag_r367_errtip.py —— R132-9u 守卫：光速 v 前两次被弹开时落点冒 `Error`。

## 用户原话（2026-10-02 晚）
> 「那个调成光速的 v 放到 mv²/2 上不是也会被弹开两次吗，**前两次弹开时也要冒出 error**」

## 判据（真实链路：面板 v 调成光速 → 真鼠标拖到 ½mv² 上）
  E1 第 1 次被弹开 ⇒ 落点冒出 `Error`（`window.__errTipN` 0→≥1）
  E2 第 2 次被弹开 ⇒ 也冒出 `Error`
  E3 第 3 次（融合成功）⇒ **不**冒 Error

★文案**恰好**是 `Error`（沿用 R132-9b 对 `vLightReject` 的口径：不加前缀竖条、不加原因）。
★设置面板里的「BOSS 振幅输入框」随用户改口作废（已从产品撤除）⇒ 振幅改由独立调参页
  `boss_tune.html` 调，本守卫不再管那一段。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import dock_center  # noqa: E402
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

OK, F = [], []


def chk(name, cond, info=""):
    print(("  OK   " if cond else "  FAIL ") + name + (("  " + info) if info else ""))
    (OK if cond else F).append(name)


FIX_EK = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  var ps=null;
  for(var k=0;k<WHOLE_PRESETS.length;k++){var q=WHOLE_PRESETS[k];
    if(q.mem&&q.mem.length===3&&q.mem[0]===HALF&&q.mem[1]==='v'&&q.mem[2]==='v'){ps=q;break;}}
  if(!ps)return {found:false};
  window.__Ek=spawnWhole(ps,700,420);
  return {found:true,isEk:bossIsEk(window.__Ek)};}"""


def light_on(pg):
    c = dock_center(pg, "v")
    if not c:
        return False
    pg.mouse.click(c[0], c[1], button="right")
    pg.wait_for_timeout(200)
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


def drop_light_v(pg, r):
    p2 = pg.evaluate("()=>[window.__Ek.x,window.__Ek.y]")
    c = dock_center(pg, "v")
    pg.mouse.move(c[0], c[1])
    pg.wait_for_timeout(50)
    pg.mouse.down()
    pg.wait_for_timeout(50)
    pg.mouse.move((c[0] + p2[0]) / 2, (c[1] + p2[1]) / 2, steps=16)
    pg.mouse.move(p2[0], p2[1], steps=16)
    pg.wait_for_timeout(80)
    pg.mouse.up()
    pg.wait_for_timeout(160)
    r.tick(6)
    return pg.evaluate("()=>({ph:BOSS?BOSS.ph:null,n:BOSS?BOSS.n:0,err:window.__errTipN||0,"
                      "tip:(document.querySelector('.errtip')||{}).textContent||null})")


def main():
    print("=" * 100)
    print("_diag_r367_errtip —— R132-9u：光速 v 前两次被弹开时落点冒 Error")
    print("=" * 100)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        print("[setup] %s" % r.build(FIX_EK))
        if not light_on(pg):
            chk("E* 光速 v 链路可用（BOSS 触发前提）", False, "未能把面板 v 调成光速态")
        else:
            pg.mouse.click(420, 800)
            pg.wait_for_timeout(160)
            pg.evaluate("()=>{window.__errTipN=0;return 1;}")
            s1 = drop_light_v(pg, r)
            chk("E1 第 1 次被弹开 ⇒ 落点冒出 `Error`（errTip 计数 0→%d）" % s1["err"],
                s1["err"] >= 1 and s1["n"] == 1,
                "BOSS.n=%s ph=%s 文案=%r" % (s1["n"], s1["ph"], s1["tip"]))
            s2 = drop_light_v(pg, r)
            chk("E2 第 2 次被弹开 ⇒ 也冒出 `Error`（计数 %d）" % s2["err"],
                s2["err"] > s1["err"] and s2["n"] == 2, "BOSS.n=%s" % s2["n"])
            s3 = drop_light_v(pg, r)
            chk("E3 第 3 次（融合）⇒ **不**冒 Error（计数应停在 %d）" % s2["err"],
                s3["err"] == s2["err"], "计数=%s  ph=%s" % (s3["err"], s3["ph"]))
    print("-" * 100)
    print("小计：OK=%d  FAIL=%d" % (len(OK), len(F)))
    if F:
        print("失败项：" + repr(F))
    print("R367_ALL_OK: %s" % (len(F) == 0))
    print("DIAG_R367_DONE")


main()
