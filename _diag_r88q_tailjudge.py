"""
_diag_r88q_tailjudge.py —— 只打印数据。为「静置收敛」这条判据找一把**载荷无关**的尺子。

背景（_diag_r88p 实测 16 次，16/16 记录）：
    · 空载时 15/16 次 pp≈0.010px（= S.cur 的 1 个量化台阶，噪声底），
      峰值邻域形如 1.3027/1.2959（差 6.8e-3）—— 也就是**读数本身**的台阶。
    · 唯一的 1 次异常（ks=50000 #3）：第 15~30 帧出现一段**会衰减的突发**
      （序列 1.34 1.30 1.30 1.03 1.30 0.68 1.34 1.30…），之后**尾巴平直回到 1.30**。
      ⇒ 不是极限环，是「一次瞬态」。探针整个会话更重（截图/大量 evaluate）时同一个瞬态
        落进后半窗，就把 D2/E1 打红 —— 这是**判据量错了东西**：
        它量的是「这 90 帧里有没有随机瞬态」，不是「系统稳定在平衡点」。

要定的两件事，各量一组：
 ① 尾巴法：窗口从 90 帧放长到 150 帧，用**最后 40 帧**当判据（瞬态早已衰减完）。
    量 ks=5000/50000 多轮的 ppTail 分布 —— 若恒 ≈ 噪声底，这尺子就是载荷无关的。
 ② **这根尺子有没有牙**（负对照，必须做，否则它可能是个恒过断言）：
    把阻尼强制调 0（产品参数，S.damp=0）+ 把球从平衡点挪开 20px，
    系统应当**永不停**（出厂 air=0，只有阻尼会耗能）⇒ ppTail 必须很大。
    若负对照的 ppTail 也很小，说明尾巴法是个**恒过**判据，作废。

用法： D:/python3.12.1/python.exe _diag_r88q_tailjudge.py [index.html] [reps]
"""
import sys

from _harness import Suite
from _probe_r88 import SPR_FIX

SETTLE = 3000        # 与探针同口径的静置时间
NF = 150             # 加长后的窗
TAIL = 40            # 判据只看最后 TAIL 帧

SAMPLE_TAIL = r"""()=>{
  var S=window.__S,d=[],nf=0;
  return new Promise(function(res){
    function loop(){
      d.push(+(S.cur-S.len).toFixed(4));nf++;
      if(nf<%NF%)requestAnimationFrame(loop);
      else res({d:d});
    }
    requestAnimationFrame(loop);
  });
}""".replace("%NF%", str(NF))

# 负对照：阻尼 0 + 把球挪开 20px（用产品自己的 API，不走后门）
NEGCTRL = r"""()=>{
  var S=window.__S,ball=window.__ball;
  var i;
  for(i=0;i<(window.__Slist||[]).length;i++){
    if(typeof applyParam==='function'&&PARAM_DEFS.sdamp)applyParam(window.__Slist[i],PARAM_DEFS.sdamp,0);
    window.__Slist[i].damp=0;
  }
  ball.y-=20;
  if(ball.mb&&Matter.Body.setPosition)Matter.Body.setPosition(ball.mb,{x:ball.x,y:ball.y});
  if(typeof refreshSpringGeom==='function')refreshSpringGeom(S);
  return {damp:window.__S.damp,ballY:ball.y,d0:+(S.cur-S.len).toFixed(4)};
}"""


def pp(a):
    return max(a) - min(a)


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    reps = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 112)
        print("_diag_r88q_tailjudge  基线 = %s   窗=%d帧 尾巴=最后%d帧  静置=%dms" % (html, NF, TAIL, SETTLE))
        print("=" * 112)

        print("\n【①】尾巴法：pp全窗 / pp尾巴（负对照之外的正常情形）")
        for ks in [5000, 50000]:
            for rp in range(reps):
                pg.goto(s.url); pg.wait_for_timeout(600)
                st = pg.evaluate(SPR_FIX, {"ks": ks, "nsp": 1})
                if "err" in st:
                    print("  夹具失败 %s" % st); break
                pg.wait_for_timeout(SETTLE)
                q = pg.evaluate(SAMPLE_TAIL)
                d = q["d"]; h = len(d) // 2
                print("  ks=%-6d #%d  pp全窗=%7.3f  pp前半=%7.3f  pp后半=%7.3f  "
                      "**pp尾巴=%7.3f**  mean尾巴=%7.4f"
                      % (ks, rp + 1, pp(d), pp(d[:h]), pp(d[h:]), pp(d[-TAIL:]),
                         sum(d[-TAIL:]) / TAIL))
                sys.stdout.flush()

        print("\n【②】负对照（这把尺子必须有牙）：阻尼 0 + 球挪开 20px ⇒ 系统永不停")
        for ks in [5000, 50000]:
            pg.goto(s.url); pg.wait_for_timeout(600)
            st = pg.evaluate(SPR_FIX, {"ks": ks, "nsp": 1})
            if "err" in st:
                print("  夹具失败 %s" % st); continue
            n = pg.evaluate(NEGCTRL)
            pg.wait_for_timeout(SETTLE)
            q = pg.evaluate(SAMPLE_TAIL)
            d = q["d"]
            print("  ks=%-6d 设 damp=%s 挪开后 d0=%.3f  →  pp全窗=%7.3f  **pp尾巴=%7.3f**  "
                  "mean尾巴=%7.3f   （尾巴若仍 ≈0.01 则判据无牙、作废）"
                  % (ks, n["damp"], n["d0"], pp(d), pp(d[-TAIL:]), sum(d[-TAIL:]) / TAIL))
            sys.stdout.flush()

        print("\n【页面异常】%s" % (str(s.pageerrors[:3]) if s.pageerrors else "无"))


if __name__ == "__main__":
    main()
