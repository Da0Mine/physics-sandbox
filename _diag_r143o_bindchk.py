# -*- coding: utf-8 -*-
"""诊断：真回放装载后，**杆的两端锚定到底有没有生效**（对比录屏第 1 帧）。

录屏事实（`rec_2026-10-16-05-26-06.json`）：
  · 杆 `e0=(837.3,130.2)`（在画笔形状上）、`e1=(688.5,48)`（在横梁上）⇒ |e1−e0| = 170.0 = `len` ✓
  · `frames` 12s 内画笔形状一直在 y≈260~400 **悬着**（不落地）
本支：装载后逐秒打印 —— 杆两端、|e1−e0|、画笔质心。若 |e1−e0| 逐渐 ≫ len 且画笔落到地上
⇒ **回放不忠实**（杆没约束住画笔），不能用它给 ④ 下结论。
末行：`R143O_BINDCHK_MEASURED: True`
"""
import json
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

REC = r"D:/111临时文件/rec_2026-10-16-05-26-06.json"
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1400, 900

d = json.load(io.open(REC, encoding="utf-8"))
INIT = d["init"]
META = d["meta"]

LOAD = r"""(fr)=>{
  window.__FR=fr;TIME_SCALE=1;PHYS_MODE=fr.mode||'uni';
  if(typeof GRAV!=='undefined'&&fr.g)GRAV=fr.g;
  var r=scnBuild(fr);
  var info=[];
  for(var i=0;i<bodies.length;i++){
    var b=bodies[i];if(b.dead)continue;
    info.push({i:i,k:b.kind,len:b.len||null,rope:!!b.rope,hinge:!!b.hinge,
               anc:[(b.anc&&b.anc[0]&&b.anc[0].B)?bodies.indexOf(b.anc[0].B):-1,
                    (b.anc&&b.anc[1]&&b.anc[1].B)?bodies.indexOf(b.anc[1].B):-1],
               ox:(b.anc&&b.anc[0])?b.anc[0].ox:null,oy:(b.anc&&b.anc[0])?b.anc[0].oy:null,
               e0:(typeof rodEndWorld==='function'&&b.kind==='T')?[+rodEndWorld(b,0).x.toFixed(2),+rodEndWorld(b,0).y.toFixed(2)]:null,
               e1:(typeof rodEndWorld==='function'&&b.kind==='T')?[+rodEndWorld(b,1).x.toFixed(2),+rodEndWorld(b,1).y.toFixed(2)]:null});
  }
  window.__PB=null;var best=-1;
  for(var j=0;j<bodies.length;j++){var b2=bodies[j];
    if(b2.dead||b2.kind!=='W')continue;
    var n=(b2.pts||[]).length;if(n>best){best=n;window.__PB=b2;}}
  return {ok:true,n:r&&r.n,bodies:info,barY:fr.bs[0].y,brush0:[fr.bs[1].x,fr.bs[1].y]};
}"""

READ = r"""()=>{
  var rod=null,pb=window.__PB;
  for(var i=0;i<bodies.length;i++){var b=bodies[i];if(!b.dead&&b.kind==='T')rod=b;}
  var out={};
  if(rod){var a=rodEndWorld(rod,0),b2=rodEndWorld(rod,1);
    out.rodLen=rod.len;out.gap=+Math.hypot(a.x-b2.x,a.y-b2.y).toFixed(2);
    out.e0=[+a.x.toFixed(1),+a.y.toFixed(1)];out.e1=[+b2.x.toFixed(1),+b2.y.toFixed(1)];}
  if(pb)out.brush=[+pb.x.toFixed(1),+pb.y.toFixed(1)];
  return out;}"""


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        st = pg.evaluate(LOAD, INIT)
        print("  装载：n=%s" % st.get("n"))
        for b in st["bodies"]:
            print("   body%d k=%-2s len=%-5s anc=%s ox/oy=%s/%s e0=%s e1=%s"
                  % (b["i"], b["k"], b["len"], b["anc"], b["ox"], b["oy"], b["e0"], b["e1"]))
        print("  录屏第 1 帧：横梁 y=%.1f ｜ 画笔 (%.1f,%.1f) ｜ 期望 |e1−e0| = 170.00"
              % (st["barY"], st["brush0"][0], st["brush0"][1]))
        print("")
        print("  %-7s %-8s %-20s %-20s %-16s" % ("t(s)", "|e1−e0|", "e0", "e1", "画笔质心"))
        for k in range(0, 13):
            r = pg.evaluate(READ)
            print("  %-7.1f %-8.2f %-20s %-20s %-16s"
                  % (k, r.get("gap", -1), str(r.get("e0")), str(r.get("e1")), str(r.get("brush"))))
            pg.wait_for_timeout(1000)
        print("")
        print("  判读：|e1−e0| 若从 170 一路涨到几百 ⇒ 杆**没有**约束住画笔 ⇒ 回放不忠实。")
        print("页内异常：", s.pageerrors[:3])
        print("R143O_BINDCHK_MEASURED: True")


if __name__ == "__main__":
    main()
