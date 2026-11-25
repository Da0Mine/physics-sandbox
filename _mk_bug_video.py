# -*- coding: utf-8 -*-
"""_mk_bug_video.py —— 把 `sandbox-rec` 录屏 JSON 的**逐帧状态**渲染成视频。

## 为什么是这个做法

录制（产品 17722 `recSnap`）每帧记的是**画面状态**（全部体的 x/y/vx/vy/角度/质量、
弹簧两端与锚定、自由字母），约 60fps。所以「录屏」本身就是一段**逐帧状态序列**，
把它一帧一帧重新搭出来再拍下来，就是**录制当时画面**的最忠实还原 ——
不依赖「事件回放」的命中率，也不依赖任何猜测。

## ★★R140：不再依赖复现台

用户 2026-10-09 逐字：「**bug 复现台以后不要了，可以删了，以后就输出视频文件就行了**」。
⇒ 复现台 `bug_repro.html` 退役，本工具改为**内存内自建页**（`build_page()`，**不落盘**）：
`index.html` 原字节 + 注入 `_repro_loader.js`。loader 里有现成的帧重建器
`SB.buildFrame(sc, frame)`（它吃的 `frame` 就是原始帧 `{bs, sp, fl}`），
本工具只是**逐帧喂它 + 拍画布**。

★自建页**故意只带 loader**：
  · **不带复现台 UI 层**（`_repro_ui.js`）—— 那套「选一条 → 搭一条」的交互本工具用不上；
  · **不带 `_repro_data.js`** —— `buildFrame(sc, frame)` 吃的是**外部传入的 sc/frame**
    （本工具直接读 `bug_reports/json/` 的原始帧），整条链**不经** `__REPRO_DATA`。
    实测：内联 3 MB 的 `__REPRO_DATA` 对本工具**零作用**，去掉后页面 4.6 MB → 1.5 MB。
  ⇒ 就绪判据随之改变：**不再等 `window.__rpReady`**（那是 UI 层设的），
    改等 `window.__repro.buildFrame` 就位。

## 抓帧方式（★量测选型，别再退回老路）

只拍 `#cv` 的 `toDataURL('image/jpeg')` **不可行**：纸色是 CSS 画在 `body` 上、`#cv` 自身
透明，丢 alpha ⇒ **全黑**；而且 `.char` 字母/公式/工具图标是 **DOM 层**，画布里根本没有。

所以走**整页截图、裁到画布矩形**（`clip = 0,0,meta.W,meta.H`），一次拿全 DOM 层。
视口设成 `meta.W×meta.H`：产品 UI 全是 `position:fixed` 按窗口定位，视口等于录屏尺寸时
工具条/dock 落在与当时**一致**的位置。

两条通道实测（同页同帧，产出**逐字节相同**）：
Playwright `pg.screenshot` **18.5 帧/s** ｜ CDP `Page.captureScreenshot` **30.1 帧/s** ⇒ **用 CDP**。

## ★★每帧必须等「绘制落地」再拍（R140 修，代价 = 帧率减半）

CDP 的 `Page.captureScreenshot` **不像** `pg.screenshot` 那样等到 rAF ⇒ 直接在 `evaluate`
返回后拍，有概率拍到**上一次合成**的结果。症状：**地线那一行**（恒 1461 px = 全画布
**0.1759%**）在两次运行之间**随机翻转**，而且**同一份页面自己连跑两遍就会抖**
（实测旧路 17/83 帧、新路 43/83 帧不同）—— 曾把这种抖动误判成「新管线改坏了画面」，
查了三轮才定位。**修法**：`JS_STEP` 返回 Promise，等**两个** rAF 再放行
（实测**单 rAF 不够**：仍 17/83 帧不同）。修完两条路各自两遍**逐字节一致**、
且两条路**互相逐字节一致**（83/83 与 378/378 两次复核）。

★代价：每帧多 ~2 帧等待（~33 ms@60Hz）⇒ 吞吐 **30 → 14.5 帧/s**，全量渲染时间翻倍。
**别为了快把它去掉** —— 去掉就回到不确定。

## 用法

    python _mk_bug_video.py 1791382860938                 # 一条（按原速）
    python _mk_bug_video.py 1791382860938 --fps-out 30    # 半速慢放（60 帧源 ⇒ 每帧显示 2 次）
    python _mk_bug_video.py 1791382860938 --max-frames 120 # 只渲前 120 帧（试片）
    python _mk_bug_video.py 1791382860938 --scale 0       # 不降采样，用原始画布尺寸
    python _mk_bug_video.py --list                        # 列出可渲的条与帧数
    python _mk_bug_video.py --all                         # 全部（耗时长，建议后台）
    python _mk_bug_video.py --all --skip-existing         # 断点续跑（已有 mp4 的跳过）

输出：`bug_videos/<short>.mp4` + `bug_videos/_index.json`（中间帧默认用完即删）

## 纪律

* `index.html` **只读**，本工具不碰产品；只读 `bug_reports/json/`。
* 自建页**在内存里现搭、不落盘**（`pg.set_content`）⇒ 不再需要 `bug_repro.html` 这个中间产物。
* 逐帧 `SB.buildFrame` 前 `SB.pause()`（`TIME_SCALE=0`）冻结物理，否则 Matter 会抢位姿。
* 产品的原生 UI（`#tools`/`#panel`）**保留**（录屏时用户屏幕上就有它们，位置要一致）。
  自建页已无复现台的 `#rpPanel`；`JS_PREP` 里那段屏蔽代码留作空转兜底。
"""
import base64
import io
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
# ★★R140：复现台退役（`bug_repro.html` 已移入 `backups/repro_removed_20261009/`）
#   ⇒ 页面**在内存里现搭**（`build_page()`，不落盘），只读下面两个源：
IDX = os.path.join(ROOT, "index.html")           # 产品（**只读**，一个字节都不改）
LOADER = os.path.join(ROOT, "_repro_loader.js")  # 场景注入器（帧重建器 SB.buildFrame 在这）
ANCHOR = "</body>"
JDIR = os.path.join(ROOT, "bug_reports", "json")
OUTD = os.path.join(ROOT, "bug_videos")
FRMD = os.path.join(OUTD, "_frames")

