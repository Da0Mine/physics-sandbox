# -*- coding: utf-8 -*-
"""#99-c · 相机「交权时序」验收（替代原 `_gm_q_restreuse.py`）。

## 为什么换掉原来那一支（规格变更留痕）

原支测的是 **#62 残弹复用**：发射一发 → 等它停演 → 再把它捡起来挂回弹弓。
它的拾取门是 **「残弹 `rest`」且「相机已回 `play`」同时成立**（因为要点鼠标，必须用
**当帧的屏幕坐标**，相机在动就会点空）。

v7f 起新加的**收场稳定门** `shotAreaSettled()` 把「弹丸还在 `shots` 队列里」当成
「场面未安定」⇒ 相机停在 `follow` 档、**死等到残弹自己爆开消失之后**才走
`peek → home → play`；而 `tickLoad` 首行
`if(CAM.mode!=='play'){sl.load=null;…;return;}` ⇒ **follow 档下根本挂不上弹弓**。

实测（`_tmp_v7g_camrest.py`，v7f 两次稳定复现）：

    残弹 rest 首现 **1.86s** ｜ `still` 满 3s 到点 4.86s ｜ 爆开消失 **4.88s**
    follow→peek 5.33s ｜ →home 6.28s ｜ **回 play 6.60s**

⇒ 「可拾取窗口」`[1.86, 4.88]` 与「相机 play 窗口」`[6.60, ∞)` **交集恒为空集**。
**用户已拍板「保持现状（严格照"发射体爆开消失后才转回"的原话）」** ⇒ 残弹复用按新口径
**作废**，原支归档到 `_archived_tests/_gm_q_restreuse.py`（只增不减，可追溯）。

## 本支守的是什么（新口径四条）

| # | 判据 | 失败含义 |
|---|---|---|
| H1 | 发射后残弹能进入 `_rest`（停演） | 停演机制坏了 |
| H2 | `shots` 在 rest 后 `SHOT_REST_T`（容差 1.2s）内清空 | 残弹不会自动爆开消失 |
| H3 | 相机**首次回 `play` 晚于** `shots` 清空 | ★口径：必须"消失后才交权" |
| H4 | 相机在窗口内确实回到 `play`（不卡在 `follow`） | 收场门卡死 |

★H3 是用户那条原话的可执行化，是本支的**核心**，也是与旧支唯一不兼容的一条。
★L071 双版本标定：跑改前备份（`--url`）时 **H3 必红**（v7e 实测 play@3.14 早于
  cleared@4.89）—— 这正是负对照该有的样子，也证明本支确实在量新行为。

★探针**只读**产品字段，绝不写。★任何环节失败只打印 `INCONCLUSIVE`，绝不抛异常打断。
★本支末行是唯一判定词（套件只 `tail -3`）。

## ★为什么 `--dx` 默认不是 0（2026-10-09 实测：v7g bug② 之后本支恒红，两版本一致）

原先是**竖直下拉**（`--dx 0`）—— 指针 x **正好等于**弹弓屏幕 x。但 `tryLaunch` 用的
`dx = loadPos().x − slingScreenX()`，而**字符路径**的 `loadPos()` 取的是**字形渲染后的
DOM 中心**（`glyphScreenOf` 读 `getBoundingClientRect()`），**不是指针**：

    实测（`_tmp_ho_diag.py --tag d1`，1400×900，抓 'M' 竖直下拉 45px）
      指针目标 x=700.00 ｜ slingScreenX=700 ｜ CAM.x 漂移 0.00
      ★ sl.pdx = **+0.2**   ← 产品自己记下的"拉开量"，不是 0
      松手后 cancelCD=1.0→0、disarm=true、lastLaunch=null（= 走了取消支路）

而 bug② 的取消门是**严格** `if(pull<16||dx>0)` ⇒ 这 +0.2px 就把"竖直上抛"判成
「瞄准点在弹弓左侧」⇒ 一发都没出去 ⇒ H1..H4 全红。

⇒ 载荷必须给一个**明确的向左拉开量**（默认 `-24`，与 `_gm_q_shotpos/_gm_q_ammo` 那批
老尺子"松手点在弹弓左边"同一姿态）。否则本支测的不是**交权时序**，而是那条 0.2px 边界
—— 属于「载荷没做那个动作」，与"最贵的尺子教训"同类，**不许靠放宽 H1..H4 阈值来遮**。

用法：
  D:/python3.12.1/python.exe _gm_q_camhandoff.py --tag HO
  D:/python3.12.1/python.exe _gm_q_camhandoff.py --tag HObad --url file:///.../pre-rotfix.html
"""
import argparse
import pathlib
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
URL = (HERE / "index.html").as_uri()

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="HO")
ap.add_argument("--url", default=None)
ap.add_argument("--ch", default="M")
ap.add_argument("--dx", type=float, default=-24.0,
                help="拉开点横向偏移。★必须远离 0（见文件头「为什么 --dx 默认不是 0」）")
