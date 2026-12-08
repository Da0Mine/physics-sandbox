# -*- coding: utf-8 -*-
"""量 第十批 ⑦ + 第十一批 ③④「画笔 → 快速绘制填充」。

用户原话（第十批，一句话里塞了五件事，逐条对号入座）：
  「第一个画笔功能更改一下它的功能，**还是能作画**，然后**画笔画的区域，就会自动填充方块**，
    相当于一个快速绘制的功能，并且**选中后下面也会展开选项**，可以**选择填充方形还是圆形
    还是三角形**，并且可以**调控填充的大小**；**填充要以最密的模式填充，就是刚好该区域
    能装下这么多**」

★★第十七批 ④ 的**规格变更**（用户原话：「把那个画区域填充物体的那个默认大小改成 48」）：
  出厂默认 `TOOL.psize` **32 → 48**。⇒ 本文件里**所有把 32 当默认值写死的地方**都必须跟着走，
  否则就会出现"产品改对了、尺子报红"（规格变更型假红）。逐处：
    · F1 新增 `默认尺寸 == 48`（并顺带钉住两个控件的初值也是 48）—— 这是本条需求的**唯一正面判据**；
    · F3 的填充尺寸 `s3` 从 32 改成 48（它量的是"用**出厂默认**画一笔"）；
    · F5 的单调性下界从 `v5 > 32` 改成 `v5 > 48`（"块更少"的对照基准换了）；
    · F5 ①"滑条真的接到产品上"的判据从 `!= 32` 改成**与拖前读数比**（`!= v0`）
      —— 写死成 `!= 48` 也行，但"值必须**变了**"才是这条判据的本意，且对下一次改默认免疫。
  ★校准臂：`_backups/index_20261008_pre-batch16_6541be83.html`（= 32 那一代）⇒ F1/F3 必红。

★★第十一批的三处**规格变更**（用户新原话 ⇒ 尺子必须跟着走，否则就是"尺子假红"）：
  ① 「画完松手，那个画笔的**画迹应该消失**啊」 ⇒ F3 的 `penN ≥ 1` 翻成 **`penN == 0`**。
     ★这是**负指标**：判"某个东西**不在**"比判"在"难，所以必须显式量、不能靠看截图。
     它守的是 `finishStroke()` 里"不再生成笔画本体"那一刀 —— 而且那一刀同时修掉了
     「填充块松手后全掉到虚空」（贴边块的墨线薄板与笔画线薄板重叠 ~4.6px ⇒ 出生即被猛推）。
  ② 「旁边不要用那个**选择框**来改变大小，而是改成一个**滑动条加一个数字输入框**来调节」
     ⇒ F1 从"数 `data-psize` 按钮有几档"改成"**不许再有 `[data-psize]` 按钮**，
     必须有一个 `input[type=range]` 和一个 `input[type=number]`"；F5 改成**真拖滑条**。
  ③ 第十一批同时把相机锚点换掉了（见 `_gm_q_camtower.py`）⇒ 本尺子里"进建造模式后
     CAM.x = ?"这个前提**必须现读现算**，不许照抄第十批的 969.9（那次是"全部 `_fragile`
     平均"算出来的数，改后口径变了）。

## 口径（判据挂**产品级语义**，不挂引擎实现位）

    F1 结构   ：`#psub` 存在；`data-pshape` **恰好**是 rect/circle/tri 三颗（用户点名的三种）；
                ★**出厂默认尺寸 == 48**（`TOOL.psize` 与两个控件的 `value` 三处同值，
                  第十七批 ④ 的规格；改前是 32）；
                **尺寸控件 = 滑条 + 数字框**（第十一批）：
                · `#psub` 里**不许**再有 `[data-psize]`（用户点名要去掉的那个"选择框"）；
                · 必须有 `input[type=range]#prange` 与 `input[type=number]#pnum`；
                · 两者的 `min/max` 必须一致且没写反（8 / 96），初值 == `TOOL.psize`；
                  滑条 `step` ∈ [1,8]（档位够细）、数字框 `step == 1`（能键入任意整数）；
                · 两者的 `pointer-events` 必须是 `auto` —— ★这一条是**必需**而不是挑刺：
                  `.tools` 及其子元素一律 `pointer-events:none`（R60c，为了让画布收到手势），
                  新控件不自己声明 `auto` 就是"看得见、拖不动"。
                · `#psub` 初始不显示（画笔没选中时它不该露出来）。
                ★数的是 **DOM 真值**，不看产品自报的任何东西。
    F2 展开   ：真实点击「画笔」按钮 ⇒ `#psub` 可见，且形状行 `#tsub` / 器件行 `#dsub`
                **同时**不可见（三行互斥 —— 用户要的是"选中后下面展开选项"，
                不是"再多一行都在"）。
    F3 填充   ：`towerhold` 态下用**合成 PointerEvent** 画一个半径 R 的圆（16 边形，见下），
                （用**出厂默认尺寸 48** —— 第十七批 ④），
                收笔瞬间（同一个 tick，块还没被物理碰过）读 `__game.fillInfo()`：
                · `fillN` **恰好等于尺子独立重算的格数**；
                · `penN == 0`（画迹已消失 —— 第十一批；见上 ①）。
                ★**数量相等这一条同时锁住两件事**：
                  · 产品若改用比"块边长"更稀的步长（间隙 > 0）⇒ 块数会**少于**重算值；
                  · 产品若放宽成"格心在内"（边界块压线）⇒ 块数会**多于**重算值。
                  两边都错不了，所以不需要另立"间隙"判据去逐块量距离。
                ★★**前提条件必须先验**（第十一批新增，见下面「夹具静定」第二条）：
                  产品现在有"已被占住的格位不再塞块"（`fillPacked` 的 `occ` 闸）。尺子的
                  独立重算**不含**这条 ⇒ 只要有一格落在既有 `_fragile` 体旁边，读数就会
                  差出来。**那是夹具越界，不是产品错** ⇒ 先算"有几格会被闸掉"，非 0 就报
                  `INCONCLUSIVE`，绝不直接判 FAIL。
    F4 形状   ：点「填充圆形」⇒ 用**同样手法**在另一片空地再画一次 ⇒ 新增的每一块
                `shape` 都必须是 `circle`（且数量仍等于按 circle 口径重算的值）。
                ★同时验"换形状真的换到了块本身"，不是只换个按钮颜色。
    F5 大小   ：**真鼠标拖滑条** ⇒ 读 `TOOL.psize`；
                · 拖完的值 V 必须**变了**（与拖前读数比；且 V > 48，否则"块更少"这条没意义）、
                  且 `#pnum` 的值**跟着变成 V**（滑条 → 数字框）；
                · 再在数字框里**键入 64** ⇒ `TOOL.psize == 64` 且 `#prange` 的值 == 64
                  （数字框 → 滑条）。★两个方向都要量：只量一个方向，"另一个控件是个装饰"
                  这种毛病照样漏过去。
                · 然后在第三片空地按 V 再画一次 ⇒ 新增块数**严格少于** F3 那次
                  （同样 R 下块越大、装得下的越少），且每块自报 `size == V`。
                ★"可调控"的单向判据：只要单调变少 + 尺寸跟着走，就证明这个旋钮真的接到
                  建体上去了；反过来（换成大尺寸块数不变）就说明它只是个装饰。
    F6 校准臂 ：两支 ——
                · 对 ⑦ **改前**的备份（`_backups/index_20261007_pre-b10c7_7d4a1855.html`）
                  ⇒ 必须 `VERDICT: NO_FILL`（那时没有 `#psub`、没有 `fillInfo()`）。
                · ★★对**第十批终版**的备份（`_backups/index_20261007_pre-batch11_786a4dde.html`）
                  ⇒ 必须 `VERDICT: FILL_FAIL`。**这一支守的才是第十一批的三条规格**：
                  那个备份里 ① 笔画本体还在（`penN == 1`）、② 尺寸是四颗 `data-psize` 按钮、
                  ③ 没有滑条/数字框。若把这三条判据写反/写松，这一臂会**误报绿**。

## 为什么 F3/F4/F5 用合成的 PointerEvent

画笔链路（`cv.pointerdown` → `startStroke` → `pointermove` 收集 → `pointerup` → `finishStroke`）
在 `towerhold` 态下都落在视口**内**，本该能用真鼠标。这里仍用合成事件，是为了**精确控制
落点的世界坐标**：合成事件可以直接给出视口外/任意亚像素坐标，而真鼠标只有整数像素
（且会受 `#panelToggle` 之类的浮层干扰）。★这不是绕过产品：派发的是 `cv` 上**同一个**
`pointerdown` 监听器与 `document` 上**同一个** `pointermove`/`pointerup` 监听器，
产品代码一行都不跳，也没有调用任何内部函数。

## 夹具静定（★这两条是量尺能不能算数的前提）

  ① **不要站在刀刃上**：F3~F5 断言的是「产品算出的格数 == 尺子独立重算的格数」。而
     "格心/角点恰好落在区域边界上"时，两边的浮点结果可能分道扬镳 —— 那不是产品错，
     是**夹具把判据放在了刀刃上**。
     ⇒ 尺子在派发事件**之前**先算一遍：所有采样点（每格 9 个）到区域边界的**最小距离**；
       小于 `--min-margin`（默认 1.2px）就把半径微调 0.2% 重算，直到离开边界为止。
       产品拿到的就是这个"已经离开边界"的半径，两边必然一致。
  ② ★★**先验"产品会不会把这一格闸掉"**（第十一批新增）：产品现在多了一条"已被占住的
     格位不再塞块"（`_tmp_b11_diag.py` 证明它拦的是"出生即重叠 ⇒ 几千 px/s 甩飞"）。
     尺子的重算里**没有**这条 ⇒ 只要有一格的 AABB 碰到既有 `_fragile` 体（塔块、
     上一笔画的方块阵），读数就会差出来。**那是夹具越界、不是产品错。**
     ⇒ 派发事件前先跑一遍这条闸的**独立实现**（`OCC_JS`），把"会被闸掉的格数"打印出来；
       非 0 就报 `INCONCLUSIVE` 并点名是哪一格被谁碰到，**绝不判 FAIL**。
     ★误差余量取 `--occ-pad 4px`（比产品的 `BND_INK=2.325` 宽）—— 宁可多报越界，
       不可把"其实已经擦到边"的那一格放过。

## 三臂

  正臂   ：`--tag B10_fill`                    → 期望 `VERDICT: FILL_OK`
  校准臂①：`--tag CAL --url <pre-b10c7 备份>`  → 期望 `VERDICT: NO_FILL`
  校准臂②：`--tag CALL --url <pre-batch11 备份>` → 期望 `VERDICT: FILL_FAIL`
           ★★第十一批加的这支才是真的在测新规格（画迹消失 / 滑条+数字框）。

用法：
  D:/python3.12.1/python.exe _gm_q_fill.py --tag B11_fill
  D:/python3.12.1/python.exe _gm_q_fill.py --tag CAL  --url <pre-b10c7 备份的 file:// URI>
  D:/python3.12.1/python.exe _gm_q_fill.py --tag CALL --url <pre-batch11 备份的 file:// URI>
"""
import argparse
import json
import math
import pathlib
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="B10_fill")
ap.add_argument("--url", default=None, help="可指向备份做校准臂（必须报 NO_FILL）")
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
ap.add_argument("--radius", type=float, default=140.0, help="笔画圆的半径(世界px)")
ap.add_argument("--sides", type=int, default=16, help="圆的采样点数（相邻间距须 >> penKeep 的 9px）")
ap.add_argument("--min-margin", type=float, default=1.2, help="采样点到边界的最小距离下限(px)")
ap.add_argument("--occ-pad", type=float, default=4.0,
                help="夹具越界判定的误差余量(px)：比产品的 BND_INK=2.325 宽一点")
