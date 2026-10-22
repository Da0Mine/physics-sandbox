# -*- coding: utf-8 -*-
"""_gm_q_fillfrz.py —— 量需求⑬「接地填充组冻结（悬空沙方块）」。

用户原话（2026-10-09）：
    「新增一个功能，在用画笔进行批量填充时，如果圈选区域使有的填充物接触到地面的话，
      则与该接触到地面的填充物相连的所有填充物的状态暂不更新，也就是如果悬空则保持悬空
      状态，要倾倒则保持其状态，只有其他物体碰撞到了其或者发射物撞到了，才把此整体进行
      状态更新，就好像我的世界游戏里面的悬空沙方块一样」

## 判据挂哪个**产品级语义**（一句话一条）

  A0 落地面  ：★★**需求⑬-b**（用户 2026-10-09 追加，附截图：「你这个填充也得**从地面开始
             填充**啊，你得保证**确实有物体连接着地面**……而不是这样全部悬空啊」）→
             圈选够到地面时，填充**最下排的碰撞盒底边必须真的落在地面线上**（离地 ≤ 6px）。
             旧口径（纵向居中反解 ⇒ 底边停在离地 33px）会被这一条抓住。
  A1 冻结   ：「接地的那一组的**所有**填充物状态暂不更新」→ 画一片**底边贴地**的填充后，
             被冻结的块数 == 该批**接地连通组**的块数（本次夹具里整片都在地面上 ⇒ 全批）。
  A2 静态   ：「暂不更新」的**机制**必须真的是"不动"→ 每个成员 `mb.isStatic === true`
             （不是"睡一觉"：睡着的东西重力还在拉，悬空必掉）。
  A3 ★零漂移：「如果悬空则保持悬空状态，要倾倒则保持其状态」→ 静置 1.2s 后，
             成员相对**冻结瞬间**的位移 ≤ `--drift-max`（0.05px）、转角 ≤ 0.001 rad。
             ★这是本条需求的**唯一正面量**，末态 + 绝对量口径。
  D1 悬空放过：★★⑬-b 的**另一半**（A0 的反面）：**真悬空**（区域没够到地面、底边离地
             `--d-gap`=30px）的一小片 ⇒ **一块都不该被冻结**。旧余量"一个块高 + 2px"=50px
             ⇒ 会把它冻在半空 —— 那正是用户截图里那个"整片悬空却被冻结"。
  D2 真在掉  ：那一片在 0.9s 内**真的下落** ≥ `--d-fall-min`（12px）——与 A3 是同一个量
             的两端（冻结 ≤0.05px vs 自由 ≥12px，240× 分离度）。
  B1 负对照 ：「**接触地面**才算」→ 同样大小的一片画在**离地 320px** 处 ⇒
             **一块都不该被冻结**（否则"接地"这个前提根本没在起作用）。
  B2 真在动  ：★**防重言式的核心**：那一片在 1.6s 内**真的下落** ≥ `--fall-min`（80px）。
             没有这一条，"A3 零漂移"可能只是"这个场景里谁也不动"。
  C1 唤醒    ：「只有其他物体碰撞到了其或者发射物撞到了，才把此整体进行状态更新」→
             上片自由落体砸到下片冻结组之后，**整组** `_frz` 清零、`mb.isStatic === false`。
  C2 真被撞动 ：「才把此整体进行**状态更新**」→ 唤醒后 0.6s 内，该组**最大单块位移** ≥
             `--wake-min`（2px）。★与 A3 是**同一个量**：先 0.05px 以下、后 ≥2px ⇒
             40× 以上的分离度，重言式不可能同时满足两条。
  C3 时间序  ：唤醒必须发生在上片**接触之后**（首次 `gap ≤ --contact-gap` 的那一帧之前，
             组必须仍是"全静态 + 零漂移"）⇒ 排除"自己醒的"。

## 四臂怎么相互证伪（本支的骨架）

  同一次会话、同一份夹具：
     ① 先画**接地**那片（下片）⇒ 底排贴地（A0）、整片冻结，之后 1.4s 内 aDrift ≡ 0；
     ② 再画**不接地**那片（上片，同尺寸、正上方 `--lift`）⇒ 不冻结，自己往下掉；
     ③ 它砸在下片上 ⇒ 下片整组解冻、开始动；
     ④ 最后画**真悬空**那一小片（底边离地 `--d-gap`=30px）⇒ 同样一块都不冻、自己往下掉。
  ⇒ 一个"漂移"读数，在**同一份载荷**上经历过 `0 → 非 0`，且中间那次"非 0"由
    **物理接触**触发 —— A3/C2 同时成立时，"冻结"与"唤醒"两个语义都不可能靠巧合蒙对。
  ⇒ A0/D1 是**一对反面**："够到地面 ⇒ 贴地且冻结" ＋ "没够到地面 ⇒ 自由落体"，
    把「全冻」和「全不冻」两端退化都排除。

## 夹具静定（★注意：这条决定了"0.5px 级"的判据算不算数）

  ① 填充是**矩形片**，画成闭合笔画。区域的 bbox 按 `fillPacked` 的口径**反解**：
     格位步长 = `psize`、格数取 `floor(w/s)`；横向居中、两边各留 `--margin`（默认 2px）
     余量；纵向由 `rect_for()` 给（见它的注释）—— **下片**让区域**越过地面线** `--clip`
     ⇒ 产品应"纵向夹到地面线 + 底排贴地"（A0 量这个）；**上片 / D 臂**则让区域底离地
     `--lift` / `--d-gap` ⇒ 走"居中反解"那一支（不该冻结）。
  ② 派发笔画之前先跑一遍**独立重算**（本文件自己的 `cells_rect()`，不 import 产品任何东西），
     并把 `fillInfo().fillN` 的增量与它对齐；不等就报 `INCONCLUSIVE`（夹具越界，不是产品错）。
  ③ 还要先验那片空地是**空的**（既有 `bodies` 里没有任何体的 AABB 落在两个区域里）；
     非空 ⇒ `INCONCLUSIVE`，绝不判 FAIL。

用法：
  D:/python3.12.1/python.exe _gm_q_fillfrz.py --tag FILLFRZ
  D:/python3.12.1/python.exe _gm_q_fillfrz.py --tag CAL --url file:///...pre-fillfreeze.html
      ⇒ 负对照（改前那一代）必须报 `FILLFRZ_BAD`（A1 就该红：一块都不冻结）。
"""
import argparse
import json
import pathlib
import sys

