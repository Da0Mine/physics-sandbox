# -*- coding: utf-8 -*-
"""_harness.py —— 验收/探针脚本的共享 Playwright 夹具（R63b 收尾时抽取）。

背景：到 R63b 为止 52 套脚本各自复制了同一批夹具（file:// URL 拼接 / chk /
dock_center / drag_letter / grab_pt / drag_rel / 开浏览器 + pageerror 收集），
每轮新验收都要抄一遍。本模块把它们收敛到一处。

适用约定：**只要求新脚本使用**；存量 51 套保持原样不动 —— 它们是时序敏感的
（见 _reg_all.sh 头部 RETRY POLICY 与 RULES #38），成批重构的风险远大于收益，
且重构后必须重跑全量回归才可信。新脚本接入后，先单跑自己确认 ALL_OK: True，
再纳入 _reg_all.sh（verdict 正则认「XXX_ALL_OK: True」这一行）。

用法：
    from _harness import Suite, dock_center, drag_letter, grab_pt, drag_rel

    s = Suite(viewport=(1400, 900))
    with s:
        pg = s.page
        pg.goto(s.url); pg.wait_for_timeout(900)
        ...  # SETUP / LINK / 真鼠标操作，与原脚本一致
        s.chk("1a 某断言", cond, "实测 %.2f" % x)
        s.chk("9a 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
    print("MY_ALL_OK:", not s.failed)
"""
import os
from playwright.sync_api import sync_playwright


def file_url(name="index.html"):
    """项目内 html 的 file:// URL（Windows 反斜杠安全）。"""
    return "file:///" + os.path.abspath(name).replace("\\", "/")


# ★★R131-63：**无头 Chromium 的幽灵触摸**（本轮回归 11 红里 3~4 套的真正根因，先量后改见下）。
#
# 现象：凡是用 `#panel .char` 的 `getBoundingClientRect()` 求「面板字母中心」的探针，
#   取回来的坐标 y **全是负数**，鼠标等于点在浏览器窗口外 ⇒ 拖不出任何字母 ⇒ 假红。
#   `_diag_r181.py` 实测：面板 rect = [960, −269, 216, 266]、v = [1021, −208]、k = [971, −58]。
#
# 根因（`_diag_r182.py` 一次 evaluate 取全链）：
#   headless Chromium 报 `navigator.maxTouchPoints == 10`（**默认 launch 就如此**），
#   产品的 `isTouchDevice()` 只看 `('ontouchstart' in window) || (maxTouchPoints>0) || msMaxTouchPoints>0`
#   ⇒ 返回 true ⇒ `uiTouch()` 真 ⇒ `applyUIModeClasses()` 给 body 挂 `touch-ui touch-panel-folded`
#   ⇒ CSS `body.touch-ui.touch-panel-folded #panel{transform:translateY(-110%)}`
#   ⇒ 216×266 的面板整体升到视口上方（−110% × 266 ≈ −292，与 24−292.6 = −268.6 吻合）。
#   注意 `('ontouchstart' in window)` 实测为 **False**，`msMaxTouchPoints` 是 **undefined**
#   —— 是的，只有 maxTouchPoints 这一条在误判。
#
# 已实测「不能」靠浏览器开关关掉它（`_diag_r183.py` 四组变体全失败）：
#   default / `has_touch=False` / `--touch-events=disabled` / `--disable-touch-events`
#   —— 四种下 `maxTouchPoints` 都仍然是 10。所以只能在页面里覆写这个 getter。
#   `_diag_r185.py` 验证：覆写后 `uiTouch()==False`、body class 为空、
#   面板 rect 回到 **[1160, 24, ...]**（视口内）、`v` 在 [1171, 85]，真鼠标能把字母拖出来。
#
# 纪律说明：这**不是**绕过产品缺陷。桌面浏览器（用户的实际使用环境）`maxTouchPoints` 就是 0，
#   无头报 10 才是环境异常。覆写 = 让夹具**忠实地模拟桌面浏览器**。
#   要测触屏版的套件请传 `desktop=False`（保留原样，body 会挂 touch-ui）。
#
# ★★R136 补充（2026-10-08）：覆写 `maxTouchPoints=0` **不再**等于「面板初始展开」——
#   用户拍板「电脑版也默认收起」后**两版初始都收起**（折叠类与 `touch-ui` 解耦）。所以
#   凡是要按屏幕坐标去点/拖面板字母的夹具，都要显式 `ensure_panel_open(pg)`
#   （`dock_center` 已内置；自己量 `.char` rect 的脚本要自己调）。
_DESKTOP_INIT = """
Object.defineProperty(navigator,'maxTouchPoints',{get:function(){return 0},configurable:true});
Object.defineProperty(navigator,'msMaxTouchPoints',{get:function(){return 0},configurable:true});
"""


