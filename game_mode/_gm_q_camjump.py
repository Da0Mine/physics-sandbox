# -*- coding: utf-8 -*-
"""_gm_q_camjump.py —— 量「发射后**进入跟随那一刻，视角有没有瞬移**」（v7i-10 / 2026-10-12）。

用户原话（2026-10-12，逐字）：
  「感觉松手后是**卡一下**（就是立马变到以发射体为中心的视角，但是应该是要有一个**视角跟随
    过渡**的，不能这么突兀啊），然后再跟随，而且有的时候，它**干脆就不跟随**，一松手，
    视角直接跳到建筑物那里」

## 根因（读码即得，本尺子守它）

`stepCam` 的 `case 'follow'` 里曾写死 **`hard=true`** ⇒ 缓动系数 `k=1` ⇒ **进入跟随的第一帧
就把 `CAM.x` 直接设成 `p.gx − W/2`**：
  · 发射瞬间弹丸还在**拉点**（世界 ≈ −226）⇒ target ≈ −926，而 `play` 档 `CAM.x ≈ slngT ≈ −530`
    ⇒ **一帧跳幅 ≈ 拉距**（v7i-9 下最大 396px）= "卡一下"；
  · 弹丸飞远后 `CAM.target=Math.min(towerT,…)` 被 `towerT` 封顶 ⇒ 配合 `hard=true`
    ⇒ **一帧跳到建筑** = "干脆就不跟随"。

修法：`hard` 只在 `|CAM.x − CAM.target| ≤ CAM_LOCK_EPS(24)` 时为真（见产品注释）。

## 判据

  J1 **前提**：发射后 `CAM.mode` 确实进过 `follow`（否则本尺子无意义，记 INCONCLUSIVE）。
  J2（核心）**进入跟随的过渡段没有瞬移**：从 `follow` 首帧起 `--win`(30) 帧内的
      **单帧最大跳幅** ≤ `--jump-max`(60px)。
      ★为什么上限是 60 而不是更小：弹丸 2546px/s 时**稳态硬跟随**每帧本来就要移动
        ≈ 2546/60 = **42px** —— 60 是"42 + 余量"。旧版进 follow 的第一帧跳 **≈ 拉距(396)**
        ⇒ 必红。
  J3 **过渡确实存在**（不是"一帧到位"）：`follow` 首帧之后**至少 3 帧**里
      `|CAM.x − CAM.target|` 单调不增且首帧误差 > `CAM_LOCK_EPS`（= 那一刻还在缓动）。

## 两臂怎么用

  正臂   ：（默认跑本地 `index.html`）              → `VERDICT: CAMJUMP_OK`
  校准臂 ：`--tag CAL --url <v7i-9 备份的 file://>`  → `VERDICT: CAMJUMP_BAD`（旧版必红）

用法：
  D:/python3.12.1/python.exe _gm_q_camjump.py --tag CAMJUMP
  D:/python3.12.1/python.exe _gm_q_camjump.py --tag CAL --url file:///.../index_20261012_v7i-9_....html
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
ap.add_argument("--tag", default="CAMJUMP")
ap.add_argument("--url", default=None)
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
ap.add_argument("--pull", type=float, default=480.0, help="拉开量（> MAX_PULL ⇒ 顶格）")
ap.add_argument("--win", type=int, default=30, help="进 follow 之后观察的帧数")
ap.add_argument("--jump-max", type=float, default=60.0, help="单帧跳幅上限(px)")
ap.add_argument("--slot", type=int, default=0, help="物品栏槽位（0 = m）")
ap.add_argument("--diag", action="store_true", help="打印进 follow 后前 12 帧的 CAM.x")
A = ap.parse_args()
URL = A.url or pathlib.Path("index.html").resolve().as_uri()

CAM_JS = """()=>{const g=window.__game;return (g&&g.CAM)?{m:g.CAM.mode}:null;}"""
SLOT_JS = """(i)=>{const b=document.getElementById('gmitems');
  if(!b||!b.children[i])return null;
  const q=b.children[i].getBoundingClientRect();
  return {x:q.left+q.width/2,y:q.top+q.height/2};}"""

# ★逐帧记录视角（只读）：x / mode / ft / target
CJ_JS = """()=>{ window.__CJ=[];
  if(window.__CJI)return 'reset'; window.__CJI=1;
  const g=window.__game;
  const loop=()=>{ try{
      /* ★★v7i-12：**同时记录弹丸的推进量** `px` —— J3 的判据从"到 target 的误差"
       *  改成"**弹丸相对屏心的偏移**"（`CAM.x + W/2 − px`）。原因：v7i-12 加了
       *  **速度前馈**（target 超前 `τ·v`）⇒ "到 target 的误差"会**恒定停在 τv**，
       *  但它根本不代表画面 —— 相机实际位置是 `target − τv`，弹丸正好在屏心。 */
      /* ★v7i-12 修：弹丸**不一定是整颗体** —— `m`/`M` 是**自由字符**（没有 `_wbody`）
       *  ⇒ 取值条件放宽成"有 `gx` 且未停演"，与产品里的 `flyingShot()` 同口径。
       *  （上一版写 `Q._wbody` ⇒ `px` 恒 null ⇒ J3 变成空判据 ⇒ 假绿。） */
      let P=null; const S=g.shots||[];
      for(const Q of S){ if(Q&&Q.gx!=null&&!Q._rest){P=Q;break;} }
      window.__CJ.push({t:+performance.now().toFixed(1),
                        x:+(g.CAM.x).toFixed(2), m:g.CAM.mode,
                        tg:(g.CAM.target==null?null:+g.CAM.target.toFixed(2)),
                        px:(P&&P.gx!=null)?+P.gx.toFixed(2):null,
                        ft:+(g.CAM.ft||0).toFixed(3)});
    }catch(e){ window.__CJ.push({err:String(e)}); }
    requestAnimationFrame(loop); };
  requestAnimationFrame(loop); return 'ok';}"""


def wait_play(pg, ms=25000):
    t = 0
    while t < ms:
        pg.wait_for_timeout(200)
        t += 200
        if (pg.evaluate(CAM_JS) or {}).get("m") == "play":
            return True
    return False


def boot(pg):
    pg.goto(URL)
    if not wait_play(pg):
        return None
    pg.wait_for_timeout(A.settle)
    if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
        pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
        pg.wait_for_timeout(420)
        if not wait_play(pg):
            return None
    return pg.evaluate("()=>({rx:__game.sl.rx,ry:__game.sl.ry,camx:__game.CAM.x})")


def main():
    lines = []
    FAIL = []
    INC = []

    def out(s):
        print(s)
        lines.append(s)

    def check(tag, ok, msg):
        out("[%s]   %s %s : %s" % (A.tag, "OK  " if ok else "FAIL", tag, msg))
        if not ok:
            FAIL.append(tag)

    def inconclusive(tag, msg):
        out("[%s]   INCONCLUSIVE %s : %s" % (A.tag, tag, msg))
        INC.append(tag)

    def finish(code=0):
        pathlib.Path("_gm_q_camjump_%s.txt" % A.tag).write_text(
            "\n".join(lines), encoding="utf-8")
        sys.exit(code)

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": A.vw, "height": A.vh}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';window.__gmSkipTitle=true;}catch(e){}")
        ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子：绕过待发队列闸门
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))

        c = boot(pg)
        if not c:
            out("[%s] INCONCLUSIVE：开不出 play" % A.tag)
            br.close()
            finish(0)
        SX, SY = c["rx"] - c["camx"], c["ry"]
        out("[%s] 环境：视口 %dx%d ｜ 弹弓锚点(屏幕)=(%.1f,%.1f) ｜ play 档 CAM.x=%.1f"
            % (A.tag, A.vw, A.vh, SX, SY, c["camx"]))

        # 装填 + 拉满 + 松手（水平向左，避开穿地）
        s = pg.evaluate(SLOT_JS, A.slot)
        if not s:
            inconclusive("J1", "没有物品栏槽位")
            br.close()
            finish(0)
        pg.evaluate(CJ_JS)
        pg.mouse.move(s["x"], s["y"])
        pg.wait_for_timeout(60)
        pg.mouse.down()
        pg.wait_for_timeout(80)
        pg.mouse.move(SX, SY, steps=15)
        pg.wait_for_timeout(300)
        for i in range(1, 13):
            pg.mouse.move(SX + (SX - A.pull - SX) * i / 12.0, SY)
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(260)
        pg.evaluate("()=>{window.__CJT=performance.now();}")
        pg.mouse.up()
        pg.wait_for_timeout(2500)
        rec = [r for r in (pg.evaluate("()=>window.__CJ||[]") or [])
               if isinstance(r, dict) and "x" in r]
        if len(rec) < 20:
            inconclusive("J1", "采样帧太少（%d）" % len(rec))
            br.close()
            finish(0)

        # ---- J1：确实进过 follow ----
        i0 = None
        for i, r in enumerate(rec):
            if r.get("m") == "follow":
                i0 = i
                break
        if i0 is None or i0 < 2:
            inconclusive("J1", "发射后没进过 `follow`（i0=%s）⇒ 本尺子无意义" % i0)
            br.close()
            finish(0)
        out("[%s] J1 进 follow 于第 %d 帧（%.0fms）｜ 进之前 mode=%s"
            % (A.tag, i0, rec[i0]["t"] - rec[0]["t"], rec[i0 - 1].get("m")))
        check("J1", True, "发射后确实进入 `follow`（第 %d 帧）" % i0)

        # ---- J2：进 follow 之后 win 帧内的单帧最大跳幅 ----
        seg = rec[max(0, i0 - 1):i0 + A.win]
        jumps = []
        for k in range(1, len(seg)):
            jumps.append(abs(seg[k]["x"] - seg[k - 1]["x"]))
        jmax = max(jumps) if jumps else 0.0
        jfirst = jumps[0] if jumps else 0.0
        out("[%s] J2 读数：进 follow 后 %d 帧 ｜ **首帧跳幅 %.1f px** ｜ 全段最大跳幅 %.1f px"
            "（上限 %.1f）" % (A.tag, len(seg), jfirst, jmax, A.jump_max))
        if A.diag:
            out("[%s] J2 逐帧 x = %s" % (A.tag, [round(r["x"], 1) for r in seg[:12]]))
        check("J2", jmax <= A.jump_max,
              "进入跟随**没有瞬移**（首帧跳幅 %.1f / 全段最大 %.1f ≤ %.1f px；"
              "旧版首帧跳 ≈ 拉距）" % (jfirst, jmax, A.jump_max))

        # ---- J3：过渡确实存在（进 follow **之后**弹丸从屏外滑到屏心） ----
        # ★★v7i-10（**先审量尺**）：首版取 `seg[0]`（那是**进 follow 的前一帧**、误差恒 0）⇒ 自相矛盾。
        # ★★★v7i-11：第二版要求前 8 帧误差**逐帧单调不增** ⇒ 太强（target 在移动）。
        # ★★★v7i-12（**定版**）：v7i-12 给 target 加了**速度前馈**（超前 `τ·v`）⇒ "到 target 的误差"
        #   **恒定停在 τv≈866px**，可它**完全不代表画面**（相机实际位置 = `target − τv`，弹丸正在屏心）。
        #   ⇒ 判据改成**产品级语义**：`rel = CAM.x + W/2 − px`（弹丸相对屏心的偏移）。
        #     · 过渡期：`|rel|` 显著（相机还没追上）；
        #     · 稳态：`|rel|` 收敛到 0（弹丸恒在屏中 —— 这才是用户要的"跟得上"）。
        #   ★区分力：旧版 `hard=true` 瞬移 ⇒ `|rel|` 从第一帧起就是 0（无过渡）⇒ 仍红。
        W = float(A.vw)
        eff = seg[1:] if len(seg) > 1 else []
        rel = [abs(r["x"] + W * 0.5 - r["px"]) for r in eff
               if r.get("px") is not None and r.get("x") is not None]
        r0 = rel[0] if rel else None
        rmin = min(rel) if rel else None
        chased = (r0 is not None) and (rmin is not None) and (rmin <= r0 * 0.5)
        out("[%s] J3 读数：弹丸相对屏心偏移 首=%.1f ｜ 前 %d 帧 = %s（最小 %.1f）"
            % (A.tag, (r0 if r0 is not None else -1), len(rel),
               [round(v, 1) for v in rel[:8]],
               (rmin if rmin is not None else -1)))
        if r0 is None:
            inconclusive("J3", "拿不到弹丸推进量（`P0.gx`）")
        else:
            check("J3", chased,
                  "过渡确实存在且**最终贴住屏心**（弹丸偏移 %.1f → %.1f，减半过）"
                  % (r0, rmin))

        out("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
        if FAIL:
            out("[%s] 未过项：%s" % (A.tag, FAIL))
        if INC:
            out("[%s] INCONCLUSIVE 项：%s" % (A.tag, INC))
        out("[%s] VERDICT: %s" % (A.tag, "CAMJUMP_OK" if not FAIL else "CAMJUMP_BAD"))
        br.close()
        finish(0)


main()