from playwright.sync_api import sync_playwright  # noqa: E402


# ---------------------------------------------------------------- 自建页

def build_page():
    """★R140：把「渲染录屏」要用的最小页面在**内存里**搭出来（不落盘）。

    构成 = `index.html` 原字节 + 注入一段 `_repro_loader.js`（锚点 = 最后一个 `</body>`）。
    **不带**复现台 UI 层（`_repro_ui.js`）、**不带** `_repro_data.js` —— 理由见本文件头 docstring。
    与当年 `_mk_bug_repro.py` 同一套注入手法（`newline=""` 读、只在末尾 `rindex` 处切一刀），
    区别只是**不写文件**、且少注入两块。
    """
    html = io.open(IDX, "r", encoding="utf-8", newline="").read()
    assert html.count(ANCHOR) >= 1, "index.html 里找不到 %s" % ANCHOR
    loader = io.open(LOADER, "r", encoding="utf-8", newline="").read()
    assert "__repro" in loader, "loader 文件格式不对（找不到 __repro）"
    assert "buildFrame" in loader, "loader 里没有 buildFrame，帧重建器不在？"

    block = ("\n<!-- ===== bug 录屏视频渲染：内部自建页（R140，不落盘） ===== -->\n"
             "<script id=\"rpLoader\">\n" + loader + "</script>\n")
    at = html.rindex(ANCHOR)
    out = html[:at] + block + html[at:]
    assert len(out) > len(html) + 10000, "注入块太小，可能读空了"
    return out


# ---------------------------------------------------------------- 数据

def list_scenes():
    """返回 [(short, 帧数, 时长s, 描述)]，按编号升序。"""
    rows = []
    for fn in os.listdir(JDIR):
        if not fn.endswith(".json"):
            continue
        p = os.path.join(JDIR, fn)
        try:
            d = json.load(io.open(p, encoding="utf-8"))
        except Exception:
            continue
        # ★2026-11-25：兼容**裸 rec** 结构（顶层就是 {v,kind,savedAt,meta,env,init,frames,events}，
        #   没有外层 {desc, rec}）—— 用户直接从产品导出的 rec_*.json 就是这种。
        rec = d.get("rec")
        if not isinstance(rec, dict):
            rec = d
        fr = rec.get("frames") or []
        # ★2026-11-25：「建议」提交走同一个回收站，但 rec 是**空帧**（用户说建议不用渲染）
        #   ⇒ 列场景时直接跳过，免得生成 0 帧的空视频或报错。
        if not fr:
            continue
        ts = [f.get("t") or 0 for f in fr]
        dur = ((ts[-1] - ts[0]) / 1000.0) if len(ts) > 1 else 0.0
        rows.append((fn.split("_")[0], len(fr), round(dur, 1), d.get("desc") or ""))
    rows.sort(key=lambda r: int(r[0]))
    return rows