from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="FILLFRZ")
ap.add_argument("--url", default=None, help="可指向改前备份做负对照（必须报 FILLFRZ_BAD）")
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
ap.add_argument("--size", type=float, default=48.0, help="填充块边长（= 产品出厂默认 48）")
ap.add_argument("--nx", type=int, default=4, help="格数（列）")
ap.add_argument("--ny", type=int, default=3, help="格数（行）")
ap.add_argument("--x0", type=float, default=860.0, help="区域左边（**屏幕** x；塔在 ~635~765，取右侧空地）")
ap.add_argument("--margin", type=float, default=2.0, help="区域边到最近格位采样点的余量(px)")
ap.add_argument("--clip", type=float, default=20.0,
                help="下片区域**越过地面线**多少 px（真实用户几何：圈选画到地面甚至更低）。"
                     "产品正确响应 = 纵向夹到地面线 + 底排贴地 ⇒ A0 量到的离地净空 ≈ FILL_GAP/2")
ap.add_argument("--lift", type=float, default=320.0, help="上片整体抬高多少（px）⇒ 留着自由落体")
ap.add_argument("--hold", type=int, default=1400, help="①→② 之间的静置观察窗口(ms)")
ap.add_argument("--watch", type=int, default=1600, help="②之后的总观察窗口(ms)")
ap.add_argument("--drift-max", type=float, default=0.05, help="A3：冻结块的最大位移(px)")
ap.add_argument("--dth-max", type=float, default=0.001, help="A3：冻结块的最大转角(rad)")
ap.add_argument("--gap-ground-max", type=float, default=6.0,
                help="A0（需求⑬-b）：够到地面的那批填充，最下排**碰撞盒底边**离地净空上限(px)。"
                     "理论值 ≈ FILL_GAP/2 = 3px，叠加 BND_INK 外扩后 ≈ 0.7px ⇒ 默认 6 留余量")
ap.add_argument("--d-gap", type=float, default=30.0,
                help="D 臂（⑬-b 另一半）：**真悬空**片的底边离地多少 px（要落在"
                     "「新余量 5px」与「旧余量 一个块高+2px=50px」之间 ⇒ 旧口径会误冻它）")
ap.add_argument("--d-x", type=float, default=430.0, help="D 臂区域的屏幕 x（避开创口/碎块）")
ap.add_argument("--d-nx", type=int, default=2, help="D 臂格数（列）")
ap.add_argument("--d-ny", type=int, default=2, help="D 臂格数（行）")
ap.add_argument("--d-fall-min", type=float, default=12.0, help="D 臂：悬空片应真的下落 ≥ 该值(px)")
ap.add_argument("--d-wait", type=int, default=900, help="D 臂观察窗口(ms)")
ap.add_argument("--fall-min", type=float, default=80.0, help="B2：上片在接触前的下落量下限(px)")
ap.add_argument("--wake-min", type=float, default=2.0, help="C2：唤醒后最大单块位移下限(px)")
ap.add_argument("--contact-gap", type=float, default=2.0,
                help="C3：判定「已接触」的竖向净空(px)")
ap.add_argument("--shot", default=None, help="存末态截图到 <路径>.png")
A = ap.parse_args()
URL = A.url or pathlib.Path("index.html").resolve().as_uri()
HAS_FRZ = (A.url is None)          # 改前备份里没有本功能 ⇒ 相关 JS 一律判空

CAM_JS = "()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode,x:+g.CAM.x.toFixed(2)}:null;}"
BTN_JS = "(sel)=>{const b=document.querySelector(sel);if(!b)return null;const r=b.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2,w:r.width,h:r.height};}"
FILLINFO_JS = "()=>{const g=window.__game;return (g&&typeof g.fillInfo==='function')?g.fillInfo():null;}"

# ---- 画一个**闭合矩形笔画**（派发到 cv / document 上真实的监听器；与 `_gm_q_fill.py` 同源手法）----
STROKE_JS = """(a)=>{
  const cv=document.getElementById('cv');
  const ev=(t,x,y,tgt)=>tgt.dispatchEvent(new PointerEvent(t,{clientX:x,clientY:y,
      button:0,buttons:(t==='pointerup'?0:1),bubbles:true,cancelable:true,
      pointerId:1,pointerType:'mouse',isPrimary:true,view:window}));
  const x0=a.x0,y0=a.y0,x1=a.x1,y1=a.y1;
  const P=[[x0,y0],[x1,y0],[x1,y1],[x0,y1],[x0,y0]];   /* ★收笔回到起点（闭合才填） */
  ev('pointerdown',P[0][0],P[0][1],cv);
  for(let i=1;i<P.length;i++)ev('pointermove',P[i][0],P[i][1],document);
  ev('pointerup',P[P.length-1][0],P[P.length-1][1],document);
  const g=window.__game;
  return {info:(g&&typeof g.fillInfo==='function')?g.fillInfo():null};}"""

