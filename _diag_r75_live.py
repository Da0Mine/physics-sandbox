# -*- coding: utf-8 -*-
"""R75 需求① 的**端到端**夹具：不接管物理循环，让页面自己按 60fps 跑，
Python 侧只做**只读采样**（因此不插入任何帧缝，也不受 Matter 的 correction 项影响）。

为什么放弃「同步 240Hz 驱动」：
  Matter 0.20 的 Engine.update 内部有 correction = delta/timing.lastDelta 这一项。
  页面循环按 16.67ms 跑，我改用 4.1667ms 时两者在交接处互相拉扯，实测同一个孤立体
  在「同步驱动」下 1s 只掉 376.5px、在「页面循环」下掉 1305.4px。既然用户感知的就是
  页面循环，夹具就该跑页面循环。

几何用 tub(380,300,1020,700)（整个形状在地面线 groundY=720 以上 ⇒ mkBoundary 不会上抬），
发射点由 bndPts（真实世界点）反推，不手填。

用法：  python _diag_r75_live.py [index.html]
"""
import sys

from _harness import Suite

JS_SETUP = r"""()=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  var o=shapeOutline('tub',380,300,1020,700);
  var host=mkBoundary(o.pts,{shape:'tub',closed:true,arcs:o.arcs});
  if(!host)return {err:'no-host'};
  applyParam(host,PARAM_DEFS.wfrict,0);
  applyParam(host,PARAM_DEFS.wbounc,0);
  host.fixed=true;Matter.Body.setStatic(host.mb,true);
  var wp=bndPts(host);
  var xs=wp.map(function(q){return q[0];});
  var xc=(Math.min.apply(null,xs)+Math.max.apply(null,xs))/2;
  var fy=-1e9,fx=0,k;
  for(k=0;k<wp.length;k++)if(Math.abs(wp[k][0]-xc)<220&&wp[k][1]>fy){fy=wp[k][1];fx=wp[k][0];}
  var rad=20, offX=150, tx=fx+offX, best=null, bd=1e9;
  // 发射点：默认「槽底右侧 offX 处的壁面点」；也可由 argv 给 (目标x, 目标y) 选最近的壁面点，
  // 用来测大落差（高速）下的损耗。
  var wantX=(window.__LX!=null)?window.__LX:tx, wantY=(window.__LY!=null)?window.__LY:null;
  for(k=0;k<wp.length;k++){
    if(wp[k][1]>=fy-1)continue;
    var d=Math.abs(wp[k][0]-wantX)+((wantY!=null)?Math.abs(wp[k][1]-wantY):0);
    if(d<bd){bd=d;best=wp[k];}
  }
  if(!best)return {err:'no-launch'};
  var lx=best[0], ly=best[1]-rad;
  var kk,aa,p=[];
  for(kk=0;kk<40;kk++){aa=kk/40*6.2832;p.push([lx+rad*Math.cos(aa),ly+rad*Math.sin(aa)]);}
  var ball=mkBoundary(p,{shape:'circle',rad:rad,closed:true});
  if(!ball)return {err:'no-ball'};
  applyParam(ball,PARAM_DEFS.wfrict,0);
  applyParam(ball,PARAM_DEFS.wbounc,0);
  Matter.Body.setVelocity(ball.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(ball.mb,0);
  Matter.Sleeping.set(ball.mb,false);
  window.__g={ball:ball,host:host};
  return {floor:[Math.round(fx),Math.round(fy)],launch:[Math.round(lx),Math.round(ly)],
          mass:ball.mb.mass, inertia:ball.mb.inertia, GRAV:GRAV,
          inZ:(typeof EL_Z!=='undefined')&&EL_Z.indexOf(ball.mb)>=0,
          Y0:ball.mb.position.y};
}"""

JS_SAMPLE = r"""()=>{
  var b=window.__g.ball.mb;
  return [b.position.x,b.position.y,b.velocity.x,b.velocity.y,b.angularVelocity];
}"""


def main():
    with Suite(html=sys.argv[1] if len(sys.argv) > 1 else "index.html") as s:
        s.page.goto(s.url)
        s.page.wait_for_timeout(900)
        st = s.page.evaluate("(a)=>{window.__LX=a[0];window.__LY=a[1];}",
                            [float(sys.argv[2]) if len(sys.argv) > 2 else None,
                             float(sys.argv[3]) if len(sys.argv) > 3 else None])
        st = s.page.evaluate(JS_SETUP)
        if "err" in st:
            print("ERR", st["err"]); return
        m, I, g = st["mass"], st["inertia"], st["GRAV"]
        print("槽底=%s  发射点=%s  质量=%.3f 转动惯量=%.3f GRAV=%s  inZ=%s"
              % (st["floor"], st["launch"], m, I, g, st["inZ"]))
        kr = g / 1000.0
        E, H, trace = [], [], []
        N = 60
        for i in range(N):                      # 每 0.2s 采一次，共 12s
            s.page.wait_for_timeout(200)
            x, y, vx, vy, w = s.page.evaluate(JS_SAMPLE)
            ke = 0.5 * m * (vx * vx + vy * vy) + 0.5 * I * w * w
            pe = m * kr * (900 - y)
            E.append(ke + pe); H.append(y)
            trace.append((round(x), round(y), round((vx * vx + vy * vy) ** .5, 1)))
        # 2 秒一窗（10 个样本）的平均能量
        wins = [sum(E[i * 10:(i + 1) * 10]) / 10 for i in range(6)]
        print("每0.2s 能量: %s" % [round(e) for e in E])
        print("2秒窗均值  : %s" % [round(w) for w in wins])
        d = (wins[-1] - wins[0]) / max(1, wins[0])
        print("首末窗漂移 : %+.2f%%" % (100 * d))
        print("每0.2s 最高点y: %s" % [round(h) for h in H])
        print("轨迹(x,y,|v|) 每0.4s: %s" % trace[::2])


main()