ap.add_argument("--dy", type=float, default=45.0)
ap.add_argument("--frames", type=int, default=780)      # 13s @60fps
ap.add_argument("--tol", type=float, default=1.2, help="H2 容差（s）")
A = ap.parse_args()
if A.url:
    URL = A.url

CAM_JS = """()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode,x:Math.round(g.CAM.x)}:null;}"""
REST_JS = """()=>{const g=window.__game;return {restX:g.sl.rx-g.CAM.x, restY:g.sl.ry,
  SHOT_REST_T:g.SHOT_REST_T};}"""

# ★逐帧时间线。每个可能为 null 的字段都先判空（旧版没有 `CAM.stT`）。
TL_JS = """(n)=>new Promise(res=>{
  const g=window.__game, out=[], t0=performance.now();
  let k=0, last='';
  const step=()=>{
    const P=g.shots[0]||null;
    const row={t:+((performance.now()-t0)/1000).toFixed(2), mode:g.CAM.mode,
               camx:Math.round(g.CAM.x), n:g.shots.length,
               rest:P?!!P._rest:null,
               still:(P&&P._stillT!=null)?+P._stillT.toFixed(2):null,
               sp:P?Math.round(Math.hypot(P.gvx,P.gvy)):null,
               stT:(g.CAM.stT!=null)?+g.CAM.stT.toFixed(2):null};
    const sStill=(row.still==null)?'-':(row.still>=3?'T':row.still.toFixed(1));
    const sStT=(row.stT==null)?'-':(row.stT>=0.45?'S':row.stT.toFixed(2));
    const sig=row.mode+'|'+row.n+'|'+row.rest+'|'+sStill+'|'+sStT;
    if(sig!==last){ last=sig; out.push(row); }
    if(++k<n)requestAnimationFrame(step); else res(out);
  };
  step();
});"""


