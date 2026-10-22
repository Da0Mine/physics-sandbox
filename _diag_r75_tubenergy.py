# -*- coding: utf-8 -*-
"""_diag_r75_tubenergy.py —— 只量不改：需求①「μ=0、e=0 时球在凹槽里越滑越低，弧里没事」。

夹具（R73 纪律：真鼠标造体 + 页面自带 rAF + 量相位无关量）：
  1. 界面拖出 host（tub / arc），冻结成静态；
  2. 球放到碗底正上方落定；
  3. 统一置 μ=0 / e=0 / air=0（走页面的 applyWFrict/applyWBounc/applyWAir）；
  4. 记下静置高度 y_rest，给球一个**水平初速**；
  5. 页面内 rAF 采 11s 的 (y, vy, x)；
  6. Python 找 y 的**局部极小（摆动最高点）**，打印逐次峰高 —— 峰高衰减 = 能量泄漏。
判据与相位无关：峰高序列若单调下降就是漏能；保持不变就是守恒。
"""
import sys
from _harness import Suite

SAMPLE_JS = """(opt)=>{
  var ball=null;
  for(var i=0;i<bodies.length;i++){var B=bodies[i];
    if(B.kind==='W'&&B.tag==='ball'&&!B.dead)ball=B;}
  if(!ball)return 'no-ball';
  window.__S=[];
  var t0=performance.now();
  function tick(){
    window.__S.push([performance.now()-t0,ball.x,ball.y,ball.vx,ball.vy,ball.om]);
    if(performance.now()-t0<opt.ms)requestAnimationFrame(tick);
    else window.__Sok=true;
  }
  requestAnimationFrame(tick);
  return 'started';
}"""


def peaks(rows, min_gap_ms=180):
    out = []
    for i in range(2, len(rows) - 2):
        y = rows[i][2]
        if not (y <= rows[i - 1][2] and y <= rows[i + 1][2]
                and y < rows[i - 2][2] and y < rows[i + 2][2]):
            continue
        if out and rows[i][0] - out[-1][0] < min_gap_ms:
            continue
        out.append((rows[i][0], y))
    return out


def run_case(pg, shape, off, vx):
    print("\n========================= %s =========================" % shape)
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
    else:
        pg.mouse.move(cx, cy); pg.mouse.down()
        pg.mouse.move(cx, cy + 80, steps=6)
        pg.mouse.move(cx, cy + 150, steps=6); pg.wait_for_timeout(70); pg.mouse.up()
    pg.wait_for_timeout(120)
    # 冻结（**立刻**，不给它落地的时间；也不要 setPosition —— 复合体的 hull 会被二次平移）
    pg.evaluate("""()=>{for(var i=0;i<bodies.length;i++){var B=bodies[i];
      if(B.kind==='W'&&!B.dead){B.tag='host';B.fixed=true;B.vx=0;B.vy=0;B.om=0;
        if(B.mb)Matter.Body.setStatic(B.mb,true);return true;}}return false;}""")
    pg.wait_for_timeout(150)
    info = pg.evaluate("""(off)=>{
      var B=null;
      for(var i=0;i<bodies.length;i++){var C=bodies[i];
        if(C.kind==='W'&&C.tag==='host'&&!C.dead){B=C;break;}}
      if(!B)return {err:'no-host'};
      var c=Math.cos(B.th||0),s=Math.sin(B.th||0),best=null;
      for(var k=0;k<B.pts.length;k++){
        var wx=B.x+B.pts[k][0]*c-B.pts[k][1]*s, wy=B.y+B.pts[k][0]*s+B.pts[k][1]*c;
        if(!best||wy>best[1])best=[wx,wy];
      }
      var rad=16, bx=best[0]+off, by=best[1]-rad-42;
      var o=shapeOutline('circle',bx-rad,by-rad,bx+rad,by+rad);
      var ball=mkBoundary(o.pts,{shape:'circle',rad:o.rad,closed:true});
      if(!ball)return {err:'no-ball'};
      ball.tag='ball';
      return {bottom:best,bx:bx,by:by,rad:rad,hostShape:B.wshape,
              hostNHW:B.hw,hostNHH:B.hh,arcN:(B.arcs||[]).length,hasEll:!!B.ell};
    }""", off)
    print("  setup:", info)
    if info.get('err'):
        return None
    pg.wait_for_timeout(1800)
    armed = pg.evaluate("""()=>{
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
      return {hostMu:wEffMu(host),ballMu:wEffMu(ball),
              hostRest:effRest(host),ballRest:effRest(ball),
              hostParts:host.mb?host.mb.parts.length:0,
              hostStatic:host.mb?host.mb.isStatic:null,
              ballY:ball.y,ballX:ball.x,hostY:host.y,hostBottom:host.y+host.hh};
    }""")
    print("  armed:", armed)
    if armed.get('err'):
        return None
    pg.wait_for_timeout(1200)
    y_rest = pg.evaluate("()=>{for(var i=0;i<bodies.length;i++){var B=bodies[i];"
                         "if(B.kind==='W'&&B.tag==='ball')return B.y;}return null;}")
    print("  y_rest = %.2f" % y_rest)

    pg.evaluate("""(v)=>{
      for(var i=0;i<bodies.length;i++){var B=bodies[i];
        if(B.kind==='W'&&B.tag==='ball'&&B.mb){
          Matter.Sleeping.set(B.mb,false);
          Matter.Body.setVelocity(B.mb,{x:v/60,y:0});return true;}}
      return false;}""", vx)
    pg.evaluate("()=>{window.__S=[];window.__Sok=false;}")
    st = pg.evaluate(SAMPLE_JS, {"ms": 11000})
    pg.wait_for_timeout(11600)
    rows = pg.evaluate("()=>window.__S||[]")
    if st != 'started' or len(rows) < 100:
        print("  采样不足", st, len(rows)); return None
    pk = peaks(rows)
    print("  峰值序列（相对静置高度，正值 = 荡上去的高度）:")
    hs = []
    for t, y in pk:
        h = y_rest - y
        hs.append(h)
        print("      t=%5.2fs  峰高=%7.2f px" % (t / 1000.0, h))
    if len(hs) >= 3 and abs(hs[0]) > 1:
        print("  >>> 首峰 %.2f -> 末峰 %.2f   变化 %+.1f%%"
              % (hs[0], hs[-1], (hs[-1] - hs[0]) / hs[0] * 100))
    print("  x 范围: %.1f .. %.1f   末速 %.1f"
          % (min(r[1] for r in rows), max(r[1] for r in rows), rows[-1][4]))
    return hs


def main():
    with Suite(viewport=(1400, 900)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate("()=>{ensureMatter();return true;}")
        run_case(pg, 'arc', 0.0, 380)
        run_case(pg, 'tub', 0.0, 380)
        print("\npageerrors:", s.pageerrors[:3])
        print("R75_TUBENERGY_DONE")


if __name__ == "__main__":
    sys.exit(main())
