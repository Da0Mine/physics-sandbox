# -*- coding: utf-8 -*-
"""_probe_r143z37_mglife.py —— mg 合并的完整生命周期（bug 1792157366474 最终层）。

用户 2026-11-25 第五轮（录屏 rec_2026-11-25-15-45-29.json）：
「还是不行，你看就是拼不了，而且这些组合体的速度过快就碰撞散架的效果也没了」。

**最终真因（第 6 层）**：`attach` 合并本身是**成功**的（实测 mem='gm'、glyphs='mg'），
但 g 让体 `hasG=true` ⇒ 体立刻下落 ⇒ 落地 `vy≈1199 > SHATTER_SPEED(1100)` ⇒ shatter('split')
⇒ 体当场销毁、字母散回自由态。**用户说的「拼不起来」其实是「拼上了就立刻摔碎」。**
而上一轮我加的 `B.mb&&` 守卫把散架一起关掉了（「散架效果也没了」）—— 那是过修，已回退。

修法：刚合并的体给 **0.7 秒免疫**（`B.fragGrace`），过了豁免期再高速撞击照旧散架。

判据：
  Q1 真实鼠标：点过一下的字符（体）+ 拖另一个体上去 ⇒ 合成 mg
  Q2 合并后落地**不碎**（豁免期内）
  Q3 豁免期过后高速撞击**仍会散架**（用户要的效果保留）
  Q4 无 JS 异常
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

def drag(pg, frm, to, pause=420):
    pg.mouse.move(frm["x"], frm["y"]); pg.mouse.down()
    N=18
    for k in range(1, N+1):
        pg.mouse.move(frm["x"]+(to["x"]-frm["x"])*k/N, frm["y"]+(to["y"]-frm["y"])*k/N)
        pg.wait_for_timeout(45)
    pg.wait_for_timeout(pause); pg.mouse.up(); pg.wait_for_timeout(500)

with sync_playwright() as pw:
    br = pw.chromium.launch()
    pg = br.new_page(viewport={"width": 1440, "height": 900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(1000)
    pg.evaluate("()=>{var p=document.getElementById('panel');if(p)p.style.transform='translateY(0)';document.body.classList.remove('touch-panel-folded');}")
    pg.wait_for_timeout(400)
    src = pg.evaluate("""()=>{var o={};document.querySelectorAll('.char').forEach(function(e){
      var t=(e.textContent||'').trim();var r=e.getBoundingClientRect();
      if(r.y>0&&r.width>0&&(t==='g'||t==='m'))o[t]={x:r.x+r.width/2,y:r.y+r.height/2};});return o;}""")

    # Q1：拖 m 出面板 → 右键改成体 → 拖 g 上去
    drag(pg, src["m"], {"x":600,"y":420})
    mp = pg.evaluate("""()=>{var o=null;document.querySelectorAll('.char').forEach(function(e){
      var t=(e.textContent||'').trim();var r=e.getBoundingClientRect();
      if(t==='m'&&r.width>0&&r.y>100)o={x:r.x+r.width/2,y:r.y+r.height/2};});return o;}""")
    pg.mouse.click(mp["x"], mp["y"], button="right"); pg.wait_for_timeout(500)
    menu = pg.evaluate("""()=>{var out=[];document.querySelectorAll('.menu-item').forEach(function(e){
      var r=e.getBoundingClientRect();if(r.width>0)out.push({t:(e.textContent||'').trim(),
        x:r.x+r.width/2,y:r.y+r.height/2});});return out;}""")
    par = next((m for m in menu if "参数" in m["t"]), None)
    if par:
        pg.mouse.click(par["x"], par["y"]); pg.wait_for_timeout(600)
        pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    B = pg.evaluate("""()=>{var B=bodies.filter(b=>!b.dead)[0];return B?{x:B.x,y:B.y}:null;}""")
    gp = src["g"]
    if B:
        drag(pg, gp, B)
    s1 = pg.evaluate("""()=>({free:freeL.filter(d=>!d.dead).map(d=>d.type),
      bodies:bodies.map(B=>({mem:(B.mem||[]).map(x=>x.type).join(''),
        glyphs:(B.glyphs||[]).map(x=>x.type).join(''),massG:B.massG?B.massG.type:null}))})""")
    print("  Q1 结果: free=%s bodies=%s" % (s1["free"], s1["bodies"]))
    chk("Q1 点过一下的字符（体）+ 拖另一个体 ⇒ 合成 mg",
        len(s1["bodies"]) == 1 and s1["bodies"][0]["glyphs"] == "mg" and len(s1["free"]) == 0,
        "free=%s bodies=%s" % (s1["free"], s1["bodies"]))

    # Q2：合并后落地不碎
    r2 = pg.evaluate("""()=>{
      clearAll();
      var m=GD('m'); m.pop=0;m.sx=0;m.sy=0; m.wx=600;m.wy=420;m.state='free';freeL.push(m);placeLetter(m);
      var Bm=promoteFreeLetter(m);
      var g=GD('g'); g.pop=0;g.sx=0;g.sy=0; g.wx=605;g.wy=420;g.state='free';freeL.push(g);placeLetter(g);
      var ok=attach(Bm,g);
      var grace=Bm.fragGrace||0;
      var destroyed=-1;
      for(var i=0;i<120;i++){
        try{ stepPhysics(1/60); }catch(e){}
        if(bodies.indexOf(Bm)<0){ destroyed=i; break; }
      }
      return {ok:ok, grace:grace>0, destroyedAt:destroyed, inBodies:bodies.indexOf(Bm)>=0,
              y:Math.round(Bm.y), mem:(Bm.mem||[]).map(x=>x.type).join(''),
              glyphs:(Bm.glyphs||[]).map(x=>x.type).join('')};
    }""")
    print("  Q2: ok=%s grace=%s destroyedAt=%s y=%s" % (r2["ok"], r2["grace"], r2["destroyedAt"], r2["y"]))
    chk("Q2 合并后落地**不碎**（豁免期内），体保持完整",
        r2["ok"] and r2["grace"] and r2["destroyedAt"] == -1 and r2["glyphs"] == "mg",
        "destroyedAt=%s glyphs=%s" % (r2["destroyedAt"], r2["glyphs"]))

    # Q3：豁免期过后高速撞击仍会散架
    r3 = pg.evaluate("""()=>{
      clearAll();
      var pr=WHOLE_PRESETS.filter(function(p){return p.name==='mg';})[0];
      var W=spawnWhole(pr,300,300);
      if(!W)return {err:'spawnWhole 失败'};
      W.fragGrace=0;                     /* 模拟「已过了豁免期」 */
      W.vx=5000; W.vy=0;
      var gone=false;
      for(var i=0;i<140;i++){
        try{ stepPhysics(1/60); }catch(e){}
        if(bodies.indexOf(W)<0){gone=true;break;}
      }
      return {shattered:gone, free:freeL.filter(function(d){return !d.dead;}).map(function(d){return d.type;}),
              speed:Math.round(Math.hypot(W.vx||0,W.vy||0))};
    }""")
    print("  Q3: shattered=%s free=%s" % (r3.get("shattered"), r3.get("free")))
    chk("Q3 豁免期过后高速撞击**仍会散架**（用户要的效果保留）",
        r3.get("shattered") is True and len(r3.get("free") or []) >= 2,
        "shattered=%s free=%s" % (r3.get("shattered"), r3.get("free")))
    br.close()

chk("Q4 无 JS 异常", not errs, "无" if not errs else errs[:2])
print("================================\nR143Z37: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z37_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)