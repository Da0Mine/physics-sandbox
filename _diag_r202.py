# -*- coding: utf-8 -*-
"""_diag_r202.py —— r106g「方块陷进地面」的**因果定位**（不是相关性，是逐项开关）。

已确立的事实（`_diag_r201.py` 实测，同一夹具同一操作，只报"B 底面最低 y"）：
    基线             旧尺子(depth)   ★新尺子(几何：B底面y − 680)   B 底面最低
    R105_pre           4.659              0.000                    680.000  ← 正好贴住
    R131-40            4.650             −4.650                    675.350  ← 地面上方
    ★R131-41         36.494            +27.242                    706.839  ← 陷进去 27px
    R131-50           39.485            +29.318                    708.816
    R131-63_pre       38.821            +27.751
    当前（R131-63）    38.451            +15.423                    685.052  ← 我的静态守卫让它降了一半
  ⇒ **引入点唯一**：R131-40 → R131-41；且当前仍有 15.4px 残留。

R131-41 的 diff 只有四处（`difflib` 全量比对）：
   ① rodHingeTorque：新增 `if(_oB && !_oB.mb.isStatic && _oB.kind==='W') continue;`
   ② rodSyncNoCollide：把 `R.kind!=='T'` 放宽成 `(R.kind!=='T' && !(R.kind==='S'&&R.hinge))`
      ⇒ **铰链器件（S+hinge）也被纳入负碰撞组**
   ③ 黑洞 pull 参数（与本题无关）
   ④ ROD_SNAP_PREVIEW 红点位置（与本题无关）

本 diag 用**同一次运行内逐项开关**（比跨基线 A/B 更硬：夹具/相位/CPU 全同）：
  臂 0  原样当前产品
  臂 1  把 ② 的铰链分支还原（正则替换 rodSyncNoCollide 里的 S+hinge ⇒ 关掉）
  臂 2  臂 1 + 把 ① 也还原（`continue` 改成 `_tw=1.0`）
  臂 3  只把 ① 还原
  每臂还逐帧记录：A/B 的 collisionFilter.group、B 底面 y、B 质心 y、铰链销残差 d

判读（先量后改）：
  · 若臂 1 的穿透归零而臂 3 不变 ⇒ 病因是 ②（负碰撞组让方块穿过静态地面）；
  · 若臂 3 也归零 ⇒ 病因是 ①（力矩通道）；
  · 若两臂都归零 ⇒ 两处合力，需再分。
  · 若都不归零 ⇒ 我的假设全错，要换方向（例如查 conDragConstrain / 抓取通道）。

用法： /d/python3.12.1/python.exe -u _diag_r202.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

SRC_PATH = sys.argv[1] if len(sys.argv) > 1 else "index.html"
SRC = open(SRC_PATH, encoding="utf-8").read()

# ── 变异 ①：把 rodHingeTorque 对「两端都动态」的力矩整个关掉 ──
#     R131-41 的写法是 `continue`；R131-48 改回带质量比分配 ⇒ 锚点随基线而变，两种都试。
M1a_FROM = "if(_oB&&_oB.mb&&!_oB.mb.isStatic&&_oB.kind==='W')continue;"
M1a_TO = "if(false&&_oB&&_oB.mb&&!_oB.mb.isStatic&&_oB.kind==='W')continue;"
M1b_FROM = "if(_oB&&_oB.mb&&!_oB.mb.isStatic&&_oB.kind==='W'){"
M1b_TO = "if(false&&_oB&&_oB.mb&&!_oB.mb.isStatic&&_oB.kind==='W'){"

# ── 变异 ②：把 rodSyncNoCollide 的 S+hinge 分支还原（只处理 T）──
M2_FROM = "if((R.kind!=='T'&&!(R.kind==='S'&&R.hinge))||R.dead||!R.anc)continue;"
M2_TO = "if(R.kind!=='T'||R.dead||!R.anc)continue;"

# ── 变异 ③：R131-63 的静态宿主守卫（把铰链两端宿主里的静态体排除）──
M3_FROM = "if((h0.mb&&h0.mb.isStatic)||(h1.mb&&h1.mb.isStatic))continue;"
M3_TO = "if(false&&((h0.mb&&h0.mb.isStatic)||(h1.mb&&h1.mb.isStatic)))continue;"

TMPL = "_mut_r202_%s.html"


def make(name, m1, m2, m3=False):
    src = SRC
    if m1:
        if src.count(M1a_FROM) == 1:
            src = src.replace(M1a_FROM, M1a_TO)
        else:
            assert src.count(M1b_FROM) == 1, "M1 锚点都不命中：a=%d b=%d" % (
                src.count(M1a_FROM), src.count(M1b_FROM))
            src = src.replace(M1b_FROM, M1b_TO)
    if m2:
        assert src.count(M2_FROM) == 1, "M2 锚点 %d" % src.count(M2_FROM)
        src = src.replace(M2_FROM, M2_TO)
    if m3:
        assert src.count(M3_FROM) == 1, "M3 锚点 %d" % src.count(M3_FROM)
        src = src.replace(M3_FROM, M3_TO)
    fn = TMPL % name
    open(fn, "w", encoding="utf-8").write(src)
    return fn


FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
  ensureMatter();
  function box(x0,y0,x1,y1,fixed){
    var K=mkBoundary([[x0,y0],[x1,y1]].length?[[x0,y0],[x1,y0],[x1,y1],[x0,y1]]:null,
                     {shape:'poly',closed:true});
    if(K&&fixed){K.fixed=true;Matter.Body.setStatic(K.mb,true);}
    if(K&&K.mb)Matter.Sleeping.set(K.mb,false);
    return K;}
  var A=box(400,680,1180,720,true);
  var W=box(1180,320,1220,680,true);
  var B=box(1145,650,1180,680,false);
  var H=makeHinge(1162.5,680);springTryAnchor(H);
  window.__A=A;window.__B=B;window.__W=W;window.__H=H;
  window.__S=[];window.__on=true;
  (function tick(){
    if(!window.__on)return;
    var o={t:1};
    o.py=+(B.y+B.hh).toFixed(3);
    o.by=+B.y.toFixed(3);
    o.Ag=A.mb?(A.mb.collisionFilter.group|0):null;
    o.Bg=B.mb?(B.mb.collisionFilter.group|0):null;
    o.Wg=W.mb?(W.mb.collisionFilter.group|0):null;
    try{o.d=+window.__dd(H).toFixed(3);}catch(e){o.d=null;}
    window.__S.push(o);
    requestAnimationFrame(tick);
  })();
  return {ok:!!(A&&B&&W&&H),
          Hanc:[H.anc[0]?((H.anc[0].B===A)?'A':((H.anc[0].B===B)?'B':'W')):null,
                H.anc[1]?((H.anc[1].B===A)?'A':((H.anc[1].B===B)?'B':'W')):null]};}"""

