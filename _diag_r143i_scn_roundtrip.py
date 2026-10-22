# -*- coding: utf-8 -*-
"""诊断（不入册）：**存档往返逐字段 diff** —— 系统性地找「存档少记了什么」。

用户逐字（2026-10-15 第四批）：
> 「这个存档还是少记了一个，就是弹簧的固定方向，没有被正确保存，并且找一下有没有其他同类问题」

方法（端到端、不依赖任何内部名单）：
  ① 造一个**尽量丰富**的场景（走产品自己的创建咽喉 `placeDevice` / `mkBoundary` / 各种状态开关）；
  ② `F1 = scnFrame()`；
  ③ `localStorage` 存 → `scnLoadScene(id)` → **同一个 evaluate 里**再取 `F2 = scnFrame()`
     （★同步执行 ⇒ **中间一帧物理都不跑** ⇒ 差异只可能来自"存档漏了/还原漏了"，
       不会掺进物理漂移）；
  ④ 递归 diff F1/F2，按 **`_nm`/`nm` 对齐物体**（不按索引 —— 清场重建后索引必变），
     逐字段报出**所有**不同路径。

输出分两类：
  · 【真漏】= F1 里有值、F2 里没有（或值不同）⇒ 存档这条链没管住它；
  · 【多余】= F2 里有、F1 里没有 ⇒ 还原时**造出了原本不存在的状态**（也是 bug）。
"""
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

