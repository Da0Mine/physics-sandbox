# -*- coding: utf-8 -*-
"""一次性：`#recqbtn{margin-right:auto}` 有没有把「Bug 修复列表」挤出面板可见区。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
with Suite(html=HTML, viewport=(1400, 900)) as s:
    pg = s.page; pg.goto(s.url); pg.wait_for_timeout(900)
    pg.evaluate("()=>{if(typeof openSettings==='function')openSettings();}")
    pg.wait_for_timeout(450)
    r = pg.evaluate(r"""()=>{
      var sm=document.getElementById('smenu').getBoundingClientRect();
      var sr=document.getElementById('recqbtn').closest('.srow');
      var srR=sr.getBoundingClientRect();
      function one(id){
        var b=document.getElementById(id);if(!b)return null;
        var r=b.getBoundingClientRect(),cs=getComputedStyle(b);
        var cx=r.left+r.width/2, cy=r.top+r.height/2;
        var hit=document.elementFromPoint(cx,cy);
        return {rect:[Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)],
                right:Math.round(r.right),vis:r.width>0&&r.height>0,
                disp:cs.display,ov:cs.overflow,fs:cs.fontSize,
                hitId:hit?(hit.id||String(hit.className||'').slice(0,18)||hit.tagName):null,
                insideOf_rect:(r.left>=srR.left-1&&r.right<=srR.right+1)};
      }
      return {smenu:{left:Math.round(sm.left),right:Math.round(sm.right),w:Math.round(sm.width)},
              srow:{left:Math.round(srR.left),right:Math.round(srR.right),w:Math.round(srR.width)},
              recq:one('recqbtn'), bugfix:one('bugfixbtn'),
              srowKids:(function(){var c=sr.children,o=[];for(var i=0;i<c.length;i++)
                 o.push({id:c[i].id||c[i].className,txt:(c[i].textContent||'').trim(),
                         rect:[Math.round(c[i].getBoundingClientRect().left),Math.round(c[i].getBoundingClientRect().right)]});
                 return o;})()};
    }""")
    for k in ("smenu", "srow"):
        print("  %s = %s" % (k, r[k]))
    print("  #recqbtn  = %s" % r["recq"])
    print("  #bugfixbtn= %s" % r["bugfix"])
    print("  子元素 = %s" % r["srowKids"])
    print("DIAG_DONE")
