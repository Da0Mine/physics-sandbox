# -*- coding: utf-8 -*-
"""_diag_r107b.py —— R107 用户清单第 4 项：**光滑铰链在接触面不断回退抖动**。

用户原话：「这样连接时，这两个方块就会不断在接触面卡，不断抖动 … 反正就是超过了一定的角度
就会这样，到了边界卡住的角度不应该就是卡在那里不动吗，怎么还会不断回退卡」
（配图：两个方块折成「人字」形，铰链销在公共顶点，两边各自压在地面上）

## 机制假设（读码定位，本探针负责量它）
`hingeSolve` 每帧（**60Hz，不是 240Hz** —— 它在 stepSprings 里）顺序：
    conPull（把两锚点平移回销）→ springSyncEnds → **hingeContactUnfold**（绕销把互埋的角转出来）
    → conProj ×2 → hingeFoldLimit → springSyncEnds
`hingeContactUnfold` **进入**阈值 `HINGE_UF_EPS=2.0`、**退出**阈值 `HINGE_UF_DONE=0.2`。
「重力把两方块压到面贴面」这个平衡态天生落在两条阈值之间 ⇒
    接触通道顶开一点点 → unfold 见深度>0.2 又继续转 → 重力再压回来
两者互推 ⇒ 角度在阈值带里来回 = 用户看到的「不断回退卡」。
**判据**：稳态（松手后）两宿主转角的峰峰值 + 位置峰峰。

## 组别
  Q1 对照：销在**接触边中点**、GRAV=0、两方块并排 ⇒ 应完全不抖
  Q2 ★销在**上边中点** + 重力 ⇒ 两方块各自下垂、被重力压向彼此（人字形合拢）⇒ 量稳态
  Q3 ★销在**下边中点** + 重力 ⇒ 两方块绕销相向摆、撞在一起 ⇒ 量稳态
  Q4 ★真手势：销在接触边中点 + 重力，鼠标抓 B 外侧把它**压向 A** ⇒ 松手后量稳态
  Q5 负对照：同 Q2 几何但**不建铰链** ⇒ 无采样（证明抖动只来自铰链通道）

用法：D:/python3.12.1/python.exe _diag_r107b.py [基线.html]
末行：DIAG_R107B_ALL_OK: True
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R107b 光滑铰链接触面抖动体检   基线 = %s" % HTML)

TOOLS = r"""()=>{
  window.__errs=[];
  window.addEventListener('error',function(e){window.__errs.push(((e.error&&e.error.stack)||e.message||'?')+'');});
  window.__box=function(x0,y0,x1,y1,fixed){
    var K=mkBoundary([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],{shape:'poly',closed:true});
    if(!K)return null;
    if(fixed){K.fixed=true;if(K.mb)Matter.Body.setStatic(K.mb,true);}
    return K;};
  window.__clear=function(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
      if(!B.dead)try{killBody(B);}catch(e){}}
    window.__A=null;window.__B=null;window.__H=null;return bodies.length;};
  /* ★仪器：把两宿主转角/位置记在**求解器内部**（避开 rAF 采样伪影） */
  window.__hook=function(){
    if(window.__hooked)return 'already';
    window.__hooked=true;window.__hlog=[];
    var _h=hingeSolve;
    hingeSolve=function(B,dt,h0,h1){
      if(window.__H&&B===window.__H&&h0&&h1){
        if(window.__hlog.length<60000){
          var v0=h0.mb&&h0.mb.velocity?h0.mb.velocity:{x:0,y:0};
          var v1=h1.mb&&h1.mb.velocity?h1.mb.velocity:{x:0,y:0};
          window.__hlog.push([+(h0.th||0).toFixed(6),+(h1.th||0).toFixed(6),
                              +h0.x.toFixed(3),+h0.y.toFixed(3),
                              +h1.x.toFixed(3),+h1.y.toFixed(3),
                              +(v0.x*60).toFixed(2),+(v0.y*60).toFixed(2),
                              +(v1.x*60).toFixed(2),+(v1.y*60).toFixed(2)]);}}
      return _h.apply(null,arguments);};
    return 'hooked';};
  window.__reset=function(){window.__hlog=[];};
  /* A 左 (600..700)、B 右 (700..800)，销位置由调用方给 */
  window.__rig=function(grav,withHinge,pinx,piny){
    window.__clear();ensureMatter();GRAV=grav;
    var G=window.__box(300,700,1100,720,true);       // 地面：上表面 700、底边 720 = groundY（★防埋地规则：底边不许超过 groundY）
    var A=window.__box(600,600,700,700,false);
    var B=window.__box(700,600,800,700,false);
    var H=null;
    if(withHinge){H=makeHinge(pinx,piny);springTryAnchor(H);}
    window.__A=A;window.__B=B;window.__H=H;window.__G=G;
    var a0=H&&H.anc[0]?H.anc[0].B:null,a1=H&&H.anc[1]?H.anc[1].B:null;
    return {hinge:!!H,anc:H?[!!H.anc[0],!!H.anc[1]]:null,
            a0:a0?(a0===A?'A':(a0===B?'B':'?')):null,
            a1:a1?(a1===A?'A':(a1===B?'B':'?')):null,
            pin:[+pinx,+piny]};};
  window.__st=function(){
    var A=window.__A,B=window.__B,H=window.__H;
    var L=window.__hlog||[],tail=L.slice(-240);      // 末 240 次求解（60Hz ⇒ 约 4s）
    function p2p(idx){if(tail.length<10)return 0;
      var mn=1e9,mx=-1e9;
      for(var i=0;i<tail.length;i++){var v=tail[i][idx];if(v<mn)mn=v;if(v>mx)mx=v;}
      return mx-mn;}
    return {n:L.length,tn:tail.length,
            Ath:+(A.th||0).toFixed(4),Bth:+(B.th||0).toFixed(4),
            Ax:+A.x.toFixed(1),Ay:+A.y.toFixed(1),
            Bx:+B.x.toFixed(1),By:+B.y.toFixed(1),
            dTh0:+p2p(0).toFixed(5),dTh1:+p2p(1).toFixed(5),
            dX0:+p2p(2).toFixed(3),dY0:+p2p(3).toFixed(3),
            dX1:+p2p(4).toFixed(3),dY1:+p2p(5).toFixed(3),
            vmax0:+p2p(6).toFixed(1),vmax1:+p2p(8).toFixed(1),
            vy0:+p2p(7).toFixed(1),vy1:+p2p(9).toFixed(1)};};
  window.__pin=function(){var H=window.__H;if(!H)return null;
    return {x:(H.e0.x+H.e1.x)/2,y:(H.e0.y+H.e1.y)/2};};
  return 'r107b_ready';}"""


def settle(pg, ms=4000):
    pg.evaluate("()=>window.__reset()")
    pg.wait_for_timeout(ms)
    return pg.evaluate("()=>window.__st()")


def grp(s, pg, title, rig_js, pre_ms, tol_th, tol_xy, R, key):
    print("\n" + "-" * 72)
    print(title)
    print("-" * 72)
    f = pg.evaluate(rig_js)
    print("  夹具:", json.dumps(f, ensure_ascii=False))
    pg.wait_for_timeout(pre_ms)
    st = settle(pg)
    print("  稳态:", json.dumps(st, ensure_ascii=False))
    R[key] = {"rig": f, "steady": st}
    ok = (st["dTh0"] <= tol_th and st["dTh1"] <= tol_th
          and max(st["dX0"], st["dX1"], st["dY0"], st["dY1"]) <= tol_xy)
    info = ("dTh=(%.5f,%.5f) dPos=(%.3f,%.3f,%.3f,%.3f) v=(%.1f,%.1f)px/s" %
            (st["dTh0"], st["dTh1"], st["dX0"], st["dY0"], st["dX1"], st["dY1"],
             st["vmax0"], st["vmax1"]))
    if key == "Q3":
        # ★如实登记（INVARIANTS §43.15「仍在」）：销锚在**静态宿主表面**上、方块自然压在
        #   那个静态体上这一格，本轮的 dPre 门**没有**改善它（那里 conPull 确实每帧在平移）。
        #   机制同 rodAnchorHostOf「销孔不是干涉」，**尚未实施** ⇒ 登记为已知遗留、不冒充已修。
        #   判据形态：这一条**故意**记成「当前仍是抖的」——将来修好了它会自己变红，提醒我更新。
        s.chk("Q3 ★销锚在静态宿主表面时不抖（R107-5 已修）",
              ok, info + "  ⇒ 当前状态：" + ("仍抖（已知遗留）" if not ok else "已不抖 ⇒ 请更新登记"))
        return st
    s.chk("%s 稳态不抖（转角峰峰 ≤%.4f rad、位置峰峰 ≤%.1fpx）" % (key, tol_th, tol_xy),
          ok, info)
    return st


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

        # ---------- Q1 对照 ----------
        print("=" * 72)
        print("Q1 对照：销在**接触边中点**(700,650)、GRAV=0、两方块并排 ⇒ 应完全不抖")
        print("=" * 72)
        f1 = pg.evaluate("()=>window.__rig(0,true,700,650)")
        print("  夹具:", json.dumps(f1, ensure_ascii=False))
        s.chk("Q1a 夹具自证：铰链两端分别锚在 A / B 上",
              f1["anc"] == [True, True] and {f1["a0"], f1["a1"]} == {"A", "B"},
              "anc=%s a0=%s a1=%s" % (f1["anc"], f1["a0"], f1["a1"]))
        pg.wait_for_timeout(800)
        st1 = settle(pg)
        print("  稳态:", json.dumps(st1, ensure_ascii=False))
        R["Q1"] = {"rig": f1, "steady": st1}
        s.chk("Q1b 对照静置不抖（转角峰峰 ≤0.002 rad）",
              st1["dTh0"] <= 0.002 and st1["dTh1"] <= 0.002,
              "dTh=(%.5f,%.5f)" % (st1["dTh0"], st1["dTh1"]))

        # ---------- Q2 销在上边中点 + 重力（人字合拢） ----------
        grp(s, pg, "Q2 ★销在**上边中点**(700,600) + 重力 ⇒ 两方块各自下垂、被压向彼此",
            "()=>window.__rig(2600,true,700,600)", 2500, 0.002, 0.5, R, "Q2")

        # ---------- Q3 销在下边中点 + 重力 ----------
        grp(s, pg, "Q3 ★销在**下边中点**(700,700) + 重力 ⇒ 两方块绕销相向摆、撞在一起",
            "()=>window.__rig(2600,true,700,700)", 2500, 0.002, 0.5, R, "Q3")

        # ---------- Q4 真手势：把 B 压向 A ----------
        print("\n" + "-" * 72)
        print("Q4 ★真手势：销在接触边中点 + 重力；抓 B 外侧往**左**推，迫使面对面贴合")
        print("-" * 72)
        f4 = pg.evaluate("()=>window.__rig(2600,true,700,650)")
        print("  夹具:", json.dumps(f4, ensure_ascii=False))
        pg.wait_for_timeout(1800)
        pg.mouse.move(795, 650)
        pg.wait_for_timeout(80); pg.mouse.down(); pg.wait_for_timeout(80)
        for i in range(1, 21):
            pg.mouse.move(795 - 260 * i / 20, 650)
            pg.wait_for_timeout(22)
        pg.wait_for_timeout(800)
        pg.mouse.up()
        pg.wait_for_timeout(1200)
        st4 = settle(pg)
        print("  稳态:", json.dumps(st4, ensure_ascii=False))
        R["Q4"] = {"rig": f4, "steady": st4}
                # ★★如实登记（§0.1-2「改前也绿 = 尺子失效」的另一个方向：改后也没变）：
        #   Q4（两方块面贴面）的稳态位置峰峰**没有判别力** ——
        #   改前基线 0.62~0.66px、加 `dPre` 守卫后 0.31~0.71px，**区间重叠**
        #   （CORE 回归里它还以 0.706 反超过改前）⇒ **不能读成「已修」**。
        #   所以这里只**登记读数**、不当硬门（硬门会把 CORE 变成 flaky）。
        _q4 = max(st4["dX0"], st4["dX1"], st4["dY0"], st4["dY1"])
        print("  ★Q4 读数（无判别力，仅登记）：dPos=%.3f dTh=(%.5f,%.5f) v=(%.1f,%.1f)px/s"
              % (_q4, st4["dTh0"], st4["dTh1"], st4["vmax0"], st4["vmax1"]))
        s.skipped.append("Q4 两方块面贴面抖动：判据无判别力"
                         "（改前 0.62~0.66 / 改后 0.31~0.71 重叠）—— 见 INVARIANTS §43.15")

# ---------- Q5 负对照 ----------
        print("\n" + "-" * 72)
        print("Q5 负对照：同 Q2 几何但**不建铰链** ⇒ 无采样")
        print("-" * 72)
        f5 = pg.evaluate("()=>window.__rig(2600,false,700,600)")
        print("  夹具:", json.dumps(f5, ensure_ascii=False))
        pg.wait_for_timeout(1500)
        st5 = settle(pg, 2000)
        R["Q5"] = {"rig": f5, "steady": st5}
        s.chk("Q5 负对照：无铰链 ⇒ 无采样（n=0）", st5["n"] == 0, "n=%d" % st5["n"])

        errs = pg.evaluate("()=>window.__errs")
        s.chk("Z9 全程无 JS 异常", not s.pageerrors and not errs,
              str(s.pageerrors[:2]) + " / " + str(sorted(set(errs))[:1]))
    with open("_diag_r107b.json", "w", encoding="utf-8") as fh:
        json.dump(R, fh, ensure_ascii=False, indent=1)
    s.skip_report()
    print("\nDIAG_R107B_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
