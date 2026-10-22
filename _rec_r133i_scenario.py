# -*- coding: utf-8 -*-
"""_rec_r133i_scenario.py —— 在**修复后的产品**上真手势复刻用户那段 bug 场景，**开着录制**，
导出录屏 JSON，供回放器重放。

为什么需要它（而不是直接用用户那份 `rec_2026-10-07-08-20-38.json`）：
  用户那份是**修复前**的产品录的 ⇒ `bs` 3075 帧全空（`recSnap` 把「无 Matter 镜像的字母体」
  整类跳过了，这正是 R133h 修的第二处）。所以：
    · 用它**验证不了**「bug 记录功能是否正常」——它本身就是"不正常"的样本；
    · 用它做回放也**判不了修复**——主角（被拖了 13 秒的那个字符）在里面一帧都没有。
  ⇒ 本脚本用修复后的产品，把**同一条链**真手势重演一遍并录下来。它同时回答两件事：
    ① 「bug 记录功能正常运行吗」= 导出物里必须**看得见**字母体（`bs` 里有无质量条目）；
    ② 「轨迹自动关闭修好了吗」= 这份录屏回放到**修复前/后**两份产品上，结果必须不同。

复刻的链（与 `_diag_r133i_lettersplit_trail.py` 同源，全部真实鼠标）：
  D1 调色板拖出 m → 体（无 mb）
  D2 右键 → 「参数」→ 轨迹胶囊 `.tsw` 开轨迹 → 关面板
  D3 猛甩撞顶墙（按录屏真实节奏）→ 碎出自由字母 L
  D4 拖动 L 到别处并松手 ⇒ **提升成体**（= 用户看到「轨迹自动关闭」的那一步）
  D5 停录 + 导出（`recDump()`），从 `localStorage.__LAST_REC__` 取回并落盘

纪律：末行只报 DONE；自身异常一律捕获。
用法：`_rec_r133i_scenario.py [产品.html] [输出.json]`
"""
import io
import json
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PROD = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = sys.argv[2] if len(sys.argv) > 2 else "_diag_r133i_scenario_rec.json"
URL = "file:///" + os.path.abspath(os.path.join(HERE, PROD)).replace("\\", "/")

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

# 轨迹诊断（与定位台同源，用来在录制途中确认"轨迹确实在画"）
JS_TRAIL = r"""()=>{
  function pts(e){try{return e.trail===null?-1:(e.trail?e.trail.length:-2);}catch(x){return -9;}}
  function en(e){try{return !!trailEnabled(e);}catch(x){return null;}}
  var drawn=0,nfree=0,nbd=0;
  try{
    for(var a=0;a<bodies.length;a++){var B=bodies[a];
      if(B&&B.trail&&B.trail.length>=2&&trailEnabled(B))drawn+=B.trail.length;nbd++;}
    for(var b=0;b<freeL.length;b++){var D=freeL[b];
      if(!D||D.dead||D.inBody||D.body)continue;nfree++;
      if(D.trail&&D.trail.length>=2&&trailEnabled(D))drawn+=D.trail.length;}
  }catch(e){}
  return {drawn:drawn,nb:nbd,nfl:nfree,
          retN:(typeof retiredTrails!=='undefined')?retiredTrails.length:-1};
}
"""

JS_REC = r"""()=>{
  var l=null,i=null;
  if(typeof REC==='undefined')return {err:'no-REC'};
  if(REC.frames&&REC.frames.length)l=REC.frames[REC.frames.length-1];
  i=REC.init||null;
  function cnt(f){return f?(f.bs||[]).length:0;}
  function nom(f){var n=0,o=f?(f.bs||[]):[];
    for(var k=0;k<o.length;k++)if(!('m' in o[k]))n++;return n;}
  var nl=0;
  for(var q=0;q<(REC.frames||[]).length;q++)if((REC.frames[q].bs||[]).length)nl++;
  return {on:!!REC.on,ready:!!REC.ready,nFrames:(REC.frames||[]).length,
          nEvents:(REC.events||[]).length,
          lastN:cnt(l),lastNom:nom(l),lastT:l?l.t:null,
          iniN:cnt(i),iniNom:nom(i),
          framesWithBs:nl};
}
"""


