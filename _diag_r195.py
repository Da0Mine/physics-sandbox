# -*- coding: utf-8 -*-
"""_diag_r195.py —— r103 G3「C 未被直锚到杆」的**真鼠标**复现与时刻追踪。

_diag_r194.py 里我用「直接调产品入口」的方式解除销点，没找到入口函数 ⇒ 什么也没发生
⇒ anc[0] 全程 false（未复现）。这份改用**真鼠标双击**（与 _probe_r103.py 完全相同的
grab_obj/dblclick 序列），并在每一步后读一次 R.anc，把「谁在什么时候把杆端锚到 C」钉死。

要区分两种可能：
  ① **期望行为**：双击解除铰链后，杆的自由端正好贴在 C 的上表面 ⇒ 下一帧 `rodTryAnchor(R)`
     按常规把端点吸附锚上。此时 `R.anc[0]=C` 是**一条新约束**，不是"松手即直锚"的过约束。
  ② **真回归**：铰链还在（anc 未清）时就把 R 直锚到 C ⇒ 铰链 + 直锚 = 过约束（B1 要抓的）。
     判据：读 `R.anc[0]` 变 true 的那一刻，`H.anc` 是否**还**是两端俱全。

用法： /d/python3.12.1/python.exe -u _diag_r195.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
print("=" * 116)
print("r103 G3 真鼠标复现与时刻追踪   基线 = %s" % HTML)
print("=" * 116)

B_SETUP = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];if(!b.dead)try{killBody(b);}catch(e){}}
  window.__R103={};
  if(typeof ensureMatter==='function')ensureMatter();
  function box(x,y,h){return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                        {shape:'poly',closed:true});}
  var A=box(cfg.ax,cfg.ay,cfg.ah);A.fixed=true;
  Matter.Body.setStatic(A.mb,true);Matter.Sleeping.set(A.mb,false);
  var R=makeRod(cfg.ax,cfg.ay+cfg.ah+cfg.len/2,0,0);
  if(typeof setRodLen==='function')setRodLen(R,cfg.len,false);
  R.th=Math.PI/2;refresh(R);rodTryAnchor(R);
  var jy=cfg.ay+cfg.ah+cfg.len;
  var H=makeHinge(cfg.ax,jy);
  H.e0.x=cfg.ax;H.e0.y=jy;H.e1.x=cfg.ax;H.e1.y=jy;refreshSpringGeom(H);
  springTryAnchor(H);
  var C=box(cfg.cx,cfg.cy,cfg.ch);
  Matter.Sleeping.set(C.mb,false);
  var q=hostClosestPoint(C,H.e0.x,H.e0.y);
  var i2=(H.anc[0]?1:0);
  var px=q?q.x:H.e0.x,py=q?q.y:H.e0.y;
  if(i2===0){H.e0.x=px;H.e0.y=py;}else{H.e1.x=px;H.e1.y=py;}
  refreshSpringGeom(H);springTryAnchor(H);
  window.__R103.R=R;window.__R103.H=H;window.__R103.A=A;window.__R103.C=C;
  function id(h){return h===A?'A':(h===C?'C':(h===R?'R':(h?'?':'null')));}
  return {rodAnc0:!!R.anc[0],rodAnc1:!!R.anc[1],
          hAnc0:H.anc[0]?id(H.anc[0].B):null,hAnc1:H.anc[1]?id(H.anc[1].B):null,
          pin:[Math.round(H.e0.x),Math.round(H.e0.y)],
          C_top:cfg.cy-cfg.ch};}"""

# 每当 rodTryAnchor 被调用且 R.anc[0] 由 false→true，记下当时的 H.anc 状态
WATCH = r"""()=>{
  if(window.__r195)return window.__r195;
  window.__r195={events:[],calls:0};
  var orig=rodTryAnchor;
  window.rodTryAnchor=rodTryAnchor=function(B){
    var W=window.__R103;if(!B||!W||B!==W.R){return orig(B);}
    var before={r0:!!B.anc[0],r1:!!B.anc[1],h0:!!W.H.anc[0],h1:!!W.H.anc[1],
                hb0:W.H.anc[0]?(W.H.anc[0].B===W.C?'C':(W.H.anc[0].B===W.R?'R':'?')):null,
                hb1:W.H.anc[1]?(W.H.anc[1].B===W.C?'C':(W.H.anc[1].B===W.R?'R':'?')):null};
    window.__r195.calls++;
    var r=orig(B);
    var after={r0:!!B.anc[0],r1:!!B.anc[1],h0:!!W.H.anc[0],h1:!!W.H.anc[1]};
    if(!before.r0&&after.r0){
      window.__r195.events.push({call:window.__r195.calls,before:before,after:after,
        hinge_intact_at_write:(before.h0&&before.h1),
        host_of_anc0:(B.anc[0]&&B.anc[0].B===W.C)?'C':((B.anc[0]&&B.anc[0].B===W.A)?'A':'?')});
    }
    return r;};return window.__r195;}"""

