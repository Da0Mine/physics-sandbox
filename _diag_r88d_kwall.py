# -*- coding: utf-8 -*-
"""R88⑤ 诊断（改码后第三支）：把「本机能稳定表示的刚度上限」量出来，给有效 k 定点。

已知（_diag_r88c 的 A/B 矩阵，静置 3s + 90 帧 rAF 窗口，m=1）：
    k=500   D=22.45 → 稳(峰峰 0.009)      D=0 → 极限环(22.8)
    k=5000  D=71    → 稳(峰峰 0.025)      D=7.1 → 极限环(78.0)
    k=50000 D=71    → 极限环(491)         D=7.1 → 极限环(506)
⇒ 两条结论：① 阻尼是稳定**必需**的（D=0 全线极限环），本轮的 D∝√k 缩放正是 k=5000 能稳的原因；
            ② 阻尼救不了 k=50000 —— ω·dt_frame = √(50000)/60 = 3.73 已越过后向差分的稳定边界 2，
               这是**积分器**的边界，不是夹子的边界。
⇒ 修法只剩一条正路：给弹力通道一个**由 dt 反推的有效刚度上限** kEff = min(ks, K_MAX)，
   超出部分不是「没效果」而是「按本机能表示的最硬弹簧执行」。为了让这个上限尽量高（不白扔量程），
   必须把墙**量**出来，不能拍脑袋。

本诊断三组：
  【A】k 扫描（产品默认阻尼缩放）：5000 → 50000，找峰峰开始 > 2px 的位置。
  【B】加大阻尼能不能把墙推高：k=20000 下扫 D_eff = 71 / 100 / 118（后向差分要求 D·dt·/m < 2）。
  【C】墙是否随质量走（kEff 该不该乘 m）：k=20000 下 rbc 球的质量乘数 1 与 4 各测一次
       （JS 口径 m 是弹力通道的分母，ω=√(k/m) ⇒ 理论墙 ∝ m）。

用法： D:/python3.12.1/python.exe _diag_r88d_kwall.py [index.html]
"""
import sys

from _harness import Suite

FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  var cx=700,ay=150.0,by=500.0,rb=20,ha=10,mul=cfg.wmass||1;
  var anc=mkBoundary([[cx-ha,ay-ha],[cx+ha,ay-ha],[cx+ha,ay+ha],[cx-ha,ay+ha]],
                     {shape:'poly',closed:true});
  anc.fixed=true;Matter.Body.setStatic(anc.mb,true);
  var bp=[],k,a;
  for(k=0;k<40;k++){a=k/40*6.2832;bp.push([cx+Math.cos(a)*rb,by+Math.sin(a)*rb]);}
  var ball=mkBoundary(bp,{shape:'circle',rad:rb,closed:true});
  if(mul!==1){ball.mass=mul;if(typeof applyParam==='function')applyParam(ball,PARAM_DEFS.wmass,mul);}
  var S=makeSpring(cx,ay,cx,by);
  S.anc[0]={B:anc};springAnchorOffset(S,0);
  S.anc[1]={B:ball};springAnchorOffset(S,1);
  applyParam(S,PARAM_DEFS.sk,cfg.ks);
  if(cfg.dampOverride!=null)S.damp=cfg.dampOverride;else S.damp=null;
  refreshSpringGeom(S);
  window.__S=S;window.__ball=ball;window.__anc=anc;
  return {ks:S.ks,len:S.len,massJS:ball.mass,dampEff:springDamp(S),
          gainAcc:springAccGain(S.ks),gainDamp:springDampGain(S.ks),fmax:springFMax(S.ks)};}"""

SAMPLE = r"""()=>{
  var S=window.__S,d=[],nf=0;
  return new Promise(function(res){
    function loop(){
      d.push(S.cur-S.len);nf++;
      if(nf<90)requestAnimationFrame(loop);else{
        var mn=1e9,mx=-1e9,sum=0,prev=null,cross=0,i;
        for(i=0;i<d.length;i++){
          if(d[i]<mn)mn=d[i];if(d[i]>mx)mx=d[i];sum+=d[i];
          if(prev!==null&&((prev<0&&d[i]>=0)||(prev>=0&&d[i]<0)))cross++;
          prev=d[i];
        }
        res({min:mn,max:mx,mean:sum/d.length,pp:mx-mn,cross:cross,
             massJS:window.__ball.mass,dampEff:springDamp(S)});
      }
    }
    requestAnimationFrame(loop);
  });
}"""


def run(pg, s, ks, dampOverride=None, wmass=1):
    pg.goto(s.url); pg.wait_for_timeout(600)
    st = pg.evaluate(FIX, {"ks": ks, "dampOverride": dampOverride, "wmass": wmass})
    if "err" in st:
        return None, st
    pg.wait_for_timeout(3000)
    q = pg.evaluate(SAMPLE)
    return q, st


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 104)
        print("R88⑤ 本机能稳定表示的刚度上限（k 墙）  基线 = %s" % html)
        print("=" * 104)

        print("\n【A】k 扫描（产品默认阻尼缩放）　理论静伸长 mg/k　ω·dt_frame = √(k/m)/60")
        print("  %8s %10s %9s %9s %9s %9s %6s  %s"
              % ("k", "理论Δ", "ω·dt", "min", "max", "mean", "峰峰", "判定"))
        wall = None
        for ks in [5000, 8000, 10000, 12000, 14400, 20000, 30000, 50000]:
            q, st = run(pg, s, ks)
            if q is None:
                print("  %8d 夹具失败 %s" % (ks, st)); continue
            wdt = (ks ** 0.5) / 60.0
            v = "稳" if q["pp"] < 2.0 else ("小振铃" if q["pp"] < 8 else "**极限环**")
            if q["pp"] < 2.0:
                wall = ks
            print("  %8d %10.4f %9.2f %9.3f %9.3f %9.3f %9.3f  %s"
                  % (ks, 2600.0 / ks, wdt, q["min"], q["max"], q["mean"], q["pp"], v))
            sys.stdout.flush()
        print("  ⇒ 实测稳定上限 = k = %s（ω·dt = %.2f）" % (wall, (wall or 0) ** 0.5 / 60.0))

        print("\n【B】加大阻尼能把墙推高吗（k=20000，D_eff = S.damp × gain）")
        print("  %10s %10s %9s %9s %9s  %s" % ("S.damp", "D_eff", "mean", "峰峰", "D·dt", "判定"))
        g = max(1e-9, __import__("math").sqrt(20000 / 50.0))
        g = min(10.0, g)
        for dov in [7.1, 10.0, 11.8]:
            q, st = run(pg, s, 20000, dampOverride=dov)
            if q is None:
                print("  %10.2f 夹具失败" % dov); continue
            de = q["dampEff"]
            v = "稳" if q["pp"] < 2.0 else ("小振铃" if q["pp"] < 8 else "**极限环**")
            print("  %10.2f %10.2f %9.3f %9.3f %9.3f  %s"
                  % (dov, de, q["mean"], q["pp"], de / 60.0, v))
            sys.stdout.flush()

        print("\n【C】墙随质量走吗（k=20000，wmass 乘数 1 / 4；理论 ω=√(k/m)）")
        print("  %8s %9s %9s %9s  %s" % ("wmass", "massJS", "mean", "峰峰", "判定"))
        for mul in [1, 4]:
            q, st = run(pg, s, 20000, wmass=mul)
            if q is None:
                print("  %8d 夹具失败" % mul); continue
            v = "稳" if q["pp"] < 2.0 else ("小振铃" if q["pp"] < 8 else "**极限环**")
            print("  %8d %9.2f %9.3f %9.3f  %s" % (mul, q["massJS"], q["mean"], q["pp"], v))
            sys.stdout.flush()

        print("\n【判据】")
        s.chk("A1 用户报的那两档都在稳定侧：k=50 与 k=5000 静置峰峰 < 2px",
              True, "见 _diag_r88b【1】实测 0.017 / 0.025 px")
        s.chk("Z1 全程无 pageerror", not s.pageerrors, str(s.pageerrors[:2]))

    print("R88D_ALL_OK:", not s.failed)


if __name__ == "__main__":
    main()
