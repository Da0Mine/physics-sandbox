# -*- coding: utf-8 -*-
"""_probe_r143v_delasm.py —— R143-v/w/x：丢进垃圾桶 = 删掉**整个连接体**。

用户 2026-10-18（录屏 `rec_2026-10-18-05-03-49.json`）第二次澄清：
  「你看这**每一次都只删除其中一个物体**，没有整个连接体一起删除」。
⇒ 「连接体」= 连接在一起的这一坨；**抓其中任何一个成员**（物体 / 天花板 / 弹簧 / 杆）
   拖进垃圾桶，整组一起走。
   与「把垃圾桶**拖过去**擦」区分：那个手势走 `eraseUnderTrash`，只擦指针底下那一个。
   铁砧（fixed/static）在**遍历**时是终止符（抓物体时不会顺着天花板把整面墙拔掉）；
   但**你亲手抓的那一个**即使是固定的也照删。

五个独立组：
  G1 天花板C0 —弹簧S1— 圆A1 —铰H1— 圆A2 —铰H2— 圆A3   （抓中间的圆A2）
  G2 铁砧柱P  — 圆B1 —杆R1— 圆B2                      （抓杆）
  G3 铁砧柱Q  — 圆D1 —杆R2— 圆D2                      （抓圆D2）
  G4 天花板C1 —弹簧S2— 圆F1                           （抓弹簧）
  G5 天花板C2 —弹簧S3— 圆H1                           （**抓天花板本身** ← 用户录屏里的动作）
  + 远处孤立的圆 L（对照组）

  V1 抓 G1 的圆A2 → 整组 6 个全没（A1/A2/A3/H1/H2/S1），天花板 C0 留着
  V2 天花板 C0 还在且仍固定
  V3 远处的 L 没被误伤
  V4 抓 G2 的杆 → 圆B1+圆B2+杆 全没，铁砧柱 P 留着
  V5 抓 G3 的圆D2 → 整组（圆D1+圆D2+杆）全没，铁砧柱 Q 留着
  V6 抓 G4 的弹簧 → 弹簧+圆F1 全没，天花板 C1 留着
  V7 ★抓 G5 的**天花板** → 天花板+弹簧+圆 全没（用户录屏的动作）
  V8 全程无 JS 异常
运行：`python _probe_r143v_delasm.py [html]`   末行：`R143V_DELASM_ALL_OK: True`
"""
import os
import sys

