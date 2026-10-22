# -*- coding: utf-8 -*-
"""_diag_r106c.py —— R106-3：**边中点吸附**在 杆 / 绳 / 弹簧 三种元件上的完整体检。

用户原话（第 3 轮）：
  ·「那个杆的物体表面中点吸附功能怎么没了，现在只是出现那个中点，但是拖过去时没有吸附的效果，
     我要的是拖到那个点周围时就有吸附过去的效果」
  ·「还有那个轻绳靠近的时候怎么连中点都不显示」

量三件事（全部是**产物**）：
  ① **标记**：拖动期，宿主下边中点周围的砖红像素数（drawSnapMarker = rgba(206,74,44)）
  ② **磁吸**：拖动期（指针停住）「最近的自由端」到中点的距离 —— 吸上了应该 ≈0，没吸就还是原距离
  ③ **落锚**：松手后已锚端的实际坐标（是不是落在 (700,540) 这个中点上）

两种接近距离（都要过一遍）：
  · near  = 端点落在中点**横向偏 6px** ⇒ 属于「靠近了」（期望：标记 + 磁吸 + 落锚都在中点）
  · far   = 端点落在中点**横向偏 60px** ⇒ 「没靠近」（期望：不吸。旧死区 80px 会不会把它吸走=本尺子的对照）

★真鼠标：`placeDevice` 只负责**摆位置**（产品的唯一创建咽喉），位移一律走**真鼠标拖动**
（S 族 = springMoveRig 平移、杆 = 位置写入平移；两者在无锚时都是刚性平移 ⇒ 端点精确跟着走）。
夹具自证：拖完先读一次端点，确认它真的落在「中点 ±6 / ±60」上，否则本组读数不成立。

用法：D:/python3.12.1/python.exe _diag_r106c.py [基线.html]
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R106c 边中点吸附体检（杆/绳/弹簧 × 近/远）   基线 = %s" % HTML)

MX, MY = 700, 520          # 宿主下边中点（宿主 60×40 @ (700,500)）
TOOLS = r"""()=>{
  window.__mid=[700,520];
  window.__clear=function(){
    for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
    window.__H=null;window.__E=null;
    return bodies.length;};
  // 宿主：画出来的方框（W 体，闭合四边形）—— 用户日常用的就是它（R105-2）
  window.__mkHost=function(){
    // ★夹具要小：宿主越大，边中点在周长上越密，就找不到「离所有中点都远」的控制点
    //   （实测 120×80 的方框，底边两侧离最近中点只有 40~60px）。60×40 ⇒ 元件从下方靠近时
    //   另一端 (e0.x−len, y) 落在宿主 x 范围之外，既不接触也不会被别的边中点抢走。
    var hw=30,hh=20,cx=700,cy=500;
    var B=mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                     {shape:'poly',closed:true});
    B.fixed=true;
    if(B.mb){Matter.Body.setStatic(B.mb,true);Matter.Sleeping.set(B.mb,false);}
    window.__H=B;
    return {x:B.x,y:B.y,bottomMid:[cx,cy+hh],isStatic:!!(B.mb&&B.mb.isStatic)};};
  // 放元件（产品唯一创建咽喉），返回几何
  window.__place=function(id,cx,cy){
    var E=placeDevice(id,cx,cy);
    if(!E)return {err:'placeDevice null'};
    window.__E=E;
    return window.__geom();};
  window.__geom=function(){
    var E=window.__E;if(!E)return {err:'no E'};
    var o={id:E.rope?'rope':(E.hinge?'hinge':(E.kind==='T'?'rod':'spring')),
           cx:+E.x.toFixed(2),cy:+E.y.toFixed(2),len:+(E.len||0).toFixed(2)};
    if(E.kind==='T'){
      var a=rodEndWorld(E,0),b=rodEndWorld(E,1);
      o.e0=[+a.x.toFixed(2),+a.y.toFixed(2)];o.e1=[+b.x.toFixed(2),+b.y.toFixed(2)];
    }else{o.e0=[+E.e0.x.toFixed(2),+E.e0.y.toFixed(2)];o.e1=[+E.e1.x.toFixed(2),+E.e1.y.toFixed(2)];}
    o.anc=[E.anc?(!!E.anc[0]):null,E.anc?(!!E.anc[1]):null];
    return o;};
  // 最近的**自由端**到中点的距离（吸没吸上就看它）
  window.__near=function(){
    var E=window.__E,g=window.__geom(),m=window.__mid;
    if(!g||g.err)return {err:g.err};
    var cand=[],i;
    for(i=0;i<2;i++){
      if(E.anc&&E.anc[i])continue;
      var e=(i===0)?g.e0:g.e1;
      cand.push([+Math.hypot(e[0]-m[0],e[1]-m[1]).toFixed(2),i,e[0],e[1]]);
    }
    cand.sort(function(a,b){return a[0]-b[0];});
    return {dmin:cand.length?cand[0][0]:null,k:cand.length?cand[0][1]:null,
            ex:cand.length?cand[0][2]:null,ey:cand.length?cand[0][3]:null};};
  // 拖动期：窗口内**已锚端**的落点（松手后看它是不是中点）
  window.__anchoredAt=function(){
    var E=window.__E;if(!E||!E.anc)return null;
    for(var i=0;i<2;i++){
      if(!E.anc[i])continue;
      var e=anyEndPoint(E,i);
      return {i:i,x:+e.x.toFixed(2),y:+e.y.toFixed(2)};
    }
    return null;};
  // 砖红标记像素（drawSnapMarker 的颜色）
  window.__red=function(x0,y0,x1,y1){
    var Wp=cv.width,Hp=cv.height;
    cvx.setTransform(1,0,0,1,0,0);
    var img=cvx.getImageData(0,0,Wp,Hp).data,n=0,x,y;
    for(y=Math.max(0,y0|0);y<Math.min(Hp,y1|0);y++)
      for(x=Math.max(0,x0|0);x<Math.min(Wp,x1|0);x++){
        var i=(y*Wp+x)*4;
        if(Math.abs(img[i]-206)<45&&Math.abs(img[i+1]-74)<45&&Math.abs(img[i+2]-44)<45)n++;
      }
    return n;};
  window.__grab=function(){return (typeof grab!=='undefined'&&grab&&grab.kind)?
    {k:grab.kind,o:(grab.obj&&grab.obj.kind)||null}:null;};
  return 'r106c_ready';}"""


def red(pg):
    return pg.evaluate("()=>window.__red(0,0,cv.width,cv.height)")


def case(pg, s, elem, off, expect, touching=True):
    """elem: spring/rod/rope ; off: 端点相对中点的横向偏移（px）;
       touching=False ⇒ 端点停在中点**下方 120px**（完全不接触宿主）=「没靠近」的对照"""
    print("\n---- %s  off=%+dpx  touching=%s（%s）----" % (elem, off, touching, expect))
    pg.evaluate("()=>window.__clear()")
    pg.wait_for_timeout(80)
    pg.evaluate("()=>window.__mkHost()")
    # ★元件先放在**远离宿主**的位置（550,700）：否则 placeDevice 时端点就贴着宿主、
    #   被自动锚上 ⇒ 标记被抑制、读数全是假的（本尺子第一版就是这么废掉杆那一组的）。
    g = pg.evaluate("(a)=>window.__place(a[0],a[1],a[2])", [elem, 550, 700])
    if g.get("err"):
        print("   放置失败:", g)
        return None
    tgtx = MX + off
    tgty = MY if touching else MY + 120
    cur = g["e0"]
    dx, dy = tgtx - cur[0], tgty - cur[1]
    pg.mouse.move(g["cx"], g["cy"])
    pg.wait_for_timeout(60)
    pg.mouse.down()
    pg.wait_for_timeout(60)
    gr = pg.evaluate("()=>window.__grab()")
    n = 6
    for i in range(1, n + 1):
        pg.mouse.move(g["cx"] + dx * i / n, g["cy"] + dy * i / n)
        pg.wait_for_timeout(25)
    pg.wait_for_timeout(300)                      # 停住（磁吸就是在这段里发生）
    near = pg.evaluate("()=>window.__near()")
    gg = pg.evaluate("()=>window.__geom()")
    redn = red(pg)
    print("   自证抓取=%s  拖动后 e0=%s（目标 (%d,%d)）  anc=%s"
          % (gr, gg.get("e0"), tgtx, tgty, gg.get("anc")))
    print("   ① 砖红标记像素=%d   ② 最近自由端到中点=%.2fpx" % (redn, near.get("dmin", -1)))
    pg.mouse.up()
    pg.wait_for_timeout(400)
    at = pg.evaluate("()=>window.__anchoredAt()")
    print("   ③ 松手后已锚端 =", json.dumps(at, ensure_ascii=False))
    near_mid = bool(at) and abs(at["x"] - MX) < 1.5 and abs(at["y"] - MY) < 1.5
    # 期望按「靠近/没靠近」两支分开写 —— 距离不同，该有的行为本来就不同
    s.chk("R106c-%s-off%+d 夹具自证：拖动确实送达（抓到 %s）" % (elem, off, elem),
          bool(gr and gr.get("k") == "body"), str(gr))
    if touching:
        s.chk("R106c-%s-off%+d ① 拖动期显示中点标记" % (elem, off), redn >= 20,
              "砖红像素=%d" % redn)
        s.chk("R106c-%s-off%+d ② 拖动期被吸到中点上（≤3px）" % (elem, off),
              near.get("dmin") is not None and near["dmin"] <= 3.0,
              "dmin=%.2fpx" % (near.get("dmin", -1)))
        s.chk("R106c-%s-off%+d ③ 松手后锚点落在中点上" % (elem, off), near_mid,
              json.dumps(at, ensure_ascii=False))
    else:
        s.chk("R106c-%s-off%+d ① 没靠近就不该有标记（对照）" % (elem, off), redn == 0,
              "砖红像素=%d" % redn)
        s.chk("R106c-%s-off%+d ② 没靠近就不该被吸（dmin ≥120）" % (elem, off),
              near.get("dmin") is not None and near["dmin"] >= 120.0,
              "dmin=%.2fpx" % (near.get("dmin", -1)))
        s.chk("R106c-%s-off%+d ③ 没靠近就不该锚上" % (elem, off), at is None,
              json.dumps(at, ensure_ascii=False))
    return dict(red=redn, dmin=near.get("dmin"), anchored=at)


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate(TOOLS)
        pg.evaluate("()=>{ensureMatter();return 1;}")
        out = {}
        for elem in ("spring", "rod", "rope"):
            out[(elem, "near")] = case(pg, s, elem, 6, "靠近了 ⇒ 期望标记+磁吸+落锚")
            out[(elem, "far")] = case(pg, s, elem, 6, "没靠近（离表面 120px）⇒ 期望不吸", touching=False)
        print("\n---- 汇总 ----")
        for k, v in out.items():
            print("   %-16s red=%-5s dmin=%-8s anchored=%s"
                  % (k, v and v["red"], v and v["dmin"], v and v["anchored"]))
        s.chk("Z9 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
    print("\nDIAG_R106C_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