# ---- 冻结态读数（纯读） ----
FRZ_JS = """()=>{
  const bs=window.bodies||[];
  let nFrz=0,nStatic=0,nFill=0,maxBot=-1e9,minTop=1e9;
  for(let i=0;i<bs.length;i++){const b=bs[i];if(!b||b.dead)continue;
    if(b._fill){
      nFill++;
      const bb=b.mb&&b.mb.bounds;
      if(bb){ if(bb.max.y>maxBot)maxBot=bb.max.y; if(bb.min.y<minTop)minTop=bb.min.y; }
    }
    if(b._frz){nFrz++;if(b.mb&&b.mb.isStatic)nStatic++;}}
  const gs=(typeof FRZ_GROUPS!=='undefined')?FRZ_GROUPS:[];
  return {nFrz:nFrz,nStatic:nStatic,nFill:nFill,maxBot:maxBot,minTop:minTop,
          nGroups:gs.filter(g=>!g.dead).length,
          groups:gs.filter(g=>!g.dead).map(g=>({id:g.id,n:g.n,
            live:g.mem.filter(m=>m&&!m.dead&&m._frz===g.id).length}))};}"""

IDX_JS = """(mode)=>{
  const out=[],bs=window.bodies||[];
  for(let i=0;i<bs.length;i++){const b=bs[i];
    if(!b||b.dead)continue;
    if(mode==='frz'){if(b._frz)out.push(i);}
    else{if(b._fill&&!b._frz)out.push(i);}}
  return out;}"""

BORN_JS = """(idx)=>{
  const out={},bs=window.bodies||[];
  for(const i of idx){const b=bs[i];if(!b||b.dead)continue;
    out[i]=[+b.x.toFixed(4),+b.y.toFixed(4),+(b.th||0).toFixed(6)];}
  return out;}"""

# ---- 空地自检：既有体的 AABB 有没有落进这块区域（夹具越界 ⇒ INCONCLUSIVE）----
CLEAR_JS = """(a)=>{
  const bs=window.bodies||[];
  const hit=[];
  const x0=a.x0,x1=a.x1,y0=a.y0,y1=a.y1;
  for(let i=0;i<bs.length;i++){const b=bs[i];
    if(!b||b.dead)continue;
    let bb=b.mb&&b.mb.bounds;
    if(bb){ if(bb.min.x<x1&&bb.max.x>x0&&bb.min.y<y1&&bb.max.y>y0)
              hit.push({i:i,x:+b.x.toFixed(1),y:+b.y.toFixed(1),
                        fill:!!b._fill,tower:!!b._tower,kind:b.kind||null}); }
    else { const sc=b.sc||1,px=(b.wx!=null?b.wx:b.x),py=(b.wy!=null?b.wy:b.y);
           const hw=(b.hw||24)*sc,hh=(b.hh||18)*sc;
           if(px-hw<x1&&px+hw>x0&&py-hh<y1&&py+hh>y0)
              hit.push({i:i,x:+px.toFixed(1),y:+py.toFixed(1),fill:!!b._fill,kind:b.kind||null}); } }
  return {n:hit.length,hit:hit.slice(0,6)};}"""

# ---- 当前全部填充块的**下标**（用来给"这一批新画的"取差集；纯读）----
FILLIDX_JS = """()=>{const bs=window.bodies||[],out=[];
  for(let i=0;i<bs.length;i++){const b=bs[i];if(b&&!b.dead&&b._fill)out.push(i);}
  return out;}"""

# ---- 给定下标集合的**竖向包络 + 冻结计数**（碰撞外延；纯读）----
SPAN_JS = """(idx)=>{
  const bs=window.bodies||[];let bot=-1e9,top=1e9,n=0,nfrz=0,nstat=0;
  for(const i of idx){const b=bs[i];if(!b||b.dead)continue;
    const bb=b.mb&&b.mb.bounds;
    if(bb){n++;if(bb.max.y>bot)bot=bb.max.y;if(bb.min.y<top)top=bb.min.y;}
    if(b._frz){nfrz++;if(b.mb&&b.mb.isStatic)nstat++;}}
  return {n:n,bot:bot,top:top,nfrz:nfrz,nstat:nstat};}"""

