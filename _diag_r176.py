# -*- coding: utf-8 -*-
# _diag_r176.py —— 绳传力语义现状：拖吊物时，绳到底"拉不拉得住"
#   夹具：天花板(固定) ── 绳(len≈200) ── 方块(可动，吊着)
#   判据（末态 + 绝对量）：
#     · 把方块横向拖到「端距 > 绳长」的位置 ⇒ 绳应把它拉住：
#         端距 |e1-e0| 应 ≈ 绳长（≤ len+5），且方块**不能**停在被拖到的地方（落后指针）
#     · 对照：往绳长以内拖 ⇒ 应自由跟手（绳不干预）
import os, sys
from playwright.sync_api import sync_playwright
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = """()=>{
  closeMenu&&closeMenu();
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  for(var k=freeL.length-1;k>=0;k--)killLetter(freeL[k]);
  PHYS_MODE='uni';TIME_SCALE=1;TOOL.mode=null;
  if(grab){grab.kind=null;grab.obj=null;}window.__ptrDown=false;
  placeDevice('ground',600,900);
  var ceil=mkBoundary([[440,160],[560,160],[560,200],[440,200]],{shape:'poly',closed:true});
  ceil.fixed=true;if(ceil.mb)Matter.Body.setStatic(ceil.mb,true);
  var box=mkBoundary([[470,340],[530,340],[530,400],[470,400]],{shape:'poly',closed:true});
  Matter.Sleeping.set(box.mb,false);
  var rope=makeRope(500,200,500,340);
  rope.anc=[{B:ceil},{B:box}];
  springAnchorOffset(rope,0);springAnchorOffset(rope,1);
  window.__ceil=ceil;window.__box=box;window.__rope=rope;
  return {len:+rope.len.toFixed(1),box:[Math.round(box.x),Math.round(box.y)],
          de:+Math.hypot(rope.e1.x-rope.e0.x,rope.e1.y-rope.e0.y).toFixed(1)};}"""

STATE = """()=>{var r=window.__rope,b=window.__box;
  return {bx:Math.round(b.x),by:Math.round(b.y),
          e0:[Math.round(r.e0.x),Math.round(r.e0.y)],e1:[Math.round(r.e1.x),Math.round(r.e1.y)],
          de:Math.round(Math.hypot(r.e1.x-r.e0.x,r.e1.y-r.e0.y)),len:Math.round(r.len),
          anc:[!!(r.anc&&r.anc[0]),!!(r.anc&&r.anc[1])]};}"""

def drag(pg, tx, ty, label):
    # ★按下点必须落在**墨线**上（W 体只认 nearInk，按空心方框正中间抓不到 —— R57 的设计）
    # ★按下点取**下边缘**：① 必须在墨线上（W 体只认 nearInk）② 必须远离绳端 e1（落在上边缘）
    #   否则 S 族的「整条线圈 ±SPR_GRAB 可抓」会把这次按下判成**抓绳**（实测 grab.obj='S'）。
    c = pg.evaluate("()=>[Math.round(window.__box.x),Math.round(window.__box.y+window.__box.hh)]")
    # 用真鼠标按住方块：按下点取方块质心（canvas 命中靠 AABB）
    pg.evaluate("""([x,y])=>{var el=document.elementFromPoint(x,y)||document.body;
      el.dispatchEvent(new PointerEvent('pointerdown',{clientX:x,clientY:y,pointerType:'mouse',button:0,
        bubbles:true,cancelable:true,isPrimary:true}));}""", c)
    g = pg.evaluate("()=>({k:grab.kind,obj:grab.obj?(grab.obj.kind||'?'):null})")
    for i in range(1, 9):
        pg.evaluate("""([x,y])=>{document.dispatchEvent(new PointerEvent('pointermove',{clientX:x,clientY:y,
          pointerType:'mouse',bubbles:true,cancelable:true,isPrimary:true}));}""",
                    [c[0] + (tx - c[0]) * i / 8.0, c[1] + (ty - c[1]) * i / 8.0])
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(400)       # 按住不动，看绳把它拽回去多少
    s = pg.evaluate(STATE)
    off = pg.evaluate("()=>({gx:grab.gx,gy:grab.gy})") if pg.evaluate("()=>!!(grab&&grab.kind)") else {"gx": 0, "gy": 0}
    # 「若绳不干预，方块本该在哪」= 指针 − 抓取偏移；实测与该位置的偏差 = 绳拽住的量
    s["want"] = [round(tx - off["gx"]), round(ty - off["gy"])]
    s["lag_held"] = round(((s["want"][0] - s["bx"]) ** 2 + (s["want"][1] - s["by"]) ** 2) ** 0.5)
    pg.evaluate("""([x,y])=>{document.dispatchEvent(new PointerEvent('pointerup',{clientX:x,clientY:y,
      pointerType:'mouse',button:0,bubbles:true,cancelable:true,isPrimary:true}));}""", [tx, ty])
    pg.wait_for_timeout(300)
    s2 = pg.evaluate(STATE)
    lag = ((tx - s2["bx"]) ** 2 + (ty - s2["by"]) ** 2) ** 0.5
    print("  %s: 按下grab=%s/%s  拖到(%d,%d) ⇒ 按住时 方块(%d,%d) 自由位置应为(%d,%d) 被拽住=%dpx  端距=%d/绳长=%d"
          % (label, g["k"], g["obj"], tx, ty, s["bx"], s["by"], s["want"][0], s["want"][1],
             s["lag_held"], s["de"], s["len"]))
    return s, s2, lag

with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": 1200, "height": 860})
    pg.on("pageerror", lambda ex: print("  [PAGEERROR]", str(ex)[:160]))
    pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
    pg.wait_for_timeout(900)
    s0 = pg.evaluate(SETUP)
    print("夹具: 绳长=%s  方块=%s  初始端距=%s  锚定=%s" % (s0["len"], s0["box"], s0["de"], [True, True]))
    # ① 绳长以内（横向 80px ⇒ 端距 ≈ sqrt(140²+80²)=161 < 200）⇒ 应自由跟手
    a1, a2, lag1 = drag(pg, 580, 370, "① 绳长内 拖到(580,370)")
    pg.evaluate(SETUP); pg.wait_for_timeout(400)
    # ② 超出绳长（横向 240px ⇒ 端距 ≈ sqrt(140²+240²)=278 > 200）⇒ 绳应拉住
    b1, b2, lag2 = drag(pg, 740, 370, "② 超绳长 拖到(740,370)")
    print()
    # 判据一律取**按住时**（松手后吊物会像单摆一样荡开，那个位移不是"绳拽住的量"）
    print("  · ① 绳长内应跟手 ⇒ 被拽住=%.0fpx（应 ≤15） 端距=%d/绳长=%d  %s"
          % (a1["lag_held"], a1["de"], a1["len"], "OK" if a1["lag_held"] <= 15 else "★绳长内也把物体拽住了"))
    print("  · ② 超绳长应被拉住 ⇒ 被拽住=%.0fpx（应 ≥60） 端距=%d/绳长=%d（应≈绳长，即绷直）  %s"
          % (b1["lag_held"], b1["de"], b1["len"],
             "OK（绳传力生效）" if (b1["lag_held"] >= 60 and abs(b1["de"] - b1["len"]) <= 8) else "★绳没传力"))
    br.close()
print("DONE")
