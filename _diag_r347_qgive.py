# -*- coding: utf-8 -*-
"""_diag_r347_qgive.py —— 只量不改：q 落到物体上到底是「赋予电荷」还是「变成一个场源体」。

用户（2026-10-02 第三批）：「那个 q 还是一样的，**只要调了 q 的参数，就会变成普通的只有碰撞箱的
字符**，而赋予不了那些物体效果属性」。

产品里 q 的落点分两支（`pointerup` 的 `grab.kind==='letter'` 分支）：
    ① `if(L.ch==='q' && findSolidBodyAt(pointer.x,pointer.y))` ⇒ `attach()` ⇒ `giveFromLetter()`
       ⇒ **赋予电荷**（正确语义）
    ② 否则（更靠后的）`if(L.ch==='B'||L.ch==='q'||L.ch==='I'||L.ch==='E')` ⇒
       `spawnField('q',...)` ⇒ **变成一个 q 场源体**（用户说的「只有碰撞箱的字符」）
而 `findSolidBodyAt` 里有一条 R131-46 的守卫：**排除 `fixed / gnd / belt / bh / isStatic`**。
⇒ 若用户的目标物体是「固定」过的，q 就永远走②支。

三种情形（都走**产品真实的 pointerup 处理链**）：
  A 可动物体 + 直接拖出的 q      → 期望：赋予成功、`B.charge` 有值、**不新增 kind==='q' 的体**
  B 可动物体 + **先调过参数**的 q → 期望：同上（用户报的就是这条）
  C **固定**过的物体 + q          → 观察：是否退化成 spawnField（②支）
"""
import os
import sys

from _harness import Suite

TARGET = os.environ.get("R347_HTML", "index.html")

JS_SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var k=freeL.length-1;k>=0;k--){killLetter(freeL[k]);freeL.splice(k,1);}
  window.__mkTarget=function(fixed){
    for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
    var y1=groundY-40,y0=y1-120;
    var B=mkBoundary(shapeOutline('rect',420,y0,600,y1).pts,{shape:'rect',closed:true});
    if(!B)return null;
    window.__TB=B;
    if(fixed){B.fixed=true;if(B.mb)Matter.Body.setStatic(B.mb,true);}
    return {x:B.x,y:B.y,w:B.hw,h:B.hh,fixed:!!B.fixed};
  };
  /* 造一个「从面板拖出来的 q」（gdDown 克隆分支的真实产物） */
  window.__mkQ=function(adjust){
    var rp=qO.el.getBoundingClientRect();
    gdDown({button:0,clientX:rp.left+rp.width/2,clientY:rp.top+rp.height/2,
            pointerType:'mouse',preventDefault:function(){},stopPropagation:function(){}},qO);
    var q=grab.obj;
    grab={kind:'none'};
    /* 让它落在画布上成为一个自由字符（离目标体远一点，避免直接命中） */
    var L=freeL.indexOf(q);if(L<0)freeL.push(q);
    q.state='free';q.wx=120;q.wy=200;q.vx=0;q.vy=0;q.pop=0;
    placeLetter(q);
    if(adjust){
      /* ★复刻用户路径：右键这个 q → 菜单「参数」→ 改数值（promoteFreeLetter + openParams） */
      var hb=promoteFreeLetter(q);
      if(hb){var bi=bodies.indexOf(hb);if(bi>=0)bodies.splice(bi,1);}
      paramBody=hb;paramLetter=q;
      applyParam(hb,PARAM_DEFS['qcharge'],5);
      window.__hb=hb;
    }
    return q;
  };
  window.__drop=function(q){
    var B=window.__TB;
    var n0=bodies.length;
    /* 真实 pointerup：把指针放在目标体中心，grab 设为该字符 */
    var px=B.x,py=B.y;
    pointer.x=px;pointer.y=py;
    grab={kind:'letter',obj:q,lx:px,ly:py,t:performance.now(),
          gx:0,gy:0,start:px,svx:0,svy:0};
    DD.dispatchEvent(new PointerEvent('pointerup',
      {clientX:px,clientY:py,bubbles:true,pointerId:1,pointerType:'mouse',button:0}));
    grab={kind:'none'};
    var kinds=[];for(var i=0;i<bodies.length;i++)kinds.push(bodies[i].kind);
    return {charge:(window.__TB&&!window.__TB.dead)?window.__TB.charge:null,
            nBodiesBefore:n0,nBodiesAfter:bodies.length,kinds:kinds,
            qAlive:!q.dead,qState:q.state,
            letterBodyIsParamOnly:!!(q.body&&q.body._paramOnly)};
  };
  return 1;
}"""


def case(pg, label, fixed, adjust):
    st = pg.evaluate("(f)=>window.__mkTarget(f)", fixed)
    pg.wait_for_timeout(60)
    q = pg.evaluate("(a)=>window.__mkQ(a)", adjust)
    pg.wait_for_timeout(60)
    r = pg.evaluate("(qq)=>window.__drop(qq)", q)
    print("  %-28s 目标 fixed=%-5s 调过参数=%-5s ⇒ B.charge=%-6s 体数 %s→%s kinds=%s q存活=%s qState=%s"
          % (label, fixed, adjust, r["charge"], r["nBodiesBefore"], r["nBodiesAfter"],
             r["kinds"][:6], r["qAlive"], r["qState"]))
    return r


def main():
    print("=== q 落点语义（%s）===" % TARGET)
    with Suite(viewport=(1400, 900), html=TARGET) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(1000)
        pg.evaluate(JS_SETUP)
        A = case(pg, "A 可动物体 + 未调参 q", False, False)
        B = case(pg, "B 可动物体 + **调过参** q", False, True)
        C = case(pg, "C **固定**物体 + q", True, False)
        print()
        print("  期望：A/B 应赋予电荷（charge=5）且不出现 kind==='q' 的新体；")
        print("        C 若退化为 kind==='q' 的场源体 ⇒ 说明「固定的物体收不到电荷」。")
        print("pageerrors:", [x for x in s.pageerrors if 'ResizeObserver' not in x][:3])
    print("R347_DIAG_DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())