# ---- 逐帧采样器（**纯读**；rAF 自循环，排在产品 frame 之后 ⇒ 读到的是末态）----
SAMPLER = """(arg)=>{
  if(window.__FF)return 'already';
  const A=arg.a,G=arg.born;
  window.__FF=[]; window.__FFB=arg.b||[];
  const loop=()=>{
    try{
      const bs=window.bodies||[];
      const B=window.__FFB||[];
      const t=performance.now();
      let nFrz=0,nStatic=0;
      for(let i=0;i<bs.length;i++){const b=bs[i];
        if(b&&!b.dead&&b._frz){nFrz++;if(b.mb&&b.mb.isStatic)nStatic++;}}
      let aDrift=0,aDth=0,aCy=0,aN=0,ay0=1e9,ay1=-1e9;
      for(const i of A){const b=bs[i];if(!b||b.dead)continue;
        const p=G[i];if(!p)continue;
        const d=Math.hypot(b.x-p[0],b.y-p[1]);
        if(d>aDrift)aDrift=d;
        let dt=Math.abs((b.th||0)-p[2]);dt=Math.abs(((dt+Math.PI)%(2*Math.PI))-Math.PI);
        if(dt>aDth)aDth=dt;
        aCy+=b.y;aN++;
        const bb=b.mb&&b.mb.bounds;
        if(bb){if(bb.min.y<ay0)ay0=bb.min.y;if(bb.max.y>ay1)ay1=bb.max.y;}}
      if(aN)aCy/=aN;
      let bCy=0,bN=0,by0=1e9,by1=-1e9;
      for(const i of B){const b=bs[i];if(!b||b.dead)continue;
        bCy+=b.y;bN++;
        const bb=b.mb&&b.mb.bounds;
        if(bb){if(bb.min.y<by0)by0=bb.min.y;if(bb.max.y>by1)by1=bb.max.y;}}
      if(bN)bCy/=bN;
      /* ★净空口径：上片在**下方那片的上方** ⇒ gap = 下片顶边 − 上片底边。
       *   >0 = 还悬着、逐帧变小；≤0 = 已经压上了。★首版写成 `by0-ay1`（上片顶边 − 下片底边）
       *   恒为负 ⇒ 第 0 帧就判"已接触" ⇒ 自由落体段长度 0、B2/C3 假红。 */
      let gap=null;
      if(aN&&bN&&ay0<ay1&&by0<by1)gap=ay0-by1;
      window.__FF.push({t:Math.round(t),nFrz:nFrz,nStatic:nStatic,
        aDrift:+aDrift.toFixed(4),aDth:+aDth.toFixed(6),aCy:+aCy.toFixed(2),
        bCy:+bCy.toFixed(2),gap:(gap==null?null:+gap.toFixed(2)),nB:bs.length});
    }catch(e){window.__FF.push({err:String(e)});}
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
  return 'wrapped';
}"""


