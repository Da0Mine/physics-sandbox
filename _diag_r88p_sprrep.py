"""
_diag_r88p_sprrep.py —— 只打印数据。回答：「D2 ks=5000 / E1 ks=50000 这两条红的，
是**真的极限环**，还是**夹具的时序抖动**（同一个瞬态随机落在前半窗/后半窗）？」

理由（先量后改）：同一支探针跑两次，D2 的 pp1/pp2 会互换 ——
    ks=2000 那一档：pp1=1.336  pp2=0.311   （瞬态落在**前**半窗 ⇒ 通过）
    ks=5000 那一档：pp1=0.007  pp2=1.326   （同一量级 1.33 落在**后**半窗 ⇒ FAIL）
「同一个 1.33 在两次运行里换了个窗」这种签名，典型是夹具时序问题，不是物理。
但 **不许凭签名下结论** —— 必须量出来：

量什么：
 ① 同一档 ks 重复 N 次，看那一串 90 帧序列**长什么样**：
      · 平滑正弦（整窗都在振）      ⇒ 真极限环 / 真未收敛（产品的病）
      · 若干孤立尖峰（其余帧平直）  ⇒ dt 抖动/睡眠抖动/采样毛刺（仪器的病）
      · 前段衰减、后段平直          ⇒ 正常收敛，只是「什么时候算后半窗」有随机性
 ② 尖峰出现在**第几帧**、峰值/次峰比、以及该帧前后 3 帧的原始值 —— 定位尖峰形态。
 ③ 球的转动状态（mb.angularVelocity / Sleeping）—— 见文件头「球自转会把 S.cur 调制出
    ±1px 的假振铃」那条老教训，先排除它。

夹具与口径**完全复用 _probe_r88.py**（import 那个文件的 SPR_FIX，不重写一份 —— 重写就是
「仪器的仪器」，偏离被测口径）。

用法： D:/python3.12.1/python.exe _diag_r88p_sprrep.py [index.html] [reps]
"""
import sys

from _harness import Suite
from _probe_r88 import SPR_FIX

# 与 SPR_SAMPLE 同口径（同一支夹具、同一个 90 帧 rAF 窗、同样的 d=S.cur-S.len），
# 但**多返回原始序列**，好让人眼看清是「正弦」还是「尖峰」。
SAMPLE_RAW = r"""()=>{
  var S=window.__S,ball=window.__ball,d=[],om=[],nf=0;
  return new Promise(function(res){
    function loop(){
      d.push(+(S.cur-S.len).toFixed(4));
      om.push(+((ball.mb&&ball.mb.angularVelocity)||0).toFixed(5));
      nf++;
      if(nf<90)requestAnimationFrame(loop);
      else{
        var sl=ball.mb?!!ball.mb.isSleeping:null;
        res({d:d,om:om,sleeping:sl,ghost_spin:+(ball.om||0).toFixed(4),
             len:S.len,cur:S.cur});
      }
    }
    requestAnimationFrame(loop);
  });
}"""


def stats(a):
    lo = min(a); hi = max(a)
    h = len(a) // 2
    def pp(x):
        return max(x) - min(x)
    # 找最大偏差点及其位置（尖峰定位）
    m = sum(a) / len(a)
    dev = [abs(v - m) for v in a]
    k = dev.index(max(dev))
    # 前 3 / 后 3 邻域
    nb = a[max(0, k - 2):min(len(a), k + 3)]
    return {"pp": hi - lo, "pp1": pp(a[:h]), "pp2": pp(a[h:]), "min": lo, "max": hi,
            "mean": m, "peakAt": k, "peakVal": a[k], "nb": nb,
            "smooth": sum(1 for i in range(1, len(a) - 1)
                          if abs(a[i] - a[i - 1]) > 0.05 and abs(a[i + 1] - a[i]) > 0.05)}


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    reps = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 112)
        print("_diag_r88p_sprrep  基线 = %s  重复 %d 次/档" % (html, reps))
        print("=" * 112)
        for ks in [2000, 5000, 50000]:
            print("\n【ks=%d】（kEff 会被 SPR_K_MAX 截到 2000）" % ks)
            for rp in range(reps):
                pg.goto(s.url); pg.wait_for_timeout(600)
                st = pg.evaluate(SPR_FIX, {"ks": ks, "nsp": 1})
                if "err" in st:
                    print("  夹具失败 %s" % st); break
                pg.wait_for_timeout(3000)
                q = pg.evaluate(SAMPLE_RAW)
                st2 = stats(q["d"])
                print("  #%d pp=%7.3f  pp1=%7.3f pp2=%7.3f | mean=%7.3f | 峰值@帧%2d 值=%7.3f "
                      "邻域=%s | 方向反转帧数=%d | sleeping=%s ball.om=%s"
                      % (rp + 1, st2["pp"], st2["pp1"], st2["pp2"], st2["mean"],
                         st2["peakAt"], st2["peakVal"], st2["nb"], st2["smooth"],
                         q["sleeping"], q["ghost_spin"]))
                # 序列摘要：每 5 帧取 1（18 个数），够看出「正弦 vs 尖峰」
                print("      序列(每5帧1点): %s" % " ".join("%.2f" % v for v in q["d"][::5]))
                sys.stdout.flush()
        print("\n【页面异常】%s" % (str(s.pageerrors[:3]) if s.pageerrors else "无"))


if __name__ == "__main__":
    main()
