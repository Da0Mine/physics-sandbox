# -*- coding: utf-8 -*-
"""R66 验收（真实入口 / 真鼠标）：

用户原话（四项）：
  ①「弹簧固定方向后，两个球就会到和弹簧最短连接的地方，也就是弹簧与两个物体最近的地方连接」
  ②「弹簧固定后要有悬浮的旋转按钮啊」
  ③「弹簧固定后，如果只拖其中一个小球，并不会带着整体在垂直方向动，只有拖弹簧才行。
     改成拖哪里都一样」
  ④「根据拖动物体的哪一部分，物体也会根据质量分布进行旋转，也就是如果提着一个角，
     就会那个角在最上面，根据质量分布下沉，不过中间有一大部分都是平衡区，
     也就是拖着不会转的，方便普通拖动」

实现要点：
  ① springTryAnchor：dirLock 弹簧锚点 = hostClosestPointToLine（宿主表面离导轨线最近的点，
    垂足落点），端点随后被 refreshSpringGeom 投影到导轨 -> 连接线自然成垂线。
  ② springCanRotate 对 dirLock 弹簧恒真（旋转手柄悬浮即出现）；拧动走 springAssemblyRotate
    （R65 已有）转整个装配体 + 导轨朝向，松手吸附 90°。
  ③ springRailFollow：拖拽参考 = 刚性搬运——其余宿主的锚点**绝对对齐**到已平移后的导轨
    （自校正，重力 sag 每帧被抹掉），法向速度同时清零；轴向不搬运（弹簧拉伸语义保留）。
  ④ 拖拽悬摆（stepMatter W 拖拽分支）：三重门 = 悬空(贴地不转) + 力臂>DRAG_ROT_DEADBAND×
    max(hw,hh)(平衡区不转) + 非方向锁装配宿主/非 fixed；平衡角 thEq=-π/2-atan2(gly,glx)
    （质心垂在抓点正下方），临界阻尼式逼近；抓点用本地偏移 (glx,gly) 始终钉在指针上。

跑法：D:/python3.12.1/python.exe _verify_r66.py   （viewport 1400x900，groundY=720）
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite, grab_pt_A

FAILED = []

def chk(name, cond, info=""):
    print(("  OK   " if cond else "  FAIL ") + name + ("  " + info if info else ""))
    if not cond:
        FAILED.append(name)

# --------------------------------------------------------------- 组1 锚定最短连接
S66_SETUP1 = """
(o)=>{
  clearAll();GRAV=2600;
  var gy=groundY;
  var c=shapeOutline('circle',300-o.r,gy-70-o.r,300+o.r,gy-70+o.r);
  var A=mkBoundary(c.pts,{shape:'circle',rad:c.rad,closed:true});
  var c2=shapeOutline('circle',700-o.r,gy-70-o.r,700+o.r,gy-70+o.r);
  var C=mkBoundary(c2.pts,{shape:'circle',rad:c2.rad,closed:true});
  window.__A=A;window.__C=C;
  return {r:+A.rad.toFixed(1)};}
"""

S66_ANCHOR_LOCK = """
()=>{var A=window.__A;
  var ty=A.y-A.rad-40;                 // 水平导轨在圆顶上方 40px
  var S=makeSpring(A.x-60,ty,A.x+100,ty);
  var dx=S.e1.x-S.e0.x,dy=S.e1.y-S.e0.y,d=Math.hypot(dx,dy)||1;
  S.dirLock={mx:(S.e0.x+S.e1.x)/2,my:(S.e0.y+S.e1.y)/2,ux:dx/d,uy:dy/d};
  S.e0.x=A.x-16;S.e0.y=A.y-A.rad-4;    // 端点按到圆顶左上方（离墨 ~1-7px，SPR_PAD 内）
  springTryAnchor(S);
  refreshSpringGeom(S);
  var p=springAnchoredWorld(S,0);
  window.__S=S;
  return {anch:!!S.anc[0],ax:(p?+p.x.toFixed(2):null),ay:(p?+p.y.toFixed(2):null),
          cx:+A.x.toFixed(2),cy:+A.y.toFixed(2),rad:+A.rad.toFixed(2)};}
"""

S66_ANCHOR_FREE = """
()=>{var C=window.__C;
  var ty=C.y-C.rad-40;
  var S2=makeSpring(C.x-60,ty,C.x+100,ty);    // 无 dirLock：旧语义 = 离端点最近的表面点
  S2.e0.x=C.x-16;S2.e0.y=C.y-C.rad-4;
  springTryAnchor(S2);
  var p=springAnchoredWorld(S2,0);
  window.__S2=S2;
  return {anch:!!S2.anc[0],ax:(p?+p.x.toFixed(2):null),cx:+C.x.toFixed(2)};}
