# -*- coding: utf-8 -*-
"""_diag_r97_sprparam.py —— 只量不改：把「k+x 拼出来的弹簧」与「器件面板拖出来的弹簧」
所有**自有可枚举字段**摆在一起对比，找出用户说的「参数不一致」到底是哪几个字段。

纪律：diag 只打印数据，不改产品。判据是「差在哪」，不是「应该怎样」。

用法： D:/python3.12.1/python.exe _diag_r97_sprparam.py [index.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite, dock_center

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1400, 900

DUMP = """()=>{
  var a=bodies.filter(function(b){return b.kind==='S'&&!b.dead;});
  if(!a.length)return null;
  var B=a[0], o={};
  for(var k in B){
    if(!Object.prototype.hasOwnProperty.call(B,k))continue;
    var v=B[k];
    if(v===null||v===undefined)o[k]=String(v);
    else if(typeof v==='number')o[k]=+v.toFixed(4);
    else if(typeof v==='string'||typeof v==='boolean')o[k]=v;
    else if(Object.prototype.toString.call(v)==='[object Array]')o[k]='['+v.length+']'+JSON.stringify(v);
    else if(typeof v==='object')o[k]='{'+Object.keys(v).join(',')+'}';
    else o[k]=typeof v;
  }
  return o;
}"""


def drag_letter(pg, ch, tx, ty):
    p = dock_center(pg, ch)
    if p is None:
        print("   !! 面板里没有 '%s'" % ch)
        return False
    pg.mouse.move(p[0], p[1]); pg.mouse.down()
    pg.mouse.move((p[0] + tx) / 2, (p[1] + ty) / 2, steps=8)
    pg.mouse.move(tx, ty, steps=8); pg.wait_for_timeout(40); pg.mouse.up()
    pg.wait_for_timeout(1200)
    return True


def drop_on_free(pg, ch, other):
    base = pg.evaluate("""(c)=>{var d=freeL.filter(function(q){return q.ch===c;})[0];
      if(!d)return null;var r=d.el.getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2];}""", other)
    if base is None:
        print("   !! 画布上没有自由的 '%s'" % other)
        return False
    return drag_letter(pg, ch, base[0] + 30, base[1])


with Suite(viewport=(VW, VH), html=HTML) as s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(900)
    pg.evaluate("()=>{window.__G=GRAV;GRAV=0;}")      # 关重力，排除自由落体干扰

    print("=" * 100)
    print("A 臂：k + x 拼出来的弹簧（真实鼠标手势，产品自己的合并路径）")
    print("=" * 100)
    pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(300)
    drag_letter(pg, 'k', 560, 380)
    drop_on_free(pg, 'x', 'k')
    A = pg.evaluate(DUMP)
    print("A =", A)

    print()
    print("=" * 100)
    print("B 臂：器件面板点选放出来的弹簧")
    print("=" * 100)
    pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(300)
    pg.click("#ttoggle")                      # 工具行初始 display:none，先展开
    pg.wait_for_timeout(150)
    pg.click('#trow [data-tool="device"]'); pg.wait_for_timeout(150)
    pg.mouse.click(700, 300); pg.wait_for_timeout(300)
    B = pg.evaluate(DUMP)
    print("B =", B)

    print()
    print("=" * 100)
    print("差异（A = kx 拼出来的 / B = 面板放出来的）")
    print("=" * 100)
    if A is None or B is None:
        print("!! 有一臂没造出弹簧：A=%s B=%s" % (A is not None, B is not None))
    else:
        keys = sorted(set(list(A.keys()) + list(B.keys())))
        ndiff = 0
        for k in keys:
            va, vb = A.get(k, '<缺>'), B.get(k, '<缺>')
            if va != vb:
                ndiff += 1
                print("  %-12s A=%-32s B=%s" % (k, va, vb))
        print("\n共 %d 个字段不同（总字段 %d）" % (ndiff, len(keys)))

    print()
    print("叠加参照：makeSpring 的长度钳制与默认值")
    print(pg.evaluate("""()=>({SPR_KS_DEF:SPR_KS_DEF, SPR_SPAWN_LEN:(typeof SPR_SPAWN_LEN!=='undefined')?SPR_SPAWN_LEN:null,
      clamp110:(function(){var r=[];var t=[[60,0],[150,0],[400,0]];for(var i=0;i<t.length;i++){
        r.push(clamp(Math.hypot(t[i][0],t[i][1]),110,340));}return r;})()})"""))
