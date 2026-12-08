# -*- coding: utf-8 -*-
"""量 第十一批 ②「进建造模式后视角偏移到很远的地方」—— 建筑机位的**锚点**。

用户原话：「你这个**进入到建筑模式后，视角偏移到很远的地方去了**，**都不是之前那个建筑
的地方**」。

## 这句话在说什么（先把口径钉死，再决定量什么）

  进建造模式 ⇒ 相机飞到"建筑机位"。用户说机位**跑到别处**去了。而"建筑机位"的真源是
  `camTowerTarget() = 塔心 − W/2`。**改前**那个"塔心"是 `towerCenterX()` ——
  **全部 `_fragile` 体的 x 平均**。而第十批让"画笔填充块"和"画的图形"也带 `_fragile`
  （④ 要求它们与塔块同级）⇒ **画一笔就把相机目标拖走**：
  实测（`_tmp_b11_diag.py`，2026-10-07）塔前画一笔 44 块的圆，
  `塔心 1669.9 → 1623.3`（够轻）→ 再画一笔 `1627.2 → 1091.2`（Δ −536）→
  第三笔后 `camTowerTarget` 从 969.9 掉到 **391.2**。
  ★对照臂（旧产品，`_tmp_b11_diag.py --url <pre-batch11> --killpen`，
  2026-10-07）更狠：**第一笔就让 camTowerTarget 从 969.9 → −11.9（Δ −981.8）**，
  第二笔再 −1149.6 ⇒ 镜头一路向左飞出地面边缘。

  ★★第十一批的改法（两层，缺一层都不够）：
    ① `towerCenterX()` 只认 `_tower`（塔自己的方块）—— 画作不再参与；
    ② 真源换成 `towerAnchorX()` = **建筑出生的地方**（`BOOT.lastBuild.cx`），
       活体平均只当兜底。⇒ 塔被砸得挪位、甚至整座塌掉，机位都还停在"建筑的地方"。

## 口径（判据挂**产品级语义**，不挂引擎实现位）

    C1 机位就位：进 `towerhold` 后
                · `CAM.x` 必须 ≈ `camTowerTarget()`（±4px）—— 相机真的收敛到"建筑机位"；
                · **建筑锚点必须落在屏幕中带** `[0.20W, 0.80W]` 内
                  （±`--band` 可调）—— 用户要的是"看那栋建筑"，不是"看一片空地"。
    C2 锚点定义：`towerAnchorX()` 必须 == `BOOT.lastBuild.cx`（±0.5px）。
                ★这条判的是"机位锚在**出生点**"这件事本身，不是"锚点数值好看"。
                  改前没有这个出口 ⇒ 本尺子直接 FAIL（校准臂就靠这条红）。
    C3 两把尺子的关系：**没画过任何东西**的塔上，`towerCenterX()` 与 `towerAnchorX()`
                必须一致（±1px）。★意义：证明"两个出口是同一个真源的两种说法"，
                  而不是"探针读到了两个不同的东西还以为对上了"。
    C4 画一笔不动机位：在离建筑 ≥200px 的空白处用**合成 PointerEvent**画一笔（手法同
                `_gm_q_fill.py`），等 `--hold` 秒让它落地/砸/推，断言：
                · `camTowerTarget()` 前后 **Δ ≤ 1px**（机位目标一动不动）；
                · `CAM.x` 前后 Δ ≤ 4px（相机也没被带跑）；
                · `anchor` 前后都 == `BOOT.lastBuild.cx`；
                · `_fragile` 体数**确实增加了**（≥1）—— ★"空操作不算数"：
                  若不增加，说明这一笔根本没画上，那 C4 什么都没测到 ⇒ 记 SKIP 不记 OK。
    C5 塔被推动，机位仍不动（★这条才是用户那句话的正题）：
                · 加载：把塔**整体瞬移** `--c5dx`（默认 120px）—— 两参 `Matter.Body.setPosition`
                  是**纯瞬移**（不注入速度），只改 `_tower` 体的位置。
                · 断言：`|ΔtowerCenterX|` **必须** ≥ 30px（塔真被挪走了）且
                  `camTowerTarget()` 前后 Δ ≤ 1px、`CAM.x` 前后 Δ ≤ 4px。
                ★★为什么从"物理砸"改成"瞬移"（2026-10-07 第十二批）：
                  原来那版靠上面那一笔**顺带**砸塔，可**连续四次全量回归全是 SKIP** ——
                  实测塔心只动了 0.0 / 1.6 / 2.6 / 3.3px，够不到 30px 的门槛。
                  SKIP 自带"这次没触发"的免责说辞 ⇒ 一条**永远不触发**的判据等于没有判据，
                  而它偏偏是本文件的"正题"。⇒ 换成必定触发的加载。
                ★为什么这不算"夹具替产品赋值"：位移是**物理事件**（等价于"塔被砸走了"），
                  产品要算的 `camTowerTarget()` / `CAM.x` 一个字节都没被夹具写过；
                  "活体平均 vs 出生锚点"那条分叉照样要被走一遍。
                ★"空操作不算数"在这里同样成立，但**不许记 SKIP**：若瞬移之后塔心仍 <30px，
                  说明连"塔跑了"都没造成（`_tower` 体没找到）⇒ 记 **FAIL**，
                  把"夹具死掉"这件事摆到明面上，而不是让它藏在一个 SKIP 里。

## 三臂

  正臂   ：`--tag B11_tower`                    → 期望 `VERDICT: CAMT_OK`
  校准臂 ：`--tag CALT --url <pre-batch11 备份>` → 期望 `VERDICT: CAMT_BAD`
           ★两支必红的理由：预-batch11 备份里 ① 没有 `towerAnchorX` 出口（C2 红）；
             ② `towerCenterX` 是"全部 `_fragile` 平均" ⇒ 画一笔后
             `camTowerTarget` 至少飘几百像素（C4 红）。**这条臂就是 ② 的"坏样本。"**

用法：
  D:/python3.12.1/python.exe _gm_q_camtower.py --tag B11_tower
  D:/python3.12.1/python.exe _gm_q_camtower.py --tag CALT --url <pre-batch11 备份的 file:// URI>
"""
import argparse
import json
import pathlib
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="B11_tower")
ap.add_argument("--url", default=None, help="可指向备份做校准臂（必须报 CAMT_BAD）")
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
ap.add_argument("--band", type=float, default=0.2, help="C1 锚点允许偏离屏幕中心的宽度比例")
ap.add_argument("--sx", type=float, default=180.0, help="C4 笔画圆的屏幕 x（离建筑 ≥200px）")
ap.add_argument("--cy", type=float, default=430.0, help="C4 笔画圆的屏幕 y")
ap.add_argument("--r", type=float, default=140.0, help="C4 笔画圆半径")
ap.add_argument("--sides", type=int, default=16)
ap.add_argument("--hold", type=float, default=2.5, help="C4 画完之后等多久（秒）")
ap.add_argument("--c5dx", type=float, default=120.0, help="C5 把塔整体瞬移多少像素（纯瞬移；要求 ≥30 才算真触发）")
ap.add_argument("--c5settle", type=float, default=0.8, help="C5 瞬移之后等多久再读数（秒）")
A = ap.parse_args()
if A.url:
    URL = A.url