from _harness import Suite  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""()=>{
  clearAll(); TIME_SCALE=0;
  var R=26;
  function fixBar(x0,y0,x1,y1,tag){
    var b=mkBoundary([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],{closed:true,shape:'poly'});
    b.fixed=true; b.tag=tag;
    if(b.mb){Matter.Body.setStatic(b.mb,true);Matter.Sleeping.set(b.mb,false);}
    return b;
  }
  function circ(cx,cy,tag,rad){
    rad=rad||R;
    var o=shapeOutline('circle', cx-rad, cy-rad, cx+rad, cy+rad);
    var c=mkBoundary(o.pts,{closed:true,shape:'circle',rad:rad});
    c.x=cx;c.y=cy; if(c.mb)Matter.Body.setPosition(c.mb,{x:cx,y:cy});
    c.vx=0;c.vy=0; c.tag=tag; return c;
  }
  function spr(x0,y0,x1,y1,h0,h1,tag){
    var s=makeSpring(x0,y0,x1,y1);
    s.e0.x=x0;s.e0.y=y0;s.e1.x=x1;s.e1.y=y1;
    s.anc[0]={B:h0};s.anc[1]={B:h1};
    springAnchorOffset(s,0);springAnchorOffset(s,1);springSyncEnds(s);
    s.tag=tag; return s;
  }
  function hing(cx,cy,h0,h1,tag){
    var h=makeHinge(cx,cy);
    h.anc[0]={B:h0};h.anc[1]={B:h1};
    springAnchorOffset(h,0);springAnchorOffset(h,1);springSyncEnds(h);
    h.tag=tag; return h;
  }
  function rod(cx,cy,len,h0,h1,tag){
    var q=makeRod(cx,cy,0,0);
    if(typeof setRodLen==='function')setRodLen(q,len,true);
    q.th=Math.PI/2;
    q.anc[0]={B:h0,ox:0,oy:0};q.anc[1]={B:h1,ox:0,oy:0};
    q.tag=tag;
    if(typeof rodSyncAnchors==='function')rodSyncAnchors(q,0);
    return q;
  }
  /* ── G1：天花板 + 弹簧 + 三个圆（两个铰链），X=330 */
  var X1=330;
  var C0=fixBar(150,20,510,32,'C0');
  var a1=circ(X1,150,'A1'), a2=circ(X1,210.6,'A2'), a3=circ(X1,271.2,'A3');
  spr(X1,32,X1,150-R,C0,a1,'S1');
  hing(X1,180.3,a1,a2,'H1');
  hing(X1,240.9,a2,a3,'H2');
  /* ── G2 / G3：两根杆组 */
  var X2=650, P=fixBar(X2-110,20,X2+110,32,'P');
  var b1=circ(X2,150,'B1'), b2=circ(X2,300,'B2');
  rod(X2,225,(300-R)-(150+R),b1,b2,'R1');
  var X3=950, Q=fixBar(X3-110,20,X3+110,32,'Q');
  var d1=circ(X3,150,'D1'), d2=circ(X3,300,'D2');
  rod(X3,225,(300-R)-(150+R),d1,d2,'R2');
  /* ── G4：天花板 + 弹簧 + 圆，X=1150 */
  var X4=1150, C1=fixBar(X4-90,20,X4+90,32,'C1');
  var f1=circ(X4,200,'F1');
  spr(X4,32,X4,200-R,C1,f1,'S2');
  /* ── G5：天花板 + 弹簧 + 圆，X=200 / y=430（抓天花板） */
  var X5=200, C2=fixBar(110,430,290,442,'C2');
  var k1=circ(X5,520,'K1');   /* ★tag 必须全局唯一：上一版与 G1 的铰链 H1 撞名 */
  spr(X5,442,X5,520-R,C2,k1,'S3');
  /* ── 对照组 */
  circ(520,560,'L');
  return {n:bodies.length,
          grab:{g1:{x:X1,y:210.6},
                g2rod:{x:X2,y:225},
                g3circ:{x:X3-18,y:300},
                g4spr:{x:X4,y:110},
                g5ceil:{x:X5-60,y:436}   /* ★往左 60px：避开弹簧那条线（命中优先级 线>内部） */}};
}"""

STATE = r"""()=>{
  var tags={}, kinds={};
  for(var i=0;i<bodies.length;i++){
    var B=bodies[i];
    if(!B||B.dead)continue;
    kinds[B.kind]=(kinds[B.kind]||0)+1;
    if(B.tag)tags[B.tag]=(tags[B.tag]||0)+1;
  }
  var c0=null;
  for(var j=0;j<bodies.length;j++){
    var C=bodies[j];
    if(C&&!C.dead&&C.tag==='C0')c0={x:+C.x.toFixed(1),y:+C.y.toFixed(1),fixed:!!C.fixed};
  }
  return {n:bodies.length, tags:tags, kinds:kinds, c0:c0};
}"""


def drag(pg, tr, pt):
    pg.mouse.move(pt["x"], pt["y"]); pg.wait_for_timeout(80)
    pg.mouse.down(); pg.wait_for_timeout(120)
    pg.mouse.move((pt["x"] + tr["x"]) / 2, (pt["y"] + tr["y"]) / 2); pg.wait_for_timeout(90)
    pg.mouse.move(tr["x"], tr["y"]); pg.wait_for_timeout(200)
    pg.mouse.up(); pg.wait_for_timeout(400)


def main():
    with Suite(html=HTML, viewport=(1280, 800)) as s:
        pg = s.page
        print("=" * 100)
        print(" 丢进垃圾桶 = 删整个连接体（抓任一成员）｜ 产品=%s" % HTML)
        print("=" * 100)
        pg.goto(s.url)
        pg.wait_for_function("typeof makeSpring === 'function'", timeout=30000)
        pg.wait_for_timeout(200)
        st = pg.evaluate(SETUP)
        pg.wait_for_timeout(200)
        tr = pg.evaluate("()=>{var r=document.getElementById('trash').getBoundingClientRect();"
                         "return {x:r.left+r.width/2,y:r.top+r.height/2};}")
        before = pg.evaluate(STATE)
        print("  初始：%d 只 kinds=%s" % (before["n"], before["kinds"]))

        steps = [("V1", "g1", "抓圆A2（组内中间那个）"),
                 ("V4", "g2rod", "抓杆R1"),
                 ("V5", "g3circ", "抓圆D2（杆组里的圆）"),
                 ("V6", "g4spr", "抓弹簧S2"),
                 ("V7", "g5ceil", "抓天花板C2")]
        prev = before
        gones = {}
        for tag, key, desc in steps:
            drag(pg, tr, st["grab"][key])
            cur = pg.evaluate(STATE)
            gone = sorted(set(prev["tags"]) - set(cur["tags"]))
            gones[tag] = gone
            print("  %s %-22s 后 %2d 只 ｜ 消失=%s" % (tag, desc, cur["n"], gone))
            prev = cur
        after = prev
        print("  末态 tags=%s kinds=%s" % (sorted(after["tags"].keys()), after["kinds"]))

        s.chk("V1 ★抓**组内物体** ⇒ 整组 6 个全没（A1/A2/A3/H1/H2/S1）",
              gones["V1"] == ['A1', 'A2', 'A3', 'H1', 'H2', 'S1'], "消失=%s" % gones["V1"])
        s.chk("V2 天花板 C0 还在且仍固定",
              bool(after["c0"]) and after["c0"]["fixed"], str(after["c0"]))
        s.chk("V3 远处的对照组 L 没被误伤",
              after["tags"].get("L") == 1, str(after["tags"].get("L")))
        s.chk("V4 ★抓**杆** ⇒ 圆B1+圆B2+杆 全没，铁砧柱 P 留着",
              gones["V4"] == ['B1', 'B2', 'R1'] and after["tags"].get("P") == 1,
              "消失=%s ｜ P=%s" % (gones["V4"], after["tags"].get("P")))
        s.chk("V5 ★抓**杆组里的圆** ⇒ 整组（圆D1+圆D2+杆）全没，铁砧柱 Q 留着",
              gones["V5"] == ['D1', 'D2', 'R2'] and after["tags"].get("Q") == 1,
              "消失=%s ｜ Q=%s" % (gones["V5"], after["tags"].get("Q")))
        s.chk("V6 ★抓**弹簧** ⇒ 弹簧+圆F1 全没，天花板 C1 留着",
              gones["V6"] == ['F1', 'S2'] and after["tags"].get("C1") == 1,
              "消失=%s ｜ C1=%s" % (gones["V6"], after["tags"].get("C1")))
        s.chk("V7 ★★抓**天花板本身** ⇒ 天花板+弹簧+圆 全没（用户录屏里的动作）",
              gones["V7"] == ['C2', 'K1', 'S3'], "消失=%s" % gones["V7"])
        s.chk("V8 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        print("R143V_DELASM_ALL_OK: %s" % (not s.failed))


if __name__ == "__main__":
    main()
