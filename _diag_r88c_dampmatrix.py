# -*- coding: utf-8 -*-
"""R88⑤ 诊断（改码后第二支）：静置极限环的成因到底是什么 —— 弹簧积分本身，还是阻尼缩放？

背景（_diag_r88b 的实测，90 帧 rAF 窗口，静置 3s 后）：
    k=50    峰峰  0.017px  稳
    k=500   峰峰  0.013px  稳
    k=5000  峰峰 31.289px  **极限环**（过零 61 次 / 90 帧，mean 2.20 vs 理论 0.52）
    k=50000 峰峰139.694px  **极限环**（过零 26 次，mean 3.23）
⇒ 改码把「k 是空挡」换成了「k 大了球在抖」，两者都不能交付。必须定位。

两条互斥的假设：
  H1 显式积分边界：本页弹簧力每**帧**加一次 Δv（springForceOn 走 Matter.Body.setVelocity），
     于是有效 ω·dt_frame = √(k/m)/60。k=5000 ⇒ 1.18（<2，理论稳定）；k=50000 ⇒ 3.73（>2，必炸）。
     ⇒ 若 H1 成立，k=5000 应当稳、k=50000 才炸；实测 k=5000 已经炸 ⇒ H1 不足以解释。
  H2 阻尼缩放的锅：本轮把 D 乘了 springDampGain（k=5000/50000 时 =10），即 D 从 7.1 涨到 71。
     显式阻尼项要求 D·dt/m < 2 ⇒ 71/60 = 1.18 —— 与弹簧项**相加**（同一处 clamp 表达式）后
     总稳定域收缩，可能把原本临界的 k 推到不稳定。
     ⇒ 若 H2 成立，把有效 D 恢复到旧值 7.1（或 0）应当变稳。

判据设计：同一 k 下扫「有效阻尼」四档，看峰峰怎么变。这是 A/B 对比，不是抄公式：
  · D=0            （高中模式就是这一档，也是纯弹簧通道的裸稳定性）
  · D=7.1          （**改码前的旧有效值**：S.damp 设成 7.1/gain 抵消掉本轮的缩放）
  · D=71           （本轮缩放后的实际值）
  · 高中模式        （产品里 damp 恒 0 的真实分支）

用法： D:/python3.12.1/python.exe _diag_r88c_dampmatrix.py [index.html]
"""
import sys

from _harness import Suite

FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE=cfg.phmode||'uni';
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  var cx=700,ay=150.0,by=500.0,rb=20,ha=10;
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
  // dampOverride 是 **S.damp 的原始值**（springDamp 会再乘 springDampGain）。null = 走产品默认。
  if(cfg.dampOverride==null){S.damp=null;}
  else{S.damp=cfg.dampOverride;}
  refreshSpringGeom(S);
  window.__S=S;window.__ball=ball;window.__anc=anc;
  return {ks:S.ks,len:S.len,dampSet:S.damp,dampEff:springDamp(S),
          gain:springDampGain(S.ks),phmode:PHYS_MODE};}"""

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
        res({min:mn,max:mx,mean:sum/d.length,pp:mx-mn,cross:cross,ks:S.ks,dampEff:springDamp(S)});
      }
    }
    requestAnimationFrame(loop);
  });
}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 100)
        print("R88⑤ 极限环成因定位：同一 k 扫有效阻尼  基线 = %s" % html)
        print("=" * 100)
        for ks in [500, 5000, 50000]:
            print("\n--- ks = %d （理论静伸长 %.3fpx）" % (ks, 2600.0 / ks))
            print("  %-26s %8s %8s %8s %10s %6s  %s"
                  % ("有效阻尼档位", "D_eff", "min", "max", "mean", "峰峰", "判定"))
            for label, dov, ph in [
                ("D=0（纯弹簧通道）", 0.0, "uni"),
                ("D=7.1（改码前有效值）", 7.1 / 10.0, "uni"),
                ("D=71（本轮缩放后）", 7.1, "uni"),
                ("高中模式（产品 damp≡0）", None, "high"),
            ]:
                pg.goto(s.url); pg.wait_for_timeout(600)
                st = pg.evaluate(FIX, {"ks": ks, "dampOverride": dov, "phmode": ph})
                if "err" in st:
                    print("  %-26s 夹具失败: %s" % (label, st)); continue
                pg.wait_for_timeout(3000)
                q = pg.evaluate(SAMPLE)
                v = "稳" if q["pp"] < 1.0 else ("小振铃" if q["pp"] < 8 else "**极限环**")
                print("  %-26s %8.2f %8.3f %8.3f %9.3f %8.3f  %s"
                      % (label, q["dampEff"], q["min"], q["max"], q["mean"], q["pp"], v))
                sys.stdout.flush()

        print("\n【判据】改码前有效阻尼那一档必须是「稳」—— 否则说明不稳定与阻尼缩放无关")
        pg.goto(s.url); pg.wait_for_timeout(600)
        pg.evaluate(FIX, {"ks": 5000, "dampOverride": 7.1 / 10.0, "phmode": "uni"})
        pg.wait_for_timeout(3000)
        q = pg.evaluate(SAMPLE)
        s.chk("C1 k=5000 / D=7.1（旧有效值）静置稳定（峰峰<2px）", q["pp"] < 2.0,
              "pp=%.3f mean=%.3f D=%.2f" % (q["pp"], q["mean"], q["dampEff"]))

        print("\n【2】无 JS 异常")
        s.chk("Z1 全程无 pageerror", not s.pageerrors, str(s.pageerrors[:2]))

    print("R88C_ALL_OK:", not s.failed)


if __name__ == "__main__":
    main()
