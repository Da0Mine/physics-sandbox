# -*- coding: utf-8 -*-
"""R83-D 诊断：outlineSides(R) 的**实际**返回段数（先量后改）。

起因：R83-C 复核脚本按「7.5° 周期（= 48 边形）」折叠 ρ(θ)。修复后大环段数已变，
     折叠周期错配会把真实分面**平均掉** ⇒ 0.0157px 的「OK」可能是假的。
     要按实际段数改折叠口径，就得先知道 outlineSides 在各半径上到底返回什么。

⚠ 本脚本直调 shapeOutline / outlineSides（纯几何、无副作用、不碰物理、不碰页面状态），
  **不是**真鼠标路径 —— 理由：这里量的是「一个纯函数对各输入的返回值」，
  不是「用户操作链路」，不存在夹具需要自证的操作部分。
"""
import math

from _harness import Suite

Q = r"""()=>{
  function nOf(R){var o=shapeOutline('ring',0,0,2*R,2*R);return o.pts.length;}
  var Rs=[20,40,60,80,93,94,100,120,140,141,160,200,300,400,600,1000,2000,5000];
  var out={};
  for(var i=0;i<Rs.length;i++)out[Rs[i]]=nOf(Rs[i]);
  return {pp:OUTLINE_PP_MAX,min:OUTLINE_MIN_SIDES,max:OUTLINE_MAX_SIDES,sides:out,
          f80:outlineSides(80),f100:outlineSides(100),f300:outlineSides(300),
          oddbug:(function(){var a=outlineSides(80),b=outlineSides(140);return [a,b];})()};
}"""


def main():
    with Suite(viewport=(1200, 800)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(600)
        r = pg.evaluate(Q)
    print("OUTLINE_PP_MAX=%s  MIN=%s  MAX=%s" % (r["pp"], r["min"], r["max"]))
    print("outlineSides(): 80 -> %d   100 -> %d   300 -> %d"
          % (r["f80"], r["f100"], r["f300"]))
    print("=" * 78)
    print("实测段数表（shapeOutline('ring') 的 pts 长度）与「48 段本该给出」的对比：")
    n48_ok = 0
    bad = []
    for k in sorted(r["sides"], key=lambda x: float(x)):
        R = float(k)
        n = r["sides"][k]
        dev = R * (1 / math.cos(math.pi / n) - 1)
        # 48 段能覆盖的最大半径（PP_MAX 目标下）—— 仅作参考打印
        tag = ""
        if n == 48:
            tag = "兼容旧基线"
            n48_ok += 1
        elif R <= 140 and n == 49:
            tag = "!! n|1 把下限 48 变成了 49"
            bad.append(int(R))
        print("   R=%-6s n=%-4d  半径偏差峰峰=%.4f px   %s" % (k, n, dev, tag))
    print("=" * 78)
    print("R83D_DIAG_DONE: True")
    print("结论：R<=140 里共 %d 个半径落进「49 段」，受影响的半径=%s"
          % (len(bad), bad))


if __name__ == "__main__":
    main()
