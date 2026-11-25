# -*- coding: utf-8 -*-
"""_probe_r143z35_mgreal.py —— 真实鼠标操作下的 mg 合成（bug 1792157366474 第四层）。

用户 2026-11-25 第四轮：「还是不行，拼不起来」「怎么就只有 m 和 M 字符放下时有动画效果」。
真因：`findFreeMassTarget` 只认**质量字母**当底座 ⇒ 拖 m 到「还没右键过的自由字母 g」上时
找不到底座 ⇒ m 原地变成自己的体（`bodies=[{mem:'',glyphs:'m'}]`）⇒ 用户看到「拼不起来」。
修：新增 `findFreeBaseFor`（质量字母可并到非质量自由字母上）+ 改用**指针位置**判距。

本判据用**真实 page.mouse**（不是直接调函数），因为这条缺陷只在真实拖拽路径上出现。
  Q1 从面板拖 g 到画布 → 拖 m 到 g 上 ⇒ 合成 mg（glyphs == [m,g]）
  Q2 先右键 g 改过数值，再拖 m ⇒ 仍能合成 mg
  Q3 拖动落点停顿后再松手（真人节奏）——脚本拖太快会把字母抛出，那是测试噪声不是产品缺陷
  Q4 落地反馈：放下后 `#ring` 带上 go 类（m/M 与其它字母一致）
"""
import pathlib, sys, json
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent
TARGET = HERE / "index.html"
if len(sys.argv) > 1:
    TARGET = pathlib.Path(sys.argv[1]).resolve()

OK = 0; FAILED = []
def chk(name, cond, msg=""):
    global OK
    if cond: OK += 1; print("  OK   %s | %s" % (name, msg))
    else: FAILED.append(name); print("  FAIL %s | %s" % (name, msg))

def open_panel(pg):
    pg.evaluate("()=>{var p=document.getElementById('panel');if(p){p.style.transform='translateY(0)';}"
                "document.body.classList.remove('touch-panel-folded');}")
    pg.wait_for_timeout(400)

def palette(pg, chars):
    return pg.evaluate("""(cs)=>{var o={};document.querySelectorAll('.char').forEach(function(e){
      var t=(e.textContent||'').trim();var r=e.getBoundingClientRect();
      if(r.y>0&&r.width>0&&cs.indexOf(t)>=0)o[t]={x:r.x+r.width/2,y:r.y+r.height/2};});return o;}""", chars)

def drag(pg, frm, to, pause_end=420):
    pg.mouse.move(frm["x"], frm["y"]); pg.mouse.down()
    N=18
    for k in range(1, N+1):
        pg.mouse.move(frm["x"]+(to["x"]-frm["x"])*k/N, frm["y"]+(to["y"]-frm["y"])*k/N)
        pg.wait_for_timeout(45)
    pg.wait_for_timeout(pause_end)
    pg.mouse.up(); pg.wait_for_timeout(500)

def state(pg):
    return pg.evaluate("""()=>({
      free: freeL.filter(d=>!d.dead).map(d=>({ch:d.type,
        x:Math.round(d.wx),y:Math.round(d.wy)})),
      bodies: bodies.map(B=>({mem:(B.mem||[]).map(x=>x.type).join(''),
        glyphs:(B.glyphs||[]).map(x=>x.type).join(''),
        massG:B.massG?B.massG.type:null}))})""")

with sync_playwright() as pw:
    br = pw.chromium.launch()
    pg = br.new_page(viewport={"width": 1440, "height": 900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(1000)
    open_panel(pg)
    src = palette(pg, ["g","m"])
    if "g" not in src or "m" not in src:
        print("  FAIL Q0 调色板不可见"); br.close(); sys.exit(1)

    # Q1：自由字母 g + 拖 m
    drag(pg, src["g"], {"x":600,"y":420})
    g = pg.evaluate("""()=>{var g=freeL.filter(d=>!d.dead&&d.type==='g')[0];return g?{x:g.wx,y:g.wy}:null;}""")
    drag(pg, src["m"], g)
    s1 = state(pg)
    print("  Q1 结果: free=%s bodies=%s" % (s1["free"], s1["bodies"]))
    chk("Q1 自由字母 g + 拖 m ⇒ 合成 mg（glyphs == [m,g]）",
        len(s1["free"]) == 0 and len(s1["bodies"]) == 1 and s1["bodies"][0]["glyphs"] == "mg",
        "free=%s bodies=%s" % (s1["free"], s1["bodies"]))

    # Q4：落地反馈（#ring 是否拿到 go 类）
    ringGo_ok = pg.evaluate("""()=>{var r=document.getElementById('ring');
      return r? r.classList.contains('go') : null;}""")
    chk("Q4 放下后有落地反馈（#ring 带 go 类）", ringGo_ok is True, "ring.go=%s" % ringGo_ok)

    # Q2：右键改过数值的 g + 拖 m
    pg.evaluate("()=>{try{clearAll();}catch(e){}}"); pg.wait_for_timeout(200)
    drag(pg, src["g"], {"x":600,"y":420})
    gp = pg.evaluate("""()=>{var o=null;document.querySelectorAll('.char').forEach(function(e){
      var t=(e.textContent||'').trim();var r=e.getBoundingClientRect();
      if(t==='g'&&r.width>0&&r.y>100)o={x:r.x+r.width/2,y:r.y+r.height/2};});return o;}""")
    pg.mouse.click(gp["x"], gp["y"], button="right"); pg.wait_for_timeout(500)
    menu = pg.evaluate("""()=>{var out=[];document.querySelectorAll('.menu-item').forEach(function(e){
      var r=e.getBoundingClientRect();if(r.width>0)out.push({t:(e.textContent||'').trim(),
        x:r.x+r.width/2,y:r.y+r.height/2});});return out;}""")
    par = next((m for m in menu if "参数" in m["t"]), None)
    if par:
        pg.mouse.click(par["x"], par["y"]); pg.wait_for_timeout(600)
        inp = pg.evaluate("""()=>{var o=null;document.querySelectorAll('#pbox input').forEach(function(e){
          var r=e.getBoundingClientRect(); if(r.width>0&&!o)o={x:r.x+r.width/2,y:r.y+r.height/2};});return o;}""")
        if inp:
            pg.mouse.click(inp["x"], inp["y"]); pg.wait_for_timeout(200)
            pg.keyboard.press("Control+A"); pg.keyboard.type("1200"); pg.keyboard.press("Enter")
            pg.wait_for_timeout(400)
        pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    B = pg.evaluate("""()=>{var B=bodies.filter(b=>!b.dead)[0];return B?{x:B.x,y:B.y}:null;}""")
    if B:
        drag(pg, src["m"], B)
        s2 = state(pg)
        print("  Q2 结果: free=%s bodies=%s" % (s2["free"], s2["bodies"]))
        chk("Q2 改过数值的 g + 拖 m ⇒ 仍能合成 mg",
            len(s2["bodies"]) == 1 and s2["bodies"][0]["glyphs"] == "mg",
            "bodies=%s" % s2["bodies"])
    else:
        chk("Q2 改过数值的 g + 拖 m ⇒ 仍能合成 mg", False, "promote 后没有体")
    br.close()

chk("Q5 无 JS 异常", not errs, "无" if not errs else errs[:2])
print("================================\nR143Z35: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z35_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)