"""

# --------------------------------------------------------------- 组2 旋转按钮
S66_SETUP2 = """
(o)=>{
  clearAll();GRAV=2600;
  var gy=groundY,y0=gy-150;
  var r1=shapeOutline('rect',430,y0-o.hh,430+2*o.hw,y0+o.hh);
  var A=mkBoundary(r1.pts,{shape:'poly',closed:true});
  var r2=shapeOutline('rect',430+2*o.hw+o.gap,y0-o.hh,430+4*o.hw+o.gap,y0+o.hh);
  var B=mkBoundary(r2.pts,{shape:'poly',closed:true});
  A.fixed=true;B.fixed=true;
  if(A.mb)Matter.Body.setStatic(A.mb,true);
  if(B.mb)Matter.Body.setStatic(B.mb,true);
  var S=makeSpring(A.x+o.hw,A.y,B.x-o.hw,B.y);
  S.anc[0]={B:A};springAnchorOffset(S,0);
  S.anc[1]={B:B};springAnchorOffset(S,1);
  springSyncEnds(S);
  var dx=S.e1.x-S.e0.x,dy=S.e1.y-S.e0.y,d=Math.hypot(dx,dy)||1;
  S.dirLock={mx:(S.e0.x+S.e1.x)/2,my:(S.e0.y+S.e1.y)/2,ux:dx/d,uy:dy/d};
  refreshSpringGeom(S);
  window.__A=A;window.__B=B;window.__S=S;
  return {lock:!!S.dirLock,th0:+(S.th*57.29578).toFixed(2),
          sx:+S.x.toFixed(1),sy:+S.y.toFixed(1)};}
"""

S66_CANROT = """
()=>{
  var S=window.__S,A=window.__A,B=window.__B;
  var rLock=springCanRotate(S);                 // dirLock 两端拴死 -> true（R66 放行）
  var t2=makeSpring(700,200,760,200);           // 两端拴死但无方向锁 -> false（旧规则）
  t2.anc[0]={B:A};springAnchorOffset(t2,0);
  t2.anc[1]={B:B};springAnchorOffset(t2,1);
  var rBoth=springCanRotate(t2);
  var t3=makeSpring(900,200,960,200);           // 单锚 -> true
  t3.anc[0]={B:A};springAnchorOffset(t3,0);
  var rOne=springCanRotate(t3);
  var i=bodies.indexOf(t2);if(i>=0)bodies.splice(i,1);t2.dead=true;
  i=bodies.indexOf(t3);if(i>=0)bodies.splice(i,1);t3.dead=true;
  return {rLock:rLock,rBoth:rBoth,rOne:rOne};}
"""

S66_HANDLE = """
()=>{var h=document.getElementById('handle');
  var r=h.getBoundingClientRect();
  return {on:h.classList.contains('on'),cx:r.x+r.width/2,cy:r.y+r.height/2};}
"""

S66_STATE2 = """
()=>{var S=window.__S,L=S.dirLock,A=window.__A,B=window.__B;
  var ang=(L?+(Math.atan2(L.uy,L.ux)*57.29578).toFixed(2):null);
  var dev0=null,dev1=null;
  if(L){
    var p0=springAnchoredWorld(S,0),p1=springAnchoredWorld(S,1);
    dev0=+Math.abs((p0.x-L.mx)*L.uy-(p0.y-L.my)*L.ux).toFixed(4);
    dev1=+Math.abs((p1.x-L.mx)*L.uy-(p1.y-L.my)*L.ux).toFixed(4);}
  return {th:+(S.th*57.29578).toFixed(2),ath:+((A.th||0)*57.29578).toFixed(2),
          bth:+((B.th||0)*57.29578).toFixed(2),railAng:ang,dev0:dev0,dev1:dev1,
          anc0:!!(S.anc[0]&&S.anc[0].B===A),anc1:!!(S.anc[1]&&S.anc[1].B===B)};}
"""

# --------------------------------------------------------------- 组3 拖球带整体
S66_SETUP3 = """
(o)=>{
  clearAll();GRAV=2600;
  var gy=groundY,y0=gy-o.hh;
  var r1=shapeOutline('rect',430,y0-o.hh,430+2*o.hw,y0+o.hh);
  var A=mkBoundary(r1.pts,{shape:'poly',closed:true});
  var r2=shapeOutline('rect',430+2*o.hw+o.gap,y0-o.hh,430+4*o.hw+o.gap,y0+o.hh);
  var B=mkBoundary(r2.pts,{shape:'poly',closed:true});
  var S=makeSpring(A.x+A.hw,A.y,B.x-B.hw,B.y);
  S.anc[0]={B:A};springAnchorOffset(S,0);
  S.anc[1]={B:B};springAnchorOffset(S,1);
  springSyncEnds(S);
  window.__A=A;window.__B=B;window.__S=S;
  return {len:S.len};}
