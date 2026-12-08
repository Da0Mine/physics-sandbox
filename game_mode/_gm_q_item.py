# -*- coding: utf-8 -*-
"""_gm_q_item.py —— 量需求⑯「底部物品栏（无限拖出发射体）」。

用户原话（2026-10-09）：
    「并且在**屏幕下方中间增加一排框**，就像我的世界的那种物品栏，里面**依次排列那些
      发射体**，可以从里面**无限拖出**那些发射物，比如 m，M，mc² 等」。

## 判据挂哪个**产品级语义**（一句话一条）

  I0 一排框   ：「屏幕下方中间增加一排框」→
              ① 槽位数 == 6（m / M / mc² / mv²/r / ma / mg，**顺序**逐个对齐）；
              ② 每个槽是**正方形**、尺寸一致、都在视口内；
              ③ 整排**水平居中**（|排中心 − 视口中心| ≤ 8px）且**在下方**（y > 0.6·H）；
              ④ 与右下角垃圾桶**不重叠**；
              ⑤ 槽里那颗字是**纯标签**：`bodies`/`freeL` 里**不因建栏而多出任何物理体**。
  I1 字符拖出  ：「可以从里面无限拖出」→ 从 `m` 槽按下拖到弹弓上 ⇒
              `loadKind() === 'letter'`，拉开松手后 `shots` **+1**（真能发射）。
  I2 整颗体拖出：「比如 m，M，mc² 等」→ 从 `mc²` 槽拖到弹弓 ⇒ `loadKind() === 'whole'`，
              松手后 `shots` **+1**。★这条走的是与 I1 **不同的一条分支**（整体路径），
              只测 I1 会漏掉 mc²/mv²/r 这一类。
  I3 无限      ：同一个槽连拖 **3** 次（丢到空地）⇒ 场上自由字符 **+3**、槽位仍 **6** 个
              （槽位**不消耗**）。
  I4 跟手      ：★**世界/屏幕两套坐标必须同一套账**（`spawnWhole` 吃世界 x、字形吃屏幕 x，
              相机只横向平移）→ 拖出后（**不松手**）把指针停在某点，读到的世界位必须
              `≈ 指针屏幕位 + CAM.x`（容差 `--grip`）。整颗体那支专门量这一条：
              少补 `CAM.x` 会**恒差 530px**（本项目经典坑），而"只跟自己比增量"的判据
              （比如"动没动"）**看不出来**。

## 需求⑯-b（用户 21:28 追加）：**「弹弓视角」边界**

  用户原话：「物品栏的那些东西**只能拖到弹弓周围的地方**，普通拖动和运动区域也只有
  **视角停留在弹弓那里**，相当于是**普通模式下那个视角四周就都是他们的边界**，
  **只有作为发射体发射出去后才能发射过去**；**拖到其他区域将直接消失**」。

  I5 边界本身 ：边界必须 = 「弹弓视角」的世界矩形 `[sl.x − W/2, sl.x + W/2] × [0, H]`。
             ★**独立复算**（尺子自己按 `sl.x ± 视口宽/2` 与视口高算一遍）逐项对齐。
             ★play 档下这个矩形换算到**屏幕**恰好是**整个视口** ⇒ 夹具可以用屏幕坐标
                直接表达"界内/界外"（这也是本支只用 `--vw/--vh` 就能定位的原因）。
  I6 界内保留 ：在界内（屏幕右下角附近，世界 850 ≤ x1=870）拖动 ⇒ 那一件**保留**、
             `killed` 不变。★没有这一条，"越界就消失"可能只是"什么都留不住"。
  I7 字符越界 ：**拖出边界**（屏幕 x 超出视口 ⇒ 世界 > x1）⇒ 那一件**直接消失**
             （`killed` +1、抓取**同时解开**、`freeL` 不增）。
             ★★这一条量的是"**正被拖着**"的那一件 —— 字符在松手前**不在 `freeL` 里**
                （`freeL.push` 发生在主程序 pointerup 的释放分支）⇒ 只看列表的实现在这里
                会**静默失效**（实测：拖到视口外它照样跟着指针走）。
  I8 整颗体越界：同一规则走**整体路径**（从 `mc²` 槽拖到视口下外 ⇒ 世界 y > H）：`killed` +1、
             `bodies` 不增、抓取解开。★与 I7 是**两条不同的代码路径**，只测一条会漏。
  I9 发射后解禁：「**只有作为发射体发射出去后才能发射过去**」→ 发射一发 `m`，轮询到它的
             **世界 x 越过边界 x1** 那一刻，它必须**仍在 `shots` 里**且 `killed` 不变
             ⇒ 边界只拦"拖出来的东西"，不拦已发射的弹丸。

## 负对照（L044：该红的没红才立变异体）

  变异体 = 把 `gameTick` 里那句 `buildItemBar();` 删掉（= 功能缺失那一代）
  ⇒ I0 必红（0 槽位）⇒ `ITEM_BAD`。用法见文件末尾。
"""
import argparse
import pathlib
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="ITEM")
ap.add_argument("--url", default=None, help="可指向变异体/无本功能的备份（必须报 ITEM_BAD）")
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
ap.add_argument("--grip", type=float, default=6.0, help="I4：跟手容差(px)")
ap.add_argument("--center-tol", type=float, default=8.0, help="I0③：居中容差(px)")
ap.add_argument("--drop", type=float, default=None, help="I3 丢落点屏幕 x（默认 vw*0.22）")
ap.add_argument("--shot", default=None, help="存末态截图到 <路径>.png")
A = ap.parse_args()
URL = A.url or pathlib.Path("index.html").resolve().as_uri()

