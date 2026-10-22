# -*- coding: utf-8 -*-
"""_diag_r100d_rodlink.py —— 量「轻质杆能和物体直接连接」（用户 R100①）的**尺子本体**。

用户原话：「轻质杆要和弹簧一样，可以和物体直接连接啊」

本文件提供 `rodlink_group(s, pg)`，由 `_probe_r100.py`（登记进回归的那把尺子）调用；
`python _diag_r100d_rodlink.py [html]` 也能单独跑（工作期诊断用，不登记）。
★不复制第二份判据 —— 回归里跑的就是这一份。

★★三条病历（都是本轮实测出来的，别再踩）：
  ① **常量被同名覆盖**：文件里已有 `var ROD_PAD=0.5`（笔迹外扩余量，5 处引用），
     而新加的 `var ROD_PAD=15` 在它**前面** ⇒ 顶层 var 按执行顺序后写者赢 ⇒ 整个运行期
     ROD_PAD=0.5，`rodTryAnchor` 的吸附半径成了 0.5px，鼠标永远够不着。语法/加载全绿，
     只有拿尺子量常量才看得见。修法：新常量改名 `ROD_SNAP`。⇒ 留了 G 组守卫专盯这类。
  ② **索引 ↔ 槽位反着用**：`setRodEnds(B,ax,ay,bx,by)` 之后 `rodEndWorld(B,0) === (bx,by)`、
     `rodEndWorld(B,1) === (ax,ay)`（实测 _tmp_probe_rod2.py P1）。R98 只有「没名字的两端」时
     反着用不现形；R100① 给杆端加了 per-end 状态 `anc[i]`，反着用立刻变成「锚点记到了另一头」
     （实测锚点记在 x=415，而接触面在 592）。修法：`rodPlaceEnds` 收口换算。
  ③ **杆被积分两次**：`stepPhysics` 的筛子只跳 `'B'/'E'/'W'`，`'T'` 没跳 ⇒ 每帧（dt=1/60）
     也搬一次杆位置，加上 `rodIntegrate` 每子步一次 ⇒ 实测位移比 integ:observe = 1:2.05。
     后果之一就是锚端每帧残差峰值 **13.8px = v/60**（v≈829px/s，逐位吻合）。
     修法：位移只归 `rodIntegrate`，重力仍由 stepPhysics 施加（那是杆唯一的重力来源）。

★端点编号约定（读代码得来，别猜）：`setRodEnds` 让 th 从 slot0 指向 slot1，而 `rodEndWorld(B,i)`
  取 `i? −u : +u` ⇒ **rodEndWorld(0) == slot1**、rodEndWorld(1) == slot0。夹具直接调
  `rodEndWorld` 取端点，**不手抄几何**。

★另一条夹具教训：杆**有重力**，`makeRod` 之后隔一次 wait 再连，它已经落地了（实测 400ms 落 318px）。
  所以「建场景 + 调 rodTryAnchor」必须在**同一个 JS 轮**里，时序完全不参与判据。

弹簧那一套锚定合约（R61/R65/F）的可观测后果，逐个量：
  A 连接：杆端落在物体 ROD_SNAP(=15px) 内 → anc 非空，**且端点被吸到宿主墨迹表面**
  B 随动：宿主被搬走 Δ → 已锚定的端跟到新锚点（<1px），杆因此转动（不是整体平移抄近路）
  C 解除：在端点附近 → anc 清空
  D 无锚定对照：没连任何东西的杆悬空不落（R102：轻质杆无重力；R100 时代判「自由落体」）
  G 常量守卫：ROD_SNAP/ROD_PAD 各就各位（防同名覆盖复发）
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 杆悬空横放在 (500,300)，两端 (415,300)/(585,300)；固定方块左表面 x=592、y 跨 264..336
# ⇒ 右端（rodEndWorld(R,0)）离表面 7px（< ROD_SNAP=15，该连上）
SETUP = """()=>{
  ensureMatter&&ensureMatter();clearAll();
  var R=makeRod(500,300,0,0);setRodLen(R,170,true);
  var W=mkBoundary([[592,264],[664,264],[664,336],[592,336]],{shape:'poly',closed:true});
  if(W){W.fixed=true;if(W.mb){Matter.Body.setStatic(W.mb,true);Matter.Sleeping.set(W.mb,false);}}
  window.__R=R;window.__W=W;
  var e0=rodEndWorld(R,0),e1=rodEndWorld(R,1);
  var before=[R.anc[0]?1:0,R.anc[1]?1:0];
  rodTryAnchor(R);                                  // 同一轮内连接，杆还没来得及下落
  return {rod:!!R,box:!!W,beforeAnc:before,afterAnc:[R.anc[0]?1:0,R.anc[1]?1:0],
          e0:[+e0.x.toFixed(2),+e0.y.toFixed(2)],e1:[+e1.x.toFixed(2),+e1.y.toFixed(2)],
          inBodies:bodies.indexOf(W)>=0,
          len0:+(R.len||0).toFixed(2),
          d0:+distToHost(W,e0.x,e0.y).toFixed(3),d1:+distToHost(W,e1.x,e1.y).toFixed(3),
          snap:ROD_SNAP,pad:ROD_PAD,
          boxLeft:W&&W.mb?+W.mb.bounds.min.x.toFixed(2):null};}"""

READ = """()=>{var R=window.__R,W=window.__W;
  var e0=rodEndWorld(R,0),e1=rodEndWorld(R,1);
  var r={anc:[R.anc&&R.anc[0]?1:0,R.anc&&R.anc[1]?1:0],
         e0:[+e0.x.toFixed(2),+e0.y.toFixed(2)],
         e1:[+e1.x.toFixed(2),+e1.y.toFixed(2)],
         len:+(R.len||0).toFixed(2),th:+(R.th*180/Math.PI).toFixed(2),
         cx:+R.x.toFixed(2),cy:+R.y.toFixed(2),boxX:+W.x.toFixed(2),
         vx:+(R.vx||0).toFixed(2),vy:+(R.vy||0).toFixed(2),om:+(R.om||0).toFixed(4),
         speed:+Math.hypot(R.vx||0,R.vy||0).toFixed(2)};
  if(R.anc){
    var out=[null,null];
    for(var i=0;i<2;i++){
      if(!R.anc[i])continue;
      var a=R.anc[i],h=a.B,wx,wy;
      if(a._noRot){wx=h.x+a.ox;wy=h.y+a.oy;}
      else{var c=Math.cos(h.th||0),s=Math.sin(h.th||0);
           wx=h.x+a.ox*c-a.oy*s;wy=h.y+a.ox*s+a.oy*c;}
      out[i]=[+wx.toFixed(2),+wy.toFixed(2)];
    }
    r.want=out;
  }
  return r;}"""

MOVE = """(d)=>{var W=window.__W;
  W.x+=d;
  if(W.mb){Matter.Body.setPosition(W.mb,{x:W.x,y:W.y});
           Matter.Body.setVelocity(W.mb,{x:0,y:0});Matter.Sleeping.set(W.mb,false);}
  return +W.x.toFixed(2);}"""


def rodlink_group(s, pg):
    """把 R100① 的全部判据跑在**调用方给的** Suite 上（不自己开浏览器）。"""
    pg.evaluate("()=>clearAll()")
    pg.wait_for_timeout(150)
    st = pg.evaluate(SETUP)
    print("SETUP %s" % st)

    # ---- G 常量守卫（先查仪器，再判产品；这一组红了说明常量又撞名，后面全是假红）----
    s.chk("A/G1 ROD_SNAP 就是吸附半径 15（没被同名常量盖掉）", st["snap"] == 15,
          "ROD_SNAP=%s" % st["snap"])
    s.chk("A/G2 笔迹外扩的 ROD_PAD 仍是我们没碰的 0.5", st["pad"] == 0.5,
          "ROD_PAD=%s" % st["pad"])
    s.chk("A/G3 夹具里的方块真进了 bodies（否则后面永远找不到宿主）",
          st["inBodies"] is True, "inBodies=%s" % st["inBodies"])
    s.chk("A/G4 夹具量纲自证：右端距表面 7px（>0 且 < ROD_SNAP）",
          0 < st["d0"] < st["snap"], "d0=%.3f（左端 d1=%.3f）" % (st["d0"], st["d1"]))

    # ---- A 连接 ----
    s.chk("A0 连接前两端都是 null", st["beforeAnc"] == [0, 0], "%s" % st["beforeAnc"])
    s.chk("A1 右端（rodEndWorld(0)）连上了，左端仍自由",
          st["afterAnc"] == [1, 0], "%s" % st["afterAnc"])

    pg.wait_for_timeout(800)                      # 让它吊着摆一会儿
    b = pg.evaluate(READ)
    print("吊着 0.8s 后 %s" % b)
    if b["anc"] == [1, 0]:
        w = b["want"][0]
        print("   端点 %s / 锚点 %s / 方块墨迹左表面 x=592" % (b["e0"], w))
        s.chk("A2 端点被吸到宿主**墨迹**表面（不是隔着几像素粘住）",
              abs(w[0] - 592.0) < 1.5, "锚点 x=%.2f 墨迹表面 x=592" % w[0])
        s.chk("A3 端点始终与锚点重合（<1px）",
              abs(b["e0"][0] - w[0]) < 1.0 and abs(b["e0"][1] - w[1]) < 1.0,
              "e0=%s want=%s" % (b["e0"], w))
        # A4/A5：这一对是「平移版投影 + 双积分」的病历（实测 len 177→504、残差 13.8px）
        s.chk("A4 吊着 0.8s 长度守恒（杆是刚体，不许被重力抻长）",
              abs(b["len"] - st["len0"]) < 1.0,
              "len %.2f → %.2f（锚定瞬间 %.2f）" % (st["len0"], b["len"], st["len0"]))
        s.chk("A5 锚定不积累速度（松手不得弹射）",
              b["speed"] < 800.0, "|v|=%.2f px/s（vy=%.2f）" % (b["speed"], b["vy"]))
    else:
        print("   !! anc=%s，A2~A5 无法判读（前置条件没成立）→ 记红" % b["anc"])
        s.chk("A2 端点被吸到宿主墨迹表面", False, "前置条件不成立 anc=%s" % b["anc"])
        s.chk("A3 端点始终与锚点重合", False, "同上")
        s.chk("A4 长度守恒", False, "同上")
        s.chk("A5 速度有界", False, "同上")

    # ---- B 随动 ----
    print("  MOVE 方块 %s" % pg.evaluate(MOVE, 120))
    pg.wait_for_timeout(500)
    c = pg.evaluate(READ)
    print("随动后 %s" % c)
    s.chk("B1 方块确实搬走了 120px", abs(c["boxX"] - b["boxX"] - 120) < 2.0,
          "Δ=%+.2f" % (c["boxX"] - b["boxX"]))
    if c.get("want") and c["want"][0]:
        print("   端点 %s / 锚点应为 %s" % (c["e0"], c["want"][0]))
        s.chk("B2 已锚定的端跟到新锚点（<1px）",
              abs(c["e0"][0] - c["want"][0][0]) < 1.0
              and abs(c["e0"][1] - c["want"][0][1]) < 1.0,
              "e0=%s want=%s" % (c["e0"], c["want"][0]))
        # R102（用户规格：杆无重力）重新定界：R100 时代判「随动必转动」，那依赖重力先把它
        # 摆成铅垂、再靠摆动产生 Δth。无重力下「锚端被搬走 ⇒ 整根杆刚性平移跟过去」
        # 才是正确形态（单锚约束本来就只锁端点位置，不产生旋转）。所以这条改成判
        # 「随动是**刚体**的」：自由端与锚端**同步**位移（不是被丢在原地/被瞬移抄近路）。
        s.chk("B3 随动是刚体搬运：自由端与锚端同步位移 Δ≈120（R102 无重力下的正确形态；"
              "旧「必转动」判据依赖重力摆，见 INVARIANTS §39.3b）",
              abs((c["e1"][0] - b["e1"][0]) - 120) < 2.0,
              "Δe1=%+.2f（锚端 Δ=120）" % (c["e1"][0] - b["e1"][0]))
        s.chk("B4 随动过程中长度仍守恒",
              abs(c["len"] - st["len0"]) < 1.0,
              "len=%.2f（应为 %.2f）" % (c["len"], st["len0"]))
    else:
        s.chk("B2 已锚定的端跟到新锚点", False, "前置条件不成立")
        s.chk("B3 杆为跟随而转动", False, "同上")
        s.chk("B4 长度守恒", False, "同上")

    # ---- C 解除 ----
    end = c["want"][0] if c.get("want") and c["want"][0] else c["e0"]
    dis = pg.evaluate("(p)=>{return springDisconnectAtPoint(p[0],p[1]);}", end)
    pg.wait_for_timeout(250)
    d = pg.evaluate(READ)
    print("解除 @%s → 返回 %s，anc=%s" % (end, dis, d["anc"]))
    s.chk("C1 端点附近能解除（返回 true）", dis is True, "返回 %s" % dis)
    s.chk("C2 anc 已清空", d["anc"] == [0, 0], "anc=%s" % d["anc"])

    # ---- D 无锚定对照 ----
    pg.evaluate("""()=>{ensureMatter&&ensureMatter();clearAll();
      var R=makeRod(400,200,0,0);window.__R2=R;return true;}""")
    pg.wait_for_timeout(1500)
    e = pg.evaluate("""()=>{var R=window.__R2;
      return {y:+R.y.toFixed(2),anc:[R.anc&&R.anc[0]?1:0,R.anc&&R.anc[1]?1:0]};}""")
    print("无锚定杆静置 1.5s：%s" % e)
    # R102（用户规格）反向：轻质杆无质量 ⇒ 不受重力 —— 「悬空不落」才是对的。
    # R100 时代判「照样会落下（y>220）」是旧口径（那时杆还有重力，见 INVARIANTS §39.3）。
    s.chk("D1 无锚定的杆悬空不落（R102：轻质杆无重力；旧口径判「会落下」）",
          abs(e["y"] - 200) < 3.0,
          "y=%.2f（起点 200）" % e["y"])
    s.chk("D2 无锚定 ⇒ 两端保持 null", e["anc"] == [0, 0], "anc=%s" % e["anc"])


if __name__ == "__main__":
    from _harness import Suite
    HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("基线: %s" % HTML)
    with Suite(viewport=(1400, 900), html=HTML) as s:
        p = s.page
        p.goto(s.url)
        p.wait_for_timeout(900)
        rodlink_group(s, p)
        s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        s.skip_report()
    print("R100D_ALL_OK: %s" % (not s.failed))