"""

S66_LOCK3 = """
()=>{var S=window.__S,A=window.__A,B=window.__B;
  var dx=S.e1.x-S.e0.x,dy=S.e1.y-S.e0.y,d=Math.hypot(dx,dy)||1;
  S.dirLock={mx:(S.e0.x+S.e1.x)/2,my:(S.e0.y+S.e1.y)/2,ux:dx/d,uy:dy/d};
  refreshSpringGeom(S);
  var L=S.dirLock,p0=springAnchoredWorld(S,0),p1=springAnchoredWorld(S,1);
  return {my:+L.my.toFixed(2),th:+(S.th*57.29578).toFixed(2),len0:S.len,
          ay:+A.y.toFixed(2),ax:+A.x.toFixed(2),by:+B.y.toFixed(2),bx:+B.x.toFixed(2),
          dev0:+Math.abs((p0.x-L.mx)*L.uy-(p0.y-L.my)*L.ux).toFixed(4),
          dev1:+Math.abs((p1.x-L.mx)*L.uy-(p1.y-L.my)*L.ux).toFixed(4)};}
"""

S66_STATE3 = """
()=>{var S=window.__S,A=window.__A,B=window.__B,L=S.dirLock;
  var p0=springAnchoredWorld(S,0),p1=springAnchoredWorld(S,1);
  return {my:+L.my.toFixed(2),ay:+A.y.toFixed(2),ax:+A.x.toFixed(2),
          th:+(S.th*57.29578).toFixed(3),
          by:+B.y.toFixed(2),bx:+B.x.toFixed(2),ath:+((A.th||0)*57.29578).toFixed(3),
          cur:+S.cur.toFixed(2),len:S.len,lock:!!L,
          dev0:+Math.abs((p0.x-L.mx)*L.uy-(p0.y-L.my)*L.ux).toFixed(4),
          dev1:+Math.abs((p1.x-L.mx)*L.uy-(p1.y-L.my)*L.ux).toFixed(4)};}
"""

# --------------------------------------------------------------- 组4 拖拽悬摆
S66_SETUP4 = """
()=>{
  clearAll();GRAV=2600;
  var gy=groundY,y0=gy-30;
  function rect(x){var r=shapeOutline('rect',x,y0-30,x+60,y0+30);
    return mkBoundary(r.pts,{shape:'poly',closed:true});}
  window.__F=rect(700);window.__P=rect(900);window.__M=rect(1050);window.__E=rect(1150);
  return {gy:gy};}
"""

S66_TH = """
(k)=>{var B=window[k];return {th:+((B.th||0)*57.29578).toFixed(2),y:+B.y.toFixed(1),x:+B.x.toFixed(1)};}
"""

S66_PIN = """
(o)=>{var P=window.__P;
  var th=P.th||0,c=Math.cos(th),s=Math.sin(th);
  var wx=P.x+o.glx*c-o.gly*s,wy=P.y+o.glx*s+o.gly*c;   // 抓点世界位置 = pos + R(th)·local
  return {wx:+wx.toFixed(1),wy:+wy.toFixed(1)};}
