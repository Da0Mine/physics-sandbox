# -*- coding: utf-8 -*-
# _diag_r172.py —— 「右键/长按一次后抓不动」根因验证
#   假说：赋予型字符(v/a/q/t)被 promoteFreeLetter 造「临时参数宿主」时把 d.inBody 置 true，
#         而 placeLetter/syncGlyphs 对 inBody 的字母**按宿主槽位摆位**；宿主是 _paramOnly（不上场、
#         不积分）⇒ 元素被钉死在 promote 那一刻的位置，与字母真实 wx/wy 脱钩 ⇒
#         ① 元素停在原地不动（看着"抓不动"）② 它挡住画布的 pointerdown，抓到的是被钉住的元素。
#   判据（解析式、末态）：
#     A 元素中心 == 字母 wx/wy（promote 之后仍成立）
#     B 拖拽 100px 后元素中心位移 ≈100px
#     C 面板(dock)右键 t 之后仍留在面板里（state 仍 'dock'）
import os, sys
from playwright.sync_api import sync_playwright
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

def pd(pg, x, y, btn=0, ty='mouse'):
    pg.evaluate("""([x,y,b,t])=>{var el=document.elementFromPoint(x,y)||document.body;
      el.dispatchEvent(new PointerEvent('pointerdown',{clientX:x,clientY:y,button:b,pointerType:t,
        bubbles:true,cancelable:true,isPrimary:true}));}""", [x, y, btn, ty])

def pm(pg, x, y, ty='mouse'):
    pg.evaluate("""([x,y,t])=>{document.dispatchEvent(new PointerEvent('pointermove',{clientX:x,clientY:y,
      pointerType:t,bubbles:true,cancelable:true,isPrimary:true}));}""", [x, y, ty])

def pu(pg, x, y, btn=0, ty='mouse'):
    pg.evaluate("""([x,y,b,t])=>{var el=document.elementFromPoint(x,y)||document.body;
      el.dispatchEvent(new PointerEvent('pointerup',{clientX:x,clientY:y,button:b,pointerType:t,
        bubbles:true,cancelable:true,isPrimary:true}));}""", [x, y, btn, ty])

