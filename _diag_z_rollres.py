# -*- coding: utf-8 -*-
"""_diag_z_rollres.py —— 「球在 V 形槽里一直抖」的 A/B：滚阻加了吗？

夹具直接取用户录屏 `rec_2026-10-19-10-28-35.json` 的**场景**（3 根固定杆 + 1 个 e=0 的球），
把球放在槽底、给一个沿槽方向的初速（复刻录屏里的来回摆），然后量 6 秒内振幅是否衰减。

用法：python _diag_z_rollres.py [html]
判据：末 2s 的 y 振幅应 < 前 2s 的一半（滚阻生效）；改前两段应基本相等（永动）。
"""
import json
import os
import sys

from _harness import Suite

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
rec = json.load(open("D:/111临时文件/rec_2026-10-19-10-28-35.json", encoding="utf-8"))
frame = rec["frames"][0]

SETUP = r"""([rec, frame])=>{
  window.__repro.buildFrame({meta:rec.meta,build:frame,t0:frame}, frame);
  TIME_SCALE=1;
  var B=null;
  for(var i=0;i<bodies.length;i++)if(bodies[i]&&bodies[i].wshape==='circle')B=bodies[i];
  if(!B)return {err:'no ball'};
  /* 沿槽方向的初速（槽底在两根斜杆之间，方向≈杆0的轴向 1.58 斜率） */
  Matter.Sleeping.set(B.mb,false);
  Matter.Body.setVelocity(B.mb,{x:60/60,y:95/60});
  Matter.Body.setAngularVelocity(B.mb,0);
  B.mb.sleepThreshold=240;
  window.__RR={B:B,ys:[]};
  return {ball:[+B.x.toFixed(1),+B.y.toFixed(1)],mu:wEffMu(B),rf:+B.mb.restitution.toFixed(2)};
}"""

SAMPLE = r"""()=>{var B=window.__RR.B;return +B.mb.position.y.toFixed(2);}"""

s = Suite(viewport=(1432, 751))
with s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(450)
    pg.add_script_tag(path=os.path.join(HERE, "_repro_loader.js"))
    st = pg.evaluate(SETUP, [rec, frame])
    print("产品=%s  %s" % (HTML, json.dumps(st, ensure_ascii=False)))
    ys = []
    for k in range(300):          # 6s
        ys.append(pg.evaluate(SAMPLE))
        pg.wait_for_timeout(20)
    a = ys[20:120]                # ~0.4~2.4s
    b = ys[-80:]                  # 末 1.6s
    ra = max(a) - min(a); rb = max(b) - min(b)
    print("  前段(y振幅) %.2f  →  末段 %.2f   比值 %.3f %s"
          % (ra, rb, rb / (ra or 1), "✅ 衰减" if rb < ra * 0.5 else "❌ 仍然不衰减"))
    print("  末态 y=%.1f（场景静止高度参考 ~291）" % ys[-1])
    print("PAGEERRORS:", s.pageerrors[:3])
