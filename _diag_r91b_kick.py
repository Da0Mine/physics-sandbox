"""
_diag_r91b_kick.py —— 只打印数据。_diag_r91a 留下一个矛盾：
  【C】段 kick 后球以 240px/s **匀速不衰减**（读数 prop 恒=输入 I，像完全没摩擦）
  但 _probe_r91 的 A4/C1 却正常收敛到 320.06（= v₀/3，说明滑动摩擦生效了）
两种可能：① 诊断里球根本没接触地面（悬空/落体）② 探针里的收敛是别的原因。
本 diag 把 kick 后 30 帧的 **逐帧** x / y / prop_vx / prop_om / touching 全部打印，
一次看清：是否接触、是否有滑动摩擦、ω 是否被带上（v₀/3 的成因）。
"""
import sys

from _harness import Suite

SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  return {n:bodies.length};
}"""

REST = r"""()=>{
  var B=null,i;
  for(i=bodies.length-1;i>=0;i--){if(bodies[i].kind==='W')B=bodies[i];}
  if(!B)return {err:'no-body'};
  var tch=false,np=0;
  if(MW){var L=MW.engine.pairs.list;
    for(var k=0;k<L.length;k++){if(!L[k].isActive)continue;np++;
      var a=L[k].bodyA.parent||L[k].bodyA,b=L[k].bodyB.parent||L[k].bodyB;
      if(a===B.mb||b===B.mb)tch=true;}}
  return {y:+B.mb.position.y.toFixed(1),x:+B.mb.position.x.toFixed(1),
          rad:B.rad,circleRadius:B.mb.circleRadius,
          prop_vx:+B.mb.velocity.x.toFixed(4),prop_om:+B.mb.angularVelocity.toFixed(5),
          friction:+B.mb.friction.toFixed(3),frictionAir:+B.mb.frictionAir.toFixed(4),
          restitution:+B.mb.restitution.toFixed(3),sl:B.mb.isSleeping,
          touching:tch,pairs:np,groundY:(typeof groundY!=='undefined'?groundY:'?')};
}"""

# kick 后逐帧采样（自包含异步）：记录 x/y/prop_vx/prop_om/touching
KICK = r"""async (arg)=>{
  var B=null,i;
  for(i=bodies.length-1;i>=0;i--){if(bodies[i].kind==='W')B=bodies[i];}
  if(!B)return {err:'no-body'};
  Matter.Sleeping.set(B.mb,false);
  Matter.Body.setVelocity(B.mb,{x:arg.I,y:0});   // I = px/s ÷60
  Matter.Body.setAngularVelocity(B.mb,0);
  var rows=[],t0=performance.now(),n=arg.frames||30,mb=B.mb;
  await new Promise(function(res){
    var k=0;
    (function tick(){
      var tch=false;
      if(MW){var L=MW.engine.pairs.list;
        for(var q=0;q<L.length;q++){if(!L[q].isActive)continue;
          var a=L[q].bodyA.parent||L[q].bodyA,b=L[q].bodyB.parent||L[q].bodyB;
          if(a===mb||b===mb){tch=true;break;}}}
      rows.push({t:+((performance.now()-t0)/1000).toFixed(3),
                 x:+mb.position.x.toFixed(2),y:+mb.position.y.toFixed(2),
                 v:+mb.velocity.x.toFixed(3),om:+mb.angularVelocity.toFixed(4),
                 tch:tch?1:0,sl:mb.isSleeping?1:0});
      if(++k>=n)return res();
      requestAnimationFrame(tick);
    })();
  });
  return {rows:rows,I:arg.I,R:B.rad,cr:B.mb.circleRadius};
}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 104)
        print("_diag_r91b_kick  基线 = %s" % html)
        print("=" * 104)
        pg.goto(s.url); pg.wait_for_timeout(800)

        pg.evaluate("()=>{TOOL.mode='shape';TOOL.shape='circle';}")
        pg.mouse.move(400, 150); pg.mouse.down()
        pg.mouse.move(400, 320)
        pg.mouse.up()
        pg.wait_for_timeout(2600)

        print("\n【静止态】%s" % pg.evaluate(REST))

        for I in (4.0,):
            k = pg.evaluate(KICK, {"I": I, "frames": 30})
            print("\n【kick I=%s（= %s px/s）逐帧】R=%s circleRadius=%s"
                  % (I, I * 60, k["R"], k["cr"]))
            print("    %-6s %-9s %-9s %-8s %-9s %-4s %-3s"
                  % ("t(s)", "x", "y", "v(prop)", "om(prop)", "tch", "sl"))
            rows = k["rows"]
            for r in rows:
                print("    %-6s %-9s %-9s %-8s %-9s %-4d %-3d"
                      % (r["t"], r["x"], r["y"], r["v"], r["om"], r["tch"], r["sl"]))
            # 逐帧真实速度（Δx/Δt）与「读数×240」对照
            print("    真实 px/s（相邻帧）: " + " ".join(
                "%.0f" % ((rows[i + 1]["x"] - rows[i]["x"]) /
                          max(1e-6, rows[i + 1]["t"] - rows[i]["t"]))
                for i in range(0, min(12, len(rows) - 1))))
            print("    读数 v×240        : " + " ".join(
                "%.0f" % (r["v"] * 240) for r in rows[:12]))
            print("    ωR（用 circleRadius）: " + " ".join(
                "%.0f" % (r["om"] * 240 * k["cr"]) for r in rows[:12]))

        print("\n页面异常：%s" % (str(s.pageerrors[:3]) if s.pageerrors else "无"))


if __name__ == "__main__":
    main()
