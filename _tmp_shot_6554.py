# -*- coding: utf-8 -*-
"""一次性：把 Bug 修复列表里 1791086366554 / 1791083198360 两行截出来肉眼验一下。
只读，不写任何产品文件。"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

FIND = """()=>{var tb=document.getElementById('fixrows');
 for(var i=0;i<tb.rows.length;i++){var tr=tb.rows[i];
  var id=tr.cells[0].textContent.trim();
  if(id==='1791086366554'||id==='1791083198360'){
   var r=tr.getBoundingClientRect();
   if(r.height>0) return {y:r.top+window.scrollY,h:r.height,t:tr.cells[0].textContent.trim()};
  }}
 return null;}"""

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    pg.goto(URL)
    pg.wait_for_function("typeof openSettings === 'function'", timeout=30000)
    pg.wait_for_timeout(500)
    pg.evaluate("()=>{ openSettings(); }")
    pg.wait_for_timeout(250)
    pg.click("#bugfixbtn")
    pg.wait_for_timeout(400)
    info = pg.evaluate(FIND)
    print("定位:", info)
    # 状态列的实测 class + 颜色
    sts = pg.evaluate("""()=>{var o=[];var tb=document.getElementById('fixrows');
     for(var i=0;i<tb.rows.length;i++){var tr=tb.rows[i];var id=tr.cells[0].textContent.trim();
      if(id==='1791086366554'||id==='1791083198360'){
       var c=tr.cells[3];o.push({id:id,st:c.textContent.trim(),cls:c.className,
        color:getComputedStyle(c).color,rm:tr.cells[4].textContent.trim(),
        tm:tr.cells[1].textContent.trim()});}}
     return o;}""")
    for x in sts:
        print("  ", x)
    pg.query_selector("#fixbox").screenshot(
        path=os.path.join(HERE, "_shot_6554_row.png"))
    pg.evaluate("()=>{var tb=document.getElementById('fixrows');"
                "for(var i=0;i<tb.rows.length;i++){"
                "if(tb.rows[i].cells[0].textContent.trim()==='1791086366554'){"
                "tb.rows[i].scrollIntoView({block:'center'});break;}}}")
    pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(HERE, "_shot_6554_rowctx.png"))
    print("截图: _shot_6554_row.png / _shot_6554_rowctx.png")
    b.close()
