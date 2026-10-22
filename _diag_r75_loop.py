# -*- coding: utf-8 -*-
"""验证「页面自己的物理循环是否还活着」——如果活着，我的 requestAnimationFrame 覆盖没生效，
一切「确定性驱动」的夹具其实都在被页面循环同时驱动（这正是 R75 组 A 最初失去判别力的原因）。

做法：建一个孤立体，**不调用任何 Engine.update**，只让 Playwright 等 1 秒，看球自己动没动。

用法：  python _diag_r75_loop.py [index.html]
"""
import sys

from _harness import Suite

JS_SETUP = r"""()=>{
  window.__t={};
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  // 记录 rAF 被覆盖前的样子
  window.__t.rafIsNative=(requestAnimationFrame+'').indexOf('native code')>=0;
  var kk,aa,p=[];
  for(kk=0;kk<40;kk++){aa=kk/40*6.2832;p.push([700+20*Math.cos(aa),200+20*Math.sin(aa)]);}
  var b=mkBoundary(p,{shape:'circle',rad:20,closed:true});
  b.mb.collisionFilter.mask=0; b.mb.frictionAir=0;
  Matter.Body.setVelocity(b.mb,{x:0,y:0});
  Matter.Sleeping.set(b.mb,false);
  window.__t.ball=b;
  window.__t.y0=b.mb.position.y;
  window.__t.updBefore=(MW.engine.timing.timestamp||0);
  return {y0:b.mb.position.y, rafNative:window.__t.rafIsNative};
}"""

JS_READ = r"""()=>{
  var b=window.__t.ball;
  return {y:b.mb.position.y, dy:b.mb.position.y-window.__t.y0,
          sp:Math.hypot(b.mb.velocity.x,b.mb.velocity.y),
          sleeping:b.mb.isSleeping,
          tBefore:window.__t.updBefore, tNow:(MW.engine.timing.timestamp||0)};
}"""

JS_KILLRAF = r"""()=>{
  // 这次的覆盖是「在页面初始化之后」执行的
  window.__rafOverride=(requestAnimationFrame+'').indexOf('native code')<0;
  var orig=window.requestAnimationFrame;
  window.requestAnimationFrame=function(){};
  return {alreadyOverridden:window.__rafOverride,
          orig:orig+'',
          nowOverridden:true};
}"""

JS_REARM = r"""()=>{
  // 覆盖之后再等：如果球不动了，就证明之前它确实被页面循环驱动
  var b=window.__t.ball;
  window.__t.y1=b.mb.position.y;
  return {y1:b.mb.position.y,
          tNow:(MW.engine.timing.timestamp||0)};
}"""

JS_FINAL = r"""()=>{
  var b=window.__t.ball;
  return {y2:b.mb.position.y, dy: b.mb.position.y-window.__t.y1,
          tNow:(MW.engine.timing.timestamp||0)};
}"""


def main():
    with Suite(html=sys.argv[1] if len(sys.argv) > 1 else "index.html") as s:
        s.page.goto(s.url)
        s.page.wait_for_timeout(900)
        print("== 阶段 1：不覆盖 rAF，建孤立体后静等 1s（期间不调 Engine.update）==")
        a = s.page.evaluate(JS_SETUP)
        print("   建体后 y=%.1f   rAF 是原生实现=%s" % (a["y0"], a["rafNative"]))
        s.page.wait_for_timeout(1000)
        b = s.page.evaluate(JS_READ)
        print("   等 1s 后：dy=%.1f  v=%.1f  sleeping=%s  引擎时间戳 %s → %s"
              % (b["dy"], b["sp"], b["sleeping"], b["tBefore"], b["tNow"]))
        print("   ⇒ %s" % ("页面循环**活着**（球自己动了）" if abs(b["dy"]) > 1
                           else "页面循环没在驱动（球没动）"))

        print("\n== 阶段 2：现在覆盖 rAF，再静等 1s ==")
        c = s.page.evaluate(JS_KILLRAF)
        print("   覆盖前 rAF 是原生的=%s" % (not c["alreadyOverridden"],))
        print("   捕获到的 rAF 引用 = %s" % c["orig"][:60])
        d = s.page.evaluate(JS_REARM)
        s.page.wait_for_timeout(1000)
        e = s.page.evaluate(JS_FINAL)
        print("   覆盖后等 1s：dy=%.1f  引擎时间戳 %s → %s"
              % (e["dy"], d["tNow"], e["tNow"]))
        print("   ⇒ %s" % ("覆盖生效，循环停了" if abs(e["dy"]) < 1 else "循环仍在跑"))


main()
