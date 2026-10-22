# -*- coding: utf-8 -*-
"""探针：**存档 → 读档** 之后「弹簧拉动物体」的运动还对不对（用户报的正主）。

场景照用户录屏 `rec_2026-10-15-02-17-34.json` 复原：
  固定板（260×18，**转过 90°** 成竖墙，x≈487..505）← 弹簧（(505,575.5)→(615,575.5)，k=250，L₀=110）
  → 方块（69×44.5，μ=0，静止在**地面**上，质心 y=576.43；弹簧自然长度时 e1 正好贴它左面）
两臂：
  A 参考臂 = 现建场景
  B 读档臂 = 同一场景 `scnSave` → `scnLoadScene`
初条件：把方块搬到 x=800、v=0 释放（同一初条件）⇒ 采 2.5s 的 x(t) 与弹簧 cur(t) 逐点对比。
  ★修好后两臂应当**逐点一致**；修之前 B 臂的板被转了 90°（`R(2a)`），弹簧两端锚在宿主
    本地系里 ⇒ 拉力方向/力臂全变（用户：「拉力变得很小很小」）。

用法：`python _tmp_probe_scn_spring.py [index.html]` ⇒ 末行 `SPR_ALL_OK: True/False`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
GROUND_Y = 601.0

JS_BUILD = r"""
()=>{
  clearAll(); GRAV=2600;
  /* ★★地面线是 `groundY = round(H*0.8)`（**随视口变**）：录屏那台机 H=751 ⇒ groundY=601，
     本探针视口 1500x1000 ⇒ groundY=800。整套夹具必须按**产品自己算出的** groundY 平移 ——
     第一版写死 601，方块悬在半空一路掉到 y=694（落到竖墙下缘以下 ⇒ 还能从墙左边滑过去），
     于是「A/B 对拍」全是在比两块乱飞的方块。 */
  var GY=groundY,dy=GY-601;
  /* 固定板：世界点横着 260x18，再整体转 90° ⇒ 竖墙（与用户那块逐位同款） */
  var pb=mkBoundary([[496-130,529-9+dy],[496+130,529-9+dy],
                     [496+130,529+9+dy],[496-130,529+9+dy]],
                    {shape:'poly',closed:true});
  if(!pb)return {err:'plate'};
  Matter.Body.setAngle(pb.mb,Math.PI/2);pb.th=Math.PI/2;
  pb.fixed=true;Matter.Body.setStatic(pb.mb,true);Matter.Sleeping.set(pb.mb,false);
  /* 方块：69x44.5，落在**地面**上（底 = groundY - 墨半厚 22.25-2.325） */
  var cy=GY-22.25-2.325;
  var rb=mkBoundary([[649.5-34.5,cy-22.25],[649.5+34.5,cy-22.25],
                     [649.5+34.5,cy+22.25],[649.5-34.5,cy+22.25]],
                    {shape:'rect',closed:true});
  if(!rb)return {err:'rect'};
  rb.wFrict=0;if(typeof applyWFrict==='function')applyWFrict(rb);
  /* 弹簧：两端锚定（与产品「自动吸附」同一条写入口径） */
  var sp=makeSpring(505,575.5+dy,615,575.5+dy);
  sp.anc[0]={B:pb};springAnchorOffset(sp,0);
  sp.anc[1]={B:rb};springAnchorOffset(sp,1);
  refreshSpringGeom(sp);
  window.__P=pb;window.__R=rb;window.__S=sp;
  return {ok:true,GY:GY,cy:+cy.toFixed(2),cur:+sp.cur.toFixed(1),ks:sp.ks,len:sp.len,
          m:+rb.mb.mass.toFixed(4)};
}
"""

JS_SAVELOAD = r"""
()=>{
  var sv=scnSave('__probe_spring');
  if(!sv||!sv.ok)return {err:'save-failed'};
  var r=scnLoadScene(sv.id);
  if(!r||!r.ok)return {err:'load-failed:'+JSON.stringify(r)};
  var pb=null,rb=null,sp=null,i;
  for(i=0;i<bodies.length;i++){var B=bodies[i];
    if(!B||B.dead)continue;
    if(B.kind==='S'&&B.ks!=null&&!sp)sp=B;
    else if(B.kind==='W'&&B.wshape==='rect'&&!rb)rb=B;
    else if(B.kind==='W'&&B.wshape==='poly'&&!pb)pb=B;}
  if(!pb||!rb||!sp)return {err:'missing',has:[!!pb,!!rb,!!sp]};
  window.__P=pb;window.__R=rb;window.__S=sp;
  return {ok:true,cur:+sp.cur.toFixed(1),ks:sp.ks,len:sp.len,
          m:+rb.mb.mass.toFixed(4),
          plate:[+pb.x.toFixed(1),+pb.y.toFixed(1),+(pb.th||0).toFixed(4)]};
}
"""

JS_REST = r"""()=>({x:+__R.x.toFixed(2),y:+__R.y.toFixed(2),cur:+__S.cur.toFixed(2),
                    vx:+__R.mb.velocity.x.toFixed(2),sl:!!__R.mb.isSleeping})"""

JS_ONE = r"""()=>({t:performance.now(),x:+__R.x.toFixed(2),vx:+__R.mb.velocity.x.toFixed(1),
                    cur:+__S.cur.toFixed(2)})"""


def drag_and_record(pg, s, arm):
    """用**真鼠标**把方块从静止位置拖到 x=800 再松手（与用户录屏同款手势）：
       ★不能用 `Matter.Body.setPosition` 造初条件 —— 弹簧是 **XPBD 位置约束**，
         一帧就把方块投回自然长度（实测：设到 800、下一帧读回来只有 617），
         也就是「拖出来的形变」根本不成立。必须走真鼠标（拖拽是多帧位置驱动）。"""
    rest = pg.evaluate(JS_REST)
    # 方块右缘中点（世界）＝抓取点（W 体只在墨线上可抓）
    rb = pg.evaluate("()=>({x:__R.x,y:__R.y,hw:__R.hw,hh:__R.hh})")
    gx = rb["x"] + 34.5          # 方块半宽 34.5（外形尺寸）
    gy = rb["y"]
    pg.mouse.move(round(gx), round(gy))
    pg.wait_for_timeout(120)
    pg.mouse.down()
    pg.wait_for_timeout(60)
    for i in range(1, 13):       # 拖到 800（右缘 → 834）
        pg.mouse.move(round(gx + (834 - gx) * i / 12.0), round(gy))
        pg.wait_for_timeout(14)
    pg.wait_for_timeout(40)
    at_rel = pg.evaluate(JS_ONE)
    pg.mouse.up()
    seq = []
    t0 = None
    for _ in range(80):
        v = pg.evaluate(JS_ONE)
        if t0 is None:
            t0 = v["t"]
        seq.append(((v["t"] - t0), v["x"], v["vx"], v["cur"]))
        pg.wait_for_timeout(30)
    return rest, at_rel, seq


with Suite(viewport=(1500, 1000), html=HTML) as s:
    pg = s.page
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(s.url)
    pg.wait_for_function("typeof scnSave === 'function'", timeout=30000)
    pg.wait_for_timeout(600)

    arms = {}
    for arm in ("A", "B"):
        print("--- 臂 %s ---" % arm)
        print("  建:", pg.evaluate(JS_BUILD))
        pg.wait_for_timeout(500)
        if arm == "B":
            print("  读档:", pg.evaluate(JS_SAVELOAD))
            pg.wait_for_timeout(700)
        rest, at_rel, seq = drag_and_record(pg, s, arm)
        print("  静止态:", rest)
        print("  松手前:", at_rel)
        arms[arm] = seq

    print()
    print("=" * 82)
    print("【A/B 逐点对拍】同一初条件（方块置 x=800、v=0）释放后")
    print("    t(ms)     A.x      B.x    Δx  |  A.vx     B.vx   |  A.cur    B.cur   Δcur")
    A, B = arms["A"], arms["B"]
    step = max(1, min(len(A), len(B)) // 20)
    maxdx = 0.0
    for k in range(0, min(len(A), len(B)), step):
        ta, xa, va, ca = A[k]
        tb, xb, vb, cb = B[k]
        maxdx = max(maxdx, abs(xb - xa))
        print("  %7.0f %8.2f %8.2f %+6.2f | %7.1f %8.1f | %7.2f %8.2f %+7.2f"
              % (ta, xa, xb, xb - xa, va, vb, ca, cb, cb - ca))
    # 只看前 1.6s（之后可能触底/撞板，两端条件会放大微小差异）
    n0 = min(len(A), len(B), 55)
    dev = max(abs(B[k][1] - A[k][1]) for k in range(n0))
    print()
    print("  前 %.1fs 内两臂 x 的最大偏差 = %.2fpx（阈值 3px）" % (A[n0 - 1][0] / 1000.0, dev))
    print("pageerrors:", errs[:3])
    print("SPR_ALL_OK:", dev <= 3.0 and not errs)