def load_rec(short):
    fn = [x for x in os.listdir(JDIR) if x.startswith(short) and x.endswith(".json")]
    if not fn:
        raise SystemExit("找不到录屏 %s" % short)
    d = json.load(io.open(os.path.join(JDIR, fn[0]), encoding="utf-8"))
    # ★2026-11-25：兼容**裸 rec** 结构（顶层就是 {v,kind,savedAt,meta,env,init,frames,events}，
    #   没有外层 {desc, rec}）—— 用户直接从产品导出的 rec_*.json 就是这种。
    rec = d.get("rec")
    if not isinstance(rec, dict):
        rec = d
    return d.get("desc") or "", rec


# ---------------------------------------------------------------- 页内脚本

JS_PREP = r"""
(a) => {
  /* ★复现台的注入器只挂在 `window.__repro` 上（`var SB` 是 IIFE 内的局部名，
     全局取不到 —— 踩过 `ReferenceError: SB is not defined`）。这里补一个全局别名。 */
  window.SB = window.__repro;
  window.__REC = { meta: a.meta, frames: a.frames };
  /* ★★R143-t：**参数面板的回放计划**（每帧一项：null = 关着，{x,y} = 开着且目标点是 (x,y)）。
     由 `panel_plan()` 从录屏的 `events` 反推 —— 见那边长注释。 */
  window.__UIP = a.uip || [];
  /* ★每条视频开头都要清一次「面板目标体编号」缓存（跨条复用同一个页面 ⇒ 会串味） */
  window.__PIDX = null;
  /* ★★R143-t：在录屏记下的那个点**重演一次右键**，拿回产品自己认定的目标体。
     实现搬进 `_repro_loader.js` 的 `SB.ctxAt`（**一份实现**，诊断脚本 `_diag_r143t_panelframe.py`
     用同一个入口 ⇒ 不会出现"渲染器里修好了、探针里还是旧逻辑"这种假红/假绿）。 */
  window.__applyCtx = function (U) { return SB.ctxAt(U); };
  /* ★冻结物理：产品的 frame() 里 `var dt = dtReal*TIME_SCALE`，置 0 后 Matter 不再抢位姿 */
  SB.pause();
  try { SB.setUIMode('desktop'); } catch (e) {}
  /* ★★必须遮掉**复现台自己**那块面板（`#rpPanel`），否则会被拍进画面。
     产品的原生 UI（工具条 #tools / dock #panel）**要留着** —— 录屏时用户屏幕上就有它们，
     而且我们的视口尺寸就设成录屏的 `meta.W×meta.H`，所以它们的位置与当时**一致**。
     ★R140 起自建页**不带复现台 UI 层** ⇒ `#rpPanel` 根本不存在，这两行是**空转**；
       保留只为「万一以后又挂上 UI 层」时依旧正确（`if (rp)` 已兜住，不会抛）。 */
  var rp = document.getElementById('rpPanel');
  if (rp) rp.style.display = 'none';
  return { n: a.frames.length, hasRender: (typeof render === 'function') };
}
"""

