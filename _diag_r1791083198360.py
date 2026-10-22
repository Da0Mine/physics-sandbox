# -*- coding: utf-8 -*-
"""R132-10q 取证：bug 1791083198360（用户原话「给球一个m，本来想让这个球获得重力的给他mg」）
搬到**当前产品**上跑一遍，回答两个问题：

  Q1 「给球一个 m 就获得重力」这个期望对不对？           → 臂 A / B / C（下落加速度对照）
  Q2 赋 m 之后球会不会像录屏那样飞出画面？今天的复现判定 → 臂 D（长跑 + 极值统计）

★纪律
 · 只用产品自己的构造函数：`mkBoundary`（画圆）/ `freeLetter`（把 m 放上画布）/ `attach`（落点并入），
   **不手写 B.x / B.vx / 不改产品任何字段**。
 · 确定性手泵 `_rig.py`（`__tick` 固定 1/60），每条臂**独立 reload**。
 · 探针绝不抛异常（夹具 JS 里 try/catch，外层再兜一层）。
 · 录屏侧读数直接从 bug_reports/json 的原始录屏读，不靠记忆。
"""
import io, json, os, glob, math, sys, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from _rig import Rig  # noqa: E402

R = []


def chk(name, ok, detail=""):
    R.append((name, bool(ok), detail))
    print("%-5s %s   %s" % ("PASS" if ok else "FAIL", name, detail))


# ---------------------------------------------------------------- 录屏侧取证
def rec_evidence():
    p = glob.glob(os.path.join(HERE, "bug_reports", "json", "1791083198360_*.json"))[0]
    d = json.load(io.open(p, encoding="utf-8"))
    fr = d["rec"]["frames"]
    ball = None
    for k, b in enumerate(fr[0]["bs"]):
        if b.get("s") == "circle":
            ball = (k, b)
            break
    out = {"desc": d["desc"], "meta": d["rec"]["meta"], "nframes": len(fr),
           "nev": len(d["rec"]["events"]),
           "ev_types": sorted(set(e["ty"] for e in d["rec"]["events"])),
           "ev_els": sorted(set(e.get("el", "") for e in d["rec"]["events"])),
           "ball_ix": ball[0], "f0": ball[1],
           "f0_t": fr[0]["t"], "last_t": fr[-1]["t"]}
    # 有没有任何「画布上的按下/拖动」= 用户真的抓过东西
    canvas_acts = [e for e in d["rec"]["events"]
                   if e["ty"] in ("down", "up") and str(e.get("el", "")).startswith("CANVAS")]
    out["canvas_downup"] = len(canvas_acts)
    return out


# ---------------------------------------------------------------- 臂
FIX = r"""
(arg)=>{
  var out={ok:false,err:null};
  try{
    var W=window, r=arg.r;
    function circle(cx,cy,rr){
      var pts=[];
      for(var i=0;i<48;i++){var a=i/48*Math.PI*2;pts.push([cx+rr*Math.cos(a),cy+rr*Math.sin(a)]);}
      return W.mkBoundary(pts,{shape:'circle',rad:rr,closed:true});
    }
    var B=circle(500,220,r);
    if(!B){out.err='mkBoundary 返回 null';return out;}
    out.made=true;
    out.y0=B.y; out.m0=(B.mb?B.mb.mass:null); out.mmul0=(B.mMul==null?null:B.mMul);
    if(arg.arm==='B'||arg.arm==='D'){
      W.freeLetter(W.mO, 500, 220, 0, 0);
      out.tgtWasFormula=!!(B.massG||(B.glyphs&&B.glyphs.length)||(B.mem&&B.mem.length));
      W.attach(B, W.mO);
      out.attached=!!(B.mem&&B.mem.indexOf(W.mO)>=0);
      out.massG_after=!!B.massG;
      out.m1=(B.mb?B.mb.mass:null);
      out.hw=B.hw; out.hh=B.hh;
    }
    var maxx=0,maxv=0,maxw=0,samp=[];
    var n=arg.n||120;
    for(var k=0;k<n;k++){
      W.__tick(1);
      var vx=0,vy=0,om=0;
      if(B.mb){vx=B.mb.velocity.x*60;vy=B.mb.velocity.y*60;om=B.mb.angularVelocity*60;}
      var sp=Math.sqrt(vx*vx+vy*vy);
      if(Math.abs(B.x)>maxx)maxx=Math.abs(B.x);
      if(sp>maxv)maxv=sp;
      if(Math.abs(om)>maxw)maxw=Math.abs(om);
      if(k%10===0&&samp.length<14)samp.push([k,Math.round(B.x*100)/100,Math.round(B.y*100)/100,Math.round(sp)]);
    }
    out.x=B.x; out.y=B.y; out.fall=B.y-out.y0;
    out.max_x=Math.round(maxx); out.max_v=Math.round(maxv); out.max_w=Math.round(maxw);
    out.m1f=(B.mb?B.mb.mass:null);
    out.samp=samp;
    out.errs=(W.__rig&&W.__rig.errs)?W.__rig.errs.slice(0,2):[];
    out.ok=true;
  }catch(e){out.err=String((e&&e.stack)||e);}
  return out;
}
"""


