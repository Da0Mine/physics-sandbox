# -*- coding: utf-8 -*-
"""量 v7g bug②「发射瞄准点落在弹弓**左侧**时，松手应当**终止发射**」。

用户原话（2026-10-09）：
    「还有，我说的发射瞄准点如果在弹弓的左侧不是松手时要终止发射吗，怎么没有这个」

## 方向口径（**先量后改**，这一节是本支的存在理由）

弹弓的发射速度是 `vx = −dx·LAUNCH_K`，其中 `dx = 拉开点屏幕 x − slingScreenX()`：

  · 指针在弹弓**左侧**（`dx<0`）⇒ 往**右**飞 —— 这是**打塔的唯一姿态**
    （塔在 `sl.x+TOWER_GAP`，永远在右边）。
  · 指针在弹弓**右侧**（`dx>0`）⇒ 往**左**飞 —— **瞄准点落在弹弓的左侧**。

所以「瞄准点在弹弓左侧」= `dx>0` = **往右拉**。
★这条映射不是猜的：`_gm_q_shotpos.py` / `_gm_q_ammo.py` 那一批老尺子的松手点都在
  **x≈452**（play 态弹弓屏幕 x = **700**）⇒ 老尺子一律 `dx<0`、且全部 `rc=0`。
  ⇒ **「往左拉必须能发射」是既有硬约束**（否则产品直接不可玩），
    唯一能"终止"的那一侧只能是 `dx>0`。
★历史上被记反过一次：`_tmp_v7c.py` 的 C2 行把用户那句「瞄准落点往左」翻译成了
  「指针移到弹弓**左侧**」，于是 v7c/v7d 去修的是"左拉时被右侧导航带吞掉事件"
  （真 bug，但被合并解释）。本支把两件事拆开：**左拉照旧发射，右拉改为终止**。

## 判据（挂**产品级语义**：玩家松手之后"这一发到底出没出去"）

    A1（主判据，右拉 R_OFF px）**终止发射**：
        · 前提 `sl.pdx > 0`（确实测的是"瞄准朝左"，否则 INCONCLUSIVE）
        · 松手后 `shots` **不增**（**且** `stats.lastLaunch` 没被写过）
        · 装填状态清空（`sl.load===null && sl.loadWhole===false`）
        · 那一颗弹药**没被吞掉**（仍在 `ammoInfo().items` 里，或 DOM 里还在）
    A2（不许回归，左拉 R_OFF px）**照常发射**：
        · 前提 `sl.pdx < 0`
        · 松手后 `stats.lastLaunch.ch` 非空 且 `|lastLaunch.pull − R_OFF| ≤ 30`
        ★★**2026-10-09 需求⑲ 规格变更**：`sl.pull` 从此**夹在 `MAX_PULL`**（绷紧极限，
          用户：「拉到一定状态就拉不动了」＋「拉力应该满足 F=kx」）⇒ 期望值改成
          `min(R_OFF, MAX_PULL)`（`MAX_PULL` 从 `__game.MAX_PULL` 现读，不写死）。
          ★★★v7i-8：`R_OFF` 默认 240 → **480**（`MAX_PULL` 132 → 396 之后，240 已经**小于**
            极限 ⇒ 不再被夹 ⇒ 负对照会变绿、L071 失效）。新口径下正臂期望 = min(480,396) = 396；
            旧备份读到 480 ⇒ 差 84 > 30 ⇒ 必红 ✓。
    A3 冷启动自洽：`play` 位、初始 `shots===0`、`stats.lastLaunch===null`

## 三臂

  正臂   ：`--tag AIMDIR`                        → `VERDICT: AIMDIR_OK`
  校准臂 ：`--tag CAL --url <改前备份>`           → `VERDICT: AIMDIR_BAD`
           ★改前 `dx>0` 也会真发射 ⇒ A1 必红（`shots` 0→1）。若不红，说明尺子没接对地方。
  退化臂 ：装填没挂上 / 视角不在 play ⇒ `INCONCLUSIVE`（不许当成 OK）。

★两条臂**各开一个新页面**：A1 若在改前真的发射了，镜头会转 follow ⇒ 后续装填被
  `tickLoad` 的机位门挡掉（`CAM.mode!=='play'`）；分页跑可以彻底避开这个耦合。

用法：
  D:/python3.12.1/python.exe _gm_q_aimdir.py --tag AIMDIR
  D:/python3.12.1/python.exe _gm_q_aimdir.py --tag CAL --url <file:///...pre-bug2.html>
"""
import argparse
import pathlib
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="AIMDIR")
ap.add_argument("--url", default=None, help="可指向改前备份做校准臂（必须报 AIMDIR_BAD）")
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
# ★★★v7i-8（规格变更）：`MAX_PULL` 132 → 396 ⇒ 必须拉开 > 396 才能把"夹到极限"这条测出来
#   （`--off 240` 在新规格下**不被夹** ⇒ 期望 240 = 实测 240 ⇒ 负对照会变绿、L071 失效）。
#   ★方向是**水平**（见 `run_arm` 里 `ty = sy + 40`）⇒ 拉 480 时拉点 y = 628 < 720，不穿地 ✓。
ap.add_argument("--off", type=float, default=480.0, help="拉开量（屏幕 px），两侧同级")
ap.add_argument("--tol-pull", type=float, default=30.0, help="A2 拉距容差")
A = ap.parse_args()
if A.url:
    URL = A.url