A = ap.parse_args()
if A.url:
    URL = A.url

# ★★第十七批 ④：**出厂默认填充尺寸**。产品侧的真源在 `TOOL` 里那句 `psize:48`
#   （外加 `size` 控件 HTML 上的两个 `value="48"` 与 `fillPacked`/`syncToolUI` 里的兜底）。
#   尺子把它写成一个常量而不是满篇 48 —— 下次再改只动这一行（F1/F3/F5 全跟着走）。
P_SIZE_DEF = 48

# 三个互不重叠的空地（屏幕系）。塔在屏幕 x≈635~765（world 1605~1735），必须避开。
# 左侧可用 [40,620] 放两个 R=140 的圆：中心 180 / 480；右侧 [780,1360] 放一个：中心 1070。
LOT_A = (180.0, 400.0)      # F3：矩形块，**出厂默认 48**（第十七批 ④ 起）
LOT_B = (480.0, 400.0)      # F4：圆形块，同上（用 F3 那一档尺寸做对照）
LOT_C = (1070.0, 400.0)     # F5：矩形块 64（> 默认 ⇒ 装得下的块必须**更少**）

CAM_JS = """()=>{const g=window.__game;
  return (g&&g.CAM)?{m:g.CAM.mode,x:+g.CAM.x.toFixed(2)}:null;}"""

