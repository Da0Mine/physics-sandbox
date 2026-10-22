"""
_diag_r88o_meta.py —— 只打印数据，不下结论。回答组 H 的两个 FAIL 到底是「产品的病」还是「仪器的病」。

背景（组 H 原样输出）：
    ring    → wshape=ring    ptsN=50 arcsN=0 ellN=0 rad=150   FAIL H-ring
    arc     → wshape=arc     ptsN=22 arcsN=0 ellN=0 rad=0     FAIL H-arc
    tub/trough → arcsN=1 （通过）
而 C 组（直接调 mkBoundary(...,{arcs:r.arcs})）ring/arc 也「通过」—— 两组矛盾。

要分清的三件事，逐件量：
 ① 元数据到底存不存在：`typeof B.ell` / `Object.keys(B.ell)` / `B.arcs` 长度 / `B.rad`。
    —— 组 H 的 UI_BODY 写的是 `B.ell.length`，而 mkBoundary 第 8300 行给的是
       `B.ell={lcx,lcy,rx,ry,a0,a1}` —— **一个对象**，`.length` 恒 undefined ⇒ ellN 恒 0。
       先量 `typeof` 把它钉死。
 ② 产品路径产出的体，**实际走哪条渲染通道**：拦截 canvas 路径命令，用「清空所有体的一帧」
    作基线、差值法除掉地面/UI 的常量贡献 ⇒ 得到该体这一帧真正发出的 lineTo / arc / ellipse 次数。
    —— 元数据存在 ≠ 渲染走了真弧；只有这条才是「画出来的线」的硬证据。
    （若 ring 一帧 arc=1 / lineTo=0，则 R88② 的真弧渲染确实生效，组 H 的 ring 断言本就该看这个，
      而不是看 B.arcs —— 环的渲染元数据是 rad + ringIsTrueCircle，**不是** arcs。）
 ③ 对照：把同一形状喂给 `shapeOutline` 直接看它返回什么（r.arcs / r.ell / r.rad），
    确认「提交处这一行有没有漏传」这个 R68 原始病是否还在。（第 8820 行原文已含 arcs:r.arcs。）

用法： D:/python3.12.1/python.exe _diag_r88o_meta.py [index.html]
"""
import sys

from _harness import Suite

HOOK = r"""()=>{
  if(window.__pathHooked)return true;
  var P=CanvasRenderingContext2D.prototype;
  window.__log=[];
  function wrap(name){
    var orig=P[name];
    P[name]=function(){
      var a=arguments;
      window.__log.push({m:name,a:[].slice.call(a)});
      return orig.apply(this,a);
    };
  }
  ['beginPath','moveTo','lineTo','arc','ellipse','closePath','rect',
   'bezierCurveTo','quadraticCurveTo'].forEach(wrap);
  window.__pathHooked=true;
  return true;
}"""

# 元数据探针：**不做任何判断**，把字段类型/键名原样倒出来
META = r"""()=>{
  var B=null,i;
  for(i=bodies.length-1;i>=0;i--){if(bodies[i].kind==='W'){B=bodies[i];break;}}
  if(!B)return {err:'no-W',n:bodies.length};
  var e=B.ell;
  return {wshape:B.wshape,ptsN:B.pts?B.pts.length:0,
          arcsN:(B.arcs&&B.arcs.length)?B.arcs.length:0,
          rad:B.rad||0,
          ellType:(typeof e),
          ellKeys:(e&&typeof e==='object')?Object.keys(e).join(','):'',
          ellLen:(e&&e.length!=null)?e.length:null,
          ellRX:(e&&e.rx!=null)?e.rx:null,
          guard:(typeof ringIsTrueCircle==='function')?ringIsTrueCircle(B):null};
}"""

# 一帧的路径命令普查（不判读，只计数）
CENSUS = r"""()=>{
  window.__log=[];
  return new Promise(function(res){
    requestAnimationFrame(function(){requestAnimationFrame(function(){
      var c={},L=window.__log;
      for(var i=0;i<L.length;i++){c[L[i].m]=(c[L[i].m]||0)+1;}
      res({n:L.length,c:c});
    });});
  });
}"""

