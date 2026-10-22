# -*- coding: utf-8 -*-
"""_diag_r113_life.py —— R113 杆真约束（_rcon）的生命周期。
⚠⚠ 2026-09-22 12:20 用户决定**保持回退后的状态** ⇒ R113 的杆真约束已从产品撤掉
   （实现存 backups/index_20260922_R113b_post.html）。本探针**已移出 _reg_all.sh 的
   QUICK/CORE 名单**：守卫对象不存在（基线无 rodConstraintSync/_rcon），跑它只会得到
   「世界没有约束」这种无意义红。文件保留备查 —— 若重新引入该契约，放回名单即可。

用户要求「轻质杆直接相连」→ 双端锚定的杆挂真 Matter.Constraint（length=_rodL）。
本探针守三件事（R109/R110 对铰链同类洞的杆版）：
  L1 双端锚定 ⇒ 世界里出现 1 条约束（且是杆的 _rcon）；
  L2 双击解除一端（双端→单端）⇒ 约束被摘掉（世界回 0，无残留钉住）；
  L3 删除一个宿主 ⇒ 约束被摘掉（世界回 0）。
另量 L0：杆长恒 _rodL（反棘轮）、拖动后杆位姿与锚点贴合。
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R113 杆真约束生命周期   基线 = %s" % HTML)

TOOLS = r"""()=>{
  window.__errs=[];
  window.addEventListener('error',function(e){window.__errs.push(((e.error&&e.error.stack)||e.message||'?')+'');});
  window.__mkBox=function(x0,y0,x1,y1,fixed){
    var K=mkBoundary([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],{shape:'poly',closed:true});
    if(!K)return null;
    if(fixed){K.fixed=true;if(K.mb)Matter.Body.setStatic(K.mb,true);}
    return K;};
  window.__clear=function(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
    window.__A=null;window.__B=null;window.__R=null;
    return bodies.length;};
  window.__nCons=function(){
    if(!MW||!MW.engine)return -1;
    try{return Matter.Composite.allConstraints(MW.engine.world).length;}catch(e){return -2;}};
  window.__rig=function(){
    window.__clear();ensureMatter();GRAV=2600;
    var A=window.__mkBox(560,500,640,580,false);
    var B=window.__mkBox(760,500,840,580,false);
    var R=makeRod(700,540,0,0);setRodLen(R,120,true);
    rodTryAnchor(R);
    window.__A=A;window.__B=B;window.__R=R;
    return {anc:[!!R.anc[0],!!R.anc[1]],len:+R.len.toFixed(2),con:window.__nCons()};};
  window.__state=function(){
    var R=window.__R;
    return {anc:[!!(R.anc&&R.anc[0]),!!(R.anc&&R.anc[1])],len:+R.len.toFixed(2),
            con:window.__nCons(),rcon:!!R._rcon,
            d:(function(){var d=0;
              for(var i=0;i<2;i++){if(!R.anc[i])continue;
                var q=rodEndWorld(R,i),w=springAnchoredWorld(R,i);
                if(w&&q){var dd=Math.hypot(q.x-w.x,q.y-w.y);if(dd>d)d=dd;}}
              return +d.toFixed(2);})()};};
  window.__disconnect0=function(){springDisconnectAtPoint(pointer.x,pointer.y);return window.__state();};
  return 'r113life_ready';}"""


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    R = {}
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate(TOOLS)
        pg.evaluate("()=>{ensureMatter();return 1;}")
        pg.wait_for_timeout(400)

        # ---------- L0/L1 双端锚定 ⇒ 真约束挂上 ----------
        f = pg.evaluate("()=>window.__rig()")
        print("夹具:", json.dumps(f, ensure_ascii=False))
        s.chk("L0 夹具自证：两端都锚上、len=120", f["anc"] == [True, True] and abs(f["len"] - 120) < 0.01, str(f))
        pg.wait_for_timeout(600)
        st = pg.evaluate("()=>window.__state()")
        print("锚定后状态:", json.dumps(st, ensure_ascii=False))
        s.chk("L1 ★双端锚定 ⇒ 世界有 1 条约束且是杆的 _rcon",
              st["con"] == 1 and st["rcon"], "con=%s rcon=%s" % (st["con"], st["rcon"]))

        # ---------- L2 双击解除一端 ⇒ 约束摘掉 ----------
        e0 = pg.evaluate("()=>{var R=window.__R;var q=rodEndWorld(R,0);pointer.x=q.x;pointer.y=q.y;return {x:q.x,y:q.y};}")
        pg.mouse.click(e0["x"], e0["y"])
        pg.wait_for_timeout(300)
        pg.mouse.click(e0["x"], e0["y"])   # 双击 = 两次点击（位移 <14、间隔 <500ms）
        pg.wait_for_timeout(400)
        st2 = pg.evaluate("()=>window.__state()")
        print("双击解除后:", json.dumps(st2, ensure_ascii=False))
        R["L2"] = st2
        s.chk("L2 ★双击解除一端 ⇒ 约束摘掉（世界 0 约束、无残留）",
              st2["con"] == 0 and not st2["rcon"], "con=%s rcon=%s" % (st2["con"], st2["rcon"]))

        # ---------- L3 删除宿主 ⇒ 约束摘掉 ----------
        pg.evaluate("()=>window.__rig()")
        pg.wait_for_timeout(400)
        st3a = pg.evaluate("()=>window.__state()")
        s.chk("L3-0 重新锚定后约束恢复 1", st3a["con"] == 1 and st3a["rcon"], str(st3a))
        pg.evaluate("()=>{killBody(window.__A);return 1;}")
        pg.wait_for_timeout(400)
        st3 = pg.evaluate("()=>window.__state()")
        print("删宿主后:", json.dumps(st3, ensure_ascii=False))
        s.chk("L3 ★删宿主 ⇒ 约束摘掉（世界 0 约束）",
              st3["con"] == 0 and not st3["rcon"], "con=%s rcon=%s" % (st3["con"], st3["rcon"]))

        errs = pg.evaluate("()=>window.__errs")
        s.chk("Z9 全程无 JS 异常", not s.pageerrors and not errs,
              str(s.pageerrors[:2]) + " / " + str(sorted(set(errs))[:1]))
    with open("_diag_r113_life.json", "w", encoding="utf-8") as fh:
        json.dump(R, fh, ensure_ascii=False, indent=1)
    s.skip_report()
    print("\nDIAG_R113_LIFE_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