# ---- F1：结构（DOM 真值） --------------------------------------------------------------
# ★★第十一批：尺寸控件从"四颗 data-psize 按钮"换成"滑条 + 数字框"（用户原话）。
#   这里**逐项**把两个控件的属性读回来（tag/type/min/max/step/value/pointer-events），
#   不给产品留"挂个空 input 充数"的空间；`pointer-events` 是必需项（见 docstring F1）。
CTL_JS = """(id)=>{const e=document.getElementById(id);
  if(!e)return null;
  const cs=getComputedStyle(e);
  return {id:id,tag:e.tagName,type:(e.type||''),min:e.getAttribute('min'),
          max:e.getAttribute('max'),step:e.getAttribute('step'),value:e.value,
          pe:cs.pointerEvents,shown:cs.display!=='none',
          w:Math.round(e.getBoundingClientRect().width),
          h:Math.round(e.getBoundingClientRect().height)};}"""
STRUCT_JS = """()=>{
  const ps=document.getElementById('psub');
  const names=(el,attr)=>el?[...el.querySelectorAll('['+attr+']')].map(b=>b.getAttribute(attr)).sort():null;
  const shown=id=>{const e=document.getElementById(id);
      return e?(getComputedStyle(e).display!=='none'):null;};
  const g=window.__game;
  return {hasPsub:!!ps,
          shapes:names(ps,'data-pshape'),
          sizeBtns:names(ps,'data-psize'),
          sizeBtnN:ps?ps.querySelectorAll('[data-psize]').length:null,
          psubShown:shown('psub'), tsubShown:shown('tsub'), dsubShown:shown('dsub'),
          mode:(window.TOOL&&window.TOOL.mode)||null,
          pshape:(window.TOOL&&window.TOOL.pshape)||null,
          psize:(window.TOOL&&window.TOOL.psize)||null,
          hasFillInfo:!!(g&&typeof g.fillInfo==='function'),
          info:(g&&typeof g.fillInfo==='function')?g.fillInfo():null};}"""

# ---- ★★第十一批：产品那条"已被占住的格位不再塞块"的**独立实现**（只读，不改产品） ---------
# 口径与 `fillPacked` 的 `occ` 闸一致：新格位的方块范围（±s/2）与既有 `_fragile` 体的
# 墨线外沿（hw/hh + BND_INK）在两轴都交叠 ⇒ 产品会跳过这一格。
# ★这里把 `BND_INK` 写成常量（产品没把它交出来）：2.325 = `BND_HH*1.55/2`，
#   再加 `--occ-pad` 的余量 ⇒ **宁可多报越界，不可放过擦边**。
OCC_JS = """(arg)=>{
  const s=arg.s, pad=arg.pad, INK=2.325, hh=s/2;
  const occ=[];
  for(const b of (window.bodies||[])){
    if(!b||b.dead||!b._fragile)continue;
    occ.push({x:b.x,y:b.y,hw:(+b.hw||0)+INK+pad,hh:(+b.hh||0)+INK+pad,
              kind:(b._tower?'塔块':(b._fill?'填充块':(b._pen?'笔画':'其他')))});
  }
  const hit=[];
  for(const c of arg.cells){
    for(const o of occ){
      if(Math.abs(c[0]-o.x)<hh+o.hw && Math.abs(c[1]-o.y)<hh+o.hh){
        hit.push({cell:[Math.round(c[0]*10)/10,Math.round(c[1]*10)/10],
                  by:o.kind,at:[Math.round(o.x*10)/10,Math.round(o.y*10)/10]});
        break;
      }
    }
  }
  return {nOcc:occ.length,nHit:hit.length,hit:hit.slice(0,6),
          occKinds:(()=>{const m={};for(const o of occ)m[o.kind]=(m[o.kind]||0)+1;return m;})()};}"""

