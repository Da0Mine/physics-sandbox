# -*- coding: utf-8 -*-
"""探针：三角形的 90° 吸附到底哪一环没生效。

分三段量：
  A `wSnapTri90` 函数本身有没有用（直接调，看角是否变 90）
  B 拖动路径有没有走到（真鼠标拖，量顶点是否跟着指针动）
  C 拖动分支里的吸附判定（把指针停在「角 92°」的附近，量中间态）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

JS_MAKE = r"""
()=>{
  clearAll(); GRAV=2600;
  var r=shapeDefault('tri',600,300);
  var B=mkBoundary(r.pts,{shape:'tri',closed:true});
  window.__B=B; openParams(B,null);
  return {ok:!!B.mb,npts:B.pts.length};
}
"""

JS_SET92 = r"""
()=>{
  var a=wTriAngles(__B); a[0]=44;a[1]=44;a[2]=92;
  wSetTriAngles(__B,a); wRefitBox(__B); rebuildWBody(__B,__B.th);
  var c=Math.cos(__B.th||0),s=Math.sin(__B.th||0),p=__B.pts[2];
  return {ang:wTriAngles(__B),
          v2:[__B.x+p[0]*c-p[1]*s, __B.y+p[0]*s+p[1]*c],
          local:[p[0],p[1]]};
}
"""

JS_SNAPONLY = r"""
()=>{
  var before=wTriAngles(__B)[2];
  wSnapTri90(__B,2);
  var after=wTriAngles(__B)[2];
  return {before:before,after:after};
}
"""

JS_ST = r"""
()=>({
  ang:wTriAngles(__B), pts:__B.pts.map(function(q){return [q[0],q[1]];}),
  grab:(typeof grab!=='undefined'&&grab)?grab.kind:null,
  edge:(typeof grab!=='undefined'&&grab)?grab.edge:null,
  wedit:!!__B.wedit, editLock:!!__B.editLock
})
"""

with Suite(viewport=(1400, 1200), html="index.html") as s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_function("typeof wSnapTri90 === 'function'", timeout=30000)
    pg.wait_for_timeout(600)
    print("建:", pg.evaluate(JS_MAKE))
    pg.wait_for_timeout(250)
    pg.locator("#psize [data-sizesw]").click(timeout=8000)
    pg.wait_for_timeout(300)

    st = pg.evaluate(JS_SET92)
    print("A 摆到 92° :", ["%.2f" % x for x in st["ang"]], " v2=", [round(x, 1) for x in st["v2"]])
    print("A 单测吸附 :", pg.evaluate(JS_SNAPONLY))

    # 复位到 92°，再真鼠标拖（切线，整数步长）
    st = pg.evaluate(JS_SET92)
    vx, vy = st["v2"]
    tang = pg.evaluate("""()=>{
      var B=__B,p=B.pts,i=2,b=p[(i+1)%3],c=p[(i+2)%3];
      var mx=(b[0]+c[0])/2,my=(b[1]+c[1])/2;
      var dx=p[i][0]-mx,dy=p[i][1]-my,d=Math.hypot(dx,dy);
      var tx=-dy/d,ty=dx/d,co=Math.cos(B.th||0),si=Math.sin(B.th||0);
      return {x:tx*co-ty*si,y:tx*si+ty*co};
    }""")
    pg.mouse.move(round(vx), round(vy))
    pg.wait_for_timeout(150)
    print("B 悬停后   :", pg.evaluate("()=>{var e=document.getElementById('wres');return {on:e.classList.contains('on'),edge:e.getAttribute('data-edge')};}"))
    pg.mouse.down()
    pg.wait_for_timeout(80)
    print("B 按下后   :", pg.evaluate(JS_ST))
    for i in range(1, 9):
        pg.mouse.move(round(vx + tang["x"] * 2.0 * i), round(vy + tang["y"] * 2.0 * i))
        pg.wait_for_timeout(30)
    print("B 拖动中   :", pg.evaluate(JS_ST))
    pg.mouse.up()
    pg.wait_for_timeout(300)
    print("C 松手后   :", pg.evaluate(JS_ST))
