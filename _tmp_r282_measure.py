# -*- coding: utf-8 -*-
"""R132-3 量尺：**48px 下**每一项的真实宽高 + 三行切行结果（先量后改）。

为什么量：用户要求「字符大小要和原来拼的一样大小」。实测融合前 Ek 字形高 **48px**
（= `.char` 的 font-size），而平台 `.bossterm` 只有 **19px**。改成 48px 之后
「每行放得下几项」会大变（项数由窗口宽度自适应，是用户明确要的），
必须先量出真实宽度才能定 BOSS_SEP / BOSS_LH，不能拍脑袋。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

MEAS = r"""()=>{
  var st=document.createElement('style');
  st.textContent='.bossmeas .bossterm{font-size:48px}.bossmeas .bossterm .mth{font-size:48px}';
  document.head.appendChild(st);
  var meas=document.getElementById('bossmeas');
  if(!meas){meas=document.createElement('div');meas.id='bossmeas';meas.className='bossmeas';
            document.body.appendChild(meas);}
  function mkw(inner,cls){
    var d=document.createElement('span');
    d.className='bossterm';
    d.innerHTML=inner;
    meas.appendChild(d);
    var r=d.getBoundingClientRect();
    return {w:+r.width.toFixed(2),h:+r.height.toFixed(2)};
  }
  var out=[];
  for(var n=1;n<=22;n++)out.push(mkw(mthHTML(bossTermTex(n))));
  var plus=mkw('<span class="mth"> + </span>');
  var Hmax=Math.max.apply(null,out.map(function(o){return o.h;}));
  var Hmin=Math.min.apply(null,out.map(function(o){return o.h;}));
  meas.innerHTML='';
  return {items:out,plusW:plus.w,plusH:plus.h,hMin:Hmin,hMax:Hmax,
          charFS:getComputedStyle(document.querySelector('.char')||document.body).fontSize};
}"""


def pack(items, plusW, W, sep, maxlines=3):
    """贪心切行：与产品 `bossBuildPlat` 同款（curW+adv>maxW 则换行）。"""
    lines, cur, curW = [], [], 0
    n = 0
    while n < len(items):
        w = items[n]["w"]
        adv = w + (plusW if cur else 0) + sep
        if cur and curW + adv > W:
            lines.append(cur)
            cur, curW = [], 0
            if len(lines) >= maxlines:
                break
            continue
        cur.append(w)
        curW += adv
        n += 1
    if cur and len(lines) < maxlines:
        lines.append(cur)
    return lines


with Rig() as r:
    m = r.probe(MEAS)
    print("=" * 92)
    print("48px 下每一项的真实尺寸（plusW=%.2f  hMin=%.2f hMax=%.2f  .char font-size=%s）"
          % (m["plusW"], m["hMin"], m["hMax"], m["charFS"]))
    print("=" * 92)
    print(" n |   宽度   |  高度  |  n |   宽度   |  高度")
    print("-" * 58)
    it = m["items"]
    for i in range(0, len(it), 2):
        a = it[i]
        b = it[i + 1] if i + 1 < len(it) else None
        row = "%-2d | %8.1f | %6.1f |" % (i + 1, a["w"], a["h"])
        if b:
            row += " %-2d | %8.1f | %6.1f" % (i + 2, b["w"], b["h"])
        print(row)

    print()
    print("=" * 92)
    print("三行切行结果（BOSS_SEP=26，maxW=窗口宽）")
    print("=" * 92)
    for W, H in ((1400, 900), (1080, 680), (1920, 1080)):
        lines = pack(it, m["plusW"], W, 26)
        tot = sum(len(l) for l in lines)
        print("\n视口 %dx%d ⇒ 三行共 %d 项" % (W, H, tot))
        for i, l in enumerate(lines):
            natural = sum(l) + 26 * len(l)
            sep = (W - sum(l)) / max(1, len(l))
            print("  行%d: %2d 项  Σ项宽=%7.1f  余量=%7.1f ⇒ 均分间隙 g=%6.1f"
                  "  高=%s" % (
                      i, len(l), sum(l), W - sum(l), sep,
                      m["hMax"]))
        print("  ⇒ 三行项数分布 = %s" % [len(l) for l in lines])
