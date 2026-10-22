# -*- coding: utf-8 -*-
"""探针：**弹簧的「拉力」在存档→读档后有没有变**（用户报的正主）。

★为什么不用「逐点对拍轨迹」：松手那一瞬间差一两个渲染帧，相位就差一截，而系统几乎无阻尼
⇒ 两条曲线立刻分叉（实测松手态完全一致 x=799.50/cur=260.00，181ms 后却差 35px）。
**周期**才是相位无关的可观测量：T = 2π√(m/k_eff) ⇒ k 变小 ⇒ 周期变长，与起始相位无关。

做法：每次「轻拖 +30px → 松手 → 采 3s」，从 x(t) 的极值求**平均周期**与**峰峰幅度**：
  A1 / A2 = 现建场景**各跑一遍**（★噪声对照：两次 A 之间的差就是本仪器的分辨率）
  B       = 同一场景 `scnSave` → `scnLoadScene` 之后跑一遍
判据：|T_B − T_A| ≤ 2×|T_A1 − T_A2|（即读档臂的偏差不超过仪器噪声）。

用法：`python _tmp_probe_scn_period.py [index.html]` ⇒ 末行 `PER_ALL_OK: True/False`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

JS_BUILD = r"""
()=>{
  clearAll(); GRAV=2600;
  var GY=groundY,dy=GY-601;               /* ★地面线随视口变，整套夹具按它平移 */
  var pb=mkBoundary([[496-130,529-9+dy],[496+130,529-9+dy],
                     [496+130,529+9+dy],[496-130,529+9+dy]],{shape:'poly',closed:true});
  if(!pb)return {err:'plate'};
  Matter.Body.setAngle(pb.mb,Math.PI/2);pb.th=Math.PI/2;
  pb.fixed=true;Matter.Body.setStatic(pb.mb,true);Matter.Sleeping.set(pb.mb,false);
  var cy=GY-22.25-2.325;
  var rb=mkBoundary([[649.5-34.5,cy-22.25],[649.5+34.5,cy-22.25],
                     [649.5+34.5,cy+22.25],[649.5-34.5,cy+22.25]],{shape:'rect',closed:true});
  if(!rb)return {err:'rect'};
  rb.wFrict=0;if(typeof applyWFrict==='function')applyWFrict(rb);
  var sp=makeSpring(505,575.5+dy,615,575.5+dy);
  sp.anc[0]={B:pb};springAnchorOffset(sp,0);
  sp.anc[1]={B:rb};springAnchorOffset(sp,1);
  refreshSpringGeom(sp);
  window.__P=pb;window.__R=rb;window.__S=sp;
  return {ok:true,GY:GY,restX:+rb.x.toFixed(2),cur:+sp.cur.toFixed(1),ks:sp.ks,len:sp.len,
          m:+rb.mb.mass.toFixed(4)};
}
"""

JS_SAVELOAD = r"""
()=>{
  var sv=scnSave('__probe_period');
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
  return {ok:true,restX:+rb.x.toFixed(2),cur:+sp.cur.toFixed(1),ks:sp.ks,len:sp.len,
          m:+rb.mb.mass.toFixed(4)};
}
"""

JS_REST = r"""()=>({x:+__R.x.toFixed(2),y:+__R.y.toFixed(2),cur:+__S.cur.toFixed(2),
                    vx:+__R.mb.velocity.x.toFixed(2),sl:!!__R.mb.isSleeping})"""

JS_ONE = r"""()=>({t:performance.now(),x:+__R.x.toFixed(2),cur:+__S.cur.toFixed(2)})"""


def run_arm(pg, tag):
    """轻拖 +30px → 松手 → 采 3s"""
    rest = pg.evaluate(JS_REST)
    gx = rest["x"] + 34.5
    gy = rest["y"]
    pg.mouse.move(round(gx), round(gy))
    pg.wait_for_timeout(150)
    pg.mouse.down()
    pg.wait_for_timeout(80)
    for i in range(1, 11):                     # 拖 +30px（缓，避免甩出速度）
        pg.mouse.move(round(gx + 30 * i / 10.0), round(gy))
        pg.wait_for_timeout(18)
    pg.wait_for_timeout(120)                   # 停一下，让速度落回 0（纯位移释放）
    before = pg.evaluate(JS_REST)
    pg.mouse.up()
    seq = []
    t0 = None
    for _ in range(110):
        v = pg.evaluate(JS_ONE)
        if t0 is None:
            t0 = v["t"]
        seq.append(((v["t"] - t0) / 1000.0, v["x"]))
        pg.wait_for_timeout(28)
    return rest, before, seq


def extrema(seq):
    xs = [p[1] for p in seq]
    ex = []
    for k in range(2, len(seq) - 2):
        if (xs[k] - xs[k - 1]) > 0 and (xs[k + 1] - xs[k]) <= 0:
            ex.append(("max", seq[k][0], xs[k]))
        if (xs[k] - xs[k - 1]) < 0 and (xs[k + 1] - xs[k]) >= 0:
            ex.append(("min", seq[k][0], xs[k]))
    return ex


def stats(seq):
    ex = extrema(seq)
    # 相邻同类极值的时间差 = 一个整周期
    per = []
    for i in range(2, len(ex)):
        if ex[i][0] == ex[i - 2][0]:
            per.append(ex[i][1] - ex[i - 2][1])
    amp = [abs(e[2] - 649.5) for e in ex]
    return {"ex": ex, "periods": per, "amp": amp,
            "T": (sum(per) / len(per)) if per else None,
            "ampFirst": amp[0] if amp else None, "ampLast": amp[-1] if amp else None}


with Suite(viewport=(1500, 1000), html=HTML) as s:
    pg = s.page
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(s.url)
    pg.wait_for_function("typeof scnSave === 'function'", timeout=30000)
    pg.wait_for_timeout(600)

    out = {}
    for tag in ("A1", "A2", "B"):
        print("=== 臂 %s ===" % tag)
        print("  建:", pg.evaluate(JS_BUILD))
        pg.wait_for_timeout(500)
        if tag == "B":
            print("  读档:", pg.evaluate(JS_SAVELOAD))
            pg.wait_for_timeout(700)
        rest, before, seq = run_arm(pg, tag)
        st = stats(seq)
        out[tag] = st
        print("  松手态: %s" % before)
        print("  极值(类型, t, x): %s" % [(e[0], round(e[1], 2), round(e[2], 1)) for e in st["ex"]][:12])
        print("  周期样本(ms): %s" % [round(p * 1000) for p in st["periods"]][:8])
        print("  平均周期 T = %s ms   幅度 首/末 = %s/%s px"
              % (round(st["T"] * 1000) if st["T"] else None,
                 round(st["ampFirst"], 1) if st["ampFirst"] else None,
                 round(st["ampLast"], 1) if st["ampLast"] else None))
        print()

    print("=" * 78)
    ta1, ta2, tb = out["A1"]["T"], out["A2"]["T"], out["B"]["T"]
    if None in (ta1, ta2, tb):
        print("★周期没测到，看上面的极值列表")
        print("PER_ALL_OK: False")
    else:
        noise = abs(ta2 - ta1)
        dev = abs(tb - ta1)
        print("T(A1)=%.0fms  T(A2)=%.0fms  T(B)=%.0fms" % (ta1 * 1000, ta2 * 1000, tb * 1000))
        print("仪器噪声 |T_A2−T_A1| = %.0fms ；读档偏差 |T_B−T_A1| = %.0fms" % (noise * 1000, dev * 1000))
        print("判据：读档偏差 ≤ 2×噪声（%.0fms）" % (2 * noise * 1000))
        print("PER_ALL_OK:", dev <= 2 * max(noise, 0.008) and not errs)
    print("pageerrors:", errs[:3])
