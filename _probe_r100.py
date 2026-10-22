# -*- coding: utf-8 -*-
"""_probe_r100.py —— R100 轮（器件精修）的回归入口。

覆盖用户本轮七条里的六条（第⑦条「继续做其他器件」没有可判据的产物）：
  组 A  R100① 轻质杆能和物体直接连接（尺子本体在 `_diag_r100d_rodlink.py`，**不复制第二份**）
  组 B  R100① 连带修的**杆被积分两次**（旧 bug，实测位移比 1:2.05）
  组 C  R100② 器件 chip 的图标都放大到 30px（行级规则，逐枚确认没有被内联样式漏掉）
        ★R101⑦ 之后 chip 从 3 枚变 5 枚（新增 光滑铰链 / 轻绳）⇒ 判据从「恰好 3 枚」
          改成「与 DEVICES 表**一一对应**」（数量、id 集合、尺寸三项一起卡）。
          这是**有意新增器件**导致旧期望过时（同组 D 的 beltangle），不是产品回归；
          但故意**不**改成 `len(chips) >= 3` —— 那样「多出来一枚没登记的 chip」也骗得过去。
  组 D  R100③ 传送带参数面板**只有**「带速」（负对照：普通 W 仍发四条）
  组 E  R100④ 传送带轮廓 = 体育场形带体 + 两端闭合整圆滚轮（hook 画布笔迹量**产物**）
  组 F  R100⑤ 传送带两端可像杆那样拖长短（几何 + 长度 clamp + 手柄归属）
  组 G  R100⑥ 球放到传送带上被带走（用户流程：带子出厂就在转，球从上方落下）

用法：python _probe_r100.py [html]
       （sys.argv[1] = 基线 html；变异测试靠它把尺子跑在被改坏的副本上）
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite
from _diag_r100d_rodlink import rodlink_group

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
print("R100 probe baseline: %s" % HTML)

# ---------------------------------------------------------------- 组 B：杆积分唯一性
# 量法（不靠公式、不靠猜）：关掉杆的每体重力、无锚定、给一个初始 vy —— 从此刻起它只受耗散影响。
# 钩住 rodIntegrate 累计它自己搬了多少位移 Σ|Δ(x,y)|；同时在 rAF 层累计观察到的总位移。
# 1:1 ⇒ 只有 rodIntegrate 在积分；1:2 ⇒ stepPhysics 每帧（dt=1/60）也在搬（旧 bug）。
ROD_INTEG = """()=>{
  ensureMatter&&ensureMatter();clearAll();
  var R=makeRod(500,200,0,0);setRodLen(R,170,true);
  R.grav=0; R.vy=300; R.vx=0; R.om=0;
  window.__R=R;
  var M={integ:0,observe:0,frames:0};
  window.__M=M;
  var _i=rodIntegrate;
  rodIntegrate=function(B,dt){var x0=B.x,y0=B.y;var r=_i(B,dt);
    if(B===R)M.integ+=Math.hypot(B.x-x0,B.y-y0);return r;};
  var px=R.x,py=R.y;
  (function obs(){
    if(R){M.observe+=Math.hypot(R.x-px,R.y-py);px=R.x;py=R.y;M.frames++;}
    requestAnimationFrame(obs);
  })();
  return {y0:R.y,vy0:R.vy};}"""

ROD_INTEG_READ = """()=>{var R=window.__R,M=window.__M;
  return {y:+R.y.toFixed(2),vy:+(R.vy||0).toFixed(2),
          integ:+M.integ.toFixed(2),observe:+M.observe.toFixed(2),
          ratio:+(M.observe/Math.max(1e-9,M.integ)).toFixed(3)};}"""

# ---------------------------------------------------------------- 组 C：器件 chip 图标
CHIPS = """()=>{
  var out=[];
  var bs=document.querySelectorAll('#dsub .tbtn');
  for(var i=0;i<bs.length;i++){
    var s=bs[i].querySelector('svg');
    out.push({dev:bs[i].getAttribute('data-device'),
              w:s?getComputedStyle(s).width:null,h:s?getComputedStyle(s).height:null,
              sw:s?s.getAttribute('stroke-width'):null});
  }
  return out;}"""

# ---------------------------------------------------------------- 组 D：参数面板
PARDEF = """()=>{
  ensureMatter&&ensureMatter();clearAll();
  var belt=placeDevice('belt',520,600);
  var W=mkBoundary([[160,540],[240,540],[240,580],[160,580]],{shape:'poly',closed:true});
  window.__P={belt:paramDef(belt),w:paramDef(W)};
  return window.__P;}"""

# ---------------------------------------------------------------- 组 E：轮廓笔迹
# 直接调产品的 drawBeltBody，把 canvas 路径 API 的入参全部录下来 —— 量的是**产物**
# （画布命令序列），不是「函数被调用了」。
OUTLINE = """()=>{
  ensureMatter&&ensureMatter();clearAll();
  var B=placeDevice('belt',520,600);
  var cap=[];
  var P=CanvasRenderingContext2D.prototype;
  var oa=P.arc,om=P.moveTo,ol=P.lineTo;
  P.arc=function(x,y,r,a0,a1,c){cap.push(['arc',x,y,r,a0,a1,!!c]);return oa.apply(this,arguments);};
  P.moveTo=function(x,y){cap.push(['moveTo',x,y]);return om.apply(this,arguments);};
  P.lineTo=function(x,y){cap.push(['lineTo',x,y]);return ol.apply(this,arguments);};
  try{cvx.save();cvx.setTransform(1,0,0,1,0,0);cvx.translate(B.x,B.y);
      drawBeltBody(B,false);cvx.restore();}
  finally{P.arc=oa;P.moveTo=om;P.lineTo=ol;}
  return {hw:+B.hw.toFixed(2),hh:+B.hh.toFixed(2),th:+(B.th||0).toFixed(4),cap:cap};}"""

# ---------------------------------------------------------------- 组 F：两端拖长
BELT_LEN = """()=>{
  ensureMatter&&ensureMatter();clearAll();
  var B=placeDevice('belt',520,600);
  window.__B2=B;
  // 镜像板宽度读数（Matter 体 bounds）——**三次不同长度各读一次**。
  // 这是 F6 的关键：只有一个读数时，「镜像板停在出生那一刻」的坏实现也能蒙对其中一个值
  // （R100⑤ 初版判据就栽在这儿：读数在 ④ 之后取、期望却按 ① 的 hw 算，数字对不上就误判成产品 bug）。
  // 三态（260 / 400 / 200）互不相等 ⇒ 想通过就必须**真的跟着长度重建**。
  var mbw=function(X){return (X.mb&&X.mb.bounds)?+(X.mb.bounds.max.x-X.mb.bounds.min.x).toFixed(2):0;};
  var mbSpawn=mbw(B);                                   // 出生宽度（len=BELT_SPAWN_LEN=260）
  // ① 不触发 clamp：把被拖端摆到「远端 + 400px 水平」，看两端是不是按指针/远端就位
  setBeltEnds(B, 520,600, 920,600, true);
  var eA=[beltEndWorld(B,0),beltEndWorld(B,1)];
  var lenA=+B.len.toFixed(2),hwA=+B.hw.toFixed(2),mbA=mbw(B);
  // ② 超长 ⇒ 必须被夹到 BELT_MAX_LEN；顺带看**钉死端**是否原地不动（槽位角色）
  setBeltEnds(B, 520,600, 520+9000,600, true);
  var lenMax=+B.len.toFixed(2);
  var pinX=+beltEndWorld(B,1).x.toFixed(2);             // slot0 = 钉死端 ⇒ 它必须还在 520
  // ③ 过短 ⇒ 必须被夹到 BELT_MIN_LEN
  setBeltEnds(B, 520,600, 524,600, true);
  var lenMin=+B.len.toFixed(2);
  // ④ pts 必须跟着长度走（渲染/手写 SAT/beltFaceTouch 三处都读它）
  setBeltEnds(B, 520,600, 720,600, true);
  var hw4=+B.hw.toFixed(2),p4=B.pts.map(function(p){return [+p[0].toFixed(2),+p[1].toFixed(2)];});
  var mb4=mbw(B);
  return {min:BELT_MIN_LEN,max:BELT_MAX_LEN,spawn:BELT_SPAWN_LEN,
          eA:[eA[0],eA[1]],lenA:lenA,hwA:hwA,mbA:mbA,mbSpawn:mbSpawn,
          lenMax:lenMax,lenMin:lenMin,pinX:pinX,hw4:hw4,pts4:p4,mb4:mb4,
          bnd:BND_INK};}"""

# ---------------------------------------------------------------- 组 G：球被带走
# ★尺子重新定界（R100 本轮实测）：旧判据把「末次读数」当稳态 —— 但带子是**有限长**的
#   （spawn 260px），球被带走 ~154px 后必然从远端滚出去、落到地面（实测 y 691.69 = 地板）。
#   拿「离开带子之后」的读数去判「贴面带面 ±6px / 稳态速度」，判的是自由落体与地面滚动，
#   与「球是否被带动」无关 —— 用户报的是「球会往回滚」（方向），不是「球永远不离开带子」。
#   ⇒ 判据一律**只在球还在带面上时**量（x 落在带面内、且没掉下去），离开带子本身是合法结局，
#     并且要反过来断言它确实被带到了远端（否则「球被冻住」也能骗过窗口内的判据）。
BALL_SETUP = """()=>{
  ensureMatter&&ensureMatter();clearAll();
  var B=placeDevice('belt',520,600);
  var r=26,sx=470;
  // ★2026-09-19 / R101② 连带修（**夹具瞬态**，不是产品回归）：
  //   出生高度原为「带面上方 144px」（sy=420）。R101② 把 BELT_GRIP_TAU 0.02→0.004 之后，
  //   球在带面上的**水平**速度从 230px/s 提到 260px/s（正是要修的那件事），于是它更早走完
  //   这段带子 —— 100ms 采样的「末 3 个在带采样点」窗口就正好落在「144px 自由落体 + 恢复
  //   系数」那次弹跳的尾巴上（实测 y 在 549.8~557.6 之间跳 ⇒ G5 读到 9.51）。
  //   定性证据在 `_diag_r101j_beltrest.py`（同夹具、只改出生高度、50ms 采样）：
  //     · 144px 落差：y 从 415 一路弹到 552/522/555/550/**558**，t=800ms 起稳在 559.36（Δ=+0.01）；
  //     · 8px 落差：y 从第一帧起就是 559.36（Δ=+0.01），且此后再不振荡；
  //     · 负对照（出生点在带面**之下** 6px）：同样被正常推出到 559.36。
  //   ⇒ 弹跳是与「带面牵引 / 贴面几何」完全无关的瞬态，把它从 G5 的窗口里拿掉之后，
  //     G5 量的才是那条几何关系本身（球心 = beltTop − r − 2·BND_INK）。
  //   ★改夹具必须重做变异测试（§28.5）：本次重跑了 `mut_r101_nodrag`（关 beltDragMatter）
  //     ⇒ G1/G4/G6 仍红（见 _reg_all.sh 的登记注释）。
  var rest=B.y-B.hh-BND_INK-(r+BND_INK);
  var sy=rest-8;
  var pts=[];
  for(var i=0;i<32;i++){var t=i/32*6.2832;pts.push([sx+Math.cos(t)*r,sy+Math.sin(t)*r]);}
  var K=mkBoundary(pts,{shape:'circle',rad:r,closed:true});
  window.__B=B;window.__K=K;
  return {conv:B.conv,beltTop:+(B.y-B.hh).toFixed(1),hh:B.hh,rest:+rest.toFixed(2),ballY:K.y,r:r,bnd:BND_INK,
          lx:+beltEndWorld(B,1).x.toFixed(2),rx:+beltEndWorld(B,0).x.toFixed(2)};}"""

BALL_READ = """()=>{var K=window.__K,B=window.__B;
  return {x:+K.x.toFixed(2),y:+K.y.toFixed(2),vx:+(K.vx||0).toFixed(1),
          vy:+(K.vy||0).toFixed(1),sleep:!!(K.mb&&K.mb.isSleeping),
          conv:B.conv,mbvx:+((K.mb?K.mb.velocity.x:0)*60).toFixed(1)};}"""


def main(viewport=(1400, 900), html=None):
    html = html or HTML
    with Suite(viewport=viewport, html=html) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)

        # ============================ 组 A 杆连接（R100①）============================
        print("\n---- 组 A 轻质杆能和物体直接连接（R100①）----")
        rodlink_group(s, pg)

        # ============================ 组 B 杆积分唯一性 ============================
        print("\n---- 组 B 杆只被积分一次（R100① 连带修的旧 bug）----")
        st = pg.evaluate(ROD_INTEG)
        print("SETUP %s" % st)
        pg.wait_for_timeout(700)
        r = pg.evaluate(ROD_INTEG_READ)
        print("  %s" % r)
        s.chk("B1 rodIntegrate 的位移 == 观察到的总位移（比值 ≈ 1，不是 2）",
              r["integ"] > 40 and 0.9 <= r["ratio"] <= 1.1,
              "integ=%.2f observe=%.2f ratio=%.3f（旧 bug 实测 2.05）"
              % (r["integ"], r["observe"], r["ratio"]))

        # ============================ 组 C chip 图标 ==============================
        print("\n---- 组 C 器件 chip 的图标都放大到 30px（R100②；R101⑦ 起 5 枚）----")
        pg.click("#ttoggle"); pg.wait_for_timeout(150)
        pg.click('#trow [data-tool="device"]'); pg.wait_for_timeout(250)
        chips = pg.evaluate(CHIPS)
        ids = pg.evaluate("()=>(typeof DEVICES!=='undefined')?DEVICES.map(function(d){return d.id;}):null")
        print("  %s" % chips)
        print("  DEVICES=%s" % ids)
        got = [c["dev"] for c in chips]
        s.chk("C1 器件行 chip 与 DEVICES 表**一一对应**（表几项就几枚，无漏无多）、图标 30×30",
              ids is not None and len(chips) == len(ids) and sorted(got) == sorted(ids)
              and all(c["w"] == "30px" and c["h"] == "30px" for c in chips),
              "chip=%s（%d 枚） / DEVICES=%s（%d 项）"
              % (got, len(chips), ids, len(ids) if ids else -1))
        s.chk("C2 线宽同步收到 1.8（30px 图标配 2.2 会糊）",
              all(c["sw"] == "1.8" for c in chips),
              "stroke-width=%s" % [c["sw"] for c in chips])

        # ============================ 组 D 参数面板 ================================
        print("\n---- 组 D 传送带参数面板只有「带速」（R100③）----")
        pd = pg.evaluate(PARDEF)
        print("  %s" % pd)
        # ★2026-09-19 / R101③ 重新定界（别把它当成回归）：
        #   用户在新一轮里明确追加了一条要求 ——「传送带……角度调节……也可以在里面的参数设置中
        #   调节」，于是 R101③ 给带子加了 `beltangle` 参数行（**显式用户要求**，见 INVARIANTS §37）。
        #   本判据的**守护目的**没变：带子不能被那四个通用旋钮（质量/摩擦/弹性/空气阻力）污染。
        #   所以断言从「只有 convspeed」改成「只有 convspeed + beltangle」，并逐条列出白名单
        #   —— 这样将来再多一行也会红，而不是被 `==` 之外的东西悄悄放过。
        s.chk("D1 传送带的参数面板**只有** convspeed + beltangle（R101③ 追加角度行后重新定界）",
              pd["belt"] == ["convspeed", "beltangle"], "paramDef(belt)=%s" % pd["belt"])
        # 负对照：普通 W（用户画的方块）必须**照旧**发那四条 —— 证明我们是给带子开了特例，
        # 而不是把整个 kind==='W' 分支砍成只剩一条（那会把所有边界物体的面板都掏空）。
        s.chk("D2 负对照：普通 W 方块仍发 4 条（质量/摩擦/弹性/空气阻力）",
              len(pd["w"]) == 4 and "wmass" in pd["w"] and "convspeed" not in pd["w"],
              "paramDef(W)=%s" % pd["w"])

        # ============================ 组 E 轮廓 ====================================
        print("\n---- 组 E 传送带轮廓 = 体育场形 + 两端闭合整圆滚轮（R100④）----")
        ol = pg.evaluate(OUTLINE)
        hw, hh = ol["hw"], ol["hh"]
        ex = max(1.0, hw - hh)          # 滚轮圆心偏移：外缘 = ±hw（与 drawBeltBody 同一个式子）
        arcs = [c for c in ol["cap"] if c[0] == "arc"]
        segs = [c for c in ol["cap"] if c[0] in ("moveTo", "lineTo")]
        print("  hw=%.1f hh=%.1f ⇒ 滚轮圆心 ±%.1f 半径 %.1f；弧 %d 条 / 直线 %d 条"
              % (hw, hh, ex, hh, len(arcs), len(segs)))
        for c in ol["cap"][:7]:
            print("     %s" % c)
        full = [c for c in arcs if abs(abs(c[5] - c[4]) - 6.2832) < 0.02]
        half = [c for c in arcs if abs(abs(c[5] - c[4]) - 3.1416) < 0.02]
        s.chk("E1 两端各一个**闭合整圆**滚轮（圆心 ±(hw−hh)、半径 hh）",
              len(full) == 2
              and sorted(round(c[1], 1) for c in full) == [round(-ex, 1), round(ex, 1)]
              and all(abs(c[2]) < 0.01 and abs(c[3] - hh) < 0.01 for c in full),
              "整圆 %d 条，圆心/半径 %s（want ±%.1f, r=%.1f）"
              % (len(full), [[c[1], c[2], c[3]] for c in full], ex, hh))
        s.chk("E2 带体是两个半圆帽 + 上下切线（体育场形）",
              len(half) == 2
              and sorted(round(c[1], 1) for c in half) == [round(-ex, 1), round(ex, 1)]
              and all(abs(c[3] - hh) < 0.01 for c in half),
              "半圆 %d 条，%s" % (len(half), [[c[1], c[2], c[3]] for c in half]))
        wantSegs = [[-ex, -hh], [ex, -hh], [-ex, hh]]
        s.chk("E3 上下切线恰好落在带面两端（−ex,±hh）——不是手画的多边形",
              len(segs) >= 3
              and all(abs(segs[i][1] - wantSegs[i][0]) < 0.01
                      and abs(segs[i][2] - wantSegs[i][1]) < 0.01 for i in range(3)),
              "前三条直线 %s（want %s）" % (segs[:3], wantSegs))

        # ============================ 组 F 两端拖长 ================================
        print("\n---- 组 F 传送带两端可像杆那样拖长短（R100⑤）----")
        bl = pg.evaluate(BELT_LEN)
        print("  %s" % bl)
        gotA = sorted([(round(p["x"], 1), round(p["y"], 1)) for p in bl["eA"]])
        s.chk("F1 摆两端后，端点恰好落在「远端」与「指针」上（各 <0.5px）",
              gotA == [(520.0, 600.0), (920.0, 600.0)],
              "端点 %s（want (520,600) 与 (920,600)）" % gotA)
        s.chk("F2 长度与 hw 跟着走（len=400 ⇒ hw=200）",
              abs(bl["lenA"] - 400) < 0.5 and abs(bl["hwA"] - 200) < 0.5,
              "len=%.2f hw=%.2f" % (bl["lenA"], bl["hwA"]))
        s.chk("F3 超长被夹到 BELT_MAX_LEN",
              abs(bl["lenMax"] - bl["max"]) < 0.5,
              "len=%.2f BELT_MAX_LEN=%s" % (bl["lenMax"], bl["max"]))
        s.chk("F4 过短被夹到 BELT_MIN_LEN",
              abs(bl["lenMin"] - bl["min"]) < 0.5,
              "len=%.2f BELT_MIN_LEN=%s" % (bl["lenMin"], bl["min"]))
        s.chk("F5 pts 本地矩形跟着长度走（渲染/手写 SAT/beltFaceTouch 三处都读它）",
              abs(bl["pts4"][1][0] - 100) < 0.5 and abs(bl["pts4"][0][0] + 100) < 0.5,
              "pts=%s（hw=%.1f）" % (bl["pts4"], bl["hw4"]))
        # F6 三态：镜像板宽度必须跟着**每一次**长度重建，而不是停在出生那一刻。
        # 期望值全部由页面自己的 BND_INK 与实测 hw 推出来（尺子不抄产品常数）：
        #   Matter 体 = 本地矩形凸包外扩 BND_INK ⇒ 宽 = 2·(hw + BND_INK)（实测 hh 方向亦然）。
        # 三态互不相等（264.65 / 404.65 / 204.65）⇒ 「冻结在出生值」的实现至多蒙对一个。
        ink = float(bl["bnd"])
        want = {"mbSpawn": 2 * (bl["spawn"] / 2.0 + ink),
                "mbA":     2 * (bl["hwA"] + ink),
                "mb4":     2 * (bl["hw4"] + ink)}
        s.chk("F6a 镜像板宽度 == 2·(hw+BND_INK)@出生（len=260）",
              abs(bl["mbSpawn"] - want["mbSpawn"]) < 3.0,
              "mb=%.2f 期望 %.2f（BND_INK=%.3f）" % (bl["mbSpawn"], want["mbSpawn"], ink))
        s.chk("F6b 拉长到 len=400 后镜像板跟着重建",
              abs(bl["mbA"] - want["mbA"]) < 3.0,
              "mb=%.2f 期望 %.2f" % (bl["mbA"], want["mbA"]))
        s.chk("F6c 缩到 len=200 后镜像板跟着重建（三态互异，排除「恒等于出生值」）",
              abs(bl["mb4"] - want["mb4"]) < 3.0,
              "mb=%.2f 期望 %.2f；三态 %s" % (bl["mb4"], want["mb4"],
              [bl["mbSpawn"], bl["mbA"], bl["mb4"]]))
        s.chk("F7 槽位角色：钉死端在超长拖拽后仍原地（负对照）",
              abs(bl["pinX"] - 520.0) < 1.0,
              "钉死端 x=%.2f（want 520；若槽位写反，被夹的会是这一端）" % bl["pinX"])

        # ============================ 组 G 球被带走 ================================
        print("\n---- 组 G 球放到传送带上被带走（R100⑥）----")
        g = pg.evaluate(BALL_SETUP)
        print("  SETUP %s" % g)
        place_y = float(g["beltTop"]) - float(g["r"]) - 2 * float(g["bnd"])
        # 夹具自证：探针自己按「名义量」重算了一次期望值，产品的 rest 是同一式子 —— 两者必须
        # 逐位一致，否则「夹具的自证」这句话就是空的（初态推导期望 == 派生量）。
        assert abs(place_y - float(g["rest"])) < 1e-6, (place_y, g["rest"])
        # ★期望值为什么是 beltTop − r − 2·BND_INK：带子的碰撞镜像板 = 本地矩形**外扩 BND_INK**
        #   （buildMatterBody 的 inflateHull），球的碰撞体半径 = rad + BND_INK（_circleR 同源）。
        #   两者都在「墨迹面」上相接 ⇒ 球心 = (B.y − hh − BND_INK) − (r + BND_INK)。
        #   实测 559.36 vs 上式 559.35（差 0.01px）；按名义面 beltTop−r=564 去比会白红 4.6px。
        lx, rx = float(g["lx"]), float(g["rx"])
        r = float(g["r"])
        t = 0
        rows = []
        while t <= 2400:
            rr = pg.evaluate(BALL_READ)
            rows.append((t, rr))
            pg.wait_for_timeout(100)
            t += 100
        # 打印全表（判据依赖的数据必须看得见）：on = 球**整个**还在带面上（重心离两端各留 r）
        print("   t(ms)      x       y    mbvx   on?")
        for tt, rr in rows:
            on = (lx + r - 6 <= rr["x"] <= rx - r + 6)
            print("  %5d %8.2f %8.2f %7.1f   %s"
                  % (tt, rr["x"], rr["y"], rr["mbvx"], "Y" if on else ""))
        on_rows = [rr for tt, rr in rows if lx + r - 6 <= rr["x"] <= rx - r + 6]
        x0, xN = rows[0][1]["x"], rows[-1][1]["x"]
        print("  带面 x∈[%.1f, %.1f]（球心占 [%.1f, %.1f]）；在带采样点 %d/%d"
              % (lx, rx, lx + r, rx - r, len(on_rows), len(rows)))
        print("  起点 x=%.2f → 终点 x=%.2f   Δx=%+.2f" % (x0, xN, xN - x0))
        s.chk("G1 球被**正向**带走（Δx > 60）—— 用户报的「往回滚」",
              xN - x0 > 60, "Δx=%+.2f" % (xN - x0))
        s.chk("G2 全程没有负向漂移（x 最小值不低于起点 5px）",
              min(rr["x"] for _, rr in rows) > x0 - 5.0,
              "min x=%.2f 起点=%.2f" % (min(rr["x"] for _, rr in rows), x0))
        # G3/G4 只在「球还在带面上」的采样点上判（见文件头重新定界的说明）
        s.chk("G3 在带面上采样点足够多（球确实在带面上走了可观测的一段）",
              len(on_rows) >= 5, "在带采样 %d 个（带面 %.0fpx、球 %.0fpx）"
              % (len(on_rows), rx - lx, 2 * r))
        tailv = (sum(rr["mbvx"] for rr in on_rows[-3:]) / 3.0) if len(on_rows) >= 3 else 0.0
        s.chk("G4 在带面末段已有稳定正向速度（≥ 带速 50%）",
              tailv >= 0.5 * float(g["conv"]),
              "mbvx=%.1f vs conv=%s（%.0f%%）" % (tailv, g["conv"],
              100.0 * tailv / float(g["conv"]) if g["conv"] else 0))
        # 贴面只量**稳定段**（末 3 个在带采样点）。出生点已抬到带面上方 8px（见 BALL_SETUP
        # 里那段 R101② 连带的说明），所以这里**不再有落球弹跳瞬态**混进窗口 —— 首触那一刻
        # 就已经贴面。若将来又改成高处落下，必须同时把「从弹跳结束那一帧起量」的 poll 加回来。
        settled = on_rows[-3:] if len(on_rows) >= 3 else on_rows
        dy_all = max(abs(rr["y"] - place_y) for rr in on_rows)
        dy = max(abs(rr["y"] - place_y) for rr in settled)
        s.chk("G5 在带面上**稳定后**贴着带面（|Δy| ≤ 3px；瞬态弹跳不计）",
              dy <= 3.0, "稳定段 |Δy|=%.2f（期望 y=%.2f）；全体在带采样最大 |Δy|=%.2f（含落地弹跳）"
              % (dy, place_y, dy_all))
        s.chk("G6 球不是被冻在带子上：最终被带出远端（x > 带面右端）",
              xN > rx, "终点 x=%.2f 带面右端=%.2f" % (xN, rx))

        s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        s.skip_report()
    return not s.failed


if __name__ == "__main__":
    ok = main(html=HTML)
    print("R100_ALL_OK: %s" % ok)
