# -*- coding: utf-8 -*-
"""诊断（不入册）：⑤ 弹簧/绳/杆把图案「吊起来」时，转动惯量是不是**严格按质量分布**算的。

用户第七批原话：「还有那个画笔在绳子和杆调起的时候是否也是按照质量分布严格计算的？
如果不是，请同步修改」

被查的代码：`index.html` 的 S 族力矩通道（`springForceOn` 尾部，τ = r×F 那一支）：
    var Iu = h.rad ? h.rad*h.rad/2 : ((rw2>0&&rh2>0) ? (rw2*rw2+rh2*rh2)/3 : 0);
                         ↑ 圆盘            ↑ **包围盒矩形**（rw2/rh2 = h.hw/h.hh）
    Matter.Body.setAngularVelocity(h.mb, h.mb.angularVelocity + tq/Iu*dt/60);

而产品里「质量分布」的真源是 `mkBoundary` 按**线密度 1 沿墨线均匀分布**算出来的
`B.bndI / B.bndM`（单位质量极转动惯量）—— 拖拽悬摆（R143-l ⑧）用的就是它。

本探针把两个口径**逐一对照**（7 种形状 + 画笔图案），判据 = 相对偏差 < 5%：
  · 细长条 / 方块：两者数学上接近或相同（(hw²+hh²)/3 = 矩形线框口径在 hw=hh 时吻合）
  · **对角线附近的形状（L 形画笔、环、凹槽）**：差得多 —— 那正是用户会看出「转得不对」的一类

★口径说明（**不是独立 oracle**）：`Iu_now` 是**逐字复算产品那两行**，只用于证明两个口径不等；
   `Iu_true` 由产品自己的 `bndI/bndM` 给出。

末行：`R143M_IU_MEASURED: True`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1400, 900

SETUP = r"""()=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=0;
  var cases=[
    ['circle', function(){return shapeDefault('circle',220,220);}],
    ['ring',   function(){return shapeDefault('ring',520,220);}],
    ['rect',   function(){return shapeDefault('rect',820,220);}],
    ['tri',    function(){return shapeDefault('tri',1120,220);}],
    ['tub',    function(){return shapeOutline('tub',260,560,660,760);}],
    ['trough', function(){return shapeOutline('trough',900,560,1240,780);}],
    ['penL',   function(){ /* 画笔 L 形（开链，与画笔产出的体同源） */
                 return {pts:[[-50,-50],[-50,50],[50,50]],shape:'poly',open:true};}],
    ['penLine',function(){ /* 画笔细长直线 */
                 return {pts:[[-200,0],[200,0]],shape:'poly',open:true};}]
  ];
  var out=[];
  for(var i=0;i<cases.length;i++){
    var nm=cases[i][0],r=cases[i][1]();
    var closed=(r.shape!=='arc')&&!r.open;
    var B=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:closed,notch:r.notch,
                            ell:r.ell,arcs:r.arcs});
    if(!B){out.push({sh:nm,err:'no-body'});continue;}
    /* ★逐字复算产品**改后**的口径（`mb.inertia/mb.mass`，单体多边形撤 4 倍、圆不撤） */
    var rw2=B.hw||0,rh2=B.hh||0;
    var SC=(Matter.Body&&isFinite(Matter.Body._inertiaScale)&&Matter.Body._inertiaScale>0)
             ?Matter.Body._inertiaScale:4;
    var IuNow=0;
    if(B.mb&&isFinite(B.mb.mass)&&B.mb.mass>1e-9&&isFinite(B.mb.inertia)&&B.mb.inertia>0){
      IuNow=B.mb.inertia/B.mb.mass;
    }else{
      IuNow=B.rad?(B.rad*B.rad/2):((rw2>0&&rh2>0)?(rw2*rw2+rh2*rh2)/3:0);
    }
    /* ★独立 oracle（按**物理类别**给，不抄产品那行）：
         复合体 = 沿墨线的**线密度**分布（`bndI/bndM` 由 mkBoundary 按线段长度加权算出，与 Iu 无关）
         圆     = 实心盘 ½r²
         单体多边形（凸包）= 没有独立口径 ⇒ 只报数（改前/改后应**逐位不变**，那本身就是证据） */
    var klass=null,IuTrue=null;
    var isInkish=(B.wshape==='ring'||B.wshape==='tub'||B.wshape==='trough'
                  ||(B.wshape==='poly'&&!B.closed)||((B.mb&&B.mb.parts&&B.mb.parts.length>1)));
    if(isInkish){
      klass='墨线条带(线密度)'; IuTrue=(B.bndM>0)?(B.bndI/B.bndM):null;
    }else if(B.wshape==='circle'&&B.rad){
      /* 实心盘：半径是**碰撞半径**（含墨厚）—— 产品 R121 写的就是 ½(rad+BND_INK)² */
      klass='实心盘(含墨厚)'; IuTrue=(B.rad+BND_INK)*(B.rad+BND_INK)/2;
    }else if(B.wshape==='rect'){
      /* 实心矩形：fromVertices 的凸包 = 墨迹外扩 BND_INK ⇒ 解析值 (w²+h²)/12 */
      klass='实心矩形(含墨厚)';
      var a1=(rw2+BND_INK),b1=(rh2+BND_INK);
      IuTrue=((2*a1)*(2*a1)+(2*b1)*(2*b1))/12;
    }else{
      klass='单体多边形(仅报数)'; IuTrue=null;
    }
    var dev=(IuTrue&&IuTrue>1e-9)?Math.abs(IuNow-IuTrue)/IuTrue:null;
    out.push({sh:nm,wshape:B.wshape,klass:klass,hw:+rw2.toFixed(2),hh:+rh2.toFixed(2),
              rad:B.rad==null?null:+B.rad.toFixed(2),
              bndM:+B.bndM.toFixed(2),bndI:+B.bndI.toFixed(2),
              IuNow:+IuNow.toFixed(2),
              IuTrue:IuTrue==null?null:+IuTrue.toFixed(2),
              dev:dev==null?null:+(dev*100).toFixed(2)});
  }
  return out;
}"""


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        rows = pg.evaluate(SETUP)
        print("  %-9s %-7s %-16s %10s %10s %10s %8s"
              % ("形状", "wshape", "物理类别", "Iu(新口径)", "Iu(真值)", "hw/hh", "偏差%"))
        bad = []
        for r in rows:
            if r.get("err"):
                print("  %-9s ERR %s" % (r["sh"], r["err"])); continue
            print("  %-9s %-7s %-16s %10.2f %10s %10s %8s"
                  % (r["sh"], r["wshape"], r["klass"], r["IuNow"],
                     r["IuTrue"] if r["IuTrue"] is not None else "-",
                     "%.0f/%.0f" % (r["hw"], r["hh"]),
                     r["dev"] if r["dev"] is not None else "-"))
            if r["dev"] is not None and r["dev"] > 5.0:
                bad.append((r["sh"], r["dev"]))
        print("")
        print("  ★偏差 > 5%% 的形状：%s（%d/%d）"
              % ([("%s %.1f%%" % (n, d)) for n, d in bad] or "无",
                 len(bad), len([r for r in rows if not r.get("err")])))
        print("  判别：**全部** |偏差| < 5% 才算「严格按质量分布」")
        print("页内异常：", s.pageerrors[:3])
        print("R143M_IU_MEASURED: True")


if __name__ == "__main__":
    main()
