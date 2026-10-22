# -*- coding: utf-8 -*-
"""_diag_r266.py —— bug② 用户**真实斜向几何**复现（rec_12-52-42 逐帧反推）。

## 录屏反推（D:/111临时文件/rec_2026-09-30-12-52-42.json）
```
f206 t=3443.6  W(929.75, 364.20) vy=43.33          ← 用户放下的大正方体 m=173.0998
f300 t=5010.3  S(460.00, 244.50) a=+0.000 st=1     ← 用户放下弹簧（水平，len=110）
f343..378      S.a: 0 → +1.174 → +0.743（**用户在旋转这个弹簧**）
f379 t=6326.2  W(1040.70, 146.60) **一帧瞬移 263px**（vx/vy 仍为 0）
f451..         W(-882.6, 593.1) S(2271.8, 42.7)    ← 双双飞出屏幕
```
⇒ 弹簧中心 (460,244.5)、方块 (929.75, 388.44)
⇒ 相对弹簧**中心**：Δ=(469.75, 143.94)，**斜向**（不是 r247 的纯水平线）
⇒ 相对自由端 e1=(515,244.5)：Δ=(414.75, **143.94**)
   · 轴向投影 ptOut ≈ 414.75（远大于闸限 prB+5）
   · 法向投影 nTrue ≈ **143.94** ← 这才是「横向闸」真正要挡的量

## 判据（三臂）
A0 现状（产品原样）：旋转弹簧 4π，方块**必须不被推**（位移 ≤0.5px、无瞬移）
A1 对照（还原死码闸 `ptNorm≡ptOut`）：应复现「反向对推、指数发散」（位移 >100px/帧）
A2 真实几何的闸读数：ptOut / nTrue / gTrue / gBad 逐项打印（证明斜向也不误触发）

用法： /d/python3.12.1/python.exe -u _diag_r266.py [index.html]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

# ★★R131-64 入册改造：`verdict()` 只认最后一行 `ALL_OK: True`。本探针原先无该标记 ⇒
#   永远无法入册 ⇒「旋转弹簧把大物体一起抽搐飞出屏幕」没有在册守卫。
RESULTS = []


def _ok(name, val):
    RESULTS.append((name, bool(val)))


PRE = r"""
  window.__clean=function(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
    ensureMatter();TIME_SCALE=1;PHYS_MODE='uni';GRAV=0;
    if(typeof grab!=='undefined'&&grab){grab.kind=null;grab.obj=null;}
    window.__ptrDown=false;};
  window.__boxM=function(cx,cy,m){
    var e=Math.sqrt(m/0.001);
    var K=mkBoundary([[cx-e/2,cy-e/2],[cx+e/2,cy-e/2],[cx+e/2,cy+e/2],[cx-e/2,cy+e/2]],
                     {shape:'poly',closed:true});
    Matter.Sleeping.set(K.mb,false);return K;};
  /* 还原死码闸（旧语义）：ptNorm 写成 oxw/oyw 投影 ≡ ptOut
   * ★★R132-8（2026-10-01）：**变异锚点必须跟着产品一起改**。
   *   本探针原来锚 `ptNorm=prx*(-uy)+pry*ux;`（旧实现的标识符 prx/pry），
   *   而 R132-8 重写 springEndCaps 时把局部量改名成 rx/ry ⇒ 锚点消失、
   *   替换数 **0** ⇒ 拿**没变异**的源码跑 V1 ⇒ 当然不发散 ⇒ core 报 FAIL。
   *   这是一次**假红**（仪器失效），不是产品回归 —— 实测证据见
   *   `_tmp_r310_capaudit.py`：同一夹具下把锚点换成新标识符后 V1 立刻发散
   *   （方块位移 −719px、最大单帧 420px），现状 V0 仍 0.00px。
   *   现在顺带把「替换数」当判据上报（rep==0 ⇒ 显式判红，不再静默假绿）。 */
  window.__mkVariant=function(v){
    if(!window.__origCap){window.__origCap=window.springEndCaps;
                          window.__origSrc=window.springEndCaps.toString();}
    if(v===0){window.springEndCaps=window.__origCap;return {tag:'V0 基线(现状)',rep:-1};}
    var src=window.__origSrc,n=0;
    /* 新锚点（R132-8 起的标识符）：ptNorm 的法向分量 ≡ ptOut（死码闸语义） */
    src=src.replace('ptNorm=rx*(-uy)+ry*ux;',function(){n++;return 'ptNorm=-(rx*ux+ry*uy);';});
    /* 旧锚点兜底（万一将来又改回 prx/pry）——两条都试，命中过就不再动 */
    if(!n)src=src.replace('ptNorm=prx*(-uy)+pry*ux;',function(){n++;return 'ptNorm=prx*oxw+pry*oyw;';});
    window.springEndCaps=(new Function('return ('+src+');'))();
    return {tag:'V1 死码闸还原 替换='+n,rep:n};};
  /* 真实几何：弹簧水平 (405,244.5)-(515,244.5)，方块在 (929.75,388.44) */
  window.__real=function(){
    window.__clean();GRAV=0;
    var S=makeSpring(405,244.5,515,244.5);
    window.__S=S;
    var K=window.__boxM(929.75,388.44,173.0998);
    window.__K=K;
    return 1;};
  window.__capProbe=function(S,K,idx){
    var e=(idx===0)?S.e0:S.e1,o=(idx===0)?S.e1:S.e0;
    var dxo=o.x-e.x,dyo=o.y-e.y,dl=Math.hypot(dxo,dyo)||1e-6;
    var ux=dxo/dl,uy=dyo/dl,oxw=-ux,oyw=-uy;
    var prx=K.mb.position.x-e.x,pry=K.mb.position.y-e.y;
    var ptOut=-(prx*ux+pry*uy);
    var nTrue=prx*(-uy)+pry*ux;
    var prB=(K.mb.bounds.max.x-K.mb.bounds.min.x+K.mb.bounds.max.y-K.mb.bounds.min.y)/4;
    var pReach=prB+SPR_CAP_T/2;
    return {ptOut:+ptOut.toFixed(2),nTrue:+nTrue.toFixed(2),prB:+prB.toFixed(2),
            pReach:+pReach.toFixed(2),
            gBad:((ptOut>-prB*0.5)&&(ptOut<pReach)&&(Math.abs(ptOut)<=SPR_CAP_W/2+prB)),
            gTrue:((ptOut>-prB*0.5)&&(ptOut<pReach)&&(Math.abs(nTrue)<=SPR_CAP_W/2+prB))};};
