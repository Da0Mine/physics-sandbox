# -*- coding: utf-8 -*-
"""一次性：验证 bug `1791138871622`「r 复制成 m、**一调参数 r 就消失**」的后半句。
只读产品，不写任何产品文件。

路径（全部走产品自己的入口，不用合成 pointer 事件）：
  1) 造自由字母 r（GD + placeLetter）；
  2) promoteFreeLetter + openMenu → 点 DOM 里的「复制」→ 副本 d2（R132-11 后应是**同字符自由字母**）；
  3) 右键副本：promoteFreeLetter + openMenu(B2,d2) → 点 [data-act="param"] → openParams；
     读 paramDefForLetter(B2,d2)（含 r 应给 scale）；
  4) 走产品自己的 applyParam(paramBody, PARAM_DEFS['scale'], 2)（= 拖滑块那条路）；
  5) 检查副本 r 是否仍在（dead / 在场上 / 仍在 B2.mem / display 非 none）。
  6) 对**原字母**做同样的调参，作为对照。
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

JS_SETUP = r"""
()=>{
  var d=GD('r');
  d.cat=1;d.pop=0;d.state='free';d.wx=430;d.wy=320;d.vx=0;d.vy=0;
  if(freeL.indexOf(d)<0)freeL.push(d);
  placeLetter(d);
  window.__SRC=d;
  var mb=promoteFreeLetter(d);            // 右键前的 promote
  if(!mb)return {err:'promote-null'};
  var before=[];for(var i=0;i<ALL.length;i++){if(!ALL[i].dead)before.push(ALL[i]);}
  openMenu(mb.x||430,mb.y||320,mb,d);
  var it=menu.querySelector('[data-act="copy"]');
  if(!it)return {err:'no-copy'};
  it.click();
  var fresh=[];
  for(var j=0;j<ALL.length;j++){var w=ALL[j];if(!w.dead&&before.indexOf(w)<0)fresh.push(w);}
  window.__FRESH=fresh;
  var field=[];for(var k=0;k<ALL.length;k++){var z=ALL[k];if(!z.dead&&z.state!=='dock')field.push(z.ch);}
  return {fresh:fresh.map(function(z){return z.ch;}), field:field};
}
"""

# 对某个字母走「右键 → 参数 → 改 scale」
JS_PARAM = r"""
(tag)=>{
  var d=(tag==='copy')?window.__FRESH[0]:window.__SRC;
  if(!d)return {err:'no-letter'};
  var B=promoteFreeLetter(d);
  if(!B)return {err:'promote-null'};
  var ids=paramDefForLetter(B,d);
  openMenu(d.wx||430,d.wy||320,B,d);
  var pb=menu.querySelector('[data-act="param"]');
  if(!pb)return {err:'no-param-btn', ids:ids};
  var hidden=pb.classList.contains('hide');
  pb.click();
  var before={dead:!!d.dead, inMem:B.mem.indexOf(d)>=0, display:(d.el?d.el.style.display:'?')};
  var spec=(typeof PARAM_DEFS!=='undefined'&&PARAM_DEFS['scale'])?PARAM_DEFS['scale']:null;
  if(!spec)return {err:'no-spec'};
  applyParam(paramBody||B,spec,2);
  window['__'+tag]=d; window['__B'+tag]=B;
  return {ids:ids, paramHidden:hidden, before:before,
          scaleParam:(paramBody||B).scaleParam,
          hw:(paramBody||B).hw, hh:(paramBody||B).hh};
}
"""

JS_CHECK = r"""
(tag)=>{
  var B=window['__B'+tag], d=window['__'+tag];
  var onField=false;
  for(var i=0;i<ALL.length;i++){if(ALL[i]===d){onField=true;break;}}
  return {dead:!!(d&&d.dead), onField:onField,
          inMem:!!(B&&B.mem&&B.mem.indexOf(d)>=0),
          inGlyph:!!(B&&B.glyphs&&B.glyphs.indexOf(d)>=0),
          display:(d&&d.el)?(d.el.style.display||''):'?',
          opacity:(d&&d.el)?(d.el.style.opacity||''):'?',
          glyphs:B?B.glyphs.map(function(g){return g.type;}):null,
          mem:B?B.mem.map(function(g){return g.type;}):null,
          scaleParam:B?B.scaleParam:null, hw:B?Math.round(B.hw||0):null};
}
"""

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 860})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_function("typeof openMenu === 'function'", timeout=30000)
    pg.wait_for_timeout(700)

    r1 = pg.evaluate(JS_SETUP)
    print("① 造 r + 菜单复制:", r1)
    if r1.get("err"):
        print("PAGEERRORS:", errs); b.close(); raise SystemExit(0)

    print("② 【副本】右键 → 参数 → 改 scale=2:", pg.evaluate(JS_PARAM, "copy"))
    pg.wait_for_timeout(450)
    st_c = pg.evaluate(JS_CHECK, "copy")
    print("   副本调参后:", st_c)
    ok_c = (not st_c["dead"]) and st_c["onField"] and st_c["display"] != "none"
    print("   ⇒ 副本 r 调参后仍在: %s" % ("✅" if ok_c else "❌ 消失了"))

    print("③ 【原字母】右键 → 参数 → 改 scale=2:", pg.evaluate(JS_PARAM, "src"))
    pg.wait_for_timeout(450)
    st_s = pg.evaluate(JS_CHECK, "src")
    print("   原字母调参后:", st_s)
    ok_s = (not st_s["dead"]) and st_s["onField"] and st_s["display"] != "none"
    print("   ⇒ 原 r 调参后仍在: %s" % ("✅" if ok_s else "❌ 消失了"))

    print("PAGEERRORS:", errs)
    b.close()