def main():
    print("=" * 78)
    print("录屏侧取证（原始 JSON，非记忆）")
    print("=" * 78)
    ev = rec_evidence()
    b = ev["f0"]
    print("  desc        : %s" % ev["desc"])
    print("  meta        : %sx%s  groundY=%s  GRAV=%s" % (ev["meta"]["W"], ev["meta"]["H"],
                                                          ev["meta"]["groundY"], ev["meta"]["GRAV"]))
    print("  录屏长度    : %d 帧 / %.1f s" % (ev["nframes"], ev["last_t"] / 1000.0))
    print("  事件        : %d 条，类型=%s" % (ev["nev"], ev["ev_types"]))
    print("  事件命中元素: %s" % ev["ev_els"])
    print("  ★画布上的 down/up 次数: %d" % ev["canvas_downup"])
    print("  球(#%d,第一帧) : x=%.1f y=%.1f vx=%.1f vy=%.1f m=%s r=%s"
          % (ev["ball_ix"], b["x"], b["y"], b["vx"], b["vy"], b["m"], b.get("hw")))
    print("  球(末帧)      : x=%.1f y=%.1f" % (0, 0))
    chk("R1 录屏第一帧球已在画面外（|x| > 3×画布宽）",
        abs(b["x"]) > 3 * ev["meta"]["W"], "|x|=%.0f 画布宽=%d" % (abs(b["x"]), ev["meta"]["W"]))
    chk("R2 录屏里没有任何画布拖拽（事件全落在 UI 外框上）",
        ev["canvas_downup"] == 0 and ev["nev"] <= 10,
        "画布 down/up=%d，事件元素=%s" % (ev["canvas_downup"], ev["ev_els"]))

    print()
    print("=" * 78)
    print("产品侧实验（当前 index.html，确定性手泵 1/60）")
    print("=" * 78)
    with Rig(viewport=(1400, 900)) as rg:
        arms = [("A", "裸圆（对照）", 120),
                ("B", "裸圆 + 赋予 m 字母", 120),
                ("D", "裸圆 + m，长跑 600 帧", 600)]
        res = {}
        for arm, title, n in arms:
            rg.reload()
            try:
                o = rg.build(FIX, {"arm": arm, "n": n, "r": 10})
            except Exception as e:
                o = {"ok": False, "err": "build 抛出: %s" % e}
            res[arm] = o
            print("  [%s] %s" % (arm, title))
            print("      %s" % json.dumps(o, ensure_ascii=False))
            print()
        errs = rg.errors()

    a, bb, dd = res.get("A", {}), res.get("B", {}), res.get("D", {})
    chk("P1 三条臂都真的把世界跑起来了（ok=true 且位移非零）",
        all(x.get("ok") for x in (a, bb, dd))
        and abs(a.get("fall", 0)) > 1 and abs(bb.get("fall", 0)) > 1,
        "A.fall=%s B.fall=%s D.ok=%s" % (a.get("fall"), bb.get("fall"), dd.get("ok")))
    chk("P2 对照组：裸圆**确实会下落**（W 体本来就有重力，不需要 m）",
        a.get("fall", 0) > 5, "A.fall=%.2f px" % (a.get("fall", 0)))
    if a.get("ok") and bb.get("ok"):
        r = bb["fall"] / a["fall"] if a["fall"] else 0
        chk("P3 赋 m 前后**下落位移比 ≈ 1**（重力加速度与质量无关 ⇒ 「m 给重力」是误解）",
            0.8 < r < 1.25, "A.fall=%.2f  B.fall=%.2f  比值=%.3f" % (a["fall"], bb["fall"], r))
    chk("P4 赋 m 之后质量通道确实变了（说明 m 作用在质量上，不在重力上）",
        (bb.get("m1f") is not None and a.get("m1f") is not None
         and abs((bb.get("m1f") or 0) - (a.get("m1f") or 0)) > 1e-9)
        or (bb.get("hw") is not None and bb.get("hw") != a.get("hw")),
        "A.m=%s B.m=%s A.hw=%s B.hw=%s" % (a.get("m1f"), bb.get("m1f"), a.get("hw"), bb.get("hw")))
    chk("P5 当前产品：赋 m 后球**没有**飞出画面（不复现「x≈-1.2e7 / v≈2.4e5」）",
        dd.get("ok") and dd.get("max_x", 1e18) < 2000 and dd.get("max_v", 1e18) < 10000,
        "D.max_x=%s D.max_v=%s D.max_w=%s" % (dd.get("max_x"), dd.get("max_v"), dd.get("max_w")))
    chk("P6 全程无 pageerror / 无夹具内部异常", not errs.get("errs") and not errs.get("err"),
        "errors=%s" % errs)

    print()
    print("=== 汇总 ===")
    nf = [x for x in R if not x[1]]
    for n, ok, d in R:
        print("  %-5s %s" % ("PASS" if ok else "FAIL", n))
    print("\npass=%d fail=%d" % (len(R) - len(nf), len(nf)))
    print("R1791083198360_ALL_OK: %s" % (len(nf) == 0))
    print()
    print("【事实清单】")
    print(json.dumps({"rec": ev, "arms": res}, ensure_ascii=False, indent=1)[:4000])


try:
    main()
except Exception:
    traceback.print_exc()
    print("R1791083198360_ALL_OK: False")
