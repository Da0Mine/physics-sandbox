# -*- coding: utf-8 -*-
# _time_r131_rope.py —— 绳链帧耗时微基准（定性 CORE 27min 是否 rope 造成）
#   场景1：弹簧 ×4（旧路径）
#   场景2：绳   ×4（新 verlet 链路径）
#   各跑 300 帧实时 rAF，测平均帧耗时（页面 tick 会被 headless rAF 频率影响，
#   但两场景同条件对比，比值有效）。
# 用法：python _time_r131_rope.py
import os
from playwright.sync_api import sync_playwright

BENCH = r"""(which)=>{
  clearAll();
  PHYS_MODE='uni';
  placeDevice('ground',700,900);
  var A=placeDevice('ground',400,300,200);      // 固定板当锚
  var i,devs=[];
  for(i=0;i<4;i++){
    var x=430+i*120;
    if(which==='spring'){ devs.push(makeSpring(x,330,x,600)); }
    else{ var r=makeRope(x,330,x,600); springTryAnchor(r); devs.push(r); }
  }
  // 唤醒一切，防睡眠让两场景工作量不一致
  for(i=0;i<bodies.length;i++){if(bodies[i].mb)Matter.Sleeping.set(bodies[i].mb,false);}
  return {n:devs.length,first:devs[0].kind||'S',nodes:devs[0].nodes?devs[0].nodes.length:null};
}"""

MEASURE = r"""()=>{
  // 直接量 stepSprings 本体：连调 600 次（dt=1/60），排除 vsync 上限的掩蔽
  var N=600, t0=performance.now();
  for(var i=0;i<N;i++)stepSprings(1/60);
  var t1=performance.now();
  // 再量一次含 Matter 步进的整帧（frame 等价物）做参照
  return {perCallUs:+((t1-t0)/N*1000).toFixed(1)};
}"""

def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 1400, "height": 1000})
        pg.goto("file:///" + os.path.abspath("index.html").replace("\\", "/"))
        pg.wait_for_timeout(700)
        for which in ("spring", "rope"):
            info = pg.evaluate(BENCH, which)
            pg.wait_for_timeout(300)   # 让场景稳定
            m = pg.evaluate(MEASURE, {})
            print(which, info, "->", m["perCallUs"], "us/call(stepSprings)")
        br.close()
    print("DONE")

main()