# 直接问 shapeOutline 要什么（产品提交处的**输入**，与提交处那一行是否漏传无关）
OUTLINE = r"""()=>({
  ring:   (function(){var r=shapeOutline('ring',400,200,700,500);
    return {shape:r.shape,rad:r.rad,arcs:r.arcs?r.arcs.length:'undefined',
            ell:r.ell?'obj':'undefined',ptsN:r.pts.length,cx:r.cx};})(),
  tub:    (function(){var r=shapeOutline('tub',400,200,700,500);
    return {shape:r.shape,rad:r.rad||0,arcs:r.arcs?r.arcs.length:'undefined',
            ell:r.ell?'obj':'undefined',ptsN:r.pts.length};})(),
  trough: (function(){var r=shapeOutline('trough',400,200,700,500);
    return {shape:r.shape,rad:r.rad||0,arcs:r.arcs?r.arcs.length:'undefined',
            ell:r.ell?'obj':'undefined',ptsN:r.pts.length};})(),
  arc:    (function(){var r=shapeOutline('arc',400,200,700,500);
    return {shape:r.shape,rad:r.rad||0,arcs:r.arcs?r.arcs.length:'undefined',
            ell:r.ell?('obj rx='+r.ell.rx+' a0='+r.ell.a0.toFixed(3)):'undefined',
            ptsN:r.pts.length};})(),
  circle: (function(){var r=shapeOutline('circle',400,200,700,500);
    return {shape:r.shape,rad:r.rad,arcs:r.arcs?r.arcs.length:'undefined',
            ell:r.ell?'obj':'undefined',ptsN:r.pts.length};})(),
})"""

CLEAR = r"""()=>{for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];
  removeMatterBody(b);bodies.splice(i,1);}TOOL.mode='shape';TOOL.shape=%r;return TOOL.shape;}"""


def count_only(c):
    keep = ('lineTo', 'arc', 'ellipse', 'moveTo', 'closePath')
    return {k: v for k, v in c.items() if k in keep}


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 108)
        print("_diag_r88o_meta  基线 = %s" % html)
        print("=" * 108)

        # ── ① 产品提交处的**输入**：shapeOutline 到底给了什么元数据 ──────────────────
        pg.goto(s.url); pg.wait_for_timeout(600)
        o = pg.evaluate(OUTLINE)
        print("\n【①】shapeOutline 的返回值（提交处的输入；字段名/类型原样）")
        for k, v in o.items():
            print("  %-7s %s" % (k, v))

        # ── ② 产品真路径拖出的体：元数据字段类型 ────────────────────────────────────
        print("\n【②】产品真路径（TOOL.mode='shape' + 真鼠标拖拽）产出的体 · 元数据字段")
        pg.goto(s.url); pg.wait_for_timeout(600)
        pg.evaluate(HOOK)
        for sh in ("ring", "tub", "trough", "arc", "circle"):
            pg.evaluate(CLEAR % sh)
            pg.wait_for_timeout(120)
            pg.mouse.move(400, 190); pg.mouse.down()
            for k in range(1, 11):
                pg.mouse.move(400 + 30 * k, 190 + 30 * k)
            pg.mouse.up()
            pg.wait_for_timeout(500)
            m = pg.evaluate(META)
            print("  %-7s wshape=%-7s ptsN=%-4s rad=%-4s arcsN=%s | typeof ell=%-9s keys=%-28s rx=%s guard=%s"
                  % (sh, m.get("wshape"), m.get("ptsN"), m.get("rad"), m.get("arcsN"),
                     m.get("ellType"), m.get("ellKeys"), m.get("ellRX"), m.get("guard")))

            # ── ③ 这个体这一帧**真正**发的路径命令（差值法除掉地面/UI 常量贡献）────────
            #   基线帧：清空全部体（只剩地面/UI 的绘制）
            save = pg.evaluate("()=>{window.__saved=[];for(var i=bodies.length-1;i>=0;i--)"
                               "{window.__saved.push(bodies[i]);bodies.splice(i,1);}"
                               "return window.__saved.length;}")
            base = pg.evaluate(CENSUS)
            # 放回去，再普查一帧
            pg.evaluate("()=>{for(var i=0;i<window.__saved.length;i++)bodies.push(window.__saved[i]);"
                        "return bodies.length;}")
            with_b = pg.evaluate(CENSUS)
            bc, wc = base["c"], with_b["c"]
            d = {k: wc.get(k, 0) - bc.get(k, 0) for k in set(list(bc) + list(wc))}
            print("          %d 个体放回后：base=%s" % (save, count_only(bc)))
            print("                        with=%s  ⇒ 体贡献 Δ=%s" % (count_only(wc), count_only(d)))
            sys.stdout.flush()

        print("\n【④】页面异常：%s" % (str(s.pageerrors[:3]) if s.pageerrors else "无"))


if __name__ == "__main__":
    main()
