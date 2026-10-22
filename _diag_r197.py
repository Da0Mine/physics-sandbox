# -*- coding: utf-8 -*-
"""_diag_r197.py —— 给 r51-D / r80-C / r88-G / r102-A5 的「杠杆撬动」判据做**重定界**。

背景（本 diag 要钉死的一句话）：
  这四套探针的杠杆夹具都是「**静态**支点 + 重物砸杆端」，判据落在 `rod._hinge` 帧数
  与「左端上升 > 5px」上。而当前产品的杠杆机制是 `rodHingeTorque`，它第一件事就是
      `if(h.kind==='T'||!h.mb||h.mb.isStatic)continue;`
  ⇒ **静态宿主被显式跳过**（R131-33/R131-40/R131-48 一路演化下来的语义：
     静态体的力矩由 Matter 自己管，手写通道只管动态宿主）。
  ⇒ 那四套的夹具在**当前语义下**不可能满足它们的判据（`_hinge` 恒 0、上升恒 0）
     —— 这是**夹具选错了宿主类型**，不是产品没有杠杆。

本 diag 用同一把尺子（左端 y 的峰峰幅度）在**两种宿主**上各量一次：
  臂 H：静态支点（= 那四套的夹具）          预期：杆不转（rodHingeTorque 跳过静态宿主）
  臂 W：双动态宿主（= 用户实际会搭的跷跷板） 预期：杆被撬转（`_diag_r148.py` 已知 57px）

判读：
  · 若臂 W 有动静而臂 H 没动静 ⇒ 判据要**换夹具/换观测量**（改尺子），产品无回归；
  · 若两臂都没动静 ⇒ 产品侧真的丢了杠杆，要改产品。
  同时打印 `rodHingeTorque` 在当前产品里的**实际作用面**（哪些宿主被跳过、哪些被施力矩），
  让「静态被跳过」这句结论有直接证据，而不是靠读代码推断。

用法： /d/python3.12.1/python.exe -u _diag_r197.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
print("=" * 116)
print("杠杆判据重定界：静态支点 vs 双动态宿主   基线 = %s" % HTML)
print("=" * 116)

# 通用跷跷板夹具：`mode` = 'static'（静态支点）| 'dyn'（两个动态宿主）
LEVER = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];if(!b.dead)try{killBody(b);}catch(e){}}
  if(typeof ensureMatter==='function')ensureMatter();
  PHYS_MODE='uni';
  var gY=(typeof groundY!=='undefined')?groundY:800;
  function mk(pts){var B=mkBoundary(pts,{shape:'poly',closed:true});
    if(B&&B.mb)Matter.Sleeping.set(B.mb,false);return B;}
  // 支点（两种模式共用几何；static 模式下把它钉死）
  var pivot=mk([[580,320],[620,320],[620,340],[580,340]]);
  // 杠杆：长条 200×16，中心 (600,300)
  var beam=mk([[500,292],[700,292],[700,308],[500,308]]);
  // 铰链：把杠杆中心锚到支点上
  var hg=makeHinge(600,300);
  hg.e0.x=600;hg.e0.y=300;refreshSpringGeom(hg);
  hg.anc=[{B:pivot},{B:beam}];
  springAnchorOffset(hg,0);springAnchorOffset(hg,1);
  if(cfg.mode==='static'){pivot.fixed=true;Matter.Body.setStatic(pivot.mb,true);}
  // 重物：50 倍质量，从上方砸杠杆右端
  var w=mk([[680,80],[716,80],[716,116],[680,116]]);
  Matter.Body.setMass(w.mb,50*Math.max(0.001,beam.mb.mass));
  Matter.Body.setVelocity(w.mb,{x:0,y:900/60});
  window.__lv={pivot:pivot,beam:beam,w:w,hg:hg};
  return {anc:[!!hg.anc[0],!!hg.anc[1]],
          pivotStatic:!!pivot.mb.isStatic,
          beamDynamic:!(beam.mb.isStatic),
          mBeam:+beam.mb.mass.toFixed(2),mW:+w.mb.mass.toFixed(2)};}"""

# 逐帧采样：杠杆角、左端 y、以及 rodHingeTorque 对每个宿主做的事
SAMPLE = r"""()=>({w:+(window.__lv.beam.mb.angularVelocity*57.3).toFixed(2),
  ang:+(window.__lv.beam.mb.angle*57.3).toFixed(2),
  yL:+(window.__lv.beam.mb.position.y+Math.sin(window.__lv.beam.mb.angle)*(-100)).toFixed(1),
  yR:+(window.__lv.beam.mb.position.y+Math.sin(window.__lv.beam.mb.angle)*(100)).toFixed(1)})"""

# 直接问 rodHingeTorque 的作用面：手动按它的门逐条判
SURFACE = r"""()=>{
  var out=[];
  for(var i=0;i<bodies.length;i++){
    var R=bodies[i];
    if((R.kind!=='T'&&!(R.kind==='S'&&R.hinge))||R.dead||!R.anc)continue;
    for(var e=0;e<2;e++){
      var a=R.anc[e];if(!a||!a.B||a.B.dead)continue;
      var h=a.B;
      var skip=null;
      if(h.kind==='T')skip='宿主是杆(T)';
      else if(!h.mb)skip='宿主无 Matter 体';
      else if(h.mb.isStatic)skip='★宿主是静态体（静态支点走这条）';
      if(R._rodAngleLock)skip='固定角度模式';
      out.push({connKind:R.kind,e:e,hostKind:h.kind,hostStatic:!!(h.mb&&h.mb.isStatic),
                hostHasMb:!!h.mb,skipped:skip});
    }
  }
  return out;}"""


def main():
    with Suite(viewport=(1400, 900), html=HTML) as s:
        pg = s.page
        for mode, name in [("static", "臂 H：**静态**支点（= r51-D/r80-C/r88-G/r102-A5 的夹具）"),
                           ("dyn", "臂 W：**双动态**宿主（= 用户实际搭的跷跷板）")]:
            pg.goto(s.url)
            pg.wait_for_timeout(800)
            st = pg.evaluate(LEVER, {"mode": mode})
            print("\n" + "-" * 100)
            print(name)
            print("  夹具: %s" % st)
            print("  rodHingeTorque 作用面: %s" % pg.evaluate(SURFACE))
            ys = []
            for t in range(12):
                pg.wait_for_timeout(150)
                m = pg.evaluate(SAMPLE)
                ys.append(m)
            for i, m in enumerate(ys):
                print("    t=%.2fs  角=%s°  ω=%s°/s  左端y=%s  右端y=%s"
                      % (i * 0.15, m["ang"], m["w"], m["yL"], m["yR"]))
            amp = max(x["yL"] for x in ys) - min(x["yL"] for x in ys)
            angamp = max(abs(x["ang"]) for x in ys)
            print("  ⇒ 左端 y 峰峰 = %.1f px   最大 |角| = %.2f°   %s"
                  % (amp, angamp, "有杠杆 ✔" if amp > 15 else "无杠杆 ✘"))
        errs = s.pageerrors
        print("\n[页内错误] %s" % (errs if errs else "无"))
    print("=" * 116)
    print("DIAG_R197_DONE")


main()
