# -*- coding: utf-8 -*-
"""R77 诊断（挡板机制定位）：把「每次触底到底改了什么」逐项记账（只打印数据，不改产品）。

`_diag_r77_ab.py` 已用 A/B 证明：P2（len=60，内侧转折点落进挡板）比值 0.3041，
P3（len=200，同能量同劲度，内侧转折点 64.65 > minLen=24）比值 0.9905，P1 比值 0.9914。
⇒ 损失**只由挡板引起**，与弹力通道/积分器无关。

本诊断回答「挡板里哪一步吃掉了能量」：包装 Matter.Body.setVelocity / setPosition，
把每一处速度/位置改写（含改写前后值）都记下来，再用同一套能量口径逐帧对账
    ΔE(实测)  ≟  Σ ΔKE(每一处速度改写)   [位置改写单独看 ΔPE]
对得上 ⇒ 记账口径没问题，直接看是哪一处改写的 ΔKE 为负且量大。

**单位口径（踩过坑，写清楚）**：Matter 存的 velocity 与本工程约定 px/s 的关系是
    v_px/s = v_stored × 60   ⇒   KE_rel = ½μ·v_px/s² = 0.25·(60·v_stored)² = 900·v_stored²
    KE_tot = ½m(vA²+vB²) = ½·3600(vA_st²+vB_st²) = 1800(vA_st²+vB_st²)
两者一致（当 COM 速度为 0 时）。本脚本统一用 **v_stored 口径的能量**：E_st = E_real/3600，
    E_st = 0.25·vrel_st² + PE/3600，  ΔKE_st = 0.5·Δ(vA_st² + vB_st²)
这样 ΔE 与 ΣΔKE 可直接相加对账。

夹具：与 `_diag_r77_ab.py` 的 P2 段完全相同（GRAV=0 / damp=0 / frictionAir=0，
两个 60×60 方块 + len=60 弹簧，复位锚距 195.35），跑 600 帧（10s）。

跑法：D:/python3.12.1/python.exe _diag_r77_wall.py [index.html]
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html").replace("\\", "/")
VW, VH = 1400, 900

SETUP = r"""()=>{
  if(!window.__inst){
    window.__mu={v:[],p:[],f:0};
    var oSV=Matter.Body.setVelocity, oSP=Matter.Body.setPosition;
    Matter.Body.setVelocity=function(b,v){
      var p=b.velocity||{x:0,y:0};
      var r=oSV.apply(this,arguments);
      window.__mu.v.push([window.__mu.f,b._t81||b.id,
                          (b.velocity.x||0)-(p.x||0),(b.velocity.y||0)-(p.y||0),
                          p.x||0,p.y||0,b.velocity.x||0,b.velocity.y||0]);
      return r;
    };
    Matter.Body.setPosition=function(b,pos,uv){
      var px=b.position.x, py=b.position.y;
      var r=oSP.apply(this,arguments);
      window.__mu.p.push([window.__mu.f,b._t81||b.id,pos.x-px,pos.y-py,uv?1:0]);
      return r;
    };
    window.__inst=true;
  }
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  function rect(x,y,w,h){
    var p=[[x-w/2,y-h/2],[x+w/2,y-h/2],[x+w/2,y+h/2],[x-w/2,y+h/2]];
    return mkBoundary(p,{shape:'rect',closed:true});
  }
  wipe();
  GRAV=0; if(typeof MW!=='undefined'&&MW)MW.engine.gravity.y=0;
  var AX=300, BX=560, AY=300;
  var A=rect(AX,AY,60,60), B2=rect(BX,AY,60,60);
  A.mb._t81='A'; B2.mb._t81='B';
  var S=makeSpring(330,300,530,300);
  springTryAnchor(S);
  Matter.Body.setVelocity(A.mb,{x:0,y:0}); Matter.Body.setVelocity(B2.mb,{x:0,y:0});
  S.damp=0; springSetLen(S,60);
  window.__w={A:A,B2:B2,S:S,AX:AX,AY:AY,frames:0,skip:0,done:false,samples:[],PH:600};
  var st=window.__w;
  function sample(){
    st.frames++; window.__mu.f=st.frames;
    var skipThis=(st.skip>0); if(st.skip>0)st.skip--;
    if(st.frames===2){
      Matter.Body.setPosition(A.mb,{x:AX,y:AY});  Matter.Body.setAngle(A.mb,0);
      Matter.Body.setPosition(B2.mb,{x:AX+260,y:AY}); Matter.Body.setAngle(B2.mb,0);
      Matter.Body.setVelocity(A.mb,{x:0,y:0});    Matter.Body.setAngularVelocity(A.mb,0);
      Matter.Body.setVelocity(B2.mb,{x:0,y:0});   Matter.Body.setAngularVelocity(B2.mb,0);
      Matter.Sleeping.set(A.mb,false); Matter.Sleeping.set(B2.mb,false);
      st.skip=1; skipThis=true;
    }
    if(!skipThis&&st.frames>4){
      var p0=S.anc[0]?springAnchoredWorld(S,0):S.e0;
      var p1=S.anc[1]?springAnchoredWorld(S,1):S.e1;
      var dx=p1.x-p0.x, dy=p1.y-p0.y, d=Math.hypot(dx,dy)||1e-6;
      var ux=dx/d, uy=dy/d;
      var av=A.mb.velocity||{x:0,y:0}, bv=B2.mb.velocity||{x:0,y:0};
      var minLen=Math.max(8,S.len*0.12), de=Math.max(d,minLen);
      var vrel=(bv.x-av.x)*ux+(bv.y-av.y)*uy;
      if(st.samples.length<4000)
        st.samples.push([st.frames,+d.toFixed(3),+ux.toFixed(4),
                         +av.x.toFixed(5),+av.y.toFixed(5),+bv.x.toFixed(5),+bv.y.toFixed(5),
                         +vrel.toFixed(5),+de.toFixed(3),
                         A.mb.isSleeping?1:0,B2.mb.isSleeping?1:0]);
    }
    if(st.frames<st.PH)requestAnimationFrame(sample); else st.done=true;
  }
  requestAnimationFrame(sample);
  return {ks:S.ks,len:S.len,minLen:Math.max(8,S.len*0.12),PH:st.PH,
          air:[A.mb.frictionAir,B2.mb.frictionAir],
          grp:[A.mb.collisionFilter.group,B2.mb.collisionFilter.group]};
}"""

READ = r"""()=>{var st=window.__w;return {frames:st.frames,done:!!st.done,
        samples:st.samples,vs:window.__mu.v,ps:window.__mu.p};}"""

KS, LEN, MINLEN = 50.0, 60.0, 8.0


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(800)
        st = pg.evaluate(SETUP)
        print("夹具: ks=%s len=%s minLen=%s PH=%s air=%s grp=%s"
              % (st["ks"], st["len"], st["minLen"], st["PH"], st["air"], st["grp"]))
        for _ in range(80):
            pg.wait_for_timeout(300)
            r = pg.evaluate(READ)
            if r["done"]:
                break
        r = pg.evaluate(READ)
        sm, vs, ps = r["samples"], r["vs"], r["ps"]
        print("采样 %d 帧；速度改写 %d 次；位置改写 %d 次（其中传送语义 %d 次）"
              % (len(sm), len(vs), len(ps), sum(1 for x in ps if x[4])))

        byf = {}
        for rec in vs:
            byf.setdefault(rec[0], []).append(rec)
        pf = {}
        for rec in ps:
            pf.setdefault(rec[0], []).append(rec)

        # 采样滞后一帧（见脚本尾注：物理回调先注册、采样器后注册 ⇒ 同帧内物理先跑）
        rows = []
        for s in sm:
            fr, d, ux, avx, avy, bvx, bvy, vrel, de, slA, slB = s
            PE = 0.5 * KS * (de - LEN) ** 2
            E = 0.25 * vrel * vrel + PE / 3600.0
            dKE = 0.0
            muts = byf.get(fr - 1, [])
            for rec in muts:
                pvx, pvy, nvx, nvy = rec[4], rec[5], rec[6], rec[7]
                dKE += 0.5 * ((nvx * nvx + nvy * nvy) - (pvx * pvx + pvy * pvy))
            rows.append({"fr": fr, "d": d, "de": de, "vrel": vrel, "PE": PE,
                         "E": E, "dKE": dKE, "muts": muts,
                         "pfile": pf.get(fr - 1, []), "sl": slA or slB})

        # ---------------- 逐帧对账（挡板附近）----------------
        print("\n=== 逐帧对账（E/Δ 单位 = v_stored 口径；1 单位 = 3600 px/s 口径）===")
        print("   帧  |    d   |  dEff  |  vrel  |     E    | ΔE实测 | ΣΔKE  | 残差  | 位置改写 | 标")
        prev = None
        shown = 0
        for i, x in enumerate(rows):
            dE = (x["E"] - prev["E"]) if prev else 0.0
            mark = "WALL" if x["d"] <= 9.0 else ""
            if not mark and prev and prev["vrel"] * x["vrel"] < 0:
                mark = "flip"
            near = mark or (i + 1 < len(rows) and rows[i + 1]["d"] <= 9.0) or \
                   (i >= 1 and rows[i - 1]["d"] <= 9.0)
            if near and shown < 80:
                pdesc = ",".join("%s%+.2f" % (q[1], q[2]) for q in x["pfile"]) or "-"
                print("  %5d | %6.2f | %6.2f | %6.2f | %8.2f | %+7.2f | %+7.2f | %+6.2f | %-14s | %s"
                      % (x["fr"], x["d"], x["de"], x["vrel"], x["E"], dE, x["dKE"],
                         dE - x["dKE"], pdesc[:14], mark))
                shown += 1
            prev = x

        # ---------------- 守恒性总结 ----------------
        tot_meas = rows[-1]["E"] - rows[0]["E"]
        tot_ke = sum(x["dKE"] for x in rows)
        tot_pe = sum(x["PE"] / 3600.0 for x in rows)
        tot_pe_delta = (rows[-1]["PE"] - rows[0]["PE"]) / 3600.0
        print("\n=== 全程（%d→%d 帧）===" % (rows[0]["fr"], rows[-1]["fr"]))
        print("  ΔE 实测            = %+.3f" % tot_meas)
        print("  Σ ΔKE(全部速度改写) = %+.3f   （弹力通道 + 挡板反射）" % tot_ke)
        print("  ΔPE(d 变化)         = %+.3f" % tot_pe_delta)
        print("  ΣΔKE + ΔPE         = %+.3f   ⇒ 与 ΔE 实测之差 = %+.3f"
              % (tot_ke + tot_pe_delta, tot_meas - (tot_ke + tot_pe_delta)))

        print("\n=== 每 60 帧 E 平均 + 睡着帧 ===")
        for k in range(len(rows) // 60 + 1):
            w = [x for x in rows if k * 60 < x["fr"] <= (k + 1) * 60]
            if not w:
                continue
            es = [x["E"] for x in w]
            print("  第%2d秒 | 平均 %9.2f | 最大 %9.2f | d [%.1f, %.1f] | 睡着帧 %d"
                  % (k, sum(es) / len(es), max(es), min(x["d"] for x in w),
                     max(x["d"] for x in w), sum(x["sl"] for x in w)))

        # ---------------- 每次触底的撞入/弹出峰值 ----------------
        print("\n=== 每次触底的「撞入峰值 / 弹出峰值」（|vrel| stored 口径；比值 = 表观 e）===")
        pk = []
        for i in range(1, len(rows) - 1):
            if rows[i]["d"] <= 11.0:
                lo = max(0, i - 40); hi = min(len(rows), i + 40)
                vin = max(abs(rows[j]["vrel"]) for j in range(lo, i + 1))
                vout = max(abs(rows[j]["vrel"]) for j in range(i, hi))
                if not pk or rows[i]["fr"] - pk[-1][0] > 12:
                    pk.append((rows[i]["fr"], rows[i]["d"], vin, vout))
        print("     帧  |   d    | 撞入峰值 | 弹出峰值 |  比值")
        for f, d, vi, vo in pk[:14]:
            print("   %5d | %6.2f | %8.2f | %8.2f | %.4f" % (f, d, vi, vo, vo / vi if vi else 0))

        # ---------------- 原始时间线：把 ±4 帧内每一处改写按发生顺序打出来 ----------------
        print("\n=== 原始时间线（frame 62..70；改写按发生顺序；tag = 采样器上一次 tick）===")
        for fr in range(62, 71):
            s = next((x for x in rows if x["fr"] == fr), None)
            if s:
                print("  [样本 %d] d=%7.3f dEff=%6.3f vrel=%+8.4f E=%8.3f"
                      % (fr, s["d"], s["de"], s["vrel"], s["E"]))
            ev = []
            for tag in (fr - 1, fr, fr + 1):
                for rec in byf.get(tag, []):
                    ev.append(("V", tag, rec))
                for rec in pf.get(tag, []):
                    ev.append(("P", tag, rec))
            for kind, tag, rec in ev:
                if kind == "V":
                    print("        V tag=%d %s  Δ=(%+.4f,%+.4f)  前=(%.4f,%.4f) 后=(%.4f,%.4f)"
                          % (tag, rec[1], rec[2], rec[3], rec[4], rec[5], rec[6], rec[7]))
                else:
                    print("        P tag=%d %s  Δ=(%+.3f,%+.3f) %s"
                          % (tag, rec[1], rec[2], rec[3], "传送" if rec[4] else "平移"))

        print("\n=== 位置改写统计（按来源体/语义）===")
        kinds = {}
        for rec in ps:
            k = ("传送" if rec[4] else "平移") + "/" + str(rec[1])
            kinds[k] = kinds.get(k, 0) + 1
        for k in sorted(kinds):
            print("  %-14s %d 次" % (k, kinds[k]))
        print("\n=== 速度改写量级分布（|Δv| stored，看有几档）===")
        mags = sorted(abs(rec[2]) + abs(rec[3]) for rec in vs)
        if mags:
            print("  次数=%d  中位=%.4f  p90=%.4f  max=%.4f"
                  % (len(mags), mags[len(mags) // 2], mags[int(len(mags) * 0.9)], mags[-1]))
            buckets = {}
            for m in mags:
                b = "%.0e" % (10 ** int(__import__("math").floor(__import__("math").log10(max(m, 1e-9)))))
                buckets[b] = buckets.get(b, 0) + 1
            for b in sorted(buckets):
                print("    %s : %d 次" % (b, buckets[b]))
        print("\nPAGEERRORS:", errs)
        br.close()


if __name__ == "__main__":
    main()