CAM_JS = """()=>{const g=window.__game;
  return (g&&g.CAM)?{m:g.CAM.mode,x:+g.CAM.x.toFixed(2)}:null;}"""

SNAP_JS = """()=>{
  const g=window.__game, r1=v=>Math.round(v*10)/10;
  const has=k=>(g&&typeof g[k]==='function');
  let frag=0; for(const b of (window.bodies||[])) if(b&&b._fragile&&!b.dead) frag++;
  let tw=0;   for(const b of (window.bodies||[])) if(b&&b._tower&&!b.dead) tw++;
  const lb=(g&&g.BOOT)?g.BOOT.lastBuild:null;
  return {mode:g.CAM.mode, camX:r1(g.CAM.x),
          W:r1(typeof W!=='undefined'?W:NaN),
          anchor: has('towerAnchorX')?r1(g.towerAnchorX()):null,
          anchorOut: has('towerAnchorX'),
          towerCx: r1(g.towerCenterX()),
          camTowerT: r1(g.camTowerTarget()),
          lastBuildCx: (lb&&isFinite(lb.cx))?r1(lb.cx):null,
          nFrag:frag, nTower:tw,
          tool:(window.TOOL&&window.TOOL.mode)||null};}"""

STROKE_JS = """(arg)=>{
  const cv=document.getElementById('cv');
  const ev=(t,x,y,tgt)=>tgt.dispatchEvent(new PointerEvent(t,{clientX:x,clientY:y,
      button:0,buttons:(t==='pointerup'?0:1),bubbles:true,cancelable:true,
      pointerId:1,pointerType:'mouse',isPrimary:true,view:window}));
  const N=arg.n,R=arg.r,cx=arg.cx,cy=arg.cy;
  ev('pointerdown',cx+R,cy,cv);
  for(let k=1;k<N;k++){const a=2*Math.PI*k/N;
    ev('pointermove',cx+Math.cos(a)*R,cy+Math.sin(a)*R,document);}
  /* ★★第十二批 ① 夹具修正（同 `_gm_q_fill.py` / `_gm_q_filljit.py` / `_tmp_b12_filljit.py`）：
   *   采样点 k=1..N-1 最后落在 2π(N-1)/N（16 点 ⇒ **337.5°**），**没回到 0°** ⇒ 缺口弦长
   *   `2R·sin(π/N)`（R=140,N=16 ⇒ **54.63px**）。在第十一批那套「一松手就按隐式闭合填」的
   *   语义下，这条缺口被**隐式**补上了，所以量不出差别；但第十二批 ① 改成了
   *   **「首尾相连成一条、闭合才填」**（用户原话）⇒ 这条弧**不是闭合线**、`penClosed` 为假
   *   ⇒ 一块都不填 ⇒ C4 变成**空操作**（实测：`_fragile` 一块都没多 ⇒ SKIP ⇒ 汇总判 `CAMT_BAD`）。
   *   ★这是**夹具失真、不是产品错**：量的是"用户真画了一个圈"这件事，就必须把圈画完。
   *   ★判据侧不用改：末尾多一个与起点**重合**的点，奇偶规则的形状一模一样。 */
  ev('pointermove',cx+R,cy,document);
  ev('pointerup',cx+R,cy,document);
  return 1;}"""

