# -*- coding: utf-8 -*-
"""_diag_r106e.py —— 用户清单第 2 项：**拖杆时杆端脱离静态宿主（脱钩）**。

用户原话（前几轮）：「拖杆脱钩」「松手才回弹」。机制（读码已定位，本探针负责量它）：
  · `rodDragPinHosts`（**逐子步**）只把**非铁砧**宿主搬到「锚点正好落在杆端」；
    静态端 `if(hostIsAnvil(h))continue;` ⇒ **静态宿主永远不动**，而杆被指针整体带走
    ⇒ 静态端的杆端离开锚点（= 脱钩）。
  · `rodSyncAnchors`（**每帧**，在 stepSprings 里）会把杆端投影回锚点 —— 但它比子步慢一拍，
    且拖动期它的「双端」分支可能把**可动宿主**也搬回来 ⇒ 两个写入者互相追打。
本探针量三件事（全是产物）：
  ① **拖动期**：静态端的杆端到锚点的距离（脱钩量），取停顿窗的**中位数**（相位无关，见 R104-7）
  ② **拖动期**：杆长是否守恒（|L − len|）
  ③ **松手后**：杆端是否回到锚点上（回弹量）
夹具：A = 静态方框（铁砧），B = 自由方块，杆两端各锚一个；真鼠标抓杆中点后**提升并停住 2s**。

用法：D:/python3.12.1/python.exe _diag_r106e.py [基线.html]
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R106e 拖杆脱钩体检   基线 = %s" % HTML)

TOOLS = r"""()=>{
  window.__mkbox=function(cx,cy,h,fixed){
    var B=mkBoundary([[cx-h,cy-h],[cx+h,cy-h],[cx+h,cy+h],[cx-h,cy+h]],
                     {shape:'poly',closed:true});
    if(fixed){B.fixed=true;if(B.mb)Matter.Body.setStatic(B.mb,true);}
    return B;};
  window.__clear=function(){
    for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
    window.__A=null;window.__B=null;window.__R=null;
    return bodies.length;};
  /* A 静态（铁砧）在上、B 自由在下，杆竖着两端各锚一个 */
  window.__fixt=function(){
    window.__clear();ensureMatter();
    var A=window.__mkbox(700,220,30,true);
    var B=window.__mkbox(700,470,30,false);
    var R=makeRod(700,345,0,0);
    setRodLen(R,200,false);
    R.x=700;R.y=345;R.th=Math.PI/2;R.vx=0;R.vy=0;R.om=0;
    refresh(R);
    rodTryAnchor(R);
    window.__A=A;window.__B=B;window.__R=R;
    return {len:R.len,anc:[!!R.anc[0],!!R.anc[1]],
            e0:[+rodEndWorld(R,0).x.toFixed(1),+rodEndWorld(R,0).y.toFixed(1)],
            e1:[+rodEndWorld(R,1).x.toFixed(1),+rodEndWorld(R,1).y.toFixed(1)],
            Ay:A.y,By:B.y,isStaticA:!!(A.mb&&A.mb.isStatic)};};
  /* 逐帧：两个杆端到各自锚点的距离 + 杆长 + 宿主位姿 */
  window.__probe=function(){
    var R=window.__R,A=window.__A,B=window.__B;
    if(!R)return {t:0};
    var out={t:1};
    for(var i=0;i<2;i++){
      var q=rodEndWorld(R,i),w=springAnchoredWorld(R,i);
      out['d'+i]=w?+Math.hypot(q.x-w.x,q.y-w.y).toFixed(2):null;
      out['a'+i]=!!(R.anc&&R.anc[i]);
    }
    var e0=rodEndWorld(R,0),e1=rodEndWorld(R,1);
    out.L=+Math.hypot(e1.x-e0.x,e1.y-e0.y).toFixed(2);
    out.len=+(R.len||0).toFixed(2);
    out.Ry=+R.y.toFixed(2);out.Rth=+(R.th||0).toFixed(3);
    out.Ay=A?+A.y.toFixed(2):null;out.By=B?+B.y.toFixed(2):null;
    return out;};
  window.__arm=function(){window.__S=[];window.__on=true;return 1;};
  window.__unarm=function(){window.__on=false;return (window.__S||[]).length;};
  window.__rows=function(){return window.__S||[];};
  window.__watch=function(){window.__S=[];window.__on=true;
    function tick(){if(!window.__on)return;var r=null;
      try{r=window.__probe();}catch(e){r={err:String(e)};}
      window.__S.push(r);requestAnimationFrame(tick);}
    requestAnimationFrame(tick);return 1;};
  window.__grabState=function(){return (typeof grab!=='undefined'&&grab)?
    {kind:grab.kind,obj:(grab.obj&&grab.obj.kind)||null}:null;};
  window.__mid=function(){var R=window.__R;
    var e0=rodEndWorld(R,0),e1=rodEndWorld(R,1);
    return [(e0.x+e1.x)/2,(e0.y+e1.y)/2];};
  window.__ends=function(){var R=window.__R;
    var e0=rodEndWorld(R,0),e1=rodEndWorld(R,1),w0=springAnchoredWorld(R,0),w1=springAnchoredWorld(R,1);
    return {e0:[+e0.x.toFixed(2),+e0.y.toFixed(2)],e1:[+e1.x.toFixed(2),+e1.y.toFixed(2)],
            w0:w0?[+w0.x.toFixed(2),+w0.y.toFixed(2)]:null,
            w1:w1?[+w1.x.toFixed(2),+w1.y.toFixed(2)]:null,
            d0:w0?+Math.hypot(e0.x-w0.x,e0.y-w0.y).toFixed(2):null,
            d1:w1?+Math.hypot(e1.x-w1.x,e1.y-w1.y).toFixed(2):null};};
  return 'r106e_ready';}"""


def rows(pg):
    return pg.evaluate("()=>window.__rows()")


def med(v):
    v = sorted(v)
    n = len(v)
    if not n:
        return None
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2


def col(rs, key):
    return [r.get(key) for r in rs if isinstance(r, dict) and r.get(key) is not None]


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate(TOOLS)
        pg.evaluate("()=>{ensureMatter();return 1;}")
        print("\n" + "=" * 70)
        print("夹具：A 静态（铁砧）+ B 自由 + 竖杆两端各锚一个；真鼠标抓杆中点 → 提升 → 停住 2s")
        print("=" * 70)
        f = pg.evaluate("()=>window.__fixt()")
        print("  夹具:", json.dumps(f, ensure_ascii=False))
        s.chk("E1a 夹具自证：杆两端都锚上了", f["anc"][0] and f["anc"][1], str(f["anc"]))
        s.chk("E1b 夹具自证：A 确实是静态铁砧", f["isStaticA"], str(f["isStaticA"]))
        # 静置一拍拿「没拖之前」的基准
        pg.evaluate("()=>window.__watch()")
        pg.wait_for_timeout(700)
        base = rows(pg)
        pg.evaluate("()=>window.__unarm()")
        b0, b1 = med(col(base, "d0")), med(col(base, "d1"))
        bL = med(col(base, "L"))
        print("  静置基准：端0 残差=%.2f  端1 残差=%.2f  杆长=%.2f（len=%.2f）" % (b0, b1, bL, f["len"]))
        s.chk("E1c 静置时两端都在锚点上（中位残差 ≤2px）", b0 is not None and b1 is not None
              and b0 <= 2.0 and b1 <= 2.0, "d0=%.2f d1=%.2f" % (b0, b1))
        # ---- 拖动：抓杆中点，提升 160px，停住 2s ----
        pg.evaluate("()=>window.__arm()")
        pg.evaluate("()=>window.__watch()")
        mid = pg.evaluate("()=>window.__mid()")
        pg.mouse.move(mid[0], mid[1])
        pg.wait_for_timeout(60)
        pg.mouse.down()
        pg.wait_for_timeout(60)
        gs = pg.evaluate("()=>window.__grabState()")
        print("  pointerdown 后 grab =", gs)
        s.chk("E1d 夹具自证：抓到的是杆（kind=body/T）",
              gs and gs.get("kind") == "body" and gs.get("obj") == "T", str(gs))
        pcur = pg.evaluate("()=>({x:pointer.x,y:pointer.y})")
        for i in range(1, 8):
            pg.mouse.move(pcur["x"], pcur["y"] - 160 * i / 7)
            pg.wait_for_timeout(25)
        pg.wait_for_timeout(120)
        pg.wait_for_timeout(2000)          # ★停住不动 2s
        rs = rows(pg)
        pg.evaluate("()=>window.__unarm()")
        drag = pg.evaluate("()=>window.__ends()")
        print("  拖动末态端点:", json.dumps(drag, ensure_ascii=False))
        n = len(rs)
        half = rs[n // 2:]
        hd0, hd1 = med(col(half, "d0")), med(col(half, "d1"))
        hL = med(col(half, "L"))
        print("  ★拖动停顿窗（中位）：端0 残差=%s  端1 残差=%s  杆长=%s" % (hd0, hd1, hL))
        print("    （杆长与 len 的差 = %s）" % (None if hL is None else round(abs(hL - f["len"]), 2)))
        s.chk("E2 ★拖动期两端都没脱钩（停顿窗中位残差 ≤3px）",
              hd0 is not None and hd1 is not None and hd0 <= 3.0 and hd1 <= 3.0,
              "中位 d0=%s d1=%s（末态 d0=%s d1=%s）" % (hd0, hd1, drag.get("d0"), drag.get("d1")))
        s.chk("E3 ★拖动期杆长守恒（|L−len| ≤3px）",
              hL is not None and abs(hL - f["len"]) <= 3.0,
              "中位 L=%s vs len=%.2f" % (hL, f["len"]))
        # ---- 松手后：是否回弹 ----
        pg.mouse.up()
        pg.wait_for_timeout(600)
        after = pg.evaluate("()=>window.__ends()")
        print("  松手后端点:", json.dumps(after, ensure_ascii=False))
        s.chk("E4 松手后杆端仍在锚点上（≤2px）",
              (after.get("d0") or 0) <= 2.0 and (after.get("d1") or 0) <= 2.0,
              "d0=%s d1=%s" % (after.get("d0"), after.get("d1")))
        s.chk("Z9 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
    print("\nDIAG_R106E_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
