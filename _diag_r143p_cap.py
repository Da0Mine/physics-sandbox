# -*- coding: utf-8 -*-
"""_diag_r143p_cap.py —— ⑥ 封顶：**量产品真正画出来的那个高度**。

触发这轮的疑点：`_verify_r143o_ui.py` 的截图里，面板画出来的暗色区域从 y=310 一直到 y≈887
（**578px**），而 `#pbox.clientHeight` 读的是 **320**。两者差 258px ⇒ 必须查清
「我的 C1 判据量的是不是产品真正用来画的那个量」（本项目第一纪律）。

本探针**逐字复刻** `_verify_r143o_ui.py` 的流程（clearAll → 造圆 → 右键 → 参数 → 展开物理参数），
然后在**三个时刻**各 dump 一次几何 + 存一张截图：
  ① 刚展开（未滚动）
  ② 把 `#prows` 滚到底（`scrollTop = scrollHeight`）
  ③ 按 `PREP_ONE` 的方式把第 1 个滑块滚进可视区
每次 dump：`#pbox` 的 rect/offset/client/scroll + `overflow` + 全部子元素的 rect/高度/背景色 + `#prows` 的 inline maxHeight。
用法：`python _diag_r143p_cap.py [html]`
"""
import os
import struct
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = os.path.dirname(os.path.abspath(__file__))
VW, VH = 1400, 900

DUMP = r"""(tag)=>{
  function box(el){
    if(!el)return null;
    var r=el.getBoundingClientRect(),cs=getComputedStyle(el);
    return {tag:el.tagName,id:el.id,cls:String(el.className||'').slice(0,40),
            top:+r.top.toFixed(1),bottom:+r.bottom.toFixed(1),h:+r.height.toFixed(1),
            ow:el.offsetWidth,oh:el.offsetHeight,cw:el.clientWidth,ch:el.clientHeight,
            sh:el.scrollHeight,sl:el.scrollLeft,st:el.scrollTop,
            ov:cs.overflowY,pos:cs.position,mh:el.style.maxHeight,
            bg:cs.backgroundColor,disp:cs.display};
  }
  var pb=document.getElementById('pbox'),pr=document.getElementById('prows');
  var kids=[];
  if(pb){var c=pb.children;for(var i=0;i<c.length;i++)kids.push(box(c[i]));}
  /* ★在面板列上逐点问「这里是哪个元素」—— 比数像素更直接地回答「画出来的面板到哪为止」 */
  var probes=[];
  var x=Math.round(pb?pb.getBoundingClientRect().left+pb.getBoundingClientRect().width/2:770);
  for(var y=300;y<900;y+=25){
    var e=document.elementFromPoint(x,y);
    probes.push(y+':'+(e?(e.id||String(e.className||'').slice(0,14)||e.tagName):'null'));
  }
  return {tag:tag,pbox:box(pb),prows:box(pr),pboxKids:kids,
          prowsKids:(pr?pr.children.length:0),
          probeX:x,probes:probes,
          smenuOn:(function(){var m=document.getElementById('smenu');return m?m.classList.contains('on'):null;})(),
          docSH:(document.scrollingElement||document.documentElement).scrollHeight};
}"""

PREP_ONE = r"""(i)=>{
  var ls=document.querySelectorAll('#prows input[type=range]');
  var el=ls[i];if(!el)return null;
  var box=document.getElementById('prows');
  if(box&&box.clientHeight>0){
    var r=el.getBoundingClientRect(),pt=box.getBoundingClientRect();
    if(r.top<pt.top-0.5){box.scrollTop+=(r.top-pt.top);}
    else if(r.bottom>pt.top+box.clientHeight+0.5){
      box.scrollTop+=(r.bottom-(pt.top+box.clientHeight));
    }
  }
  return true;
}"""


def dark_extent(png_path, x):
    """数 x 这一列里「面板暗色」的连续范围（产品真正画出来的高度）。"""
    raw = os.path.join(OUT, "_shot_tmp_cap.raw")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", png_path, "-f", "rawvideo",
                    "-pix_fmt", "rgb24", raw], check=True)
    with open(png_path, "rb") as f:
        w, h = struct.unpack(">II", f.read(33)[16:24])
    with open(raw, "rb") as f:
        d = f.read()
    ys = []
    for y in range(h):
        o = (y * w + x) * 3
        if abs(d[o] - 38) + abs(d[o + 1] - 34) + abs(d[o + 2] - 28) < 40:
            ys.append(y)
    os.remove(raw)
    if not ys:
        return None
    # 取最长连续段
    best = cur = 1
    s = prev = ys[0]
    bs, be = ys[0], ys[0]
    for y in ys[1:]:
        if y == prev + 1:
            cur += 1
            if cur > best:
                best, bs, be = cur, s, y
        else:
            cur, s = 1, y
        prev = y
    return {"top": bs, "bottom": be, "h": best}


