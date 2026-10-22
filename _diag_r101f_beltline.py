# -*- coding: utf-8 -*-
"""_diag_r101f_beltline.py —— R101④「中间那条横线」的**像素级尺子**。

为什么必须量像素：那条线是 canvas 规范里「同一条 path 里第二个 arc 会自动接上第一个
arc 的终点」补出来的 —— JS 钩子（moveTo/lineTo/arc）**根本看不到它**，
`_diag_r101b_belt.py` 的旧 B1 判据（查两个整圆之间有没有 lineTo）因此报「违规 0 处」而实际有线。
唯一诚实的量法：让产品把带子画到一张干净画布上，然后**数那一行上的墨色像素**。

做法：清屏 → 铺白 → 只调 `drawBeltBody(B,false)` → 读 y = 带子中线那一行的像素。
判据：
  L1 中线那一行、两滚轮之间，**没有任何**「中性暗色」像素（max(r,g,b) < 90）。
     —— 人字纹是青绿/赭（max 通道 ≥124），描边墨色是 (38,34,28)，两者可凭「中性且暗」分开，
        所以这条判据不会被合法的纹路误伤。
  L2 反证：同一个夹具把**人字纹关掉**（conv=0 ⇒ 纹路仍在原地、只是不动）不影响结论；
     另外单量一次「把两个 arc 塞回同一条 path」的对照（变异体 mut_r101_lineback）必须红。
  L3 上下带面那条描边（y=±hh）必须**在**（否则「没线」可能是因为整条带子没画出来）。
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R101f belt-line pixel baseline: %s" % HTML)

# 把带子单独画到干净画布上，再逐行读像素。返回三行统计：
#   mid  : y = B.y（带子中线，用户看到那条横线的地方）
#   top  : y = B.y - hh（上带面描边，必须存在）
#   blank: y = B.y - hh - 40（带子外，必须纯白 —— 用来证明「白底确实是白的」）
# 另给 mid 行的「两滚轮之间」区域单独计数：两个滚轮整圆本身**合法地**在 y=0 处穿过
# （圆心 ±ex、半径 r=hh ⇒ 它们在 y=0 的极左/极右点各留一小簇墨），必须在判据里排除掉，
# 否则「修好了」也会因为那 4 簇各 ~3.5px 的墨而假红（第一版判据就是这么栽的：修后 14 个
# 暗像素全来自滚轮自身，最长 run 只有 4px，而**真横线**是 run=39）。
PIX = """()=>{
  ensureMatter&&ensureMatter();clearAll();
  var B=placeDevice('belt',500,400);
  window.__B=B;
  var cw=cv.width,ch=cv.height;
  cvx.save();
  cvx.setTransform(1,0,0,1,0,0);
  cvx.clearRect(0,0,cw,ch);
  cvx.fillStyle='#ffffff';cvx.fillRect(0,0,cw,ch);
  cvx.restore();
  drawBeltBody(B,false);
  var r0=B.hh, ex=B.hw-B.hh;
  var midL=Math.round(B.x-(ex-r0-8)), midR=Math.round(B.x+(ex-r0-8));   // 两滚轮**之间**（排除滚轮本身）
  var scan=function(yy){
    var y=Math.round(yy);
    if(y<0||y>=ch)return null;
    var d=cvx.getImageData(0,y,cw,1).data, dark=0, run=0, best=0, first=-1, last=-1;
    var mid=0,midrun=0,midbest=0,midfirst=-1,midlast=-1;
    for(var x=0;x<cw;x++){
      var r=d[x*4],g=d[x*4+1],b=d[x*4+2];
      var isDark=(Math.max(r,g,b)<90);
      if(isDark){dark++;if(first<0)first=x;last=x;run++;if(run>best)best=run;}else run=0;
      if(x>=midL&&x<=midR){
        if(isDark){mid++;if(midfirst<0)midfirst=x;midlast=x;midrun++;if(midrun>midbest)midbest=midrun;}
        else midrun=0;
      }
    }
    return {y:y,dark:dark,run:best,first:first,last:last,
            mid:mid,midrun:midbest,midfirst:midfirst,midlast:midlast};
  };
  var out={cw:cw,ch:ch,dpr:(window.devicePixelRatio||1),
           bx:+B.x.toFixed(2),by:+B.y.toFixed(2),hw:B.hw,hh:B.hh,ex:+ex.toFixed(2),
           midL:midL,midR:midR,
           mid:scan(B.y),top:scan(B.y-B.hh),bot:scan(B.y+B.hh),blank:scan(B.y-B.hh-40)};
  return out;}"""


def beltline_group(s, pg):
    """R101 整轮探针的一个组：由 `_probe_r101.py` 在**已开好的** Suite 上调用。
    本文件仍可独立运行（`main()` 会自己开 Suite 再调它）。
    改造是纯机械的，见 `_tmp_mk_group_r101.py` 的文件头。"""
    d = pg.evaluate(PIX)
    print("  画布 %sx%s dpr=%s；带子 c=(%s,%s) hw=%s hh=%s ex=%s；"
          "「两滚轮之间」= x∈[%s,%s]"
          % (d["cw"], d["ch"], d["dpr"], d["bx"], d["by"], d["hw"], d["hh"], d["ex"],
             d["midL"], d["midR"]))
    for k in ("blank", "top", "mid", "bot"):
        r = d[k]
        print("  %-5s y=%-4s 暗像素=%-4s 最长暗run=%-4s x∈[%s,%s]   之间: 暗=%-4s run=%-3s x∈[%s,%s]"
              % (k, r["y"] if r else "-", r["dark"] if r else "-",
                 r["run"] if r else "-", r["first"] if r else "-", r["last"] if r else "-",
                 r["mid"] if r else "-", r["midrun"] if r else "-",
                 r["midfirst"] if r else "-", r["midlast"] if r else "-"))
    m = d["mid"]
    s.chk("L0 白底确实是白的（带子外那一行全白）", d["blank"]["dark"] == 0,
          "blank 暗像素=%s" % d["blank"]["dark"])
    s.chk("L3 上下带面描边存在（top/bot 各 > 100 暗像素）",
          d["top"]["dark"] > 100 and d["bot"]["dark"] > 100,
          "top=%s bot=%s" % (d["top"]["dark"], d["bot"]["dark"]))
    s.chk("L1 带子中线、**两滚轮之间**一个中性暗色像素都没有（= 那条横线没了）",
          m["mid"] == 0,
          "之间 x∈[%s,%s]：暗像素=%s 最长run=%s（修前实测 暗≈200 / run≈39；"
          "滚轮自身极点的墨在两簇、已排除在窗口外）" % (d["midL"], d["midR"], m["mid"], m["midrun"]))
    s.chk("L2 中线全行的最长连续暗 run ≤ 10px（横线特征 = 一条长 run）",
          m["run"] <= 10, "最长 run=%s（修前 39；修后应只剩滚轮极点的 ~4px）" % m["run"])
    s.chk("L4 参照量：上带面描边的暗像素横向跨度 ≈ 2·ex",
          -6 <= (d["top"]["last"] - d["top"]["first"]) - 2 * d["ex"] <= 24,
          "跨度=%s 期望≈%.0f（多出的是两端滚轮描边的圆头）"
          % (d["top"]["last"] - d["top"]["first"], 2 * d["ex"]))
    s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
    s.skip_report()

def main(viewport=(1400, 900), html=None):
    with Suite(viewport=viewport, html=html or HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        beltline_group(s, pg)
        s.skip_report()
    return not s.failed


if __name__ == "__main__":
    ok = main()
    print("R101F_BELTLINE_DIAG_OK: %s" % ok)