CAM_JS = """()=>{const g=window.__game;
  return (g&&g.CAM)?{m:g.CAM.mode,x:+g.CAM.x.toFixed(2)}:null;}"""

# 一次 evaluate 取全「这一发到底出没出去」的所有面
STATE_JS = """()=>{
  const g=window.__game; if(!g) return null;
  const r1=v=>Math.round(v*10)/10;
  let ll=null;
  if(g.stats&&g.stats.lastLaunch){
    ll={ch:String(g.stats.lastLaunch.ch),pull:r1(g.stats.lastLaunch.pull||0),
        vx:r1(g.stats.lastLaunch.vx||0),vy:r1(g.stats.lastLaunch.vy||0)};
  }
  const o={camMode:g.CAM.mode, camX:r1(g.CAM.x),
    slingScreenX:r1(g.sl.rx-g.CAM.x), slRy:r1(g.sl.ry),
    loadKept:!!(g.sl.load||g.sl.loadWhole),
    kind:(typeof g.loadKind==='function')?g.loadKind():null,
    pull:r1(g.sl.pull||0), pdx:r1(g.sl.pdx||0), pdy:r1(g.sl.pdy||0),
    maxp:g.MAX_PULL,
    cancelCD:Math.round((g.sl.cancelCD||0)*100)/100, disarm:!!g.sl.disarm,
    nShots:(g.shots||[]).length, lastLaunch:ll};
  try{ o.nAmmo=g.ammoInfo().items.length; }catch(e){ o.nAmmo=null; }
  try{ o.nDom=document.querySelectorAll('.gm-ammo').length; }catch(e){ o.nDom=null; }
  return o;}"""

AMMO_DOM_JS = """()=>{
  const out=[];
  for(const e of document.querySelectorAll('.gm-ammo')){
    const r=e.getBoundingClientRect();
    out.push({ch:e.textContent, cx:+(r.left+r.width/2).toFixed(1),
              cy:+(r.top+r.height/2).toFixed(1)});
  }
  return out;}"""


