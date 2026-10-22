# -*- coding: utf-8 -*-
"""只读诊断（R286）：`s2_rise_end.png` 里 Ek 字形被拉开 + 出现黑方块。

★现象（人工看图 `s2_rise_end.png`）：
   rise 末尾的 Ek 渲染成 `m  v ²`（字距明显散开）、分数线变成一根**短黑杠**，
   并在其上出现一个**实心黑方块**；而 s1（上升途中）/s4（build 期）的 Ek 都正常。

★为什么必须查：这是**当前产品**（md5 6bddf8ef…）在用户四条抱怨的①「mv²/2 一直不消失」
   这条路径上的**真实观感**。如果 Ek 在 rise 末尾被画坏，「一直不消失」就只满足了
   「元素还在」而不是「还是那个式子」。

★量法（原子取数，同一次 evaluate 里取完）：
   ① Ek 每个 glyph 的 getBoundingClientRect（宽高/左上/字号/opacity/transform）
   ② Ek 的 `sc` / `pop` / `infl` / `orb` / `st.bar`
   ③ 画布上「近黑」像素的 bbox（黑方块若在 canvas 上会被抓到）
   ④ DOM 里 `.fracbar` / `.bcharg` 的 bbox
   ★注意世界坐标 ≠ 屏幕坐标：canvas 有 CSS 缩放（cvCss vs 内部尺寸），
     所以 canvas 像素 bbox 要按比例折算回 CSS 像素才能和 DOM bbox 比。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig              # noqa: E402
from _harness import dock_center  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
SHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_shot_r286")
if not os.path.isdir(SHOT):
    os.makedirs(SHOT)

FIX_EK = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  var ps=null,name='';
  for(var k=0;k<WHOLE_PRESETS.length;k++){
    var q=WHOLE_PRESETS[k];
    if(q.mem&&q.mem.length===3&&!/frac/.test(String(q.tex))&&q.mem[0]===HALF
       &&q.mem[1]==='v'&&q.mem[2]==='v'){ps=q;name=String(q.name);break;}
  }
  if(!ps)return {found:false};
  var Ek=spawnWhole(ps,700,420);
  window.__Ek=Ek;
  return {found:true,preset:name,isEk:bossIsEk(Ek)};
}"""


def light_on(pg):
    c = dock_center(pg, "v")
    if not c:
        return False
    pg.mouse.click(c[0], c[1], button="right")
    pg.wait_for_timeout(220)
    p = pg.evaluate(
        """()=>{var it=document.querySelector('#menu [data-act="param"]');
             if(!it||it.classList.contains('hide'))return null;
             var r=it.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];}""")
    if not p:
        return False
    pg.mouse.click(p[0], p[1])
    pg.wait_for_timeout(240)
    n = pg.evaluate(
        """()=>{for(var i=0;i<paramRows.length;i++){
             if(paramRows[i].spec.key==='vsize'){
               var r=paramRows[i].nu.getBoundingClientRect();
               return [r.x+r.width/2,r.y+r.height/2];}}
           return null;}""")
    if not n:
        return False
    pg.mouse.click(n[0], n[1])
    pg.keyboard.press("c")
    pg.wait_for_timeout(160)
    return True


def close_panel(pg):
    pg.mouse.click(420, 800)
    pg.wait_for_timeout(160)


def drop_v(pg, tx, ty):
    c = dock_center(pg, "v")
    if not c:
        return False
    pg.mouse.move(c[0], c[1])
    pg.wait_for_timeout(50)
    pg.mouse.down()
    pg.wait_for_timeout(50)
    pg.mouse.move((c[0] + tx) / 2, (c[1] + ty) / 2, steps=16)
    pg.mouse.move(tx, ty, steps=16)
    pg.wait_for_timeout(80)
    pg.mouse.up()
    pg.wait_for_timeout(140)
    return True


