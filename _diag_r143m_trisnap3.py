# -*- coding: utf-8 -*-
"""诊断（不入幕）：直角符号的**两档**可见性 —— 预热（淡墨）/ 吸附（红）。

用户第七批：「这个功能怎么还是没有（拖角 90° 吸附 + 红色直角标记）」。

`_diag_r143m_trisnap2.py` 已证明：可达方向 4/4 命中，**朝外拖的两档几何上到不了 90°**。
本轮补的「预热档」要让用户**在 90° 附近就看到反馈**，所以本探针把它量出来：

  A 拖到角 ≈ 82°（离 90 差 ~8°，**还在吸附窗内**？——不，8 < 10 ⇒ 会直接吸附）
      ⇒ 所以取两个采样点：
      A1 角 ∈ (10, 20] 区间（预热档）⇒ **灰 > 0 且 红 = 0**
      A2 角 = 90.000（吸附档）       ⇒ **红 > 0**
  B 负对照：不拖（静止）⇒ 灰 = 0 且 红 = 0

灰判定：`rgba(120,116,108,0.55)` 压在浅米底 `#F4F1EA` 上 ≈ (176,172,164) —— 三通道几乎相等且明显暗于底色。
红判定：沿用项目红 (178,58,46)。

末行：`R143M_TRISNAP3_MEASURED: True`
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = os.path.dirname(os.path.abspath(__file__))
VW, VH = 1400, 900

SAME = open("_diag_r143m_trisnap2.py", encoding="utf-8").read()
SETUP = SAME.split('SETUP = r"""', 1)[1].split('"""', 1)[0]
READ = SAME.split('READ = r"""', 1)[1].split('"""', 1)[0]

PIX = r"""()=>{
  var c=document.getElementById('cv'),g=c.getContext('2d');
  var W=c.width,H=c.height,d=g.getImageData(0,0,W,H).data,red=0,grey=0,samp=[];
  for(var i=0;i<d.length;i+=4){
    var r=d[i],gg=d[i+1],b=d[i+2],a=d[i+3];
    if(a<200)continue;
    if(r>120&&r<230&&gg<110&&b<110&&(r-gg)>60&&(r-b)>60){red++;continue;}
    /* 底色 #F4F1EA / 墨线（深）都跳过；剩下的就是"画上去的其它颜色"（灰标记 / 金手柄） */
    var isBg=(Math.abs(r-244)<5&&Math.abs(gg-241)<5&&Math.abs(b-234)<5);
    var isInk=(r<80&&gg<80&&b<80);
    if(isBg||isInk)continue;
    if(samp.length<14)samp.push([r,gg,b]);
    if(Math.abs(r-gg)<20&&Math.abs(gg-b)<22&&r>=60&&r<240)grey++;
  }
  return {red:red,grey:grey,samp:samp,size:[W,H]};}"""


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        st = pg.evaluate(SETUP)
        hs = st["handles"]
        print("  默认三角形角 = %s  窗口 进%s°/出%s°/预热%s°"
              % ([round(v, 2) for v in st["angles"]], st["snapDeg"], st["snapOut"],
                 pg.evaluate("()=>W_TRI_PRE_DEG")))
        # 静默负对照
        base = pg.evaluate(PIX)
        print("  B 静止（不拖）：红=%d 灰=%d（灰是『墨线抗锯齿边缘』的基线，不是标记）"
              % (base["red"], base["grey"]))

        qi = 0
        sx, sy = hs[qi]
        m1, m2 = hs[(qi + 1) % 3], hs[(qi + 2) % 3]
        mx, my = (m1[0] + m2[0]) / 2.0, (m1[1] + m2[1]) / 2.0
        ux, uy = mx - sx, my - sy
        L = math.hypot(ux, uy) or 1
        ux, uy = ux / L, uy / L
        pg.mouse.move(sx, sy)
        pg.wait_for_timeout(80)
        pg.mouse.down()
        pg.wait_for_timeout(60)

        soft = None
        hard = None
        for i in range(1, 26):
            pg.mouse.move(sx + ux * 5 * i, sy + uy * 5 * i)
            pg.wait_for_timeout(24)
            r = pg.evaluate(READ)
            a = r["a"][qi]
            if soft is None and 10.5 < abs(a - 90.0) <= 19.5:
                # ★鼠标停住再读：canvas 上的像素是**上一帧渲染**的结果，
                #   move 后只等 24ms 有可能还停在"角还在区间外"的那一帧上（第一版灰=0 就是这个原因）。
                #   停住期间渲染照跑（frame() 每帧 render），画面会刷成当前状态。
                pg.wait_for_timeout(160)
                pg.screenshot(path=os.path.join(OUT, "_shot_r143m_tri_soft.png"))
                px = pg.evaluate(PIX)
                cond = pg.evaluate(r"""()=>{var B=window.__T;
                  var i9=parseInt(String(grab.edge||'').slice(1),10);
                  var aa=wTriAngles(B),a9=aa?aa[i9]:null;
                  var dev=(a9==null)?999:Math.abs(a9-90);
                  var hard=(B._tri90!=null&&(B._tri90|0)===i9);
                  return {edge:grab.edge,i9:i9,a9:a9,dev:dev,pre:W_TRI_PRE_DEG,
                          hard:hard,soft:(!hard&&dev<=W_TRI_PRE_DEG),
                          gk:grab.kind,same:(grab.obj===B)};}""")
                soft = (a, px["red"], px["grey"], r["t90"], cond, px)
            if hard is None and r["t90"] is not None:
                pg.wait_for_timeout(120)
                px = pg.evaluate(PIX)
                hard = (a, px["red"], px["grey"], r["t90"])
            if soft and hard:
                break
        pg.mouse.up()
        pg.wait_for_timeout(60)

        print("")
        if soft:
            print("  A1 预热档：角=%6.3f（离 90 差 %.2f°）⇒ 红=%d 灰=%d   _tri90=%s"
                  % (soft[0], abs(soft[0] - 90), soft[1], soft[2], soft[3]))
            print("       页内条件：%s" % soft[4])
            print("       画布 %s  非底色非墨非红的像素样本：%s" % (soft[5]["size"], soft[5]["samp"]))
            print("       ★灰标记的存在性 = 拖动中灰数 − 静止基线灰数 = %d − %d = %d"
                  % (soft[2], base["grey"], soft[2] - base["grey"]))
        else:
            print("  A1 预热档：没抓到采样点（角没经过 10~20° 区间）")
        if hard:
            print("  A2 吸附档：角=%6.3f ⇒ 红=%d 灰=%d   _tri90=%s"
                  % (hard[0], hard[1], hard[2], hard[3]))
        else:
            print("  A2 吸附档：没吸附上")
        print("")
        print("  判别：A1 应 灰>0 且 红=0 ｜ A2 应 红>0 ｜ B 应 红=灰=0")
        print("页内异常：", s.pageerrors[:3])
        print("R143M_TRISNAP3_MEASURED: True")


if __name__ == "__main__":
    main()