def main():
    out = {"steps": {}}
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1432, "height": 751}, device_scale_factor=2)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(1500)
        # 触屏模式初始化即折叠面板
        pg.evaluate("()=>{var t=document.getElementById('panelToggle');"
                    "if(document.body.classList.contains('touch-panel-folded')&&t)t.click();}")
        pg.wait_for_timeout(500)

        def chars(txt, in_panel):
            return pg.evaluate(JS_CHARS, [txt, bool(in_panel)])

        def trail():
            return pg.evaluate(JS_TRAIL)

        def drag_char(txt, dst):
            pal = chars(txt, True)
            if not pal:
                return None
            c = pal[0]
            pg.mouse.move(c["cx"], c["cy"]); pg.wait_for_timeout(70)
            pg.mouse.down(); pg.wait_for_timeout(50)
            for k in range(1, 9):
                pg.mouse.move(c["cx"] + (dst[0] - c["cx"]) * k / 8.0,
                              c["cy"] + (dst[1] - c["cy"]) * k / 8.0)
                pg.wait_for_timeout(30)
            pg.mouse.up(); pg.wait_for_timeout(400)
            return dst

        # ---------- 开录制（真按钮优先，回读 REC.on 确认）----------
        how = "fail"
        try:
            pg.click("#recbtn", timeout=1500); how = "ui"
        except Exception:
            try:
                pg.evaluate("()=>{var b=document.getElementById('recbtn');if(b)b.click();}")
                how = "eval"
            except Exception as ex:
                how = "fail:%s" % ex
        pg.wait_for_timeout(400)
        rec_on = pg.evaluate("()=>(typeof REC!=='undefined')?!!REC.on:null")
        print("开录制: %s ⇒ REC.on=%s" % (how, rec_on))
        out["steps"]["recStart"] = {"how": how, "on": rec_on}

        # ---------- D1 调色板拖出 m ----------
        drag_char("m", (919, 368))
        cs = [c for c in chars("", False)]
        print("D1 拖出 m 后画布字符:", cs)
        if not cs:
            print("!! 画布上没有字符，中止")
            br.close(); print("DONE"); return

        # ---------- D2 右键 → 参数 → 开轨迹 → 关面板 ----------
        tgt = cs[0]
        pg.mouse.move(tgt["cx"], tgt["cy"]); pg.wait_for_timeout(80)
        pg.mouse.down(button="right"); pg.wait_for_timeout(60); pg.mouse.up(button="right")
        pg.wait_for_timeout(400)
        items = pg.evaluate(JS_CHARS, [".menu-item", True]) if False else None
        # 菜单项在 body 下（不是 #panel 内）⇒ 用非 panel 查询
        items_raw = pg.evaluate("""()=>{var o=[],n=document.querySelectorAll('.menu-item');
          for(var i=0;i<n.length;i++){var r=n[i].getBoundingClientRect();
            if(r.width<2)continue;o.push({txt:String(n[i].textContent||'').trim(),
              cx:r.left+r.width/2,cy:r.top+r.height/2});}return o;}""")
        pitem = next((it for it in items_raw if it["txt"].startswith("参数")), None)
        print("D2 菜单项:", [i["txt"] for i in items_raw], "-> 参数:", bool(pitem))
        if not pitem:
            print("!! 右键菜单没出来，中止")
            br.close(); print("DONE"); return
        pg.mouse.move(pitem["cx"], pitem["cy"]); pg.wait_for_timeout(60)
        pg.mouse.down(); pg.wait_for_timeout(60); pg.mouse.up(); pg.wait_for_timeout(350)

        def click_sel(sel):
            lst = pg.evaluate("""([s])=>{var o=[],n=document.querySelectorAll(s);
              for(var i=0;i<n.length;i++){var r=n[i].getBoundingClientRect();
                if(r.width<2||r.height<2)continue;var st=getComputedStyle(n[i]);
                if(st.display==='none'||st.visibility==='hidden')continue;
                o.push({cx:r.left+r.width/2,cy:r.top+r.height/2});}return o;}""", [sel])
            if not lst:
                return False
            p = lst[0]
            pg.mouse.move(p["cx"], p["cy"]); pg.wait_for_timeout(60)
            pg.mouse.down(); pg.wait_for_timeout(60); pg.mouse.up(); pg.wait_for_timeout(300)
            return True

        ok_sw = click_sel(".tsw")
        print("D2b 点轨迹胶囊:", ok_sw, "⇒ 轨迹状态:", trail())
        out["steps"]["trail_on"] = {"clicked": ok_sw, "trail": trail()}
        click_sel("#pclose")
        pg.wait_for_timeout(250)
        print("D3 关面板后:", trail())

        # ---------- D3 猛甩撞顶墙 ----------
        JS_GRAB = "()=>({k:grab.kind,svx:Math.round(grab.svx||0),svy:Math.round(grab.svy||0)})"
        hitok = False
        for att in range(1, 5):
            oncanvas = [c for c in chars("", False)]
            if not oncanvas:
                break
            oncanvas.sort(key=lambda c: c["cy"])
            cur = oncanvas[0]
            cx, cy = cur["cx"], cur["cy"]
            pg.mouse.move(cx, cy); pg.wait_for_timeout(90)
            pg.mouse.down(); pg.wait_for_timeout(60)
            for k in range(1, 4):
                pg.mouse.move(cx + 8 * k, cy + 14 * k); pg.wait_for_timeout(30)
            mx, my = cx + 24, cy + 42
            for dx2, dy2, w2 in ((20, -90, 42), (10, -150, 49), (12, -150, 41)):
                mx += dx2; my += dy2
                pg.mouse.move(mx, my); pg.wait_for_timeout(w2)
            g = pg.evaluate(JS_GRAB)
            pg.mouse.up(); pg.wait_for_timeout(900)
            tr = trail()
            print("  第%d次甩 松手前 grab=%s ⇒ %s" % (att, g, tr))
            if tr["nfl"] > 0:
                hitok = True
                break
        print("D3 撞碎成功:", hitok, "轨迹:", trail())
        out["steps"]["D3_shatter"] = {"ok": hitok, "trail": trail()}

        # ---------- D4 拖动碎出的字母并松手（真因那一步）----------
        oncanvas = [c for c in chars("", False)]
        if not oncanvas:
            print("!! 没有可拖字符，中止")
            br.close(); print("DONE"); return
        pick = sorted(oncanvas, key=lambda c: c["cy"])[0]
        print("D4 选中:", pick)
        x0, y0d = pick["cx"], pick["cy"]
        pg.mouse.move(x0, y0d); pg.wait_for_timeout(80)
        pg.mouse.down(); pg.wait_for_timeout(60)
        for k in range(1, 9):
            pg.mouse.move(x0 + (-40) * k / 8.0, y0d + (260) * k / 8.0)
            pg.wait_for_timeout(60)
        print("D4 松手前(按住中):", trail())
        out["steps"]["D4_before_up"] = {"trail": trail()}
        pg.mouse.up(); pg.wait_for_timeout(600)
        tr_post = trail()
        print("D4 松手后(提升):", tr_post)
        out["steps"]["D4_after_up"] = {"trail": tr_post}
        pg.wait_for_timeout(1200)

        # ---------- D5 停录 + 导出 ----------
        try:
            pg.evaluate("()=>{try{recStop();}catch(e){}try{recDump();}catch(e){}return true;}")
        except Exception as ex:
            print("! 停录/导出异常: %s" % ex)
        pg.wait_for_timeout(500)
        st_rec = pg.evaluate(JS_REC)
        print("D5 录制状态:", json.dumps(st_rec, ensure_ascii=False))
        out["steps"]["recState"] = st_rec

        raw = None
        try:
            raw = pg.evaluate("()=>{try{return localStorage.getItem('__LAST_REC__')||'';}catch(e){return '';}}")
        except Exception as ex:
            print("! 读 localStorage 失败: %s" % ex)
        if raw:
            p = os.path.join(HERE, OUT)
            io.open(p, "w", encoding="utf-8").write(raw)
            print("D5 已落盘: %s (%d KB)" % (OUT, len(raw) // 1024))
            out["saved"] = {"file": OUT, "bytes": len(raw)}
        else:
            print("!! localStorage.__LAST_REC__ 为空，导出失败")

        print("PAGEERRORS:", len(errs))
        for e in errs[:6]:
            print("   !", str(e)[:150])
        br.close()

    try:
        io.open("_rec_r133i_scenario__meta.json", "w", encoding="utf-8").write(
            json.dumps(out, ensure_ascii=False, indent=1))
    except Exception as ex:
        print("dump fail", ex)
    print("PRODUCT:", PROD)
    print("DONE")


main()
