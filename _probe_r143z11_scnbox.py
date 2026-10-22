# -*- coding: utf-8 -*-
"""_probe_r143z11_scnbox.py —— R143-z11 存档面板自适应高度。

用户原话：「存档界面在手机版中由于上下过窄，导致显示不出下面导入的存档文件列表，
  可以让这个上下边界长一些，离窗口的上下边界近一些，自适应窗口大小」。

病根：`.scnlist{max-height:calc(100vh - 400px)}` 是减法魔数 —— 手机横屏 100vh≈375px，
减 400 ≈ −25px ⇒ 列表被压成 0（底部导入的存档根本显示不出来）。

修法：`#scnbox` 纵向 flex、面板上限 `calc(100vh - 12px)`（贴边）；`.scnlist` 改
`flex:1 1 auto;min-height:96px` 吃掉剩余高度；固定行 `flex:none`。

判据（**自己看画面**，不只是 DOM 绿）：
  A 矮窗（667×375，触屏）：注入 12 条存档后
    A1 面板顶距窗顶 ≤ 8px、底距窗底 ≤ 8px（"离窗口上下边界近一些"）
    A2 `.scnlist` 高 > 100px（没被压没）
    A3 `.scnfoot` 完全在视口内（底 ≤ 窗高）
    A4 列表可滚动（scrollHeight > clientHeight）
  B 高窗（1432×751，桌面）：面板不会硬撑到满屏（内容短时面板就短）—— 注入 2 条
    B1 面板高 < 窗高 - 100（没硬撑）
    B2 列表高 > 0
"""
import os
from _harness import Suite

INJECT = r"""(n)=>{
  for(var i=0;i<n;i++){try{scnSave('测试存档 '+(i+1));}catch(e){}}
  openScenes();
  return {n:SCN.length};
}"""

def measure(pg, label, n_saves, touch, vp):
    print("\n===== %s ｜ %s ｜ vp=%s =====" % (label, "触屏" if touch else "桌面", vp))
    pg.wait_for_timeout(350)
    r = pg.evaluate(INJECT, n_saves)
    pg.wait_for_timeout(250)
    m = pg.evaluate(r"""()=>{
      var b=document.getElementById('scnbox'),l=document.getElementById('scnlist'),
          f=document.querySelector('#scnbox .scnfoot');
      var br=b.getBoundingClientRect(),lr=l.getBoundingClientRect(),fr=f.getBoundingClientRect();
      return {win:{w:innerWidth,h:innerHeight},
        box:{t:br.top,l:br.left,w:br.width,h:br.height,b:br.bottom},
        list:{t:lr.top,h:lr.height,b:lr.bottom,
              sh:l.scrollHeight,ch:l.clientHeight},
        foot:{t:fr.top,h:fr.height,b:fr.bottom}};
    }""")
    d = m["list"]
    print("  窗 %dx%d" % (m["win"]["w"], m["win"]["h"]))
    print("  面板 top=%.1f bottom=%.1f (h=%.1f) ｜ 距顶 %.1f 距底 %.1f"
          % (m["box"]["t"], m["box"]["b"], m["box"]["h"],
             m["box"]["t"], m["win"]["h"] - m["box"]["b"]))
    print("  列表 top=%.1f h=%.1f bottom=%.1f ｜ scrollH=%d clientH=%d"
          % (d["t"], d["h"], d["b"], d["sh"], d["ch"]))
    print("  底部按钮 top=%.1f bottom=%.1f" % (m["foot"]["t"], m["foot"]["b"]))
    pg.screenshot(path=os.path.join(os.path.dirname(__file__),
                "_probe_z11_%s.png" % label))
    return m


s = Suite(viewport=(667, 375), desktop=False)   # 触屏 · 手机横屏
with s:
    pg = s.page
    pg.goto(s.url); pg.wait_for_timeout(600)
    mA = measure(pg, "mobile_375", 12, True, (667, 375))

s2 = Suite(viewport=(1432, 751), desktop=True)   # 桌面
with s2:
    pg = s2.page
    pg.goto(s2.url); pg.wait_for_timeout(600)
    mB = measure(pg, "desktop_751", 2, False, (1432, 751))

print("\n---- 判定 ----")
ok = []
winA = mA["win"]["h"]
ok.append(("A1 矮窗：面板距顶≤8 且 距底≤8（贴边）",
           mA["box"]["t"] <= 8 and (winA - mA["box"]["b"]) <= 8))
ok.append(("A2 矮窗：列表高 >100px（没被压没）", mA["list"]["h"] > 100))
ok.append(("A3 矮窗：底部按钮完全在视口内（bottom≤窗高）",
           mA["foot"]["b"] <= winA))
ok.append(("A4 矮窗：列表可滚动（scrollH>clientH）",
           mA["list"]["sh"] > mA["list"]["ch"]))
winB = mB["win"]["h"]
ok.append(("B1 高窗：内容短时面板不硬撑（h < 窗高-100）", mB["box"]["h"] < winB - 100))
ok.append(("B2 高窗：列表高 >0", mB["list"]["h"] > 0))
for nm, v in ok:
    print("  %s  %s" % ("OK  " if v else "FAIL", nm))
print("R143Z11_SCNBOX_ALL_OK: %s" % all(v for _, v in ok))