BTN_JS = """(sel)=>{const b=document.querySelector(sel);
  if(!b)return null;const r=b.getBoundingClientRect();
  return {x:r.left+r.width/2,y:r.top+r.height/2,w:r.width,h:r.height};}"""

TAG_JS = """()=>{
  const t=[];
  for(const b of (window.bodies||[])) if(b&&!b.dead&&b._fragile&&b.mb) t.push(b);
  window.__c5tower=t;
  return t.length;}"""

TELE_JS = """(dx)=>{
  let set=(window.__c5tower||[]).filter(b=>b&&!b.dead&&b.mb);
  if(!set.length) set=(window.bodies||[]).filter(b=>b&&!b.dead&&b._tower&&b.mb);
  const cx=(L)=>{let s=0,n=0;for(const b of L){s+=b.mb.position.x;n++;}return n?s/n:null;};
  const c0=cx(set);
  let n=0;
  for(const b of set){
    try{Matter.Body.setPosition(b.mb,{x:b.mb.position.x+dx,y:b.mb.position.y});n++;}catch(e){}
  }
  return {n:n,c0:c0,c1:cx(set)};}"""


def main():
    lines = []

    def out(s):
        print(s)
        lines.append(s)

    def finish(code=0):
        pathlib.Path("_gm_q_camtower_%s.txt" % A.tag).write_text("\n".join(lines), encoding="utf-8")
        br.close()
        sys.exit(code)

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": A.vw, "height": A.vh}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';window.__gmSkipTitle=true;}catch(e){}")
        ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子：绕过待发队列闸门
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(A.settle)

        # ★#71 后 #ttoggle 已删、#trow 默认常显，无需展开工具行
        if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
            pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
            pg.wait_for_timeout(420)

        def wait_mode(mode, ms=15000):
            t = 0
            while t < ms:
                s = pg.evaluate(CAM_JS) or {}
                if s.get("m") == mode:
                    return s
                pg.wait_for_timeout(120)
                t += 120
            return None

        if not wait_mode("play"):
            out("[%s] VERDICT: INCONCLUSIVE（开场视角没回到 play）" % A.tag)
            finish(3)

        s_play = pg.evaluate(SNAP_JS)
        out("[%s] play 态 ｜ W=%s CAM.x=%s ｜ camTowerTarget=%s ｜ 建筑锚点(世界 x)=%s ｜ lastBuild.cx=%s ｜ towerAnchorX 出口 = %s"
            % (A.tag, s_play["W"], s_play["camX"], s_play["camTowerT"], s_play["anchor"],
               s_play["lastBuildCx"], s_play["anchorOut"]))
        out("[%s] play 态 ｜ towerCenterX=%s ｜ _tower 块=%d ｜ _fragile=%d"
            % (A.tag, s_play["towerCx"], s_play["nTower"], s_play["nFrag"]))

        if s_play["anchorOut"] is False:
            out("[%s] ★产品没有 `towerAnchorX` 出口 ⇒ 机位仍用『全部 `_fragile` 平均』（改前形态）—— C2/C3 会红，但 C4 继续量"
                % A.tag)
        if s_play["nFrag"] < 1:
            out("[%s] VERDICT: INCONCLUSIVE（场上一个 `_fragile` 都没有，塔还没搭起来）" % A.tag)
            finish(3)

        # ---- C3：towerCenterX vs towerAnchorX（没画过任何东西时） ----
        if s_play["anchor"] is None:
            ok3 = False
            d_same = None
        else:
            d_same = abs(s_play["towerCx"] - s_play["anchor"])
            ok3 = d_same <= 1.0
        out("[%s] C3 未画任何东西时 towerCenterX=%s vs towerAnchorX=%s ⇒ 差 %s（应 ≤1）⇒ %s"
            % (A.tag, s_play["towerCx"], s_play["anchor"],
               "%.2f" % d_same if d_same is not None else "N/A（出口不存在）",
               "OK" if ok3 else "FAIL"))

        # ---- C2：towerAnchorX == BOOT.lastBuild.cx ----
        ok2 = (s_play["anchorOut"]
               and s_play["lastBuildCx"] is not None
               and abs(s_play["anchor"] - s_play["lastBuildCx"]) <= 0.5)
        out("[%s] C2 towerAnchorX=%s == BOOT.lastBuild.cx=%s ⇒ %s"
            % (A.tag, s_play["anchor"], s_play["lastBuildCx"],
               "OK" if ok2 else "FAIL（改前形态：机位用『全部 `_fragile` 平均』，没有这个出口）"))

        # ★#71 后 #ttoggle 已删、#trow 默认常显，无需展开工具行
        bb = pg.evaluate(BTN_JS, '#trow [data-tool="build"]')
        if not bb:
            out("[%s] VERDICT: INCONCLUSIVE（找不到建造模式按钮）" % A.tag)
            finish(3)
        out("[%s] 进建造模式：点 @(%d,%d)" % (A.tag, bb["x"], bb["y"]))
        pg.mouse.click(bb["x"], bb["y"])
        if not wait_mode("towerhold", 9000):
            out("[%s] VERDICT: INCONCLUSIVE（没停在建筑视角）" % A.tag)
            finish(3)
        pg.wait_for_timeout(900)
        s_b = pg.evaluate(SNAP_JS)

        # ★C5 的加载对象：**在这之前什么都没画**，此刻场上的 `_fragile` 体**就是塔**
        #   （塔 = 出生就有的方块阵，实测 10 块）。记下**对象引用**（不是下标 —— `bodies`
        #   会被 splice），C5 直接对它们做瞬移。★与产品版本无关：`_tower` 标记是第十一批
        #   才有的，靠它取体会在旧版本上挂 0 个。
        n_tag = pg.evaluate(TAG_JS)
        out("[%s] （C5 准备）标记「画第一笔之前」就在场上的 `_fragile` 体 %d 个作为塔"
            % (A.tag, n_tag))

        # ---------- C1 机位就位 ----------
        # ★"看得见建筑"用 `towerCenterX()`（**活体**位置）判，不要求新出口 ——
        #   这条的用户语义是"镜头停在那栋建筑那儿"，与"锚点是出生点还是活体"无关。
        d_conv = abs(s_b["camX"] - s_b["camTowerT"])
        ax = s_b["anchor"] if s_b["anchor"] is not None else s_b["towerCx"]
        band_hit = (s_b["camX"] + s_b["W"] * A.band) <= ax <= (s_b["camX"] + s_b["W"] * (1 - A.band))
        ok1 = (d_conv <= 4.0) and band_hit
        out("[%s] C1 towerhold ｜ CAM.x=%s ｜ camTowerTarget=%s ｜ |差|=%.2f（应 ≤4）"
            % (A.tag, s_b["camX"], s_b["camTowerT"], d_conv))
        out("[%s] C1 建筑锚点 %s 落在屏幕 x ∈ [%.0f, %.0f]（视野 %.0f~%.0f）⇒ %s"
            % (A.tag, ax, s_b["camX"] + s_b["W"] * A.band, s_b["camX"] + s_b["W"] * (1 - A.band),
               s_b["camX"], s_b["camX"] + s_b["W"],
               "在带内" if band_hit else "★在带外"))
        out("[%s] C1 ⇒ %s" % (A.tag, "OK" if ok1 else "FAIL"))
        pg.screenshot(path="_gm_q_camtower_%s_1_hold.png" % A.tag)

        # ---------- 点亮画笔 ----------
        ok4 = None
        ok5 = None
        bc = pg.evaluate(BTN_JS, '#bsub [data-build="brush"]')
        if not bc:
            out("[%s] C4 SKIP：找不到画笔按钮" % A.tag)
        else:
            pg.mouse.click(bc["x"], bc["y"])
            pg.wait_for_timeout(260)
            if (pg.evaluate("()=>(window.TOOL&&window.TOOL.mode)||null") != "brush"):
                out("[%s] C4 SKIP：点不亮画笔" % A.tag)
            else:
                before = pg.evaluate(SNAP_JS)
                # 夹具前提：落点必须离建筑够远（否则砸的就是塔本身，判据会自咬）
                gap = abs((A.sx + before["camX"]) - before["towerCx"])
                out("[%s] C4 画一笔 @屏幕 x=%g（世界 x=%.1f）｜ 离塔心 %.1fpx（要求 ≥200）｜ "
                    "落点半径 %g ｜ 等 %gs"
                    % (A.tag, A.sx, A.sx + before["camX"], gap, A.r, A.hold))
                if gap < 200:
                    out("[%s] C4 SKIP：夹具落点离塔太近（会让「塔被推」与「机位漂」混在一起）" % A.tag)
                else:
                    pg.evaluate(STROKE_JS, {"cx": A.sx, "cy": A.cy, "r": A.r, "n": A.sides})
                    t = 0.0
                    while t < A.hold:
                        pg.wait_for_timeout(500)
                        t += 0.5
                        pg.evaluate("()=>1")
                    after = pg.evaluate(SNAP_JS)
                    d_target = abs(after["camTowerT"] - before["camTowerT"])
                    d_cam = abs(after["camX"] - before["camX"])
                    d_tower = abs(after["towerCx"] - before["towerCx"])
                    grew = after["nFrag"] - before["nFrag"]
                    # ★`anchors_held` 只在"有锚点出口"时才要求 —— 旧产品没有它，
                    #   那条红由 C2/C3 报，不在这里重复报（避免一因多红、掩盖真因）。
                    anchors_held = True
                    if after["anchor"] is not None and before["anchor"] is not None:
                        anchors_held = ((abs(after["anchor"] - before["anchor"]) <= 0.5)
                                        and (after["lastBuildCx"] is None
                                             or abs(after["anchor"] - after["lastBuildCx"]) <= 0.5))
                    if grew < 1:
                        out("[%s] C4 SKIP：`_fragile` 一块都没多（这一笔没画上 ⇒ 空操作不算数）"
                            % A.tag)
                    else:
                        ok4 = (d_target <= 1.0) and (d_cam <= 4.0) and anchors_held
                        out("[%s] C4 画后：`_fragile` %d → %d（+%d）｜ camTowerTarget %s → %s"
                            "（Δ=%.2f，应 ≤1）"
                            % (A.tag, before["nFrag"], after["nFrag"], grew,
                               before["camTowerT"], after["camTowerT"], d_target))
                        out("[%s] C4 CAM.x %s → %s（Δ=%.2f，应 ≤4）｜ anchor %s → %s（应不动）⇒ %s"
                            % (A.tag, before["camX"], after["camX"], d_cam,
                               before["anchor"], after["anchor"], "OK" if ok4 else "FAIL"))
                        out("[%s] C4 （信息项）这一笔顺带把塔心推了 %.1fpx（<30 ⇒ 不构成 C5 的加载）"
                            % (A.tag, d_tower))
                    pg.screenshot(path="_gm_q_camtower_%s_2_after.png" % A.tag)

        # ---------- C5 塔被推动，机位仍不动 ----------
        # ★★与 C4 那笔**无关**（瞬移是独立加载）⇒ 只要进了建筑模式就跑，不跟着 C4 的成/败走。
        #   理由见文件头 C5 那段：这条在 2026-10-07 的四次回归里**全是 SKIP**，
        #   而它才是用户那句话的正题 ⇒ 不能让它继续挂在一个"可能不触发"的条件上。
        before5 = pg.evaluate(SNAP_JS)
        r5 = pg.evaluate(TELE_JS, A.c5dx)
        pg.wait_for_timeout(int(A.c5settle * 1000))
        after5 = pg.evaluate(SNAP_JS)
        n_tel = r5["n"]
        shift = ((r5["c1"] - r5["c0"])
                 if (r5["c0"] is not None and r5["c1"] is not None) else 0.0)
        d5_tower = abs(after5["towerCx"] - before5["towerCx"])
        d5_target = abs(after5["camTowerT"] - before5["camTowerT"])
        d5_cam = abs(after5["camX"] - before5["camX"])
        d5_anchor = (abs(after5["anchor"] - before5["anchor"])
                     if (after5["anchor"] is not None and before5["anchor"] is not None)
                     else None)
        moved = (n_tel > 0) and (abs(shift) >= 30.0)
        ok5 = (moved and (d5_target <= 1.0) and (d5_cam <= 4.0)
               and (d5_anchor is None or d5_anchor <= 0.5))
        out("[%s] C5 加载：瞬移 %.0fpx ｜ 挂上 %d 个体 ｜ 该组自己的中心 %s → %s"
            "（移动 %.1fpx，要求 ≥30 才算真触发）"
            % (A.tag, A.c5dx, n_tel,
               ("%.1f" % r5["c0"]) if r5["c0"] is not None else "N/A",
               ("%.1f" % r5["c1"]) if r5["c1"] is not None else "N/A", shift))
        if not moved:
            out("[%s] C5 ⇒ FAIL（**判据空转**）：瞬移没能造成 ≥30px 的位移（挂上 %d 个体）"
                " ⇒ 本项什么都没测到 —— 不许记 SKIP" % (A.tag, n_tel))
        else:
            out("[%s] C5 塔真被挪走 ⇒ camTowerTarget %s → %s（Δ=%.2f，应 ≤1）｜ "
                "CAM.x %s → %s（Δ=%.2f，应 ≤4）｜ anchor %s → %s（Δ=%s，应 ≤0.5）⇒ %s"
                % (A.tag, before5["camTowerT"], after5["camTowerT"], d5_target,
                   before5["camX"], after5["camX"], d5_cam,
                   before5["anchor"], after5["anchor"],
                   ("%.2f" % d5_anchor) if d5_anchor is not None else "N/A（无该出口）",
                   "OK" if ok5 else "FAIL"))
            out("[%s] C5 （信息项）产品口径的 `towerCenterX` 这一趟动了 %.1fpx"
                " —— 旧版本这个出口是『全部 `_fragile` 平均』，位移会被画笔填充块稀释"
                % (A.tag, d5_tower))
        pg.screenshot(path="_gm_q_camtower_%s_3_tele.png" % A.tag)

        # ---------- 汇总 ----------
        # ★C1~C4 必须为真；C5 也**必须为真**（第十二批：它不再有条件豁免 ——
        #   加载是瞬移，必定触发，所以"没触发"本身就是夹具坏了，要红）。
        out("[%s] ─────────────" % A.tag)
        for nm, v in [("C1 机位就位", ok1), ("C2 锚点=出生点", ok2), ("C3 两出口一致", ok3),
                      ("C4 画一笔不动机位", ok4), ("C5 塔被推动不动机位", ok5)]:
            out("[%s]   %-22s %s" % (A.tag, nm, {True: "OK", False: "FAIL", None: "SKIP"}.get(v, "?")))
        allok = all(v is True for v in [ok1, ok2, ok3, ok4, ok5])
        if errs:
            out("[%s] errors = %s" % (A.tag, errs[:2]))
        out("[%s] VERDICT: %s" % (A.tag, "CAMT_OK" if allok else "CAMT_BAD"))
        finish(0 if allok else 1)


main()