def main():
    lines = []

    def out(s):
        print(s)
        lines.append(s)

    def finish(code=0):
        pathlib.Path("_tmp_camhandoff_%s.txt" % A.tag).write_text(
            "\n".join(lines), encoding="utf-8", newline="")
        sys.exit(code)

    def verdict(ok, detail):
        out("[%s] VERDICT: %s" % (A.tag, "HANDOFF_OK" if ok else "HANDOFF_FAIL: " + detail))
        finish(0)

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": 1400, "height": 900}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';window.__gmSkipTitle=true;}catch(e){}")
        ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子：绕过待发队列闸门
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(1500)

        # 桌面档托盘恒折起且点不开 ⇒ 只摘**纯表现层**那个类（玩法状态一个不动）。
        if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
            pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
            pg.wait_for_timeout(420)

        t = 0
        while t < 15000 and (pg.evaluate(CAM_JS) or {}).get("m") != "play":
            pg.wait_for_timeout(150)
            t += 150
        if (pg.evaluate(CAM_JS) or {}).get("m") != "play":
            out("[%s] ★开场没回 play ⇒ INCONCLUSIVE" % A.tag)
            out("[%s] VERDICT: INCONCLUSIVE" % A.tag)
            finish(0)

        R = pg.evaluate(REST_JS)
        restX, restY = R["restX"], R["restY"]
        rT = R["SHOT_REST_T"]
        out("[%s] 产品常量：SHOT_REST_T=%s" % (A.tag, rT))

        # ---- 第一发：小拉伸（竖直上抛，落回弹弓正上方，最容易被观察） ----
        PM = pg.evaluate("""(ch)=>{const els=[...document.querySelectorAll('#panel .char')];
            const e=els.find(x=>x.textContent===ch)||els[0];
            const r=e.getBoundingClientRect();
            return {x:r.left+r.width/2,y:r.top+r.height/2,ch:e.textContent};}""", A.ch)
        pg.mouse.move(PM["x"], PM["y"])
        pg.mouse.down()
        for i in range(1, 17):
            pg.mouse.move(PM["x"] + (restX - PM["x"]) * i / 16, PM["y"] + (restY - PM["y"]) * i / 16)
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(120)
        if not pg.evaluate("()=>!!window.__game.sl.load"):
            out("[%s] ★第一发没挂上弹弓 ⇒ INCONCLUSIVE" % A.tag)
            out("[%s] VERDICT: INCONCLUSIVE" % A.tag)
            finish(0)
        for i in range(1, 14):
            pg.mouse.move(restX + A.dx * i / 13, restY + A.dy * i / 13)
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(80)
        pg.mouse.up()
        out("[%s] 已发射（拉伸 dx=%g dy=%g）" % (A.tag, A.dx, A.dy))

        # ★自解释：这一发若根本没出去，别只丢一句 H1..H4 全红 —— 把原因摆出来。
        S = pg.evaluate("""()=>{const g=window.__game;return {
            ll:!!(g.stats&&g.stats.lastLaunch),
            cancelCD:Math.round((g.sl.cancelCD||0)*100)/100,
            disarm:!!g.sl.disarm,
            pdx:Math.round((g.sl.pdx||0)*10)/10,
            pdy:Math.round((g.sl.pdy||0)*10)/10};}""")
        if not S["ll"]:
            out("[%s] ★这一发没触发（lastLaunch=null）｜cancelCD=%s disarm=%s "
                "sl.pdx=%s sl.pdy=%s" % (A.tag, S["cancelCD"], S["disarm"], S["pdx"], S["pdy"]))
            if S["cancelCD"] > 0:
                out("[%s]   ⇒ 走了**取消支路**（bug② 的严格 `dx>0` 门）；"
                    "先查拉开量是不是落在 0 附近（见文件头「为什么 --dx 默认不是 0」）。" % A.tag)

        try:
            tl = pg.evaluate(TL_JS, A.frames) or []
        except Exception as e:                                   # noqa: BLE001
            out("[%s] ★时间线采样失败 ⇒ INCONCLUSIVE：%s" % (A.tag, e))
            out("[%s] VERDICT: INCONCLUSIVE" % A.tag)
            finish(0)

        out("[%s] 时间线（只留状态变化点）：" % A.tag)
        for r in tl:
            out("[%s]   %-6s %-9s shots=%-3s rest=%-5s still=%-6s |v|=%-6s stT=%s" %
                (A.tag, r["t"], r["mode"], r["n"],
                 "-" if r["rest"] is None else ("T" if r["rest"] else "F"),
                 "-" if r["still"] is None else r["still"],
                 "-" if r["sp"] is None else r["sp"],
                 "-" if r["stT"] is None else r["stT"]))

        rest_first = next((r["t"] for r in tl if r["rest"]), None)
        cleared = next((r["t"] for r in tl if r["n"] == 0), None)
        play_first = next((r["t"] for r in tl if r["mode"] == "play" and r["t"] > 0.05), None)
        out("[%s] 三时刻：rest 首现=%s ｜ shots 清空=%s ｜ 回 play=%s" %
            (A.tag, rest_first, cleared, play_first))

        h1 = rest_first is not None and rest_first <= 6.0
        h2 = (rest_first is not None and cleared is not None
              and 0 <= (cleared - rest_first) <= (rT + A.tol))
        h3 = (cleared is not None and play_first is not None and play_first > cleared)
        h4 = play_first is not None and play_first <= 12.0
        out("[%s] H1 残弹能停演=%s ｜ H2 %ss 内爆开消失=%s ｜ ★H3 交权晚于消失=%s ｜ H4 确实交权=%s" %
            (A.tag, h1, rT, h2, h3, h4))
        if errs:
            out("[%s] errors = %s" % (A.tag, errs[:3]))
        else:
            out("[%s] errors = 无" % A.tag)

        bad = [n for n, ok in (("H1", h1), ("H2", h2), ("H3", h3), ("H4", h4)) if not ok]
        verdict(not bad, ",".join(bad))


if __name__ == "__main__":
    main()
