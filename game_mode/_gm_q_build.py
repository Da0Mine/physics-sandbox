# -*- coding: utf-8 -*-
"""量 第十批 ④⑤⑥「建造模式」：三颗按钮合并、视角转过去、建筑物体从此只在建造模式里可拖。

用户原话（三句，同一件事的三个面）：
  ⑤「左上角前三个按钮合并一下，变成一个建造模式的子按钮」
  ⑥「建造模式点击后进入场景编辑模式，视角转到建筑物那里，开始进行建筑物的编辑，
     这时候用户就又能拖动那些建筑物的物体了」
  ④「现在普通模式下用户不再能拖动那些建筑物的物体了」

## 口径（判据挂**产品级语义**，不挂引擎实现位）

    B1 结构    ：第一行 `#trow` 里的按钮**恰好**是 build / settings / fullscreen 三颗，
                 画笔/预设物体/器件三颗**一颗都不剩**（用户要的是"合并"，不是"再多一个"）；
                 子行 `#bsub` 里的 `data-build` 恰好是 brush / shape / device 三颗。
                 ★两路交叉核验：这里数的是 **DOM 真值**，不看产品自报的任何东西。
                 ★初始 `#bsub` 必须**不显示**（建造模式默认关）。
    B2 进入    ：真实点击第一行的「建造模式」按钮 →
                 · `__game.buildMode()` 变 true
                 · `#bsub` 变成可见（`display !== 'none'`）
                 · 镜头最终停在建筑（`CAM.mode === 'towerhold'`，8s 内）
                 ★三条必须**同时**成立：只测其中一条会放过"按钮接错线但碰巧视角也动了"。
    B3 普通模式锁建筑：`play` 态下，对**塔顶那一块**做一次完整的按下→拖动→松手（合成的
                 PointerEvent，见下方"为什么不用真鼠标"）→
                 · `grab` 没有被设成那一块（`kind !== 'body'` 或 `obj !== 它`）
                 · 它的位置变化 ≤ 0.6px（"拖不动"的字面含义）
    B4 建造模式可拖：`towerhold` 态下，**真鼠标**拖同一块 → 位置变化 ≥ 20px。
                 ★这里刻意换回真鼠标：B3 已经把"合成事件这条路"测过了，B4 要证明的是
                   **真实交互路径**（真指针 → 真命中 → 真拖动）也通，不是只有探针能通。
                 ★与 B3 用同一个目标块、同一个手法，唯一的差别就是 `buildMode` 的取值 ——
                   这样"可拖 / 不可拖"的差别**只能**归因到建造模式这一件事上。
    B5 退出恢复 ：再点一次同一颗按钮 → `buildMode()` 变 false、`#bsub` 收起、
                 镜头回到弹弓（`CAM.mode === 'play'`）、**再拖一次又锁住**（同 B3 的判据）。
                 ★"退出"必须是**真的回到原状**，不是"看起来收起来了"。
    B6 悬停一致 ：R57 立过一条产品级不变式「**高亮得起来 = 抓得住**」。所以：
                 · `play` 态把指针放到塔块的墨线上 ⇒ `hoverW` **不是**它（不给假希望）
                 · `towerhold` 态同上 ⇒ `hoverW` **是**它
                 ★play 态塔在屏幕外（`CAM.x = −530`，塔在世界 x≈1670 ⇒ 屏幕 x≈2200），
                   所以这一步用合成的 `pointermove`（坐标可以超出视口），
                   这正是 B3 用合成事件的原因。
    B7 箭头不解锁建造 ：`play` 态点右箭头（`navInfo().r`）⇒ 镜头滑到建筑（`towerview` → `towerhold`，
                       ★**过渡档**：滑到塔心自动转停驻态，两代都是约 2.25s），
                       **但 `buildMode()` 必须仍为 false、`#bsub` 不显示**（★第十五批 ① 规格反转：
                       右箭头只切视角）。再点左箭头 ⇒ 镜头回弹弓、`buildMode()` 仍 false。
                 ★★**第十五批 ① 推翻了"两个入口一个真源"**：那条**本身就是 bug 的来源** ——
                   「切视角」与「能不能编辑」被焊在一起，于是"非建造模式下点右箭头也能拖方块"。
                   现在解耦：右箭头 = 只切视角（**不写** `TOOL.build`）；
                   「建造模式」按钮 = 唯一能打开 `TOOL.build` 的入口。
                   ⇒ 「看得见摸不着」这个担心**由「建造模式」按钮负责**（B2/B4 覆盖），
                     不再由右箭头负责。
                 ★为什么这条**不能**靠"右箭头之后拖不动"来判：那已经是 B3 的量（普通模式锁建筑）。

## 为什么 B3/B6 用合成的 PointerEvent 而不是真鼠标

    play 态机位是 `sl.x − W/2 = 170 − 700 = −530`，塔心在世界 x≈1670
    ⇒ 塔在屏幕 x≈**2200**，W=1400 时**完全在视口之外**。真鼠标点不到视口外的坐标。
    ★这不是绕过产品：合成事件走的是 `cv` 上**同一个** `pointerdown` 监听器
      （探针没有去调任何内部函数），产品代码一行都不跳。
    ★B4 在 `towerhold`（塔居中，屏幕 x≈700）又用真鼠标跑了一遍，两条路都覆盖。

## 三臂

  正臂   ：`--tag B10_build`                  → 期望 `VERDICT: BUILD_OK`
  校准臂 ：`--tag CAL --url <pre-b10c5 备份>` → 期望 `VERDICT: NO_BUILD`
           ★校准臂的意义：证明"读到三颗按钮、能进建造模式"不是探针自己编的 ——
             改前的备份里 `#trow` 有五颗按钮、根本没有 `#bsub`，而建筑是**随便拖**的。
  校准臂②：`--tag B15B7CAL --url <pre-batch15 备份>` → 期望 `VERDICT: BUILD_FAIL`
           ★第十五批 ① 专用：旧口径里 `navR` 会把 `buildMode()` 打开 ⇒ **只红 B7**、B1~B6 全绿。
             ⇒ 这条"红"证明 B7 真的在量「视角解不解锁建造」，而不是恒真。

用法：
  D:/python3.12.1/python.exe _gm_q_build.py --tag B10_build
  D:/python3.12.1/python.exe _gm_q_build.py --tag CAL --url <pre-b10c5 备份的 file:// URI>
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
ap.add_argument("--tag", default="B10_build")
ap.add_argument("--url", default=None, help="可指向备份做校准臂（必须报 NO_BUILD）")
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
ap.add_argument("--tol-still", type=float, default=0.6, help="B3/B5 『拖不动』的位置变化上限(px)")
ap.add_argument("--min-move", type=float, default=20.0, help="B4 『拖得动』的位置变化下限(px)")
A = ap.parse_args()
if A.url:
    URL = A.url

CAM_JS = """()=>{const g=window.__game;
  return (g&&g.CAM)?{m:g.CAM.mode,x:+g.CAM.x.toFixed(2)}:null;}"""

# ---- B1：结构（DOM 真值） --------------------------------------------------------------
STRUCT_JS = """()=>{
  const tr=document.getElementById('trow'), bs=document.getElementById('bsub');
  const names=(el,attr)=>el?[...el.querySelectorAll('['+attr+']')]
        .map(b=>b.getAttribute(attr)).sort():null;
  const g=window.__game;
  return {tools:names(tr,'data-tool'),
          subs:names(bs,'data-build'),
          hasBsub:!!bs,
          bsubShown: bs?(getComputedStyle(bs).display!=='none'):null,
          build:(g&&typeof g.buildMode==='function')?g.buildMode():null,
          allTrowBtns: tr?tr.querySelectorAll('.tbtn').length:null};}"""

# ---- 塔顶那一块 ------------------------------------------------------------------------
TOWER_JS = """()=>{
  const arr=(window.bodies||[]);
  const fs=arr.filter(b=>b&&b._fragile&&!b.dead);
  if(!fs.length)return null;
  let best=fs[0];
  for(const b of fs) if(b.y<best.y-0.5) best=b;      // y 最小 = 塔顶
  return {n:fs.length, i:arr.indexOf(best), len:arr.length,
          x:+best.x.toFixed(2), y:+best.y.toFixed(2),
          camX:+window.__game.CAM.x.toFixed(2)};}"""
# 按**下标**取回那一块（拖动期间不重建 bodies，长度也不该变 —— 每次读都核 len）
AT_JS = """(i)=>{const arr=(window.bodies||[]);
  const b=arr[i];
  if(!b)return {ok:false,len:arr.length};
  return {ok:true,len:arr.length,x:+b.x.toFixed(2),y:+b.y.toFixed(2),
          frag:!!b._fragile,dead:!!b.dead};}"""

# ---- 合成指针事件（走 cv 上真实的 pointerdown 监听器） -----------------------------------
DOWN_JS = """(p)=>{const d=document.getElementById('cv');
  d.dispatchEvent(new PointerEvent('pointerdown',{clientX:p.x,clientY:p.y,button:0,buttons:1,
    bubbles:true,cancelable:true,pointerId:1,pointerType:'mouse',isPrimary:true,view:window}));
  const g=window.grab||{};
  return {kind:g.kind||null,
          objIsTgt:(g.obj&&p.i!=null)?((window.bodies||[]).indexOf(g.obj)===p.i):null};}"""
MOVE_JS = """(p)=>{document.dispatchEvent(new PointerEvent('pointermove',{clientX:p.x,clientY:p.y,
    button:0,buttons:1,bubbles:true,cancelable:true,pointerId:1,pointerType:'mouse',
    isPrimary:true,view:window}));return null;}"""
UP_JS = """(p)=>{document.dispatchEvent(new PointerEvent('pointerup',{clientX:p.x||0,clientY:p.y||0,
    button:0,buttons:0,bubbles:true,cancelable:true,pointerId:1,pointerType:'mouse',
    isPrimary:true,view:window}));return null;}"""
HOVER_JS = """()=>{const w=window.hoverW;
  return w?{x:+w.x.toFixed(2),y:+w.y.toFixed(2),frag:!!w._fragile}:null;}"""


def R(v, n=2):
    return None if v is None else round(v, n)


def main():
    lines = []

    def out(s):
        print(s)
        lines.append(s)

    def finish(code=0):
        pathlib.Path("_gm_q_build_%s.txt" % A.tag).write_text("\n".join(lines), encoding="utf-8")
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

    def wait_canL(ms=3000):
        """等左箭头被 `navTick()` 点亮（`canL` 只在 `towerhold` 为真）。
        ★第十五批 ①：右箭头改走 `towerview`（**过渡档**，滑到塔心后自动转 `towerhold`）——
          两代都在 t≈2.25s 到位（`_tmp_b15_nav.py` 实测）⇒ 差别**只在 `buildMode()`**；
          尺子**不能**抢在滑行途中读（那时 `canL` 必然 false，会把"采样太早"误报成"回不去"）。"""
        t = 0
        while t < ms:
            nv = pg.evaluate("""()=>{const g=window.__game;
                return (g&&g.navInfo)?g.navInfo():null;}""") or {}
            if nv.get("canL") and nv.get("l"):
                return nv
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

        # ---------- B1 结构 ----------
        st = pg.evaluate(STRUCT_JS)
        out("[%s] B1 第一行 data-tool = %s ｜ 子行 data-build = %s"
            % (A.tag, json.dumps(st["tools"], ensure_ascii=False),
               json.dumps(st["subs"], ensure_ascii=False)))
        out("[%s] B1 第一行 .tbtn 个数 = %s ｜ #bsub 初始显示 = %s ｜ buildMode() = %s"
            % (A.tag, st["allTrowBtns"], st["bsubShown"], st["build"]))
        ok1 = (st["tools"] == ["build", "fullscreen", "settings"]
               and st["subs"] == ["brush", "device", "shape"]
               and st["bsubShown"] is False
               and st["build"] is False)
        out("[%s] B1 %s" % (A.tag, "OK" if ok1 else "FAIL"))
        if not ok1:
            out("[%s] VERDICT: NO_BUILD（结构不是『三颗合并成建造模式』的形态；改前备份即如此）" % A.tag)
            out("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
            finish(2)

        # ---------- 找塔顶那一块 ----------
        tw = pg.evaluate(TOWER_JS)
        if not tw:
            out("[%s] VERDICT: INCONCLUSIVE（场上没有 `_fragile` 方块 —— 塔没建起来）" % A.tag)
            finish(3)
        out("[%s] 靶子 = 塔顶块 #%d 世界位 (%s, %s) ｜ 场上可碎体 %d 块 ｜ CAM.x=%s"
            % (A.tag, tw["i"], tw["x"], tw["y"], tw["n"], tw["camX"]))
        TI = tw["i"]

        def at():
            return pg.evaluate(AT_JS, TI)

        # ---------- B3 普通模式：拖不动 ----------
        b3 = at()
        # 靶点：方块是 SQ(=64) 的矩形，`B.pts` 存**本地**角点 ⇒ 顶边中点的世界坐标 = (x, y−32)。
        # 屏幕坐标 = (世界x − CAM.x, 世界y)（相机只做水平平移，见 camTransform 的 setTransform）。
        camx = (pg.evaluate(CAM_JS) or {}).get("x") or 0.0
        sx, sy = b3["x"] - camx, b3["y"] - 32.0
        out("[%s] B3 靶点：世界 (%.1f, %.1f) → 屏幕 (%.1f, %.1f)（视口宽 %d ⇒ %s）"
            % (A.tag, b3["x"], b3["y"] - 32, sx, sy, A.vw,
               "在视野外，只能用合成事件" if sx > A.vw else "在视野内"))
        d = pg.evaluate(DOWN_JS, {"x": sx, "y": sy, "i": TI})
        out("[%s] B3 按下后 grab.kind = %s ｜ grab.obj === 这一块 = %s（都应为假/空）"
            % (A.tag, d["kind"], d["objIsTgt"]))
        for k in range(1, 11):
            pg.evaluate(MOVE_JS, {"x": sx + 130.0 * k / 10, "y": sy})
            pg.wait_for_timeout(16)
        pg.evaluate(UP_JS, {"x": sx + 130, "y": sy})
        frames(4)
        pg.wait_for_timeout(300)
        a3 = at()
        mv3 = max(abs(a3["x"] - b3["x"]), abs(a3["y"] - b3["y"])) if a3.get("ok") else 9e9
        ok3 = (d["kind"] != "body") and (not d["objIsTgt"]) and (mv3 <= A.tol_still)
        out("[%s] B3 拖完：位置 (%s, %s) → (%s, %s) ｜ 最大位移 %.2fpx（上限 %g）⇒ %s"
            % (A.tag, b3["x"], b3["y"], a3.get("x"), a3.get("y"), mv3, A.tol_still,
               "OK" if ok3 else "FAIL"))

        # ---------- B6a 普通模式：不给假高亮 ----------
        pg.evaluate(MOVE_JS, {"x": sx, "y": sy})
        frames(3)
        h3 = pg.evaluate(HOVER_JS)
        ok6a = not (h3 and abs(h3["x"] - b3["x"]) < 1.0 and abs(h3["y"] - b3["y"]) < 1.0)
        out("[%s] B6a play 态悬停在塔块上：hoverW = %s ⇒ %s"
            % (A.tag, json.dumps(h3, ensure_ascii=False), "OK（没有假高亮）" if ok6a else "FAIL"))

        # ---------- B2 进入建造模式 ----------
        bb = pg.evaluate("""()=>{const b=document.querySelector('#trow [data-tool="build"]');
            if(!b)return null;const r=b.getBoundingClientRect();
            return {x:r.left+r.width/2,y:r.top+r.height/2};}""")
        if not bb:
            out("[%s] VERDICT: NO_BUILD（找不到第一行的建造模式按钮）" % A.tag)
            finish(2)
        pg.mouse.click(bb["x"], bb["y"])
        got = wait_mode("towerhold", 9000)
        s2 = pg.evaluate(STRUCT_JS)
        ok2 = bool(got) and s2["build"] is True and s2["bsubShown"] is True
        out("[%s] B2 点「建造模式」@(%d,%d) ⇒ buildMode()=%s ｜ #bsub 显示=%s ｜ CAM.mode=%s ⇒ %s"
            % (A.tag, bb["x"], bb["y"], s2["build"], s2["bsubShown"],
               (got or {}).get("m"), "OK" if ok2 else "FAIL"))

        # ---------- B6b + B4 建造模式：该高亮、能拖 ----------
        b4 = at()
        camx4 = (pg.evaluate(CAM_JS) or {}).get("x") or 0.0
        s4x, s4y = b4["x"] - camx4, b4["y"] - 32.0
        pg.mouse.move(s4x, s4y)
        frames(3)
        h4 = pg.evaluate(HOVER_JS)
        ok6b = bool(h4) and abs(h4["x"] - b4["x"]) < 1.0 and abs(h4["y"] - b4["y"]) < 1.0
        out("[%s] B6b towerhold 态悬停同一块：hoverW = %s（靶子 (%s, %s)）⇒ %s"
            % (A.tag, json.dumps(h4, ensure_ascii=False), b4["x"], b4["y"],
               "OK" if ok6b else "FAIL"))

        g1 = pg.evaluate("""()=>{const g=window.grab||{};
            return {kind:g.kind||null,
                    objIsTgt:(g.obj&&window.bodies)?(window.bodies.indexOf(g.obj)===%d):null};}""" % TI)
        pg.mouse.move(s4x, s4y)
        pg.mouse.down()
        grabbed = pg.evaluate("""()=>{const g=window.grab||{};
            return {kind:g.kind||null,
                    objIsTgt:(g.obj&&window.bodies)?(window.bodies.indexOf(g.obj)===%d):null};}""" % TI)
        for k in range(1, 13):
            pg.mouse.move(s4x - 180.0 * k / 12, s4y)
            pg.wait_for_timeout(16)
        pg.mouse.up()
        frames(4)
        pg.wait_for_timeout(350)
        a4 = at()
        mv4 = abs(a4["x"] - b4["x"]) if a4.get("ok") else 9e9
        ok4 = (grabbed["kind"] == "body") and bool(grabbed["objIsTgt"]) and (mv4 >= A.min_move)
        out("[%s] B4 真鼠标拖同一块：按下 grab.kind=%s ｜ 抓到这块=%s ｜ 位移 %.1fpx（下限 %g）⇒ %s"
            % (A.tag, grabbed["kind"], grabbed["objIsTgt"], mv4, A.min_move, "OK" if ok4 else "FAIL"))
        pg.screenshot(path="_gm_q_build_%s_1_build_drag.png" % A.tag)
        out("[%s] B4 对照组（进入前）grab = %s"
            % (A.tag, json.dumps(g1, ensure_ascii=False)))

        # ---------- B5 退出：回到原状且重新锁上 ----------
        pg.mouse.click(bb["x"], bb["y"])
        back = wait_mode("play", 9000)
        s5 = pg.evaluate(STRUCT_JS)
        b5 = at()
        camx5 = (pg.evaluate(CAM_JS) or {}).get("x") or 0.0
        t5x, t5y = b5["x"] - camx5, b5["y"] - 32.0
        d5 = pg.evaluate(DOWN_JS, {"x": t5x, "y": t5y, "i": TI})
        for k in range(1, 11):
            pg.evaluate(MOVE_JS, {"x": t5x + 130.0 * k / 10, "y": t5y})
            pg.wait_for_timeout(16)
        pg.evaluate(UP_JS, {"x": t5x + 130, "y": t5y})
        frames(4)
        pg.wait_for_timeout(300)
        a5 = at()
        mv5 = max(abs(a5["x"] - b5["x"]), abs(a5["y"] - b5["y"])) if a5.get("ok") else 9e9
        ok5 = (bool(back) and s5["build"] is False and s5["bsubShown"] is False
               and d5["kind"] != "body" and mv5 <= A.tol_still)
        out("[%s] B5 再点一次：buildMode()=%s ｜ #bsub 显示=%s ｜ CAM.mode=%s ｜ "
            "再拖位移 %.2fpx（上限 %g）⇒ %s"
            % (A.tag, s5["build"], s5["bsubShown"], (back or {}).get("m"), mv5, A.tol_still,
               "OK" if ok5 else "FAIL"))
        pg.screenshot(path="_gm_q_build_%s_2_after_exit.png" % A.tag)

        # ---------- B7 箭头**只切视角**、不解锁建造（★第十五批 ① 规格反转） ----------
        #  旧口径（第十批 ⑤⑥）：`navR` = `setBuildMode(true)` ⇒ 视角与"能不能编辑"共用同一个状态；
        #  用户报「非建造模式下点右箭头切视角，居然也能拖那些方块」。
        #  新口径：`navR` 只写 `CAM.mode='towerview'`，**不碰** `TOOL.build`；左箭头仍 `setBuildMode(false)`。
        #  ★校准臂 = `_backups/index_20261008_pre-batch15_95b4ed35.html`（旧口径 ⇒ 本条必须红）。
        nv = pg.evaluate("""()=>{const g=window.__game;
            return (g&&g.navInfo)?g.navInfo():null;}""")
        ok7 = False
        if nv and nv.get("r"):
            pg.mouse.click(nv["r"]["x"], nv["r"]["y"])
            g7 = wait_mode("towerhold", 9000)
            sR = pg.evaluate(STRUCT_JS)
            rOK = bool(g7) and sR["build"] is False and sR["bsubShown"] is False
            out("[%s] B7 右箭头 @(%d,%d) ⇒ CAM.mode=%s（两代都应 towerhold）｜ "
                "buildMode()=%s ｜ #bsub 显示=%s（后两项都应 False）"
                % (A.tag, nv["r"]["x"], nv["r"]["y"], (g7 or {}).get("m"),
                   sR["build"], sR["bsubShown"]))
            nv2 = wait_canL(3000)
            if nv2:
                pg.mouse.click(nv2["l"]["x"], nv2["l"]["y"])
                g8 = wait_mode("play", 9000)
                sL = pg.evaluate(STRUCT_JS)
                lOK = bool(g8) and sL["build"] is False and sL["bsubShown"] is False
                out("[%s] B7 左箭头 @(%d,%d) ⇒ CAM.mode=%s（应 play）｜ buildMode()=%s（应 False）"
                    % (A.tag, nv2["l"]["x"], nv2["l"]["y"], (g8 or {}).get("m"), sL["build"]))
                ok7 = rOK and lOK
            else:
                # ★到了 `towerhold` 而左箭头不亮 = **回不去**（单程票）—— 这是产品级断言，不是 SKIP。
                out("[%s] B7 左箭头没点亮（`towerhold` 下 `canL` 必须为真 —— 否则用户切过去回不来）"
                    % A.tag)
                ok7 = False
        else:
            out("[%s] B7 SKIP：play 态右箭头不可用" % A.tag)
            ok7 = False

        # ---------- 汇总 ----------
        out("[%s] ─────────────" % A.tag)
        for nm, v in [("B1 结构", ok1), ("B2 进入", ok2), ("B3 普通模式锁建筑", ok3),
                      ("B4 建造模式可拖", ok4), ("B5 退出恢复", ok5),
                      ("B6 悬停一致(a/b)", ok6a and ok6b), ("B7 箭头不解锁建造", ok7)]:
            out("[%s]   %-18s %s" % (A.tag, nm, {True: "OK", False: "FAIL", None: "SKIP"}.get(v, "?")))
        allok = all([ok1, ok2, ok3, ok4, ok5, ok6a, ok6b, ok7])
        if errs:
            out("[%s] errors = %s" % (A.tag, errs[:2]))
        out("[%s] VERDICT: %s" % (A.tag, "BUILD_OK" if allok else "BUILD_FAIL"))
        finish(0 if allok else 1)


main()
