# -*- coding: utf-8 -*-
"""探针：**存档 → 读档** 会不会改掉物体的**朝向**（用户：「再同步检查其他同类是不是也有这个问题」）。

背景（已定位）：`scnMkW` 曾把「本地 pts 按 `a` 预旋转」再交给 `scnAlignTo` 设角度 ⇒ 姿态被转
**两遍**（`R(2a)`）。用户录屏 `rec_2026-10-15-02-17-34.json` 里逐帧可查：
存前 `pts` 横 + `a=1.5708`（世界竖直）→ 读后 `pts` 竖 + `a=1.5708`（**世界水平，板躺平了**）。
同时查出第二个缺陷：`scnMkField` 没还原场源的 `B.th`（电场方向读档后回到 0）。

本探针把**所有会带朝向的物件**各放一个（全部固定 ⇒ 无动力学污染），存一次档、读回来逐项对账：
  · W 体：poly（用户那种手绘板，转 90°）/ rect 30° / tri −40° / ring 25° / tub 35° /
          trough 15° / arc 55°
  · 杆 T（`makeRod`，转 60°）· 绳 S（`makeRope`）· 弹簧 S（`makeSpring`）
  · 场源 E（`spawnField`，转 45°）
判据 = **世界顶点串**（朝向敏感）逐点差 ≤ `TOL`（记录里 pts 存的是 `toFixed(1)`，0.1px 量化是允许的）。
用法：`python _tmp_probe_scn_rot.py [index.html]`  ⇒ 末行 `ROT_ALL_OK: True/False`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
TOL = 0.6          # px：pts 存档量化到 0.1px，留 6 倍余量；真错朝向时是几十~几百 px

JS_BUILD = r"""
()=>{
  clearAll(); GRAV=2600;
  function fix(B){ if(!B)return B;
    B.fixed=true;
    if(B.mb){Matter.Body.setStatic(B.mb,true);Matter.Sleeping.set(B.mb,false);}
    return B; }
  function mk(shape,cx,cy,w,h,rotDeg,asShape){
    var o=shapeOutline(shape,cx-w/2,cy-h/2,cx+w/2,cy+h/2);
    var B=mkBoundary(o.pts,{shape:asShape||o.shape,rad:o.rad,closed:true,
                            notch:o.notch,ell:o.ell,arcs:o.arcs});
    if(!B)return null;
    var a=(rotDeg||0)*Math.PI/180;
    if(B.mb)Matter.Body.setAngle(B.mb,a);
    B.th=a;
    return fix(B);
  }
  /* ★poly：用户那块的等价物 —— 手绘矩形轮廓走 'poly' 身份（s:'poly'），转过 90° */
  var pb=mkBoundary([[380-130,250-9],[380+130,250-9],[380+130,250+9],[380-130,250+9]],
                    {shape:'poly',closed:true});
  if(pb){Matter.Body.setAngle(pb.mb,Math.PI/2);pb.th=Math.PI/2;fix(pb);}
  window.__L={};
  __L.poly   = pb;
  __L.rect   = mk('rect',640,250,80,50,30);
  __L.tri    = mk('tri', 880,250,120,100,-40);
  __L.ring   = mk('ring',1120,250,160,160,25);
  __L.tub    = mk('tub', 320,470,160,90,35);
  __L.trough = mk('trough',560,470,140,90,15);
  __L.arc    = mk('arc', 800,470,160,160,55);
  __L.rod    = makeRod(1080,470,0,0);
  if(__L.rod){ setRodLen(__L.rod,180,true);
    __L.rod.th=60*Math.PI/180;
    if(typeof rebuildRodMirror==='function')rebuildRodMirror(__L.rod);
    fix(__L.rod); }
  __L.rope   = makeRope(300,660,420,700);
  __L.spring = makeSpring(560,660,680,600);
  __L.field  = (typeof spawnField==='function')?spawnField('E',900,640,0,0):null;
  if(__L.field){__L.field.th=45*Math.PI/180;
    if(__L.field.mb)Matter.Body.setAngle(__L.field.mb,__L.field.th);fix(__L.field);}
  return {n:bodies.length};
}
"""

JS_SIG = r"""
()=>{
  function wp(B){
    var c=Math.cos(B.th||0),s=Math.sin(B.th||0),o=[],i;
    for(i=0;i<B.pts.length;i++){var p=B.pts[i];
      o.push([+(B.x+p[0]*c-p[1]*s).toFixed(3),+(B.y+p[0]*s+p[1]*c).toFixed(3)]);}
    return o;
  }
  function rec(B){
    if(!B)return null;
    var r={kind:B.kind||null,shape:B.wshape||null,
           x:+(B.x||0).toFixed(2),y:+(B.y||0).toFixed(2),th:+(B.th||0).toFixed(4)};
    if(B.pts&&B.pts.length)r.wp=wp(B);
    if(B.len!=null)r.len=+B.len.toFixed(2);
    if(B.ks!=null)r.ks=B.ks;
    if(B.e0)r.e0=[+B.e0.x.toFixed(2),+B.e0.y.toFixed(2)];
    if(B.e1)r.e1=[+B.e1.x.toFixed(2),+B.e1.y.toFixed(2)];
    return r;
  }
  var Q={poly:[380,250],rect:[640,250],tri:[880,250],ring:[1120,250],
         tub:[320,470],trough:[560,470],arc:[800,470],rod:[1080,470],
         rope:[360,680],spring:[620,630],field:[900,640]};
  var PRED={poly:function(B){return B.kind==='W'&&B.wshape==='poly';},
            rect:function(B){return B.kind==='W'&&B.wshape==='rect';},
            tri:function(B){return B.kind==='W'&&B.wshape==='tri';},
            ring:function(B){return B.kind==='W'&&B.wshape==='ring';},
            tub:function(B){return B.kind==='W'&&B.wshape==='tub';},
            trough:function(B){return B.kind==='W'&&B.wshape==='trough';},
            arc:function(B){return B.kind==='W'&&B.wshape==='arc';},
            rod:function(B){return B.kind==='T';},
            rope:function(B){return B.kind==='S'&&B.ks==null;},
            spring:function(B){return B.kind==='S'&&B.ks!=null;},
            field:function(B){return B.kind==='E';}};
  var out={};
  for(var k in Q){
    var best=null,bd=1e9;
    for(var i=0;i<bodies.length;i++){var B=bodies[i];
      if(!B||B.dead)continue;
      if(!PRED[k](B))continue;
      var d=Math.hypot((B.x||0)-Q[k][0],(B.y||0)-Q[k][1]);
      if(d<bd){bd=d;best=B;}}
    out[k]=rec(best);
  }
  return out;
}
"""

JS_SAVELOAD = r"""
()=>{
  var sv=scnSave('__probe_rot');
  if(!sv||!sv.ok)return {err:'save-failed'};
  var r=scnLoadScene(sv.id);
  if(!r||!r.ok)return {err:'load-failed:'+JSON.stringify(r)};
  return {ok:true,n:r.n};
}
"""


def cmp_one(name, a, b):
    """返回 (是否通过, 摘要行)"""
    if a is None or b is None:
        return False, "  %-7s ★认不出对象 A=%s B=%s" % (name, a is not None, b is not None)
    probs = []
    if a.get("th") != b.get("th"):
        probs.append("th %s→%s" % (a.get("th"), b.get("th")))
    if a.get("kind") != b.get("kind") or a.get("shape") != b.get("shape"):
        probs.append("身份 %s/%s→%s/%s" % (a.get("kind"), a.get("shape"), b.get("kind"), b.get("shape")))
    dev = None
    if a.get("wp") and b.get("wp"):
        if len(a["wp"]) != len(b["wp"]):
            probs.append("顶点数 %d→%d" % (len(a["wp"]), len(b["wp"])))
        else:
            dev = max(max(abs(p[0] - q[0]), abs(p[1] - q[1])) for p, q in zip(a["wp"], b["wp"]))
            if dev > TOL:
                probs.append("世界顶点最大差 %.2fpx" % dev)
    elif "wp" in a or "wp" in b:
        probs.append("一边有顶点串一边没有")
    for k in ("e0", "e1"):
        if a.get(k) != b.get(k):
            probs.append("%s %s→%s" % (k, a.get(k), b.get(k)))
    if a.get("len") != b.get("len"):
        probs.append("len %s→%s" % (a.get("len"), b.get("len")))
    if probs:
        return False, "  %-7s ★%s" % (name, "；".join(probs))
    extra = ("世界顶点最大差 %.2fpx（pts 量化 0.1px，允许 ≤%.1f）" % (dev, TOL)) if dev is not None else ""
    return True, "  %-7s OK  th=%-9s %s" % (name, a.get("th"), extra)


with Suite(viewport=(1500, 1000), html=HTML) as s:
    pg = s.page
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(s.url)
    pg.wait_for_function("typeof scnSave === 'function'", timeout=30000)
    pg.wait_for_timeout(600)

    print("建:", pg.evaluate(JS_BUILD))
    pg.wait_for_timeout(400)
    A = pg.evaluate(JS_SIG)
    print("读档:", pg.evaluate(JS_SAVELOAD))
    pg.wait_for_timeout(700)
    B = pg.evaluate(JS_SIG)

    print()
    print("=" * 88)
    print("【存档→读档 朝向对账】容差 %.1fpx" % TOL)
    bad = 0
    for k in ("poly", "rect", "tri", "ring", "tub", "trough", "arc",
              "rod", "rope", "spring", "field"):
        ok, line = cmp_one(k, A.get(k), B.get(k))
        if not ok:
            bad += 1
        print(line)
    print()
    print("pageerrors:", errs[:3])
    print("ROT_ALL_OK:", bad == 0)