"""

SAMP = r"""()=>{var S=window.__S,K=window.__K;
  if(!S||!K||S.dead||K.dead)return null;
  return {K:[+K.mb.position.x.toFixed(3),+K.mb.position.y.toFixed(3)],
          S:[+((S.e0.x+S.e1.x)/2).toFixed(3),+((S.e0.y+S.e1.y)/2).toFixed(3)],
          S1:[+S.e1.x.toFixed(3),+S.e1.y.toFixed(3)],
          th:+(S.th==null?0:S.th).toFixed(4)};}"""


def run(pg, variant, frames=120):
    pg.reload()
    pg.evaluate("()=>{" + PRE + "}")
    pg.evaluate("()=>{" + PRE + "}")
    mk = pg.evaluate("(v)=>window.__mkVariant(v)", variant)
    pg.evaluate("()=>window.__real()")
    g1 = pg.evaluate("()=>window.__capProbe(window.__S,window.__K,1)")
    g0 = pg.evaluate("()=>window.__capProbe(window.__S,window.__K,0)")
    pg.evaluate("()=>{window.__sampler=eval('('+%r+')');window.__rec=[];window.__recOn=true;}" % SAMP)
    pg.evaluate("()=>{for(var k=0;k<%d;k++){"
                "if(window.__S&&!window.__S.dead)springRotate(window.__S,k/%d*4*Math.PI);"
                "window.__tick(1);}return 1;}" % (frames, frames))
    d = [x for x in pg.evaluate("()=>window.__rec") if x]
    err = pg.evaluate("()=>window.__rig.err")
    return mk, g1, g0, d, err


def main():
    print("=" * 124)
    print("_diag_r266 —— bug② 真实斜向几何（弹簧(460,244.5) / 方块(929.75,388.44)），旋转 4π")
    print("=" * 124)
    with Rig(html=HTML) as r:
        pg = r.page
        grid = pg.evaluate("()=>{var o={};o.SPR_CAP_W=SPR_CAP_W;o.SPR_CAP_T=SPR_CAP_T;"
                           "o.BND_INK=BND_INK;o.PX_PER_M=PX_PER_M;return o;}")
        print("   环境：%s" % grid)
        for v in (0, 1):
            mk, g1, g0, d, err = run(pg, v)
            rep = (mk or {}).get("rep", -1)
            tag = (mk or {}).get("tag", "?")
            print("\n【%s】" % tag)
            print("   自由端 e1 闸读数：ptOut=%8.2f nTrue=%8.2f（**真法向**） prB=%7.2f pReach=%7.2f"
                  % (g1["ptOut"], g1["nTrue"], g1["prB"], g1["pReach"]))
            print("      现状闸 gTrue=%d（1=误触发！） | 死码闸 gBad=%d" % (g1["gTrue"], g1["gBad"]))
            print("   锚端 e0 闸读数：ptOut=%8.2f nTrue=%8.2f  gTrue=%d gBad=%d"
                  % (g0["ptOut"], g0["nTrue"], g0["gTrue"], g0["gBad"]))
            if not d:
                print("   ⚠ vacuous")
                _ok("V%d非空" % v, False)
                continue
            mx = 0.0
            mxi = -1
            for i in range(1, len(d)):
                dk = math.hypot(d[i]["K"][0] - d[i - 1]["K"][0], d[i]["K"][1] - d[i - 1]["K"][1])
                ds = math.hypot(d[i]["S"][0] - d[i - 1]["S"][0], d[i]["S"][1] - d[i - 1]["S"][1])
                if max(dk, ds) > mx:
                    mx, mxi = max(dk, ds), i
            tail = d[-30:]
            tmx = max(max(math.hypot(tail[i]["K"][0] - tail[i - 1]["K"][0],
                                     tail[i]["K"][1] - tail[i - 1]["K"][1]),
                          math.hypot(tail[i]["S"][0] - tail[i - 1]["S"][0],
                                     tail[i]["S"][1] - tail[i - 1]["S"][1]))
                      for i in range(1, len(tail)))
            kdx = d[-1]["K"][0] - d[0]["K"][0]
            kdy = d[-1]["K"][1] - d[0]["K"][1]
            sdx = d[-1]["S"][0] - d[0]["S"][0]
            sdy = d[-1]["S"][1] - d[0]["S"][1]
            # ★弹簧中心本身随 springRotate 会被重新摆位（旋转操作的自然结果）⇒
            #   判「发散」必须看**方块是否被推**（方块没有任何理由动）。
            print("   方块 位移=(%+8.2f,%+8.2f)  弹簧**中心** 位移=(%+8.2f,%+8.2f)"
                  % (kdx, kdy, sdx, sdy))
            print("   最大单帧位移=%8.2f（f%d）  末 30 帧最大单帧=%6.2f" % (mx, mxi, tmx))
            stable = (abs(kdx) < 0.5 and abs(kdy) < 0.5)
            print("   ⇒ %s" % ("PASS（方块不被误推、不飞散）" if stable else "**FAIL/发散**"))
            if err:
                print("   ⚠ %s" % str(err)[:130])
            # V0（现状）必须稳定；V1（还原死码闸）必须发散 —— 后者是**负对照**，
            # 它不发散就说明这把尺子已经失去牙齿（假绿）。
            if v == 0:
                _ok("V0现状方块不被误推", stable)
            else:
                # ★★R132-8：**变异体生效门**。锚点没命中（rep==0）时源码根本没变，
                #   「不发散」是必然的 ⇒ 必须先证明变异真的落地，再看发散与否。
                _ok("V1变异体生效(锚点命中)", rep >= 1)
                # ★★★R143-x：用户把「自由端挡面」这个需求整体撤掉了（`SPR_CAP_FREE_END=false`）
                #   ⇒ 闸在函数第一行之前就 return，**任何**闸（含死码闸）都不该再推动方块。
                #   所以这条判据**翻面**：V1 必须与 V0 一样稳定。
                #   （原来的「必须发散」是挡面时代的牙齿；留着它=要求一个已被删掉的功能有效。）
                _ok("V1死码闸已失效(挡面整体撤掉，不再推动)", stable)

    print("\n判据汇总：%s"
          % "  ".join("%s=%s" % (k, "PASS" if v else "FAIL") for k, v in RESULTS))
    print("R266_ALL_OK: %s" % (all(v for _, v in RESULTS) and len(RESULTS) == 3))
    print("\nDIAG_R266_DONE")


main()