# ------------------------------------------------------------------ 造场景 + 往返
RT = r"""()=>{
  /* ---- 清场 ---- */
  try{if(typeof clearAll==='function'){clearAll();}}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof freeL!=='undefined'&&freeL)freeL.length=0;
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=1;
  GRAV=1234;                                  /* 非默认值：验证全局量往返 */

  var made=[];
  function tag(B,nm){ if(B){ B._nm=nm; made.push(nm);} return B; }

  /* ---- 器件（走产品唯一创建咽喉） ---- */
  tag(placeDevice('ground',300,520),'GND-A');
  tag(placeDevice('ground',300,260),'GND-B');
  var SP=tag(placeDevice('spring',700,320),'SPR-1');
  /* ★SPR-2：**带 `auto` 的自动方向锁**（高中模式 `makeSpring` 那一支的产物，见彼处）。
     与 SPR-1 的**手动**锁（无 `auto`）成对 —— 这两个必须**各自保真**：
     若冻结/还原走「按模式重算」的通道，手动的那个会被悄悄改成 `auto:true`
     ⇒ `springSyncLocks` 会跳过它、宿主自转不再冻结 ⇒ 用户点出来的「固定方向」半失效。 */
  var SP2=tag(placeDevice('spring',420,180),'SPR-2');
  var RP=tag(placeDevice('rope',700,430),'ROPE-1');
  var HG=tag(placeDevice('hinge',760,500),'HINGE-1');
  var RD=tag(placeDevice('rod',820,560),'ROD-1');
  var BL=tag(placeDevice('belt',520,640),'BELT-1');

  /* ---- 手绘 W 形状 ---- */
  function rect(cx,cy,hw,hh){return mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],{shape:'poly',closed:true});}
  function circ(cx,cy,R){var a=[];for(var i=0;i<32;i++){var t=i*2*Math.PI/32;a.push([cx+R*Math.cos(t),cy+R*Math.sin(t)]);}return mkBoundary(a,{shape:'circle',closed:true});}
  var R1=tag(rect(950,300,40,24),'RECT-1');
  var C1=tag(circ(1050,300,36),'CIRC-1');
  if(C1){C1.wshape='circle';C1.rad=36;}
  var TR=tag(mkBoundary([[1100,340],[1160,340],[1130,270]],{shape:'poly',closed:true}),'TRI-1');
  var OP=tag(mkBoundary([[950,420],[1010,450],[1070,420]],{closed:false}),'OPEN-1');

  /* ---- 各类「对象级状态」---- */
  if(SP){
    SP.dirLock={mx:SP.x,my:SP.y,ux:1,uy:0};                  /* ★用户点名的「弹簧固定方向」 */
    if(R1)SP.anc[0]={B:R1}; if(C1)SP.anc[1]={B:C1};
    try{if(SP.anc[0])springAnchorOffset(SP,0);if(SP.anc[1])springAnchorOffset(SP,1);}catch(e){}
  }
  if(RP&&R1){RP.anc[0]={B:R1};try{springAnchorOffset(RP,0);}catch(e){}}
  /* ★导轨必须**沿着弹簧自己的轴**建（照 `makeSpring` 高中模式那一支写）。
     踩过：第一版随手写成竖直导轨 `{ux:0,uy:1}`，而 SPR-2 是**水平**摆开的 ——
     `refreshSpringGeom` 会把两个端点**垂直投影到那条竖直线上**，于是一读档弹簧塌成一个点
     （实测 `cur` 110 → 1e-6、`e0/e1` 一起落到中点）。那是夹具造的非法构型，不是产品漏了。 */
  if(SP2){
    var _d2=Math.hypot(SP2.e1.x-SP2.e0.x,SP2.e1.y-SP2.e0.y)||1;
    SP2.dirLock={mx:SP2.x,my:SP2.y,ux:(SP2.e1.x-SP2.e0.x)/_d2,uy:(SP2.e1.y-SP2.e0.y)/_d2,auto:true};
    try{refreshSpringGeom(SP2);}catch(e){}
  }
  if(RD){RD.th=-0.6;try{if(RD.mb)Matter.Body.setAngle(RD.mb,-0.6);}catch(e){}}
  /* ★参数走**产品自己的写入咽喉** `applyParam`（不是手写 `B.param`）。
     踩过：第一版直接写 `R1.param.mass=7.5` —— 那只是面板的**显示值**字段，
     真正的质量走 `wmass` 那条分支（`B.mMul=B.mass=val` + `Matter.Body.setMass` 同步，
     见 `applyParam` 的 R64 注释）。手写的结果是 `mb.mass` 停在 1 ⇒ 往返 diff 里
     冒出一条 `bs[RECT-1].stt.mass 1 → 7.5` 的**假红**（夹具自己造的不对称，不是产品漏了）。 */
  if(R1){
    try{applyParam(R1,PARAM_DEFS.wmass,7.5);}catch(e){}
    try{applyParam(R1,PARAM_DEFS.wfrict,0.44);}catch(e){}
    try{applyParam(R1,PARAM_DEFS.wbounc,0.31);}catch(e){} }
  /* ---- 其余「对象级状态」逐条点名（用户要求「找一下有没有其他同类问题」） ---- */
  if(RD){RD._rodAngleLock=true;}                        /* 杆「固定角度」（右键菜单） */
  if(R1&&C1){R1.pOv={};R1.pOv['@ground']={mu:0.77};}     /* 配对摩擦覆盖 */
  if(R1){R1.trailOn=1;R1.trailCfg={color:'#c00',dash:1,life:5,fade:1};}  /* 逐物体轨迹外观 */
  if(R1){R1.bndInk=0.9;}                                /* 圆环壁厚（注释点名「必须能存」） */
  if(R1){R1.wedit=false;R1.editLock=false;}             /* ★瞬态：**故意不存**（负对照） */

  /* ---- 轨迹 / 残影 / 粒子 / 环 ---- */
  TRAIL_CFG.on=true;
  if(R1){R1.trailOn=1;R1.trail=[{x:950,y:300,t:100},{x:955,y:305,t:200},{x:960,y:312,t:300}];
         R1.trailLast={x:960,y:312};}
  try{if(retiredTrails){retiredTrails.length=0;
    retiredTrails.push({trailOn:1,trailCfg:null,trail:[{x:1,y:2,t:10},{x:3,y:4,t:20}]});}}catch(e){}
  try{if(particles){particles.length=0;particles.push({x:11,y:22,vx:1,vy:2,life:0.5});}}catch(e){}
  try{if(rings){rings.length=0;rings.push({x:33,y:44,r:55,life:0.4});}}catch(e){}

  try{if(typeof refreshAllPairs==='function')refreshAllPairs();}catch(e){}

  /* ★★第二层：**活动态快照** —— 逐字段把「产品里真实存在的、JSON 安全的字段」抄下来。
     为什么必须补这一层：往返 diff 只能发现「F1 有、F2 没有」；而**压根没进存档的字段**
     （被 `SCN_BLK` / 下划线规则挡掉的）在 F1、F2 里**都没有** ⇒ 往返 diff **看不见它们**
     （弹簧的 `dirLock` 就是这样躲过去的）。活动态对比则一律照出来。 */
  function snapLive(){
    var out=[];
    for(var i=0;i<bodies.length;i++){
      var B=bodies[i],o={};
      for(var k in B){
        if(!Object.prototype.hasOwnProperty.call(B,k))continue;
        var v=B[k];
        try{ if(scnPlain(v))o[k]=JSON.parse(JSON.stringify(v)); }catch(e){}
      }
      out.push({nm:String(B._nm||B.nm||('#'+i)),kind:String(B.kind||''),f:o});
    }
    return out;
  }
  var LIVE1=snapLive();

  /* ---- 往返 ---- */
  var F1=scnFrame();
  try{localStorage.removeItem(window.__scn.key);}catch(e){}
  SCN=[];window.openScenes();
  var sv=window.__scn.save('RT');
  window.openScenes();
  var lst=window.__scn.list();
  var id=(lst&&lst.length)?lst[0].id:null;
  var r=null;
  if(id)r=window.__scn.loadScene(id);           /* ★与下面 scnFrame() 同一个 evaluate ⇒ 无帧间隔 */
  var F2=scnFrame();
  var LIVE2=snapLive();
  return {made:made, saved:sv, loadOk:(r&&r.ok), F1:F1, F2:F2, LIVE1:LIVE1, LIVE2:LIVE2,
          n1:(F1.bs||[]).length, n2:(F2.bs||[]).length,
          g1:F1.g, g2:F2.g, ts1:F1.ts, ts2:F2.ts};
}"""


