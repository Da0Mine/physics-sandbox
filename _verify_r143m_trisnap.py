# -*- coding: utf-8 -*-
"""_verify_r143m_trisnap.py —— R143-m ① 守卫：三角形拖角的**两档可见反馈**
（预热档 = 淡墨直角符号 / 吸附档 = 红色直角符号）。

用户逐字（2026-10-16 第七批，**连续第二轮**说"还是没有"）：
> 「这个功能怎么还是没有（拖角 90° 吸附 + 红色直角标记）」

★真因（`_diag_r143m_trisnap2.py` 三顶点 × 两方向全覆盖实测）：
    · 朝**对边中点**拖（`toMid`）⇒ 该顶点的角变大、**会扫过 90°**，吸附 + 红标记 4/4 命中
      —— 功能一直在。
    · 反方向（`away`，远离对边中点）⇒ 角从 50.5° 一路**变小**，几何上**永远到不了 90°**
      ⇒ 屏幕上一条反馈都没有。
  ⇒ 用户盯着"没反应"的那一半，加上吸附窗只有 ±10°，就把它读成"功能没做"。
  修：增设**预热档** —— `|角−90°| ≤ W_TRI_PRE_DEG(20°)` 时先画一枚**淡墨**直角符号。

本守卫钉住（真鼠标，逐帧采角 + 采画布像素）：
  A1 前提：默认三角的三个顶点手柄拿得到、进编辑态
  A2 吸附档（判别力所在）：`toMid` 拖动中出现「角 == 90.000」的帧 ⇒ `_tri90` 被置位、
     **红像素显著上升**（相对静止基线）
  A3 预热档：同一次拖动中，角落在 `10.5° < |角−90°| ≤ 19.5°` 的帧 ⇒
     **灰像素相对静止基线上升**（淡墨直角符号真的画出来了）
  A4 `away` 方向：记录"几何上到不了 90°"（角单调变小）—— 这不是产品的错，是本组的前提说明
  Z  全程无 JS 异常

★灰判据为什么用**相对基线**：画布上本来就有抗锯齿的灰（墨线边缘）与"手柄金"，
  绝对值不为 0；只有"拖动中 − 静止"这个差才代表**新画上去的标记**。
  （第一版用绝对阈值 r>110 ⇒ 灰标记叠在墨线上实测是 (80,76,68)，被整段漏掉 ⇒ 假红。

运行：`python _verify_r143m_trisnap.py [html]`   末行：`R143M_TRISNAP_ALL_OK: True`
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = os.path.dirname(os.path.abspath(__file__))
VW, VH = 1400, 900

SETUP = r"""()=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=0;
  var r=shapeDefault('tri',620,400);          /* 产品默认三角形 */
  var B=mkBoundary(r.pts,{shape:'tri',closed:true});
  if(!B)return {err:'no-tri'};
  B.__id='tri';
  B.x=620;B.y=400;
  Matter.Body.setPosition(B.mb,{x:B.x,y:B.y});
  Matter.Body.setAngle(B.mb,0);B.th=0;
  window.__T=B;
  paramBody=B;
  if(typeof wEnterEdit==='function')wEnterEdit(B,true);
  if(typeof renderParamPanel==='function')renderParamPanel();
  var hs=[];
  for(var i=0;i<3;i++){var w=wWorldOf(B,B.pts[i][0],B.pts[i][1]);
    hs.push([+w.x.toFixed(2),+w.y.toFixed(2)]);}
  return {ok:true,angles:wTriAngles(B),handles:hs,
          snapDeg:W_TRI_SNAP_DEG,snapOut:W_TRI_SNAP_OUT,
          /* ★R143-m：预热档常量是**本轮新加的** ⇒ 必须做存在性兜底，否则拿它当尺子去量
             改前版本会直接 `ReferenceError`（第一版负对照就是这么崩的 —— 而"崩掉"不算
             "报红"，本项目要求「诊断必须在改前基线上**跑完并报红**」）。 */
          pre:(typeof W_TRI_PRE_DEG!=='undefined')?W_TRI_PRE_DEG:null,
          wedit:!!B.wedit};
}"""

READ = r"""()=>{var B=window.__T;
  return {a:wTriAngles(B),t90:(B._tri90==null?null:B._tri90),
          gk:(grab&&grab.kind)?grab.kind:null,
          ge:(grab&&grab.edge)?grab.edge:null};}"""

PIX = r"""()=>{
  var c=document.getElementById('cv'),g=c.getContext('2d');
  var W=c.width,H=c.height,d=g.getImageData(0,0,W,H).data,red=0,grey=0;
  for(var i=0;i<d.length;i+=4){
    var r=d[i],gg=d[i+1],b=d[i+2],a=d[i+3];
    if(a<200)continue;
    if(r>120&&r<230&&gg<110&&b<110&&(r-gg)>60&&(r-b)>60){red++;continue;}
    var isBg=(Math.abs(r-244)<5&&Math.abs(gg-241)<5&&Math.abs(b-234)<5);
    var isInk=(r<80&&gg<80&&b<80);
    if(isBg||isInk)continue;
    if(Math.abs(r-gg)<20&&Math.abs(gg-b)<22&&r>=60&&r<240)grey++;
  }
  return {red:red,grey:grey};}"""


def drag(s, pg, qi, mode, nsteps=26, step=6):
    """真鼠标从顶点 qi 手柄拖出；逐帧返回 (角, _tri90, red, grey)。"""
    st = pg.evaluate(SETUP)
    if st.get("err"):
        return None, st
    hs = st["handles"]
    sx, sy = hs[qi]
    m1, m2 = hs[(qi + 1) % 3], hs[(qi + 2) % 3]
    ux, uy = (m1[0] + m2[0]) / 2.0 - sx, (m1[1] + m2[1]) / 2.0 - sy
    L = math.hypot(ux, uy) or 1
    ux, uy = ux / L, uy / L
    if mode == "away":
        ux, uy = -ux, -uy
    pg.mouse.move(1200, 780)
    pg.wait_for_timeout(150)
    base = pg.evaluate(PIX)                      # ★静止基线（拖动前）
    pg.mouse.move(sx, sy)
    pg.wait_for_timeout(90)
    pg.mouse.down()
    pg.wait_for_timeout(70)
    frames = []
    for i in range(1, nsteps + 1):
        pg.mouse.move(sx + ux * step * i, sy + uy * step * i)
        pg.wait_for_timeout(22)
        r = pg.evaluate(READ)
        a = r["a"][qi]
        near = (10.5 < abs(a - 90.0) <= 19.5)
        at9 = (abs(a - 90.0) < 1e-6)
        pix = None
        if near or at9:                          # ★只在需要的帧上采像素（像素扫描很贵）
            pg.wait_for_timeout(150)             # 停在原地让渲染追上当前状态（首版假红就是这个）
            pix = pg.evaluate(PIX)
            if at9:
                pg.screenshot(path=os.path.join(OUT, "_shot_r143m_tri_hard.png"))
            elif near and not any(f[5] for f in frames):
                pg.screenshot(path=os.path.join(OUT, "_shot_r143m_tri_soft.png"))
        frames.append((a, r["t90"], r["gk"], r["ge"], pix, near, at9))
    pg.mouse.up()
    pg.wait_for_timeout(80)
    pg.mouse.move(1200, 780)
    pg.wait_for_timeout(120)
    return {"st": st, "base": base, "frames": frames}, None


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        st0 = pg.evaluate(SETUP)
        print("  默认三角形：角 = %s  顶点手柄 = %s"
              % ([round(v, 2) for v in st0["angles"]], st0["handles"]))
        print("  窗口：进 %s° / 出 %s° / 预热 %s°   wedit=%s"
              % (st0["snapDeg"], st0["snapOut"], st0["pre"], st0["wedit"]))
        s.chk("A1 前提：三个顶点手柄都在、且已进入形状调节模式",
              len(st0["handles"]) == 3 and st0["wedit"])

        # ══ 朝对边中点拖：应扫过 90°（吸附档）并在 70~80° 段给预热反馈 ══
        print("")
        hit = None
        soft = None
        for qi in (0, 1, 2):
            res, err = drag(s, pg, qi, "toMid")
            if err:
                s.chk("A2·顶点%d 夹具" % qi, False, err.get("err")); continue
            fr = res["frames"]
            traj = [f[0] for f in fr]
            hard = [f for f in fr if f[6]]
            softf = [f for f in fr if f[5]]
            print("  顶点%d toMid：角 %6.2f → %6.2f（min %.1f / max %.1f）｜ 命中90.000 帧=%d ｜ "
                  "预热档帧=%d ｜ 静止基线 红=%d 灰=%d"
                  % (qi, traj[0], traj[-1], min(traj), max(traj), len(hard), len(softf),
                     res["base"]["red"], res["base"]["grey"]))
            if hard and hit is None:
                hit = (qi, hard[0], res["base"])
            if softf and soft is None:
                soft = (qi, softf[0], res["base"])
        print("")
        # A2 吸附档
        if hit:
            qi, f, base = hit
            a, t90, gk, ge, pix, near, at9 = f
            d_red = pix["red"] - base["red"]
            print("  A2 吸附档（顶点%d）：角=%.6f  _tri90=%s  抓取=%s/%s" % (qi, a, t90, gk, ge))
            print("       红像素：拖动中=%d − 静止基线=%d = **%d**" % (pix["red"], base["red"], d_red))
            s.chk("A2 ★角被吸到精确 90.000 且 _tri90 指向被拖的那个顶点",
                  abs(a - 90.0) < 1e-6 and t90 is not None and ge is not None
                  and int(t90) == int(str(ge)[1:]),
                  "a=%.6f _tri90=%s edge=%s" % (a, t90, ge))
            s.chk("A2 ★红色直角符号真的画出来了（红像素相对基线 ≥ 20）", d_red >= 20,
                  "增量 %d" % d_red)
        else:
            s.chk("A2 ★扫过 90° 并吸附（三个顶点各拖一次都没命中）", False, "一次都没吸附上")
        # A3 预热档
        if soft:
            qi, f, base = soft
            a, t90, gk, ge, pix, near, at9 = f
            d_grey = pix["grey"] - base["grey"]
            print("  A3 预热档（顶点%d）：角=%.3f（离 90 差 %.2f°）" % (qi, a, abs(a - 90)))
            print("       灰像素：拖动中=%d − 静止基线=%d = **%d**" % (pix["grey"], base["grey"], d_grey))
            s.chk("A3 ★预热档（离 90° 还有 10~20°）就给出淡墨直角反馈（灰像素增量 ≥ 3）",
                  d_grey >= 3, "增量 %d；_tri90=%s（此时应为 None）" % (d_grey, t90))
        else:
            s.chk("A3 ★预热档可见", False, "拖动全程没抓到 10.5°~19.5° 区间内的采样点")

        # ══ 反方向（away）：角单调变小、几何上到不了 90° —— 前提说明，不作产品判据 ══
        print("")
        res, err = drag(s, pg, 0, "away")
        if not err:
            traj = [f[0] for f in res["frames"]]
            mono = all(traj[i + 1] <= traj[i] + 1e-6 for i in range(len(traj) - 1))
            print("  A4 反方向（顶点0 away）：角 %6.2f → %6.2f，单调不增=%s ⇒ 该方向几何上到不了 90°"
                  % (traj[0], traj[-1], mono))
            print("       （这不是产品缺陷：角在**变小**，90° 在反方向。记下来免得下轮又当成『还是没有』。）")
        print("")
        s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        if s.failed:
            print("  失败断言：%s" % s.failed)
        print("R143M_TRISNAP_ALL_OK: %s" % (not s.failed))


if __name__ == "__main__":
    main()
