# -*- coding: utf-8 -*-
"""R137 端到端对照（**真鼠标事件**）：`Mm` 之后再拖 `v` 应该拼不成 `Mmv`。

用户原话（2026-10-08）：
    「雀食我发现能拼成 Mmv 这个整体，拼成 Mm 后，应该不能再加入 v 了，
      因为表达式中没有这个，你同步检查一下其他的表达式是否有这种串路径的错误路径」

★为什么必须再跑一遍「真鼠标」：`_diag_r137_merge_audit.py` 是**直接调 `canMerge`** 的
  机检口径（枚举可达态）。用户真实路径 = 从字符面板按住字母 → 拖到目标体上 → 松手，
  走 `DD.pointerup`（产品里「点选放置」的唯一真源）。只有真鼠标才证明「修复在真实路径上成立」。

臂（期望 = 改后应当如此）：
  E1 `m`+`M` 体 + 真拖 `v`   ⇒ **拒绝**（★用户报的那条）
  E2 `M`+`m` 体 + 真拖 `v`   ⇒ **拒绝**（同一坑的镜像）
  E3 `m`+`v` 体 + 真拖 `M`   ⇒ **拒绝**（`mvM`，同一族的反向串法）
  E4 `M` 体 + 真拖 `v`       ⇒ **拒绝**（`Mv`）
  E5 `m`+`g` 体 + 真拖 `M`   ⇒ **拒绝**（`mgM`：`mg` 已是成品，不能再挂质量字母）
  --- 以下是不许被误伤的**合法路径**对照臂 ---
  E6 `m` + 真拖 `v`          ⇒ 并入成功（`mv`）
  E7 `m` + 真拖 `M`          ⇒ 并入成功（走向 `GMm`）
  E8 `m` + 真拖 `G`          ⇒ 并入成功（走向 `GMm/r²`）
  E9 `M` + 真拖 `G`          ⇒ 并入成功（走向 `2GM/c²`）
  E10 `m`+`G` 体 + 真拖 `M`  ⇒ 并入成功（`mG`→`GMm`，再补两个 r 就是 GMm/r²）

★★量尺审（2026-10-08，三条臂的**前提**被改后口径作废，已按实测定稿 —— 详见 `_tmp_r137_arm_audit.py` 读数）：
  · **E4 原为 `M`+`v` 体 + 拖 `m`** ⇒ 作废：`Mv` 现在**根本拼不出来**（`canMergeRaw` 放行、
    闸门拦下），夹具自己 `preGate=[False]` ⇒ 靶体只有 `M` ⇒ 拖 `m` 上去**合法并入**、报假 FAIL。
    改成「`M` 体 + 拖 `v`」= 直接量 `Mv` 这条串路径（实测 raw=true / gated=false，**正是闸门专属攻击者**）。
  · **E10 原为 `m`+`M` 体 + 拖 `G`** ⇒ 作废：`Mm` 的 `mem.length=2`，`canMergeRaw` 里 `t==='G'`
    那条 `if(B.mem.length>=2)return false;` **本来就拒**（R131-42 口径：G 只能当起点）⇒
    期望「并入」是**错的**，实测 raw=false / gated=false，两版都一样（与本次修复无关）。
    改走真实可达路径：`G` 先并进 `m`（`mG`，`hasGrav=true`）再并 `M`（`raw` 里走 hasGrav 支）。
  · **E5 夹具曾 DRAG_FAIL** ⇒ 真因：`mg` 体走**公式体自有自由落体积分**（`vy` 每帧涨，
    实测 +30 帧 `y` 319→640），`B.fixed=true` 拦不住（那是 Matter 体的开关）⇒
    拖放要走 ~16 帧，期间靶子掉出屏幕。⇒ 加 `pin`：拖拽**每一步**把靶体钉回原位
    （公式体无 `mb`，裸写 `.y` 即有效 —— 见 L「移动实体的写法按种类取」）。pin 只钉夹具的靶子，
    不改产品任何行为。

用法：`python _diag_r137_mmv_e2e.py [index.html] [out.log]`
     ★传备份（`backups/index_20261008_R137_pre-mergegate.html`）即得**改前负对照**，
       同一把尺子，两边都跑。
★探针不许抛异常。末行：R137_MMV_E2E_DONE
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = sys.argv[2] if len(sys.argv) > 2 else "_diag_r137_mmv_e2e.log"
LINES = []


def say(s):
    LINES.append(s)
    print(s)


def safe(fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as e:
        return {"__exc__": "%s: %s" % (type(e).__name__, e)}


SETUP = """(o)=>{
  /* 造目标体（与「拖 m 到空白处 → 再拖 M 上去」完全同路的夹具：promote + attach）。
     ★设成 static：拖放要走十几帧，动态体会在重力下掉走，落点就偏了。 */
  var g0=GD(o.base); g0.pop=0;
  freeLetter(g0, W*0.5, H*0.35, 0, 0, true);
  var B=promoteFreeLetter(g0);
  if(!B)return {err:'no body from base '+o.base};
  var pre=[],preGate=[];
  for(var k=0;k<o.pre.length;k++){
    var gp=GD(o.pre[k]); gp.pop=0;
    preGate.push(canMerge(B,gp));           // 前置字母本来该不该并得进去（诊断用）
    freeLetter(gp, B.x+260, B.y, 0, 0, true);
    attach(B, gp);
    pre.push(gp.type);
  }
  window.__B=B;
  if(B.mb)Matter.Body.setStatic(B.mb,true);
  B.fixed=true;
  var src=window[o.srcVar];
  if(!src||!src.el)return {err:'no dock letter '+o.srcVar};
  var r=src.el.getBoundingClientRect();
  /* ★量尺自检：起点必须真的落在视口里。托盘没展开时它是负坐标 ⇒ 拖放根本没发生，
     那种情况下"拒绝"会是**假 PASS**（首轮实测踩过）。 */
  var dockOK=(r.width>0&&r.height>0&&r.left>=0&&r.top>=0
              &&r.left<innerWidth&&r.top<innerHeight);
  return {ok:1,sx:r.left+r.width/2,sy:r.top+r.height/2,dockOK:dockOK,
          rect:[Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)],
          folded:document.body.classList.contains('touch-panel-folded'),
          bodies0:bodies.length,
          bx:Math.round(B.x),by:Math.round(B.y),
          pre:pre,preGate:preGate,
          memTypes:(B.mem||[]).map(function(g){return g.type;}),
          can:{v:canMerge(B,vO),M:canMerge(B,M2O),m:canMerge(B,mO),
               G:canMerge(B,GO),g:canMerge(B,gO),c:canMerge(B,cO),
               r:canMerge(B,rO),h:canMerge(B,halfO),mu:canMerge(B,muO),
               a:canMerge(B,aO)}};}"""

DUMP = """(o)=>{
  var B=window.__B;
  if(!B)return {err:'no body'};
  var mem=(B.mem||[]).map(function(g){return g.type;});
  var gl=[],seen=[];
  for(var i=0;i<(B.glyphs||[]).length;i++){
    var g=B.glyphs[i]; if(seen.indexOf(g)>=0)continue; seen.push(g);
    gl.push(g.type);
  }
  /* 场上自由字母（被拒绝的字母会落在这里 —— 这是"拖放真的发生了"的凭据） */
  var free={};
  for(var j=0;j<freeL.length;j++){
    var f=freeL[j]; if(!f||f.dead)continue;
    var t=f.ch||f.type; free[t]=(free[t]||0)+1;
  }
  return {memTypes:mem,glyphTypes:gl,free:free,bodies:bodies.length,
          merged:mem.indexOf(o.want)>=0,
          canNow:{v:canMerge(B,vO),M:canMerge(B,M2O),m:canMerge(B,mO),G:canMerge(B,GO)}};}"""


# 元组 = (标签, 期望并入的字符, 夹具 spec, 源字母变量, 期望, 是否 pin 靶体)
# ★`pin=True` 专给「靶体是公式体、会自己自由落体」的臂（E5 的 `mg`）：拖拽每一步把靶体钉回原位。
ARMS = [
    ("E1 [m+M] + 真拖v 期望拒绝", "v", {"base": "m", "pre": ["M"]}, "vO", "reject", False),
    ("E2 [M+m] + 真拖v 期望拒绝", "v", {"base": "M", "pre": ["m"]}, "vO", "reject", False),
    ("E3 [m+v] + 真拖M 期望拒绝", "M", {"base": "m", "pre": ["v"]}, "M2O", "reject", False),
    ("E4 [M] + 真拖v 期望拒绝", "v", {"base": "M", "pre": []}, "vO", "reject", False),
    ("E5 [m+g] + 真拖M 期望拒绝", "M", {"base": "m", "pre": ["g"]}, "M2O", "reject", True),
    ("E6 [m] + 真拖v 期望并入", "v", {"base": "m", "pre": []}, "vO", "accept", False),
    ("E7 [m] + 真拖M 期望并入", "M", {"base": "m", "pre": []}, "M2O", "accept", False),
    ("E8 [m] + 真拖G 期望并入", "G", {"base": "m", "pre": []}, "GO", "accept", False),
    ("E9 [M] + 真拖G 期望并入", "G", {"base": "M", "pre": []}, "GO", "accept", False),
    ("E10 [m+G] + 真拖M 期望并入", "M", {"base": "m", "pre": ["G"]}, "M2O", "accept", False),
]


def ready(r):
    r.page.wait_for_function(
        "typeof promoteFreeLetter==='function' && typeof freeLetter==='function'"
        " && typeof canMerge==='function'", timeout=30000)
    r.page.wait_for_timeout(250)
    # ★★R136 起托盘**默认收起**（`body.touch-panel-folded #panel{transform:translateY(-110%)}`）
    #   ⇒ 面板字母的 `getBoundingClientRect()` 落在屏幕外，`mouse.down` 会打在画布上 ——
    #   首轮实测就是这里翻车：**"期望并入"的臂全部假失败，而"期望拒绝"的臂全部假 PASS**。
    #   必须先点 `#panelToggle` 把折叠类摘掉，再等 CSS 过渡（.25s）走完。
    r.page.evaluate(
        "()=>{var tg=document.getElementById('panelToggle');"
        "if(tg&&document.body.classList.contains('touch-panel-folded'))tg.click();}")
    r.page.wait_for_timeout(450)


def drag_and_drop(r, src, dst, steps=14, pin=False):
    """真鼠标：从 src 按下去 → 分 steps 移到 dst → 松手（每步推 1 帧）。

    `pin=True`：每一步之前把靶体 `window.__B` 钉回 SETUP 记下的位置。
      ★只给「靶体是**公式体**（无 `mb`）、会自己自由落体」的臂用（E5 的 `mg`）。
        实测 `mg` 体 +30 帧 `y` 319→640、`vy` 0→1262，而 `B.fixed=true` 拦不住它
        （`fixed` 是 Matter 体的开关，公式体的落体走自己的积分）。
        公式体没有刚体 ⇒ **裸写 `.y` 即有效**（不是 W 体那套 `Matter.Body.setPosition`）。
    """
    r.page.mouse.move(src[0], src[1])
    r.page.mouse.down()
    r.tick(2)
    for i in range(1, steps + 1):
        if pin:
            r.page.evaluate(
                "()=>{var B=window.__B;if(!B||B.dead)return;"
                "B.y=window.__pinY;B.x=window.__pinX;B.vy=0;B.vx=0;}")
        x = src[0] + (dst[0] - src[0]) * i / steps
        y = src[1] + (dst[1] - src[1]) * i / steps
        r.page.mouse.move(x, y)
        r.tick(1)
    r.page.mouse.up()
    r.tick(12)


def run_arm(r, label, want, spec, src_var, expect, pin=False):
    r.reload()
    ready(r)
    s = safe(r.build, SETUP, dict(spec, srcVar=src_var))
    if s.get("err") or s.get("__exc__"):
        say("[%s] SETUP FAIL %s" % (label, json.dumps(s, ensure_ascii=False)))
        return {"ok": False, "verdict": "SETUP_FAIL"}
    # 记下靶体原位，供 pin 用（pin 臂在拖拽每一步把靶子钉回来）
    r.page.evaluate(
        "()=>{window.__pinX=window.__B?window.__B.x:0;window.__pinY=window.__B?window.__B.y:0;}")
    r.tick(10)
    drag_and_drop(r, (s["sx"], s["sy"]), (s["bx"], s["by"]), pin=pin)
    d = safe(r.probe, DUMP, {"want": want})
    merged = bool(d.get("merged"))
    # ★「拖放真的发生了吗」—— 没发生就**不许给 PASS**（否则"拒绝"臂全是假绿）。
    newBody = d.get("bodies", 0) > s.get("bodies0", 0)
    gotFree = d.get("free", {}).get(want, 0) > 0
    dragged = merged or newBody or gotFree
    ok = dragged and (merged == (expect == "accept"))
    say("[%s]" % label)
    say("    起点=(%.0f,%.0f) rect=%s 托盘收起=%s 起点在视口内=%s  落点=(%s,%s)"
        % (s["sx"], s["sy"], s.get("rect"), s.get("folded"), s.get("dockOK"),
           s["bx"], s["by"]))
    say("    setup: 前置=%s 前置并入判定=%s mem=%s 并入判定表=%s"
        % (s.get("pre"), s.get("preGate"), s.get("memTypes"),
           json.dumps(s.get("can"), ensure_ascii=False)))
    say("    改后: mem=%s glyphs=%s 场上自由=%s 体数=%s→%s 并入=%s 判定表=%s"
        % (d.get("memTypes"), d.get("glyphTypes"), json.dumps(d.get("free"), ensure_ascii=False),
           s.get("bodies0"), d.get("bodies"), merged,
           json.dumps(d.get("canNow"), ensure_ascii=False)))
    say("    VERDICT = %s（期望 %s，实际 %s%s）"
        % ("PASS" if ok else ("DRAG_FAIL" if not dragged else "FAIL"), expect,
           "并入" if merged else "拒绝", "" if dragged else "；拖放没发生⇒量尺失效"))
    return {"ok": ok, "verdict": "PASS" if ok else ("DRAG_FAIL" if not dragged else "FAIL"),
            "setup": s, "dump": d}


def main():
    res = {}
    say("页面 = %s" % HTML)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        for label, want, spec, src, expect, pin in ARMS:
            res[label] = run_arm(r, label, want, spec, src, expect, pin)
        say("pageerrors = %s" % json.dumps(r.pageerrors[:5], ensure_ascii=False))
        say("rig errors = %s" % json.dumps(safe(r.errors), ensure_ascii=False))
    npass = sum(1 for v in res.values() if v.get("ok"))
    say("---- SUMMARY(%s) : pass=%d/%d ----" % (HTML, npass, len(res)))
    for k, v in res.items():
        say("   %-30s %s" % (k, v.get("verdict")))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(LINES) + "\n")
    print("R137_MMV_E2E_DONE")


main()