# ---- 选中哪个形状/尺寸（读 `#psub` 里的 `.act`） -----------------------------------------
ACT_JS = """()=>{const ps=document.getElementById('psub');
  if(!ps)return null;
  const act=a=>[...ps.querySelectorAll('['+a+']')].filter(b=>b.classList.contains('act'))
        .map(b=>b.getAttribute(a));
  return {shape:act('data-pshape'),size:act('data-psize')};}"""

BTN_JS = """(sel)=>{const b=document.querySelector(sel);
  if(!b)return null;const r=b.getBoundingClientRect();
  return {x:r.left+r.width/2,y:r.top+r.height/2,w:r.width,h:r.height};}"""

# ---- 画一笔（派发到 cv / document 上真实的监听器），并在**同一个 tick** 读回结果 --------
STROKE_JS = """(arg)=>{
  const cv=document.getElementById('cv');
  const ev=(t,x,y,tgt)=>tgt.dispatchEvent(new PointerEvent(t,{clientX:x,clientY:y,
      button:0,buttons:(t==='pointerup'?0:1),bubbles:true,cancelable:true,
      pointerId:1,pointerType:'mouse',isPrimary:true,view:window}));
  const N=arg.n, R=arg.r, cx=arg.cx, cy=arg.cy;
  ev('pointerdown',cx+R,cy,cv);
  for(let k=1;k<N;k++){
    const a=2*Math.PI*k/N;
    ev('pointermove',cx+Math.cos(a)*R,cy+Math.sin(a)*R,document);
  }
  /* ★★第十二批 ①：**收笔回到起点**。这 16 个采样点里最后一点在 337.5°、并没有回到 0°
   *   ⇒ 不补这一步就留下 **54.63px** 的缺口（= 弦长 `2R·sin(π/16)`，R=140）。那**不是**
   *   "画了一个圆"，而是**一段没画完的圆弧**。① 之后产品改成"首尾闭合才填"（`penClosed`，
   *   容差 40）⇒ 夹具不补这一步，F3/F4/F5 会**整个假红**。
   *   ★实测（`_tmp_b12a_chain.py`，2026-10-07）：不补 ⇒ `fillN=0`、链首尾 54.63px；
   *     补 ⇒ `fillN=44`。所以这是**夹具的失真**，不是产品的错。
   *   ★尺子侧的独立重算 `cells_for()` **不用改**：回到起点只是在末尾重复一个点，
   *     奇偶规则的形状一模一样（F3 的"数量相等"判据因此仍然成立）。 */
  ev('pointermove',cx+R,cy,document);
  ev('pointerup',cx+R,cy,document);
  const g=window.__game;
  return {info:(g&&typeof g.fillInfo==='function')?g.fillInfo():null,
          mode:(window.TOOL&&window.TOOL.mode)||null};}"""


# ==== 尺子自己的"规范实现"（**独立于产品**：不 import 产品里任何东西，纯按用户语义重写） ====
def pt_in_poly(poly, px, py):
    """奇偶规则（ray casting）—— 与产品同一套数学，但这里是独立重写的一份。"""
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[j]
        if (ay > py) != (by > py):
            x = ax + (py - ay) / (by - ay) * (bx - ax)
            if px < x:
                inside = not inside
        j = i
    return inside


def block_fits(poly, cx, cy, h):
    """「这一格装得下吗」：以格心为心、边长 2h 的正方形取 3×3 九点，九点都在区域内才行。"""
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if not pt_in_poly(poly, cx + dx * h, cy + dy * h):
                return False
    return True


def cells_for(poly, s):
    """按用户语义重算：格数取满(floor) + 居中 + 间隙为 0 + 整块装得下。"""
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    mnx, mny, mxx, mxy = min(xs), min(ys), max(xs), max(ys)
    w, h = mxx - mnx, mxy - mny
    nx, ny = int(w // s), int(h // s)
    if nx < 1 or ny < 1:
        return [], (mnx, mny, w, h, nx, ny)
    ox = mnx + (w - nx * s) / 2.0
    oy = mny + (h - ny * s) / 2.0
    out = []
    for iy in range(ny):
        cy = oy + (iy + 0.5) * s
        for ix in range(nx):
            cx = ox + (ix + 0.5) * s
            if block_fits(poly, cx, cy, s / 2.0):
                out.append((cx, cy))
    return out, (mnx, mny, w, h, nx, ny)


def seg_dist(px, py, ax, ay, bx, by):
    ex, ey = bx - ax, by - ay
    L2 = ex * ex + ey * ey
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * ex + (py - ay) * ey) / L2))
    return math.hypot(px - (ax + ex * t), py - (ay + ey * t))


def min_margin(poly, cells, s):
    """所有采样点（每格 9 个）到区域边界的最小距离 —— 夹具是不是站在刀刃上看这个数。"""
    best = 1e9
    for (cx, cy) in cells:
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                px, py = cx + dx * s / 2.0, cy + dy * s / 2.0
                n = len(poly)
                j = n - 1
                for i in range(n):
                    d = seg_dist(px, py, poly[i][0], poly[i][1], poly[j][0], poly[j][1])
                    if d < best:
                        best = d
                    j = i
    return best


def poly_for(cx, cy, r, n, camx):
    """尺子侧的圆周采样点（**世界系**）：world_x = clientX + CAM.x，world_y = clientY。"""
    return [(cx + math.cos(2 * math.pi * k / n) * r + camx,
             cy + math.sin(2 * math.pi * k / n) * r) for k in range(n)]


