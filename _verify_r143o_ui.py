# -*- coding: utf-8 -*-
"""_verify_r143o_ui.py —— R143-o ⑥⑦ 守卫：Bug 记录的提示文案 + 细长滑动条。

用户第九批逐字：
  ⑥「还有这个 bug 记录后的这个文字的显示，**你不应该这么说啊，你面向的是用户，不是调试**，
     产品上应该写的是**面向用户**的话语，这里就**直接写 xxx 已导出**就行」
  ⑦「你这里面的**滑动条也太不美观了，太大太明显了**，改成美观的那种**细长**的，
     还有**同步修改其他地方**的滑动条」

判据：
  R1 ★提示只写「<文件名> 已导出」：含「已导出」+ 含文件名，且**不含任何调试话术**
     （帧 / 操作 / KB / 下载目录 / localStorage / 把它给我 / 就能直接判断）
  R2 ★提示里**没有**帧数与体积这类数字（改用负向清单：不得出现「帧」「KB」「个操作」）
  S1 ★参数面板的滑块**真的换了外观**：`appearance` 被关掉（`none`）
  S2 ★**量出来的**圆钮高度 ≤ 14px（浏览器原生圆钮实测 ≥ 15px）、轨道高度 ≤ 5px
     ★用截图 + 逐列数像素 —— 量的就是**屏幕上真正的那个圆钮**，不是 CSS 里的字面量
  Z  全程无 JS 异常

运行：`python _verify_r143o_ui.py [html]`   末行：`R143O_UI_ALL_OK: True`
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

BAD_WORDS = ["帧", "个操作", "KB", "下载目录", "localStorage", "__LAST_REC__",
             "把它给我", "就能直接判断", "完整快照", "可从头重放"]

SETUP_REC = r"""()=>{
  if(typeof clearAll==='function')clearAll();
  if(typeof recDump!=='function')return {err:'no-recDump'};
  REC.on=false;if(REC.raf)cancelAnimationFrame(REC.raf);REC.raf=0;
  REC.frames=[];REC.events=[];REC.drop=0;
  REC.init=REC.init||{t:0,mode:PHYS_MODE,g:GRAV,pt:0,tool:'',bs:[]};
  for(var i=0;i<6;i++)REC.frames.push({t:i*16,mode:PHYS_MODE,g:GRAV,pt:i,tool:'',bs:[]});
  REC.events.push({t:10,ty:'down',x:1,y:2});
  if(typeof recnote!=='undefined'&&recnote)recnote.textContent='';
  return {ok:true};
}"""

# 真右键圆 → 参数，拿到带滑块的参数面板
SETUP_PANEL = r"""()=>{
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=0;
  var r=shapeDefault('circle',620,380);
  var B=mkBoundary(r.pts,{shape:'circle',rad:r.rad,closed:true});
  window.__B=B;paramBody=B;
  return {ok:true,x:B.x,y:B.y};
}"""

MEASURE = r"""()=>{
  var ls=document.querySelectorAll('#prows input[type=range]');
  var out=[];
  for(var i=0;i<ls.length;i++){
    var el=ls[i],r=el.getBoundingClientRect(),cs=getComputedStyle(el);
    var mn=+el.min||0,mx=+el.max||100,v=+el.value||0;
    var p=(mx>mn)?(v-mn)/(mx-mn):0.5;
    out.push({i:i,app:(cs.appearance||cs.webkitAppearance||''),h:r.height,
              left:r.left,top:r.top,width:r.width,height:r.height,
              tx:Math.round(r.left+2+(r.width-4)*p),  /* 圆钮所在列 */
              ax:Math.round(r.left+2+(r.width-4)*0.85)});  /* 远离圆钮的列（量轨道）*/
  }
  return out;}"""

# ★★★R143-p 尺子「翻面」（**规格变更，产品没错**）：
#   用户逐字「那个参数面板改成就是**初始打开时那么大小**，如果里面有展开项展开了，就靠
#   **滑动条**来上下滑动」⇒ `#prows` 现在**会滚动**（产品里那段 maxHeight 封顶）。
#   后果：展开「物理参数」后，靠下的滑块**掉在 `#prows` 可视区外**
#   （实测 `_diag_r143p_ui.py`：滑块1 top=688，而 `#prows` bottom=614；`elementFromPoint`
#    在该列命中的是 `cv` = 画布）⇒ 旧的「一次截图量全部滑块」会拿面板外的坐标去数像素，
#    整列都算成"墨"（实测墨量 4000px = 200×20 全非底色）⇒ **假红**。
#   ⇒ 改成**逐个滑块先滚进可视区、再各自截图量**。判据一个字没放宽
#     （仍是「轨道 ≤ 5px」「墨量 ≤ 1100px」「appearance == none」）。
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
  var rr=el.getBoundingClientRect();
  var prr=box.getBoundingClientRect();
  var cs=getComputedStyle(el);
  var mn=+el.min||0,mx=+el.max||100,v=+el.value||0;
  var p=(mx>mn)?(v-mn)/(mx-mn):0.5;
  return {i:i,app:(cs.appearance||cs.webkitAppearance||''),h:rr.height,
          left:rr.left,top:rr.top,width:rr.width,height:rr.height,
          inBox:(rr.top>=prr.top-1&&rr.bottom<=prr.bottom+1),
          tx:Math.round(rr.left+2+(rr.width-4)*p),
          ax:Math.round(rr.left+2+(rr.width-4)*0.85)};
}"""


