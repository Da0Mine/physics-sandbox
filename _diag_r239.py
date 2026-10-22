# -*- coding: utf-8 -*-
"""_diag_r239.py —— **混合链**验证（杆与绳混连，用户原话两种拓扑交叉）。

用户原话给的是两条纯链（全杆 / 全绳），但真实使用里必然出现混合：
  拓扑 X：**墙 W —绳1— 物 A —杆2— 物 B**，拖 **杆2**  ⇒ 量 **绳1**（应变长/脱钩）
  拓扑 Y：**墙 W —杆1— 物 A —绳2— 物 B**，拖 **绳2**  ⇒ 量 **杆1**（应变长/脱钩）

R131-63e/f 的修复分别是两条独立通道：
  · 杆链 ⇒ `rodDragPinChain`（被拖侧位移分配 + 宿主入队 BFS）
  · 绳   ⇒ `springPinHostsToOtherAnchors`（springMoveRig 末尾 + stepSprings 末尾全场收口）
混合链恰好检验**两条通道会不会互相追打**（本项目最常见的失败模式）。

判据（与 r232 同口径）：两端锚点真实距离 vs 标称长度、端残差、锚存活。
用法： /d/python3.12.1/python.exe -u _diag_r239.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

# 可选：python _diag_r239.py <index.html>  （对比历史备份用）
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

PRE = r"""
  window.__clean=function(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
    ensureMatter();TIME_SCALE=1;PHYS_MODE='uni';GRAV=0;
    if(typeof grab!=='undefined'&&grab){grab.kind=null;grab.obj=null;}
    window.__ptrDown=false;};
  window.__box=function(cx,cy,hw,hh){
    var K=mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                     {shape:'poly',closed:true});
    if(K&&K.mb)Matter.Sleeping.set(K.mb,false);
    return K;};
  window.__rod=function(ax,ay,bx,by){
    var r=makeRod((ax+bx)/2,(ay+by)/2);
    rodPlaceEnds(r,ax,ay,bx,by,true);rodTryAnchor(r);return r;};
  /* 绳：直接写 anc（照 _diag_r176 的验证过写法），返回绳 */
  window.__ropeTo=function(ax,ay,bx,by,h0,h1){
    var S=makeRope(ax,ay,bx,by);
    S.anc=[{B:h0},{B:h1}];
    springAnchorOffset(S,0);springAnchorOffset(S,1);
    return S;};
  window.__arr=function(L){
    var o=[];
    for(var i=0;i<2;i++){
      var p=springAnchoredWorld(L,i);
      o.push(p?[+p.x.toFixed(3),+p.y.toFixed(3)]:null);}
    return o;};
  window.__gap=function(L){
    var w0=springAnchoredWorld(L,0),w1=springAnchoredWorld(L,1);
    return (w0&&w1)?+Math.hypot(w1.x-w0.x,w1.y-w0.y).toFixed(3):null;};
  window.__res=function(L){
    var o=[];
    for(var i=0;i<2;i++){
      var e=(L.kind==='T')?rodEndWorld(L,i):((i?L.e1:L.e0));
      var a=springAnchoredWorld(L,i);
      o.push(a?+Math.hypot(e.x-a.x,e.y-a.y).toFixed(4):null);}
    return o;};
"""

# 拓扑 X：W(固定) —绳1(170)— A —杆2(170)— B    拖杆2
X = r"""
  window.__clean();
  var W=window.__box(180,400,20,80);W.fixed=true;
  if(W.mb){Matter.Body.setStatic(W.mb,true);Matter.Sleeping.set(W.mb,false);}
  var A=window.__box(400,400,30,30),B=window.__box(570,400,30,30);
  window.__W=W;window.__A=A;window.__B=B;
  var r1=window.__ropeTo(200,400,370,400,W,A);     /* 绳1：W —A */
  var r2=window.__rod(430,400,600,400);            /* 杆2：A —B */
  window.__r1=r1;window.__r2=r2;
  window.__l1=r1.len;window.__l2=r2._rodL;