STATE = r"""()=>{var W=window.__R103,R=W.R,H=W.H,C=W.C;
  function id(h){return h===W.A?'A':(h===C?'C':(h===R?'R':(h?'?':'null')));}
  var e0=rodEndWorld(R,0),e1=rodEndWorld(R,1);
  return {rodAnc0:!!R.anc[0],rodAnc1:!!R.anc[1],
          rodAnc0_host:(R.anc[0]&&R.anc[0].B)?id(R.anc[0].B):null,
          hAnc0:H.anc[0]?id(H.anc[0].B):null,hAnc1:H.anc[1]?id(H.anc[1].B):null,
          e0:[Math.round(e0.x),Math.round(e0.y)],e1:[Math.round(e1.x),Math.round(e1.y)],
          C_top:C.y-C.hh, d_e0_Ctop:+(e0.y-(C.y-C.hh)).toFixed(1),
          d_e0_C:+(Math.hypot(e0.x-C.x,e0.y-C.y)).toFixed(1),
          Cx:+C.x.toFixed(1),Cy:+C.y.toFixed(1),cxOK:+(C.y-C.hh).toFixed(1)};}"""


def grab_obj(pg, x, y, objexpr, tries=4):
    for _ in range(tries):
        pg.mouse.move(x, y)
        pg.mouse.down()
        pg.wait_for_timeout(80)
        if pg.evaluate("()=>!!(%s)" % objexpr):
            return True
        pg.mouse.up()
        pg.wait_for_timeout(250)
        x += 2
    return False


def dblclick(pg, x, y, objexpr):
    ok1 = grab_obj(pg, x, y, objexpr)
    if not ok1:
        pg.mouse.up()
        return False
    pg.mouse.up()
    pg.wait_for_timeout(120)
    ok2 = grab_obj(pg, x, y, objexpr, tries=2)
    pg.mouse.up()
    pg.wait_for_timeout(300)
    return ok1 and ok2


def main():
    with Suite(viewport=(1400, 900), html=HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        st = pg.evaluate(B_SETUP, dict(ax=500, ay=250, ah=28, len=150, cx=500, cy=520, ch=26))
        print("\n【夹具】%s" % st)
        pg.evaluate(WATCH)
        pg.wait_for_timeout(2500)

        print("\n[t=静置 2.5s] %s" % pg.evaluate(STATE))
        pin = pg.evaluate("()=>{var H=window.__R103.H;return {x:Math.round(H.e0.x),y:Math.round(H.e0.y)};}")
        print("  销点 (真鼠标按下点) = %s" % pin)
        print("  按下点相对 C 上表面 = %.1fpx（C 上表面 y=%s）"
              % (pin["y"] - (520 - 26), 520 - 26))

        ok = dblclick(pg, pin["x"], pin["y"],
                      "grab.kind==='body'&&grab.obj===window.__R103.C")
        print("\n【双击送达】%s" % ok)
        print("[双击刚结束] %s" % pg.evaluate(STATE))
        pg.wait_for_timeout(600)
        print("[+0.6s]      %s" % pg.evaluate(STATE))
        pg.wait_for_timeout(1500)
        print("[+2.1s]      %s" % pg.evaluate(STATE))

        w = pg.evaluate("()=>window.__r195")
        print("\n【rodTryAnchor 写入事件】calls=%s  事件数=%s" % (w["calls"], len(w["events"])))
        for e in w["events"][:8]:
            print("   · call#%s  写入前 R=%s/%s H=%s/%s → 写入后 R=%s/%s H=%s/%s"
                  % (e["call"], e["before"]["r0"], e["before"]["r1"],
                     e["before"]["h0"], e["before"]["h1"],
                     e["after"]["r0"], e["after"]["r1"],
                     e["after"]["h0"], e["after"]["h1"]))
            print("     ★写入瞬间铰链两端俱全 = %s   被锚宿主 = %s"
                  % (e["hinge_intact_at_write"], e["host_of_anc0"]))

        print("\n" + "-" * 116)
        fin = pg.evaluate(STATE)
        if not fin["rodAnc0"]:
            print("结论：本次未复现（rodAnc0 仍 false）—— 该判据是时序敏感的。")
        elif any(e["hinge_intact_at_write"] for e in w["events"]):
            print("结论：**真回归** —— 写入 `R.anc[0]` 的那一刻铰链两端**俱全** ⇒ 铰链+直锚=过约束。")
        else:
            print("结论：**时序敏感但语义正确** —— `R.anc[0]` 是在铰链**已解除之后**才被设上的"
                  "（写入瞬间 h0/h1 至少一端已空）⇒ 不是 B1 要抓的『铰链+直锚』过约束。")
            print("      ★但探针的判据 `end['rodAnc0'] is False` 仍然把这条**合法的新约束**判成红：")
            print("        G3 的意图是「解除铰链后不许**同时**存在直锚」，而不是「杆端永远不许被锚」。")
        errs = s.pageerrors
        print("[页内错误] %s" % (errs if errs else "无"))
    print("=" * 116)


main()
