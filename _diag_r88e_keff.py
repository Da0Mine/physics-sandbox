# -*- coding: utf-8 -*-
"""R88⑤ 验证（改码后）：有效刚度截断后，全部 k 档都稳，且静伸长按 kEff 走。

判据分两块：
  【A】与 _diag_r88d 同一支夹具、同一支仪器（静置 3s + 90 帧 rAF 逐帧采样），
       改码后应当**全档稳定**，且静伸长 = mg/kEff（kEff = min(ks, SPR_K_MAX)）。
       改码前实测（_diag_r88d）：k=8000 峰峰 15.0px、k=10000 118.5px、k=50000 508.1px。
  【B】**弹簧链/并联**的风险位：一个宿主身上挂两根弹簧时有效刚度叠加（2·kEff）。
       这正是 SPR_K_MAX 取 3000 而不是实测上限 5000 的理由 —— 必须量，不能推。
       并联两根 = 同锚点同球，两组弹簧力在同一次 springForceOn 里各加一次 Δv。

用法： D:/python3.12.1/python.exe _diag_r88e_keff.py [index.html]
"""
import sys

from _harness import Suite

# nsp = 从同一个静止锚点到同一个球之间并联几根弹簧（1 = 单根，2 = 弹簧链的一环）
FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  var cx=700,ay=150.0,by=500.0,rb=20,ha=10,nsp=cfg.nsp||1;
  var anc=mkBoundary([[cx-ha,ay-ha],[cx+ha,ay-ha],[cx+ha,ay+ha],[cx-ha,ay+ha]],
                     {shape:'poly',closed:true});
  anc.fixed=true;Matter.Body.setStatic(anc.mb,true);
  var bp=[],k,a;
  for(k=0;k<40;k++){a=k/40*6.2832;bp.push([cx+Math.cos(a)*rb,by+Math.sin(a)*rb]);}
  var ball=mkBoundary(bp,{shape:'circle',rad:rb,closed:true});
  var S=[],i;
  for(i=0;i<nsp;i++){
    var Si=makeSpring(cx+i*0.001,ay,cx+i*0.001,by);   // 极小的 x 偏移，避免几何完全重合
    Si.anc[0]={B:anc};springAnchorOffset(Si,0);
    Si.anc[1]={B:ball};springAnchorOffset(Si,1);
    applyParam(Si,PARAM_DEFS.sk,cfg.ks);
    refreshSpringGeom(Si);
    S.push(Si);
  }
  window.__S=S[0];window.__Slist=S;window.__ball=ball;window.__anc=anc;
  // ⚠ 状态显式复位四件套（位置/姿态/速度/睡眠）——否则夹具自带的残余角速度会一直转下去
  // （圆盘无空气阻力，Matter 的 frictionAir 出厂 0）：e1 是**球缘上的点**，球一转它就跟着转，
  // 于是 S.cur 被自转调制出 ±1px 的假振铃。同一支夹具在上一支脚本里给 0.017px、这里给 2.317px，
  // 差额就是这个 —— 与被测的 k 通道无关。复位后各档应当同量级。
  Matter.Body.setVelocity(ball.mb,{x:0,y:0});
  Matter.Body.setAngularVelocity(ball.mb,0);
  Matter.Body.setPosition(ball.mb,{x:ball.mb.position.x,y:ball.mb.position.y});
  Matter.Sleeping.set(ball.mb,false);
  return {ks:S[0].ks,keff:springKEff(S[0].ks),len:S[0].len,nsp:nsp,
          dampEff:springDamp(S[0]),gainAcc:springAccGain(springKEff(S[0].ks)),
          fmax:springFMax(springKEff(S[0].ks))};}"""

# ⚠ 用 S.cur（弹簧两端点之间的距离）而不是「球心到锚心」：后者含球半径的几何偏移，
#   在每一档上都是同一个 +10px 常数（改码前实测 62.005 vs 52.002 —— 差点被我读成「k=50 也变了」）。
SAMPLE = r"""()=>{
  var S=window.__S,b=window.__ball,a=window.__anc,d=[],nf=0,ns=(window.__Slist||[]).length;
  var ksum=0,i;for(i=0;i<ns;i++)ksum+=springKEff(window.__Slist[i].ks);
  var ktot=Math.min(ksum,SPR_K_MAX);
  return new Promise(function(res){
    function loop(){
      d.push(S.cur-S.len);nf++;
      if(nf<90)requestAnimationFrame(loop);else{
        var mn=1e9,mx=-1e9,sum=0,prev=null,cross=0,j;
        for(j=0;j<d.length;j++){
          if(d[j]<mn)mn=d[j];if(d[j]>mx)mx=d[j];sum+=d[j];
          if(prev!==null&&((prev<0&&d[j]>=0)||(prev>=0&&d[j]<0)))cross++;
          prev=d[j];
        }
        // 相对式判据（不增长）：后半窗的峰峰 ≤ 前半窗 × 1.15 + 0.05 —— 振铃必须**在收敛**
        function ppOf(a){var lo=1e9,hi=-1e9;for(var q=0;q<a.length;q++){if(a[q]<lo)lo=a[q];if(a[q]>hi)hi=a[q];}return hi-lo;}
        var h=Math.floor(d.length/2);
        res({min:mn,max:mx,mean:sum/d.length,pp:mx-mn,cross:cross,
             pp1:ppOf(d.slice(0,h)),pp2:ppOf(d.slice(h)),
             keff:springKEff(S.ks),kSum:ksum,kTot:ktot,share:springKShare(window.__ball),
             nsp:ns,dampEff:springDamp(S),ballY:b.y,ancY:a.y,cur:S.cur,len:S.len});
      }
    }
    requestAnimationFrame(loop);
  });
}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 104)
        print("R88⑤ 有效刚度截断验证  基线 = %s" % html)
        print("=" * 104)

        print("\n【A】单根弹簧：k 扫描（理论静伸长 = 2600/kEff，kEff = min(ks, SPR_K_MAX)）")
        print("  %8s %8s %10s %8s %9s %9s %9s  %s"
              % ("ks", "kEff", "理论Δ", "ω·dt", "min", "mean", "峰峰", "判定"))
        resA = []
        for ks in [50, 500, 2000, 3000, 5000, 8000, 20000, 50000, 100000]:
            pg.goto(s.url); pg.wait_for_timeout(600)
            st = pg.evaluate(FIX, {"ks": ks, "nsp": 1})
            if "err" in st:
                print("  %8d 夹具失败 %s" % (ks, st)); continue
            pg.wait_for_timeout(3000)
            q = pg.evaluate(SAMPLE)
            ke = q["kTot"]
            wdt = (ke ** 0.5) / 60.0
            v = "稳" if q["pp"] < 1.0 else ("小振铃" if q["pp"] < 8 else "**极限环**")
            resA.append((ks, q))
            print("  %8d %8d %10.3f %8.2f %9.3f %9.3f %9.3f  %s   (实测Δ−理论 = %+.3f)"
                  % (ks, q["keff"], 2600.0 / ke, wdt, q["min"], q["mean"], q["pp"], v,
                     q["mean"] - 2600.0 / ke))
            sys.stdout.flush()

        print("\n【B】并联两根（宿主账本把总刚度封在 SPR_K_MAX）—— 这是按宿主截断的理由")
        print("  %8s %8s %10s %9s %9s %9s  %s" % ("ks", "总kEff", "理论Δ", "mean", "峰峰", "share", "判定"))
        resB = []
        for ks in [50, 2000, 5000, 50000]:
            pg.goto(s.url); pg.wait_for_timeout(600)
            st = pg.evaluate(FIX, {"ks": ks, "nsp": 2})
            if "err" in st:
                print("  %8d 夹具失败 %s" % (ks, st)); continue
            pg.wait_for_timeout(3000)
            q = pg.evaluate(SAMPLE)
            ke = q["kTot"]
            v = "稳" if q["pp"] < 1.0 else ("小振铃" if q["pp"] < 8 else "**极限环**")
            resB.append((ks, q))
            print("  %8d %8d %10.3f %9.3f %9.3f %9.3f  %s"
                  % (ks, ke, 2600.0 / ke, q["mean"], q["pp"], q["share"], v))
            sys.stdout.flush()

        print("\n【判据】")
        print("  稳定性判据用**相对式**：后半窗峰峰 ≤ 前半窗 × 1.15 + 0.05（振铃必须在收敛）")
        for ks, q in resA:
            if ks in (50, 500, 2000, 5000, 50000, 100000):
                s.chk("A ks=%-7d 静置收敛（后半窗峰峰不增长且 < 1px）" % ks,
                      q["pp2"] < 1.0 and q["pp2"] <= q["pp1"] * 1.15 + 0.05,
                      "pp1=%.3f pp2=%.3f kEff=%d" % (q["pp1"], q["pp2"], q["keff"]))
                s.chk("A ks=%-7d 静伸长 = mg/kEff（|实测−理论| < 0.6px）" % ks,
                      abs(q["mean"] - 2600.0 / q["kTot"]) < 0.6,
                      "实测 %.3f 理论 %.3f" % (q["mean"], 2600.0 / q["kTot"]))
        for ks, q in resB:
            s.chk("B ks=%-7d 并联两根静置稳定（峰峰 < 2px）" % ks, q["pp"] < 2.0,
                  "pp=%.3f 总kEff=%d share=%.3f mean=%.3f" % (q["pp"], q["kTot"], q["share"], q["mean"]))
        d50 = [q for k, q in resA if k == 50]
        dtop = [q for k, q in resA if k == 100000]
        if d50 and dtop:
            s.chk("A7 k 的可见范围成立：k=50 静伸长 > 30px 且 k=1e5 < 2px",
                  d50[0]["mean"] > 30 and dtop[0]["mean"] < 2.0,
                  "k=50 → %.2fpx  k=1e5 → %.3fpx" % (d50[0]["mean"], dtop[0]["mean"]))
        s.chk("Z1 全程无 pageerror", not s.pageerrors, str(s.pageerrors[:2]))

    print("R88E_ALL_OK:", not s.failed)


if __name__ == "__main__":
    main()