class Suite:
    """一个无头 Chromium 会话：开页、收集 pageerror、chk 计数，with 退出自动关浏览器。

    - s.page           Playwright Page（viewport 可配）
    - s.url            file_url("index.html")
    - s.chk(name,cond,info)   断言并打印 OK/FAIL，失败计入 s.failed
    - s.pageerrors     全程收集的 JS 异常字符串（断言「无异常」用它）
    - s.failed         失败断言名单；末尾 print("XXX_ALL_OK:", not s.failed)
    - desktop=True     默认把 `navigator.maxTouchPoints` 覆写成 0（见上方 ★★R131-63 说明）。
                       只有真的要测**触屏版 UI** 时传 False。
    """

    def __init__(self, viewport=(1400, 900), html="index.html", desktop=True):
        self.viewport = viewport
        self.url = file_url(html)
        self.desktop = desktop
        self.failed = []
        self.skipped = []
        self.pageerrors = []
        self.page = None
        self._pw = None
        self._br = None

    def __enter__(self):
        self._pw = sync_playwright().start()
        self._br = self._pw.chromium.launch()
        self.page = self._br.new_page(
            viewport={"width": self.viewport[0], "height": self.viewport[1]})
        if self.desktop:
            # 必须在 goto 之前挂：init script 对**后续导航**生效
            self.page.add_init_script(_DESKTOP_INIT)
        self.page.on("pageerror", lambda e: self.pageerrors.append(str(e)))
        return self

    def __exit__(self, exc_type, exc, tb):
        try:
            self._br.close()
        finally:
            self._pw.stop()
        return False

    def chk(self, name, cond, info=""):
        print(("  OK   " if cond else "  FAIL ") + name + (("  " + info) if info else ""))
        if not cond:
            self.failed.append(name)

    def skip(self, name, why):
        """**大声**跳过一组：只用于「该基线还没有这个产品能力」这种**已知前置缺失**，
        绝不能拿来包住异常（那就是 R80 那个「静默跳过 = 永远不跑」的老坑）。
        计进 s.skipped，不计进 s.failed —— 但收尾必须整行打印出来，不许悄悄咽掉。"""
        print("  SKIP " + name + "  （%s）" % why)
        self.skipped.append(name)

    def skip_report(self):
        """收尾打印被跳过的组。返回一句话摘要（没有跳过时返回「无」）。"""
        if not self.skipped:
            return "无"
        print("\n" + "!" * 90)
        print("!! 本次运行有 %d 处 SKIP —— **pass 数不含这些组**，别把「全绿」读成「全覆盖」：" % len(self.skipped))
        for n in self.skipped:
            print("!!   · " + n)
        print("!" * 90)
        return "%d 处（%s）" % (len(self.skipped), "；".join(self.skipped[:4]))


# ---------------------------------------------------------------- 交互夹具