STAT = r"""()=>{
  var S=window.__S||[],n=S.length,h=S.slice(Math.floor(n/2));
  function mx(k){var m=-1e9;for(var i=0;i<h.length;i++){var v=h[i][k];if(v!=null&&v>m)m=v;}return m===-1e9?null:+m.toFixed(3);}
  function last(k){return h.length?h[h.length-1][k]:null;}
  return {n:h.length,pyMin:mx('py'),pyLast:last('py'),byLast:last('by'),
          Ag:last('Ag'),Bg:last('Bg'),Wg:last('Wg'),dLast:last('d'),
          /* 组出现过非零的帧数（看产品到底有没有设组） */
          nzGroup:(function(){var c=0;for(var i=0;i<h.length;i++){
            if((h[i].Ag|0)!==0||(h[i].Bg|0)!==0)c++;}return c;})()};}"""


def run(pg, hist, name):
    pg.goto(hist["url"])
    pg.wait_for_timeout(900)
    pg.evaluate("""()=>{window.__dd=function(S){
      var p=springAnchoredWorld(S,0),q=springAnchoredWorld(S,1);
      return (p&&q)?Math.hypot(p.x-q.x,p.y-q.y):-1;};}""")
    st = pg.evaluate(FIX)
    cur = pg.evaluate("()=>({x:window.__B.x,y:window.__B.y})")
    pg.mouse.move(cur["x"], cur["y"]); pg.wait_for_timeout(80)
    pg.mouse.down(); pg.wait_for_timeout(80)
    for i in range(1, 7):
        pg.mouse.move(cur["x"] + 20 * i / 6, cur["y"] + 25 * i / 6)
        pg.wait_for_timeout(30)
    pg.wait_for_timeout(2000)
    r = pg.evaluate(STAT)
    pg.evaluate("()=>{window.__on=false;}")
    pg.mouse.up()
    pen = None if r["pyMin"] is None else round(r["pyMin"] - 680.0, 3)
    print("  %-34s 陷进地面=%8s px ｜ B底面最低=%9s ｜ 组 A/B/W=%s/%s/%s（非零帧 %s/%s）｜ 销残差=%s ｜ 锚=%s"
          % (name, pen, r["pyMin"], r["Ag"], r["Bg"], r["Wg"], r["nzGroup"], r["n"], r["dLast"], st["Hanc"]))
    return pen


def main():
    print("=" * 150)
    print("r106g 陷地因果定位（在引入点 R131-41 上逐项回滚）   源基线 = %s" % SRC_PATH)
    print("  基准：地面顶面 y=680；陷地 = B底面最低 y − 680（>0 才是真陷进去）")
    print("=" * 150)
    arms = [
        (make("m0_asis", False, False), "臂 0  R131-41 原样（应复现 ~27px 陷地）"),
        (make("m1_torque", True, False), "臂 1  关掉 ①（rodHingeTorque 双动态端的力矩）"),
        (make("m2_hingecg", False, True), "臂 2  关掉 ②（把铰链器件移出负碰撞组）"),
        (make("m3_both", True, True), "臂 3  ①②都关（= R131-40 的语义，应归零）"),
    ]
    for fn, name in arms:
        with Suite(viewport=(1400, 900), html=fn) as s:
            run(s.page, {"url": s.url}, name)
    print("=" * 150)
    print("DIAG_R202_DONE")


main()
