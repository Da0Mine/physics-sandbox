# -*- coding: utf-8 -*-
"""R88⑤ 诊断（改码后）：大 k 的静置状态到底是「稳住了」还是「在极限环里抖」。

为什么必须量：`_diag_r85a_springk.py` 的 A 组只读**一次** `S.cur`。改码后 k=50000 那一次读到
Δ = −10.169px（压缩 10px）—— 这在静力学上**不可能**是平衡态：k·Δ = −508500 是斥力，与重力同向，
球只会继续往下掉。所以唯一的解释是球根本没停，读数落在极限环的某一相上。
单点读数无法区分「平衡在 −10px」与「在 ±A 之间振铃」⇒ 必须逐帧采样看分布。

同时给出判据的**物理上限**：显式积分（Matter 的 symplectic Euler）对 ω·dt_frame 的稳定边界是 2，
本页子步/帧的 dt 决定了一个「这台机器能表示的最大刚度」。k=50000、m=1 时 ω=223.6 rad/s，
若 dt_frame=1/60 ⇒ ω·dt=3.73 > 2 ⇒ **无条件不稳定**（与夹子无关，是积分器本身的边界）。
本诊断把这条边界量出来，用来决定「要不要给有效 k 设一个由 dt 反推的上限」。

用法： D:/python3.12.1/python.exe _diag_r88b_springk_stab.py [index.html]
"""
import sys

from _harness import Suite

KS = [50, 500, 5000, 50000]

FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  var cx=cfg.cx,ay=150.0,by=500.0,rb=20;
  var ha=10;
  var anc=mkBoundary([[cx-ha,ay-ha],[cx+ha,ay-ha],[cx+ha,ay+ha],[cx-ha,ay+ha]],
                     {shape:'poly',closed:true});
  anc.fixed=true;Matter.Body.setStatic(anc.mb,true);
  var bp=[],k,a;
  for(k=0;k<40;k++){a=k/40*6.2832;bp.push([cx+Math.cos(a)*rb,by+Math.sin(a)*rb]);}
  var ball=mkBoundary(bp,{shape:'circle',rad:rb,closed:true});
  var S=makeSpring(cx,ay,cx,by);
  S.anc[0]={B:anc};springAnchorOffset(S,0);
  S.anc[1]={B:ball};springAnchorOffset(S,1);
  applyParam(S,PARAM_DEFS.sk,cfg.ks);
  refreshSpringGeom(S);
  window.__S=S;window.__ball=ball;window.__anc=anc;
  return {ks:S.ks,len:S.len,GRAV:GRAV,mjs:(ball.mass!=null?ball.mass:null),
          mbm:ball.mb.mass,cur:S.cur,damp:springDamp(S)};
}"""

# 静置后**逐帧**采 (cur−len)：分布形状才是判据（min/max/mean/std + 过零次数）。
# ⚠ 必须走 rAF：忙等 for 循环会把主线程占满，stepPhysics 一帧都不跑，采到的是一条直线
#   （这正是「单点读数」之外最容易犯的第二个仪器错）。
SAMPLE = r"""()=>{
  var S=window.__S,d=[],nf=0;
  return new Promise(function(res){
    function loop(){
      d.push(S.cur-S.len);nf++;
      if(nf<90)requestAnimationFrame(loop);else{
        var mn=1e9,mx=-1e9,sum=0,cross=0,prev=null,i;
        for(i=0;i<d.length;i++){
          if(d[i]<mn)mn=d[i];if(d[i]>mx)mx=d[i];sum+=d[i];
          if(prev!==null&&((prev<0&&d[i]>=0)||(prev>=0&&d[i]<0)))cross++;
          prev=d[i];
        }
        var mean=sum/d.length,va=0;
        for(i=0;i<d.length;i++){var e=d[i]-mean;va+=e*e;}
        va/=d.length;
        res({n:d.length,min:mn,max:mx,mean:mean,std:Math.sqrt(va),
             pp:mx-mn,cross:cross,ks:S.ks,cur:S.cur,len:S.len,
             ballY:window.__ball.y,ancY:window.__anc.y,D:springDamp(S)});
      }
    }
    requestAnimationFrame(loop);
  });
}"""

# 由 dt 反推的稳定边界：ω·dt ≤ 2  ⇒  k_max = m·(2/dt)²（JS 口径 m=1，dt = 帧长）
BOUND = r"""()=>{
  var probes=[];
  for(var f of [60,120,240]){
    var dt=1/f;probes.push({hz:f,dt:dt,kMax:(2/dt)*(2/dt)});
  }
  return {probes:probes,GRAV:GRAV,ksdef:SPR_KS_DEF,fmax:springFMax(SPR_KS_DEF),
          fmax5k:springFMax(50000),gain5k:springAccGain(50000),
          gain500:springAccGain(500),gain50:springAccGain(50)};}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 104)
        print("R88⑤ 大 k 静置状态稳定性诊断（逐帧采样，不是单点读数）  基线 = %s" % html)
        print("=" * 104)

        print("\n【0】由积分器稳定边界反推的「本机可表示刚度」上限（ω·dt ≤ 2 ⇒ k_max = m(2/dt)²，m=1）")
        pg.goto(s.url); pg.wait_for_timeout(500)
        b = pg.evaluate(BOUND)
        for p in b["probes"]:
            print("    帧率 %3dHz  dt=%.5fs  →  k_max = %10.0f   （用户可输入到 1e6，滑块到 100）"
                  % (p["hz"], p["dt"], p["kMax"]))
        print("    缩放核对：springFMax(50)=%.0f  springFMax(50000)=%.0f  "
              "gain: k=50→%.2f  k=500→%.2f  k=50000→%.2f"
              % (b["fmax"], b["fmax5k"], b["gain50"], b["gain500"], b["gain5k"]))

        print("\n【1】静置 3s 后逐帧采 (cur − len)，600ms 窗口（理论 mg/k = 2600/k）")
        print("  %7s %10s %10s %10s %10s %10s %6s   %s"
              % ("k", "理论Δ", "min", "max", "mean", "峰峰", "过零", "判定"))
        rows = {}
        for ks in KS:
            pg.goto(s.url); pg.wait_for_timeout(600)
            st = pg.evaluate(FIX, {"ks": ks, "cx": 700})
            if "err" in st:
                print("  %7d 夹具失败: %s" % (ks, st)); continue
            pg.wait_for_timeout(3000)
            q = pg.evaluate(SAMPLE)
            rows[ks] = q
            th = 2600.0 / ks
            verdict = "稳" if q["pp"] < 1.0 else ("小振铃" if q["pp"] < 8 else "**极限环**")
            print("  %7d %10.3f %10.3f %10.3f %10.3f %10.3f %6d   %s   (D=%.1f)"
                  % (ks, th, q["min"], q["max"], q["mean"], q["pp"], q["cross"], verdict, q["D"]))
            sys.stdout.flush()

        print("\n【2】判据")
        if 50 in rows:
            s.chk("1a k=50（默认）静置稳定（峰峰 < 1px）", rows[50]["pp"] < 1.0,
                  "pp=%.3f" % rows[50]["pp"])
            s.chk("1b k=50 静伸长达标（|mean − 52| < 3px，理论 mg/k）",
                  abs(rows[50]["mean"] - 52.0) < 3.0, "mean=%.3f" % rows[50]["mean"])
        if 500 in rows:
            s.chk("2a k=500 静伸长达标（|mean − 5.2| < 1.5px）",
                  abs(rows[500]["mean"] - 5.2) < 1.5, "mean=%.3f" % rows[500]["mean"])
            s.chk("2b k=500 静置稳定（峰峰 < 2px）", rows[500]["pp"] < 2.0,
                  "pp=%.3f" % rows[500]["pp"])
        if 5000 in rows:
            s.chk("3a k=5000 静伸长达标（|mean − 0.52| < 0.5px）",
                  abs(rows[5000]["mean"] - 0.52) < 0.5, "mean=%.3f" % rows[5000]["mean"])
        if 50000 in rows:
            s.chk("4a k=50000 静伸长不应出现**压缩**（mean > −1px）",
                  rows[50000]["mean"] > -1.0, "mean=%.3f pp=%.3f" % (rows[50000]["mean"], rows[50000]["pp"]))

        print("\n【3】无 JS 异常")
        s.chk("Z1 全程无 pageerror", not s.pageerrors, str(s.pageerrors[:2]))

    print("R88B_ALL_OK:", not s.failed)


if __name__ == "__main__":
    main()
