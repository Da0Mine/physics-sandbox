# -*- coding: utf-8 -*-
"""_verify_r139_e1.py —— R139-E① 守卫：黑洞在场 ⇒ 托盘**强制展开 + 把手锁死**。

用户 2026-10-09 需求（逐字）：
  「还增加一条，黑洞出现时，右上角托盘的下拉按钮无法点击，保持展开，黑洞消失后才能[点击]」
  拍板补充：「黑洞期间锁住托盘下拉，并且托盘没开启也要强制开启」
  ★★定性：这是**需求**，不是 bug —— 实现前产品里**完全没有**黑洞×托盘的联动逻辑
    （`#panelToggle` 的 click 处理里只有一句 `classList.toggle('touch-panel-folded')`）；
    这也是过去「四轮实验全未复现」的真正原因：不是没复现，是**功能不存在**。

━━ 实现（被本探针钉住的契约）━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
`syncTrayLock()`（每帧在 `frame()` 的**始终执行**段调用）+ `#panelToggle` click 里的 `if(trayLocked)return;`。
判据 = 「场上有没有**活着的**黑洞」= `b && !b.dead && b.bh && !b.bh.dead`
  —— 与产品**出生处门控**（`refresh()` 里 `if(_B2.bh&&!_B2.bh.dead&&!_B2.dead)`）**同一表达式**，不另造标志位。

━━ 为什么每帧判、而不是挂在黑洞的创建/销毁处 ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
黑洞的移除路径有 **4 条**（源码 `bh.dead=true` 全部落点，已逐条核对**同时**从 `bodies` 摘除）：
  11200 清屏/解体 · 11396 `killBody` · 12245 终局 suck 收洞 · 12339 `explodeBlackHole`（垃圾桶/双击）
逐个挂钩必漏；「场上还有没有活黑洞」本身才是唯一真源。

━━ 夹具口径（★如实交代，别当它是「真实坍缩」）━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
**合成 `B.bh`**（与产品自家黑洞探针 `_diag_r137/_diag_r138/_diag_r149/_diag_r168` 同款），
且**刻意不设 `mem`/`glyphs`**（留空 ⇒ 不触发 `refresh()` 的字形布局，实测零 pageerror）。
★为什么**不**走真实坍缩路径（试过，失败并留证）：真实链路要 `refresh()` 把 `2GM/c²` 塌成黑洞，
而 `refresh()` → `layoutField/tokenSeq` 需要**真实字形 DOM 节点**（`g.body`）；用裸对象造 `B.mem`
会在 `refresh()` 里抛 `Cannot set properties of null (setting 'body')`，并且残留体会**每帧**污染页面。
⇒ 本探针量的是「**锁逻辑** vs 『场上有没有活黑洞』这个状态」，不是「黑洞怎么产生的」（后者是既有产品行为，
`_diag_r132_10o_bhgate.py` 已单独守）。判据表达式与产品门控逐字相同 ⇒ 状态语义等价。

用法： D:/python3.12.1/python.exe _verify_r139_e1.py [index.html]
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
URL = "file:///" + os.path.abspath(HTML).replace("\\", "/")
VW, VH = 1400, 900
OK, FAILED = 0, []


def chk(name, cond, msg):
    global OK
    if cond:
        OK += 1; print("  OK   %s | %s" % (name, msg))
    else:
        FAILED.append(name); print("  FAIL %s | %s" % (name, msg))


# ---- 夹具 ---------------------------------------------------------------------
MK = r"""(arg)=>{
  clearAll();
  var pts=[[700,400],[760,400],[760,460],[700,460]];
  var B=mkBoundary(pts,{shape:'poly',closed:true});
  if(!B)return {err:'no body'};
  if(bodies.indexOf(B)<0)bodies.push(B);
  /* ★刻意不设 mem / glyphs（见文件头「夹具口径」）：留空才不会踩 refresh() 的字形布局。 */
  B.bh={stage:arg.stage,r:arg.stage>0?105:4,R:210,t:arg.stage>0?1:0,
        age:0,spin:0,seed:1,dead:false};
  window.__BH=B;
  return {ok:true,stage:B.bh.stage};
}"""

MK2 = r"""()=>{
  /* 第二个黑洞：**不**走产品门控，只用来验「多个活的也算锁」 */
  var pts=[[900,300],[960,300],[960,360],[900,360]];
  var B=mkBoundary(pts,{shape:'poly',closed:true});
  if(B&&bodies.indexOf(B)<0)bodies.push(B);
  if(B)B.bh={stage:1,r:105,R:210,t:1,age:0,spin:0,seed:2,dead:false};
  window.__BH2=B;
  return {ok:!!B};
}"""

KILL_EXPLODE = r"""()=>{
  var B=window.__BH;
  if(!B)return {err:'no __BH'};
  try{ explodeBlackHole(B); }catch(e){ return {err:'explode: '+e.message}; }
  return {ok:true, inBodies:bodies.indexOf(B)>=0};
}"""

CLEAR = r"""()=>{ clearAll(); return {ok:true}; }"""

FOLD = r"""()=>{document.body.classList.add('touch-panel-folded');
  var t=document.getElementById('panelToggle');if(t)t.classList.remove('open');
  return {folded:document.body.classList.contains('touch-panel-folded')};}"""

SETUI = r"""(m)=>{setUIMode(m);return {folded:document.body.classList.contains('touch-panel-folded')};}"""

# ★★F3 专用：**点完在同一任务内立刻读**折叠态。
#   为什么要同步读而不是「点完等 200ms 再读」：`syncTrayLock` 每帧都会把托盘拉回展开，
#   帧间隔足以把「一次瞬折」抹平 —— 隔帧读恒为「展开」，**判不出来**（首版就是这么假绿的，
#   变异体 M-LOCK 打不中）。同步读测的是「click 处理器当帧有没有改状态」，即用户要的「点不动」。
CLICK_SYNC = r"""()=>{
  var t=document.getElementById('panelToggle');
  if(!t)return {err:'no toggle'};
  var before=document.body.classList.contains('touch-panel-folded');
  t.click();
  var after=document.body.classList.contains('touch-panel-folded');
  return {before:before,after:after,changed:before!==after,
          locked:(typeof trayLocked!=='undefined')?trayLocked:'<undefined>'};
}"""

STATE = r"""()=>{
  var n=0;
  for(var i=0;i<bodies.length;i++){var b=bodies[i];if(b&&!b.dead&&b.bh&&!b.bh.dead)n++;}
  return {holes:n,
          folded:document.body.classList.contains('touch-panel-folded'),
          open:!!document.getElementById('panelToggle').classList.contains('open'),
          trayLocked:(typeof trayLocked!=='undefined')?trayLocked:'<undefined>',
          mode:PHYS_MODE};
}"""


def main():
    print("=" * 108)
    print("R139-E① 守卫 —— 黑洞在场：托盘强制展开 + 把手锁死（消失后解锁）    基线 = %s" % HTML)
    print("=" * 108)
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(900)

        # ---------- F1 负对照：无黑洞时把手是好的 ----------
        s0 = pg.evaluate(STATE)
        pg.click("#panelToggle"); pg.wait_for_timeout(200)
        s1 = pg.evaluate(STATE)
        chk("F1 负对照：无黑洞时把手**照常可用**（点一次 ⇄ 折叠态翻转、trayLocked 恒 false）",
            s0["holes"] == 0 and s0["trayLocked"] is False
            and s1["folded"] != s0["folded"] and s1["trayLocked"] is False,
            "初始 folded=%s → 点击后 folded=%s（holes=%s locked=%s）"
            % (s0["folded"], s1["folded"], s1["holes"], s1["trayLocked"]))

        # ---------- F2 折叠态下黑洞出现 ⇒ 强制展开 + 上锁 ----------
        pg.evaluate(FOLD); pg.wait_for_timeout(150)
        pre = pg.evaluate(STATE)
        mk = pg.evaluate(MK, {"stage": 0})
        pg.wait_for_timeout(250)
        a = pg.evaluate(STATE)
        chk("F2 托盘**折叠**着出现黑洞（stage 0 坍缩中）⇒ 下一帧强制展开、握手反白、上锁",
            mk.get("ok") and pre["folded"] is True
            and a["holes"] == 1 and a["folded"] is False and a["open"] is True and a["trayLocked"] is True,
            "造洞前 folded=%s ⇒ 造洞后 folded=%s open=%s locked=%s holes=%s"
            % (pre["folded"], a["folded"], a["open"], a["trayLocked"], a["holes"]))

        # ---------- F3 锁定期间点把手无效 ----------
        cs = pg.evaluate(CLICK_SYNC)      # ★同一任务内同步读（隔帧读会被每帧强制展开抹平）
        pg.wait_for_timeout(250)
        b = pg.evaluate(STATE)
        chk("F3 锁定期间点把手**毫无反应**：click 处理器当帧不改变折叠态（同步无翻转）+ 250ms 后仍展开",
            cs.get("locked") is True and cs.get("changed") is False
            and b["folded"] is False and b["open"] is True and b["trayLocked"] is True,
            "同步 before=%s→after=%s（changed=%s locked=%s）⇒ 250ms 后 folded=%s locked=%s"
            % (cs.get("before"), cs.get("after"), cs.get("changed"), cs.get("locked"),
               b["folded"], b["trayLocked"]))

        # ---------- F4 锁定期间被外力折叠 ⇒ 下一帧拉回 ----------
        pg.evaluate(FOLD)
        pg.wait_for_timeout(250)
        c = pg.evaluate(STATE)
        chk("F4 锁定期间被别的路径折叠（模拟中途切 UI 模式）⇒ 下一帧被**拉回展开**（每帧强制，不是只翻转时）",
            c["folded"] is False and c["open"] is True and c["trayLocked"] is True,
            "人为折叠后 folded=%s open=%s locked=%s" % (c["folded"], c["open"], c["trayLocked"]))

        # ---------- F4b 切 UI 模式也不许把托盘折回去 ----------
        pg.evaluate(SETUI, "touch"); pg.wait_for_timeout(200)
        ui1 = pg.evaluate(STATE)
        pg.evaluate(SETUI, "desktop"); pg.wait_for_timeout(200)
        ui2 = pg.evaluate(STATE)
        chk("F4b 黑洞在场时 `setUIMode('touch'/'desktop')` 都走过「加折叠类」 ⇒ 仍被拉回展开",
            ui1["folded"] is False and ui1["open"] is True
            and ui2["folded"] is False and ui2["open"] is True,
            "touch: folded=%s open=%s ｜ desktop: folded=%s open=%s"
            % (ui1["folded"], ui1["open"], ui2["folded"], ui2["open"]))

        # ---------- F5 第二个活黑洞也算 ----------
        pg.evaluate(MK2); pg.wait_for_timeout(200)
        pg.evaluate(KILL_EXPLODE)          # 杀掉第一个
        pg.wait_for_timeout(250)
        d = pg.evaluate(STATE)
        chk("F5 场上还有**第二个**活黑洞 ⇒ 仍锁死（判据是「有没有活黑洞」，不是「这一个」）",
            d["holes"] == 1 and d["trayLocked"] is True,
            "杀掉 #1 后 holes=%s locked=%s（不预设托盘折叠态，避免与 F4 的落点耦合）"
            % (d["holes"], d["trayLocked"]))

        # ---------- F6 黑洞移除（产品路径 explodeBlackHole）⇒ 解锁 + 把手恢复 ----------
        pg.evaluate("()=>{explodeBlackHole(window.__BH2);}")
        pg.wait_for_timeout(300)
        e = pg.evaluate(STATE)
        pg.click("#panelToggle"); pg.wait_for_timeout(250)
        e2 = pg.evaluate(STATE)
        chk("F6 黑洞消失（产品 `explodeBlackHole`）⇒ 解锁、且把手**恢复可点**（点一次折叠态就变）",
            e["holes"] == 0 and e["trayLocked"] is False
            and e2["folded"] != e["folded"] and e2["trayLocked"] is False,
            "移除后 holes=%s locked=%s folded=%s ⇒ 再点 folded=%s（★方向无关：只看「点得动」）"
            % (e["holes"], e["trayLocked"], e["folded"], e2["folded"]))

        # ---------- F7 第二条移除路径（clearAll 清屏）⇒ 解锁 ----------
        pg.evaluate(MK, {"stage": 1}); pg.wait_for_timeout(250)
        f1 = pg.evaluate(STATE)
        pg.evaluate(CLEAR); pg.wait_for_timeout(300)
        f2 = pg.evaluate(STATE)
        pg.click("#panelToggle"); pg.wait_for_timeout(250)
        f3 = pg.evaluate(STATE)
        chk("F7 第二条移除路径：`clearAll()` 清屏 ⇒ 同样解锁（不是只认 explodeBlackHole 一条路）",
            f1["trayLocked"] is True and f2["holes"] == 0 and f2["trayLocked"] is False
            and f3["folded"] != f2["folded"],
            "清屏前 locked=%s ⇒ 清屏后 locked=%s holes=%s folded=%s ⇒ 再点 folded=%s（★方向无关）"
            % (f1["trayLocked"], f2["trayLocked"], f2["holes"], f2["folded"], f3["folded"]))

        # ---------- F8 卫生 ----------
        chk("F8 全程无 JS 异常", not errs, "PAGEERRORS=%s" % (errs[:4] or []))

    print("-" * 108)
    print("通过 %d 条，失败 %s" % (OK, FAILED))
    print("R139E1_ALL_OK: %s" % (len(FAILED) == 0))
    sys.exit(1 if FAILED else 0)


main()