# 单帧：搭状态 + 同步重绘 + **等绘制落地再放行**
JS_STEP = r"""
(k) => new Promise(function (res) {
  var R = window.__REC;
  SB.buildFrame({ meta: R.meta }, R.frames[k]);
  /* ★先同步字符层：`freeL` 里每个字母的 `wx/wy` 是 `syncGlyphs()` 写进去的，
     而下面「右键点落在字母上」那条支路要按坐标找最近的字母 ⇒ 必须先跑它。 */
  try { if (typeof syncGlyphs === 'function') syncGlyphs(); } catch (e) {}
  /* ★★R143-t：参数面板回放。
     为什么必须**每帧重做一遍**：`buildFrame` 每帧把 `bodies` 整批重建 ⇒ 上一帧的
     `paramBody` 指向一个**已经死掉的对象**，面板会显示上一帧的值或直接抛错。
     做法（全部走产品自己的入口，不复制任何几何/命中逻辑）：
       ① 把 `pointer` 摆到录屏里那次右键的坐标；
       ② 派发一次 `contextmenu` ⇒ 产品自己的命中链跑一遍，结果落在全局 `menuBody`；
       ③ `closeMenu()` 收掉菜单（画面里**不该**有菜单，用户那时点的是「参数」）；
       ④ `openParams(menuBody)` ⇒ 面板按**这一帧的体状态**现算，与你当时看到的一致。
     ★为什么不自己算命中：`cv` 的 contextmenu 里那段「线优先、内部兜底、再弹簧、再杆」
       是四层取舍的唯一真源（R143-l 起还加了实心内部）。照抄一遍必然走样。 */
  var U = window.__UIP && window.__UIP[k];
  try {
    if (U) {
      /* ★解析目标体**只做一次**，记住它的**录屏编号**（`SB.recIndexOf`），之后每帧按编号取。
         为什么不能每帧都靠命中测试：实测 `1792159017422` 11.5s 处杆长被改成 1px，
         右键命中链再也点不中它 ⇒ 面板会停在上一帧的旧值（显示 0.654 m，而杆已成一个点）。
         编号在整段录屏里稳定，命中只在"开面板那一刻"需要一次。 */
      if (window.__PIDX == null) {
        var _r0 = __applyCtx(U);
        window.__PIDX = _r0.idx;
      }
      var _B = null, _L = null;
      if (window.__PIDX >= 0 && SB.bodyByRec) {
        _B = SB.bodyByRec(window.__PIDX);
      } else {
        /* ★★字母宿主这条支路（实测 `1792157692342` / `1792157366474` 都是它）：
           用户是在**字母 `.char`** 上右键的 ⇒ 产品会 `promoteFreeLetter(d)` **现场造一个临时参数宿主**。
           那个体是"点击时才出生"的，**不在这一帧的录屏体表里**，也没有稳定的录屏编号
           ⇒ 按编号取不到。只能**每帧重新派发一次**（字母的 DOM 位置是固定的，不会像 1px 杆那样点不中）。 */
        var _r1 = __applyCtx(U);
        _B = _r1.B; _L = _r1.L;
      }
      if (_B && typeof openParams === 'function') openParams(_B, _L || null);
    } else if (typeof pbox !== 'undefined' && pbox) {
      pbox.classList.remove('on');
      window.__PIDX = null;          /* 关掉后再开，重新解析一次（用户可能换了体） */
    }
  } catch (e) {}
  /* buildFrame 只改数据，重绘要同步触发（产品的绘制入口是 render()/syncGlyphs()） */
  try { if (typeof syncGlyphs === 'function') syncGlyphs(); } catch (e) {}
  try { if (typeof render === 'function') render(); } catch (e) {}
  /* ★★R140 修的真问题：CDP 的 `Page.captureScreenshot` **不像** Playwright 的
     `pg.screenshot` 那样等你到 rAF ⇒ 直接在 evaluate 返回后拍，有概率拍到**上一次合成**
     的结果。实测症状：画面里**地线那一行**（恒 1461 px = 全画布 0.1759%）在两次运行之间
     随机翻转（旧路 17/83 帧、新路 43/83 帧不同），而且**旧路自己连跑两遍就会抖** ——
     曾把它误当成「新管线改坏了画面」查了半天。
     修法：本帧返回 Promise，等**两个** rAF（第 2 个 rAF 时首帧已完成合成）再放行。
     ★代价：每帧多 ~2 帧的等待（~33ms@60Hz）⇒ 吞吐从 ~30 帧/s 降到 **14.5 帧/s**（实测），别为快删掉。 */
  requestAnimationFrame(function () { requestAnimationFrame(function () { res(1); }); });
});
"""


# ---------------------------------------------------------------- 主流程