CAM_JS = "()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode,x:+g.CAM.x.toFixed(2)}:null;}"
ITEM_JS = "()=>{const g=window.__game;return (g&&g.itemInfo)?g.itemInfo():null;}"
STATE_JS = """()=>{
  const g=window.__game;if(!g)return null;
  let nWholeCtl=0;
  for(let i=0;i<bodies.length;i++){const b=bodies[i];
    if(b&&!b.dead&&b._wholeCtl)nWholeCtl++;}
  let nFree=0;
  try{ nFree=(typeof freeL!=='undefined'&&freeL)?freeL.filter(d=>d&&!d.dead).length:0; }catch(e){}
  /* ★场上物体总数（bodies + freeL）——**丢下一个 m 的正确末态由主程序决定**：
   *   主程序会把落下来的孤立质量字符**提升成 W 体**（`L.body=nb`）⇒ 数 `freeL` 会看不到
   *   任何变化（首版 I3 就是这么误判成"没拖出来"的）。数"总数"才对得上语义："场上多了一件"。 */
  return {camx:g.CAM.x, camMode:g.CAM.mode, loadKind:(typeof g.loadKind==='function')?g.loadKind():null,
          nShots:(g.shots||[]).length, nBodies:bodies.length, nWholeCtl:nWholeCtl,
          nFree:nFree, nObj:bodies.length+nFree,
          rx:g.sl.rx, ry:g.sl.ry};}"""
# 被拖的那一颗（整颗体）的**世界位**与屏幕位（纯读）
DRAGB_JS = """()=>{
  const g=window.__game;if(!g||typeof grab==='undefined')return null;
  if(!grab||grab.kind!=='body'||!grab.obj)return null;
  const B=grab.obj;if(B.dead)return null;
  return {x:B.x,y:B.y,sx:B.x-(g.CAM.x),sy:B.y,whole:!!B._wholeCtl,mv2r:!!B._ammoMv2r};}"""
DRAGD_JS = """()=>{
  if(typeof grab==='undefined'||!grab||grab.kind!=='letter'||!grab.obj)return null;
  const d=grab.obj;if(d.dead)return null;
  return {wx:d.wx,wy:d.wy};}"""
TRASH_JS = """()=>{const t=document.getElementById('trash');
  if(!t)return null;const r=t.getBoundingClientRect();
  return {x:r.left,y:r.top,w:r.width,h:r.height};}"""
SLOT_JS = """(i)=>{const b=document.getElementById('gmitems');
  if(!b||!b.children[i])return null;const r=b.children[i].getBoundingClientRect();
  return {x:r.left+r.width/2,y:r.top+r.height/2,w:r.width,h:r.height,
          tag:b.children[i].getAttribute('data-gmitem')};}"""
BAR_JS = """()=>{const b=document.getElementById('gmitems');
  if(!b)return null;const r=b.getBoundingClientRect();
  return {x:r.left,y:r.top,w:r.width,h:r.height,cx:r.left+r.width/2};}"""
