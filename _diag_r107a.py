# -*- coding: utf-8 -*-
"""_diag_r107a.py —— R107 用户清单第 1/2 项：**轻质杆脱钩 / 被拉长 / 抖动**。

用户原话：
  ① 「这样提起会导致轻质杆脱钩，而且还会卡bug，轻质杆伸长且异常抖动」
  ② 「我连接两个物体后，拖动其中一个物体，拉快一点就会导致杆变长，让另外一个物体垂到地上」

## 机制假设（读码定位，本探针负责量它）
`rodSyncAnchors` 双端分支（n===2）的收尾是 `rodPlaceEnds(B, W0, W1)` ——
而 `rodPlaceEnds → setRodEnds` 第 815 行写着 **`B.len=d`**。
⇒ 杆长被**就地改写成「当前两锚点的距离」**。

平时的宿主纠正是「把两锚点距离拉回 Lr」，收敛后 ad≈Lr、len 不变。
但纠正量**被 `ROD_PULL_MAX=12` 封顶**（每个宿主每子步最多 12px）：
一次大跳（pointermove 事件间隔里的位移，实测快拖可达 50px/事件）⇒ ad 一步冲到 Lr+50，
纠正只还掉 ≤24 ⇒ 收尾把 **len 写成 Lr+26** ⇒ 下一子步 err=|ad−len|=0 ⇒ **纠正再也不跑**。
**棘轮成立：杆只长不缩。** 拖快一点 ⇒ 杆永久变长 ⇒ 另一物体垂到地上。

## 组别（真手势；量的是产物不是调用）
  P1 双端锚定 120px 杆 + 两个自由方块，GRAV=0，**真鼠标快拖** A → 量 len 写入序列 / 末长 / 残差
  P2 同上但**慢拖**（对照：应该不长）
  P3 同上 + GRAV 开，快拖 → 量 B 的下落（用户说的「垂到地上」）
  P4 一端锚固定板、一端锚自由方块，**真鼠标抓杆身提升** → 残差 / 末长（用户说的「脱钩」）
  P5 一端锚固定板、一端锚自由方块，**真鼠标抓自由方块提升** → 同上

用法：D:/python3.12.1/python.exe _diag_r107a.py [基线.html]
末行：DIAG_R107A_ALL_OK: True
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R107a 轻质杆脱钩/拉长/抖动体检   基线 = %s" % HTML)

TOOLS = r"""()=>{
  window.__errs=[];
  window.addEventListener('error',function(e){
    window.__errs.push(((e.error&&e.error.stack)||e.message||'?')+'');});
  window.__box=function(x0,y0,x1,y1,fixed){
    var K=mkBoundary([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],{shape:'poly',closed:true});
    if(!K)return null;
    if(fixed){K.fixed=true;if(K.mb)Matter.Body.setStatic(K.mb,true);}
    return K;};
  /* ★R106 教训：清场必须同时清掉窗口引用，否则死对象被当活体读 */
  window.__clear=function(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
      if(!B.dead)try{killBody(B);}catch(e){}}
    window.__A=null;window.__B=null;window.__R=null;
    return bodies.length;};
  /* ★仪器：把「len 被写入」与「锚点残差」记在**求解器内部**，不靠 rAF 采样
     （避开 §0.2「取峰值=取旋转相位」那类采样伪影）。 */
  window.__hook=function(){
    if(window.__hooked)return 'already';
    window.__hooked=true;window.__log=[];
    var _s=setRodEnds;
    setRodEnds=function(B,x0,y0,x1,y1,force){
      var b=(B&&B.kind==='T')?B.len:null;
      var r=_s.apply(null,arguments);
      if(B&&B.kind==='T'&&window.__R&&B===window.__R&&b!=null&&Math.abs(B.len-b)>0.005){
        if(window.__log.length<6000)window.__log.push({e:'len',v:+B.len.toFixed(2)});}
      return r;};
    var _a=rodSyncAnchors;
    rodSyncAnchors=function(B,dt){
      var r=_a.apply(null,arguments);
      if(B&&B.kind==='T'&&window.__R&&B===window.__R){
        if(!B.anc[0]||!B.anc[1])window.__ancLost++;
        var mx=0;
        for(var i=0;i<2;i++){
          if(!B.anc[i])continue;
          var q=rodEndWorld(B,i),w=springAnchoredWorld(B,i);
          if(w&&q){var dd=Math.hypot(q.x-w.x,q.y-w.y);if(dd>mx)mx=dd;}}
        if(window.__log.length<6000)window.__log.push({e:'d',v:+mx.toFixed(2)});}
      return r;};
    return 'hooked';};
  window.__reset=function(){window.__log=[];window.__ancLost=0;};
  /* 杆 len=120，两端正好落在 A 的右边中点 (640,400) 与 B 的左边中点 (760,400) */
  window.__rig=function(grav,fixedA){
    window.__clear();ensureMatter();GRAV=grav;
    var A=window.__box(560,360,640,440,!!fixedA);
    var B=window.__box(760,360,840,440,false);
    var R=makeRod(700,400,0,0);
    setRodLen(R,120,true);
    rodTryAnchor(R);
    window.__A=A;window.__B=B;window.__R=R;
    var h0=R.anc[0]?R.anc[0].B:null,h1=R.anc[1]?R.anc[1].B:null;
    function _nm(h){return h?(h===A?'A':(h===B?'B':'?')):null;}
    return {anc:[!!R.anc[0],!!R.anc[1]],len:+R.len.toFixed(2),
            a0:_nm(h0),a1:_nm(h1),
            A:[+A.x.toFixed(1),+A.y.toFixed(1)],B:[+B.x.toFixed(1),+B.y.toFixed(1)]};};
  window.__st=function(){
    var R=window.__R,B=window.__B;if(!R)return {t:0};
    var L=window.__log||[],lens=[],ds=[];
    for(var i=0;i<L.length;i++){if(L[i].e==='len')lens.push(L[i].v);else ds.push(L[i].v);}
    var tail=ds.slice(-80);
    var ltail=[];for(var j=Math.max(0,L.length-400);j<L.length;j++)if(L[j].e==='len')ltail.push(L[j].v);
    return {t:1,len:+R.len.toFixed(2),rw:lens.length,
            maxLen:lens.length?Math.max.apply(null,lens):0,
            lenTailRange:ltail.length?(Math.max.apply(null,ltail)-Math.min.apply(null,ltail)):0,
            maxD:ds.length?Math.max.apply(null,ds):0,
            tailMaxD:tail.length?Math.max.apply(null,tail):0,
            n:ds.length,ancEnd:[!!R.anc[0],!!R.anc[1]],
            ancLost:window.__ancLost||0,
            By:B?+B.y.toFixed(1):0,Ay:window.__A?+window.__A.y.toFixed(1):0};};
  window.__rodPos=function(){var R=window.__R;return {x:R.x,y:R.y};};
  window.__boxPos=function(){var A=window.__A,B=window.__B;
    return {Ax:+A.x.toFixed(1),Ay:+A.y.toFixed(1),Bx:+B.x.toFixed(1),By:+B.y.toFixed(1)};};
  window.__endPos=function(){var R=window.__R;var a=rodEndWorld(R,0),b=rodEndWorld(R,1);
    return {e0:[+a.x.toFixed(1),+a.y.toFixed(1)],e1:[+b.x.toFixed(1),+b.y.toFixed(1)]};};
  return 'r107a_ready';}"""


def drag(pg, x0, y0, x1, y1, steps, wait, tail=700):
    """返回**松手前**的末态 —— 拖动末态才是棘轮该现形的地方。
    （★A/B 实测：P1 两方块都自由时，松手后整体带着「掷出速度」飞走（GRAV=0 无阻尼），
      改前基线同样如此 ⇒ 那是掷出、不是 bug；所以 P1 用松手前末态。
      A 固定的 P5 不飞，才额外量松手后的稳态。）"""
    pg.mouse.move(x0, y0)
    pg.wait_for_timeout(80)
    pg.mouse.down()
    pg.wait_for_timeout(80)
    for i in range(1, steps + 1):
        pg.mouse.move(x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps)
        pg.wait_for_timeout(wait)
    pg.wait_for_timeout(tail)
    st = pg.evaluate("()=>window.__st()")
    pg.mouse.up()
    return st


def settle(pg, ms=1300):
    """★松手后的**稳态**单独量：先把日志清零，等 ms 毫秒再读 —— 判据用它，
    免得把「拖动瞬态」当成「抖动」（§0.2：稳定类必须取稳态）。"""
    pg.wait_for_timeout(300)
    pg.evaluate("()=>window.__reset()")
    pg.wait_for_timeout(ms)
    return pg.evaluate("()=>window.__st()")


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    R = {}
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate(TOOLS)
        pg.evaluate("()=>{ensureMatter();return 1;}")
        pg.evaluate("()=>window.__hook()")

        # ---------- P1 快拖（GRAV=0，隔离杆约束） ----------
        print("\n" + "=" * 72)
        print("P1 双端锚定 len=120 + 两个自由方块，GRAV=0，真鼠标**快拖** A 向右上 4 步走 320px")
        print("=" * 72)
        f = pg.evaluate("()=>window.__rig(0,false)")
        print("  夹具:", json.dumps(f, ensure_ascii=False))
        # ★索引与几何的对应（别写反，_dbg_r107a 实测）：rodEndWorld(0) 在 +u 侧 = 右端 = B；
        #   rodEndWorld(1) = 左端 = A。
        s.chk("P1a 夹具自证：杆两端分别锚在 A / B 上",
              f["anc"][0] and f["anc"][1] and {f["a0"], f["a1"]} == {"A", "B"},
              "anc=%s a0=%s a1=%s" % (f["anc"], f["a0"], f["a1"]))
        pg.wait_for_timeout(500)
        pg.evaluate("()=>window.__reset()")
        # ★W 体抓取要落在**外框**上（_dbg_r107a 实测：点中心 grab.kind=null，点上边中点才抓到）
        st = drag(pg, 600, 360, 920, 200, 4, 4)
        print("  拖动末态（松手前）:", json.dumps(st, ensure_ascii=False))
        R["P1"] = {"all": st}
        s.chk("P1b ★快拖末态杆长**没有变**（len 仍是 120，误差 ≤0.5px）",
              abs(st["len"] - 120) <= 0.5,
              "拖动末态 len=%.2f（全程 maxLen=%.2f，len 被写入 %d 次）" % (st["len"], st["maxLen"], st["rw"]))
        s.chk("P1c ★全程两端都没掉锚（ancLost=0 且末态 anc=[true,true]）",
              st["ancLost"] == 0 and st["ancEnd"] == [True, True],
              "ancLost=%s ancEnd=%s" % (st["ancLost"], st["ancEnd"]))

        # ---------- P2 慢拖（对照） ----------
        print("\n" + "-" * 72)
        print("P2 对照：同一夹具，**慢拖**（40 步、每步 8px）")
        print("-" * 72)
        pg.evaluate("()=>window.__rig(0,false)")
        pg.wait_for_timeout(500)
        pg.evaluate("()=>window.__reset()")
        st2 = drag(pg, 600, 360, 920, 200, 40, 16)
        stq2 = settle(pg)
        print("  拖动末态:", json.dumps(st2, ensure_ascii=False))
        R["P2"] = {"all": st2, "steady": stq2}
        s.chk("P2 慢拖后杆长也没变（对照，≤0.5px）", abs(stq2["len"] - 120) <= 0.5, "len=%.2f" % stq2["len"])

        # ---------- P3 有重力 + 快拖 ----------
        print("\n" + "-" * 72)
        print("P3 有重力（GRAV=2600）：快拖 A，量 B 是否垂到地上（B 半高 40 ⇒ 落地 y=680）")
        print("-" * 72)
        pg.evaluate("()=>window.__rig(2600,false)")
        pg.wait_for_timeout(500)
        pg.evaluate("()=>window.__reset()")
        st3 = drag(pg, 600, 360, 920, 200, 4, 4)
        print("  拖动末态:", json.dumps(st3, ensure_ascii=False))
        R["P3"] = {"all": st3}
        s.chk("P3 ★有重力时快拖后杆长仍不变（≤0.5px）",
              abs(st3["len"] - 120) <= 0.5, "len=%.2f  B.y=%.1f" % (st3["len"], st3["By"]))

        # ---------- P4 抓杆身提升（A 固定） ----------
        print("\n" + "-" * 72)
        print("P4 ★用户①：A 固定铁砧 + B 自由，真鼠标抓**杆身**(700,400)提升 180px")
        print("-" * 72)
        f4 = pg.evaluate("()=>window.__rig(0,true)")
        print("  夹具:", json.dumps(f4, ensure_ascii=False))
        pg.wait_for_timeout(500)
        pg.evaluate("()=>window.__reset()")
        st4 = drag(pg, 700, 400, 700, 220, 20, 16)
        stq4 = settle(pg)
        print("  拖动末态:", json.dumps(st4, ensure_ascii=False))
        print("  松手稳态:", json.dumps(stq4, ensure_ascii=False))
        R["P4"] = {"all": st4, "steady": stq4}
        s.chk("P4a ★提升后杆长不变（≤0.5px）", abs(stq4["len"] - 120) <= 0.5,
              "len=%.2f" % stq4["len"])
        s.chk("P4b ★提升后两端不脱钩：末窗残差 ≤1.5px",
              stq4["tailMaxD"] is not None and stq4["tailMaxD"] <= 1.5,
              "tailMaxD=%.2f  maxD=%.2f" % (stq4["tailMaxD"], stq4["maxD"]))

        # ---------- P5 抓自由方块提升（A 固定） ----------
        print("\n" + "-" * 72)
        print("P5 ★用户①变体：A 固定，真鼠标抓**自由方块 B**(800,360)提升 180px")
        print("-" * 72)
        pg.evaluate("()=>window.__rig(0,true)")
        pg.wait_for_timeout(500)
        pg.evaluate("()=>window.__reset()")
        st5 = drag(pg, 800, 360, 800, 180, 20, 16)
        stq5 = settle(pg)
        print("  拖动末态:", json.dumps(st5, ensure_ascii=False))
        print("  松手稳态:", json.dumps(stq5, ensure_ascii=False))
        R["P5"] = {"all": st5, "steady": stq5}
        s.chk("P5a ★提升后杆长不变（≤0.5px）", abs(stq5["len"] - 120) <= 0.5,
              "len=%.2f（全程 maxLen=%.2f）" % (stq5["len"], st5["maxLen"]))
        s.chk("P5b ★提升后两端不脱钩：末窗残差 ≤1.5px",
              stq5["tailMaxD"] is not None and stq5["tailMaxD"] <= 1.5,
              "tailMaxD=%.2f  maxD=%.2f" % (stq5["tailMaxD"], stq5["maxD"]))
        s.chk("P5c ★提升后仍连着 + 稳态杆长稳定（波动 ≤0.2px）",
              st5["ancLost"] == 0 and stq5["ancEnd"] == [True, True]
              and stq5["lenTailRange"] <= 0.2,
              "ancLost=%s ancEnd=%s steady rw=%d range=%.2f" %
              (st5["ancLost"], stq5["ancEnd"], stq5["rw"], stq5["lenTailRange"]))

        errs = pg.evaluate("()=>window.__errs")
        print("\nJS 异常栈（去重）:")
        for e in sorted(set(errs))[:3]:
            print("   ", e.replace("\n", " | ")[:400])
        s.chk("Z9 全程无 JS 异常", not s.pageerrors and not errs,
              str(s.pageerrors[:2]) + " / " + str(sorted(set(errs))[:1]))
    with open("_diag_r107a.json", "w", encoding="utf-8") as fh:
        json.dump(R, fh, ensure_ascii=False, indent=1)
    s.skip_report()
    print("\nDIAG_R107A_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