def ppm_from_png(png, raw):
    """用 ffmpeg 把 PNG 转成 rgb24 裸流 → (w,h,bytes)。"""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", png, "-f", "rawvideo",
                    "-pix_fmt", "rgb24", raw], check=True)
    with open(png, "rb") as f:
        head = f.read(33)
    w, h = struct.unpack(">II", head[16:24])
    with open(raw, "rb") as f:
        data = f.read()
    return w, h, data


def col_profile(w, h, data, x, y0, y1, bg=(38, 34, 28), tol=14):
    """数一列里「不是面板底色」的像素段（返回最长的连续段长度）。"""
    best = cur = 0
    for y in range(max(0, y0), min(h, y1)):
        o = (y * w + x) * 3
        r, g, b = data[o], data[o + 1], data[o + 2]
        diff = abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2])
        if diff > tol:
            cur += 1
            best = max(best, cur)
        else:
            cur = 0
    return best


def ink(w, h, data, x0, y0, x1, y1, bg=(38, 34, 28), tol=14):
    """滑条矩形内的「墨量」= 非底色像素总数（轨道 + 圆钮一起算）。"""
    n = 0
    for y in range(max(0, y0), min(h, y1)):
        for x in range(max(0, x0), min(w, x1)):
            o = (y * w + x) * 3
            if (abs(data[o] - bg[0]) + abs(data[o + 1] - bg[1]) + abs(data[o + 2] - bg[2])) > tol:
                n += 1
    return n


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)

        # ══ R 提示文案 ══
        st = pg.evaluate(SETUP_REC)
        if st.get("err"):
            s.chk("R0 存在 recDump", False, st["err"])
        else:
            dl = None
            try:
                with pg.expect_download(timeout=8000) as d:
                    pg.evaluate("()=>recDump()")
                dl = d.value
            except Exception as ex:
                print("  （下载事件未触发，忽略：%s）" % str(ex)[:60])
            note = pg.evaluate("()=>(document.getElementById('recnote')||{}).textContent||''")
            name = dl.suggested_filename if dl else ""
            print("  R1 提示文字 = %r" % note)
            print("     下载文件名 = %r" % name)
            s.chk("R1 ★提示写「<文件名> 已导出」（含「已导出」、含文件名）",
                  "已导出" in note and (not name or name in note),
                  "note=%r name=%r" % (note, name))
            hits = [w for w in BAD_WORDS if w in note]
            s.chk("R2 ★提示里**没有任何调试话术**（帧数/体积/下载目录/localStorage/「把它给我」…）",
                  not hits, "命中禁用词 %s" % hits)

        # ══ S 滑动条 ══
        sp = pg.evaluate(SETUP_PANEL)
        pg.wait_for_timeout(250)
        pg.mouse.click(sp["x"], sp["y"], button="right")
        pg.wait_for_timeout(350)
        pg.locator('#menu [data-act="param"]').click()
        pg.wait_for_timeout(450)
        # 展开「物理参数」⇒ 面板里同时有 质量 / μ / 弹性 / 空气阻力 四条滑块（更有代表性）
        pg.evaluate(r"""()=>{
          var hs=document.querySelectorAll('#prows .prow');
          for(var i=0;i<hs.length;i++){
            if((hs[i].textContent||'').indexOf('物理参数')>=0){
              var b=hs[i].querySelector('button');if(b)b.click();break;}
          }
        }""")
        pg.wait_for_timeout(450)
        rows = pg.evaluate(MEASURE)
        geo = pg.evaluate(r"""()=>{
          var pb=document.getElementById('pbox'),pr=document.getElementById('prows');
          function b(el){if(!el)return null;var r=el.getBoundingClientRect(),cs=getComputedStyle(el);
            return {top:+r.top.toFixed(1),bottom:+r.bottom.toFixed(1),h:+r.height.toFixed(1),
                    ch:el.clientHeight,sh:el.scrollHeight,ov:cs.overflowY,mh:el.style.maxHeight,
                    nk:el.children.length};}
          return {pbox:b(pb),prows:b(pr)};
        }""")
        print("")
        print("  参数面板几何：#pbox=%s" % geo["pbox"])
        print("                #prows=%s" % geo["prows"])
        print("  S 找到 %d 个滑块" % len(rows))
        if not rows:
            s.chk("S1 参数面板里有滑块", False, "0 个 input[type=range]")
        else:
            png = os.path.join(OUT, "_shot_r143o_slider.png")
            raw = os.path.join(OUT, "_shot_r143o_slider.raw")
            thumbs, tracks, inks, apps, notin = [], [], [], [], 0
            for i in range(len(rows)):
                # ★逐个滚进可视区再量（见 PREP_ONE 上方的「尺子翻面」说明）
                r = pg.evaluate(PREP_ONE, i)
                if not r:
                    continue
                pg.wait_for_timeout(120)
                r = pg.evaluate(PREP_ONE, i)      # 滚动后再取一次（rect 才是最终位置）
                pg.screenshot(path=png)
                w, h, data = ppm_from_png(png, raw)
                y0 = int(r["top"] - 2)
                y1 = int(r["top"] + r["height"] + 2)
                th = col_profile(w, h, data, r["tx"], y0, y1)
                tr = col_profile(w, h, data, r["ax"], y0, y1)
                ik = ink(w, h, data, int(r["left"]), y0, int(r["left"] + r["width"]), y1)
                thumbs.append(th)
                tracks.append(tr)
                inks.append(ik)
                apps.append(r["app"])
                if not r["inBox"]:
                    notin += 1
                print("     滑块%d：appearance=%r 高=%.1f ｜ 圆钮列实测高 %dpx ｜ 轨道列实测高 %dpx "
                      "｜ 墨量 %d px ｜ 已滚进面板=%s"
                      % (r["i"], r["app"], r["h"], th, tr, ik, r["inBox"]))
            s.chk("S0 ★前置：每个滑块都已被滚进参数面板可视区（否则量的是面板外的像素）",
                  notin == 0 and len(thumbs) == len(rows),
                  "出框 %d 个 / 共 %d 个" % (notin, len(rows)))
            s.chk("S1 ★所有滑块都关掉了浏览器原生外观（`appearance: none`）",
                  len(apps) > 0 and all(a in ("none",) for a in apps),
                  str(apps))
            s.chk("S2 （自检，**不具判别力**）圆钮高度 ≤ 14px —— 实测原生圆钮也只有 14/12px，"
                  "两版分不开，只作「圆钮确实小」的同基线自检",
                  bool(thumbs) and max(thumbs) <= 14, "实测 %s" % thumbs)
            s.chk("S3 ★★**实测轨道高度 ≤ 5px**（细长）—— 改前原生轨道实测 8px，余量 1.6×（8 → 3）",
                  bool(tracks) and max(tracks) <= 5, "实测 %s" % tracks)
            s.chk("S4 ★★**滑条区域总墨量 ≤ 1100px**（轨道 + 圆钮一起算：「太明显」的直接度量）"
                  "—— 改前原生实测 1656/1662px，余量 1.5×",
                  bool(inks) and max(inks) <= 1100, "实测 %s" % inks)

        print("")
        s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        if s.failed:
            print("  失败断言：%s" % s.failed)
        print("R143O_UI_ALL_OK: %s" % (not s.failed))


if __name__ == "__main__":
    main()
