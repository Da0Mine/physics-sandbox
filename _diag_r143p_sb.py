# -*- coding: utf-8 -*-
"""_diag_r143p_sb.py —— ⑦ 滚动条：**找出一个真有判别力的量法**。

背景（已有实测）：`offsetWidth - clientWidth` 在新旧两版**都是 0**
⇒ headless Chromium 用的是**覆盖式滚动条**（不占布局宽度）⇒ 这条量法**没有牙**，作废。

本探针并列试四种量法，看哪一种新旧分得开：
  A. `getComputedStyle(el,'::-webkit-scrollbar').width`（渲染期解析出来的值，不是源文本）
  B. `getComputedStyle(el,'::-webkit-scrollbar-thumb').backgroundColor`
  C. `getComputedStyle(el,'::-webkit-scrollbar-thumb:hover')` 拿不到也没关系
  D. 真截图：数右侧滚动条列上的像素（`#manbody` 右缘 / `.fixtabwrap` 右缘）

用法：`python _diag_r143p_sb.py [html]`
"""
import os
import struct
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = os.path.dirname(os.path.abspath(__file__))

PROBE = r"""()=>{
  function ps(el,sel){
    try{
      var cs=getComputedStyle(el,sel);
      if(!cs)return null;
      return {w:cs.width,h:cs.height,bg:cs.backgroundColor,disp:cs.display,
              br:cs.borderRadius,raw:String(cs.cssText||'').slice(0,200)};
    }catch(e){return {err:String(e).slice(0,80)};}
  }
  var mb=document.getElementById('manbody');
  var fw=document.querySelector('#fixbox .fixtabwrap');
  function one(el){
    if(!el)return null;
    var cs=getComputedStyle(el);
    return {sel:'ok',sb:ps(el,'::-webkit-scrollbar'),th:ps(el,'::-webkit-scrollbar-thumb'),
            tr:ps(el,'::-webkit-scrollbar-track'),
            ow:el.offsetWidth,cw:el.clientWidth,
            gcsWidth:cs.width, ov:cs.overflowY};
  }
  return {man:one(mb),fix:one(fw),
          sheetRules:(function(){
            var out=[],ss=document.styleSheets;
            for(var i=0;i<ss.length;i++){
              var rs;try{rs=ss[i].cssRules;}catch(e){continue;}
              for(var j=0;j<rs.length;j++){
                var t=(rs[j].selectorText||'');
                if(t.indexOf('scrollbar')>=0)out.push(t+' {'+String(rs[j].style.cssText||'').slice(0,80)+'}');
              }
            }
            return out;
          })()};
}"""


def png_wh(p):
    with open(p, "rb") as f:
        h = f.read(33)
    return struct.unpack(">II", h[16:24])


def main():
    print("=" * 78)
    print(" 滚动条量法对比: %s" % HTML)
    print("=" * 78)
    with Suite(html=HTML, viewport=(1400, 900)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate("()=>{if(typeof openSettings==='function')openSettings();}")
        pg.wait_for_timeout(300)
        pg.locator("#bugfixbtn").click()
        pg.wait_for_timeout(400)
        pg.evaluate("()=>{var b=document.getElementById('fixclose');if(b)b.click();}")
        pg.wait_for_timeout(200)
        pg.evaluate("()=>{if(typeof openSettings==='function')openSettings();}")
        pg.wait_for_timeout(200)
        pg.locator("#manualbtn").click()
        pg.wait_for_timeout(700)

        r = pg.evaluate(PROBE)
        for tag in ("man", "fix"):
            o = r[tag]
            print("\n【%s】" % tag)
            if not o:
                print("   元素不存在")
                continue
            print("   ow=%s cw=%s overflowY=%s" % (o["ow"], o["cw"], o["ov"]))
            print("   ::-webkit-scrollbar        = %s" % o["sb"])
            print("   ::-webkit-scrollbar-thumb  = %s" % o["th"])
            print("   ::-webkit-scrollbar-track  = %s" % o["tr"])
        print("\n【stylesheets 里的 scrollbar 规则】%d 条" % len(r["sheetRules"]))
        for x in r["sheetRules"]:
            print("   " + x)

        # D. 真截图 —— 说明书铺满视口，滚动条应在右缘一列
        png = os.path.join(OUT, "_shot_r143p_sb.png")
        raw = os.path.join(OUT, "_shot_r143p_sb.raw")
        pg.screenshot(path=png)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", png, "-f", "rawvideo",
                        "-pix_fmt", "rgb24", raw], check=True)
        w, h = png_wh(png)
        with open(raw, "rb") as f:
            data = f.read()
        print("\n【D 截图右缘像素】%dx%d" % (w, h))
        # 说明书主体底色（浅米色）取样
        print("   x=1400 附近逐列（y=300..306 平均 RGB）：")
        for x in range(w - 20, w):
            acc = [0, 0, 0]
            n = 0
            for y in range(280, 620):
                o = (y * w + x) * 3
                acc[0] += data[o]; acc[1] += data[o + 1]; acc[2] += data[o + 2]
                n += 1
            print("     x=%4d -> (%3d,%3d,%3d)" % (x, acc[0] // n, acc[1] // n, acc[2] // n))
        print("\nDIAG_DONE")


if __name__ == "__main__":
    main()