with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": 1200, "height": 860})
    pg.on("pageerror", lambda ex: print("  [PAGEERROR]", str(ex)[:160]))
    pg.goto("file:///" + os.path.abspath(HTML).replace("\\", "/"))
    pg.wait_for_timeout(900)

    # ---------- A/B：画布上的自由字符 a，走右键(promote) → 再看元素是否跟随 ----------
    setup = pg.evaluate("""()=>{
      for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
      for(var k=freeL.length-1;k>=0;k--)killLetter(freeL[k]);
      PHYS_MODE='uni';TIME_SCALE=1;
      if(typeof setToolMode==='function')setToolMode(null);
      var d=GD('a');d.state='free';d.wx=600;d.wy=300;d.vx=0;d.vy=0;d.pop=0;
      freeL.push(d);placeLetter(d);
      window.__D=d;
      var r=d.el.getBoundingClientRect();
      return {sid:specIdForLetter(d),state:d.state,
              rect:[+(r.left+r.width/2).toFixed(1),+(r.top+r.height/2).toFixed(1)],
              wh:[+r.width.toFixed(0),+r.height.toFixed(0)]};}""")
    print("A0 自由字符 a: specId=%s state=%s 元素中心=%s 尺寸=%s" %
          (setup["sid"], setup["state"], setup["rect"], setup["wh"]))

    # —— 真实右键通道：派发 contextmenu（产品在 el 上监听）——
    rc = pg.evaluate("""()=>{var d=window.__D,r=d.el.getBoundingClientRect();
      var x=r.left+r.width/2,y=r.top+r.height/2;
      d.el.dispatchEvent(new MouseEvent('contextmenu',{clientX:x,clientY:y,button:2,
        bubbles:true,cancelable:true}));
      var r1=d.el.getBoundingClientRect();
      return {menuOn:document.getElementById('menu').classList.contains('on'),
              inBody:!!d.inBody,hasBody:!!d.body,state:d.state,
              bodyXY:d.body?[+d.body.x.toFixed(1),+d.body.y.toFixed(1)]:null,
              inBodies:d.body?(bodies.indexOf(d.body)>=0):null,
              rect:[+(r1.left+r1.width/2).toFixed(1),+(r1.top+r1.height/2).toFixed(1)]};}""")
    print("A1 右键后: 菜单开=%s d.inBody=%s 有宿主=%s state=%s 宿主pos=%s 宿主在场=%s 元素中心=%s" %
          (rc["menuOn"], rc["inBody"], rc["hasBody"], rc["state"], rc["bodyXY"], rc["inBodies"], rc["rect"]))

    # 把字母挪到 (760,300) 再跑一次 syncGlyphs —— 元素中心应跟到 760
    mv = pg.evaluate("""()=>{var d=window.__D;d.wx=760;d.wy=300;syncGlyphs();
      var r=d.el.getBoundingClientRect();
      return {wx:d.wx,wy:d.wy,rect:[+(r.left+r.width/2).toFixed(1),+(r.top+r.height/2).toFixed(1)]};}""")
    dxA = abs(mv["rect"][0] - 760.0)
    print("A2 字母 wx=%s → 元素中心=%s  偏差=%.1fpx  %s" %
          (mv["wx"], mv["rect"], dxA, "OK" if dxA <= 6 else "★元素被钉住（不跟随）"))

    # ---------- B：端到端拖拽 —— 按住元素拖 100px，看元素中心是否跟着走 ----------
    pg.evaluate("""()=>{var d=window.__D;d.wx=600;d.wy=300;d.vx=0;d.vy=0;syncGlyphs();}""")
    pg.wait_for_timeout(60)
    c0 = pg.evaluate("""()=>{var d=window.__D,r=d.el.getBoundingClientRect();
      return [+(r.left+r.width/2).toFixed(1),+(r.top+r.height/2).toFixed(1)];}""")
    pd(pg, c0[0], c0[1]); pg.wait_for_timeout(16)
    g1 = pg.evaluate("()=>({kind:grab.kind,isSame:grab.obj===window.__D})")
    for i in range(1, 6):
        pm(pg, c0[0] + i * 20, c0[1]); pg.wait_for_timeout(16)
    c1 = pg.evaluate("""()=>{var d=window.__D,r=d.el.getBoundingClientRect();
      return [+(r.left+r.width/2).toFixed(1),+(r.top+r.height/2).toFixed(1)];}""")
    pu(pg, c0[0] + 100, c0[1])
    moved = c1[0] - c0[0]
    print("B  按下 grab=%s(命中本字母=%s) 拖 +100px ⇒ 元素中心 %s → %s  位移=%.1fpx  %s" %
          (g1["kind"], g1["isSame"], c0, c1, moved, "OK" if abs(moved - 100) <= 15 else "★元素不跟手（抓不动）"))

    # ---------- C：面板(dock)右键 t —— 不应把面板字符变成画布自由字符 ----------
    pg.evaluate("()=>{window.closeMenu&&closeMenu();}")
    dock = pg.evaluate("""()=>{
      var t=null;
      for(var i=0;i<ALL.length;i++){if(ALL[i].ch==='t'&&ALL[i].state==='dock'){t=ALL[i];break;}}
      if(!t)return {none:true};
      window.__T=t;
      var r=t.el.getBoundingClientRect();
      t.el.dispatchEvent(new MouseEvent('contextmenu',{clientX:r.left+r.width/2,clientY:r.top+r.height/2,
        button:2,bubbles:true,cancelable:true}));
      return {stateAfter:t.state,inPanel:t.el.parentNode===document.getElementById('panel'),
              menuOn:document.getElementById('menu').classList.contains('on'),hasBody:!!t.body};}""")
    if dock.get("none"):
        print("C  面板里没有 dock 态的 t（跳过）")
    else:
        ok = (dock["stateAfter"] == 'dock') and dock["inPanel"] and dock["menuOn"]
        print("C  面板右键 t: state后=%s 仍在面板=%s 菜单开=%s 有宿主=%s  %s" %
              (dock["stateAfter"], dock["inPanel"], dock["menuOn"], dock["hasBody"],
               "OK" if ok else "★面板字符被变成画布字符/丢槽"))
    br.close()
print("DONE")