"""
# ★R143-m：本套件原来**写死**跑 index.html（`Suite(viewport=…)` 不传 html）⇒ 拿不到
#   「对着改前版本跑一遍」的能力（本项目「新套件第一件事是往旧基线上跑」那条纪律在它身上
#   一直落不了地：R143-m 的 6b 负对照第一版就是这么骗过自己的 —— 打印出来"绿"，其实跑的还是
#   现产品）。这里补上 argv[1] 透传，与其它套件一致；默认仍是 index.html。
with Suite(viewport=(1400, 900),
           html=(sys.argv[1] if len(sys.argv) > 1 else "index.html")) as s:
    pg = s.page
    pg.goto(s.url); pg.wait_for_timeout(900)

    # ---------------- 组1 锚点语义（R66b 回退：离端点最近的表面点） ----------------
    print("组1 方向锁弹簧锚点 = 离端点最近的表面点（R65 语义，R66b 回退）")
    pg.evaluate(S66_SETUP1, {"r": 40})
    pg.wait_for_timeout(1200)
    a = pg.evaluate(S66_ANCHOR_LOCK)
    top_x, top_y = a['cx'], a['cy'] - a['rad']
    chk("1a dirLock：端点按在圆顶左上，锚点=离端点最近的表面点（圆左侧，R66b 回退 R65 语义）",
        a['anch'] and a['ax'] < a['cx'] - 6,
        "锚x=%.1f 圆心x=%.1f（回退前为垂足 %.1f）" % (a['ax'], a['cx'], top_x))
    f = pg.evaluate(S66_ANCHOR_FREE)
    chk("1b 对照（无方向锁）：锚点仍是离端点最近的表面点（圆顶左侧，x 明显偏左，与 1a 一致）",
        f['anch'] and f['ax'] is not None and f['ax'] < f['cx'] - 6,
        "锚x=%.1f 圆心x=%.1f" % (f['ax'], f['cx']))

    # ---------------- 组2 悬浮旋转按钮 + 整体旋转 ----------------
    print("组2 方向锁弹簧的悬浮旋转按钮")
    st = pg.evaluate(S66_SETUP2, {"hw": 30, "hh": 30, "gap": 120})
    pg.wait_for_timeout(600)
    cr = pg.evaluate(S66_CANROT)
    chk("2a springCanRotate：dirLock 两端拴死=true（R66 放行）/ 无锁两端拴死=false / 单锚=true",
        cr['rLock'] is True and cr['rBoth'] is False and cr['rOne'] is True,
        "lock=%s both=%s one=%s" % (cr['rLock'], cr['rBoth'], cr['rOne']))
    # 真鼠标悬浮弹簧中线 -> 手柄出现；按住手柄沿圆弧拧 90°，整个装配体（含导轨）一起转。
    # 手柄悬在 pivot + (sin th,-cos th)·hh 方向上（th=0 时在正上方），a0 从手柄实际位置反推，
    # 终点 = a0+90° -> tgt = th0+90 -> 装配体恰好 +90°，与手柄悬停角度无关。
    pg.mouse.move(st['sx'], st['sy']); pg.wait_for_timeout(500)
    hd = pg.evaluate(S66_HANDLE)
    chk("2b 悬浮方向锁弹簧：旋转手柄出现（悬浮按钮）", hd['on'],
        "handle.on=%s @(%.0f,%.0f)" % (hd['on'], hd['cx'], hd['cy']))
    st0 = pg.evaluate(S66_STATE2)
    if hd['on']:
        pg.mouse.move(hd['cx'], hd['cy']); pg.wait_for_timeout(80)
        pg.mouse.down(); pg.wait_for_timeout(60)
        px0, py0 = st['sx'], st['sy']            # pivot = 弹簧中心（tAnchor）
        a0 = math.atan2(hd['cy'] - py0, hd['cx'] - px0)
        rad66 = math.hypot(hd['cx'] - px0, hd['cy'] - py0)
        for i in range(1, 7):                     # 沿圆弧拧 90°
            ang = a0 + math.pi / 2 * i / 6
            pg.mouse.move(px0 + rad66 * math.cos(ang), py0 + rad66 * math.sin(ang))
            pg.wait_for_timeout(30)
        pg.wait_for_timeout(150)
        h1 = pg.evaluate(S66_STATE2)
        pg.mouse.up(); pg.wait_for_timeout(400)
        h2 = pg.evaluate(S66_STATE2)
        dth = (h1['ath'] - st0['ath'] + 180) % 360 - 180
        drail = (h1['railAng'] - st0['railAng'] + 180) % 360 - 180
        chk("2c 拧手柄 90°：两个宿主朝向 + 导轨方向一起转（整体旋转）",
            abs(dth - 90) < 5 and abs(drail - dth) < 3
            and h1['anc0'] and h1['anc1'] and h1['dev0'] < 0.05 and h1['dev1'] < 0.05,
            "Δ宿主th=%.1f° Δ导轨=%.1f° dev=%s/%s" % (dth, drail, h1['dev0'], h1['dev1']))
        chk("2d 松手后保持整体旋转结果（吸附到 90° 整数倍，装配体不散）",
            abs((h2['ath'] % 90)) < 3 and abs((h2['railAng'] % 90)) < 3
            and h2['dev0'] < 0.05 and h2['dev1'] < 0.05,
            "ath=%.1f° rail=%.1f° dev=%s/%s" % (h2['ath'], h2['railAng'], h2['dev0'], h2['dev1']))
    else:
        chk("2c 拧手柄 90°：整体旋转", False, "手柄未出现，e2e 跳过")
        chk("2d 松手后保持整体旋转结果", False, "手柄未出现，e2e 跳过")

    # ---------------- 组3 拖任一宿主 = 垂直刚性整体 ----------------
    print("组3 方向锁装配体：拖其中一个小球，垂直方向整体一起动")
    pg.evaluate(S66_SETUP3, {"hw": 30, "hh": 30, "gap": 120})
    pg.wait_for_timeout(1200)
    lk = pg.evaluate(S66_LOCK3)
    my0, ay0, by0, ax0, bx0 = lk['my'], lk['ay'], lk['by'], lk['ax'], lk['bx']
    pg.mouse.move(430, lk['ay']); pg.wait_for_timeout(80)   # A 左边缘中点（墨线上）
    pg.mouse.down(); pg.wait_for_timeout(60)
    for i in range(1, 13):                                   # 垂直上移 50px
        pg.mouse.move(430, lk['ay'] - 50 * i / 12); pg.wait_for_timeout(30)
    h1 = pg.evaluate(S66_STATE3)
    # 3c 轴向：把 B 临时钉住（排除「弹簧力自己推/拉 B」的物理干扰——自由体会被弹力推回
    # 自然长度，cur→len，混入非搬运位移），A 水平 +40 -> 弹簧纯拉伸、B 纹丝不动
    pg.evaluate("()=>{var B=window.__B;B.fixed=true;if(B.mb)Matter.Body.setStatic(B.mb,true);}")
    pg.wait_for_timeout(150)
    for i in range(1, 9):
        pg.mouse.move(430 - 40 * i / 8, lk['ay'] - 50); pg.wait_for_timeout(25)
    h2 = pg.evaluate(S66_STATE3)
    moveA = h2['ax'] - h1['ax']; moveB = h2['bx'] - h1['bx']
    chk("3c 轴向保留拉伸语义：A 背离 B 水平拖 40，B 不被刚性搬运（钉住后位移≈0）、弹簧拉长、锚仍贴轨",
        -50 <= moveA <= -30 and abs(moveB) < 2 and h2['cur'] > lk['len0'] + 30
        and h2['dev1'] < 1.5,
        "A移%.1f B移%.1f cur=%.1f(len=%.1f) dev1=%s" % (moveA, moveB, h2['cur'], lk['len0'], h2['dev1']))
    # 解钉 B，松手回落
    pg.evaluate("()=>{var B=window.__B;B.fixed=false;if(B.mb){Matter.Body.setStatic(B.mb,false);Matter.Sleeping.set(B.mb,false);}}")
    pg.wait_for_timeout(100)
    pg.mouse.up(); pg.wait_for_timeout(1500)
    aft = pg.evaluate(S66_STATE3)
    chk("3a 按住拖 A 上移：导轨焊在被拖锚上（my≈ay），且装配宿主不悬摆（ath≈0，门③）",
        abs(h1['my'] - h1['ay']) < 3 and h1['my'] < my0 - 30 and abs(h1['ath']) < 1,
        "my=%.1f ay=%.1f（起点 %.1f）ath=%.2f°" % (h1['my'], h1['ay'], my0, h1['ath']))
    liftA, liftB = ay0 - h1['ay'], by0 - h1['by']
    chk("3b 垂直刚性：另一宿主 B 跟着被搬起（抬升量与 A 基本一致），两锚点都贴在导轨上",
        liftB > 30 and abs(liftA - liftB) < 15 and h1['dev0'] < 4 and h1['dev1'] < 4,
        "A升%.1f B升%.1f dev=%s/%s" % (liftA, liftB, h1['dev0'], h1['dev1']))
    chk("3d 松手后 A、B 都落回地面附近，方向锁仍在",
        aft['lock'] and abs(aft['ay'] - (720 - 30)) < 12 and abs(aft['by'] - (720 - 30)) < 12,
        "A.y=%.1f B.y=%.1f（地面 690）" % (aft['ay'], aft['by']))

    # ---------------- 组4 拖拽悬摆 ----------------
    print("组4 按抓点位置悬摆：提角转 / 提中间不转 / 平衡区不转 / 贴地不转")
    pg.evaluate(S66_SETUP4)
    pg.wait_for_timeout(1000)
    # 4a 贴地拖：底边始终贴地 -> 永不转
    pg.mouse.move(700, 690); pg.wait_for_timeout(80)
    pg.mouse.down(); pg.wait_for_timeout(40)
    for i in range(1, 13):
        pg.mouse.move(700 + 120 * i / 12, 690); pg.wait_for_timeout(30)
    pg.wait_for_timeout(500)
    t = pg.evaluate("""()=>{var F=window.__F;return {th:+((F.th||0)*57.29578).toFixed(2),y:+F.y.toFixed(1)};}""")
    pg.mouse.up(); pg.wait_for_timeout(600)
    chk("4a 贴地拖（滑行 120px）：不转（悬空门）", abs(t['th']) < 2,
        "th=%.2f° y=%.1f" % (t['th'], t['y']))
    # 4b 提左上角：角转到最上面（thEq=45°，死区内停 -> 33°~45°），抓点始终钉在指针
    pg.mouse.move(900, 660); pg.wait_for_timeout(80)         # P 左上角
    pg.mouse.down(); pg.wait_for_timeout(40)
    for i in range(1, 9):
        pg.mouse.move(900, 660 - 200 * i / 8); pg.wait_for_timeout(25)
    pg.wait_for_timeout(1800)
    t = pg.evaluate(S66_TH, "__P")
    pin = pg.evaluate(S66_PIN, {"glx": -30, "gly": -30})
    pg.mouse.up(); pg.wait_for_timeout(800)
    chk("4b 提着左上角悬空：角转到最上（th 逼近 45°，力臂死区内收住），抓点钉在指针 (900,460)",
        25 < t['th'] < 50 and abs(pin['wx'] - 900) < 8 and abs(pin['wy'] - 460) < 8,
        "th=%.1f° 抓点(%.1f,%.1f)" % (t['th'], pin['wx'], pin['wy']))
    # 4c 提顶边中点：力臂=0（且 thEq=0）-> 不转
    pg.mouse.move(1080, 660); pg.wait_for_timeout(80)
    pg.mouse.down(); pg.wait_for_timeout(40)
    for i in range(1, 9):
        pg.mouse.move(1080, 660 - 200 * i / 8); pg.wait_for_timeout(25)
    pg.wait_for_timeout(1500)
    t = pg.evaluate(S66_TH, "__M")
    pg.mouse.up(); pg.wait_for_timeout(600)
    chk("4c 提着顶边中点悬空：不转（平衡区，力臂 0）", abs(t['th']) < 3, "th=%.2f°" % t['th'])
    # 4d 提偏心 6px（< 死区 0.3×30=9）：平衡区 -> 不转
    pg.mouse.move(1174, 660); pg.wait_for_timeout(80)
    pg.mouse.down(); pg.wait_for_timeout(40)
    for i in range(1, 9):
        pg.mouse.move(1174, 660 - 200 * i / 8); pg.wait_for_timeout(25)
    pg.wait_for_timeout(1500)
    t = pg.evaluate(S66_TH, "__E")
    pg.mouse.up(); pg.wait_for_timeout(600)
    chk("4d 提偏心 6px（平衡区内）：不转，方便普通拖动", abs(t['th']) < 3, "th=%.2f°" % t['th'])

    # ---------------- 组5 R67：法向刚性（拖动期间不脱钩）+ 方向恒定 ----------------
    print("组5 R67：固定方向后法向刚性（拖到位按住也不脱钩）+ 方向始终不变")
    pg.evaluate(S66_SETUP3, {"hw": 30, "hh": 30, "gap": 120})
    pg.wait_for_timeout(1200)
    lk5 = pg.evaluate(S66_LOCK3)
    th5_0 = lk5['th']
    x0, y0 = grab_pt_A(pg)                       # A 左边缘中点（墨线上）
    pg.mouse.move(x0, y0); pg.wait_for_timeout(80)
    pg.mouse.down(); pg.wait_for_timeout(60)
    for i in range(1, 13):                        # 上移 200px
        pg.mouse.move(x0, y0 - 200 * i / 12); pg.wait_for_timeout(30)
    # 到位后按住不动 1s：旧版 d≈0 触发死区 return，B 被重力拉离导轨（探针实测 19.9px 间隙）
    worst_dev = 0
    for i in range(10):
        pg.wait_for_timeout(100)
        st5 = pg.evaluate(S66_STATE3)
        worst_dev = max(worst_dev, st5['dev1'])
    held5 = pg.evaluate(S66_STATE3)
    pg.mouse.up(); pg.wait_for_timeout(1500)
    aft5 = pg.evaluate(S66_STATE3)
    chk("5a 拖到位按住不动 1s：另一宿主 B 始终贴住导轨（不脱钩；旧版 ~20px 间隙）",
        worst_dev < 2 and held5['dev1'] < 2,
        "按住期间 dev1 峰值 %.1fpx（旧版 19.9px）" % worst_dev)
    chk("5b 固定方向 = 方向恒定：拖动中与松手后弹簧朝向都不变",
        abs(held5['th'] - th5_0) < 0.5 and abs(aft5['th'] - th5_0) < 0.5,
        "th %.2f° -> 按住 %.2f° -> 松手 %.2f°" % (th5_0, held5['th'], aft5['th']))

    # ---------------- 组6 R67：右键命中分层 W > S > T（弹簧不抢物体的右键）----------------
    print("组6 R67：右键归属 —— 物体永远优先于弹簧，每个物体都能单独调参")
    # 旧实现一趟循环里按 bodies 数组顺序「命中即 return」：先建的弹簧会抢走后建物体的右键，
    # 物体自己的 3 条参数被弹簧的 2 条（k/L₀）挡住 = 用户原话「参数没有之前那么多了，去哪里了」。
    SET6 = """
    (o)=>{clearAll();GRAV=2600;
      var y0=groundY-40;
      var r1=shapeOutline('rect',430,y0-30,430+60,y0+30);
      var A=mkBoundary(r1.pts,{shape:'poly',closed:true});
      var S,B;
      if(o.sfirst){
        S=makeSpring(A.x+30,A.y,600,A.y);S.anc[0]={B:A};springAnchorOffset(S,0);springSyncEnds(S);
        var r2=shapeOutline('rect',600,y0-30,600+60,y0+30);B=mkBoundary(r2.pts,{shape:'poly',closed:true});
      }else{
        var r2=shapeOutline('rect',600,y0-30,600+60,y0+30);B=mkBoundary(r2.pts,{shape:'poly',closed:true});
        S=makeSpring(A.x+30,A.y,B.x-B.hw,A.y);S.anc[0]={B:A};springAnchorOffset(S,0);
      }
      S.anc[1]={B:B};springAnchorOffset(S,1);springSyncEnds(S);
      window.__A=A;window.__B=B;window.__S=S;
      return bodies.map(function(b){return b.kind;}).join(',');}
    """
    PT6 = """
    ()=>{var S=window.__S,B=window.__B,p1=springAnchoredWorld(S,1);
      return {p1:[p1.x,p1.y],ink:nearInk(B,p1.x,p1.y),
              mid:[(S.e0.x+S.e1.x)/2,(S.e0.y+S.e1.y)/2]};}
    """
    MENU6 = """()=>{var mb=(typeof menuBody!=='undefined')?menuBody:null;
      return {on:document.getElementById('menu').classList.contains('on'),
              who:mb===window.__A?'A':(mb===window.__B?'B':(mb===window.__S?'S':'?'))};}"""
    PRM6 = """()=>{var B=(typeof paramBody!=='undefined')?paramBody:null;
      function snap(){
        var rows=document.querySelectorAll('#prows .prow'),labs=[],phy=[],extra=[],heads=[];
        for(var i=0;i<rows.length;i++){
          var e=rows[i].querySelector('.plab');var t=e?e.textContent.trim():null;
          labs.push(t);
          /* ★R133：参数面板末尾多了一块**纯视觉**的「运动轨迹」区块（`#ptrail`，
             用户要求「每个物体的参数面板里也能单独开启和关闭该物体的轨迹」）。
             它不是物理参数、不参与归属通道，故单列到 extra；
             6b/6c 想守的是「物理参数没被弹簧抢走」，不该被一个视觉行带红。
             ★★R143-m：同理再把**折叠头** `#pphys`（「物理参数」）单列到 heads ——
             它是区块标题、不是一个参数（用户逐字要求这三项「进一级下拉框，展开后才显示」）。*/
          if(rows[i].id==='ptrail')extra.push(t);
          else if(rows[i].id==='pphys')heads.push(t);
          else phy.push(t);
        }
        return {rows:rows.length,labs:labs,phys:phy,extra:extra,heads:heads};
      }
      var col=snap();
      /* ★★R143-m（**规格变更，产品没错**）：用户逐字「摩擦系数，弹性，空气阻力这三项统一再进
         一级下拉框，物理参数，展开后才显示」⇒ W 体面板默认**不再渲染**那三行，只留一行折叠头。
         6b 的原意是「本体参数行 == 完整清单、且**不含**弹簧的 k/L₀/D」——
         收起态量不到那三行 ⇒ 这里补一次展开再量一遍，把原来的牙**补回来**（不是放宽）。 */
      var dd=document.querySelector('#pphys [data-physsw]');
      var exp=null;
      if(dd){dd.click();exp=snap();}
      return {who:B===window.__A?'A':(B===window.__B?'B':(B===window.__S?'S':'?')),
              rows:col.rows,labs:col.labs,phys:col.phys,extra:col.extra,heads:col.heads,
              rowsExp:exp?exp.rows:null,physExp:exp?exp.phys:null,
              headsExp:exp?exp.heads:null,extraExp:exp?exp.extra:null};}"""

    def rc6(x, y):
        """完整右键链路：hover -> contextmenu 开菜单 -> 点「参数」-> 读面板归属与行数。"""
        pg.mouse.move(x - 3, y - 3); pg.wait_for_timeout(60)
        pg.mouse.move(x, y); pg.wait_for_timeout(150)
        pg.mouse.click(x, y, button='right'); pg.wait_for_timeout(220)
        m = pg.evaluate(MENU6); pr = {"who": "-", "rows": 0}
        if m["on"]:
            it = pg.query_selector('#menu [data-act="param"]')
            if it and 'hide' not in (it.get_attribute('class') or ''):
                it.click(); pg.wait_for_timeout(220); pr = pg.evaluate(PRM6)
        pg.evaluate("closeMenu();closeParams();"); pg.wait_for_timeout(80)
        return m, pr

    # R77 收尾：这条断言里写死的「3 条」是 R66 当时的口径。之后 W 体多了一条可调参数
    # 「空气阻力 air」（用户要求空气阻力可调，出厂默认 R73-C 起为 0）⇒ 现在是 4 条。
    # 修法**不是**把 3 直接改成 4（那只是把数字挪到新的实测值上，下次加参数又过期），
    # 而是把判据钉在**行名集合**上：面板列出来的必须正好是 W 体自己的那几条参数，
    # 且**不含**弹簧的 k/L₀/D —— 这才是 6b 想守的东西（归属没被弹簧抢走）。
    # 行名由 `appendPairRow`/主参数行渲染，实测顺序 = PARAM_DEFS 里 W 体的注册顺序。
    W6_LABS = ["质量 mass", "摩擦系数 μ", "弹性 bounce", "空气阻力 air"]
    # ★R133：每个物体的参数面板都多了一块**纯视觉**的「运动轨迹」区块（`#ptrail`），
    #   这是用户点名的新需求（「每个物体的参数面板里也能单独开启和关闭该物体的轨迹」）。
    #   所以 6b/6c 的判据改成：**物理参数行**必须逐字逐序 == 清单（且不含弹簧的 k/L₀/D），
    #   附加行**只允许**是这个具名的轨迹块。★不是把「4」改成「5」——
    #   那只是把数字挪到新的实测值上，下次再加参数/加视觉块又过期（R77 已为此改过一次）。
    TRAIL6_LABS = ["运动轨迹"]
    for tag6, sf6 in (("弹簧后建", False), ("弹簧先建", True)):
        ord6 = pg.evaluate(SET6, {"sfirst": sf6}); pg.wait_for_timeout(1000)
        q6 = pg.evaluate(PT6)
        chk("6a %s：探针构型有效（锚点落在 B 的墨线上）" % tag6, q6["ink"],
            "bodies=%s 锚点=%s" % (ord6, [round(v, 1) for v in q6["p1"]]))
        m6, p6 = rc6(q6["p1"][0], q6["p1"][1])
        # ★R143-m：判据分三层，逐条都钉在**行名集合**上（不钉数字）：
        #   ① 收起态（出厂默认）：可见物理参数行 == ["质量 mass"]，另有折叠头 ["物理参数"]
        #   ② 展开态：物理参数行 == W6_LABS 四条 —— 这一层就是 R77 原来那条牙
        #      （弹簧的 k/L₀/D 没被抢走）
        #   ③ 附加行只允许是具名的「运动轨迹」
        W6_COLLAPSED = ["质量 mass"]
        W6_HEADS = ["物理参数"]
        ok6b = (m6["who"] == "B" and p6["who"] == "B"
                and p6["phys"] == W6_COLLAPSED and p6["extra"] == TRAIL6_LABS
                and p6["heads"] == W6_HEADS
                and p6["physExp"] == W6_LABS and p6["extraExp"] == TRAIL6_LABS
                and p6["headsExp"] == W6_HEADS)
        chk("6b %s：右键物体（贴着弹簧端点）归属物体；收起 = %s + %s；展开 = %d 条完整清单（不含弹簧的 k/L₀/D）"
            % (tag6, W6_COLLAPSED, W6_HEADS, len(W6_LABS)),
            ok6b,
            "菜单=%s 面板=%s 收起=%s｜头=%s｜附加=%s  展开=%s｜头=%s"
            % (m6["who"], p6["who"], p6["phys"], p6["heads"], p6["extra"],
               p6["physExp"], p6["headsExp"]))
        m7, p7 = rc6(q6["mid"][0], q6["mid"][1])
        # R71④ 起弹簧多了一条「阻尼 D」参数（用户要求阻尼可调到 0）—— k / L₀ / D 共 3 条。
        # ★R133：`phys` 已剔除轨迹块 ⇒ 这里仍按 3 条量；并显式加「不含 W 体任何一行」，
        #   补住原来只量计数、不量行名的洞。
        chk("6c %s：右键弹簧中段仍归属弹簧、本体参数 3 条（k / L₀ / D）且不含物体的行" % tag6,
            m7["who"] == "S" and len(p7["phys"]) == 3
            and p7["extra"] == TRAIL6_LABS
            and not [l for l in p7["phys"] if l in W6_LABS],
            "菜单=%s 行数=%s 本体=%s 附加=%s"
            % (m7["who"], p7["rows"], p7["phys"], p7["extra"]))

    print("PAGEERRORS:", s.pageerrors[:3])
    chk("9a 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))

    print("================================")
    if FAILED:
        print("R66_ALL_OK: False  失败项：%s" % FAILED)
    else:
        print("R66_ALL_OK: True")
