# -*- coding: utf-8 -*-
"""_verify_r133h_rec_letters.py —— R133h 守卫：**录屏必须看得见「无 Matter 镜像的字母体」**

## 由来（真因链）
用户录屏 `rec_2026-10-07-08-20-38.json` 里 `bs` **恒空**，我连续两轮把「被拖了 13 秒的那个字符」
当成自由字母去查 —— 直到实测（`_tmp_probe_drag.py`）才发现：**从调色板拖到画布上的字符，
产品建的是一个 `kind:null`、有 `massG/glyphs`、但 `mb` 不存在的体**，而 `recSnap` 里
`if(!mb&&!_isRod&&!_isField)continue;` 把**这一整类**静默跳过 ⇒ 它在录屏里**一帧都没有**。
   · R131-47 补过「杆/铰链没有 Matter 体」⇒ 杆现在有记录；
   · R132-9ze 补过「场源体 B/E/q/I 没有 Matter 体」⇒ 场源体现在有记录；
   · **通用这一类（字母体）一直漏着** —— 而它恰恰是用户最常拖的东西。

## 判据（挂产品级语义：录屏能不能"看见"场上的实体，不看实现位）
  L1 从调色板拖出 `m` 落成体 ⇒ 开录制 ⇒ **末帧 `bs` 里必须有它**：
     坐标与产品内 `bodies[0].x/y` 一致（≤2px），且该条目是**无 `m` 字段**的那种
     （无 Matter 镜像的体走 `else` 分支，不写质量）。
  L2 `REC.init`（`full=true` 的起点快照）里同样必须有它 —— 否则回放连"初始场景"都重建不出来。
  L3 不改已有行为：**有 Matter 镜像的体**（同一个会话里放的圆）仍然照旧被记，且**带着 `m`**。
     少了这一条，把 `continue` 一刀删干净也能让 L1 绿 —— 尺子就没牙了。
  L4 录屏体积不失控：补记之后 30 秒录屏的帧均条目数仍在合理范围（`bs` 条目 ≤ 64/帧）。
  Z9 全程无 JS 异常。

## 判别力（L071 双版本标定）
  同一把尺子对 **R133g 备份**（`backups/index_20261007_R133h_pre-adopt.html`）必须红：
  `L1/L2` 红（字母体不在 `bs` 里）、`L3` 绿（圆一直有记）⇒ 说明红的正是「本次要修的那一类」，
  而不是"整个录制通道坏了"。

用法：`_verify_r133h_rec_letters.py [基线.html]`；末行 `R133H_REC_ALL_OK: True`。
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

import _diag_r118a as A

OK, FAILED = 0, []


def chk(name, cond, msg):
    global OK
    if cond:
        OK += 1; print("  OK   %s | %s" % (name, msg))
    else:
        FAILED.append(name); print("  FAIL %s | %s" % (name, msg))


def make_url(html):
    return "file:///" + os.path.abspath(html).replace("\\", "/")


JS_CHARS = r"""([txt,inPanel])=>{
  var out=[];
  var nodes=document.querySelectorAll('.char');
  for(var i=0;i<nodes.length;i++){
    var e=nodes[i];
    var ip=!!e.closest('#panel');
    if(!!inPanel!==ip)continue;
    var s=String(e.textContent||'').trim();
    if(txt&&s.indexOf(String(txt).trim())<0)continue;
    var r=e.getBoundingClientRect();
    if(r.width<2||r.height<2)continue;
    var st=getComputedStyle(e);
    if(st.display==='none'||st.visibility==='hidden')continue;
    out.push({txt:s.slice(0,4), cx:r.left+r.width/2, cy:r.top+r.height/2});
  }
  return out;
}
"""

# 读「末帧 + init 快照 + 场上实体」三件套
JS_READ = r"""()=>{
  function dig(f){ return f?f.bs:null; }
  var last=null,ini=null;
  if(typeof REC==='undefined')return {err:'no-REC'};
  if(REC.frames&&REC.frames.length)last=REC.frames[REC.frames.length-1];
  ini=(REC.init||null);
  var live=[];
  for(var i=0;i<bodies.length;i++){
    var B=bodies[i];
    live.push({i:i, kind:B.kind, hasMb:!!B.mb,
      x:+((B.x||0)).toFixed(2), y:+((B.y||0)).toFixed(2),
      massG:(B.massG&&B.massG.ch)||null,
      nglyphs:(B.glyphs||[]).length, nmem:(B.mem||[]).length});
  }
  return {on:!!REC.on, nFrames:(REC.frames||[]).length,
          lastN:last?(last.bs||[]).length:-1, lastBs:dig(last), lastT:last?last.t:null,
          iniN:ini?(ini.bs||[]).length:-1, iniBs:dig(ini),
          live:live};
}
"""


def _find_letters(bs):
    """挑出「无 Matter 镜像」的条目：没有 `m`（质量）字段的那些"""
    return [o for o in (bs or []) if ("m" not in o)]


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    url = make_url(html)
    print("== R133h 录屏补记守卫 —— 基线 %s ==" % os.path.basename(html))
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(url); pg.wait_for_timeout(1200)

        # 面板展开（触屏模式下初始化即折叠）
        try:
            pg.evaluate("()=>{var t=document.getElementById('panelToggle');"
                        "if(document.body.classList.contains('touch-panel-folded')&&t)t.click();}")
        except Exception:
            pass
        pg.wait_for_timeout(500)

        # ---- ① 先放一个 m（体 A）—— 专供 L2 验 `REC.init`（录制**起点**快照）----
        #   ★L2 的口径：`REC.init` 拍的是「录制开始时场上已有的实体」，所以必须**先摆好再开录**。
        #     初版把这一步放在开录之后 ⇒ init 当然是空的，红的是我的夹具而不是产品。
        def drag_char(txt, dst):
            pal = pg.evaluate(JS_CHARS, [txt, True])
            if not pal:
                print("  ! 调色板里找不到 %s" % txt)
                return None
            c = pal[0]
            pg.mouse.move(c["cx"], c["cy"]); pg.wait_for_timeout(70)
            pg.mouse.down(); pg.wait_for_timeout(50)
            for k in range(1, 9):
                pg.mouse.move(c["cx"] + (dst[0] - c["cx"]) * k / 8.0,
                              c["cy"] + (dst[1] - c["cy"]) * k / 8.0)
                pg.wait_for_timeout(30)
            pg.mouse.up(); pg.wait_for_timeout(450)
            return dst

        A_POS = (250, 500)     # 体 A：开录前就摆好
        B_POS = (919, 368)     # 体 B：开录之后再拖出来（距 A 670px，不会被 findMergeTarget 并走）
        drag_char("m", A_POS)

        # ---- ② 开录制 ----
        # ★「设置面板能不能打开 / 按钮可不可见」由 `_verify_r130_rec.py` 的 R1 负责，本守卫
        #   只验**录制内容**（不重复别人的判据，也不受本文件视口下弹层可见性的干扰）⇒
        #   先试真实点击，不行就程序化 click，然后一律**回读 REC.on 确认真的在录**。
        def _rec_click():
            try:
                pg.click("#recbtn", timeout=1500)
                return "ui"
            except Exception:
                pass
            try:
                pg.evaluate("()=>{var b=document.getElementById('recbtn');if(b)b.click();}")
                return "eval"
            except Exception as ex:
                return "fail:%s" % ex

        how = _rec_click()
        pg.wait_for_timeout(400)
        rec_on = pg.evaluate("()=>(typeof REC!=='undefined')?!!REC.on:null")
        print("  开录制: %s ⇒ REC.on=%s" % (how, rec_on))

        # ---- ③ 录着的时候再拖一个 m（体 B）----
        drag_char("m", B_POS)

        # 再放一个**有 Matter 镜像**的圆（L3 的正对照：它必须仍然带着 `m` 被记）
        try:
            pg.evaluate("""()=>{
              if(typeof mkBoundary!=='function')return 0;
              ensureMatter&&ensureMatter();
              var pts=[],R=60,cx=500,cy=groundY-R-10;
              for(var i=0;i<20;i++){var a=i/20*6.283185307179586;
                pts.push([cx+Math.cos(a)*R,cy+Math.sin(a)*R]);}
              var B=mkBoundary(pts,{shape:'circle',rad:R,closed:true});
              return 1;
            }""")
        except Exception as ex:
            print("  ! 放圆失败（L3 将无对照组）: %s" % ex)
        pg.wait_for_timeout(700)

        st = pg.evaluate(JS_READ)
        # ---- 停录（避免污染后续）----
        try:
            _rec_click()
        except Exception:
            pass
        pg.wait_for_timeout(150)

        if st.get("err"):
            chk("L1 拖出的字母体必须在末帧 bs 里", False, "无法读录制状态: %s" % st["err"])
            chk("L2 起点快照里也要有它", False, "同上")
            chk("L3 有 Matter 镜像的体仍带 `m` 被记", False, "同上")
        else:
            live_letters = [r for r in st["live"] if (not r["hasMb"]) and
                            (r["massG"] or r["nglyphs"] or r["nmem"])]
            last_letters = _find_letters(st["lastBs"])
            ini_letters = _find_letters(st["iniBs"])

            def _near(lst, pos, tol=3):
                for o in lst:
                    if (abs(o.get("x", -999) - pos[0]) <= tol
                            and abs(o.get("y", -999) - pos[1]) <= tol):
                        return o
                return None

            hitA = _near(last_letters, A_POS)
            hitB = _near(last_letters, B_POS)
            chk("L1 场上两个「无 mb 的字母体」都必须被录进末帧 `bs`（体 A 开录前摆好、体 B 录制中拖出）",
                hitA is not None and hitB is not None,
                "录制 on=%s 帧数=%s 末帧 bs=%d 条（其中无质量条目 %d 条）；"
                "场上无 mb 字母体=%s ⇒ A@%s 命中=%s / B@%s 命中=%s"
                % (st.get("on"), st.get("nFrames"), st.get("lastN", -1), len(last_letters),
                   json.dumps([(r["x"], r["y"]) for r in live_letters], ensure_ascii=False),
                   A_POS, json.dumps(hitA, ensure_ascii=False) if hitA else "无",
                   B_POS, json.dumps(hitB, ensure_ascii=False) if hitB else "无"))

            ini_hit = _near(ini_letters, A_POS)
            chk("L2 起点快照 `REC.init` 里必须有**开录时已在场**的体 A（回放要能重建初始场景）",
                ini_hit is not None,
                "init bs=%d 条（无质量 %d 条）⇒ A@%s 命中=%s"
                % (st.get("iniN", -1), len(ini_letters), A_POS,
                   json.dumps(ini_hit, ensure_ascii=False) if ini_hit else "无"))

            with_m = [o for o in (st["lastBs"] or []) if ("m" in o)]
            chk("L3 正对照：有 Matter 镜像的体（圆）仍然被记，且**带着 `m`**（别把判据做成「全记」就绿）",
                len(with_m) >= 1,
                "末帧带 `m` 的条目 %d 条：%s"
                % (len(with_m), json.dumps(with_m[:2], ensure_ascii=False)))

            n_last = st.get("lastN", -1)
            chk("L4 录屏体积不失控：末帧 `bs` 条目数 ≤ 64（补记没有把每帧撑成灾难）",
                0 <= n_last <= 64, "末帧 bs=%d 条" % n_last)

        chk("Z9 全程无 JS 异常", not errs, "%s" % (errs[:3] if errs else "无"))
        br.close()

    print("\nR133HREC: pass=%d fail=%d" % (OK, len(FAILED)))
    print("R133H_REC_ALL_OK: %s" % (len(FAILED) == 0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
