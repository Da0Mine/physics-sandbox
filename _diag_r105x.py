# -*- coding: utf-8 -*-
"""_diag_r105x.py —— 逐字重放 `_probe_r102.py` 的 C 组 + D1（**import 它的 JS 常量**，一字不改），
外加仪器：①包装 springDisconnectAtPoint 计数 ②每次点击后读 e0/e1/anc/dblState ③复刻拾取判据。

目的：我的第一次复刻（`_diag_r105w.py`）**双击是成功的**（anc=[None,'B']），而探针在同样的
坐标上失败 ⇒ 差异必在**时序/前置步骤**。本文件把那两点补齐：
  · 前置：完整跑 C1 → C2 → C3（探针 D1 之前确实跑过它们，`C_SETUP` 会清场重建，但 C3 之后
    还留着一根**传送带**在场景里）；
  · 时序：`hp = C_READ.pos` **在 C_STEP 之后立刻读**（无等待），然后两次点击都用这个**陈旧坐标**。

用法：D:/python3.12.1/python.exe _diag_r105x.py [基线.html]
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _probe_r102 as P          # ★逐字复用它的 C_SETUP / C_STEP / C_READ
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R105x 重放 r102 D1 时序（仪器版）   基线 = %s" % HTML)

WRAP = r"""()=>{
  if(window.__dsc0)return 'already';
  window.__dsc0=springDisconnectAtPoint;
  window.__dscCalls=[];
  springDisconnectAtPoint=function(x,y){
    var r;try{r=window.__dsc0(x,y);}catch(e){r='ERR:'+e;}
    window.__dscCalls.push({x:+x.toFixed(2),y:+y.toFixed(2),ret:r});return r;};
  window.__ds=function(){
    var H=window.__R102.H;
    function id(h){return h===window.__R102.A?'A':(h===window.__R102.B?'B':'?');}
    if(!H)return {noHinge:true};
    var dd=[];
    for(var i=0;i<2;i++){var e=H.anc[i]?anyEndPoint(H,i):null;
      dd.push(H.anc[i]?[i,+(Math.hypot(e.x-H.e0.x,e.y-H.e0.y)).toFixed(3)]:null);}
    return {e0:[+H.e0.x.toFixed(3),+H.e0.y.toFixed(3)],
            e1:[+H.e1.x.toFixed(3),+H.e1.y.toFixed(3)],
            anc:[H.anc[0]?id(H.anc[0].B):null,H.anc[1]?id(H.anc[1].B):null],
            cur:(H.cur==null?null:+H.cur.toFixed(3)),
            dbl:{t:dblState.t?Math.round(dblState.t):0,onH:(dblState.body===H),
                 ageMs:dblState.t?Math.round(performance.now()-dblState.t):null},
            grab:grab.kind||null};};
  // 复刻 pointerdown 的拾取循环（不 break，最后匹配者胜）——报每个候选
  window.__pick=function(px,py){
    var out=[],hit=null;
    for(var i=0;i<bodies.length;i++){
      var B=bodies[i],m=false,why='';
      if(B.kind==='W'){m=nearInk(B,px,py);why='nearInk';}
      else if(B.kind==='S'){var dd=segPointDist(B.e0.x,B.e0.y,B.e1.x,B.e1.y,px,py);
        m=dd<SPR_GRAB;why='seg '+dd.toFixed(2);}
      else{var dx=px-B.x,dy=py-B.y,th=B.th||0,c=Math.cos(th),s=Math.sin(th);
        var lx=c*dx+s*dy,ly=-s*dx+c*dy;
        m=Math.abs(lx)<(B.hw||30)+10&&Math.abs(ly)<(B.hh||24)+10;why='aabb';}
      if(m){hit=B;out.push({i:i,k:B.kind||'L',why:why});}
    }
    return {winner:(hit?(hit===window.__R102.H?'HINGE':(hit.kind||'L')):null),matches:out};};
  return 'r105x_ready';}"""


def ds(pg, tag):
    d = pg.evaluate("()=>window.__ds()")
    print("   [%s] e0=%s e1=%s cur=%s anc=%s dbl=%s grab=%s"
          % (tag, d.get("e0"), d.get("e1"), d.get("cur"), d.get("anc"),
             d.get("dbl"), d.get("grab")))
    return d


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        print("TOOLS:", pg.evaluate(WRAP))

        # ---- 逐字重放探针 C 组（C1 → C2 → C3）----
        print("\n【重放 C 组】")
        pg.evaluate(P.CLEAR) if hasattr(P, "CLEAR") else None
        st = pg.evaluate(P.C_SETUP, dict(ax=500, ay=400, ah=30, bx=700, by=400, bh=30))
        r1 = pg.evaluate(P.C_STEP, dict(onto="A"))
        print("   C1:", r1)
        r2 = pg.evaluate(P.C_STEP, dict(onto="B"))
        print("   C2:", r2)
        pg.evaluate(P.C_SETUP, dict(ax=500, ay=400, ah=30, bx=700, by=400, bh=30))
        r3 = pg.evaluate(P.C_STEP, dict(onto="belt"))
        print("   C3:", r3)

        # ---- 逐字重放 D1（含「立刻读 hp」这条时序）----
        print("\n【重放 D1】")
        pg.evaluate(P.C_SETUP, dict(ax=500, ay=400, ah=30, bx=700, by=400, bh=30))
        pg.evaluate(P.C_STEP, dict(onto="A"))
        pg.evaluate(P.C_STEP, dict(onto="B"))
        hp = pg.evaluate(P.C_READ)["pos"]
        print("   hp（立即读，未等待）= %s" % hp)
        ds(pg, "点击前（立刻）")
        print("   pick(hp) =", json.dumps(pg.evaluate("(a)=>window.__pick(a[0],a[1])", hp),
                                        ensure_ascii=False))

        pg.mouse.move(hp[0], hp[1]); pg.mouse.down(); pg.mouse.up()
        pg.wait_for_timeout(120)
        ds(pg, "第1次点击后")

        pg.mouse.move(hp[0], hp[1]); pg.mouse.down(); pg.mouse.up()
        pg.wait_for_timeout(400)
        fin = ds(pg, "第2次点击后")
        print("   解除调用记录:", json.dumps(pg.evaluate("()=>window.__dscCalls"),
                                       ensure_ascii=False))
        after = pg.evaluate(P.C_READ)
        print("   探针 C_READ 末读数:", after)
        print("   pick(hp) 末:", json.dumps(pg.evaluate("(a)=>window.__pick(a[0],a[1])", hp),
                                        ensure_ascii=False))

        s.chk("X1 重放是否复现探针的失败（D1 判据：至少一端为 'null'）",
              (after["anc0"] == "null") + (after["anc1"] == "null") >= 1, str(after))
        s.chk("X2 仪器：解除函数被调用过吗",
              len(pg.evaluate("()=>window.__dscCalls")) > 0,
              "次数=%d" % len(pg.evaluate("()=>window.__dscCalls")))
        s.chk("Z9 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))

    print("\nDIAG_R105X_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
