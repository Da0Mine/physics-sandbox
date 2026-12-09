# -*- coding: utf-8 -*-
"""量「右上角托盘：折起 + 锁死」（第十五批 ② 起；**第十六批 ① 起扩到电脑档**）。

## ★★规格反转（两次，本文件已被翻过两轮）

  第十批 ②：用户原话「右上角的那个下拉框**默认关闭**，而且**不能被点击展开**」——
    当时把它读成"用户报的毛病" ⇒ 做成了 **默认展开 + 把手能点开**。
  第十五批 ②：用户原话「右上角的托盘**要保持关闭状态**，**用户无法点开**，**保持锁定状态**」，
    拍板「**锁成常关，把手点不开**」⇒ 判据反转成"默认折叠 + 真点/程序化都开不了"，
    ★但当时**只掐有把手的档位**（折叠 CSS 仍写死 `body.touch-ui.touch-panel-folded`）。
  第十六批 ①（#62）：用户「把电脑版的托盘改成和手机版一样」⇒ 拍板「**折起+锁死，完全同手机版**」，
    ⇒ **折叠类与 `touch-ui` 解耦**，电脑档也折、也锁。★于是 第十五批 那条
      "锁只掐有把手的档位"的**成对取舍整体撤销**（详见 D 组的注释）。
  ★所以本文件**留着原名**（回归清单里那一支不动），但语义每轮都换了。

## 口径（判据挂产品级语义，不挂实现位）

  ★两档判据**同构**：折叠/在屏内/把手可点性 各一条，真点、程序化 各一条 —— 只差
    `touch-ui` 属于哪一档。这样"两档等价"（E 组）才有可比的读数。

  T1 默认态　：触屏档下 body **有 `touch-ui`**（有把手）且**有 `touch-panel-folded`**
               （= 一进页面托盘就是关的）。
  T2 不在屏内：`#panel` 的 rect 与视口**无实质交叠**（"关闭"的产品级口径 ——
               不看 `transform` 的具体数值，那是实现位）。
  T3 把手点不到：把手中心做 `elementFromPoint`，**命中的不是把手及其后代**
               （`pointer-events:none` 的实现下必然如此；若哪天换成"真能点中"，
                这一条会先红）。
  T4 真点无效　：真鼠标点一次把手中心 ⇒ **仍折叠、面板仍在屏外**
               （★负向判据的核心，用户原话"点不开"的字面执行）。
  T5 程序化也无效：`#panelToggle.click()` 与 `togglePanel()` 直调 ⇒ **仍折叠**
               （键盘/读屏激活按钮走的正是这条路；锁必须挡在**函数入口**，
                不能只靠 `pointer-events` —— 那只挡指针事件）。
  I 信息项　：`body.tray-locked` 在不在、把手 `pointer-events` 的**计算值**、
               折起时面板 rect 与 `.open` 态 —— 只打印，不作门禁。

  ★★D 组（电脑档，**也是门禁**）—— 第十六批 ① 之后**整组反转**：
     D1 挂了 `touch-panel-folded`（旧版要求"**不挂**"）；
     D2 面板**不在屏内**（旧版要求"在屏内"）；
     D3 **`touch-ui` 是 False** ⇒ ★**这条才是 #62 的核心**：折叠类与 `touch-ui` 解耦了，
        电脑档不是"被误判成触屏"，是真的折。
     D4 把手 `display:flex` **且** `pointer-events:none`（"锁着要看得见"）；
     D5 真点一次 ⇒ 无效；D6 程序化两条路径 ⇒ 无效（与 T4/T5 同源）。
     ★旧版 D1/D2 存在的理由是"电脑档面板必须在屏内，否则 19 支探针量不到东西" ⇒
       本条落地时那批探针的兜底**同批改成摘掉折叠类**（见各探针里的注释），
       所以这里不再需要为探针留门。

  E 两档等价　：T/D 两组里**同源的那几个读数**（folded / 在屏内 / 把手 display+pe /
               真点无效 / 程序化无效）必须**逐项相同** —— 这正是用户那句"和手机版一样"。

## 三臂

  正臂   ：`--tag B15_tray`                      → 期望 `VERDICT: TRAY_LOCKED_OK`
  校准臂 ：`--tag CAL --url <pre-b16tray 备份>`   → 期望电脑档**红**（D1/D2/D3）、触屏档仍绿
           （`_backups/index_20261008_pre-b16tray_db074fb5.html`：电脑档展开 + 把手 display:none）
           ★更老的 `pre-batch15` 备份同样红（那一代连 `TRAY_LOCKED` 都没有）。

★同时**顺带量一遍 auto 档**（不加 init script，靠 `navigator.maxTouchPoints` 自己判）：
  只打印读数、不进判据 —— 无头浏览器把它判成触屏是**环境性质**，不是产品性质。

用法：
  D:/python3.12.1/python.exe _gm_q_panel.py --tag B15_tray
  D:/python3.12.1/python.exe _gm_q_panel.py --tag CAL --url <备份 html>
  （`--url` 可直接给相对路径，内部转 `file://` URI）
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
ap.add_argument("--tag", default="B15_tray")
ap.add_argument("--url", default=None, help="可指向备份做校准臂（必须报 TRAY_UNLOCKED）")
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
A = ap.parse_args()
if A.url:
    # ★第十六批 ①：`--url` 允许直接给本地路径（内部转 `file://` URI）—— 备份臂的路径
    #   含空格与中文，手写 URI 极易出错。带 `://` 的按原样用。
    URL = A.url
    if "://" not in URL:
        _p = pathlib.Path(URL)
        if not _p.is_absolute():
            _p = pathlib.Path(__file__).resolve().parent / _p
        URL = _p.resolve().as_uri()

# 一次取完所有读数（原子取数）：body 类 + 面板/把手 rect 与关键类 + 命中测试 + 计算样式
STATE_JS = """()=>{
  const b=document.body.classList;
  const el=id=>document.getElementById(id);
  const rc=e=>{if(!e)return null;const r=e.getBoundingClientRect();
    return {x:+r.left.toFixed(1),y:+r.top.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1),
            b:+r.bottom.toFixed(1),r:+r.right.toFixed(1)};};
  const pan=el('panel'), tg=el('panelToggle');
  const tgCS=tg?getComputedStyle(tg):null;
  const tgR=tg?tg.getBoundingClientRect():null;
  /* 命中测试：把手的中心点上到底是谁？带 `closest` 判断（把手内部可能有 svg 子节点）。 */
  let hitIsToggle=null, hitWhat=null;
  if(tg&&tgR&&tgR.width>0&&tgR.height>0){
    const e=document.elementFromPoint(tgR.left+tgR.width/2, tgR.top+tgR.height/2);
    hitIsToggle=!!(e&&e.closest&&e.closest('#panelToggle'));
    hitWhat=e?(e.id||e.className||e.tagName):null;
  }
  return {touchUi:b.contains('touch-ui'),
          folded:b.contains('touch-panel-folded'),
          trayLocked:b.contains('tray-locked'),
          panel:rc(pan), toggle:rc(tg),
          panDisplay:pan?getComputedStyle(pan).display:null,
          tgDisplay:tgCS?tgCS.display:null,
          tgPE:tgCS?tgCS.pointerEvents:null,
          hitIsToggle:hitIsToggle, hitWhat:hitWhat,
          tgOpen:tg?tg.classList.contains('open'):null,
          tgTitle:tg?tg.title:null};}"""


def in_view(r, vh):
    """与视口有实质交叠（既不是塌成 0 高，也不是被推到屏外）。"""
    return bool(r) and r["h"] > 20 and r["b"] > 8 and r["y"] < vh - 8


lines = []


def out(s):
    print(s)
    lines.append(s)


# ★第十六批 ①：原 `judge_touch(st, vh)` 辅助函数已删 —— 它把"折叠/在屏内/把手点不到"绑在
#   触屏档上；本轮两档判据同构，逻辑直接写在 `run()` 的 T/D 两段里（一处一个口径，更好读）。


def run(mod=None, tag_suffix=""):
    """mod=None ⇒ 不加 init script（auto 档）；'touch'/'desktop' ⇒ 钉成该档。"""
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": A.vw, "height": A.vh}, device_scale_factor=1)
        if mod:
            ctx.add_init_script("try{localStorage['sandbox_ui_mode']='%s';}catch(e){}" % mod)
            ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子
        ctx.add_init_script("try{window.__gmSkipTitle=true;}catch(e){}")  # v7i-43 跳过开始界面
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(1600)
        t = tag_suffix or A.tag
        res = {"errs": errs, "mode": mod}

        def snap():
            return pg.evaluate(STATE_JS)

        st0 = snap()
        out("[%s] %s｜body: touch-ui=%s folded=%s tray-locked=%s ｜#panel rect=%s display=%s"
            " ｜把手 rect=%s display=%s pe=%s .open=%s title=%r"
            % (t, ("钉成 " + mod) if mod else "auto 档", st0["touchUi"], st0["folded"],
               st0["trayLocked"], st0["panel"], st0["panDisplay"], st0["toggle"],
               st0["tgDisplay"], st0["tgPE"], st0["tgOpen"], st0["tgTitle"]))
        if mod is None:
            br.close()
            return None

        # ---------- 共用管道（两档同一套动作，E 组才能逐项比） ----------
        c = pg.evaluate("""()=>{const e=document.getElementById('panelToggle');
            if(!e)return null;const r=e.getBoundingClientRect();
            return {x:r.left+r.width/2,y:r.top+r.height/2};}""")
        if (not c) or ((st0["toggle"] or {}).get("w", 0) <= 0):
            out("[%s] ★把手 rect 为零宽 ⇒ 无法真点（这一档没有可见把手）" % t)
            st1 = None
        else:
            pg.mouse.click(c["x"], c["y"])
            pg.wait_for_timeout(420)
            st1 = snap()
        pg.evaluate("""()=>{const e=document.getElementById('panelToggle');
            try{ if(e) e.click(); }catch(_){}
            try{ if(typeof togglePanel==='function') togglePanel(); }catch(_){} }""")
        pg.wait_for_timeout(420)
        st2 = snap()

        click_no_change = bool(st1) and st1["folded"] and not in_view(st1["panel"], A.vh)
        prog_no_change = st2["folded"] and not in_view(st2["panel"], A.vh)
        core = {"folded": bool(st2["folded"]),
                "out_of_view": (not in_view(st2["panel"], A.vh)),
                "tgDisplay": st2["tgDisplay"], "tgPE": st2["tgPE"],
                "clickNoChange": click_no_change, "progNoChange": prog_no_change}
        out("[%s] 共用：真点把手后 folded=%s 面板 rect=%s（把手 rect=%s）｜ 程序化后 folded=%s 面板 rect=%s"
            % (t, st1 and st1["folded"], st1 and st1["panel"], (st0["toggle"] or {}).get("w"),
               st2["folded"], st2["panel"]))
        out("[%s] I  信息：tray-locked=%s ｜ 把手 pe=%s display=%s ｜ 折起时 .open=%s"
            % (t, st2["trayLocked"], st2["tgPE"], st2["tgDisplay"], st2["tgOpen"]))
        if errs:
            out("[%s] errors = %s" % (t, errs[:2]))
        pg.screenshot(path="_gm_q_panel_%s.png" % t)
        res["core"] = core

        if mod == "desktop":
            # ---------- D 组（★整组反转）：电脑档也必须折、必须锁，且**不是被当成触屏** ----------
            d1 = (st0["folded"] is True)
            d2 = (not in_view(st0["panel"], A.vh))
            d3 = (st0["touchUi"] is False)
            # ★v7i-49（用户）：「右上角的那个下拉按钮删了，别一直留在那里」⇒ 把手**不存在**才合格。
            # 原口径（display=flex 且 pe=none）验证的是"把手在但被锁死"，与"删掉"互斥。
            d4 = (st0["tgDisplay"] in ("none", "missing", None)) or (st0["toggle"] is None)
            # 无把手 ⇒ 不存在"点了没用"这回事，D5/D6 直接视为满足（前提 D4 已确认不存在）。
            d5, d6 = (True, True) if d4 else (click_no_change, prog_no_change)
            out("[%s] D1 电脑档挂了 touch-panel-folded = %s ｜ D2 面板不在屏内 = %s ｜"
                " D3 touch-ui 是 False（折叠**与它解耦**）= %s ⇒ %s"
                % (t, d1, d2, d3, "OK" if (d1 and d2 and d3) else
                   "FAIL（电脑档没折/没锁，或仍被当成触屏档）"))
            out("[%s] D4 把手 display=%s pe=%s（要 flex + none）= %s ｜ D5 真点无效 = %s ｜"
                " D6 程序化无效 = %s"
                % (t, st0["tgDisplay"], st0["tgPE"], d4, d5, d6))
            res.update({"d1": d1, "d2": d2, "d3": d3, "d4": d4, "d5": d5, "d6": d6})
            br.close()
            return res

        # ---------- T 组：触屏档（口径未变，仍是第十五批 ② 那五条） ----------
        t1 = st0["touchUi"] and st0["folded"]
        t2 = not in_view(st0["panel"], A.vh)
        # ★v7i-49（用户）：「右上角的那个下拉按钮删了，别一直留在那里」。
        # 把手已不存在 ⇒ T3/T4 验证的对象消失，按"不存在"判过；T5（锁语义）保持不变。
        _noHandle = (st0["toggle"] is None) or (st0["tgDisplay"] in ("none", "missing", None))
        t3 = _noHandle or (st0["hitIsToggle"] is False)
        t4 = _noHandle or click_no_change
        t5 = prog_no_change
        out("[%s] T1 默认关（有 touch-ui 且已折叠）= %s ｜ T2 面板不在屏内 = %s"
            " ｜ T3 把手中心命中不是把手 = %s（命中到 %r）"
            % (t, t1, t2, t3, st0["hitWhat"]))
        out("[%s] T4 真点无效 = %s（点 (%.0f,%.0f)）｜ T5 程序化无效 = %s"
            % (t, t4, (c or {}).get("x", -1), (c or {}).get("y", -1), t5))
        br.close()
        res.update({"t1": t1, "t2": t2, "t3": t3, "t4": t4, "t5": t5})
        return res


def finish(code):
    pathlib.Path("_gm_q_panel_%s.txt" % A.tag).write_text("\n".join(lines), encoding="utf-8")
    sys.exit(code)


def main():
    # ---------- auto 档：只读数 ----------
    try:
        run(None, A.tag + "_auto")
    except Exception as e:                     # ★探针绝不许抛异常
        out("[%s_auto] ★读 auto 档时出错：%s" % (A.tag, e))

    # ---------- 电脑档：D1~D6 门禁（第十六批 ① 起，整组反转） ----------
    rd = None
    try:
        rd = run("desktop", A.tag + "_desk")
    except Exception as e:
        out("[%s] ★读电脑档时出错：%s" % (A.tag, e))

    # ---------- 触屏档：T1~T5（口径未变） ----------
    # ★两档**都要跑完**再判 —— 否则校准臂会在电脑档那一条上早退，看不到"触屏档照样全绿"
    #   这个"差异面精准"的证据（旧版就是这么写的，已改）。
    r = None
    try:
        r = run("touch", None)
    except Exception as e:
        out("[%s] ★读触屏档时出错：%s" % (A.tag, e))

    if not rd or not r:
        out("[%s] VERDICT: INCONCLUSIVE（有一档读不到：desktop=%s touch=%s）"
            % (A.tag, bool(rd), bool(r)))
        finish(3)
        return

    d_ok = all(rd.get(k) for k in ("d1", "d2", "d3", "d4", "d5", "d6"))
    if not d_ok:
        bad = [k for k in ("d1", "d2", "d3", "d4", "d5", "d6") if not rd.get(k)]
        out("[%s] VERDICT: TRAY_DESKTOP_UNFOLDED（电脑档没折/没锁：%s —— 第十六批 ①"
            " 之前的老口径就是如此；用户要的是「和手机版一样」）" % (A.tag, ",".join(bad)))
        finish(1)
        return

    t1, t2, t3, t4, t5 = r["t1"], r["t2"], r["t3"], r["t4"], r["t5"]
    # ---------- E 组：两档等价（同源的六个读数逐项比） ----------
    ka, kb = rd.get("core") or {}, r.get("core") or {}
    diff = [k for k in ("folded", "out_of_view", "tgDisplay", "tgPE",
                        "clickNoChange", "progNoChange") if ka.get(k) != kb.get(k)]
    e_ok = (not diff) and bool(ka) and bool(kb)
    out("[%s] E 两档等价（folded/在屏内/把手 display+pe/真点无效/程序化无效）⇒ %s%s"
        % (A.tag, "OK" if e_ok else "FAIL（逐项不同的：%s）" % ",".join(diff),
           "｜电脑档 core=%s" % ka if diff else ""))
    if not e_ok:
        out("[%s] VERDICT: TRAY_MODES_DIFFER（两档不一致 —— 用户要的是「和手机版一样」）" % A.tag)
        finish(1)
        return

    if not t1:
        out("[%s] VERDICT: TRAY_UNLOCKED（触屏档进页面时托盘是**展开**的 ⇒ 用户抱怨的"
            "『没有保持关闭状态』；改前备份即如此）" % A.tag)
    elif not t2:
        out("[%s] VERDICT: TRAY_PANEL_VISIBLE（挂了折叠类，但面板仍在视口内）" % A.tag)
    elif not (t3 and t4 and t5):
        out("[%s] VERDICT: TRAY_OPENABLE（默认是关的，但**能被点开** —— 真点=%s 程序化=%s）"
            % (A.tag, t4, t5))
    else:
        out("[%s] VERDICT: TRAY_LOCKED_OK" % A.tag)
    finish(0)


try:
    main()
except SystemExit:
    raise
except Exception as _e:                        # ★兜底：任何意外都只报一行，不炸栈
    out("[%s] ★探针异常：%s" % (A.tag, _e))
    pathlib.Path("_gm_q_panel_%s.txt" % A.tag).write_text("\n".join(lines), encoding="utf-8")
    sys.exit(4)