JF = r"""()=>{
  function R(e){var r=e.getBoundingClientRect();
    return {l:+r.left.toFixed(1),t:+r.top.toFixed(1),
            w:+r.width.toFixed(1),h:+r.height.toFixed(1)};}
  var Ek=window.__Ek;if(!Ek)return null;
  var out={ph:BOSS?BOSS.ph:null,t:BOSS?+BOSS.t.toFixed(3):null,
           x:+Ek.x.toFixed(1),y:+Ek.y.toFixed(1),
           sc:Ek.sc,pop:+(Ek.pop||0).toFixed(3),infl:Ek.infl,
           bhFade:Ek.bhFade,dead:!!Ek.dead,frozen:!!Ek._bossFrozen,
           hasBar:!!(Ek.st&&Ek.st.bar&&!Ek.st.bar.dead),
           barW:Ek.st&&Ek.st.bar?Ek.st.bar.w:null,
           gl:[],frac:[],charg:[]};
  for(var i=0;i<(Ek.glyphs||[]).length;i++){
    var g=Ek.glyphs[i];
    if(!g||g.dead||!g.el)continue;
    var cs=getComputedStyle(g.el);
    out.gl.push({i:i,type:String(g.type),txt:(g.el.textContent||'').slice(0,4),
                 r:R(g.el),fs:cs.fontSize,op:cs.opacity,
                 disp:cs.display,vis:cs.visibility,tr:cs.transform});}
  var fs=Ek.el?Ek.el.querySelectorAll('.fracbar,.mfrac,.mnum,.mden'):[];
  for(var k=0;k<fs.length;k++){
    var e=fs[k],cs2=getComputedStyle(e);
    out.frac.push({cls:e.className,parent:e.parentElement?e.parentElement.className:'',
                   r:R(e),bg:cs2.backgroundColor,op:cs2.opacity,disp:cs2.display});}
  /* 画布近黑像素 bbox（含把内部像素折算成 CSS 像素） */
  var cvs=document.getElementById('cv');
  var r2=cvs.getBoundingClientRect();
  out.cvCss={w:+r2.width.toFixed(1),h:+r2.height.toFixed(1),
             iw:cvs.width,ih:cvs.height};
  out.cvScaleX=+(cvs.width/r2.width).toFixed(4);
  out.cvScaleY=+(cvs.height/r2.height).toFixed(4);
  var ctx=cvs.getContext('2d');
  var Wc=cvs.width,Hc=cvs.height;
  var img;
  try{img=ctx.getImageData(0,0,Wc,Hc).data;}catch(e){return out;}
  var minx=1e9,miny=1e9,maxx=-1,maxy=-1,n=0;
  for(var y=0;y<Hc;y+=2){
    for(var x=0;x<Wc;x+=2){
      var o=(y*Wc+x)*4;
      if(img[o+3]>200&&img[o]<60&&img[o+1]<60&&img[o+2]<60){
        n++;if(x<minx)minx=x;if(x>maxx)maxx=x;
        if(y<miny)miny=y;if(y>maxy)maxy=y;}}}
  out.inkCanvas={n:n,bbox:(n?[minx,miny,maxx,maxy]:null)};
  if(n){
    var sx=cvs.width/r2.width,sy=cvs.height/r2.height;
    out.inkCss=[+(minx/sx).toFixed(1),+(miny/sy).toFixed(1),
                +(maxx/sx).toFixed(1),+(maxy/sy).toFixed(1)];}
  return out;}"""


def dump(tag, d):
    if not d:
        print("  [%s] <null>" % tag)
        return
    print("\n---- %s ----" % tag)
    print("  ph=%s t=%s  Ek(x,y)=(%s,%s) sc=%s pop=%s infl=%s frozen=%s hasBar=%s barW=%s"
          % (d["ph"], d["t"], d["x"], d["y"], d["sc"], d["pop"], d["infl"],
             d["frozen"], d["hasBar"], d["barW"]))
    for g in d["gl"]:
        print("   glyph[%d] type=%-4s txt=%-4r r=(%s,%s, %sx%s) fs=%s op=%s disp=%s vis=%s"
              % (g["i"], g["type"], g["txt"], g["r"]["l"], g["r"]["t"],
                 g["r"]["w"], g["r"]["h"], g["fs"], g["op"], g["disp"], g["vis"]))
    for f in d["frac"]:
        print("   frac cls=%-22s parent=%-10s r=(%s,%s, %sx%s) bg=%s op=%s disp=%s"
              % (f["cls"], f["parent"], f["r"]["l"], f["r"]["t"],
                 f["r"]["w"], f["r"]["h"], f["bg"], f["op"], f["disp"]))
    print("   canvas: css=%sx%s 内部=%sx%s scale=(%s,%s)"
          % (d["cvCss"]["w"], d["cvCss"]["h"], d["cvCss"]["iw"], d["cvCss"]["ih"],
             d["cvScaleX"], d["cvScaleY"]))
    print("   ink(canvas px)=%s n=%s   ink(CSS px)=%s"
          % (d["inkCanvas"]["bbox"], d["inkCanvas"]["n"], d.get("inkCss")))


print("=" * 92)
print("R286 诊断：rise 末尾 Ek 字形被拉开 / 黑方块")
print("=" * 92)

with Rig(html=HTML, viewport=(1400, 900), headless=True) as r:
    pg = r.page
    r.build(FIX_EK)
    light_on(pg)
    close_panel(pg)
    dump("融合前", r.probe(JF))

    for n in (1, 2, 3):
        p = pg.evaluate("()=>[window.__Ek.x,window.__Ek.y]")
        drop_v(pg, p[0], p[1])
        r.tick(12)
    r.tick(30)

    # rise 途中 / 末尾逐帧
    for i in range(200):
        s = r.probe("()=>BOSS?BOSS.ph:null")
        if s != "rise":
            break
        if i in (6, 18, 40, 70):
            dump("rise 第 %d 帧" % i, r.probe(JF))
        r.tick(1)
    dump("rise 结束态", r.probe(JF))
    pg.screenshot(path=os.path.join(SHOT, "a_rise_end.png"))

    r.tick(2)
    pg.screenshot(path=os.path.join(SHOT, "b_after2.png"))
    dump("rise 后 +2 帧", r.probe(JF))

    print("\n[errors] %s" % r.errors())
print("\n截图: %s" % SHOT)