def panel_plan(rec, frames, todo):
    """从录屏的 `events` 反推「参数面板什么时候开着、对哪个点开的」，返回逐帧计划。

    ★★R143-t（用户：「录屏存的是画布上的物体，不存面板 DOM 状态……那这个老限制怎么解决」）：
      面板本身**不需要**新的录制数据 —— 它的内容真源是**物体状态**（`openParams(B)` 现算），
      我们只缺「什么时候、对哪个体开的」。而这两件事**已经记在 events 里**：
        · 右键菜单点「参数」 ⇒ `{"ty":"down","el":"DIV.menu-item","txt":"参数"}`
        · 关面板         ⇒ `{"ty":"down","el":"BUTTON#pclose.pclose"}`
      目标物体也不用记 —— 用**右键那一刻的指针坐标**（该事件之前最近一个**不在菜单上**的事件坐标），
      在回放时交给产品自己的命中链（`contextmenu` 那四层取舍）去找。
    ★**补不回来的**：用户逐字打进去的内容（`input` 事件只记了元素、没记 value）。
      那是录制器的缺口，已在 R143-t 一并补上（见产品 `recEv`）；老录屏的数据不存在，
      所以老视频里的输入框只会显示**回放那一帧的真实值**（也就是"输入完成后"的结果）。

    返回：[None | {"x":..,"y":..}] × todo（长度与帧数对齐）。
    """
    ev = rec.get("events") or []
    spans, cur, last_pt = [], None, None
    for e in ev:
        el = e.get("el") or ""
        # ★记录指针位置：**任何**带坐标的事件都算，但**要跳过菜单本身** ——
        #   第一版只认 `CANVAS#cv`：另两条录屏是在**字母 `.char`** 上右键的，压根没有 CANVAS 事件
        #   ⇒ 计划全空、面板一帧都没出现。
        #   第二版全收：结果「点参数」那一刻的坐标把指针带到了**菜单项**上（实测 555.6,722.5），
        #   而那一点下面什么都没有 ⇒ `menuBody` 为 null、面板还是不出来。
        #   ⇒ 跳过 `DIV.menu-item` / `DIV#menu*`，剩下的最后一点才是用户真正右键的那个东西。
        tag_el = el
        if ("menu-item" not in tag_el) and (not tag_el.startswith("DIV#menu")):
            if e.get("x") is not None and e.get("y") is not None:
                last_pt = (e["x"], e["y"])
        if e.get("ty") == "down" and "menu-item" in el and (e.get("txt") or "") == "参数":
            if last_pt:
                cur = {"t0": e.get("t") or 0, "t1": None, "x": last_pt[0], "y": last_pt[1]}
        elif e.get("ty") == "down" and "pclose" in el and cur:
            cur["t1"] = e.get("t") or 0
            spans.append(cur)
            cur = None
    if cur:
        spans.append(cur)
    if not spans:
        return [None] * todo
    uip = [None] * todo
    for k in range(todo):
        t = frames[k].get("t") or 0
        for sp in spans:
            if t >= sp["t0"] and (sp["t1"] is None or t < sp["t1"]):
                uip[k] = {"x": sp["x"], "y": sp["y"]}
                break
    return uip


