# -*- coding: utf-8 -*-
"""临时探针：弄清「录屏里那个被拖了 13 秒的 m 到底住在哪」。
只读产品、只报 DONE，不改产品。用完即删。"""
import os, sys, json
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

JS = r"""
()=>{
  function rect(el){ if(!el)return null; try{var r=el.getBoundingClientRect();
    return [Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)];}catch(e){return null;} }
  var free=[];
  for(var i=0;i<freeL.length;i++){var d=freeL[i];
    free.push({i:i, ch:String(d.ch), state:String(d.state), dead:!!d.dead,
      inBody:!!d.inBody, hasBody:!!d.body, wx:Math.round(d.wx||0), wy:Math.round(d.wy||0),
      el:!!d.el, rect:rect(d.el), elCls:(d.el&&d.el.className)||null});}
  var chars=[];
  var nodes=document.querySelectorAll('.char');
  for(var j=0;j<nodes.length;j++){
    chars.push({txt:String(nodes[j].textContent||'').slice(0,6), rect:rect(nodes[j]),
                cls:String(nodes[j].className)});
  }
  var dock=[];
  try{
    ['mO','M2O','gO','aO','vO','rO','halfO','muO','cO','GO','tO','BO','EO','qO','IO','kO','xO'].forEach(function(nm){
      var o=window[nm]; if(o)dock.push({nm:nm, ch:String(o.ch), state:String(o.state),
        wx:Math.round(o.wx||0), wy:Math.round(o.wy||0), inFree:freeL.indexOf(o),
        rect:rect(o.el)});
    });
  }catch(e){}
  return {nfl:freeL.length, free:free, nchar:chars.length, chars:chars,
          bodyCls:String(document.body.className),
          panelCls:String((document.getElementById('panel')||{}).className||''),
          nBodies:(typeof bodies!=='undefined')?bodies.length:-1,
          dock:dock, panelRect:rect(document.getElementById('panel'))};
}
"""


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1432, "height": 751}, device_scale_factor=2)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(1500)
        pre = pg.evaluate(JS)
        print("=== 折叠态 ===")
        print(json.dumps(pre, ensure_ascii=False, indent=1))
        tg = pg.evaluate("()=>{var t=document.getElementById('panelToggle');return t?!!t.click():false;}")
        pg.wait_for_timeout(600)
        post = pg.evaluate(JS)
        print("=== 展开态 ===")
        print(json.dumps(post, ensure_ascii=False, indent=1))
        print("pageerrors:", len(errs))
        br.close()
    print("DONE")


main()