def main():
    lines = []

    def out(s):
        print(s)
        lines.append(s)

    def finish(code=0):
        pathlib.Path("_gm_q_fill_%s.txt" % A.tag).write_text("\n".join(lines), encoding="utf-8")
        br.close()
        sys.exit(code)

    def frames(n=2):
        pg.evaluate("(n)=>new Promise(res=>{let k=0;"
                    "const s=()=>{if(++k>=n)res(1);else requestAnimationFrame(s);};"
                    "requestAnimationFrame(s);})", n)

    def wait_mode(mode, ms=9000):
        t = 0
        while t < ms:
            s = pg.evaluate(CAM_JS) or {}
            if s.get("m") == mode:
                return s
            pg.wait_for_timeout(120)
            t += 120
        return None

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

        if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
            # ★★探针修缮（2026-10-08）：`TRAY_LOCKED=true` 起点把手打不开（第十五批②）。
            #   本支不依赖面板内容所以之前没红，但展开是**空转** ⇒ 一并改成摘类。
            pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
            pg.wait_for_timeout(400)

        if not wait_mode("play", 15000):
            out("[%s] VERDICT: INCONCLUSIVE（开场视角没回到 play）" % A.tag)
            finish(3)

        # ★#71 后 #ttoggle 已删、#trow 默认常显，无需展开工具行

        # ---------- F1 结构 ----------
        st = pg.evaluate(STRUCT_JS)
        rng = pg.evaluate(CTL_JS, "prange")
        num = pg.evaluate(CTL_JS, "pnum")
        out("[%s] F1 #psub 存在 = %s ｜ data-pshape = %s ｜ 还有几颗 data-psize 按钮 = %s（该 0 颗）"
            % (A.tag, st["hasPsub"], json.dumps(st["shapes"], ensure_ascii=False), st["sizeBtnN"]))
        out("[%s] F1 尺寸控件① 滑条 = %s" % (A.tag, json.dumps(rng, ensure_ascii=False)))
        out("[%s] F1 尺寸控件② 数字框 = %s" % (A.tag, json.dumps(num, ensure_ascii=False)))
        out("[%s] F1 #psub 初始显示 = %s ｜ TOOL.mode = %s ｜ fillInfo() 可用 = %s ｜ pshape/psize = %s/%s"
            % (A.tag, st["psubShown"], st["mode"], st["hasFillInfo"], st["pshape"], st["psize"]))
        # 两个控件必须"同规格"。★这里**刻意不要求两者 step 相同**：滑条是"档位"
        # （step=2，转起来手感细），数字框是"随便键入"（step=1）—— 要求它们相等是
        # 尺子自己臆想的约束，用户只说了"一个滑动条加一个数字输入框"。
        # 要守的是产品级的三条：① 区间一致且是 8~96；② 滑条粒度足够细（≤8，别一转就跨半个区间）；
        # ③ 数字框能键入任意整数（step==1）；④ 两者都收得到指针事件（否则"看得见、拖不动"）。
        def _num(v):
            try:
                return float(v)
            except Exception:
                return None

        ctl11 = (rng is not None and num is not None
                 and rng["type"] == "range" and num["type"] == "number"
                 and rng["min"] == num["min"] == "8" and rng["max"] == num["max"] == "96"
                 and (_num(rng["step"]) or 0) >= 1 and (_num(rng["step"]) or 0) <= 8
                 and (_num(num["step"]) or 0) == 1
                 and rng["pe"] == num["pe"] == "auto"
                 and str(rng["value"]) == str(st["psize"]) == str(num["value"]))
        # ★★第十七批 ④：**出厂默认尺寸 == 48**。三处必须同值：`TOOL.psize`（写的那个真源）
        #   与两个控件的 `value`（看的那个展示）。只查控件不查 `TOOL.psize` 会漏"HTML 初值改了、
        #   JS 真源没改"；只查 `TOOL.psize` 则会漏"真源改了、界面还显示旧值"。
        #   ★这一条是**正面判据**（新尺子）：改前那一代（32）必须在这里报红。
        def48 = (_num(st["psize"]) == float(P_SIZE_DEF)
                 and _num(rng["value"] if rng else None) == float(P_SIZE_DEF)
                 and _num(num["value"] if num else None) == float(P_SIZE_DEF))
        ok1 = (st["hasPsub"]
               and st["shapes"] == ["circle", "rect", "tri"]
               and st["sizeBtnN"] == 0
               and ctl11
               and def48
               and st["psubShown"] is False
               and st["hasFillInfo"] is True)
        out("[%s] F1 滑条/数字框 同规格(8/96/2 + 值==psize + pointer-events:auto) = %s ⇒ %s"
            % (A.tag, ctl11, "OK" if ok1 else "FAIL"))
        out("[%s] F1 出厂默认尺寸 == %d（TOOL.psize=%s ｜ 滑条=%s ｜ 数字框=%s）= %s ⇒ %s"
            % (A.tag, P_SIZE_DEF, st["psize"], rng and rng["value"], num and num["value"],
               def48, "OK" if def48 else "FAIL（第十七批 ④ 的规格：默认 48）"))
        if not ok1:
            # ★两条红要分开报（校准臂靠这个分辨"改前形态"与"改错了"）：
            #   · 连 `#psub` / `fillInfo()` 都没有 ⇒ NO_FILL（第十批之前的产品）；
            #   · `#psub` 在、但尺寸控件不对 ⇒ FILL_FAIL（第十批终版就是这一种：
            #     四颗 `data-psize` 按钮、没有滑条/数字框）。
            if not st["hasPsub"] or not st["hasFillInfo"]:
                out("[%s] VERDICT: NO_FILL（产品里没有『画笔填充选项行』这一形态）" % A.tag)
            elif ctl11 and not def48:
                # ★★第十七批 ④ 新增这一支：控件形态没问题、**只是出厂默认尺寸不是 48**
                #   ⇒ 单独报出来，免得下次看到 "FILL_FAIL（尺寸控件不是滑条+数字框）" 去查错东西。
                out("[%s] VERDICT: FILL_FAIL（出厂默认尺寸不是 %d —— 第十七批 ④ 的规格；"
                    "实测 TOOL.psize=%s / 滑条=%s / 数字框=%s）"
                    % (A.tag, P_SIZE_DEF, st["psize"], rng and rng["value"], num and num["value"]))
            else:
                out("[%s] VERDICT: FILL_FAIL（#psub 在，但尺寸控件不是『滑条+数字框』）" % A.tag)
            out("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
            finish(2)

        # ---------- 进建造模式（视角到建筑 ⇒ 塔与空地都在同一屏内） ----------
        bb = pg.evaluate(BTN_JS, '#trow [data-tool="build"]')
        if not bb:
            out("[%s] VERDICT: NO_FILL（找不到第一行的建造模式按钮）" % A.tag)
            finish(2)
        pg.mouse.click(bb["x"], bb["y"])
        if not wait_mode("towerhold", 9000):
            out("[%s] VERDICT: INCONCLUSIVE（没停在建筑视角）" % A.tag)
            finish(3)
        camx = (pg.evaluate(CAM_JS) or {}).get("x") or 0.0
        out("[%s] 机位：towerhold ｜ CAM.x = %s ｜ 塔屏幕 x≈%.0f（三个空地中心 %s / %s / %s）"
            % (A.tag, camx, 1670.0 - camx, LOT_A[0], LOT_B[0], LOT_C[0]))

        # ---------- 选中画笔 ----------
        def ensure_brush():
            m = pg.evaluate("()=>(window.TOOL&&window.TOOL.mode)||null")
            if m == "brush":
                return True
            b = pg.evaluate(BTN_JS, '#bsub [data-build="brush"]')
            if not b:
                return False
            pg.mouse.click(b["x"], b["y"])
            pg.wait_for_timeout(260)
            return pg.evaluate("()=>(window.TOOL&&window.TOOL.mode)||null") == "brush"

        if not ensure_brush():
            out("[%s] VERDICT: INCONCLUSIVE（点不亮画笔）" % A.tag)
            finish(3)

        # ---------- F2 展开 + 三行互斥 ----------
        s2 = pg.evaluate(STRUCT_JS)
        ok2 = (s2["psubShown"] is True and s2["tsubShown"] is False and s2["dsubShown"] is False)
        out("[%s] F2 选中画笔 ⇒ #psub 显示=%s ｜ #tsub 显示=%s ｜ #dsub 显示=%s ⇒ %s"
            % (A.tag, s2["psubShown"], s2["tsubShown"], s2["dsubShown"], "OK" if ok2 else "FAIL"))

        # ---------- 夹具静定：把半径微调到"采样点远离边界" ----------
        def settle_theta(cx, cy, s):
            r = A.radius
            for _ in range(400):
                poly = poly_for(cx, cy, r, A.sides, camx)
                cells, geom = cells_for(poly, s)
                if cells:
                    m = min_margin(poly, cells, s)
                    if m >= A.min_margin:
                        return r, poly, cells, geom, m
                r *= 1.002
            return None

        # ---------- 夹具静定②：产品那条 occ 闸会不会把预期格位吃掉 ----------
        def occ_clear(cells, s, tag):
            """返回 True = 这些格位一格都不会被产品的 occ 闸吃掉（夹具没越界）。"""
            o = pg.evaluate(OCC_JS, {"cells": [[float(x), float(y)] for x, y in cells],
                                     "s": float(s), "pad": float(A.occ_pad)})
            out("[%s] %s 夹具越界自检：场上 `_fragile` 体 %d 个 %s ｜ 预期 %d 格里会被闸掉 %d 格"
                % (A.tag, tag, o["nOcc"], json.dumps(o["occKinds"], ensure_ascii=False),
                   len(cells), o["nHit"]))
            for h in o["hit"]:
                out("[%s]    ✗ 格心 %s 落在 %s @%s 的排除框内" % (A.tag, h["cell"], h["by"], h["at"]))
            return o["nHit"] == 0

        # ---------- F3 填充（矩形块，**出厂默认尺寸**） ----------
        s3 = P_SIZE_DEF
        fit = settle_theta(LOT_A[0], LOT_A[1], s3)
        if not fit:
            out("[%s] VERDICT: INCONCLUSIVE（夹具找不到远离边界的半径）" % A.tag)
            finish(3)
        r3, poly3, cells3, geom3, margin3 = fit
        out("[%s] F3 夹具静定：R=%.2f ｜ bbox %.1f×%.1f ⇒ %d×%d 格 ｜ 独立重算 = %d 块 ｜ 最近边界距离 %.2fpx"
            % (A.tag, r3, geom3[2], geom3[3], geom3[4], geom3[5], len(cells3), margin3))
        if not occ_clear(cells3, s3, "F3"):
            out("[%s] VERDICT: INCONCLUSIVE（F3 的格位被既有实体占了 —— 是夹具越界，不是产品错）" % A.tag)
            finish(3)
        before = pg.evaluate("()=>window.__game.fillInfo()")["fillN"]
        res3 = pg.evaluate(STROKE_JS, {"cx": LOT_A[0], "cy": LOT_A[1], "r": r3, "n": A.sides})
        info3 = res3["info"]
        got3 = info3["fillN"] - before
        sizes3 = sorted({it["size"] for it in info3["items"]})
        out("[%s] F3 画完（收笔同 tick）：fillN %d → %d（新增 %d）｜ penN = %d（第十一批应恒为 0）｜ 块尺寸集合 = %s"
            % (A.tag, before, info3["fillN"], got3, info3["penN"], json.dumps(sizes3)))
        ok3 = (got3 == len(cells3)) and (info3["penN"] == 0) and sizes3 == [float(P_SIZE_DEF)]
        out("[%s] F3 新增 %d == 独立重算 %d ｜ 画迹已消失(penN==0) = %s ｜ 块尺寸都是 %d = %s ⇒ %s"
            % (A.tag, got3, len(cells3), info3["penN"] == 0, P_SIZE_DEF,
               sizes3 == [float(P_SIZE_DEF)], "OK" if ok3 else "FAIL"))
        if not ok3 and got3 > 0:
            # 差在哪：把产品给的位置与尺子重算的位置对一遍（只打印前 4 个，便于定位口径分叉）
            prod = sorted([(round(it["x"], 1), round(it["y"], 1)) for it in info3["items"]])
            mine = sorted([(round(x, 1), round(y, 1)) for (x, y) in cells3])
            out("[%s] F3 产品前4 = %s" % (A.tag, prod[:4]))
            out("[%s] F3 尺子前4 = %s" % (A.tag, mine[:4]))
        pg.screenshot(path="_gm_q_fill_%s_1_rect%d.png" % (A.tag, P_SIZE_DEF))

        # ---------- F4 形状（圆形块） ----------
        ok4 = False
        if ensure_brush():
            cb = pg.evaluate(BTN_JS, '#psub [data-pshape="circle"]')
            pg.mouse.click(cb["x"], cb["y"])
            pg.wait_for_timeout(200)
            act = pg.evaluate(ACT_JS)
            fit4 = settle_theta(LOT_B[0], LOT_B[1], s3)
            if fit4 and occ_clear(fit4[2], s3, "F4"):
                r4, poly4, cells4, geom4, margin4 = fit4
                b4 = pg.evaluate("()=>window.__game.fillInfo()")["fillN"]
                res4 = pg.evaluate(STROKE_JS, {"cx": LOT_B[0], "cy": LOT_B[1], "r": r4, "n": A.sides})
                i4 = res4["info"]
                # ★场上此时还留着 F3 那 44 块矩形（都在地面上）—— 断言**不能**扫全部 items，
                #   否则会被旧块污染（第一版就是栽在这：shp4 里混进 rect 直接判 FAIL）。
                #   取「形状 == circle」的子集：F3 全是 rect ⇒ 凡是 circle 必然是这一次新增的，
                #   这个筛法对"旧块下落/散架"免疫（不依赖下标切片）。
                new4 = [it for it in i4["items"] if it["shape"] == "circle"]
                got4 = i4["fillN"] - b4
                shp4 = sorted({it["shape"] for it in new4})
                ok4 = ((act["shape"] == ["circle"]) and (len(new4) == len(cells4))
                       and (shp4 == ["circle"]))
                out("[%s] F4 选『填充圆形』⇒ 按钮 .act = %s ｜ 新增 %d（计数差 %d）== 重算 %d ｜ "
                    "新增块形状 = %s ⇒ %s"
                    % (A.tag, json.dumps(act["shape"], ensure_ascii=False), len(new4), got4,
                       len(cells4), json.dumps(shp4, ensure_ascii=False), "OK" if ok4 else "FAIL"))
            else:
                out("[%s] F4 SKIP：夹具找不到远离边界的半径，或格位被既有实体占住" % A.tag)

            # 收回矩形，给 F5 一个干净的对照基准
            rb = pg.evaluate(BTN_JS, '#psub [data-pshape="rect"]')
            pg.mouse.click(rb["x"], rb["y"])
            pg.wait_for_timeout(180)

        # ---------- F5 大小（真拖滑条 + 数字框，块应更少） ----------
        # ★★第十一批：控件换成"滑条 + 数字框" ⇒ 判据也必须跟着换。
        #   · 只量"TOOL.psize 变了"是不够的 —— 那可能是尺子自己在探针里赋的值；
        #   · 所以**两个控件各驱动一次**，并各自核**另一个控件跟着变**：
        #       拖滑条 → psize 变 + 数字框跟着变 ；
        #       在数字框键入 → psize 变 + 滑条跟着变 。
        #   ★`ensure_brush()` 之后 `#psub` 才展开（`display:flex`）；没展开时
        #     `getBoundingClientRect()` 全是 0 ⇒ 真鼠标会点到 (0,0)。所以先确认它可见。
        ok5 = None
        ok5sl = ok5ty = None
        if ensure_brush():
            vis = pg.evaluate("()=>{const e=document.getElementById('psub');"
                              "return e?getComputedStyle(e).display!=='none':false;}")
            if not vis:
                out("[%s] F5 SKIP：#psub 没展开，真鼠标会点到 (0,0)" % A.tag)
            else:
                rr = pg.evaluate(BTN_JS, "#prange")
                nn = pg.evaluate(BTN_JS, "#pnum")
                # ---- ① 真鼠标拖滑条：从当前值 ~30% 处按下，拖到 ~72% 处松手 ----
                v0 = pg.evaluate("()=>(window.TOOL||{}).psize")
                out("[%s] F5 滑条 rect = %s ｜ 数字框 rect = %s ｜ 拖前 TOOL.psize = %s（出厂默认应 %d）"
                    % (A.tag, json.dumps(rr, ensure_ascii=False), json.dumps(nn, ensure_ascii=False),
                       v0, P_SIZE_DEF))
                x_from = rr["x"] - rr["w"] / 2 + rr["w"] * 0.30
                x_to = rr["x"] - rr["w"] / 2 + rr["w"] * 0.72
                pg.mouse.move(x_from, rr["y"])
                pg.mouse.down()
                for k in range(1, 9):
                    pg.mouse.move(x_from + (x_to - x_from) * k / 8.0, rr["y"])
                    pg.wait_for_timeout(24)
                pg.mouse.up()
                pg.wait_for_timeout(220)
                v_drag = pg.evaluate("()=>(window.TOOL||{}).psize")
                s_drag = pg.evaluate("()=>{const e=document.getElementById('pnum');"
                                     "return e?e.value:null;}")
                r_drag = pg.evaluate("()=>{const e=document.getElementById('prange');"
                                     "return e?e.value:null;}")
                # 判"滑条真的接到了产品上"：值必须**变了**（与拖前读数比 —— 写死成具体数字
                #   会被下一次"改默认尺寸"带偏，而这条判据的本意就是"这个旋钮是活的"）、
                #   必须落在 [8,96]、且数字框同步
                ok5sl = (isinstance(v_drag, (int, float)) and 8 <= v_drag <= 96
                         and str(s_drag) == str(int(v_drag)) and str(r_drag) == str(v_drag)
                         and int(v_drag) != int(v0 or -1))
                out("[%s] F5 ①拖滑条 ⇒ TOOL.psize = %s ｜ 数字框 = %s ｜ 滑条 = %s ｜ "
                    "数字框同步 = %s ⇒ %s"
                    % (A.tag, v_drag, s_drag, r_drag, str(s_drag) == str(int(v_drag)) if v_drag else False,
                       "OK" if ok5sl else "FAIL"))
                # ---- ② 在数字框里键入 64：滑条必须跟着回灌 ----
                pg.mouse.click(nn["x"], nn["y"])
                pg.wait_for_timeout(120)
                pg.keyboard.press("Control+a")
                pg.keyboard.type("64")
                pg.wait_for_timeout(260)
                v_type = pg.evaluate("()=>(window.TOOL||{}).psize")
                r_type = pg.evaluate("()=>{const e=document.getElementById('prange');"
                                     "return e?e.value:null;}")
                ok5ty = (int(v_type or 0) == 64 and str(r_type) == "64")
                out("[%s] F5 ②在数字框键入 64 ⇒ TOOL.psize = %s ｜ 滑条 = %s ｜ 滑条同步 = %s ⇒ %s"
                    % (A.tag, v_type, r_type, str(r_type) == "64", "OK" if ok5ty else "FAIL"))
                # ---- ③ 用这个尺寸在第三片空地画一笔 ----
                v5 = int(v_type or 0)
                fit5 = settle_theta(LOT_C[0], LOT_C[1], float(v5)) if v5 > 0 else None
                if not fit5:
                    out("[%s] F5 SKIP：夹具找不到远离边界的半径" % A.tag)
                elif not occ_clear(fit5[2], float(v5), "F5"):
                    out("[%s] F5 SKIP：格位被既有实体占住（夹具越界）" % A.tag)
                else:
                    r5, poly5, cells5, geom5, margin5 = fit5
                    b5 = pg.evaluate("()=>window.__game.fillInfo()")["fillN"]
                    res5 = pg.evaluate(STROKE_JS, {"cx": LOT_C[0], "cy": LOT_C[1], "r": r5,
                                                   "n": A.sides})
                    i5 = res5["info"]
                    # 只认「尺寸 == v5」的子集（前面 F3/F4 那一批是 P_SIZE_DEF）—— 免疫旧块下落/散架。
                    new5 = [it for it in i5["items"] if it["size"] == float(v5)]
                    got5 = i5["fillN"] - b5
                    sizes5 = sorted({it["size"] for it in new5})
                    ok5 = ((len(new5) == len(cells5)) and (len(new5) < len(cells3))
                           and sizes5 == [float(v5)] and v5 > P_SIZE_DEF)
                    out("[%s] F5 ③按 %d 画一笔 ⇒ 新增 %d（计数差 %d；F3 同条件 %d 档 = %d，应更少）｜ "
                        "重算 %d ｜ 新增块尺寸集合 = %s ⇒ %s"
                        % (A.tag, v5, len(new5), got5, P_SIZE_DEF, len(cells3), len(cells5),
                           json.dumps(sizes5), "OK" if ok5 else "FAIL"))
        ok5 = (ok5sl and ok5ty and ok5 is True) if (ok5sl is not None or ok5 is not None) else None
        if ok5sl is not None or ok5 is not None:
            out("[%s] F5 汇总：滑条驱动=%s ｜ 数字框驱动=%s ｜ 建体跟着走=%s"
                % (A.tag, ok5sl, ok5ty, ok5))
        pg.screenshot(path="_gm_q_fill_%s_2_final.png" % A.tag)

        # ---------- 汇总 ----------
        out("[%s] ─────────────" % A.tag)
        for nm, v in [("F1 结构(滑条+数字框+默认%d)" % P_SIZE_DEF, ok1), ("F2 展开+互斥", ok2),
                      ("F3 填充(矩形%d)" % P_SIZE_DEF, ok3),
                      ("F4 形状(圆形)", ok4), ("F5 大小(滑条/数字框)", ok5)]:
            out("[%s]   %-22s %s" % (A.tag, nm, {True: "OK", False: "FAIL", None: "SKIP"}.get(v, "?")))
        # ★三种结论分开：**FAIL**（有项判红）/ **INCOMPLETE**（F5 没测到 ⇒ 不许冒领 OK）/
        #   **OK**（五项全真）。把 SKIP 混进 OK 会高估回归覆盖，混进 FAIL 会冤枉产品。
        core = all([ok1 is True, ok2 is True, ok3 is True, ok4 is True])
        allok = core and ok5 is True
        if errs:
            out("[%s] errors = %s" % (A.tag, errs[:2]))
        verdict = "FILL_OK" if allok else ("FILL_INCOMPLETE" if core and ok5 is None
                                          else "FILL_FAIL")
        out("[%s] VERDICT: %s" % (A.tag, verdict))
        finish(0 if allok else 1)


main()