def render_one(pg, cdp, short, desc, rec, max_frames=0, q=88, keep_frames=False,
               scale=0, fps_out=0):
    frames = rec.get("frames") or []
    meta = rec.get("meta") or {}
    cfg = rec.get("init") or {}
    if not frames:
        print("  !! %s 无帧（无录屏）" % short)
        return None

    # ★REC.init 是「录制起点完整快照」：同一体的物理语义字段（mem/mMul/wFrict/rad、
    #   W 体的**全量**顶点 ptsF）只在它里面。逐帧那串 pts 被降采样到 ≤24 点。
    #   buildFrame 第二参只吃单帧 ⇒ 把 init 的语义字段**补进每一帧**的同 i 体上。
    init_by_i = {}
    for b in (cfg.get("bs") or []):
        init_by_i[b.get("i")] = b
    if init_by_i:
        SEM = ("mem", "mMul", "muf", "rad", "nm", "shp", "ptsF", "cl")
        for f in frames:
            for b in (f.get("bs") or []):
                src = init_by_i.get(b.get("i"))
                if not src:
                    continue
                for k in SEM:
                    if k in src and k not in b:
                        b[k] = src[k]
                if src.get("ptsF") and not b.get("pts"):
                    b["pts"] = src["ptsF"]

    n = len(frames)
    todo = n if not max_frames else min(n, max_frames)

    # ★★R143-t：`fl`（自由字母）是**按需**写进帧的 —— 只有变化时才带这个键。
    #   实测 `1792157366474`：**3456 帧里只有 186 帧有 `fl`**（且带的时候一律非空）。
    #   而 `buildFrame` 只吃单帧 ⇒ **绝大多数帧上字母根本不存在**，
    #   视频里就只剩画布上的物体、看不见 m/g 这些字符（也正是"面板内容为空"的上游原因：
    #   字母不在，`paramDefForLetter` 拿不到对象）。
    #   ⇒ 按「沿用上一次见到的 `fl`」补齐（空列表不会被写进来，所以"删除"只能靠后面更短的列表表达）。
    _last_fl = None
    _nf = 0
    for f in frames[:todo]:
        if f.get("fl"):
            _last_fl = f["fl"]
        elif _last_fl is not None:
            f["fl"] = _last_fl
            _nf += 1
    if _nf:
        print("  补齐自由字母 `fl`：%d 帧（原本只在 %d 帧里带）" % (_nf, todo - _nf))
    ts = [f.get("t") or 0 for f in frames[:todo]]
    span = (ts[-1] - ts[0]) / 1000.0 if len(ts) > 1 else 0.0

    med_fps = 60.0
    if len(ts) > 2:
        dts = sorted(ts[i + 1] - ts[i] for i in range(len(ts) - 1))
        med = dts[len(dts) // 2]
        if med > 0:
            med_fps = 1000.0 / med

    # ★★「原速」= **成片时长 == 录制时长** ⇒ 必须用**平均**间隔（帧数/总时长），**不能**用中位间隔。
    #   录屏帧间隔本身有抖动（同一条里 60fps 与 85fps 混着），中位只反映「最常见的那个间隔」，
    #   成片会整体偏快或偏慢 —— 实测最近 30 条里 **7 条偏差 >2%**（最大 −25.6%：源 17.1s 的条
    #   成片只有 12.7s）；改均值后 **100 条实测偏差全 <0.1%**。中位只留作退化兜底。
    #   ★式子是 `fps = 帧数 / 时长`（**不是** `(帧数-1)/时长`）：成片时长 = 帧数/fps，
    #     n-1 那个写法自带 `+1/(n-1)` 的系统性偏长，n 大时看不见，**n=33 时就是 +3%**（踩过）。
    mean_fps = len(ts) / span if span > 0 else 0.0
    fps = mean_fps if 5.0 <= mean_fps <= 400.0 else med_fps
    fps = min(max(fps, 5.0), 400.0)           # 源帧率（= 录制当时的速度）
    fout = float(fps_out) if fps_out else fps  # 成片帧率：= 源帧率 ⇒ 原速；< 源帧率 ⇒ 慢放
    fout = min(max(fout, 5.0), 400.0)

    print("  帧数 %d（本次渲 %d）· meta %sx%s · 源 %.1f fps（中位口径 %.1f）· 出 %.1f fps "
          "· 源时长 %.2fs ⇒ 成片 %.2fs"
          % (n, todo, meta.get("W"), meta.get("H"), fps, med_fps, fout, span, todo / fout))

    W = int(meta.get("W") or 1280)
    H = int(meta.get("H") or 720)
    # ★★视口必须 = 录屏画布尺寸：产品的 UI 全是 `position:fixed` 按**窗口**定位，
    #   视口 = 录屏的 meta.W×meta.H ⇒ 工具条/面板落在与当时**一致**的位置上（拍进去才对）。
    pg.set_viewport_size({"width": max(W, 640), "height": max(H, 400)})

    # ★长边限幅（默认 1280，`--scale 0` = 原尺寸，永不放大）。
    #   抓帧时就用 `clip.scale` 让浏览器直接降采样 ⇒ 截图+编码的像素量一起降，吞吐更高。
    longside = max(W, H)
    cap = 1.0 if not scale else min(1.0, float(scale) / float(longside))
    ow, oh = int(round(W * cap)), int(round(H * cap))

    uip = panel_plan(rec, frames, todo)
    nopen = sum(1 for u in uip if u)
    if nopen:
        print("  参数面板回放：%d 帧开着面板（占 %.0f%%）" % (nopen, 100.0 * nopen / max(todo, 1)))
    r = pg.evaluate(JS_PREP, {"meta": meta, "frames": frames, "uip": uip})
    print("  注入帧完成：%s  hasRender=%s" % (r["n"], r["hasRender"]))

    # 先建一帧，确认画布/字符层就位
    pg.evaluate(JS_STEP, 0)
    probe = pg.evaluate(
        "()=>{var c=document.getElementById('cv');return {cw:c.width,ch:c.height,"
        "chars:document.querySelectorAll('.char').length,"
        "rp:!!document.getElementById('rpPanel')};}")
    print("  画布 %sx%s · .char 元素 %d · 自建页无复现台面板=%s"
          % (probe["cw"], probe["ch"], probe["chars"], not probe["rp"]))

    fdir = os.path.join(FRMD, short)
    if os.path.isdir(fdir):
        shutil.rmtree(fdir)
    os.makedirs(fdir, exist_ok=True)

    # ★CDP `Page.captureScreenshot` 比 Playwright `pg.screenshot` 快且产出逐字节相同。
    #   clip 用 CSS 像素；视口=deviceScaleFactor=1，故 1:1。scale<1 = 浏览器侧降采样。
    clip = {"x": 0, "y": 0, "width": W, "height": H, "scale": round(cap, 4)}
    shot = {"format": "jpeg", "quality": q, "clip": clip,
            "captureBeyondViewport": False}
    print("  成片尺寸 %dx%d（长边限 %s）" % (ow, oh, scale or "原尺寸"))
    t0 = time.time()
    nerr = 0
    nframe = 0
    for k in range(todo):
        try:
            pg.evaluate(JS_STEP, k)
            b64 = cdp.send("Page.captureScreenshot", shot)["data"]
            with open(os.path.join(fdir, "%05d.jpg" % k), "wb") as fh:
                fh.write(base64.b64decode(b64))
            nframe += 1
        except Exception as e:
            nerr += 1
            if nerr <= 3:
                print("      ! 帧%d: %s" % (k, str(e)[:110]))
        if k and k % 300 == 0:
            el = time.time() - t0
            print("      %5d/%d  %.1fs  (%.1f 帧/s)" % (k, todo, el, k / max(el, 1e-6)))

    el = time.time() - t0
    print("  渲染完成 %.1fs  (%.1f 帧/s)  拍成 %d 帧  失败 %d 帧"
          % (el, nframe / max(el, 1e-6), nframe, nerr))
    if nframe == 0:
        print("  !! 一帧都没拍到，放弃合成")
        return None

    out = os.path.join(OUTD, "%s.mp4" % short)
    # ★★慢放的正解：把**输入帧率**当成目标帧率（每帧自然多停留），而不是给输出挂 `-r`。
    #   `-r` 是重采样 ⇒ 60→30 会**丢一半帧**、时长不变（踩过：半速版反而只有 437 帧）。
    #   时长恒 = 帧数 / fout。
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-framerate", "%.4f" % fout, "-i", os.path.join(fdir, "%05d.jpg")]
    # ★★H.264 + yuv420p 要求**偶数**宽高。录屏画布高经常是奇数（1912x1075 等）⇒ 必挂
    #   （踩过：`Error while opening encoder ... width or height`）。无条件做一次偶数规整。
    cmd += ["-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-pix_fmt", "yuv420p", "-color_range", "tv",
            "-movflags", "+faststart", out]
    subprocess.check_call(cmd)
    sz = os.path.getsize(out)
    print("  写出 %s  (%.2f MB)" % (out, sz / 1048576.0))
    if not keep_frames:
        shutil.rmtree(fdir, ignore_errors=True)
    return {"short": short, "desc": desc, "frames": todo, "src_fps": fps,
            "med_fps": round(med_fps, 2),
            "out_fps": fout, "sec_src": round(span, 2), "sec": round(todo / fout, 2),
            "dev_pct": round((todo / fout - span) / span * 100, 2) if span > 0 else 0.0,
            "w": ow, "h": oh, "bytes": sz, "err": nerr}


def main():
    args = sys.argv[1:]
    if not args or args[0] == "--list":
        for short, n, dur, desc in list_scenes():
            print("%-16s 帧%-6d %5.1fs  %s" % (short, n, dur, desc[:40]))
        return

    # ★参数解析：带值的开关（--max-frames N / --q N / --scale N / --fps-out N）要把它的值
    #   一起吃掉，否则值会被当成「目标编号」或下一个开关（踩过：`--max-frames 60 --keep-frames`
    #   ⇒ `int('--keep-frames')` 崩）。
    VALUED = ("--max-frames", "--q", "--scale", "--fps-out")
    opts, ids, i = {}, [], 0
    while i < len(args):
        a = args[i]
        if a in VALUED:
            if i + 1 >= len(args):
                raise SystemExit("%s 缺值" % a)
            opts[a] = args[i + 1]
            i += 2
        elif a.startswith("--"):
            opts[a] = True
            i += 1
        else:
            ids.append(a)
            i += 1

    if opts.get("--all"):
        ids = [r[0] for r in list_scenes() if r[1] > 0]
    if not ids:
        raise SystemExit("没给编号。用法：python _mk_bug_video.py <编号...> [--max-frames N] [--all]")

    mf = int(opts.get("--max-frames") or 0)
    q = int(opts.get("--q") or 88)          # JPEG 质量 0~100
    keep = bool(opts.get("--keep-frames"))
    # 长边限幅，默认 1280；`--scale 0` = 原始画布尺寸
    scale = int(opts["--scale"]) if "--scale" in opts else 1280
    fps_out = float(opts.get("--fps-out") or 0)   # 0 = 原速；< 源帧率 ⇒ 慢放
    skip = bool(opts.get("--skip-existing"))

    os.makedirs(OUTD, exist_ok=True)
    os.makedirs(FRMD, exist_ok=True)
    if skip:
        before = len(ids)
        ids = [s for s in ids
               if not (os.path.isfile(os.path.join(OUTD, "%s.mp4" % s)) and not mf)]
        print("断点续跑：跳过已有 %d 条，剩 %d 条" % (before - len(ids), len(ids)))
    print("共 %d 条待渲（q=%d 长边限 %s fps_out=%s）" % (len(ids), q, scale or "原尺寸",
                                                    fps_out or "原速"))

    idxp = os.path.join(OUTD, "_index.json")
    done = []
    if os.path.isfile(idxp):
        try:
            done = json.load(io.open(idxp, encoding="utf-8")) or []
        except Exception:
            done = []
    seen = {d["short"] for d in done}

    # ★R140：页面在内存里现搭一次（整轮共用；`render_one` 只切视口/帧）。
    page = build_page()
    print("自建页 %.0f KB（index.html 原字节 + _repro_loader.js；不落盘、不含 UI 层与数据）"
          % (len(page.encode("utf-8")) / 1024.0))

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1600, "height": 1000})
        pg.set_default_timeout(600000)
        pg.on("pageerror", lambda e: None)
        # ★★R140：页面在内存里现搭（**不落盘**）。`set_content` 在 about:blank 里
        #   `document.write`；产品的 localStorage 用法**全部**裹在 try/catch 里
        #   （index.html 4332 / 4338 / 18309）⇒ opaque origin 下写失败也只是静默跳过，
        #   不影响渲染（`UI_MODE` 是内存变量，`setUIMode('desktop')` 照样生效）。
        pg.set_content(page, wait_until="domcontentloaded")
        # ★就绪判据 = loader 的帧重建器就位（**不再**等 UI 层设的 `__rpReady` —— UI 层已不带）。
        pg.wait_for_function("() => !!(window.__repro && window.__repro.buildFrame)",
                             timeout=120000)
        cdp = pg.context.new_cdp_session(pg)
        for i, short in enumerate(ids, 1):
            print("[%d/%d] %s" % (i, len(ids), short))
            try:
                desc, rec = load_rec(short)
            except SystemExit as e:
                print("  !! %s" % e)
                continue
            try:
                r = render_one(pg, cdp, short, desc, rec, max_frames=mf,
                               q=q, keep_frames=keep, scale=scale, fps_out=fps_out)
                if r:
                    done = [d for d in done if d["short"] != short] + [r]
                    json.dump(done, io.open(idxp, "w", encoding="utf-8"),
                              ensure_ascii=False, indent=1)
            except Exception as e:
                print("  !! 渲染异常：%s: %s" % (type(e).__name__, str(e)[:200]))
        br.close()

    done.sort(key=lambda d: int(d["short"]))
    json.dump(done, io.open(idxp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n==== 本轮完成，索引共 %d 条 ====" % len(done))
    for r in done:
        print("  %-16s %5d帧 %5.1fs %7.2fMB %s"
              % (r["short"], r["frames"], r["sec"], r["bytes"] / 1048576.0, r["desc"][:30]))
    print("VIDEO_DONE: True")


main()
