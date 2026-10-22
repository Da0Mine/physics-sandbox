# -*- coding: utf-8 -*-
"""_diag_r101b_belt.py —— R101 的传送带三项（尺子本体）。

用户原话：
  ①「传送带的箭头动画是不是太快了，和其实际的传送速度不符」
  ②「传送带两端端点只能调节长度，不能改变传送带的角度，角度调节是鼠标悬浮出现旋转按钮
     （在每 45 度的倍数的角度有吸附功能），也可以在里面的参数设置中调节」
  ③「传送带的绘制有问题，里面中间水平不是有一条横线吗，那个横线删掉」

量法（都是量**产物**，不量「函数被调用了」）：
  A 纹路相位推进率：逐帧记 `B._bph` 与墙钟，相位展开（周期 BELT_DECO_STEP）后算 px/s，
    必须 ≈ B.conv（用户说「太快了」⇒ 期望抓到「实测 > 带速」这个差）。
  B 中间横线：hook 画布笔迹（moveTo/lineTo/arc），两个滚轮整圆**必须在不同子路径**里 ——
    同一条 path 里连续两次 arc 会被 canvas 自动补一条连接线（就是用户看到的那条横线）。
  C 角度手柄：hover 出现旋转手柄（DOM 或命中测试）、拖它改 B.th、每 45° 有吸附、
    参数面板有「角度」一行（applyParam 写回 B.th）。
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R101b belt baseline: %s" % HTML)

# ---- A 纹路相位推进率 ---------------------------------------------------------------
ARROW_SETUP = """()=>{
  ensureMatter&&ensureMatter();clearAll();
  var B=placeDevice('belt',500,600);
  window.__B=B;
  var REC=[];window.__REC=REC;
  var t0=0;
  (function loop(){
    REC.push([performance.now(),B._bph||0,B.conv||0,B.x,B.y]);
    if(REC.length<1200)requestAnimationFrame(loop);
  })();
  return {conv:B.conv,step:BELT_DECO_STEP,spawn:BELT_SPAWN_LEN};}"""

ARROW_READ = """()=>{var REC=window.__REC.slice();
  var B=window.__B;
  return {rec:REC,conv:B.conv,n:REC.length};}"""

# ---- A2 被搬运物件的速度（用户拿来和箭头对比的「实际传送速度」）----------------------
CARRY_SETUP = """(cfg)=>{
  var conv=cfg.conv,gap=cfg.gap;
  ensureMatter&&ensureMatter();clearAll();
  var B=placeDevice('belt',500,600);
  B.conv=conv;
  // 一个画出来的方块（W 刚体，走 beltDragMatter）：从带面**上方 gap px** 落下
  // （gap=0 会让初始就重叠 2.3px —— 上一版夹具这么写，方块先被弹开 18px 再落回来，
  //   很容易误判。默认 gap=30，纯自由落体接近。）
  var top=590-gap;
  var K=mkBoundary([[440,top-60],[500,top-60],[500,top],[440,top]],{shape:'poly',closed:true});
  window.__B=B;window.__K=K;
  var REC=[];window.__REC2=REC;
  (function loop(){ REC.push([performance.now(),K.x,K.y,K.vx||0,K.vy||0,
                              K.mb?K.mb.velocity.x*60:0,
                              (function(){var c=Matter.Collision.collides(B.mb,K.mb);
                                return c&&c.collided?1:0;})(),
                              B.mb?(MW.wLayer.bodies.indexOf(B.mb)>=0?1:0):-1,
                              K.mb?(MW.wLayer.bodies.indexOf(K.mb)>=0?1:0):-1,
                              B.mb?B.mb.isStatic:null,
                              K.mb?K.mb.isStatic:null]);
    if(REC.length<1400)requestAnimationFrame(loop); })();
  return {conv:B.conv,kx:K.x,ky:K.y,beltTop:+(B.y-B.hh).toFixed(2),gap:gap,
          wfric:(typeof paramV==='function')?paramV(B,'wfrict'):null,
          beltIsW:B.kind,fixed:!!B.fixed,static:!!(B.mb&&B.mb.isStatic)};}"""

CARRY_READ = """()=>{var K=window.__K,B=window.__B;
  return {rec:window.__REC2.slice(),kx:K.x,ky:K.y,conv:B.conv,
          touch:(typeof beltFaceTouch==='function')?!!beltFaceTouch(B,K):null,
          mbvx:K.mb?K.mb.velocity.x*60:0,beltTop:+(B.y-B.hh).toFixed(2)};}"""


def carry_group(s, pg, convs=(260, 520, 1040)):
    """A2 把「被带走的物件」的稳态速度和带速比出来 —— 用户对比的正是这两个。"""
    print("\n---- A2 物件被带走的稳态速度 vs 带速（和箭头同一个参照）----")
    for c in convs:
        pg.goto(s.url)
        pg.wait_for_timeout(800)
        st = pg.evaluate(CARRY_SETUP, {"conv": c, "gap": 30})
        pg.wait_for_timeout(1600)          # 落下 + 加速到位
        d0 = pg.evaluate(CARRY_READ)
        x0 = d0["kx"]
        pg.wait_for_timeout(600)
        d = pg.evaluate(CARRY_READ)
        rec = d["rec"][-12:]
        span = (rec[-1][0] - rec[0][0]) / 1000.0
        v = sum(r[3] for r in rec) / len(rec)
        mv = sum(r[5] for r in rec) / len(rec)
        dx = d["kx"] - x0
        print("  conv=%4s：方块 vx=%.1f（%.0f%%） 镜像板 mbvx=%.1f  Δx(%.2fs)=%+.1f  "
              "贴带面=%s  wfrict=%s  带面 y=%.2f  方块 y=%.2f"
              % (c, v, 100.0 * v / c, mv, span, dx, d["touch"], st["wfric"],
                 d["beltTop"], d["ky"]))
        if c == convs[0]:
            print("     帧: y / vy / 几何碰撞? / 带mb在世界? / 块mb在世界? / 静止带 / 静止块")
            tr = d["rec"]
            for i in range(0, min(len(tr), 200), 3):
                r = tr[i]
                print("      %3d  y=%6.1f vy=%6.0f  coll=%s bw=%s kw=%s bs=%s ks=%s"
                      % (i, r[2], r[4], r[6], r[7], r[8], r[9], r[10]))
    return True
STROKE_SETUP = """()=>{
  ensureMatter&&ensureMatter();clearAll();
  var B=placeDevice('belt',500,600);
  window.__B=B;
  var TR=[];window.__TR=TR;window.__HIT=false;
  var _arc=cvx.arc.bind(cvx),_mt=cvx.moveTo.bind(cvx),_lt=cvx.lineTo.bind(cvx),
      _bp=cvx.beginPath.bind(cvx);
  cvx.beginPath=function(){TR.push(['beginPath']);return _bp();};
  cvx.moveTo=function(x,y){TR.push(['moveTo',+x.toFixed(2),+y.toFixed(2)]);return _mt(x,y);};
  cvx.lineTo=function(x,y){TR.push(['lineTo',+x.toFixed(2),+y.toFixed(2)]);return _lt(x,y);};
  cvx.arc=function(x,y,r,a0,a1,ccw){TR.push(['arc',+x.toFixed(2),+y.toFixed(2),+r.toFixed(2),ccw?1:0]);
    return _arc(x,y,r,a0,a1,ccw);};
  TR.length=0;
  return {spawn:BELT_SPAWN_LEN,hw:B.hw,hh:B.hh};}"""

STROKE_READ = """()=>{return {tr:window.__TR.slice()};}"""

# ---- C 角度手柄 ---------------------------------------------------------------------
UI_SETUP = """()=>{
  ensureMatter&&ensureMatter();clearAll();
  var B=placeDevice('belt',500,600);
  window.__B=B;
  var out={};
  out.paramKeys=(typeof paramDef==='function')?paramDef(B).slice():null;
  out.hasAngleParam=(typeof paramDef==='function')&&paramDef(B).indexOf('beltangle')>=0;
  out.hasRodAngle=(typeof paramDef==='function')&&(makeRod&&(function(){
      var R=makeRod(300,300,0,0);var k=paramDef(R);return k.indexOf('beltangle')>=0;})());
  out.hasRotFn=(typeof beltRotHandleAt==='function')||(typeof beltAngleHandleAt==='function')
              ||(typeof rodRotHandleAt==='function');
  out.fns=Object.keys(window).filter(function(k){return /belt.*(rot|angle)|(rot|angle).*belt/i.test(k);});
  out.src=String(typeof beltRotHandleAt!=='undefined'?beltRotHandleAt:
                 (typeof beltAngleHandleAt!=='undefined'?beltAngleHandleAt:''));
  out.snap=(typeof BELT_ANG_SNAP!=='undefined')?BELT_ANG_SNAP:null;
  return out;}"""


def arrow_group(s, pg):
    """A 纹路相位推进率 == 带速。"""
    print("\n---- A 纹路动画速度 vs 带速 ----")
    st = pg.evaluate(ARROW_SETUP)
    print("  SETUP %s" % st)
    pg.wait_for_timeout(1500)
    d = pg.evaluate(ARROW_READ)
    rec = d["rec"]
    step = float(st["step"])
    if len(rec) < 20:
        s.chk("A0 采到足够帧", False, "n=%d" % len(rec))
        return
    # 相位展开：只在相位**变化**的相邻帧上累加（跨 0 的那一跳是回绕，不是真位移）
    total = 0.0
    n = 0
    for i in range(1, len(rec)):
        dp = rec[i][1] - rec[i - 1][1]
        if dp > step / 2:
            dp -= step
        elif dp < -step / 2:
            dp += step
        total += dp
        n += 1
    span = (rec[-1][0] - rec[0][0]) / 1000.0
    speed = total / span if span > 0 else 0
    print("  相位速率 = %+.1f px/s（带速 conv=%s px/s，纹路周期 %.0fpx，%d 帧 / %.2fs）"
          % (speed, d["conv"], step, n, span))
    err = abs(speed - float(d["conv"]))
    print("  ⇒ 误差 %.1f px/s（%.1f%%）" % (err, 100.0 * err / abs(float(d["conv"]))))
    return dict(speed=speed, conv=float(d["conv"]), err=err, span=span)


def line_group(s, pg):
    """B 中间横线：两个滚轮整圆必须各自成子路径。"""
    print("\n---- B 两滚轮之间不许有连接线（用户看到的中间横线）----")
    st = pg.evaluate(STROKE_SETUP)
    pg.wait_for_timeout(700)
    d = pg.evaluate(STROKE_READ)
    tr = d["tr"]
    print("  笔迹 %d 条；前 22 条：" % len(tr))
    for row in tr[:22]:
        print("     %s" % row)
    # 找「整圆」：arc(±ex,0,r) —— 判据是**两个整圆之间不许夹 lineTo**
    arcs = [(i, row) for i, row in enumerate(tr) if row[0] == "arc"]
    bad = []
    cy = st["hh"]
    for k in range(1, len(arcs)):
        i0, a0 = arcs[k - 1]
        i1, a1 = arcs[k]
        if abs(a0[2] - cy) < 0.01 and abs(a1[2] - cy) < 0.01 and abs(a0[1]) < 0.01 and abs(a1[1]) < 0.01:
            between = [tr[j][0] for j in range(i0 + 1, i1)]
            if "lineTo" in between or (tr[i0][0] == "arc" and i1 == i0 + 1 and False):
                bad.append((a0, a1, between))
    print("  两端同心整圆（圆心 y≈0、半径=hh）对数 = %d" % len(arcs))
    s.chk("B1 两个滚轮整圆之间**没有** lineTo（那条中间横线就是它）",
          len(bad) == 0, "违规 %d 处：%s" % (len(bad), bad[:2]))
    # 反证：整条带子的笔迹里，y≈0 的水平长线不许存在
    horiz0 = [row for row in tr if row[0] == "lineTo" and abs(row[2]) < 0.01 and abs(row[1]) > cy]
    s.chk("B2 笔迹里不存在 y=0 且长度超过 hh 的水平线", len(horiz0) == 0,
          "命中 %s" % horiz0[:3])


def ui_group(s, pg):
    """C 角度手柄与参数面板。"""
    print("\n---- C 角度调节（悬浮旋转手柄 + 45° 吸附 + 参数行）----")
    st = pg.evaluate(UI_SETUP)
    print("  %s" % st)
    s.chk("C1 参数面板里有「角度」一行（beltangle）", bool(st.get("hasAngleParam")),
          "paramDef(belt)=%s" % st.get("paramKeys"))
    s.chk("C2 负对照：杆不该有 beltangle 这一行", not bool(st.get("hasRodAngle")),
          "hasRodAngle=%s" % st.get("hasRodAngle"))
    s.chk("C3 存在角度手柄的命中测试函数", bool(st.get("hasRotFn") or st.get("fns")),
          "fns=%s" % st.get("fns"))
    return st


def main(viewport=(1400, 900), html=None):
    with Suite(viewport=viewport, html=html or HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        a = arrow_group(s, pg)
        carry_group(s, pg)
        line_group(s, pg)
        ui_group(s, pg)
        s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        s.skip_report()
    return not s.failed


if __name__ == "__main__":
    ok = main()
    print("R101B_BELT_DIAG_OK: %s" % ok)
