"""
_diag_r91a_units.py —— 只打印数据。R91 首跑暴露：角速度 setter 入参量纲不明（输入 8/60
读出 32rad/s = 4 倍），highPureRoll 出现每帧 ×4 正反馈发散（960→3840→15360）。嫌疑：
  ① 我对 Engine 更新频率 U 判断错（setter 换算系数 = body.deltaTime/_baseDelta 依赖 U）
  ② B.rad 不是真实接触半径（rad=10 而 area=475.9）

本 diag 全部用**单次自包含异步 evaluate**（不跨调用共享 window 状态），从真实时基反算：
  A bodies 全字段 + 真实半径（circleRadius / bounds 半宽）
  B update 频次：猴补丁 Matter.Engine.update 计数 → 每帧几次、每次 delta 多少
  C setVelocity 标定：输入 I → 真实 px/s（Δx/Δt），对比惯例读数 *240
  D setAngularVelocity 标定：输入 I → 真实 rad/s（Δangle/Δt），对比惯例读数 *240
"""
import sys

from _harness import Suite

SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  return {n:bodies.length};
}"""

DUMP = r"""()=>{
  var out=[],i;
  for(i=0;i<bodies.length;i++){
    var b=bodies[i],mb=b.mb;
    if(!mb)continue;
    var bnd=mb.bounds;
    out.push({i:i,kind:b.kind,wshape:b.wshape,rad:b.rad,
              circleRadius:mb.circleRadius,
              halfW:+((bnd.max.x-bnd.min.x)/2).toFixed(2),
              halfH:+((bnd.max.y-bnd.min.y)/2).toFixed(2),
              area:+mb.area.toFixed(1),mass:+mb.mass.toFixed(4),
              inertia:+mb.inertia.toFixed(1),
              I_over_mR2_by_rad:(b.rad?+(mb.inertia/(mb.mass*b.rad*b.rad)).toFixed(3):null),
              dt:+mb.deltaTime.toFixed(3)});
  }
  return {bodies:out,mode:PHYS_MODE,tool:{mode:TOOL.mode,shape:TOOL.shape}};
}"""

# 猴补丁计数：20 个 rAF 帧内 Engine.update 被调用几次、每次 delta 是多少
COUNT = r"""async (arg)=>{
  var orig=Matter.Engine.update, cnt=0, deltas={};
  Matter.Engine.update=function(e,d){cnt++;deltas[d]=(deltas[d]||0)+1;return orig.apply(this,arguments);};
  var n=arg.frames||20;
  await new Promise(function(res){var k=0;(function tick(){if(++k>=n)return res();requestAnimationFrame(tick);})();});
  Matter.Engine.update=orig;
  return {updates:cnt,frames:n,per_frame:cnt/n,deltas:deltas};
}"""

# 线性标定（自包含）：给输入 I，等 N 帧后用真实位移/真实时间算 px/s
CAL_LIN = r"""async (arg)=>{
  var B=null,i;
  for(i=bodies.length-1;i>=0;i--){if(bodies[i].kind==='W')B=bodies[i];}
  if(!B)return {err:'no-body'};
  Matter.Sleeping.set(B.mb,false);
  Matter.Body.setVelocity(B.mb,{x:arg.I,y:0});
  var t0=performance.now(),x0=B.mb.position.x,n=arg.frames||40;
  await new Promise(function(res){var k=0;(function tick(){if(++k>=n)return res();requestAnimationFrame(tick);})();});
  var t1=performance.now(),x1=B.mb.position.x;
  return {I:arg.I,true_px_s:+((x1-x0)/((t1-t0)/1000)).toFixed(2),
          read240:+(B.mb.velocity.x*240).toFixed(2),
          prop:+B.mb.velocity.x.toFixed(4)};
}"""

# 角标定（自包含）：悬空 + 给输入 I，等 N 帧后用真实转角/真实时间算 rad/s
CAL_ANG = r"""async (arg)=>{
  var B=null,i;
  for(i=bodies.length-1;i>=0;i--){if(bodies[i].kind==='W')B=bodies[i];}
  if(!B)return {err:'no-body'};
  Matter.Sleeping.set(B.mb,false);
  Matter.Body.setPosition(B.mb,{x:B.mb.position.x,y:B.mb.position.y-250});
  Matter.Body.setVelocity(B.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(B.mb,arg.I);
  var t0=performance.now(),a0=B.mb.angle,n=arg.frames||30;
  await new Promise(function(res){var k=0;(function tick(){if(++k>=n)return res();requestAnimationFrame(tick);})();});
  var t1=performance.now(),a1=B.mb.angle;
  return {I:arg.I,true_rad_s:+((a1-a0)/((t1-t0)/1000)).toFixed(3),
          read240:+(B.mb.angularVelocity*240).toFixed(3),
          prop:+B.mb.angularVelocity.toFixed(5)};
}"""


def draw_circle(pg):
    pg.evaluate("()=>{TOOL.mode='shape';TOOL.shape='circle';}")
    pg.mouse.move(400, 150); pg.mouse.down()
    pg.mouse.move(400, 320)
    pg.mouse.up()
    pg.wait_for_timeout(2600)


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 104)
        print("_diag_r91a_units  基线 = %s" % html)
        print("=" * 104)
        pg.goto(s.url); pg.wait_for_timeout(800)

        print("\n【A】鼠标画圆后的实体几何")
        pg.evaluate(SETUP)
        draw_circle(pg)
        d = pg.evaluate(DUMP)
        print("    tool=%s mode=%s" % (d["tool"], d["mode"]))
        for b in d["bodies"]:
            print("    %s" % b)

        print("\n【B】Engine.update 频次（20 个 rAF 帧内计数）")
        print("    %s" % pg.evaluate(COUNT, {"frames": 20}))

        print("\n【C】setVelocity 标定（真实 px/s）")
        pg.evaluate(SETUP)
        draw_circle(pg)
        for I in (1.0, 4.0, 16.0):
            print("    %s" % pg.evaluate(CAL_LIN, {"I": I, "frames": 40}))

        print("\n【D】setAngularVelocity 标定（真实 rad/s）")
        pg.evaluate(SETUP)
        draw_circle(pg)
        for I in (0.0333, 0.1, 0.4):
            print("    %s" % pg.evaluate(CAL_ANG, {"I": I, "frames": 30}))

        print("\n页面异常：%s" % (str(s.pageerrors[:3]) if s.pageerrors else "无"))


if __name__ == "__main__":
    main()
