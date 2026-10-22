# -*- coding: utf-8 -*-
"""探针：**旋转手柄的 90° 吸附到底准不准**（用户：「弹簧旋转到90度时的自动吸附到底是不是90度，
我怎么感觉目视有点歪斜，再同步检查一下杆和绳子」）。

量法 = 真鼠标拖 `#handle`（悬浮出现的旋转旋钮）：
  按下点 → 读 `tAnchor`（弹簧 = 中点）→ 算出「要把 raw 拖到目标角 T」所需的指针位置
  → 真拖过去 → 松手 → 量**实际轴角** `atan2(e1−e0)`（度数，7 位小数）与目标角的差。
三种目标角各测一次：
  · T=90.000（正好）    → 期望 90.000000
  · T=88.000（带内 2°） → 期望**吸到** 90.000000（snapAngle90 的 ±8° 带）
  · T=80.000（带外 10°）→ 期望**保持** 80.000000（带外不吸，自由斜角；uni 模式允许斜弹簧）
四类对象：弹簧（两端自由）/ 弹簧（单端锚定）/ 弹簧（双端锚定）/ 杆 / 绳。

用法：`python _tmp_probe_rot90.py [index.html]`
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

JS_BUILD = r"""(what)=>{
  clearAll(); GRAV=2600;
  var GY=groundY, y=GY-220;
  var H=null,H2=null;
  if(what==='spring_1'||what==='spring_2'){
    H=mkBoundary([[240-40,y-30],[240+40,y-30],[240+40,y+30],[240-40,y+30]],
                 {shape:'rect',closed:true});
    if(H){H.fixed=true;if(H.mb)Matter.Body.setStatic(H.mb,true);}
  }
  var E=null;
  if(what.indexOf('spring')===0) E=makeSpring(560,y,660,y);
  else if(what==='rope') E=makeRope(560,y,660,y);
  else if(what==='rod')  E=makeRod(560,y,0,0);
  if(!E)return {err:'no-obj'};
  if(what==='spring_1'&&H){E.anc[0]={B:H};springAnchorOffset(E,0);}
  if(what==='spring_2'&&H){E.anc[0]={B:H};springAnchorOffset(E,0);
    var H2s=mkBoundary([[900-40,y-30],[900+40,y-30],[900+40,y+30],[900-40,y+30]],
                       {shape:'rect',closed:true});
    if(H2s){H2s.fixed=true;if(H2s.mb)Matter.Body.setStatic(H2s.mb,true);H2=H2s;}
    if(H2){E.anc[1]={B:H2};springAnchorOffset(E,1);}}
  if(typeof refreshSpringGeom==='function'&&E.kind==='S')refreshSpringGeom(E);
  window.__E=E;
  return {ok:true,kind:E.kind,rope:!!E.rope,hinge:!!E.hinge,th:+(E.th||0).toFixed(6),
          anc:[!!E.anc[0],!!E.anc[1]],mode:PHYS_MODE};
}
"""

JS_HOVER_PT = r"""()=>{
  var E=__E;
  /* 悬浮命中点：弹簧/绳贴线，杆也贴线 ⇒ 沿轴线取中点即可 */
  return {x:+((E.e0?E.e0.x:E.x)+ (E.e1?E.e1.x:E.x))/2,
          y:+((E.e0?E.e0.y:E.y)+ (E.e1?E.e1.y:E.y))/2,
          th:+(E.th||0).toFixed(8),
          pivot:{x:+E.x.toFixed(3),y:+E.y.toFixed(3)}};
}"""

JS_STATE = r"""()=>{
  var E=__E, isS=(E.kind==='S');
  /* ★杆(T)没有端点 e0/e1（它的朝向就是 B.th，长度 B.len）⇒ 角度口径按种类分派 */
  var ax = isS ? Math.atan2(E.e1.y-E.e0.y,E.e1.x-E.e0.x) : (E.th||0);
  return {
    kind:E.kind, rope:!!E.rope, anc:[!!E.anc[0],!!E.anc[1]],
    th:+(E.th||0).toFixed(8),
    deg:+(ax*180/Math.PI).toFixed(6),
    e0:isS?[+E.e0.x.toFixed(2),+E.e0.y.toFixed(2)]:null,
    e1:isS?[+E.e1.x.toFixed(2),+E.e1.y.toFixed(2)]:null,
    pivot:{x:+E.x.toFixed(2),y:+E.y.toFixed(2)},
    /* ★仪器必须用**产品实际用的那个支点**：单端锚定的弹簧/绳，产品绕**锚定端**转
       （见 `grab.kind==='rot'` 里那段 R143-g 注释）。这里照抄同一条口径。 */
    rotPivot:(function(){var q={x:E.x,y:E.y};
      if(E.kind==='S'&&!E.hinge&&!(E.anc[0]&&E.anc[1])){
        if(E.anc[0]&&!E.anc[1])q={x:E.e0.x,y:E.e0.y};
        else if(!E.anc[0]&&E.anc[1])q={x:E.e1.x,y:E.e1.y};
      }
      return {x:+q.x.toFixed(3),y:+q.y.toFixed(3)};})(),
    handleOn:(function(){var h=document.getElementById('handle');return h?h.classList.contains('on'):null;})(),
    maxRaw:(typeof SNAP_DEG!=='undefined')?SNAP_DEG:null,
    /* ★宿主（锚定端挂着的那个体）的位姿：用来判「旋转手柄是不是把宿主也一起转了」 */
    hosts:(function(){var o=[];for(var i=0;i<2;i++){var a=E.anc&&E.anc[i];
        if(a&&a.B)o.push({i:i,x:+a.B.x.toFixed(2),y:+a.B.y.toFixed(2),
                          th:+((a.B.th||0)*180/Math.PI).toFixed(4),fix:!!a.B.fixed});}
      return o;})(),
    asm:(function(){try{var m=(typeof springLockedAsmOf==='function')?springLockedAsmOf(E):null;
        return m?m.length:0;}catch(e){return 'err';}})()};
}"""


_ST0 = [None]


def rotate_to(pg, target_deg):
    """真鼠标把旋转旋钮拖到「raw = target_deg」的位置，返回松手后的状态"""
    st0 = pg.evaluate(JS_STATE)
    _ST0[0] = st0
    h = pg.evaluate("""()=>{var e=document.getElementById('handle');if(!e)return null;
        var q=e.getBoundingClientRect();if(q.width<1)return null;
        return {x:q.left+q.width/2,y:q.top+q.height/2,on:e.classList.contains('on')};}""")
    if not h or not h["on"]:
        return None, "手柄没出现"
    piv = st0["rotPivot"]
    a0 = math.atan2(h["y"] - piv["y"], h["x"] - piv["x"])
    th0 = math.radians(st0["deg"])
    a1 = a0 + (math.radians(target_deg) - th0)
    r = max(70.0, math.hypot(h["x"] - piv["x"], h["y"] - piv["y"]))
    tx, ty = piv["x"] + r * math.cos(a1), piv["y"] + r * math.sin(a1)
    pg.mouse.move(round(h["x"]), round(h["y"]))
    pg.wait_for_timeout(120)
    pg.mouse.down()
    pg.wait_for_timeout(80)
    for i in range(1, 13):
        px = h["x"] + (tx - h["x"]) * i / 12.0
        py = h["y"] + (ty - h["y"]) * i / 12.0
        pg.mouse.move(round(px), round(py))
        pg.wait_for_timeout(18)
    pg.wait_for_timeout(80)
    pg.mouse.up()
    pg.wait_for_timeout(250)
    return pg.evaluate(JS_STATE), None


with Suite(viewport=(1500, 1000), html=HTML) as s:
    pg = s.page
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(s.url)
    pg.wait_for_function("typeof makeSpring === 'function'", timeout=30000)
    pg.wait_for_timeout(600)

    print("PHYS_MODE =", pg.evaluate("()=>PHYS_MODE"), "｜ SNAP_DEG =", pg.evaluate("()=>SNAP_DEG"))
    print()
    print("=" * 92)
    print("%-11s %-9s | %-10s %-12s %-12s" % ("对象", "目标角", "raw(期望轴角)", "实际轴角", "误差"))
    for what in ("spring_free", "spring_1", "spring_2", "rod", "rope"):
        print("-" * 92)
        r = pg.evaluate(JS_BUILD, what if what != "spring_free" else "spring")
        pg.wait_for_timeout(350)
        for T in (90.0, 88.0, 80.0):
            pg.evaluate(JS_BUILD, what if what != "spring_free" else "spring")
            pg.wait_for_timeout(300)
            hov = pg.evaluate(JS_HOVER_PT)
            pg.mouse.move(round(hov["x"]), round(hov["y"]))
            pg.wait_for_timeout(200)
            st, why = rotate_to(pg, T)
            st0 = _ST0[0]
            if st is None:
                print("%-11s %8.1f | %s" % (what, T, why))
                continue
            exp = 90.0 if abs(T - 90.0) <= 8.0 else T
            dp = (st["rotPivot"]["x"] - st0["rotPivot"]["x"], st["rotPivot"]["y"] - st0["rotPivot"]["y"])
            print("%-11s %8.1f | %-10.3f %-12.6f %+9.6f  asm=%s 支点位移=(%+.1f,%+.1f) host=%s"
                  % (what, T, exp, st["deg"], st["deg"] - exp, st["asm"], dp[0], dp[1], st["hosts"]))
    print("pageerrors:", errs[:3])
