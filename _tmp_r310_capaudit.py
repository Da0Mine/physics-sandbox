# -*- coding: utf-8 -*-
"""_tmp_r310_capaudit.py —— 审 `_diag_r266.py` 那把尺子（R132-8 重写 springEndCaps 之后）。

## 为什么要审
`bash _reg_all.sh core` 报 `FAIL _diag_r266.py`，而**只有** V1（负对照）那一条红：
    V0 现状方块不被误推=PASS    V1 死码闸仍发散(尺子有牙)=FAIL
V1 的做法是「把源码里的 `ptNorm=prx*(-uy)+pry*ux;` 替换回 `ptNorm=prx*oxw+pry*oyw;`
（= 死码闸），要求方块发散」。实测**替换=0** ⇒ 变异体根本没生效（我的重写把局部量
从 prx/pry 改名为 rx/ry）⇒ 拿着**没变异**的源码跑，当然不发散。

本脚本要回答三个问题（三选一才能动手）：
  Q1 变异体是「没生效」还是「行为等价」还是「没牙」？
  Q2 现状（R132-8）下这把尺子**还有没有牙** —— 即：同一夹具，**任何**能把端帽判据
     退回 R131-64 病态的变异，能不能打红？
  Q3 顺带查 V0 是不是 **vacuous**（方块根本够不着端帽 ⇒ 「不被推」是白给的分）。

## 臂
  A  现状原样：逐帧采 `S._capCmp`（端帽是否真的接触过）+ 方块位移
  B  变异 b1（死码闸，按**新**标识符改写）：`ptNorm=rx*(-uy)+ry*ux;` → `ptNorm=-(rx*ux+ry*uy);`
  C  变异 b2（法向闸整条拿掉）：`if(Math.abs(ptNorm)>SPR_CAP_W/2+_ph.n)continue;` → `;`
  D  变异 b3（法向闸放宽 20 倍）：`SPR_CAP_W/2+_ph.n` → `SPR_CAP_W*10+_ph.n`
  E  变异 b4（`projHalfExtent` 退回旧 AABB 平均半径，R131-64 原病根）
  F  夹具加严：把方块移到 ptOut≈+120（**真的落进端帽带**）⇒ 复查 V0 稳定 + 端帽真接触

用法： /d/python3.12.1/python.exe -u _tmp_r310_capaudit.py [index.html]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

PRE = r"""
  window.__clean=function(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
    ensureMatter();TIME_SCALE=1;PHYS_MODE='uni';GRAV=0;
    if(typeof grab!=='undefined'&&grab){grab.kind=null;grab.obj=null;}
    window.__ptrDown=false;};
  window.__boxM=function(cx,cy,m){
    var e=Math.sqrt(m/0.001);
    var K=mkBoundary([[cx-e/2,cy-e/2],[cx+e/2,cy-e/2],[cx+e/2,cy+e/2],[cx-e/2,cy+e/2]],
                     {shape:'poly',closed:true});
    Matter.Sleeping.set(K.mb,false);return K;};
  /* 取一次 src 做变异（只在需要时抓，避免污染） */
  window.__grabSrc=function(){
    if(!window.__origCap){window.__origCap=window.springEndCaps;
                          window.__origSrc=window.springEndCaps.toString();
                          window.__origHalf=projHalfExtent.toString();}
    return 1;};
  /* 命名变异表：每个变体 = [id, 描述, [ [old,new], ... ]] */
  window.__variants=function(){
    return [
      ['A','现状原样（不变异）',[]],
      ['B','b1 死码闸(新标识符)：ptNorm ≡ ptOut',[
         ['ptNorm=rx*(-uy)+ry*ux;','ptNorm=-(rx*ux+ry*uy);']]],
      ['C','b2 法向闸整条拿掉',[
         ['if(Math.abs(ptNorm)>SPR_CAP_W/2+_ph.n)continue;',';']]],
      ['D','b3 法向闸放宽 20 倍',[
         ['Math.abs(ptNorm)>SPR_CAP_W/2+_ph.n','Math.abs(ptNorm)>SPR_CAP_W*10+_ph.n']]],
      ['E','b4 projHalfExtent 退回 AABB 平均半径',[
         ['if(Math.abs(ptNorm)>SPR_CAP_W/2+_ph.n)continue;',
          'var _prB2=(b.mb.bounds.max.x-b.mb.bounds.min.x+b.mb.bounds.max.y-b.mb.bounds.min.y)/4;'
          +'if(Math.abs(ptNorm)>SPR_CAP_W/2+_prB2)continue;']]]
    ];};
  window.__mkVariant=function(id){
    window.__grabSrc();
    if(id==='A'){window.springEndCaps=window.__origCap;projHalfExtent=eval('('+window.__origHalf+')');
                 return {id:'A',rep:0,tot:0};}
    var V=window.__variants();
    var v=null;for(var i=0;i<V.length;i++)if(V[i][0]===id)v=V[i];
    if(!v)return {id:id,rep:-1,tot:-1,err:'no such variant'};
    var src=window.__origSrc,rep=0;
    for(var k=0;k<v[2].length;k++){
      var oldS=v[2][k][0],newS=v[2][k][1];
      while(src.indexOf(oldS)>=0){src=src.replace(oldS,newS);rep++;}
    }
    try{window.springEndCaps=(new Function('return ('+src+');'))();}
    catch(e){return {id:id,rep:rep,err:'compile: '+e};}
    return {id:id,rep:rep};};
  /* 真实几何：弹簧 (405,244.5)-(515,244.5)，方块 (929.75,388.44) m=173.0998 */
  window.__real=function(){
    window.__clean();GRAV=0;
    var S=makeSpring(405,244.5,515,244.5);
    window.__S=S;
    var K=window.__boxM(929.75,388.44,173.0998);
    window.__K=K;
    S._capPeak=0;window.__capFrames=0;
    return 1;};