def cells_rect(x0, x1, y0, y1, s, gy):
    """尺子自己的「规范实现」（**独立重写**，不 import 产品任何东西）。

    与 `fillPacked` 的矩形分支逐项对齐：格位步长 = `s`、格数 `floor(w/s)`、**横向**居中、
    「整块装得下」用格心 ± s/2 的 3×3 九点判、且 `ty + s/2 > groundY` 的格位被跳过。

    ★★纵向口径**改过一次**（需求⑬-b）：产品从"居中反解"改成
      · 区域底够到地面（`y1 ≥ gy`）⇒ 纵向先**夹到地面线**（`ybot = min(y1, gy)`），
        行数按 `floor((ybot−y0)/s)` 算，再取**底排贴地**（`oy = ybot − ny·s`）；
      · 没够到地面 ⇒ **逐位保持原口径**（居中反解）。
    本函数必须与产品同步 —— 它是"产品新增块数 == 独立重算块数"那条自检的右端，
    不同步会当场报 INCONCLUSIVE（这正是这条自检存在的意义）。
    """
    w, h = x1 - x0, y1 - y0
    nx = int(w // s)
    ybot = min(y1, gy)
    ny = int((ybot - y0) // s)
    if nx < 1 or ny < 1:
        return []
    ox = x0 + (w - nx * s) / 2.0
    oy = (ybot - ny * s) if y1 >= gy else (y0 + (h - ny * s) / 2.0)
    out = []
    for iy in range(ny):
        ty = oy + (iy + 0.5) * s
        if ty + s / 2.0 > gy + 1e-6:
            continue
        for ix in range(nx):
            tx = ox + (ix + 0.5) * s
            ok = True
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    px, py = tx + dx * s / 2.0, ty + dy * s / 2.0
                    if not (x0 <= px <= x1 and y0 <= py <= y1):
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                out.append((tx, ty))
    return out


def min_edge_margin(x0, x1, y0, y1, s, cells):
    """所有采样点到区域边界的**最小距离** —— 夹具是不是站在刀刃上看这个数。"""
    best = 1e9
    for (cx, cy) in cells:
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                px, py = cx + dx * s / 2.0, cy + dy * s / 2.0
                best = min(best, px - x0, x1 - px, py - y0, y1 - py)
    return best


def rect_for(cx_left, ref_gy, s, nx, ny, margin, clip=0.0):
    """按本文件头「夹具静定②」反解区域 bbox（**世界系**）。

    · 横向：格数 `nx` 固定，两侧各留 `margin`；纵向：总高 = `ny*s + 2*margin`；
    · 区域底 = `ref_gy + clip`。★`clip > 0` ⇒ **区域越过参考地面线** —— 这正是真实用户
      的几何（他的圈选画到了地面甚至更低）。产品的正确响应是：纵向夹到地面线，并让
      **底排贴地**（需求⑬-b）⇒ 底边离地 ≈ `FILL_GAP/2`（A0 判据量这个数）。
      ★历史：首版夹具把它"反解"成距地 1px（**幸运的一侧**），于是旧口径（接地余量只给
      2px）在探针里全绿、在用户手里整片掉下来（用户 10-09 录屏实测
      `rec_2026-10-09-11-32-52.json`：7 行、最低行底边 567.75、`groundY = 601` ⇒ 距地 33.25px）。
      `clip=0` 的那条（`ref_gy = gy − lift`）用来造**真悬空**的一片 ⇒ 走"居中反解"那一支，
      用来验「不接地就不该冻结」。
    """
    w = nx * s + 2 * margin
    h = ny * s + 2 * margin
    x0 = cx_left
    x1 = x0 + w
    y1 = ref_gy + clip                  # 区域底
    y0 = y1 - h
    return x0, x1, y0, y1


def main():
    lines = []
    FAIL = []

    def out(s):
        print(s)
        lines.append(s)

    def finish(code=0):
        pathlib.Path("_gm_q_fillfrz_%s.txt" % A.tag).write_text("\n".join(lines), encoding="utf-8")
        sys.exit(code)

    def check(tag, ok, msg):
        out("[%s]   %s %s : %s" % (A.tag, "OK  " if ok else "FAIL", tag, msg))
        if not ok:
            FAIL.append(tag)

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": A.vw, "height": A.vh}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';}catch(e){}")
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(A.settle)
        if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
            pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
            pg.wait_for_timeout(420)

        def wait_mode(mode, ms=15000):
            t = 0
            while t < ms:
                s = pg.evaluate(CAM_JS) or {}
                if s.get("m") == mode:
                    return s
                pg.wait_for_timeout(150)
                t += 150
            return None

        if not wait_mode("play", 20000):
            out("[%s] INCONCLUSIVE：开场视角没回到 play" % A.tag)
            out("[%s] VERDICT: FILLFRZ_INCONCLUSIVE" % A.tag)
            br.close()
            finish(3)

        gy = pg.evaluate("()=>window.groundY")
        bb = pg.evaluate(BTN_JS, '#trow [data-tool="build"]')
        if not bb:
            out("[%s] INCONCLUSIVE：找不到建造模式按钮" % A.tag)
            out("[%s] VERDICT: FILLFRZ_INCONCLUSIVE" % A.tag)
            br.close()
            finish(3)
        pg.mouse.click(bb["x"], bb["y"])
        cam = wait_mode("towerhold", 9000)
        if not cam:
            out("[%s] INCONCLUSIVE：没停在建筑视角" % A.tag)
            out("[%s] VERDICT: FILLFRZ_INCONCLUSIVE" % A.tag)
            br.close()
            finish(3)
        camx = cam.get("x") or 0.0

        def brush():
            m = pg.evaluate("()=>(window.TOOL&&window.TOOL.mode)||null")
            if m == "brush":
                return True
            b = pg.evaluate(BTN_JS, '#bsub [data-build="brush"]')
            if not b:
                return False
            pg.mouse.click(b["x"], b["y"])
            pg.wait_for_timeout(260)
            return pg.evaluate("()=>(window.TOOL&&window.TOOL.mode)||null") == "brush"

        if not brush():
            out("[%s] INCONCLUSIVE：点不亮画笔" % A.tag)
            out("[%s] VERDICT: FILLFRZ_INCONCLUSIVE" % A.tag)
            br.close()
            finish(3)

        s = float(A.size)
        # ★区域是**屏幕**系给的；世界系 = 屏幕 + CAM.x（相机只做横向平移）。
        wx0, wx1, wy0, wy1 = rect_for(A.x0 + camx, gy, s, A.nx, A.ny, A.margin, A.clip)
        sx0, sx1 = wx0 - camx, wx1 - camx
        cellA = cells_rect(wx0, wx1, wy0, wy1, s, gy)
        mgn = min_edge_margin(wx0, wx1, wy0, wy1, s, cellA) if cellA else -1
        out("[%s] 环境：groundY=%.1f ｜ CAM.x=%.2f ｜ 块边长=%.1f ｜ 格 %d×%d ｜ 有冻结功能=%s"
            % (A.tag, gy, camx, s, A.nx, A.ny, HAS_FRZ))
        out("[%s] 下片区域(世界) x[%.1f,%.1f] y[%.1f,%.1f] ｜ 屏幕 x[%.1f,%.1f] ｜ "
            "独立重算 %d 块 ｜ 最小边界余量 %.2fpx"
            % (A.tag, wx0, wx1, wy0, wy1, sx0, sx1, len(cellA), mgn))
        if not cellA or mgn < 1.2:
            out("[%s] INCONCLUSIVE：夹具站在刀刃上（余量 %.2fpx）" % (A.tag, mgn))
            out("[%s] VERDICT: FILLFRZ_INCONCLUSIVE" % A.tag)
            br.close()
            finish(3)
        cl = pg.evaluate(CLEAR_JS, {"x0": wx0, "x1": wx1, "y0": wy0, "y1": wy1})
        if cl["n"]:
            out("[%s] INCONCLUSIVE：区域里已有 %d 个体（夹具越界）%s"
                % (A.tag, cl["n"], json.dumps(cl["hit"], ensure_ascii=False)))
            out("[%s] VERDICT: FILLFRZ_INCONCLUSIVE" % A.tag)
            br.close()
            finish(3)

        # ---------- ① 下片（接地）⇒ 期望整批冻结 ----------
        b0 = pg.evaluate(FILLINFO_JS)
        if b0 is None:
            out("[%s] INCONCLUSIVE：没有 fillInfo()（这不是画笔填充那一代产品）" % A.tag)
            out("[%s] VERDICT: FILLFRZ_INCONCLUSIVE" % A.tag)
            br.close()
            finish(3)
        n0 = b0["fillN"]
        st = pg.evaluate(STROKE_JS, {"x0": sx0, "y0": wy0, "x1": sx1, "y1": wy1})
        i1 = st["info"]
        made1 = i1["fillN"] - n0
        out("[%s] ① 下片画完：fillN %d → %d（新增 %d；独立重算 %d）｜ penN=%d"
            % (A.tag, n0, i1["fillN"], made1, len(cellA), i1["penN"]))
        if made1 != len(cellA):
            out("[%s] INCONCLUSIVE：产品新增 %d ≠ 独立重算 %d ⇒ 夹具与产品口径分叉"
                % (A.tag, made1, len(cellA)))
            out("[%s] VERDICT: FILLFRZ_INCONCLUSIVE" % A.tag)
            br.close()
            finish(3)

        f1 = pg.evaluate(FRZ_JS)
        idxA = pg.evaluate(IDX_JS, "frz")
        bornA = pg.evaluate(BORN_JS, idxA)
        out("[%s] ① 冻结态：冻结块 %d ／ 其中 isStatic %d ｜ 存活组 %d %s"
            % (A.tag, f1["nFrz"], f1["nStatic"], f1["nGroups"],
               json.dumps(f1["groups"], ensure_ascii=False)))
        check("A1", f1["nFrz"] == made1 and made1 > 0,
              "接地那一批**全部**冻结（冻结 %d == 新增 %d；期望 %d）"
              % (f1["nFrz"], made1, len(cellA)))
        check("A2", f1["nStatic"] == f1["nFrz"] and f1["nFrz"] > 0,
              "冻结是「真不动」（isStatic %d/%d）" % (f1["nStatic"], f1["nFrz"]))
        # ★★A0（需求⑬-b 的**正面判据**，2026-10-09 立）：圈选够到地面 ⇒ 填充**必须真的落到地面**。
        #   ★旧口径的病灶：纵向**居中反解** ⇒ 最下排底边可以停在离地最多 `s/2 + FILL_GAP/2`
        #     处（s=48 ⇒ 27px；本夹具实测 33px，与用户录屏的 33.25 逐位吻合）。上一批用一个
        #     "一个块高 + 2px"的接地余量去兜这个缝 —— 代价是连**真悬空**的整片也被判接地
        #     （用户截图实锤：整片悬空却被冻结）。
        #   ⇒ 修法在源头（`fillPacked` 底排贴地），判据随之收回成"底边真贴地"。
        #   ★这条**不是夹具前提**（不是 INCONCLUSIVE）：它就是「填充得从地面开始填充」本身。
        gap_seen = gy - (f1.get("maxBot") if f1.get("maxBot") is not None else gy)
        out("[%s] ★A0 读数：下片最下排**碰撞盒底边**离地净空 = %.2f px（块高 %.0f ｜ 判据 ≤ %.1f）"
            % (A.tag, gap_seen, A.size, A.gap_ground_max))
        check("A0", (-2.0 <= gap_seen <= A.gap_ground_max),
              "★圈选够到地面 ⇒ 填充**真的落到地面**（底边离地 %.2f px ∈ [−2, %.1f]；"
              "旧口径这里是 33px 的悬空）" % (gap_seen, A.gap_ground_max))
        if f1["nFrz"] == 0:
            # 早退：一块都没冻结 ⇒ 这一代产品没有需求⑬ 的功能（= 改前那一代）。
            out("[%s] ⇒ 一个填充块都没被冻结：这一代产品没有需求⑬的「接地填充组冻结」。"
                "下面 C 臂没有可量的对象 ⇒ 直接判红（不是 INCONCLUSIVE：产品语义缺失）。" % A.tag)
            out("[%s] errors = %s" % (A.tag, ("无" if not errs else errs[:2])))
            out("[%s] VERDICT: FILLFRZ_BAD" % A.tag)
            br.close()
            finish(1)

        if pg.evaluate(SAMPLER, {"a": idxA, "b": [], "born": bornA}) != "wrapped":
            out("[%s] INCONCLUSIVE：采样器没装上" % A.tag)
            out("[%s] VERDICT: FILLFRZ_INCONCLUSIVE" % A.tag)
            br.close()
            finish(3)

        # ---------- ①→② 之间：静置窗口（量零漂移） ----------
        pg.wait_for_timeout(A.hold)
        sm = pg.evaluate("()=>window.__FF||[]")
        d1 = max([r["aDrift"] for r in sm if r.get("err") is None] or [None])
        t1 = max([r["aDth"] for r in sm if r.get("err") is None] or [None])
        out("[%s] ① 静置 %dms：帧数 %d ｜ 最大位移 %s px ｜ 最大转角 %s rad"
            % (A.tag, A.hold, len(sm),
               ("%.4f" % d1) if d1 is not None else "None",
               ("%.6f" % t1) if t1 is not None else "None"))
        check("A3", d1 is not None and d1 <= A.drift_max and (t1 or 0) <= A.dth_max,
              "★零漂移：冻结块姿态逐字不变（位移 %s ≤ %.2f px ｜ 转角 %s ≤ %.3f）"
              % (("%.4f" % d1) if d1 is not None else "None", A.drift_max,
                 ("%.6f" % t1) if t1 is not None else "None", A.dth_max))

        # ---------- ② 上片（不接地，正上方 lift）⇒ 期望不冻结、自己掉 ----------
        wx0b, wx1b, wy0b, wy1b = rect_for(A.x0 + camx, gy - A.lift, s, A.nx, A.ny, A.margin, 0.0)
        cellB = cells_rect(wx0b, wx1b, wy0b, wy1b, s, gy)
        clb = pg.evaluate(CLEAR_JS, {"x0": wx0b, "x1": wx1b, "y0": wy0b, "y1": wy1b})
        if clb["n"]:
            out("[%s] INCONCLUSIVE：上片区域里已有 %d 个体 %s"
                % (A.tag, clb["n"], json.dumps(clb["hit"], ensure_ascii=False)))
            out("[%s] VERDICT: FILLFRZ_INCONCLUSIVE" % A.tag)
            br.close()
            finish(3)
        if not cellB:
            out("[%s] INCONCLUSIVE：上片重算 0 块" % A.tag)
            out("[%s] VERDICT: FILLFRZ_INCONCLUSIVE" % A.tag)
            br.close()
            finish(3)
        nb = pg.evaluate(FILLINFO_JS)["fillN"]
        st2 = pg.evaluate(STROKE_JS, {"x0": wx0b - camx, "y0": wy0b,
                                      "x1": wx1b - camx, "y1": wy1b})
        i2 = st2["info"]
        made2 = i2["fillN"] - nb
        f2 = pg.evaluate(FRZ_JS)
        out("[%s] ② 上片画完：新增 %d（重算 %d）｜ 冻结块总数 %d（应仍是 %d ⇒ 上片一块都不冻）"
            % (A.tag, made2, len(cellB), f2["nFrz"], f1["nFrz"]))
        check("B1", made2 == len(cellB) and f2["nFrz"] == f1["nFrz"],
              "不接地的那一片**一块都没被冻**（冻结总数 %d 不变；上片新增 %d）"
              % (f2["nFrz"], made2))
        idxB = pg.evaluate(IDX_JS, "free")
        # 采样器已经在跑：把上片的索引补给它（改 `__FFB`，采样器只读它）
        pg.evaluate("(b)=>{window.__FFB=b;}", idxB)
        pg.evaluate("()=>{if(window.__FF)window.__FF.length=0;}")
        pg.wait_for_timeout(A.watch)

        # ---------- 分析 ----------
        sm2 = pg.evaluate("()=>window.__FF||[]")
        segs = [r for r in sm2 if r.get("err") is None and r.get("gap") is not None]
        if not segs:
            out("[%s] INCONCLUSIVE：没采到「两片同时存在」的帧（上片可能被清掉了）" % A.tag)
            out("[%s] VERDICT: FILLFRZ_INCONCLUSIVE" % A.tag)
            br.close()
            finish(3)
        # 上片自由落体段 = 首次采样的 bCy 到"首次接触"那一帧
        bcy0 = segs[0]["bCy"]
        ci = None
        for k, r in enumerate(segs):
            if r["gap"] is not None and r["gap"] <= A.contact_gap:
                ci = k
                break
        if ci is None:
            out("[%s] INCONCLUSIVE：观察窗内上片没落到下片上（末帧净空 %.1fpx）"
                % (A.tag, segs[-1]["gap"]))
            out("[%s] VERDICT: FILLFRZ_INCONCLUSIVE" % A.tag)
            br.close()
            finish(3)
        if ci == 0:
            out("[%s] INCONCLUSIVE：没采到「上片还在空中」的帧（首帧净空 %.1fpx）"
                " ⇒ 该臂没有自由落体段，量不到「接触前静止」" % (A.tag, segs[0]["gap"]))
            out("[%s] VERDICT: FILLFRZ_INCONCLUSIVE" % A.tag)
            br.close()
            finish(3)
        pre = segs[:ci]
        post = segs[ci:]
        fall = segs[ci]["bCy"] - bcy0       # ★y 轴向下为正 ⇒ 下落量 = 末 − 初
        pre_drift = max([r["aDrift"] for r in pre] or [-1])
        pre_static = min([r["nStatic"] for r in pre] or [-1])
        out("[%s] ② 自由落体段：上片落距 %.2fpx（%d 帧到接触；首帧净空 %.1fpx）｜ "
            "该段内下片最大位移 %.4fpx ｜ 最少静态块数 %d（应仍是 %d）"
            % (A.tag, fall, ci, segs[0]["gap"], pre_drift, pre_static, f1["nFrz"]))
        check("B2", fall >= A.fall_min,
              "★不接地的那片真的在掉（落距 %.2f ≥ %.1f px）—— 冻结不是「全场都不动」"
              % (fall, A.fall_min))
        check("C3", pre_drift <= A.drift_max and pre_static == f1["nFrz"],
              "★时间序：接触之前下片一直是「全冻结 + 零漂移」（%.4fpx ｜ %d/%d）"
              % (pre_drift, pre_static, f1["nFrz"]))

        # 接触之后：唤醒 + 真的被动到
        wake_k = None
        for k, r in enumerate(post):
            if r["nStatic"] == 0:
                wake_k = k
                break
        wake_ms = None if wake_k is None else (post[wake_k]["t"] - post[0]["t"])
        out("[%s] ③ 接触后：%s ｜ 后段最大位移 %.2fpx ｜ 冻结计数 %d→%d"
            % (A.tag, ("第 %d 帧解除冻结（接触后 %dms）" % (wake_k, wake_ms)) if wake_k is not None
               else "**没有解除冻结**",
               max([r["aDrift"] for r in post] or [-1]),
               post[0]["nStatic"], post[-1]["nStatic"]))
        check("C1", wake_k is not None and post[-1]["nStatic"] == 0,
              "被撞到后**整组**解除冻结（接触后 %s ms 内 isStatic 全为 0）" % wake_ms)
        post_drift = max([r["aDrift"] for r in post] or [-1])
        check("C2", post_drift >= A.wake_min,
              "★被撞后整组真的动了（最大位移 %.2f ≥ %.1f px；而 A3 要求接触前 ≤ %.2f）"
              % (post_drift, A.wake_min, A.drift_max))

        # ---------- ④ D 臂（需求⑬-b 的另一半）：**真悬空**片必须一块都不冻 ----------
        #   ★为什么必须有这一臂：旧「接地」余量 = "一个块高 + 2px"（s=48 ⇒ 50px）⇒
        #     **底边离地 30px** 的真悬空片也被判接地 ⇒ 整片冻在半空（用户截图实锤）。
        #     新余量（`FILL_GAP/2 + 2` ≈ 5px）必须放过它。
        #   ★它是 A0 的**反面**：A0 说"够到地面 ⇒ 落地并冻结"，D1 说"没够到地面 ⇒ 自由落体"。
        #     两条同时成立，才排除「把所有填充都冻上」与「什么都不冻」这两端退化。
        nFrzBefore = pg.evaluate(FRZ_JS)["nFrz"]
        wx0d, wx1d, wy0d, wy1d = rect_for(A.d_x + camx, gy - A.d_gap, s, A.d_nx, A.d_ny,
                                          A.margin, 0.0)
        cellD = cells_rect(wx0d, wx1d, wy0d, wy1d, s, gy)
        cld = pg.evaluate(CLEAR_JS, {"x0": wx0d, "x1": wx1d, "y0": wy0d, "y1": wy1d})
        out("[%s] ④ D 臂区域(世界) x[%.1f,%.1f] y[%.1f,%.1f] ｜ 独立重算 %d 块 ｜ 空地检查 %s"
            % (A.tag, wx0d, wx1d, wy0d, wy1d, len(cellD),
               "空" if not cld["n"] else ("已有 %d 个体" % cld["n"])))
        if cld["n"] or not cellD:
            out("[%s] D 臂 INCONCLUSIVE：%s" % (A.tag,
                ("区域里已有 %d 个体 %s"
                 % (cld["n"], json.dumps(cld["hit"], ensure_ascii=False)))
                if cld["n"] else "独立重算 0 块（夹具没造出来）"))
        else:
            idxBefore = pg.evaluate(FILLIDX_JS)
            nd = pg.evaluate(FILLINFO_JS)["fillN"]
            pg.evaluate(STROKE_JS, {"x0": wx0d - camx, "y0": wy0d,
                                    "x1": wx1d - camx, "y1": wy1d})
            idxAfter = pg.evaluate(FILLIDX_JS)
            didx = [i for i in idxAfter if i not in idxBefore]
            madeD = pg.evaluate(FILLINFO_JS)["fillN"] - nd
            sp0 = pg.evaluate(SPAN_JS, didx)
            f3 = pg.evaluate(FRZ_JS)
            gapD = gy - sp0["bot"] if sp0["n"] else None
            out("[%s] ④ D 臂画完：新增 %d（重算 %d）｜ 本批 %d 块 ｜ 底边离地 %s px"
                "（目标 %.0f）｜ 本批冻结 %d ｜ 全场冻结 %d（画前 %d）"
                % (A.tag, madeD, len(cellD), sp0["n"],
                   ("%.2f" % gapD) if gapD is not None else "None", A.d_gap,
                   sp0["nfrz"], f3["nFrz"], nFrzBefore))
            check("D1", madeD == len(cellD) and sp0["nfrz"] == 0 and f3["nFrz"] == nFrzBefore,
                  "★真悬空片（底边离地 %s px）**一块都没被冻**（本批冻结 %d；全场 %d→%d）"
                  "—— 旧余量「一个块高 + 2px」正好会把它冻住"
                  % (("%.2f" % gapD) if gapD is not None else "None",
                     sp0["nfrz"], nFrzBefore, f3["nFrz"]))
            pg.wait_for_timeout(A.d_wait)
            sp1 = pg.evaluate(SPAN_JS, didx)
            fallD = sp1["bot"] - sp0["bot"]
            out("[%s] ④ D 臂静置 %dms：底边 %+.2f → %+.2f（下落 %.2f px）｜ 全场冻结 %d"
                % (A.tag, A.d_wait, sp0["bot"], sp1["bot"], fallD,
                   pg.evaluate(FRZ_JS)["nFrz"]))
            check("D2", fallD >= A.d_fall_min,
                  "★那一片真的在掉（落距 %.2f ≥ %.1f px）—— 与 A3（冻结块位移 ≤ %.2f px）"
                  "是同一个量的两端" % (fallD, A.d_fall_min, A.drift_max))

        # 时间线（每 ~8 帧一条，留档）
        out("[%s] 时间线（每 8 帧）：t ｜ 冻结数 ｜ isStatic ｜ 下片位移 ｜ 上片质心y ｜ 竖向净空"
            % A.tag)
        for r in segs[::8][:26]:
            out("[%s]   t=%-7s nFrz=%-4s nStatic=%-4s aDrift=%-8s bCy=%-9s gap=%s"
                % (A.tag, r["t"], r["nFrz"], r["nStatic"], r["aDrift"], r["bCy"], r["gap"]))

        if A.shot:
            pg.screenshot(path=A.shot + ".png")
            out("[%s] 截图 → %s.png" % (A.tag, A.shot))
        if errs:
            out("[%s] ★页面异常 %d 条：%s" % (A.tag, len(errs), errs[:2]))
        out("[%s] errors = %s" % (A.tag, ("无" if not errs else "见上")))
        out("[%s] VERDICT: %s" % (A.tag, "FILLFRZ_OK" if not FAIL else "FILLFRZ_BAD"))
        br.close()
    finish(0 if not FAIL else 1)


main()
