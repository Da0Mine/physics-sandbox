# -*- coding: utf-8 -*-
"""_diag_z_ui.py —— Z4/Z5 量测：左右两个下拉按钮的盒子与层级。
（先量后改：不猜偏移量，也不猜"挡不住"是谁的责任）
"""
import json
import sys

from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

MEAS = r"""()=>{
  function R(sel){var e=document.querySelector(sel);if(!e)return null;var r=e.getBoundingClientRect();
    var st=getComputedStyle(e);
    return {x:+r.left.toFixed(1),y:+r.top.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1),
            cy:+(r.top+r.height/2).toFixed(1), cx:+(r.left+r.width/2).toFixed(1),
            z:st.zIndex, pos:st.position, pe:st.pointerEvents, disp:st.display};}
  var lt=R('#ttoggle'), rt=R('#panelToggle'), lp=R('#panel');
  var out={left:lt, right:rt, panel:lp, toolsZ:(function(){var e=document.querySelector('#tools');
      return e?getComputedStyle(e).zIndex:null;})()};
  out.dy = (lt&&rt)?+(rt.cy-lt.cy).toFixed(2):null;
  out.dx = (lt&&rt)?+(rt.cx-lt.cx).toFixed(2):null;
  /* 默认状态下两个按钮中心各点得到谁 */
  function who(x,y){var e=document.elementFromPoint(x,y);return e?(e.tagName+(e.id?'#'+e.id:'')+
      (e.className?'.'+String(e.className).split(' ')[0]:'')):'null';}
  out.hitLeft = lt?who(lt.cx,lt.cy):null;
  out.hitRight = rt?who(rt.cx,rt.cy):null;
  return out;
}"""

OPEN_SET = r"""()=>{
  var t=document.querySelector('#tbtnSet')||document.querySelector('[data-set]');
  if(t){t.click();}
  else{ if(typeof openSmenu==='function')openSmenu(); else {
      var s=document.querySelector('#smenu'); if(s)s.classList.add('on');
      var m=document.querySelector('#smask'); if(m)m.style.display='block'; } }
  return true;
}"""

PROBE_OPEN = r"""()=>{
  function R(sel){var e=document.querySelector(sel);if(!e)return null;var r=e.getBoundingClientRect();
    var st=getComputedStyle(e);
    return {cx:+(r.left+r.width/2).toFixed(1),cy:+(r.top+r.height/2).toFixed(1),z:st.zIndex,pe:st.pointerEvents};}
  var lt=R('#ttoggle'),rt=R('#panelToggle'),mask=R('#smask'),sm=R('#smenu');
  function who(x,y){var e=document.elementFromPoint(x,y);return e?(e.tagName+(e.id?'#'+e.id:'')+
      (e.className?'.'+String(e.className).split(' ')[0]:'')):'null';}
  return {left:lt,right:rt,mask:mask,smenu:sm,
          hitLeft:lt?who(lt.cx,lt.cy):null,
          hitRight:rt?who(rt.cx,rt.cy):null,
          maskShown:mask?(document.querySelector('#smask').style.display||getComputedStyle(document.querySelector('#smask')).display):null,
          smenuOn:sm?document.querySelector('#smenu').classList.contains('on'):null};
}"""

for name, vp, touch in (("桌面 1400x900", (1400, 900), False),
                        ("触屏 1024x768", (1024, 768), True)):
    s = Suite(viewport=vp, desktop=(not touch))
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        m = pg.evaluate(MEAS)
        print("\n===== %s =====" % name)
        print("  左 #ttoggle :", json.dumps(m["left"], ensure_ascii=False))
        print("  右 #panelToggle:", json.dumps(m["right"], ensure_ascii=False))
        print("  #panel      :", json.dumps(m["panel"], ensure_ascii=False))
        print("  垂直中心差 dy = %s（正 = 右边更低）  水平差 dx = %s" % (m["dy"], m["dx"]))
        print("  tools z=%s  点左按钮中招: %s  点右按钮中招: %s"
              % (m["toolsZ"], m["hitLeft"], m["hitRight"]))
        pg.evaluate(OPEN_SET)
        pg.wait_for_timeout(400)
        o = pg.evaluate(PROBE_OPEN)
        print("  打开设置后：smenu.on=%s  mask.display=%s" % (o["smenuOn"], o["maskShown"]))
        print("    层级 smask z=%s smenu z=%s 左按钮 z=%s 右按钮 z=%s"
              % (o["mask"]["z"], o["smenu"]["z"], o["left"]["z"], o["right"]["z"]))
        print("    点左按钮中招: %s" % o["hitLeft"])
        print("    点右按钮中招: %s   ← 期望是 #smask（被遮罩挡住）" % o["hitRight"])
        print("  PAGEERRORS:", s.pageerrors[:3])