def ensure_panel_open(pg, timeout_ms=1500):
    """把右上角符号面板**展开** —— 返回「面板确实回到视口内」。

    ★★R136 起（用户：「把电脑版的右上角托盘折叠事件改成和手机版一样」→ 拍板「电脑版也
      默认收起」）**两版初始都收起**，与 R131-63 时期「桌面版初始就是展开的」前提相反。
    凡是要**用真实鼠标**去点/拖 `#panel .char`（屏幕坐标）的夹具，都必须先把「面板在
    视口内」这个前提显式做出来：折叠态下 `getBoundingClientRect()` 的 y 是负的
    （面板 `translateY(-110%)` 升到视口上方），鼠标点在窗口外 ⇒ 静默假红。
    做法 = 走产品自己的把手（元素级 `.click()`，不依赖命中测试；幂等，已展开则立刻返回）；
    然后**轮询**到面板真的回到视口内（`#panel` 的 `rect.top > 0`）—— 不靠固定 sleep 猜
    0.3s 的过渡有没有跑完（`_rig` 的手泵 rAF 下过渡时序不可假定）。
    ★只做「让测量前提成立」，不改产品折叠语义；本函数**绝不抛异常**（探针纪律）。"""
    try:
        folded = pg.evaluate("()=>document.body.classList.contains('touch-panel-folded')")
        if folded:
            pg.evaluate("()=>{var t=document.getElementById('panelToggle');if(t)t.click();}")
        waited = 0
        while waited <= timeout_ms:
            st = pg.evaluate(
                "()=>{var b=document.body,p=document.getElementById('panel');"
                "return {f:b.classList.contains('touch-panel-folded'),"
                "top:p?p.getBoundingClientRect().top:null};}")
            if (not st.get("f")) and st.get("top") is not None and st["top"] > 0:
                return True
            pg.wait_for_timeout(60)
            waited += 60
        return False
    except Exception:
        return False


def dock_center(pg, ch):
    """侧栏 dock 里字符 ch 的屏幕中心坐标（拖字母上画布用）。找不到返回 None。
    ★R136 起自动先展开面板（见 `ensure_panel_open`）—— 折叠态下面板在视口上方，
      这里量到的坐标会落在窗口外。"""
    ensure_panel_open(pg)
    return pg.evaluate(
        "(ch)=>{var es=document.querySelectorAll('#panel .char');"
        "for(var i=0;i<es.length;i++){if(es[i].textContent===ch){"
        "var r=es[i].getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];}}"
        "return null;}", ch)


def drag_letter(pg, ch, tx, ty):
    """把侧栏里的字符 ch 真鼠标拖到画布 (tx,ty)。
    页面刚加载时字母还在 dock 里、bodies 里没有 —— 要测「字母刚体」分支必须先拖上来。"""
    p = dock_center(pg, ch)
    if p is None:
        return False
    pg.mouse.move(p[0], p[1]); pg.mouse.down()
    pg.mouse.move((p[0] + tx) / 2, (p[1] + ty) / 2, steps=8)
    pg.mouse.move(tx, ty, steps=8); pg.wait_for_timeout(40); pg.mouse.up()
    pg.wait_for_timeout(1200)     # 自由字母带拖拽速度会滑一段才停 —— 必须等它安定
    return True


def grab_pt_A(pg):
    """window.__A 左边缘中点 —— W 体只能沿墨线抓取（nearInk），这是唯一保证命中的点。
    前提：SETUP 里把被拖的宿主存进了 window.__A。"""
    return pg.evaluate("()=>[window.__A.x-window.__A.hw,window.__A.y]")


def drag_rel(pg, dx, dy, ms=600):
    """从 window.__A 左边缘中点按下，相对拖 (dx,dy)，历时 ms 毫秒后松手。
    纪律（L024/L025）：pointerdown 必须落在墨线上，从方块中心按下去是抓空的。"""
    x0, y0 = grab_pt_A(pg)
    steps = max(4, min(30, int(ms / 16)))
    pg.mouse.move(x0, y0); pg.wait_for_timeout(60)
    pg.mouse.down(); pg.wait_for_timeout(40)
    for i in range(1, steps + 1):
        t = i / steps
        pg.mouse.move(x0 + dx * t, y0 + dy * t)
        pg.wait_for_timeout(max(1, int(ms / steps)))
    pg.wait_for_timeout(250); pg.mouse.up(); pg.wait_for_timeout(600)