def shot(pg, name, x=770):
    p = os.path.join(OUT, name)
    pg.screenshot(path=p)
    return dark_extent(p, x)


def show(d, dr):
    print("   ── %s ──" % d["tag"])
    pb, pr = d["pbox"], d["prows"]
    if pb:
        print("     #pbox  rect=[%.1f,%.1f] h=%.1f ｜ offsetH=%s clientH=%s scrollH=%s ｜ overflowY=%s mh=%r"
              % (pb["top"], pb["bottom"], pb["h"], pb["oh"], pb["ch"], pb["sh"], pb["ov"], pb["mh"]))
    if pr:
        print("     #prows rect=[%.1f,%.1f] h=%.1f ｜ offsetH=%s clientH=%s scrollH=%s scrollTop=%s "
              "｜ overflowY=%s mh=%r ｜ 子元素 %d"
              % (pr["top"], pr["bottom"], pr["h"], pr["oh"], pr["ch"], pr["sh"], pr["st"],
                 pr["ov"], pr["mh"], d["prowsKids"]))
    if dr:
        print("     ★屏幕上画出来的暗色区: y=%d..%d 高=%d" % (dr["top"], dr["bottom"], dr["h"]))
    for k in d["pboxKids"]:
        print("       · %-8s #%-10s %-22s rect=[%7.1f,%7.1f] h=%6.1f ｜ ov=%s bg=%s"
              % (k["tag"], k["id"] or "-", k["cls"], k["top"], k["bottom"], k["h"], k["ov"], k["bg"]))
    print("     试针 x=%d（每 25px 问一次「这里是哪个元素」）：" % d["probeX"])
    row = []
    for p in d["probes"]:
        row.append(p)
        if len(row) == 6:
            print("       " + "  ".join(row))
            row = []
    if row:
        print("       " + "  ".join(row))
    print("     #smenu 还开着 = %s" % d["smenuOn"])


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        # ★★逐字复刻 `_verify_r143o_ui.py`：它**先**开了设置面板、hover 了 `#recqbtn`，
        #   然后才造圆开参数面板（`#smenu` 到底关没关，是本轮要查的一个变量）。
        pg.evaluate("()=>{if(typeof openSettings==='function')openSettings();}")
        pg.wait_for_timeout(400)
        pg.hover("#recqbtn")
        pg.wait_for_timeout(350)
        pg.mouse.move(4, 4)
        pg.wait_for_timeout(300)
        sp = pg.evaluate(r"""()=>{
          try{if(typeof clearAll==='function')clearAll();}catch(e){}
          for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
          if(typeof refreshAllPairs==='function')refreshAllPairs();
          TIME_SCALE=0;
          var r=shapeDefault('circle',620,380);
          var B=mkBoundary(r.pts,{shape:'circle',rad:r.rad,closed:true});
          window.__B=B;paramBody=B;
          return {ok:true,x:B.x,y:B.y};
        }""")
        pg.wait_for_timeout(250)
        pg.mouse.click(sp["x"], sp["y"], button="right")
        pg.wait_for_timeout(350)
        pg.locator('#menu [data-act="param"]').click()
        pg.wait_for_timeout(450)
        print("=" * 90)
        print(" ⑥ 封顶：从 DOM 读数 vs 屏幕上画出来的高度 ｜ %s" % HTML)
        print("=" * 90)

        d0 = pg.evaluate(DUMP, "收起（刚打开）")
        show(d0, shot(pg, "_shot_cap_0.png"))

        pg.evaluate(r"""()=>{
          var hs=document.querySelectorAll('#prows .prow');
          for(var i=0;i<hs.length;i++){
            if((hs[i].textContent||'').indexOf('物理参数')>=0){
              var b=hs[i].querySelector('button');if(b){b.click();return;}}
          }
        }""")
        pg.wait_for_timeout(500)
        d1 = pg.evaluate(DUMP, "展开（未滚动）")
        show(d1, shot(pg, "_shot_cap_1.png"))

        pg.evaluate("()=>{var p=document.getElementById('prows');p.scrollTop=p.scrollHeight;}")
        pg.wait_for_timeout(300)
        d2 = pg.evaluate(DUMP, "展开 + #prows 滚到底")
        show(d2, shot(pg, "_shot_cap_2.png"))

        pg.evaluate(PREP_ONE, 1)
        pg.wait_for_timeout(300)
        d3 = pg.evaluate(DUMP, "展开 + PREP_ONE 把滑块1滚进来")
        show(d3, shot(pg, "_shot_cap_3.png"))

        print("\n  页内异常：%s" % (s.pageerrors[:3] or "无"))
        print("DIAG_DONE")


if __name__ == "__main__":
    main()