"""

# 拓扑 Y：W(固定) —杆1(170)— A —绳2(170)— B    拖绳2
Y = r"""
  window.__clean();
  var W=window.__box(180,400,20,80);W.fixed=true;
  if(W.mb){Matter.Body.setStatic(W.mb,true);Matter.Sleeping.set(W.mb,false);}
  var A=window.__box(400,400,30,30),B=window.__box(570,400,30,30);
  window.__W=W;window.__A=A;window.__B=B;
  var r1=window.__rod(200,400,370,400);            /* 杆1：W —A */
  var r2=window.__ropeTo(430,400,600,400,A,B);     /* 绳2：A —B */
  window.__r1=r1;window.__r2=r2;
  window.__l1=r1._rodL;window.__l2=r2.len;
"""

SAMP = r"""()=>{
  var r1=window.__r1,r2=window.__r2,A=window.__A,B=window.__B;
  var G=grab.obj;
  return {gap1:window.__gap(r1),gap2:window.__gap(r2),
          res1:window.__res(r1),res2:window.__res(r2),
          l1:window.__l1,l2:window.__l2,
          a1:[!!(r1.anc&&r1.anc[0]),!!(r1.anc&&r1.anc[1])],
          a2:[!!(r2.anc&&r2.anc[0]),!!(r2.anc&&r2.anc[1])],
          A:[+A.x.toFixed(3),+A.y.toFixed(3)],B:[+B.x.toFixed(3),+B.y.toFixed(3)],
          ptr:[+pointer.x.toFixed(3),+pointer.y.toFixed(3)],
          Gpos:G?[+G.x.toFixed(3),+G.y.toFixed(3)]:null,
          gx:+((grab.gx!=null?grab.gx:0)).toFixed(3),gy:+((grab.gy!=null?grab.gy:0)).toFixed(3),
          gk:grab.kind||null};}"""

DOWN = r"""([x,y])=>{var el=document.elementFromPoint(x,y)||document.body;
        el.dispatchEvent(new PointerEvent('pointerdown',
          {clientX:x,clientY:y,pointerType:'mouse',button:0,bubbles:true,cancelable:true,isPrimary:true}));
        return {k:grab.kind,o:(grab.obj&&grab.obj.kind)||null};}"""


def arm(scene, label, who, dx, dy, frames):
    with Rig(html=HTML) as r:
        pg = r.page
        pg.evaluate("()=>{" + PRE + scene + "window.__SAMP_SRC=" + repr(SAMP) + ";}")
        pg.evaluate("()=>window.__tick(60)")
        g1 = pg.evaluate("()=>window.__gap(window.__r1)")
        g2 = pg.evaluate("()=>window.__gap(window.__r2)")
        l1 = pg.evaluate("()=>window.__l1")
        l2 = pg.evaluate("()=>window.__l2")
        a1 = pg.evaluate("()=>[!!window.__r1.anc[0],!!window.__r1.anc[1]]")
        a2 = pg.evaluate("()=>[!!window.__r2.anc[0],!!window.__r2.anc[1]]")
        print("\n=== %s ===" % label)
        print("   夹具 anc1=%s anc2=%s" % (a1, a2))
        ok = (abs(g1 - l1) < 0.5) and (abs(g2 - l2) < 0.5)
        print("   夹具自证 绷直: 元件1 %s≈%s / 元件2 %s≈%s  %s"
              % (g1, l1, g2, l2, "OK" if ok else "⚠ 未绷直 ⇒ vacuous"))
        if not ok:
            return
        if who is None:
            pg.evaluate("()=>{window.__sampler=eval('('+window.__SAMP_SRC+')');"
                        "window.__rec=[];window.__recOn=true;window.__tick(240);"
                        "window.__recOn=false;}")
            d = pg.evaluate("()=>window.__rec")
            if not d:
                print("   ⚠ 负对照无采样 —— vacuous")
                return
            r1s = [max(t["res1"][0] or 0, t["res1"][1] or 0) for t in d]
            r2s = [max(t["res2"][0] or 0, t["res2"][1] or 0) for t in d]
            print("   负对照: res1 max=%.4f res2 max=%.4f gap1 区间=%.4f gap2 区间=%.4f"
                  % (max(r1s), max(r2s),
                     max(t["gap1"] for t in d) - min(t["gap1"] for t in d),
                     max(t["gap2"] for t in d) - min(t["gap2"] for t in d)))
            return
        pres = pg.evaluate("()=>[Math.round(window.__%s.x),Math.round(window.__%s.y)]" % (who, who))
        pg.evaluate("(s)=>{window.__sampler=eval('('+s+')');}", SAMP)
        g = pg.evaluate(DOWN, pres)
        print("   按下 @%s → grab.kind=%s obj.kind=%s" % (pres, g["k"], g["o"]))
        if g["k"] != "body":
            print("   ⚠ 按下没抓到 —— vacuous")
            return
        pg.evaluate("()=>window.__tick(2)")
        pg.evaluate("()=>{window.__rec=[];window.__recOn=true;}")
        pg.evaluate("""([tx,ty,n])=>{var x0=pointer.x,y0=pointer.y;
             for(var i=1;i<=n;i++){
               document.dispatchEvent(new PointerEvent('pointermove',
                 {clientX:x0+(tx-x0)*i/n,clientY:y0+(ty-y0)*i/n,pointerType:'mouse',
                  bubbles:true,cancelable:true,isPrimary:true}));
               window.__tick(1);} return 1;}""", [pres[0] + dx, pres[1] + dy, frames])
        pg.evaluate("()=>window.__tick(120)")
        pg.evaluate("()=>{window.__recOn=false;}")
        d = pg.evaluate("()=>window.__rec")
        res1 = [max(t["res1"][0] or 0, t["res1"][1] or 0) for t in d]
        res2 = [max(t["res2"][0] or 0, t["res2"][1] or 0) for t in d]
        g1 = [t["gap1"] for t in d if t["gap1"] is not None]
        g2 = [t["gap2"] for t in d if t["gap2"] is not None]
        tail = max(20, len(d) // 5)
        print("   ★元件1 端残差 max=%.4f（末窗 %.4f）｜ 锚距 全程 %s..%s ｜ 末窗 %s..%s（标称 %s）"
              % (max(res1), max(res1[-tail:]), min(g1), max(g1),
                 min(g1[-tail:]), max(g1[-tail:]), l1))
        print("   ★元件2 端残差 max=%.4f（末窗 %.4f）｜ 锚距 全程 %s..%s ｜ 末窗 %s..%s（标称 %s）"
              % (max(res2), max(res2[-tail:]), min(g2), max(g2),
                 min(g2[-tail:]), max(g2[-tail:]), l2))
        print("   锚存活 末: 元件1=%s 元件2=%s" % (d[-1]["a1"], d[-1]["a2"]))
        offs = []
        for t in d:
            if t["Gpos"] is None:
                continue
            offs.append((((t["Gpos"][0] + t["gx"]) - t["ptr"][0]) ** 2
                         + ((t["Gpos"][1] + t["gy"]) - t["ptr"][1]) ** 2) ** .5)
        print("   跟手偏移 max=%.3f px ｜ 末 A=%s B=%s"
              % (max(offs) if offs else -1, d[-1]["A"], d[-1]["B"]))
        err = pg.evaluate("()=>window.__rig.err")
        if err:
            print("   ⚠ %s" % str(err)[:200])


def main():
    print("=" * 120)
    print("_diag_r239 —— 混合链（杆+绳）验证：R131-63e 与 R131-63f 两条通道会不会互相追打")
    print("=" * 120)
    arm(X, "X1 墙—绳1—A—杆2—B  拖杆2(+150,-150) ⇒ 量绳1", "r2", 150, -150, 60)
    arm(X, "X2 墙—绳1—A—杆2—B  拖杆2 超长(+400,0) ⇒ 量绳1", "r2", 400, 0, 60)
    arm(X, "X3 墙—绳1—A—杆2—B  拖物B(+150,-150)", "B", 150, -150, 60)
    arm(X, "X0 墙—绳1—A—杆2—B  负对照（不动）", None, 0, 0, 0)
    arm(Y, "Y1 墙—杆1—A—绳2—B  拖绳2(+150,-150) ⇒ 量杆1", "r2", 150, -150, 60)
    arm(Y, "Y2 墙—杆1—A—绳2—B  拖绳2 超长(+400,0) ⇒ 量杆1", "r2", 400, 0, 60)
    arm(Y, "Y3 墙—杆1—A—绳2—B  拖物B(+150,-150)", "B", 150, -150, 60)
    print("\nDIAG_R239_DONE")


main()
