# -*- coding: utf-8 -*-
"""_diag_r75_energy3.py —— 只量不改：需求①「μ=0 时球在凹槽里越滑越低，弧里没事」。

与 _diag_r75_tubenergy.py 的区别（修夹具缺陷）：
  · `lowest` 原来取「y 最大的那个点」—— 全凹槽的两条**竖直壁**下端点也有同样大的 y，
    取到的可能是壁端而不是碗底 ⇒ 球被生成在槽**外面**，落下去跟槽毫无关系（实测 armed
    ballY=678，而碗底在 514）。改成「y 在 maxy-1.5px 内的所有点的 x 平均值」= 真正的底面中心。
  · 能量判据改成**总机械能** E = ½v² + ½(I/m)ω² + gEff·y，页面内 rAF 采样 60Hz，
    量「窗口能量」的漂移（相位无关），并同时给出转向点高度序列做交叉验证。

夹具：真鼠标画 host → 立刻冻结 → 在**内底面**上方 12px 生成球 → μ=0/e=0/air=0 →
静置 → 给水平初速 → 采样 10s。
"""
import sys
from _harness import Suite

BOTTOM_JS = """(mode)=>{
  var B=null;
  for(var i=0;i<bodies.length;i++){var C=bodies[i];
    if(C.kind==='W'&&C.tag==='host'&&!C.dead){B=C;break;}}
  if(!B)return {err:'no-host'};
  var c=Math.cos(B.th||0),s=Math.sin(B.th||0),k;
  var w=[];
  for(k=0;k<B.pts.length;k++){
    var wx=B.x+B.pts[k][0]*c-B.pts[k][1]*s, wy=B.y+B.pts[k][0]*s+B.pts[k][1]*c;
    w.push([wx,wy]);
  }
  var ys=w.map(function(q){return q[1];});
  var key=(mode==='top')?Math.min.apply(null,ys):Math.max.apply(null,ys);
  var band=(mode==='top')?1.5:-1.5;
  var xs=[];
  for(k=0;k<w.length;k++){if(Math.abs(w[k][1]-key)<=1.5)xs.push(w[k][0]);}
  var sx=0; for(k=0;k<xs.length;k++)sx+=xs[k];
  var bx=sx/xs.length, by=key;
  var spread=Math.max.apply(null,xs)-Math.min.apply(null,xs);
  return {bottomX:bx,bottomY:by,spread:spread,nBand:xs.length,nPts:w.length,
          bboxX:[Math.min.apply(null,w.map(function(q){return q[0];})),
                 Math.max.apply(null,w.map(function(q){return q[0];}))],
          bboxY:[Math.min.apply(null,ys),Math.max.apply(null,ys)],
          hostShape:B.wshape};
}"""

PLACE_JS = """(o)=>{
  var B=null;
  for(var i=0;i<bodies.length;i++){var C=bodies[i];
    if(C.kind==='W'&&C.tag==='host'&&!C.dead){B=C;break;}}
  if(!B)return {err:'no-host'};
  var rad=16, bx=o.bx, by=(o.mode==='top')?(o.by+rad+12):(o.by-rad-12);
  var ou=shapeOutline('circle',bx-rad,by-rad,bx+rad,by+rad);
  var ball=mkBoundary(ou.pts,{shape:'circle',rad:ou.rad,closed:true});
  if(!ball)return {err:'no-ball'};
  ball.tag='ball';
  return {bx:bx,by:by,y0:ball.y,x0:ball.x,rad:rad};
}"""

ARM_JS = """()=>{
  var host=null,ball=null;
  for(var i=0;i<bodies.length;i++){var B=bodies[i];
    if(B.kind==='W'&&B.tag==='host')host=B;
    if(B.kind==='W'&&B.tag==='ball')ball=B;}
  if(!host||!ball)return {err:'missing'};
  [host,ball].forEach(function(B){B.wFrict=0;applyWFrict(B);
    B.wBounc=0;applyWBounc(B);B.wAir=0;applyWAir(B);});
  ball.vx=0;ball.vy=0;ball.om=0;
  if(ball.mb){Matter.Body.setVelocity(ball.mb,{x:0,y:0});
              Matter.Body.setAngularVelocity(ball.mb,0);}
  return {mu:wEffMu(host),rest:effRest(host),restB:effRest(ball),
          static:host.mb?host.mb.isStatic:null,
          ballY:ball.y,hostY:host.y,
          pairs:(function(){var r=[],L=MW.engine.pairs.list;
            for(var i=0;i<L.length;i++){var p=L[i];
            if(p.bodyA===host.mb||p.bodyB===host.mb){r.push({f:p.friction,fs:p.frictionStatic,
              r:p.restitution});}}return r;})()};
}"""

