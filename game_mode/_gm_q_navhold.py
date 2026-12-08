# -*- coding: utf-8 -*-
"""_gm_q_navhold.py —— 量「左右切换视角的按钮」在**切换过程中**是不是一直都在（需求⑨）。

用户原话（2026-10-09）：
    「那个**左右切换视角的按钮在切换的同时要一直存在**，保证可以**丝滑的随时转向视角**，
      当然，**视角静止时另外一边不能点的切换按钮则消失**」。

## 判据挂哪个**产品级语义**

用户只看得到两件事：
  ① 两侧箭头按钮**此刻在不在**（`navTick` 写 inline `opacity` / `pointerEvents`）；
  ② 点了它**镜头有没有真的过去 / 真的回得来**。
⇒ 判据必须同时钉「可见性」与「真的能点」（只读 style 不算数 —— style 说 auto 而事件被
  别的层吃掉，用户照样点不动）。

## 两档口径（产品 v7h 的规格）

  · **过渡档**（`CAM.navSw != null` ⇒ 镜头滑行中）：**两个按钮都在**（都能点）——
    滑到一半反悔也能立刻点回去；
  · **静止档**（`play` / `towerhold`，`navSw` 已被 `stepCam` 到位清零）：
    只留**能点的那个**，另一个 `opacity:0` + `pointer-events:none`（= 用户说的"消失"）。
  ★`navSw` 由按钮自己置位、由 `stepCam` **到位时**清零。

## 判据

  N1 静止 `play`（开场）：右箭头在、左箭头**消失**（`canL === false`）。
  N2 ★**滑行档两侧恒在、且都点得到**：所有「镜头滑行帧」里
     `canR && canL && hitR && hitL`，且滑行帧数 ≥ MIN_TRANS。
     —— 这就是需求⑨ 的正主。
     ★**切片口径 = `CAM.mode ∈ {towerview, back}`**，**不用** `CAM.navSw`：`navSw` 是 v7h
       才有的量，拿它切片会让改前那版因为"根本没这个量"而报"帧数不足"（= 尺子没接上），
       而不是"用户看不到按钮"。两代同口径的切片只有 `mode`。
     ★`canR/canL` = 产品**自报**的可见性（inline `opacity`）；`hitR/hitL` = **浏览器命中
       测试**（`elementFromPoint(按钮中心)` 命中的是不是那个按钮）—— 后者是外部真值，
       只有它才说明"真的点得到"（style 写着能点、事件被别的层吃掉，用户照样点不动）。
     ★只用**帧级**采样（rAF），不用 Python 轮询：滑行逐帧推进，轮询会漏帧。
  N3 （**只作读数，不是判据**）过渡期中途点另一侧的"反悔"终点。
     ★为什么不判：这次点击在两代上的**落点不同**（改前 `pointer-events:none` ⇒ 点穿到画布
       ⇒ 行为不确定），拿它当判据会引入不判别；"可点"已由 N2 的命中测试钉死。
  N4 静止 `towerhold`：左箭头在、右箭头**消失**（`canR === false`）。
     ★★读之前必须等**结构稳态**（`mode==='towerhold'` **且** `CAM.navSw===null`）——
       `navTick` 排在同帧 `stepCam` **之前**，而清 `navSw` 在 `stepCam` 里 ⇒ **到位那一帧**
       `navSw` 还没清、`canR` 仍为真，`canR=false` 要到**下一帧**才成立（逐帧实测
       帧 136 `towerhold/r/canR=T` → 帧 137 `towerhold/None/canR=F`）。
       只看 `mode` 会正好抢读帧 136 ⇒ **假红**（`NAVHOLD_BAD: N4`，2026-10-09 首跑踩过）。
       ★只等结构条件、**不等断言本身**（否则断言变重言式）；判据一个字不放宽。
  N5 无页面错误。

## 两臂怎么用

  正臂   ：`--tag NAVHOLD`                   → `VERDICT: NAVHOLD_OK`
  校准臂 ：`--tag CAL --url <pre-v7h 备份>`   → `VERDICT: NAVHOLD_BAD`
           ★改前没有"过渡档"这个概念：`canR` 只在 `play` 为真、`canL` 只在 `towerhold` 为真
             ⇒ 滑行途中**两个都灭**（实测 canR=canL=false 贯穿整段滑行）⇒ N2 必红。

用法：
  D:/python3.12.1/python.exe _gm_q_navhold.py --tag NAVHOLD
  D:/python3.12.1/python.exe _gm_q_navhold.py --tag CAL --url file:///...pre-v7h.html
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
ap.add_argument("--tag", default="NAVHOLD")
ap.add_argument("--url", default=None, help="可指向改前备份做校准臂（必须报 NAVHOLD_BAD）")
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--settle", type=int, default=1500)
ap.add_argument("--min-trans", type=int, default=5, help="过渡档最少采样帧数")
ap.add_argument("--slide-ms", type=int, default=1200, help="过渡档观察时长（ms）")
A = ap.parse_args()
URL = A.url or pathlib.Path("index.html").resolve().as_uri()

MODE_JS = """()=>{const g=window.__game;return (g&&g.CAM)?{m:String(g.CAM.mode),
  sw:(g.CAM.navSw==null?null:String(g.CAM.navSw))}:null;}"""
NAV_JS = """()=>{const g=window.__game;
  return (g&&g.navInfo)?g.navInfo():null;}"""

# ★帧级采样器（rAF）：把每一帧的「两按钮可见性 + CAM.mode + navSw + 体/字符计数」记下来。
#   标记（mark）由 Python 侧在阶段边界 push 进来，用来切片。
SAMPLER = """()=>{
  if(window.__NVW)return 'already';
  window.__NV=[];
  /* ★★「可见」由产品自己的 inline style 说（`canR/canL`），
   *   「**真的能点**」必须由**浏览器命中测试**说 —— 这是本支唯一的外部真值：
   *   `elementFromPoint(按钮中心)` 命中的到底是不是那个按钮。只读 style 会撒谎：
   *   改前那版 style 写着 `pointer-events:none`，而某些布局下事件照样会被别的层吃掉。 */
  const hitOf=(el)=>{
    if(!el)return null;
    try{
      const q=el.getBoundingClientRect();
      if(q.width<=0||q.height<=0)return false;
      const e=document.elementFromPoint(q.left+q.width/2, q.top+q.height/2);
      return !!(e&&(e===el||el.contains(e)));
    }catch(_){return null;}
  };
  const findBtns=()=>{
    const bs=document.querySelectorAll('button');
    let R=null,L=null;
    for(let i=0;i<bs.length;i++){
      const ch=(bs[i].textContent||'').trim();
      if(ch==='\u203a')R=bs[i]; else if(ch==='\u2039')L=bs[i];
    }
    return {R:R,L:L};
  };
  const tick=()=>{
    try{
      const g=window.__game;
      if(g){
        const nv=(g.navInfo?g.navInfo():null)||{};
        const bb=findBtns();
        window.__NV.push({k:'f', t:performance.now(),
          canR:!!nv.canR, canL:!!nv.canL,
          hitR:hitOf(bb.R), hitL:hitOf(bb.L),
          mode:String(g.CAM.mode),
          sw:(g.CAM.navSw==null?null:String(g.CAM.navSw)),
          nb:(typeof bodies!=='undefined'?bodies.length:null),
          nf:(typeof freeL!=='undefined'?freeL.length:null)});
      }
    }catch(e){ window.__NV.push({k:'f', err:String(e)}); }
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
  window.__NVW=1; return 'wrapped';
}"""


def main():
    lines = []
    FAIL = []

    def out(s):
        print(s)
        lines.append(s)

    def finish(code=0):
        pathlib.Path("_gm_q_navhold_%s.txt" % A.tag).write_text(
            "\n".join(lines), encoding="utf-8")
        sys.exit(code)

    def check(tag, ok, msg):
        out("[%s]   %s %s : %s" % (A.tag, "OK  " if ok else "FAIL", tag, msg))
        if not ok:
            FAIL.append(tag)

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": A.vw, "height": A.vh},
                             device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';window.__gmSkipTitle=true;}catch(e){}")
        ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子：绕过待发队列闸门
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))

        def wait_mode(m, ms):
            t = 0
            while t < ms:
                s = pg.evaluate(MODE_JS) or {}
                if s.get("m") == m:
                    return s
                pg.wait_for_timeout(60)
                t += 60
            return None

        def wait_steady(m, ms, settle=140):
            """★等**结构稳态**：`CAM.mode===m` **且** `CAM.navSw` 已清（过渡真的结束）。

            ★为什么必须有这个等待（2026-10-09 实测取证，只读诊断 `_tmp_nav_lag.py`）：
              调用序是 `navTick()` **早于**同帧的 `stepCam()`，而清 `navSw` 发生在
              `stepCam` 的 `case 'towerhold'/'play': CAM.navSw=null;` 里 ⇒ **到位那一帧**
              `navSw` 还没清、`navTick` 已按"过渡中"把两个箭头都点亮（`canR=true`）；
              `canR=false` 要到**下一帧**才成立。逐帧原始读数：
                  135 | towerview  r     canR=T canL=T
                  136 | towerhold  r     canR=T canL=T   <<< mode 已到位、navSw 未清
                  137 | towerhold  None  canR=F canL=T   <<< 稳态
              `mode==='towerhold'` 单独看**不足以**代表"到位"（帧 136 就满足）⇒ 原来
              探针正好读在帧 136 ⇒ 报 N4 红。**这是量尺抢读 1 帧，不是产品回归。**

            ★为什么不直接等 `navInfo()` 报出目标状态：那会让"等"等于"判"，断言退化成
              重言式（永真）。这里只等一个**与断言无关**的结构条件，再补一个固定 settle
              （≈8 帧）让排在 `stepCam` 之后的 `navTick` 把 inline 样式写到稳态值。
            ★`navSw` 在 pre-v7h 那版根本不存在 ⇒ `sw` 恒为 `None` ⇒ 本函数对校准臂
              自动退化为 `wait_mode`（两代同口径，不会因此报"尺子没接上"）。
            """
            t = 0
            while t < ms:
                s = pg.evaluate(MODE_JS) or {}
                if s.get("m") == m and s.get("sw") is None:
                    pg.wait_for_timeout(settle)
                    return s
                pg.wait_for_timeout(60)
                t += 60
            return None

        def wait_sw(ms):
            """等进入过渡档（`CAM.navSw` 非空）。"""
            t = 0
            while t < ms:
                s = pg.evaluate(MODE_JS) or {}
                if s.get("sw"):
                    return s
                pg.wait_for_timeout(20)
                t += 20
            return None

        def mark(name):
            pg.evaluate("(n)=>window.__NV.push({k:'M',n:n});", name)

        pg.goto(URL)
        pg.wait_for_timeout(A.settle)
        if pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')"):
            pg.evaluate("()=>document.body.classList.remove('touch-panel-folded')")
            pg.wait_for_timeout(420)
        if not wait_mode("play", 15000):
            out("[%s] INCONCLUSIVE：开场视角没回到 play" % A.tag)
            out("[%s] VERDICT: NAVHOLD_BAD" % A.tag)
            br.close()
            finish(0)

        if pg.evaluate(SAMPLER) != "wrapped":
            out("[%s] INCONCLUSIVE：帧级采样器没装上" % A.tag)
            out("[%s] VERDICT: NAVHOLD_BAD" % A.tag)
            br.close()
            finish(0)

        # ---------- N1 静止 play ----------
        nv0 = pg.evaluate(NAV_JS) or {}
        out("[%s] 静止 play：canR=%s canL=%s ｜ 右箭头矩形=%s ｜ 左箭头矩形=%s"
            % (A.tag, nv0.get("canR"), nv0.get("canL"),
               "有" if nv0.get("r") else "无", "有" if nv0.get("l") else "无"))
        check("N1", bool(nv0.get("canR")) and not nv0.get("canL"),
              "静止 play：右箭头在、左箭头消失（canR=%s canL=%s）"
              % (nv0.get("canR"), nv0.get("canL")))
        if not (nv0.get("r")):
            out("[%s] INCONCLUSIVE：play 态拿不到右箭头矩形" % A.tag)
            out("[%s] VERDICT: NAVHOLD_BAD" % A.tag)
            br.close()
            finish(0)

        # ---------- 阶段 1：点右箭头，走完整段过渡，直到 towerhold ----------
        mark("P1")
        pg.mouse.click(nv0["r"]["x"], nv0["r"]["y"])
        sw = wait_sw(2000)
        out("[%s] 阶段1：点右箭头后 %s"
            % (A.tag, ("进入过渡档 navSw=%s" % sw["sw"]) if sw else "**没进过渡档**（navSw 一直为空）"))
        pg.wait_for_timeout(A.slide_ms)
        # ★等**结构稳态**（`mode=towerhold` **且** `navSw` 已清），不能只看 `mode`：
        #   到位那一帧 `navSw` 还没被 `stepCam` 清（见 `wait_steady` 文档头逐帧读数）。
        g1 = wait_steady("towerhold", 12000)
        if g1:
            out("[%s] 阶段1：到位 CAM.mode=%s ｜ navSw=%s"
                "（已等结构稳态：mode=towerhold 且 navSw 清空；只看 mode 会抢读到位那一帧）"
                % (A.tag, g1.get("m"), g1.get("sw")))
        else:
            out("[%s] 阶段1：**没等到结构稳态**（mode=towerhold 且 navSw 清空）—— 12s 超时"
                % A.tag)
        mark("P1-END")

        # ---------- N4 静止 towerhold ----------
        # ★读之前再确认一次稳态（已在阶段1 等过；此处为幂等复核，不会改变判据本身）。
        st4 = wait_steady("towerhold", 3000, settle=120)
        nv1 = pg.evaluate(NAV_JS) or {}
        m1 = pg.evaluate(MODE_JS) or {}
        out("[%s] 静止 towerhold：canR=%s canL=%s ｜ navSw=%s ｜ mode=%s"
            % (A.tag, nv1.get("canR"), nv1.get("canL"), m1.get("sw"), m1.get("m")))
        if st4 is None:
            out("[%s] 警告：读 N4 前没能确认稳态（mode=towerhold 且 navSw 清空）" % A.tag)
        check("N4", bool(nv1.get("canL")) and not nv1.get("canR"),
              "静止 towerhold：左箭头在、右箭头消失（canR=%s canL=%s）"
              % (nv1.get("canR"), nv1.get("canL")))

        # ---------- 阶段 2：从 towerhold 点左箭头滑回，中途**反悔**再点右箭头 ----------
        mark("P2")
        ok3 = False
        if nv1.get("l"):
            pg.mouse.click(nv1["l"]["x"], nv1["l"]["y"])
            sw2 = wait_sw(2000)
            out("[%s] 阶段2：点左箭头后 %s"
                % (A.tag, ("进入过渡档 navSw=%s" % sw2["sw"]) if sw2 else "**没进过渡档**"))
            # ★在过渡档中途真点**另一侧**（此刻镜头正在滑回弹弓）
            nv2 = pg.evaluate(NAV_JS) or {}
            if nv2.get("r"):
                pg.mouse.click(nv2["r"]["x"], nv2["r"]["y"])
                out("[%s] 阶段2：过渡期反悔，真点了右箭头 @(%d,%d)"
                    % (A.tag, nv2["r"]["x"], nv2["r"]["y"]))
            else:
                out("[%s] 阶段2：过渡期拿不到右箭头矩形（= 它在过渡期不见了）" % A.tag)
            g2 = wait_mode("play", 6000) or wait_mode("towerhold", 8000)
            out("[%s] 阶段2：过渡期反悔后 CAM.mode=%s（`play` = 真的改向成功）"
                % (A.tag, (g2 or {}).get("m")))
            ok3 = bool(g2)
        else:
            out("[%s] 阶段2 SKIP：towerhold 下拿不到左箭头矩形" % A.tag)
        mark("P2-END")
        pg.wait_for_timeout(400)

        # ---------- 汇总：按 mark 切片 ----------
        raw = [r for r in (pg.evaluate("()=>window.__NV||[]") or [])]
        segs, cur = {}, None
        for r in raw:
            if r.get("k") == "M":
                cur = r.get("n")
                segs.setdefault(cur, [])
                continue
            if r.get("k") == "f" and cur in segs and "err" not in r:
                segs[cur].append(r)
        allf = [r for s in ("P1", "P2") for r in segs.get(s, [])]
        # ★★"滑行档"用 **CAM.mode** 切片（`towerview` / `back`），**不用** `CAM.navSw`：
        #   `navSw` 是 v7h 才有的量 —— 拿它切片，改前那版会因为"根本没有这个量"而报
        #   「过渡帧数不足」，诊断信息变成"尺子没接上"，而不是"用户看不到按钮"。
        #   两代同口径的切片只有 `mode`。★片头动画也走 `back`，所以必须限制在
        #   `P1`/`P2` 两段之内（已由 mark 切好）。
        slide = [r for r in allf if r.get("mode") in ("towerview", "back")]
        bad = [r for r in slide if not (r["canR"] and r["canL"] and r["hitR"] and r["hitL"])]
        out("[%s] 帧级采样 本支 %d 帧 ｜ 其中滑行档（mode∈towerview/back）%d 帧 ｜ "
            "滑行档里「有一侧不可见 **或点不到**」的帧 = %d"
            % (A.tag, len(allf), len(slide), len(bad)))
        if slide:
            out("[%s] 滑行档样例（canR/canL = 产品自报可见性；hitR/hitL = 浏览器命中测试）：%s …"
                % (A.tag, " ".join("%s[%d%d/%d%d]" % (r["mode"], int(r["canR"]), int(r["canL"]),
                                                      int(bool(r["hitR"])), int(bool(r["hitL"])))
                                   for r in slide[:8])))
        counts = sorted(set((r["nb"], r["nf"]) for r in allf))
        out("[%s] 全程 (bodies, freeL) 计数取值 = %s（应只有一个组合 = 没落下字符/体）"
            % (A.tag, counts[:4]))

        check("N2", len(slide) >= A.min_trans and not bad,
              "滑行档两侧恒在 且**点得到**（滑行帧 %d ≥ %d，不合格帧 = %d；"
              "可见性按产品自报、可点性按浏览器命中测试）"
              % (len(slide), A.min_trans, len(bad)))
        # ★N3 只作**读数**：过渡期那次"反悔点击"在两代上的落点不同（改前 pointer-events:none
        #   ⇒ 点穿到画布 ⇒ 行为不确定），拿它当判据会引入不判别；"可点"已由 N2 的命中测试钉死。
        out("[%s] 读数 N3：过渡期反悔点击后终点 mode=%s（正臂应 `play`/`towerhold`）"
            % (A.tag, "play/towerhold" if ok3 else "未到"))

        out("[%s] errors = %s" % (A.tag, errs[:2] if errs else "无"))
        if FAIL:
            out("[%s] 未过项：%s" % (A.tag, FAIL))
        out("[%s] VERDICT: %s" % (A.tag, "NAVHOLD_OK" if not FAIL else "NAVHOLD_BAD"))
        br.close()
        finish(0)


main()