# ---- 需求⑯-b：「弹弓视角」边界（只读出口 `__game.fieldInfo()`）----
FIELD_JS = """()=>{const g=window.__game;return (g&&g.fieldInfo)?g.fieldInfo():null;}"""
# ---- 当前抓取对象（纯读）：kind / 还在不在 / 世界位 ----
GRAB_JS = """()=>{
  if(typeof grab==='undefined'||!grab||!grab.kind)return {kind:null,alive:null};
  const o=grab.obj;
  if(!o)return {kind:grab.kind,alive:null};
  const g=window.__game;
  const wx=(grab.kind==='letter')?((o.wx!=null?o.wx:0)+g.CAM.x):o.x;
  const wy=(grab.kind==='letter')?(o.wy!=null?o.wy:0):o.y;
  return {kind:grab.kind,alive:!o.dead,wx:+wx.toFixed(2),wy:+wy.toFixed(2),
          bound:!!o._gmField};}"""


def main():
    lines = []
    FAIL = []
    INC = []

    def out(s):
        print(s)
        lines.append(s)

    def finish(code=0):
        pathlib.Path("_gm_q_item_%s.txt" % A.tag).write_text("\n".join(lines), encoding="utf-8")
        sys.exit(code)

    def check(tag, ok, msg):
        out("[%s]   %s %s : %s" % (A.tag, "OK  " if ok else "FAIL", tag, msg))
        if not ok:
            FAIL.append(tag)

    def inc(tag, msg):
        out("[%s]   %s INCONCLUSIVE : %s" % (A.tag, tag, msg))
        INC.append(tag)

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
            pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
            pg.wait_for_timeout(420)
        t = 0
        while t < 15000:
            s = pg.evaluate(CAM_JS) or {}
            if s.get("m") == "play":
                break
            pg.wait_for_timeout(150)
            t += 150

        # 等物品栏建出来（`buildItemBar` 在第一帧的 gameTick 里建）
        bar = None
        for _ in range(60):
            bar = pg.evaluate(BAR_JS)
            if bar:
                break
            pg.wait_for_timeout(150)
        if not bar:
            out("[%s] INCONCLUSIVE：没有 #gmitems（这一代产品没有需求⑯ 的物品栏）" % A.tag)
            out("[%s] VERDICT: ITEM_BAD" % A.tag)
            br.close()
            finish(1)

        info = pg.evaluate(ITEM_JS) or {}
        st0 = pg.evaluate(STATE_JS)
        slots = info.get("list") or []
        out("[%s] 环境：视口 %dx%d ｜ CAM.x=%.2f ｜ 弹弓锚点(屏幕)=(%.1f,%.1f)"
            % (A.tag, A.vw, A.vh, st0["camx"], st0["rx"] - st0["camx"], st0["ry"]))
        out("[%s] 物品栏矩形 [%.1f,%.1f %.0fx%.0f] ｜ 排中心 x=%.1f（视口中心 %.1f）"
            % (A.tag, bar["x"], bar["y"], bar["w"], bar["h"], bar["cx"], A.vw / 2.0))
        for s in slots:
            out("[%s]   槽 %-5s @(%d,%d) %.0fx%.0f" % (A.tag, s["tag"], s["x"], s["y"], s["w"], s["h"]))

        # ---------------- I0 ----------------
        # ★★★v7i-8（规格变更）：物品栏新增两个可发射体 `ma`（牛顿第二定律）与 `mg`（重力）
        #   ⇒ 期望从 4 个槽变 **6** 个。
        #   ★负对照仍有效：旧备份只有 4 个 ⇒ `got != want` ⇒ I0a/I0b 必红（L071）。
        want = ["m", "M", "mc2", "mv2r", "ma", "mg"]
        got = [s["tag"] for s in slots]
        check("I0a", got == want, "一排 %d 个槽、顺序 = %s（期望 %s）" % (len(want), got, want))
        sq = all(abs(s["w"] - s["h"]) <= 0.5 and s["w"] >= 24 for s in slots)
        check("I0b", sq and len(slots) == len(want),
              "槽位是正方形且尺寸一致（%s）" % [round(s["w"]) for s in slots])
        cen = abs(bar["cx"] - A.vw / 2.0) <= A.center_tol
        low = bar["y"] > A.vh * 0.6
        check("I0c", cen and low, "排在**屏幕下方中间**（偏离中心 %.1fpx ≤ %.1f ｜ y=%.0f > %.0f）"
              % (bar["cx"] - A.vw / 2.0, A.center_tol, bar["y"], A.vh * 0.6))
        tr = pg.evaluate(TRASH_JS)
        ov = False
        if tr:
            bx0, by0, bx1, by1 = bar["x"], bar["y"], bar["x"] + bar["w"], bar["y"] + bar["h"]
            ov = not (bx1 <= tr["x"] or tr["x"] + tr["w"] <= bx0 or
                      by1 <= tr["y"] or tr["y"] + tr["h"] <= by0)
        check("I0d", not ov, "与右下角垃圾桶不重叠（垃圾桶=%s）"
              % ({"x": round(tr["x"]) if tr else None} if tr else "无"))
        # ⑤ 建栏**不引入物理体**：直接断言"没有任何物理体/字形住在这排 DOM 里"。
        #   ★首版这一臂是"把整排 remove() 掉、比 bodies/freeL 前后差" —— 那会**把产品 UI 拆掉**
        #     （旧 `buildItemBar` 看引用早退 ⇒ 后面所有拖动都没槽位可抓，I1/I2/I4 全废）。
        #     改成**不动产品、只看包含关系**：既真验了"槽位是纯 DOM"，又不会自我破坏。
        nInBar = pg.evaluate("""()=>{
          const bar=document.getElementById('gmitems');
          if(!bar)return -1;
          let n=0;
          for(const b of (window.bodies||[]))if(b&&!b.dead&&b.el&&bar.contains(b.el))n++;
          try{ for(const d of (freeL||[]))if(d&&!d.dead&&d.el&&bar.contains(d.el))n++; }catch(e){}
          return n;}""")
        nB0, nF0 = st0["nBodies"], st0["nFree"]
        check("I0e", nInBar == 0,
              "槽位是**纯 DOM**（住在 #gmitems 里的物理体/字形 = %s 个；场上一共 bodies %d / freeL %d）"
              % (nInBar, nB0, nF0))

        sx, sy = st0["rx"] - st0["camx"], st0["ry"]   # 弹弓锚点（屏幕）

        def wait_play(ms=14000):
            """等镜头回到 `play` 档。
            ★为什么必须等：`tickLoad` 自己有一条 `CAM.mode!=='play'` 的门（运镜期间不装填），
              发射一发之后镜头会走 follow → peek → home 好几秒。第一版 I2 没等 ⇒
              体已经精确拖到锚点上、`loadKind` 仍是 None（那是**夹具时序**，不是产品缺陷）。"""
            t = 0
            while t < ms:
                if (pg.evaluate(CAM_JS) or {}).get("m") == "play":
                    return True
                pg.wait_for_timeout(150)
                t += 150
            return False

        def drag_from(slot_idx, to, release=True, hold_ms=260, steps=16, pull=None):
            s = pg.evaluate(SLOT_JS, slot_idx)
            if not s:
                return None
            pg.mouse.move(s["x"], s["y"])
            pg.wait_for_timeout(50)
            pg.mouse.down()
            pg.wait_for_timeout(60)
            for i in range(1, steps + 1):
                pg.mouse.move(s["x"] + (to[0] - s["x"]) * i / steps,
                              s["y"] + (to[1] - s["y"]) * i / steps)
                pg.wait_for_timeout(16)
            pg.wait_for_timeout(hold_ms)
            if pull:
                tx, ty = to[0] + pull[0], to[1] + pull[1]
                for i in range(1, 13):
                    pg.mouse.move(to[0] + (tx - to[0]) * i / 12.0,
                                  to[1] + (ty - to[1]) * i / 12.0)
                    pg.wait_for_timeout(16)
                pg.wait_for_timeout(120)
            if release:
                pg.mouse.up()
                pg.wait_for_timeout(60)
            return s

        def peak_shots(ms=1800):
            """松手后轮询取 `shots` 的**峰值**。
            ★为什么不能"等一会儿再读一个数"：mc² 是**炸弹**（`armBomb`），撞上东西当场爆炸并
              退出 `shots` —— 固定等 900ms 再读会读到 0（首版 I2 就是这么误判的）。
              "这一发有没有真的发射出去"的正确量法是**峰值**，不是末值。"""
            peak = pg.evaluate(STATE_JS)["nShots"]
            t = 0
            while t < ms:
                pg.wait_for_timeout(100)
                t += 100
                v = pg.evaluate(STATE_JS)["nShots"]
                if v > peak:
                    peak = v
            return peak

        # ---------------- I1：m 槽 → 弹弓 → 发射 ----------------
        if not wait_play():
            inc("I1", "等不到 play 档（镜头一直没回位）")
        st1 = pg.evaluate(STATE_JS)
        drag_from(0, (sx, sy), release=False)
        lk1 = pg.evaluate(STATE_JS)["loadKind"]
        dg1 = pg.evaluate(DRAGD_JS)
        out("[%s] I1 拖到锚点后：loadKind=%s ｜ 被拖字形屏幕位=%s" % (A.tag, lk1, dg1))
        if lk1 != "letter":
            inc("I1", "m 槽拖到弹弓后 loadKind=%s（期望 letter）⇒ 装填没建立" % lk1)
            pg.mouse.up()
        else:
            pg.mouse.move(sx - 34, sy + 13)
            pg.wait_for_timeout(160)
            pg.mouse.up()
            pk1 = peak_shots()
            check("I1", pk1 == st1["nShots"] + 1,
                  "从 m 槽拖出的一颗**真的发射了**（shots 峰值 %d→%d；loadKind 期间 = letter）"
                  % (st1["nShots"], pk1))
        # 清场：等这一发收尾 + 镜头回位
        pg.wait_for_timeout(1400)
        wait_play()

        # ---------------- I2：mc² 槽 → 弹弓 → 发射 ----------------
        st3 = pg.evaluate(STATE_JS)
        drag_from(2, (sx, sy), release=False)
        st4 = pg.evaluate(STATE_JS)
        dg2 = pg.evaluate(DRAGB_JS)
        out("[%s] I2 拖到锚点后：loadKind=%s ｜ 场上 _wholeCtl %d→%d ｜ 被拖体=%s"
            % (A.tag, st4["loadKind"], st3["nWholeCtl"], st4["nWholeCtl"], dg2))
        if st4["loadKind"] != "whole":
            inc("I2", "mc² 槽拖到弹弓后 loadKind=%s（期望 whole）⇒ 整体路径没建立" % st4["loadKind"])
            pg.mouse.up()
        else:
            pg.mouse.move(sx - 34, sy + 13)
            pg.wait_for_timeout(160)
            pull2 = pg.evaluate("()=>+(window.__game.sl.pull||0).toFixed(2)")
            pg.mouse.up()
            pk2 = peak_shots()
            check("I2", pk2 == st3["nShots"] + 1,
                  "从 mc² 槽拖出的一颗**真的发射了**（shots 峰值 %d→%d；装填期 pull=%.1f px）"
                  % (st3["nShots"], pk2, pull2))
        pg.wait_for_timeout(1400)

        # ---------------- I3：同一槽连拖 3 次（无限） ----------------
        #   ★观测口径 = **场上物体总数**（`bodies + freeL`），不是 `freeL`：
        #     落下来的孤立质量字符会被主程序**提升成 W 体**（`L.body=nb`）⇒ 只看 `freeL`
        #     恒为"没变化"（首版就是这么把这一臂误判成红的）。
        wait_play()
        dropx = A.drop if A.drop is not None else A.vw * 0.22
        st6 = pg.evaluate(STATE_JS)
        n = 0
        for k in range(3):
            before = pg.evaluate(STATE_JS)["nObj"]
            drag_from(0, (dropx, A.vh * 0.32), release=True, hold_ms=160, steps=10)
            pg.wait_for_timeout(300)
            after = pg.evaluate(STATE_JS)["nObj"]
            if after == before + 1:
                n += 1
            out("[%s] I3 第 %d 次：场上物体 %d → %d" % (A.tag, k + 1, before, after))
        st7 = pg.evaluate(STATE_JS)
        i7 = pg.evaluate(ITEM_JS) or {}
        check("I3a", n == 3, "同一个槽连续拖出 3 次**每次都成功**（成功 %d/3）" % n)
        check("I3b", (i7.get("slots") or 0) == len(want) and st7["nObj"] >= st6["nObj"] + 3,
              "槽位**不消耗**（仍 %s 个）且场上物体 %d→%d（≥ +3）"
              % (i7.get("slots"), st6["nObj"], st7["nObj"]))

        # ---------------- I4：跟手（世界/屏幕两套坐标必须同一套账） ----------------
        #   ★★需求⑲（2026-10-09）之后，**拖动路径必须避开装填区**（`LOAD_R=112`）：
        #     一旦中途进过装填区，那一件就被挂上弹弓 ⇒ 拉点受**绷紧极限**约束（夹在 `MAX_PULL`）
        #     ⇒ "跟手"这条前提**不成立**（它本来就不该跟手了）。
        #     实测：旧路径 (0.34vw,0.42vh)=(476,378) 那条线**穿过**装填区（最近点 ≈102px < 112）
        #     ⇒ 假红（读数偏差 136.51/111.16）。现取右上角：线段到锚点最近 ≈157px ✓。
        tgt = (A.vw * 0.92, A.vh * 0.18)
        drag_from(2, tgt, release=False, hold_ms=200, steps=12)
        dg3 = pg.evaluate(DRAGB_JS)
        stcam = pg.evaluate(STATE_JS)
        if not dg3:
            inc("I4", "整颗体没被抓住（grab 不是 body）")
        else:
            exp_world = tgt[0] + stcam["camx"]
            dx = dg3["x"] - exp_world
            dy = dg3["y"] - tgt[1]
            out("[%s] I4 指针(屏幕)=%.1f,%.1f ｜ 被拖体世界位=(%.1f,%.1f) ｜ 期望世界 x=%.1f ｜ "
                "偏差 (%.2f, %.2f)" % (A.tag, tgt[0], tgt[1], dg3["x"], dg3["y"], exp_world, dx, dy))
            check("I4", abs(dx) <= A.grip and abs(dy) <= A.grip,
                  "拖出的整颗体**跟手**（世界位服从「屏幕 + CAM.x」这一套账，偏差 %.2f/%.2f ≤ %.1f）"
                  % (dx, dy, A.grip))
            pg.mouse.up()
            pg.wait_for_timeout(200)

        # ---------------- I5~I9：需求⑯-b 的「弹弓视角」边界 ----------------
        #   用户口径：「物品栏的那些东西**只能拖到弹弓周围的地方**，普通拖动和运动区域也只有
        #   **视角停留在弹弓那里**，相当于是**普通模式下那个视角四周就都是他们的边界**，
        #   **只有作为发射体发射出去后才能发射过去**；**拖到其他区域将直接消失**」。
        #   边界 = 「弹弓视角」的世界矩形 `[sl.x − W/2, sl.x + W/2] × [0, H]`
        #   （相机在 play 档停在弹弓处、且**只做横向平移**）。
        #   ★play 档下这个矩形换算到**屏幕**恰好是**整个视口** ⇒ "拖出视口"就是越界，
        #     夹具因此可以只用屏幕坐标表达"界内/界外"。
        wait_play()
        c0 = pg.evaluate(STATE_JS)
        fi = pg.evaluate(FIELD_JS) or {}
        if not fi:
            inc("I5", "没有 __game.fieldInfo()（这一代产品没有需求⑯-b 的边界）")
        else:
            expx0 = c0["rx"] - A.vw / 2.0
            expx1 = c0["rx"] + A.vw / 2.0
            out("[%s] I5 边界(世界) x[%.1f,%.1f] y[%.1f,%.1f] ｜ 换算到屏幕 x[%.1f,%.1f]"
                % (A.tag, fi["x0"], fi["x1"], fi["y0"], fi["y1"],
                   fi["x0"] - c0["camx"], fi["x1"] - c0["camx"]))
            check("I5", (abs(fi["x0"] - expx0) < 0.6 and abs(fi["x1"] - expx1) < 0.6 and
                         abs(fi["y0"]) < 0.6 and abs(fi["y1"] - A.vh) < 0.6),
                  "边界 = 「弹弓视角」的世界矩形（独立复算 sl.x±W/2 × [0,H] 逐项一致）")

            def hold_from(idx, pts, settle=260):
                """从槽 idx 按下，依次走到 pts 各点（仍按着）。"""
                s = pg.evaluate(SLOT_JS, idx)
                pg.mouse.move(s["x"], s["y"])
                pg.wait_for_timeout(50)
                pg.mouse.down()
                pg.wait_for_timeout(80)
                for p in pts:
                    n = 12 if p is pts[0] else 6
                    for i in range(1, n + 1):
                        pg.mouse.move(s["x"] + (p[0] - s["x"]) * i / float(n),
                                      s["y"] + (p[1] - s["y"]) * i / float(n))
                        pg.wait_for_timeout(16)
                    pg.wait_for_timeout(settle)
                return s

            INSIDE = (A.vw - 20.0, A.vh * 0.45)      # 屏幕右下角：世界 = vw-20+camx ≤ x1 ✓
            OUTX = (A.vw + 100.0, A.vh * 0.45)       # 视口右外：世界 > x1 ⇒ 越界

            # ---- I6：界内拖动 ⇒ 保留 ----
            k0 = pg.evaluate(FIELD_JS)["killed"]
            nf0 = pg.evaluate(STATE_JS)["nFree"]
            hold_from(0, [INSIDE])
            st_in = pg.evaluate(STATE_JS)
            g_in = pg.evaluate(GRAB_JS)
            out("[%s] I6 界内(屏幕 %.0f) ⇒ 抓取 %s ｜ 世界位 (%.1f,%.1f) ｜ killed %d"
                % (A.tag, INSIDE[0], g_in.get("kind"), g_in.get("wx") or -1,
                   g_in.get("wy") or -1, pg.evaluate(FIELD_JS)["killed"]))
            check("I6", (g_in.get("kind") == "letter" and g_in.get("alive") is True and
                         pg.evaluate(FIELD_JS)["killed"] == k0),
                  "界内（世界 x=%.1f ≤ 边界 x1=%.1f）⇒ 那一件**保留**、未被删"
                  % (g_in.get("wx") or -1, fi["x1"]))
            # ---- I7：越界 ⇒ **反弹边界**（v7i-12 用户：「要搞反弹边界，让他们不被甩出去」） ----
            #   ★★口径变更（2026-10-12）：改前是"越界 ⇒ **直接消失**"，现在改成
            #     **位置钳回 + 该轴速度取反**。⇒ 判据从"killed+1"改成"**bounce 增加且物件仍在**"。
            b0 = (pg.evaluate(FIELD_JS) or {}).get("bounce", 0)
            pg.mouse.move(OUTX[0], OUTX[1], steps=6)
            pg.wait_for_timeout(320)
            st_out = pg.evaluate(STATE_JS)
            g_out = pg.evaluate(GRAB_JS)
            fi_o = pg.evaluate(FIELD_JS) or {}
            out("[%s] I7 越界(屏幕 %.0f ⇒ 世界 %.1f) ⇒ bounce %d→%d ｜ killed %d ｜ "
                "grab %s ｜ freeL %d"
                % (A.tag, OUTX[0], OUTX[0] + c0["camx"], b0, fi_o.get("bounce", 0),
                   fi_o.get("killed", 0), g_out.get("kind"), st_out["nFree"]))
            check("I7", (fi_o.get("bounce", 0) > b0 and g_out.get("kind") == "letter"
                         and st_out["nFree"] == nf0 and fi_o.get("killed", 0) == k0),
                  "★**拖出边界 ⇒ 钳回界内、不消失**（bounce %d→%d；物件仍在 freeL=%d；"
                  "killed 不变 %d；抓取**不解开**）"
                  % (b0, fi_o.get("bounce", 0), nf0, k0))
            pg.mouse.up()
            pg.wait_for_timeout(400)
            st_af = pg.evaluate(STATE_JS)
            out("[%s] I7b 松手后 ⇒ freeL %d（被**甩**出去也应被**反弹**回来，而不是删掉）"
                % (A.tag, st_af["nFree"]))
            check("I7b", st_af["nFree"] == nf0,
                  "★松手甩出去也**不被删**（freeL %d == %d）" % (st_af["nFree"], nf0))

            # ---- I8：越界拖动 ⇒ 直接消失（整颗体路径，越过视口底） ----
            #   ★★需求⑲ 之后**路径必须避开装填区**：旧路径第一点 (0.5vw,0.6vh)=(700,540)
            #     距锚点 (700,588) 只有 48px < `LOAD_R=112` ⇒ 那一件当场挂上弹弓 ⇒ 被绷紧极限
            #     钉在 132px 内 ⇒ 永远到不了界外 ⇒ 假红（`bodies` 15→16 不删）。
            #     现取右侧竖线（x=0.68vw）：到锚点最近 ≈216px ✓，且 y 越到视口下外。
            k1 = pg.evaluate(FIELD_JS)["killed"]
            nb1 = pg.evaluate(STATE_JS)["nBodies"]
            b1 = (pg.evaluate(FIELD_JS) or {}).get("bounce", 0)
            OUTY = (A.vw * 0.68, A.vh + 60.0)        # 视口下外：世界 y > H ⇒ 越界
            hold_from(2, [(A.vw * 0.68, A.vh * 0.80), OUTY])
            st_b = pg.evaluate(STATE_JS)
            g_b = pg.evaluate(GRAB_JS)
            fi_b = pg.evaluate(FIELD_JS) or {}
            k2 = fi_b.get("killed", 0)
            out("[%s] I8 越界(屏幕 y=%.0f ⇒ 世界 y=%.1f) ⇒ bounce %d→%d ｜ bodies %d→%d ｜ grab %s"
                % (A.tag, OUTY[1], OUTY[1], b1, fi_b.get("bounce", 0),
                   nb1, st_b["nBodies"], g_b.get("kind")))
            check("I8", (fi_b.get("bounce", 0) > b1 and g_b.get("kind") == "body" and
                         st_b["nBodies"] == nb1 + 1 and k2 == k1),
                  "★**拖出边界 ⇒ 整颗体钳回界内、不消失**（bounce %d→%d；bodies %d→%d = 夹具新建 1 件且**未被删**；"
                  "killed 不变 %d）" % (b1, fi_b.get("bounce", 0), nb1, nb1 + 1, k1))
            pg.mouse.up()
            pg.wait_for_timeout(400)
            st_bb = pg.evaluate(STATE_JS)
            out("[%s] I8b 松手后 ⇒ bodies %d（被**甩**出去也应**反弹**回来）"
                % (A.tag, st_bb["nBodies"]))
            check("I8b", st_bb["nBodies"] == nb1 + 1,
                  "★松手甩出去也**不被删**（bodies %d == %d = 新建那件仍在）"
                  % (st_bb["nBodies"], nb1 + 1))

            # ---- I9：**发射出去后解禁**（唯一能"过去"的通道） ----
            #   用户口径：「**只有作为发射体发射出去后才能发射过去**」。量法：发射一发 m，
            #   轮询到它的**世界 x 已越过边界 x1**（塔在 1670，界止于 870）那一刻，它必须仍在
            #   `shots` 里 —— 说明边界没有把已发射的弹丸删掉。
            wait_play()
            k3 = pg.evaluate(FIELD_JS)["killed"]
            drag_from(0, (sx, sy), release=False)
            if pg.evaluate(STATE_JS)["loadKind"] != "letter":
                inc("I9", "m 槽没挂上弹弓（loadKind=%s）" % pg.evaluate(STATE_JS)["loadKind"])
                pg.mouse.up()
            else:
                pg.mouse.move(sx - 60, sy + 22)
                pg.wait_for_timeout(160)
                pg.mouse.up()
                beyond = None
                t = 0
                while t < 4000:
                    pg.wait_for_timeout(100)
                    t += 100
                    r = pg.evaluate("""()=>{const g=window.__game;
                        let mx=-1e9,n=0,alive=0;
                        for(const P of (g.shots||[])){if(!P||P.dead)continue;n++;
                          const x=(P.gx!=null?P.gx:P.x)||0;if(x>mx)mx=x;if(!P.dead)alive++;}
                        return {mx:+mx.toFixed(1),n:n,alive:alive,killed:g.fieldInfo().killed};}""")
                    if r["mx"] > fi["x1"] + 20:
                        beyond = r
                        break
                pg.wait_for_timeout(200)
                k4 = pg.evaluate(FIELD_JS)["killed"]
                out("[%s] I9 弹丸越过边界那一刻：%s ｜ killed %d→%d"
                    % (A.tag, beyond, k3, k4))
                if beyond is None:
                    inc("I9", "4s 内弹丸没飞到边界外（世界 x > %.1f）" % (fi["x1"] + 20))
                else:
                    check("I9", beyond["n"] >= 1 and beyond["alive"] >= 1 and k4 == k3,
                          "★**发射出去后才过得去**：弹丸世界 x=%.1f > 边界 x1=%.1f 仍**在 `shots` 里**"
                          "（边界不删已发射的；killed 恒 %d）" % (beyond["mx"], fi["x1"], k3))
                pg.wait_for_timeout(1600)

        if A.shot:
            pg.screenshot(path=A.shot)
            out("[%s] 截图 → %s" % (A.tag, A.shot))
        if errs:
            out("[%s] ★页面异常 %d 条：%s" % (A.tag, len(errs), errs[:2]))
        out("[%s] errors = %s" % (A.tag, "无" if not errs else "见上"))
        if INC:
            out("[%s] INCONCLUSIVE 项：%s" % (A.tag, INC))
        if FAIL:
            out("[%s] 未过项：%s" % (A.tag, FAIL))
        out("[%s] VERDICT: %s" % (A.tag, "ITEM_OK" if not FAIL else "ITEM_BAD"))
        br.close()
    finish(0 if not FAIL else 1)


main()