# 页面内 rAF 采样：总机械能（Matter 单位）+ 转向点
SAMPLE_JS = """(opt)=>{
  var ball=null;
  for(var i=0;i<bodies.length;i++){var B=bodies[i];
    if(B.kind==='W'&&B.tag==='ball'&&!B.dead)ball=B;}
  if(!ball||!ball.mb)return 'no-ball';
  var mb=ball.mb, g=MW.engine.gravity, gEff=g.y*g.scale;   // px/step^2
  window.__S=[]; var t0=performance.now(), n=0;
  function E(){
    var v2=mb.velocity.x*mb.velocity.x+mb.velocity.y*mb.velocity.y;
    var rot=mb.inertia>0?(mb.inertia/mb.mass)*mb.angularVelocity*mb.angularVelocity:0;
    return 0.5*v2+0.5*rot-gEff*mb.position.y;
  }
  function tick(){
    window.__S.push([performance.now()-t0,ball.x,ball.y,ball.vx,ball.vy,
                     mb.angularVelocity,E(),++n]);
    if(performance.now()-t0<opt.ms)requestAnimationFrame(tick);
    else window.__Sok=true;
  }
  requestAnimationFrame(tick);
  return 'started';
}"""


def run_case(pg, shape, vx, ms=10000, tag="", mode='bottom'):
    print("\n===================== %s %s =====================" % (shape, tag))
    pg.evaluate("""()=>{
      for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
        if(B.kind==='W'&&!B.dead){if(B.mb)Matter.Composite.remove(MW.wLayer,B.mb);B.dead=true;}}
      bodies=bodies.filter(function(x){return !x.dead;});
      return true;}""")
    pg.wait_for_timeout(200)
    if not pg.evaluate("()=>!!TOOL.open"):
        pg.click('#ttoggle'); pg.wait_for_timeout(250)
    pg.click('[data-tool="shape"]'); pg.wait_for_timeout(250)
    pg.click('[data-shape="%s"]' % shape); pg.wait_for_timeout(250)
    cx, cy = 560.0, 430.0
    if shape == 'tub':
        pg.mouse.move(cx - 150, cy - 60); pg.mouse.down()
        pg.mouse.move(cx, cy - 60, steps=6)
        pg.mouse.move(cx + 150, cy + 60, steps=8); pg.wait_for_timeout(70); pg.mouse.up()
    elif shape == 'rect':
        # 宽扁矩形 = 水平地面（滑行对照）
        pg.mouse.move(cx - 320, cy); pg.mouse.down()
        pg.mouse.move(cx, cy, steps=6)
        pg.mouse.move(cx + 320, cy + 12, steps=6); pg.wait_for_timeout(70); pg.mouse.up()
    else:
        pg.mouse.move(cx, cy); pg.mouse.down()
        pg.mouse.move(cx, cy + 80, steps=6)
        pg.mouse.move(cx, cy + 150, steps=6); pg.wait_for_timeout(70); pg.mouse.up()
    pg.wait_for_timeout(120)
    pg.evaluate("""()=>{for(var i=0;i<bodies.length;i++){var B=bodies[i];
      if(B.kind==='W'&&!B.dead){B.tag='host';B.fixed=true;B.vx=0;B.vy=0;B.om=0;
        if(B.mb)Matter.Body.setStatic(B.mb,true);return true;}}return false;}""")
    pg.wait_for_timeout(150)
    b = pg.evaluate(BOTTOM_JS, mode)
    print("  bottom:", b)
    if b.get('err') or b.get('spread', 0) <= 0:
        print("  夹具不合格（spread=%.1f）" % b.get('spread', -1)); return None
    info = pg.evaluate(PLACE_JS, {"bx": b['bottomX'], "by": b['bottomY'], "mode": mode})
    print("  place:", info)
    if info.get('err'):
        return None
    pg.wait_for_timeout(1600)
    armed = pg.evaluate(ARM_JS)
    print("  armed:", armed)
    if armed.get('err'):
        return None
    pg.wait_for_timeout(900)
    if vx:
        pg.evaluate("""(v)=>{
          for(var i=0;i<bodies.length;i++){var B=bodies[i];
            if(B.kind==='W'&&B.tag==='ball'&&B.mb){
              Matter.Sleeping.set(B.mb,false);
              Matter.Body.setVelocity(B.mb,{x:v/60,y:0});return true;}}
          return false;}""", vx)
    pg.wait_for_timeout(60)
    pg.evaluate("()=>{window.__S=[];window.__Sok=false;}")
    pg.evaluate(SAMPLE_JS, {"ms": ms})
    pg.wait_for_timeout(ms + 700)
    rows = pg.evaluate("()=>window.__S||[]")
    if len(rows) < 100:
        print("  采样不足", len(rows)); return None
    # 能量窗口：跳过最初 0.4s 瞬态，比较 1.0~2.5s 与 末 1.5s 的**均值**
    def win(a, b_):
        v = [r[6] for r in rows if a <= r[0] <= b_]
        return sum(v) / len(v) if v else float('nan')
    tmax = rows[-1][0]
    e1 = win(1000, 2500); e2 = win(tmax - 1500, tmax)
    print("  E 窗口 1.0-2.5s = %.3f   末窗 %.3f   漂移 %+.2f%%"
          % (e1, e2, (e2 - e1) / abs(e1) * 100 if e1 else 0))
    # 每 1s 窗口的最高点/最低点 —— 直接对应「越滑越低」这个用户可见现象，且与相位无关
    # （周期 ≈0.47s，1s 窗口盖住 ~2 个周期）。最高点 y 逐窗变大 = 荡得越来越低 = 真漏能。
    tmax = rows[-1][0]
    print("  逐窗（1s）最高点 y / 最低点 y:")
    wins = []
    t = 1000
    while t + 1000 <= tmax:
        seg = [r for r in rows if t <= r[0] < t + 1000]
        if seg:
            hi = min(r[2] for r in seg); lo = max(r[2] for r in seg)
            wins.append((t / 1000.0, hi, lo))
            print("      t=%4.0fs  最高点 y=%7.2f  最低点 y=%7.2f  幅=%6.2f" % (t / 1000.0, hi, lo, lo - hi))
        t += 1000
    if len(wins) >= 3:
        d = wins[-1][1] - wins[0][1]
        print("  >>> 最高点 首窗 %.2f -> 末窗 %.2f  变化 %+.2f px  幅 %.2f -> %.2f"
              % (wins[0][1], wins[-1][1], d, wins[0][2] - wins[0][1], wins[-1][2] - wins[-1][1]))
    ymin = min(r[2] for r in rows); ymax = max(r[2] for r in rows)
    print("  y 全域 %.2f .. %.2f   x 范围 %.1f .. %.1f   末 vy=%.1f om=%.3f"
          % (ymin, ymax, min(r[1] for r in rows), max(r[1] for r in rows),
             rows[-1][4], rows[-1][5]))
    return {"E1": e1, "E2": e2, "yamp": ymax - ymin, "wins": wins}


def main():
    with Suite(viewport=(1400, 900)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate("()=>{ensureMatter();return true;}")
        r = {}
        r['rect'] = run_case(pg, 'rect', 380, ms=5000, tag='(对照：平面滑行)', mode='top')
        r['arc'] = run_case(pg, 'arc', 380, tag='(弧内摆动)')
        r['tub'] = run_case(pg, 'tub', 380, tag='(凹槽内摆动)')
        print("\n============ 汇总（最高点变化，正 = 越荡越低 / 漏能）============")
        for k in ('rect', 'arc', 'tub'):
            v = r.get(k)
            if not v or not v.get('wins'):
                print("  %-5s  —" % k); continue
            w = v['wins']
            print("  %-5s  最高点 %7.2f -> %7.2f  (%+.2f px)   幅 %6.2f -> %6.2f"
                  % (k, w[0][1], w[-1][1], w[-1][1] - w[0][1],
                     w[0][2] - w[0][1], w[-1][2] - w[-1][1]))
        print("\npageerrors:", s.pageerrors[:3])
        print("R75_ENERGY3_DONE")


if __name__ == "__main__":
    sys.exit(main())