def main():
    lines = []
    FAIL = []

    def out(s):
        print(s)
        lines.append(s)

    def finish(code=0):
        pathlib.Path("_gm_q_aimdir_%s.txt" % A.tag).write_text("\n".join(lines), encoding="utf-8")
        sys.exit(code)

    def check(tag, ok, msg):
        out("[%s]   %s %s : %s" % (A.tag, "OK  " if ok else "FAIL", tag, msg))
        if not ok:
            FAIL.append(tag)

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": A.vw, "height": A.vh}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';window.__gmSkipTitle=true;}catch(e){}")
        ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子：绕过待发队列闸门
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))

        def boot():
            pg.goto(URL)
            pg.wait_for_timeout(A.settle)
            # 与同批探针同款：只摘**纯表现层**的折起类（没有玩法代码读它）；
            # 对没有这个类的旧版本是空操作 ⇒ 校准臂继续有效。
            if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
                pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
                pg.wait_for_timeout(420)
            t = 0
            while t < 15000 and (pg.evaluate(CAM_JS) or {}).get("m") != "play":
                pg.wait_for_timeout(150)
                t += 150
            return (pg.evaluate(CAM_JS) or {}).get("m") == "play"

        # ---------------- 冷启动自洽 ----------------
        if not boot():
            out("[%s] VERDICT: INCONCLUSIVE（开场视角没回到 play）" % A.tag)
            finish(3)
        s0 = pg.evaluate(STATE_JS)
        a3 = (s0 and s0["nShots"] == 0 and s0["lastLaunch"] is None
              and not s0["loadKept"])
        check("A3", a3, "冷启动 shots=%s lastLaunch=%s 装填=%s"
              % (s0 and s0["nShots"], (s0 or {}).get("lastLaunch"), s0 and s0["loadKept"]))
        out("[%s] play 位 CAM.x=%s ｜ 弹弓屏幕 x=%s ｜ groundY≈%s ｜ 弹药 %s 颗 / DOM %s 个"
            % (A.tag, s0["camX"], s0["slingScreenX"], s0["slRy"], s0["nAmmo"], s0["nDom"]))

        def run_arm(arm, off_x):
            """把一个弹药拖到弹弓上挂好 → 拉到弹弓 off_x 一侧 → 松手。返回 (before, after, 信息)"""
            if not boot():
                return None, None, "第二臂开不出 play"
            st = pg.evaluate(STATE_JS)
            dom = pg.evaluate(AMMO_DOM_JS)
            if not dom:
                return None, None, "没有 .gm-ammo 弹药（弹药堆不在）"
            sx, sy = st["slingScreenX"], st["slRy"]
            # 挑一颗**离弹弓最近**的（拖动路径最短、最不容易路过别的可抓起物）
            dom.sort(key=lambda d: abs(d["cx"] - sx) + abs(d["cy"] - sy))
            tgt = dom[0]
            out("[%s] [%s] 目标弹药 %r @ (%s,%s) → 弹弓 (%s,%s) → 拉开 %+g px"
                % (A.tag, arm, tgt["ch"], tgt["cx"], tgt["cy"], sx, sy, off_x))
            pg.mouse.move(tgt["cx"], tgt["cy"])
            pg.mouse.down()
            # ① 拖到弹弓中心（分步，让 tickLoad 每帧都跑）
            for i in range(1, 13):
                pg.mouse.move(tgt["cx"] + (sx - tgt["cx"]) * i / 12.0,
                              tgt["cy"] + (sy - tgt["cy"]) * i / 12.0)
                pg.wait_for_timeout(16)
            pg.wait_for_timeout(220)
            g1 = pg.evaluate(STATE_JS)
            if not g1["loadKept"]:
                # 再贴一下（有些帧 tickLoad 被别的门挡掉）
                pg.mouse.move(sx, sy + 6)
                pg.wait_for_timeout(260)
                g1 = pg.evaluate(STATE_JS)
            if not g1["loadKept"]:
                return None, None, "弹药没被弹弓识别到（loadKept=False）⇒ 本臂无效"
            # ② 拉到目标一侧
            tx, ty = sx + off_x, sy + 40.0
            for i in range(1, 13):
                pg.mouse.move(sx + (tx - sx) * i / 12.0, sy + (ty - sy) * i / 12.0)
                pg.wait_for_timeout(16)
            pg.wait_for_timeout(300)
            before = pg.evaluate(STATE_JS)
            out("[%s] [%s] 松手前：kind=%s pdx=%s pdy=%s pull=%s ｜ shots=%d ｜ lastLaunch=%s"
                % (A.tag, arm, before["kind"], before["pdx"], before["pdy"],
                   before["pull"], before["nShots"], before["lastLaunch"]))
            pg.mouse.up()
            pg.wait_for_timeout(900)
            after = pg.evaluate(STATE_JS)
            return before, after, None

        # ---------------- A1：往右拉 ⇒ 瞄准朝左 ⇒ 必须终止发射 ----------------
        b1, a1, err1 = run_arm("A1 右拉(瞄准朝左)", +A.off)
        if err1:
            out("[%s] A1 无效：%s" % (A.tag, err1))
        else:
            if not (b1["pdx"] > 0):
                out("[%s] A1 INCONCLUSIVE：松手前 pdx=%s（没测到「瞄准朝左」）" % (A.tag, b1["pdx"]))
            else:
                no_shot = (a1["nShots"] == b1["nShots"] == 0) and (a1["lastLaunch"] is None)
                cleaned = (not a1["loadKept"])
                kept = (a1["nDom"] is None) or (a1["nDom"] >= 1)
                check("A1a", no_shot,
                      "shots %d→%d ｜ lastLaunch=%s（终止发射 ⇒ 不许被写过）"
                      % (b1["nShots"], a1["nShots"], a1["lastLaunch"]))
                check("A1b", cleaned, "装填状态已清空（loadKept=%s kind=%s）"
                      % (a1["loadKept"], a1["kind"]))
                check("A1c", kept, "弹药没被吞掉（DOM 剩 %s 个 / ammo 列表 %s 颗）"
                      % (a1["nDom"], a1["nAmmo"]))
                out("[%s] [A1] 松手后：cancelCD=%s disarm=%s（终止时应留冷却/滞回）"
                    % (A.tag, a1["cancelCD"], a1["disarm"]))
                pg.screenshot(path="_gm_q_aimdir_%s_0_A1_rightpull.png" % A.tag)

        # ---------------- A2：往左拉 ⇒ 照常发射（不许回归） ----------------
        b2, a2, err2 = run_arm("A2 左拉(正常发射)", -A.off)
        if err2:
            out("[%s] A2 无效：%s" % (A.tag, err2))
        else:
            if not (b2["pdx"] < 0):
                out("[%s] A2 INCONCLUSIVE：松手前 pdx=%s（没测到「往左拉」）" % (A.tag, b2["pdx"]))
            else:
                ll = a2["lastLaunch"] or {}
                fired = bool(ll.get("ch")) and (a2["nShots"] >= 1)
                check("A2a", fired, "shots %d→%d ｜ lastLaunch.ch=%s（必须真的发射）"
                      % (b2["nShots"], a2["nShots"], ll.get("ch")))
                if fired:
                    # ★★需求⑲（2026-10-09 规格变更）：`sl.pull` 从此**夹在 `MAX_PULL`**
                    #   （绷紧极限）⇒ 期望值不再是 `R_OFF`，而是 `min(R_OFF, MAX_PULL)`。
                    #   ★负对照仍有效：旧规格读到 240 ⇒ 与新期望 132 差 108 > 容差 ⇒ 必红。
                    exp_pull = min(A.off, a2.get("maxp") or A.off)
                    dp = abs(ll.get("pull", 0) - exp_pull)
                    check("A2b", dp <= A.tol_pull,
                          "拉距 %s（应 ≈%g = min(拖距 %g, MAX_PULL=%s)，容差 %g）"
                          % (ll.get("pull"), exp_pull, A.off, a2.get("maxp"),
                             A.tol_pull))
                else:
                    check("A2b", False, "没发射 ⇒ 拉距无从校")
                pg.screenshot(path="_gm_q_aimdir_%s_1_A2_leftpull.png" % A.tag)

        out("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
        verdict = "AIMDIR_OK" if not FAIL else "AIMDIR_BAD"
        if FAIL:
            out("[%s] 未过项：%s" % (A.tag, FAIL))
        out("[%s] VERDICT: %s" % (A.tag, verdict))
        br.close()
        finish(0)


main()
