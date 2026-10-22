# -*- coding: utf-8 -*-
"""_diag_r106d.py —— 定性：R106-2 报告里「铰链拖动残留 28.3px」是**产品 bug** 还是**夹具伪影**？

背景（为什么非查不可）：R106-2 用 `_diag_r106a.py` 的 G4 组量到「停顿期被抓的铰链点相对指针
漂移 **28.30px**」，登记为「R106 的下一格」。R106-4 我把 G4 夹具从「用过期的夹具坐标
点击/提升」改成「按下前原子现读中点 + 从当前指针位置相对提升」后，**改前备份也全绿
（0.14~0.23px）**。两者必有一错 ⇒ 必须回答：那 28.30 是谁的账？

做法：**同一份夹具、两种手势**，各量 drift（都取停顿后半窗的 max）：
  · legacy = 用夹具**建时**的中点做点击与提升（= R106-2 那次的量法，坐标在方块下落中过期）
  · atomic = 按下前原子现读中点、从当前指针位置相对提升（= R106-4 的修法）
在「当前 index.html」与「改前备份」上各跑，四格对比：
  · legacy 两边都 ~28            ⇒ 夹具伪影（过期坐标造成的固定几何差），与产品无关
  · legacy 改前 28 / 当前 ~0     ⇒ 产品修复真实
  · 两边都 ~0                    ⇒ R106-2 的 28.30 是**旧夹具的偶发**，需另找复现条件

夹具与 G4 逐字同款：自由方块（悬空，被重力持续拉走）+ 铰链一端锚在它上面。
`legacy` 组自带自证：抓不到就记 invalid（不冒充读数）。

用法：D:/python3.12.1/python.exe _diag_r106d.py [基线.html]
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R106d 「28.3px 滞后」归属定性   基线 = %s" % HTML)

TOOLS = r"""()=>{
  window.__mkbox=function(cx,cy,h,fixed){
    var B=mkBoundary([[cx-h,cy-h],[cx+h,cy-h],[cx+h,cy+h],[cx-h,cy+h]],
                     {shape:'poly',closed:true});
    if(fixed){B.fixed=true;if(B.mb)Matter.Body.setStatic(B.mb,true);}
    return B;};
  window.__clear=function(){
    for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
    window.__S_=null;window.__HB=null;
    return bodies.length;};
  /* G4 同款夹具：方块悬空（被重力拉走）+ 铰链一端锚在方块上 */
  window.__fixt=function(){
    window.__clear();ensureMatter();
    var B=window.__mkbox(700,600,40,false);
    var S=makeHinge(700,560);
    S.e0.x=700;S.e0.y=560;S.e1.x=700;S.e1.y=560;
    if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);
    springTryAnchor(S);
    window.__S_=S;window.__HB=B;
    return {anc:[!!S.anc[0],!!S.anc[1]],By:B.y,
            mid:[+((S.e0.x+S.e1.x)/2).toFixed(1),+((S.e0.y+S.e1.y)/2).toFixed(1)]};};
  window.__liveMid=function(){
    var S=window.__S_;if(!S)return null;
    return [+((S.e0.x+S.e1.x)/2).toFixed(2),+((S.e0.y+S.e1.y)/2).toFixed(2)];};
  window.__ptr=function(){return {x:+pointer.x.toFixed(2),y:+pointer.y.toFixed(2)};};
  window.__grabState=function(){return (typeof grab!=='undefined'&&grab)?
    {kind:grab.kind,obj:(grab.obj&&grab.obj.kind)||null}:null;};
  window.__probe=function(){
    var S=window.__S_;if(!S)return {t:0};
    var g=(typeof grab!=='undefined')?grab:null;
    var wx=null,wy=null;
    if(g&&g.kind==='body'&&g.obj===S){
      var th=S.th||0,c=Math.cos(th),s2=Math.sin(th);
      wx=S.x+((g.glx!=null)?g.glx:0)*c-((g.gly!=null)?g.gly:0)*s2;
      wy=S.y+((g.glx!=null)?g.glx:0)*s2+((g.gly!=null)?g.gly:0)*c;
    }
    return {t:2,drift:(wx===null)?null:+Math.hypot(wx-pointer.x,wy-pointer.y).toFixed(2),
            px:+pointer.x.toFixed(1),py:+pointer.y.toFixed(1),
            gx:wx===null?null:+wx.toFixed(1),gy:wy===null?null:+wy.toFixed(1),
            Sx:+S.x.toFixed(2),Sy:+S.y.toFixed(2),gk:g?g.kind:null};};
  window.__arm=function(){window.__S2=[];window.__on=true;
    if(!window.__ptB){document.addEventListener('pointermove',function(e){
      window.__PT=[e.clientX,e.clientY];},true);window.__ptB=1;}
    return 1;};
  window.__unarm=function(){window.__on=false;return (window.__S2||[]).length;};
  window.__rows=function(){return window.__S2||[];};
  window.__watch=function(){window.__S2=[];window.__on=true;
    function tick(){if(!window.__on)return;var r=null;
      try{r=window.__probe();}catch(e){r={err:String(e)};}
      window.__S2.push(r);requestAnimationFrame(tick);}
    requestAnimationFrame(tick);return 1;};
  return 'r106d_ready';}"""


def rows(pg):
    return pg.evaluate("()=>window.__rows()")


def half_max(rs, key):
    v = [r.get(key) for r in rs if isinstance(r, dict) and r.get(key) is not None]
    if not v:
        return None
    h = v[len(v) // 2:]
    return max(h) if h else None


def run(pg, mode):
    """mode: 'legacy' | 'atomic'"""
    g = pg.evaluate("()=>window.__fixt()")
    mid_old = g["mid"]                       # ★夹具建时的中点（legacy 用它，且它会过期）
    pg.evaluate("()=>window.__arm()")
    pg.evaluate("()=>window.__watch()")
    if mode == "atomic":
        mid = pg.evaluate("()=>window.__liveMid()")
        pg.mouse.move(mid[0], mid[1])
        pg.mouse.down()
        pg.wait_for_timeout(60)
        gs = pg.evaluate("()=>window.__grabState()")
        base = pg.evaluate("()=>window.__ptr()")
        for i in range(1, 8):
            pg.mouse.move(base["x"], base["y"] - 140 * i / 7)
            pg.wait_for_timeout(25)
    else:
        pg.mouse.move(mid_old[0], mid_old[1])
        pg.wait_for_timeout(80)              # ★与 R106-2 那次完全一致的节奏
        pg.mouse.down()
        pg.wait_for_timeout(60)
        gs = pg.evaluate("()=>window.__grabState()")
        for i in range(1, 8):
            pg.mouse.move(mid_old[0], mid_old[1] - 140 * i / 7)
            pg.wait_for_timeout(25)
    pg.wait_for_timeout(120)
    pg.wait_for_timeout(2000)                # ★停住不动 2s（R106-2 的停顿窗）
    rs = rows(pg)
    pg.evaluate("()=>window.__unarm()")
    pg.mouse.up()
    return dict(mode=mode, anc=g["anc"], By0=g["By"], mid_old=mid_old,
                grabbed=bool(gs and gs.get("kind") == "body" and gs.get("obj") == "S"),
                gs=gs, drift_half=half_max(rs, "drift"),
                ptr_last=rs[-1] if rs else None)


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate(TOOLS)
        pg.evaluate("()=>{ensureMatter();return 1;}")
        out = {}
        for mode in ("legacy", "atomic"):
            print("\n" + "=" * 70)
            print("手势 = %s" % mode)
            print("=" * 70)
            r = run(pg, mode)
            out[mode] = r
            print("  夹具 anc=%s  By0=%.1f  夹具建时中点=%s" % (r["anc"], r["By0"], r["mid_old"]))
            print("  抓到了吗 = %s  grab=%s" % (r["grabbed"], r["gs"]))
            print("  ★停顿后半窗 drift max = %s" % r["drift_half"])
            print("  末帧: %s" % r["ptr_last"])
            pg.wait_for_timeout(300)
        print("\n---- 四格汇总（本次基线）----")
        for k, v in out.items():
            print("   %-8s grabbed=%-5s  drift_half_max=%s" % (k, v["grabbed"], v["drift_half"]))
        s.chk("Z9 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
    print("\nDIAG_R106D_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
