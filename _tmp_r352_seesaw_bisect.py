# -*- coding: utf-8 -*-
"""_tmp_r352_seesaw_bisect.py —— 跷跷板抽搐：**子求解器逐个停用**的二分。

夹具与 _tmp_r351 的 arm=corner 相同（销 = 三角顶点、无外推）——这是**唯一会抽搐**的臂：
  uni 末 12 帧 θ 极差 0.46°；**切 high 后 θ 极差 33.99°、x 极差 114.9px**（= 用户「切高中更严重」）。

做法：把 hingeSolve 调用的各个子求解器逐个换成 no-op（**缓存原函数**，避免自噬），
量「高中段末 24 帧的 θ 极差 / x 极差」是否塌下去。哪个停用后抽搐消失，就是它在注入能量。

只读产品，不改 index.html。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  TIME_SCALE=1;
  ensureMatter();
  var gY=groundY;
  var ax=700, ay=gY-96;
  var tri=mkBoundary([[ax,ay],[ax+66,gY-6],[ax-66,gY-6]],{shape:'poly',closed:true});
  tri.fixed=true;try{Matter.Body.setStatic(tri.mb,true);}catch(e){}
  Matter.Sleeping.set(tri.mb,false);
  Matter.Body.setAngle(tri.mb,0);tri.th=0;
  var L=420,T=26,cx=ax+88,cy=ay-13;
  var plank=mkBoundary([[cx-L/2,cy-T/2],[cx+L/2,cy-T/2],[cx+L/2,cy+T/2],[cx-L/2,cy+T/2]],
                       {shape:'poly',closed:true});
  plank.th=0;Matter.Body.setAngle(plank.mb,0);
  Matter.Sleeping.set(plank.mb,false);
  var H=makeHinge(ax,ay);
  H.anc[0]={B:tri};springAnchorOffset(H,0);
  H.anc[1]={B:plank};springAnchorOffset(H,1);
  refreshSpringGeom(H);
  ensureMatter();
  try{if(H.mb)Matter.Sleeping.set(H.mb,false);}catch(e){}
  window.__T=tri;window.__P=plank;window.__H=H;
  return {ok:true,gY:gY};}"""

# ★缓存原函数：这些是经典脚本的顶层 function 声明 ⇒ 就是 window 属性，
#   内部调用点也走同一个绑定 ⇒ 直接替换 window 属性即可从内部生效。
#   （踩过的坑：写 `function buildMatterBody` 与 `window.buildMatterBody` 是同一绑定，
#    不缓存就会自噬 RangeError。）
PATCH = r"""(which)=>{
  if(!window.__orig){window.__orig={};}
  var names=['hingeContactUnfold','hingeFoldLimit','conPull','conProj',
             'hingeConstraintSync','hingeSurfacePoint','hingePairDepth'];
  for(var i=0;i<names.length;i++){
    var nm=names[i];
    if(window.__orig[nm]===undefined&&typeof window[nm]==='function')window.__orig[nm]=window[nm];
  }
  /* 先全部还原 */
  for(var j=0;j<names.length;j++){if(window.__orig[names[j]])window[nm_restore(names[j])]=0;}
  function nm_restore(n){return n;}
  for(var k=0;k<names.length;k++){var n2=names[k];if(window.__orig[n2])window[n2]=window.__orig[n2];}
  if(!which)return {patched:[]};
  var list=which.split(',');
  for(var m=0;m<list.length;m++){
    var f=list[m];
    if(!window.__orig[f])continue;
    window[f]=(function(orig){
      return function(){ return (arguments.length&&false)?null:orig.apply(null,arguments); };
    })(window.__orig[f]);
  }
  return {patched:list};}"""

# 上面那个 wrapper 会"照常调用"，不行 —— 用真正 no-op 版本
PATCH_NOOP = r"""(which)=>{
  if(!window.__orig){window.__orig={};}
  var names=['hingeContactUnfold','hingeFoldLimit','conPull','conProj',
             'hingeConstraintSync','hingeSurfacePoint','hingePairDepth'];
  for(var i=0;i<names.length;i++){
    var nm=names[i];
    if(window.__orig[nm]===undefined&&typeof window[nm]==='function')window.__orig[nm]=window[nm];
  }
  for(var k=0;k<names.length;k++){var n2=names[k];
    if(window.__orig[n2])window[n2]=window.__orig[n2];}
  if(!which)return {patched:'none'};
  var list=which.split(',');
  var done=[];
  for(var m=0;m<list.length;m++){
    var f=list[m];
    if(!window.__orig[f])continue;
    if(f==='hingeConstraintSync')window[f]=function(){return null;};
    else window[f]=function(){return undefined;};
    done.push(f);
  }
  return {patched:done};}"""

SAMPLE = r"""()=>{
  var P=window.__P,H=window.__H;
  return {mode:PHYS_MODE,thDeg:+(P.th*57.29578).toFixed(3),x:+P.x.toFixed(2),y:+P.y.toFixed(2),
          w:+((P.mb.angularVelocity||0)*60).toFixed(4),
          vx:+((P.mb.velocity.x||0)*60).toFixed(2),vy:+((P.mb.velocity.y||0)*60).toFixed(2),
          pinErr:+Math.hypot(H.e0.x-H.e1.x,H.e0.y-H.e1.y).toFixed(3),con:!!H._hcon};}"""

SWITCH = r"""()=>{var b=document.querySelector('.sbtn[data-mode="high"]');
  if(!b)return {err:'no btn'};b.click();return {mode:PHYS_MODE};}"""

ARMS = [
    ("baseline", ""),
    ("no_con", "hingeConstraintSync"),
    ("no_pull", "conPull"),
    ("no_proj", "conProj"),
    ("no_unfold", "hingeContactUnfold"),
    ("no_fold", "hingeFoldLimit"),
    ("no_con+pull", "hingeConstraintSync,conPull"),
    ("no_pull+proj", "conPull,conProj"),
    ("no_unfold+fold", "hingeContactUnfold,hingeFoldLimit"),
    ("no_con+pull+proj+unfold+fold",
     "hingeConstraintSync,conPull,conProj,hingeContactUnfold,hingeFoldLimit"),
]


def main():
    print("=" * 112)
    print("_tmp_r352_seesaw_bisect —— 抽搐二分：逐个停用 hingeSolve 的子求解器（arm=corner，销在三角顶点无外推）")
    print("=" * 112)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        for name, which in ARMS:
            r.build(FIX)
            pg.evaluate(PATCH_NOOP, which)
            uni = []
            for k in range(40):
                r.tick(6)
                uni.append(pg.evaluate(SAMPLE))
            pg.evaluate(SWITCH)
            hi = []
            for k in range(40):
                r.tick(6)
                hi.append(pg.evaluate(SAMPLE))
            ut = uni[-24:]
            ht = hi[-24:]
            uth = [s["thDeg"] for s in ut]
            hth = [s["thDeg"] for s in ht]
            print("  %-36s | uni θ极差 %7.3f° | high θ极差 %8.3f°  x极差 %7.2f  y极差 %6.2f  "
                  "ω末 %+8.4f  pinErr %5.2f  con=%s"
                  % (("[" + name + "]"), max(uth) - min(uth), max(hth) - min(hth),
                     max(s["x"] for s in ht) - min(s["x"] for s in ht),
                     max(s["y"] for s in ht) - min(s["y"] for s in ht),
                     ht[-1]["w"], ht[-1]["pinErr"], ht[-1]["con"]))
        print("\nTMP_R352_DONE")


main()