"""
# 注：E 臂的 projHalfExtent 变异在这里不生效（它改的是调用点表达式）——
# 保留它只为记录「projHalfExtent 本身的返回值」，实际语义见报告。

SAMP = r"""()=>{var S=window.__S,K=window.__K;
  if(!S||!K||S.dead||K.dead)return null;
  var cc=S._capCmp||0; if(cc>(S._capPeak||0))S._capPeak=cc;
  if(cc>0.02)window.__capFrames=(window.__capFrames||0)+1;
  return {K:[+K.mb.position.x.toFixed(3),+K.mb.position.y.toFixed(3)],
          S:[+((S.e0.x+S.e1.x)/2).toFixed(3),+((S.e0.y+S.e1.y)/2).toFixed(3)],
          e1:[+S.e1.x.toFixed(3),+S.e1.y.toFixed(3)],
          cc:+cc.toFixed(3),
          cc2:+(S._capCmp||0).toFixed(3)};}"""

FRAMES = 120


def run(pg, vid):
    pg.reload()
    pg.evaluate("()=>{" + PRE + "}")
    pg.evaluate("()=>{" + PRE + "}")
    mk = pg.evaluate("(v)=>window.__mkVariant(v)", vid)
    pg.evaluate("()=>window.__real()")
    probe = pg.evaluate("""()=>{
      var S=window.__S,K=window.__K;
      var e=S.e1,o=S.e0,dxo=o.x-e.x,dyo=o.y-e.y,dl=Math.hypot(dxo,dyo)||1e-6;
      var ux=dxo/dl,uy=dyo/dl;
      var rx=K.mb.position.x-e.x,ry=K.mb.position.y-e.y;
      var ptOut=-(rx*ux+ry*uy);
      var half=projHalfExtent(K.mb,ux,uy);
      return {ptOut:+ptOut.toFixed(2),hu:+half.u.toFixed(2),hn:+half.n.toFixed(2),
              pReach:+(half.u+SPR_CAP_T/2).toFixed(2),
              nGate:+(SPR_CAP_W/2+half.n).toFixed(2),
              e1dist:+Math.hypot(rx,ry).toFixed(2)};}""")
    pg.evaluate("()=>{window.__rec=[];window.__capFrames=0;window.__S._capPeak=0;}")
    pg.evaluate("()=>{for(var k=0;k<%d;k++){"
                "if(window.__S&&!window.__S.dead)springRotate(window.__S,k/%d*4*Math.PI);"
                "window.__rec.push(eval('('+%r+')')());window.__tick(1);}return 1;}"
                % (FRAMES, FRAMES, SAMP))
    d = [x for x in pg.evaluate("()=>window.__rec") if x]
    peak = pg.evaluate("()=>window.__S?(window.__S._capPeak||0):-1")
    capf = pg.evaluate("()=>window.__capFrames||0")
    err = pg.evaluate("()=>window.__rig.err")
    return mk, probe, d, peak, capf, err


def stats(d):
    if not d:
        return None
    mx = 0.0
    for i in range(1, len(d)):
        mx = max(mx, math.hypot(d[i]["K"][0] - d[i - 1]["K"][0], d[i]["K"][1] - d[i - 1]["K"][1]))
    return {"kdx": d[-1]["K"][0] - d[0]["K"][0],
            "kdy": d[-1]["K"][1] - d[0]["K"][1],
            "sdx": d[-1]["S"][0] - d[0]["S"][0],
            "sdy": d[-1]["S"][1] - d[0]["S"][1],
            "maxf": mx}


def main():
    print("=" * 120)
    print("_tmp_r310_capaudit —— 审 _diag_r266 的负对照（R132-8 springEndCaps 重写后）")
    print("=" * 120)
    with Rig(html=HTML) as r:
        pg = r.page
        for vid in ("A", "B", "C", "D", "E"):
            mk, probe, d, peak, capf, err = run(pg, vid)
            print("\n【%s】%s" % (vid, mk))
            print("   夹具读数：ptOut=%8.2f  projHalf(u=%8.2f n=%8.2f)  pReach=%8.2f  法向闸=%8.2f  |e1→方块|=%8.2f"
                  % (probe["ptOut"], probe["hu"], probe["hn"], probe["pReach"],
                     probe["nGate"], probe["e1dist"]))
            st = stats(d)
            print("   端帽接触帧数=%d   _capCmp 峰值=%.3f" % (capf, peak))
            if st:
                print("   方块位移=(%+8.2f,%+8.2f)  弹簧中心位移=(%+8.2f,%+8.2f)  最大单帧=%.2f"
                      % (st["kdx"], st["kdy"], st["sdx"], st["sdy"], st["maxf"]))
                print("   ⇒ %s" % ("稳定" if abs(st["kdx"]) < 0.5 and abs(st["kdy"]) < 0.5 else "**发散**"))
            else:
                print("   ⚠ vacuous")
            if err:
                print("   ⚠ err=%s" % str(err)[:120])
    print("\nCAPAUDIT_DONE")


main()