def key_of(o):
    """按名字对齐物体（清场重建后索引必变，不能按 i 对）"""
    if not isinstance(o, dict):
        return None
    return o.get("_nm") or o.get("nm") or None


def diff(a, b, path, out, lim=400):
    if len(out) >= lim:
        return
    if type(a) is not type(b) and not (isinstance(a, (int, float)) and isinstance(b, (int, float))):
        out.append((path, "类型不同", a, b)); return
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a:
                out.append((path + "." + k, "【多余】F2 有 F1 无", None, b[k]))
            elif k not in b:
                out.append((path + "." + k, "【真漏】F1 有 F2 无", a[k], None))
            else:
                diff(a[k], b[k], path + "." + k, out, lim)
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append((path, "长度不同", len(a), len(b))); return
        for i in range(len(a)):
            diff(a[i], b[i], "%s[%d]" % (path, i), out, lim)
    else:
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            if abs(a - b) > 1e-6:
                out.append((path, "数值不同", a, b))
        elif a != b:
            out.append((path, "值不同", a, b))


def main():
    """★可传参：`python _diag_r143i_scn_roundtrip.py backups/xxx.html`
       —— 用来跑**改前基线负对照**（必须照样报出 `SPR.dirLock` / `ROD._rodAngleLock` 两条真漏，
       否则说明这个诊断本身是瞎的，绿了也不算数）。"""
    tgt = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("target = %s" % tgt)
    with Suite(html=tgt, viewport=(1432, 751)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        r = pg.evaluate(RT)
        print("造了 %d 个物体: %s" % (len(r["made"]), r["made"]))
        print("存档: %s ； 读档: ok=%s" % (r["saved"], r["loadOk"]))
        print("体数 %s → %s ； GRAV %s → %s ； TIME_SCALE %s → %s"
              % (r["n1"], r["n2"], r["g1"], r["g2"], r["ts1"], r["ts2"]))
        F1, F2 = r["F1"], r["F2"]
        out = []
        # 顶层非集合字段
        for k in sorted(set(F1) | set(F2)):
            if k in ("bs", "sp", "fl"):
                continue
            if k not in F1:
                out.append((k, "【多余】", None, F2[k]))
            elif k not in F2:
                out.append((k, "【真漏】", F1[k], None))
            else:
                diff(F1[k], F2[k], k, out)
        for grp in ("bs", "sp"):
            A = {key_of(o): o for o in F1.get(grp, []) if key_of(o)}
            B = {key_of(o): o for o in F2.get(grp, []) if key_of(o)}
            for nm in sorted(set(A) | set(B)):
                if nm not in A:
                    out.append(("%s[%s]" % (grp, nm), "【多余】整条", None, "有")); continue
                if nm not in B:
                    out.append(("%s[%s]" % (grp, nm), "【真漏】整条", "有", None)); continue
                diff(A[nm], B[nm], "%s[%s]" % (grp, nm), out)
        diff(F1.get("fl", []), F2.get("fl", []), "fl", out)
        print("-" * 100)
        print("① 存档帧往返 diff（只能看见「进过存档又没还原」的）")
        if not out:
            print("★往返完全一致（零差异）")
        for p, why, av, bv in out:
            print("   %-58s %-18s %r → %r" % (p, why, av, bv))
        print("   共 %d 条" % len(out))

        # ---- ② 活动态 diff（连「没进存档」的字段一起照） ----
        print("-" * 100)
        print("② 活动态往返 diff（含被 SCN_BLK / 下划线规则挡掉的字段）")
        A = {o["nm"]: o for o in r["LIVE1"]}
        B = {o["nm"]: o for o in r["LIVE2"]}
        out2 = []
        for nm in sorted(set(A) | set(B)):
            if nm not in A:
                out2.append((nm, "【多余】整条", None, "有")); continue
            if nm not in B:
                out2.append((nm, "【真漏】整条", "有", None)); continue
            diff(A[nm]["f"], B[nm]["f"], nm, out2)
        for p, why, av, bv in out2:
            tail = p.rsplit(".", 1)[-1]
            mine = "（下划线：规则上故意不存）" if tail.startswith("_") else ""
            print("   %-58s %-14s %r → %r %s" % (p, why, av, bv, mine))
        print("   共 %d 条" % len(out2))


if __name__ == "__main__":
    main()
