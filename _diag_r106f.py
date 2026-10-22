# -*- coding: utf-8 -*-
"""_diag_r106f.py —— 用户清单第 3 项：**中点吸附的「作用半径」到底有多大**。

为什么要量：`midMagnetDelta` 是**渐进拉法**（位移 = 残差 × (1 − d/SPR_MID_ZONE)），而它挂在
**逐子步**循环里（240Hz）⇒ 递推是 `d ← d²/SPR_MID_ZONE`（超线性收敛）⇒ **只要 d < 80，
几帧内必收敛到 0**，效果上等价于「硬阈值 80px」。所以「拖到那个点周围就吸」的「周围」
= 80px，这个数是不是用户要的，必须量出来看。

做法：大宿主（320×80 @(700,480)，下边中点 (700,520)，边半长 160 ⇒ 端点沿边偏到 120px
仍贴着宿主表面，不会被 SPR_PAD=15 那道门挡掉），对每个偏移 d 走一遍：
  真鼠标把杆端点拖到 (700+d, 520) → 停住 2s（磁吸在这段生效）→ 量端点最终到中点的距离。
判读：
  · d 小于作用半径 ⇒ 最终 ≈0（被吸走）
  · d 大于作用半径 ⇒ 最终 ≈d（原地不动）
转折点就是实测作用半径。

用法：D:/python3.12.1/python.exe _diag_r106f.py [基线.html]
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R106f 中点吸附作用半径实测   基线 = %s" % HTML)

MX, MY = 540, 300          # 宿主左边中点（宿主 320×400 @(700,300)）
GAP = 8                    # 端点离表面的法向距离（< SPR_PAD=15，且远离角点）
OFFS = [20, 40, 55, 65, 75, 79, 85]

TOOLS = r"""()=>{
  window.__clear=function(){
    for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
    window.__H=null;window.__E=null;
    return bodies.length;};
  /* ★R106-6 第二版夹具（第一版**被碰撞污染**：杆贴着宿主下边被磁吸拉，与静态宿主碰撞后
   * 被弹开 ⇒ off=30/50/70 三个不同偏移给出**同一个** 50.66px，读数无效）。
   * 改成**无碰撞几何**：宿主做**高**（320×400 @(700,300)，左边 x=540、左边中点 (540,300)），
   * 杆从**左侧**水平靠近 ⇒ 杆身全在宿主左边（x≤540），端点贴到表面上也不与宿主重叠；
   * 且左边足够长（400px）⇒ 偏移到 ±120px 仍在边上、不会被角点抢走（角点会提前把
   * distToHost 顶出 SPR_PAD=15 而假性失去候选）。 */
  window.__mkHost=function(){
    var hw=160,hh=200,cx=700,cy=300;
    var B=mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                     {shape:'poly',closed:true});
    B.fixed=true;
    if(B.mb){Matter.Body.setStatic(B.mb,true);Matter.Sleeping.set(B.mb,false);}
    window.__H=B;
    return {x:B.x,y:B.y,mid:[cx-hw,cy],gap:8};};
  window.__place=function(cx,cy){
    var E=placeDevice('rod',cx,cy);
    if(!E)return {err:'null'};
    window.__E=E;
    var a=rodEndWorld(E,0),b=rodEndWorld(E,1);
    return {e0:[+a.x.toFixed(2),+a.y.toFixed(2)],e1:[+b.x.toFixed(2),+b.y.toFixed(2)],
            cx:+E.x.toFixed(2),cy:+E.y.toFixed(2),len:+(E.len||0).toFixed(2)};};
  window.__near=function(){
    var E=window.__E;if(!E)return {err:'no E'};
    var m=[540,300],cand=[],i;
    for(i=0;i<2;i++){
      if(E.anc&&E.anc[i])continue;
      var e=(i===0)?rodEndWorld(E,0):rodEndWorld(E,1);
      cand.push([+Math.hypot(e.x-m[0],e.y-m[1]).toFixed(2),i,+e.x.toFixed(2),+e.y.toFixed(2)]);
    }
    cand.sort(function(a,b){return a[0]-b[0];});
    return {dmin:cand.length?cand[0][0]:null,k:cand.length?cand[0][1]:null,
            ex:cand.length?cand[0][2]:null,ey:cand.length?cand[0][3]:null,
            anc:[!!(E.anc&&E.anc[0]),!!(E.anc&&E.anc[1])]};};
  window.__grab=function(){return (typeof grab!=='undefined'&&grab&&grab.kind)?
    {k:grab.kind,o:(grab.obj&&grab.obj.kind)||null}:null;};
  window.__red=function(){
    var Wp=cv.width,Hp=cv.height,n=0,x,y;
    cvx.setTransform(1,0,0,1,0,0);
    var img=cvx.getImageData(0,0,Wp,Hp).data;
    for(y=0;y<Hp;y++)for(x=0;x<Wp;x++){
      var i=(y*Wp+x)*4;
      if(Math.abs(img[i]-206)<45&&Math.abs(img[i+1]-74)<45&&Math.abs(img[i+2]-44)<45)n++;}
    return n;};
  return 'r106f_ready';}"""


def case(pg, s, off):
    pg.evaluate("()=>window.__clear()")
    pg.wait_for_timeout(80)
    pg.evaluate("()=>window.__mkHost()")
    g = pg.evaluate("()=>window.__place(420,700)")
    if g.get("err"):
        print("   放置失败:", g)
        return None
    tgtx, tgty = MX - GAP, MY + off     # 从**左侧**靠近：法向留 GAP、沿边偏 off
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
    pg.wait_for_timeout(2000)                 # ★停住 2s：磁吸全在这段里收敛
    near = pg.evaluate("()=>window.__near()")
    redn = pg.evaluate("()=>window.__red()")
    print("   off=%3dpx  抓到=%s  标记px=%d  → 最终端点离中点 = %s px（端点 (%s,%s)）"
          % (off, bool(gr and gr.get("k") == "body"), redn,
             near.get("dmin"), near.get("ex"), near.get("ey")))
    pg.mouse.up()
    pg.wait_for_timeout(300)
    s.chk("R106f-off%d 夹具自证：拖动送达" % off, bool(gr and gr.get("k") == "body"), str(gr))
    return near.get("dmin")


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate(TOOLS)
        pg.evaluate("()=>{ensureMatter();return 1;}")
        print("\n宿主 320×80 @(700,480)，下边中点 (700,520)，边半长 160px")
        print("杆端点拖到 (700+d, 520) 后**停住 2s**，看它最终停在哪\n")
        out = {}
        for off in OFFS:
            out[off] = case(pg, s, off)
        print("\n---- 作用半径曲线 ----")
        for off in OFFS:
            d = out[off]
            tag = "被吸走" if (d is not None and d <= 3.0) else "没吸"
            print("   d=%3dpx  →  最终 %-7s  %s" % (off, d, tag))
        s.chk("Z9 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
    print("\nDIAG_R106F_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
