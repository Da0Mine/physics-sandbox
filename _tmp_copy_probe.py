# -*- coding: utf-8 -*-
"""一次性：实测「右键复制」在**单个自由字母**上的产出。
对每个字母：造自由字母 -> promote -> openMenu -> 点「复制」-> 读场上字母集合。
期望：副本 === 原字母（场上出现两个同样的字母）。
只读，不写任何产品文件。"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

JS_ONE = r"""
(ch)=>{
  var d=GD(ch);
  d.cat=1;d.pop=0;d.state='free';d.wx=420;d.wy=300;d.vx=0;d.vy=0;
  if(freeL.indexOf(d)<0)freeL.push(d);
  placeLetter(d);
  var mb=promoteFreeLetter(d);
  if(!mb)return {err:'promote-null'};
  openMenu(mb.x||420,mb.y||300,mb,d);
  var it=menu.querySelector('[data-act="copy"]');
  if(!it)return {err:'no-copy'};
  it.click();
  var out=[];
  for(var i=0;i<ALL.length;i++){
    var z=ALL[i];
    if(z.dead||z.state==='dock')continue;
    out.push(z.ch);
  }
  return {before:ch, after:out, n:out.length};
}
"""

REMOVE = r"""
()=>{
  // 清场：把场上所有自由字母/体全部撤掉（只在本探针的动态页里做）
  var kill=[];
  for(var i=0;i<ALL.length;i++){var z=ALL[i];if(!z.dead)kill.push(z);}
  for(var k=0;k<kill.length;k++){
    var d=kill[k];
    if(d.el&&d.el.parentNode&&d.el.parentNode.className==='char-panel')continue;
  }
  location.reload();
}
"""

LETTERS = ["r", "m", "M", "g", "a", "v", "q", "t", "B", "E", "I", "\u03bc"]

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_function("typeof openMenu === 'function'", timeout=30000)
    pg.wait_for_timeout(600)

    bad = []
    for ch in LETTERS:
        pg.reload()
        pg.wait_for_function("typeof openMenu === 'function'", timeout=30000)
        pg.wait_for_timeout(450)
        res = pg.evaluate(JS_ONE, ch)
        if res.get("err"):
            print("%-4s 跳过（%s）" % (ch, res["err"]))
            continue
        after = res["after"]
        ok = (len(after) == 2 and after[0] == ch and after[1] == ch)
        if not ok:
            bad.append(ch)
        print("%-4s 复制后场上字母 = %-22r %s"
              % (ch, after, "✅" if ok else "❌"))

    print("-" * 56)
    print("有问题的字母:", bad if bad else "无")
    print("PAGEERRORS:", errs)
    b.close()
