# -*- coding: utf-8 -*-
"""_verify_r143p_ui.py —— R143-p 守卫（第十批 ①②⑥⑦）。

用户第十批逐字：
  ①「在bug记录那里增加一个**问号按钮的说明**，**样式同上面的交互模式的那个一样**，
     说明：记录过程最好**完整复现整个bug**，最长时间不超过**30秒**，如果你有什么好想法的话
     也可以在这里**提交**awa」
★2026-11-25 用户：「有了建议板块了，所以那里面的说什么有什么好的建议之类的这句话给删掉」
   ⇒ 已删掉「如果你有什么好想法的话也可以在这里提交awa」，要点从 3 个变 2 个。
  ②「在更新记录里面**新加一条**：**增加了说明书**」
  ⑥「还有那个参数面板改成就是**初始打开时那么大小**，如果里面有展开项展开了，就**靠滑动条
     来上下滑动**」
  ⑦「还有那个**滑动条**的样式你也没改啊，那个 **bug修复列表**，和**说明书**里面的都还是
     以前的老滑动条」（用户澄清：「滑动条」= **滚动条**，不是参数滑块）

判据（每条都对着改前备份 `backups/index_20261016_R143o_584546b1_final.html` 量过余量）：
  A1 ★`#recqbtn` 存在、正圆、可见
  A2 ★**样式与「交互模式」那个问号同源**：与 `#quitipbtn` 关键计算样式**逐项相等**
     （只允许 `margin-left:auto` 不同 —— 那是把它顶到行最右用的）
  A3 ★与「Bug 记录」`.slab`、`#bugfixbtn` **同一个 `.srow`**（标签在最前）+ `?` 在**本行末尾**
  A4 ★文案登记在 `QPOP_TEXT.recqbtn`（同一条 `#qpop` 通路，不是另造气泡）
  A5 ★桌面**悬浮**即弹气泡（`#qpop.on`）且不出屏
  A6 ★文案 == `QPOP_TEXT.recqbtn` **逐字**，且含两个要点（完整复现整个bug / 30秒）★2026-11-25 用户要求删掉「有什么好想法也在这里提交」半句
  A7 ★鼠标移开 ⇒ 气泡与按钮态一起收起
  A8 ★★气泡**不遮挡**同一行的「Bug 修复列表」、也没把它变成点不到
     —— 与 R143-o 的 S20（气泡压在存档面板的 ✕ 上）是**同一类**缺陷
  B1 ★`UPDATE_LOG[0]` == R145 且 items 含「增加了说明书」
  B2 ★`REC_APP_VER` == `UPDATE_LOG[0].v`（红点判据的唯一真源）
  C1 ★展开「物理参数」后 `#pbox` 高度 == **刚打开时**的高度（差 ≤ 2px）——改前 320→574（差 254）
  C1b ★★**屏幕上画出来的**面板高度也不变（差 ≤ 3px）—— 与 C1 是**两条独立来源**（DOM + 像素）
  C1c 自检（**无判别力**）：像素量的高度与 DOM 的 `#pbox` 高度一致（±3px）—— 只证明"尺子量的就是那块面板"
  C2 ★展开后 `#prows` 的 clientHeight == 收起态高度（差 ≤ 2px）——改前 248→502
  C3 ★展开后 `#prows` 真的溢出（`scrollHeight > clientHeight + 20`）且 `overflowY=='auto'`
  D1 ★Bug 修复列表 `.fixtabwrap` 的滚动条换成 8px 细条 + 圆头（改前 `auto` + 透明 thumb）
  D2 ★说明书 `#manbody` 同上
  D3 ★参数面板 `#prows`（深底）同上，且**换浅色 thumb**（深底上墨色看不出来）
  Z  全程无 JS 异常

★★⑦ 的量法是怎么定下来的（**两条路都被实测否掉，别再回头走**）：
  · 路 1「布局宽度」`offsetWidth-clientWidth`：**两版都读 0** —— headless Chromium 用
    **覆盖式滚动条**（不占布局），无判别力 ⇒ 只留一条**如实标注的自检**，不当牙用。
  · 路 2「截图数像素」：也读不到 —— 覆盖式滚动条**空闲时根本不画**（改后 x=1380..1399、
    y=280..620 全是纸色 (244,241,234)），同样无判别力。
  · 活下来的路 3：`getComputedStyle(el,'::-webkit-scrollbar').width` —— 这是**样式引擎渲染期
    解析出来的值**，不是读源文本。改前 `auto` / thumb `rgba(0,0,0,0)` / 样式表 0 条规则；
    改后 `8px` / thumb `rgba(38,34,28,.22)` / 规则 7 条。**新旧分得开**。
  ★实测量到的怪癖（别被读数吓到）：查 `::-webkit-scrollbar-thumb` 时 Chromium **忽略
    `:hover` 这一层**、直接取级联里**靠后**那条 ⇒ 读到的是 `.-thumb:hover` 的值
    （`.38` / 浅色 `.36`），不是 `.22` / `.20`。**对判据无害**：两条规则**同色系**，
    断言只写「含 `38, 34, 28`」/「含 `244, 241, 234`」，改哪条都成立。
    但**别**把断言写成 `== 'rgba(38,34,28,0.22)'` —— 那条会红。

★★⑥ 的尺子自己骗过一次，如实记下来（**别再用松口径量面板**）：
  `#pbox.clientHeight` 只是 DOM 读数。为了「量产品**真正画出来**的那个量」，我又拿像素独立量了一遍 ——
  第一版口径写成「该列上**非页面底色**的上下缘」，读数 **596px**（真值 320）：那个窗口把**地面/阴影**
  一起算了进去（截图里 y=630 以下其实是 (204,200,194)/(238,235,228) 这类页面底色的过渡色）。
  ⇒ 差点据此去改产品。**修法 = 把口径从「非底色」收紧成「面板墨色 `(38,34,28)` ±40」**，
    同一份截图上立刻对上：改前 320→**574**、改后 320→320，与 DOM 逐位一致。
  ★这是本项目「**尺子自己会骗人**」那一族的第 N 例 —— 通则：**阈值别卡在"非背景"这种松口径上，
    要卡成"就是这个东西本身的那个颜色"。**

★★★① 的 `?` 位置是我**先做错、再被自己的截图抓到**的（记下来别再犯）：
  第一版把 `?` 插在**标签与「Bug 修复列表」之间**（理由"它说明的是记录这件事"），
  而 `#qpop` 是**从按钮右侧**（`btn.right+10`）往右展开的固定浮层 ⇒ **气泡正好压住「Bug 修复列表」**
  （`elementFromPoint` 那一格当场命中 `#qpop` 而不是按钮）。
  ⇒ 判据 A8 就是这条教训的产物；同时把 `?` 挪到**行末尾**（与「交互模式」那行 `[标签][控件][?]` 同构）。
  ★通则：**插一个会弹浮层的控件时，先问"它弹的方向上有没有别的东西"**；
    **改 UI 必须自己先看画面** —— 这一条是"看图"看出来的，DOM 层面的 A1~A4 全是绿的。

运行：`python _verify_r143p_ui.py [html]`   末行：`R143P_UI_ALL_OK: True`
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


def ppm_from_png(png, raw):
    """用 ffmpeg 把 PNG 转成 rgb24 裸流 → (w,h,bytes)。"""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", png, "-f", "rawvideo",
                    "-pix_fmt", "rgb24", raw], check=True)
    with open(png, "rb") as f:
        w, h = struct.unpack(">II", f.read(33)[16:24])
    with open(raw, "rb") as f:
        data = f.read()
    return w, h, data


def panel_dark_span(png, raw, x, y_lo, y_hi, tol=40):
    """★R143-p：**屏幕上真正画出来的**面板高度（墨色 `(38,34,28)` 在该列上的上下缘）。

    ★为什么必须有这一条：`#pbox.clientHeight` 只是 **DOM 读数**，而 ⑥ 要保证的是
      「用户**看到的**界面停在初始大小」⇒ 按本项目第一纪律，再拿**像素**独立量一遍。
      两条独立来源（DOM + 像素）同时成立才算量准。
      ★实测标定：同一份截图上 `#pbox` 的 rect 是 [310, 630]，像素量出来是 310..629 ⇒ 对上了。
      ★取 `min/max` 而不是「最长连续段」：面板里的文字/滑块是**浅色**，会把连续段打断。
      ★别用「非页面底色」这种松口径 —— 我第一版就是那么写的，把地面/阴影一起算了进去，
        读数 596px（真值 320）⇒ **尺子自己骗人**，差点据此改产品。
    """
    w, h, data = ppm_from_png(png, raw)
    ys = []
    for y in range(max(0, y_lo), min(h, y_hi)):
        o = (y * w + x) * 3
        if abs(data[o] - 38) + abs(data[o + 1] - 34) + abs(data[o + 2] - 28) < tol:
            ys.append(y)
    if not ys:
        return None
    return {"top": min(ys), "bottom": max(ys), "h": max(ys) - min(ys) + 1}


def painted_panel(pg, tag):
    """截图 + 数像素：屏幕上面板真正画出来的高度。返回 (几何, 像素量)。"""
    g = pg.evaluate("""()=>{var r=document.getElementById('pbox').getBoundingClientRect();
        return {x:Math.round(r.left+r.width/2),t:Math.round(r.top),
                b:Math.round(r.bottom),h:Math.round(r.height)};}""")
    png = os.path.join(OUT, "_shot_r143p_panel_%s.png" % tag)
    pg.screenshot(path=png)
    sp = panel_dark_span(png, os.path.join(OUT, "_shot_r143p_panel_%s.raw" % tag),
                         g["x"], g["t"] - 40, g["t"] + g["h"] + 40)
    return g, sp

# 用户逐字给的三个要点（①）
REC_POINTS = ["完整复现整个bug", "30秒"]

# 面板基准读数探测（收起 → 展开 共用）
MEASURE_PANEL = r"""()=>{
  var pr=document.getElementById('prows'),pb=document.getElementById('pbox');
  if(!pr||!pb)return {err:'no-panel'};
  var cs=getComputedStyle(pr);
  return {prows:{ow:pr.offsetWidth,ch:pr.clientHeight,sh:pr.scrollHeight,
                 ov:cs.overflowY,mh:pr.style.maxHeight},
          pbox:{ow:pb.offsetWidth,ch:pb.clientHeight,sh:pb.scrollHeight},
          physOpen:(typeof physOpenField!=='undefined'&&typeof paramBody!=='undefined'&&paramBody)
                   ?(physOpenField===paramBody):null};
}"""

# 滚动条：样式引擎渲染期解析出来的伪元素样式（见文件头「量法」）
SB_PROBE = r"""()=>{
  function sb(el){
    if(!el)return {has:false};
    var cs=getComputedStyle(el),a=getComputedStyle(el,'::-webkit-scrollbar'),
        t=getComputedStyle(el,'::-webkit-scrollbar-thumb');
    return {has:true,w:a.width,h:a.height,thumb:t.backgroundColor,thumbBR:t.borderRadius,
            sbw:el.offsetWidth-el.clientWidth,ow:el.offsetWidth,cw:el.clientWidth,
            ov:cs.overflowY,vis:el.offsetHeight>0};
  }
  return {man:sb(document.getElementById('manbody')),
          fix:sb(document.querySelector('#fixbox .fixtabwrap')),
          prows:sb(document.getElementById('prows'))};
}"""


def toggle_phys(pg):
    """真点「物理参数」折叠块那一行的按钮（不是改内部变量）。"""
    return pg.evaluate(r"""()=>{
      var hs=document.querySelectorAll('#prows .prow');
      for(var i=0;i<hs.length;i++){
        if((hs[i].textContent||'').indexOf('物理参数')>=0){
          var b=hs[i].querySelector('button');if(b){b.click();return 'clicked';}}
      }
      return 'notfound';
    }""")


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)

        # ══════════════ ② 更新记录 ══════════════
        print("\n══ ② 更新记录 ══")
        u = pg.evaluate(r"""()=>({
          ver:(typeof REC_APP_VER==='string')?REC_APP_VER:null,
          n:(typeof UPDATE_LOG!=='undefined')?UPDATE_LOG.length:0,
          top:(typeof UPDATE_LOG!=='undefined'&&UPDATE_LOG[0])?UPDATE_LOG[0]:null
        })""")
        print("   REC_APP_VER=%r 条数=%s UPDATE_LOG[0]=%s" % (u["ver"], u["n"], u["top"]))
        top = u["top"] or {}
        items = top.get("items") or []
        s.chk("B1 ★更新记录新增一条「增加了说明书」（最新一条）",
              top.get("v") == "R145" and any("增加了说明书" in str(x) for x in items),
              "v=%r items=%s" % (top.get("v"), items))
        s.chk("B2 ★REC_APP_VER == 最新一条版本号（红点判据的唯一真源）",
              bool(u["ver"]) and u["ver"] == top.get("v"),
              "REC_APP_VER=%r 最新=%r" % (u["ver"], top.get("v")))

        # ══════════════ ① 问号按钮 ══════════════
        print("\n══ ① Bug 记录的问号说明 ══")
        pg.evaluate("()=>{if(typeof openSettings==='function')openSettings();}")
        pg.wait_for_timeout(400)
        q = pg.evaluate(r"""()=>{
          function st(id){
            var b=document.getElementById(id);if(!b)return null;
            var cs=getComputedStyle(b),r=b.getBoundingClientRect();
            return {cls:String(b.className),w:Math.round(r.width),h:Math.round(r.height),
                    radius:cs.borderRadius,fs:cs.fontSize,ff:cs.fontFamily,fw:cs.fontWeight,
                    bg:cs.backgroundColor,bd:cs.borderColor,color:cs.color,pad:cs.padding,
                    ml:cs.marginLeft,mr:cs.marginRight,vis:(r.width>0&&r.height>0&&r.top>=0)};
          }
          var bx=document.getElementById('recqbtn');
          var srow=bx?bx.closest('.srow'):null,sibs=[];
          if(srow){var c=srow.children;for(var i=0;i<c.length;i++)
            sibs.push({id:c[i].id||'',cls:String(c[i].className),txt:(c[i].textContent||'').trim()});}
          return {rec:st('recqbtn'),quit:st('quitipbtn'),
                  slab:srow?(((srow.querySelector('.slab')||{}).textContent)||'').trim():null,
                  hasBtn:!!document.getElementById('bugfixbtn'),sibs:sibs,
                  /* ★R143-q：`?` 必须**紧贴标签**、修复列表**仍在最右** —— 用几何量出来，
                     不只是看 DOM 顺序（`margin-*:auto` 一变顺序对但位置不对）。 */
                  recRight:(function(){var b=document.getElementById('recqbtn');
                    return b?Math.round(b.getBoundingClientRect().right):null;})(),
                  fixLeft:(function(){var b=document.getElementById('bugfixbtn');
                    return b?Math.round(b.getBoundingClientRect().left):null;})(),
                  fixRight:(function(){var b=document.getElementById('bugfixbtn');
                    return b?Math.round(b.getBoundingClientRect().right):null;})(),
                  rowRight:srow?Math.round(srow.getBoundingClientRect().right):null,
                  tx:(typeof QPOP_TEXT!=='undefined')?QPOP_TEXT.recqbtn:null};
        }""")
        rec, quit = q["rec"], q["quit"]
        print("   recqbtn = %s" % rec)
        print("   quitipbtn = %s" % quit)
        print("   .srow 标签=%r  子元素=%s" % (q["slab"], [(x["id"], x["txt"]) for x in q["sibs"]]))
        s.chk("A1 ★Bug 记录那一行有 `#recqbtn` 问号按钮（`.qbtn` 正圆、可见）",
              bool(rec) and "qbtn" in rec["cls"] and rec["w"] == rec["h"] and rec["w"] > 0
              and rec["vis"] and rec["radius"] == "50%",
              str(rec))
        KEYS = ["w", "h", "radius", "fs", "ff", "fw", "bg", "bd", "color", "pad"]
        diff = []
        if rec and quit:
            for k in KEYS:
                if rec[k] != quit[k]:
                    diff.append("%s: rec=%r quit=%r" % (k, rec[k], quit[k]))
        s.chk("A2 ★样式与「交互模式」那个问号**同源**（尺寸/圆角/字号/字色/底色… 逐项相等；"
              "唯一允许不同的是**一条 `auto` 外边距** —— 它只负责把按钮顶到该在的位置，"
              "不算样式差异）",
              bool(rec) and bool(quit) and not diff
              and ((rec.get("ml", "0px") != "0px") != (rec.get("mr", "0px") != "0px")),
              "差异=%s ｜ ml=%s mr=%s" % (diff, rec and rec.get("ml"), rec and rec.get("mr")))
        srow_ids = [x["id"] for x in q["sibs"]]
        s.chk("A3 ★与「Bug 记录」标签、`#bugfixbtn` 同属一个 `.srow`（标签最前）+ "
              "`?` **紧贴标签**、修复列表**仍在最右**（R143-q 用户拍板：「还是加在标题的旁边，"
              "不要把那个 bug 列表按钮给挤走了」）",
              q["slab"] == "Bug 记录" and srow_ids[:1] == [""]
              and srow_ids[1:2] == ["recqbtn"]
              and srow_ids[-1] == "bugfixbtn"
              and (q.get("recRight") or 0) < (q.get("fixLeft") or 0) - 20
              and abs((q.get("fixRight") or 0) - (q.get("rowRight") or 0)) <= 2,
              "标签=%r 子=%s ｜ ?右缘=%s 修复列表=[%s,%s] 行右缘=%s"
              % (q["slab"], srow_ids, q.get("recRight"),
                 q.get("fixLeft"), q.get("fixRight"), q.get("rowRight")))
        s.chk("A4 ★文案登记在 `QPOP_TEXT.recqbtn`（同一条 `#qpop` 通路，不是另造气泡）",
              bool(q["tx"]), "QPOP_TEXT.recqbtn=%r" % q["tx"])

        pop = None
        if rec:
            pg.hover("#recqbtn")
            pg.wait_for_timeout(350)
            pop = pg.evaluate(r"""()=>{
              var p=document.getElementById('qpop'),b=document.getElementById('recqbtn');
              var r=p.getBoundingClientRect();
              return {on:p.classList.contains('on'),btnOn:b.classList.contains('on'),
                      html:p.innerHTML,plain:(p.textContent||'').trim(),
                      inVp:r.left>=0&&r.top>=0&&r.right<=window.innerWidth+1
                           &&r.bottom<=window.innerHeight+1};
            }""")
            print("   hover 后 on=%s btnOn=%s 不出屏=%s" % (pop["on"], pop["btnOn"], pop["inVp"]))
            print("   气泡文本=%r" % pop["plain"])
            s.chk("A5 ★桌面**悬浮**即弹气泡（不是点击）且气泡不出屏",
                  pop["on"] and pop["btnOn"] and pop["inVp"], str(pop)[:160])
            s.chk("A6 ★弹的就是用户逐字给的那句话（与 `QPOP_TEXT.recqbtn` 一字不差 + 含两要点 %s）"
                  % REC_POINTS,
                  pop["html"] == (q["tx"] or "")
                  and all(p in pop["plain"] for p in REC_POINTS),
                  "html=%r tx=%r" % (pop["html"], q["tx"]))
            # ★★A8：气泡**不许压住本行的「Bug 修复列表」** —— 与 R143-o S20（气泡压在存档面板的 ✕ 上）
            #   是同一类缺陷。第一版把 `?` 插在标签与按钮**之间**，气泡从按钮右侧展开 ⇒ 正好盖住按钮
            #   （截图实锤）。把 `?` 挪到行末尾之后，气泡展开在行的右外侧、什么都不挡。
            ov = pg.evaluate(r"""()=>{
              var p=document.getElementById('qpop').getBoundingClientRect();
              var b=document.getElementById('bugfixbtn').getBoundingClientRect();
              function hit(a,c){return !(a.right<c.left||a.left>c.right||a.bottom<c.top||a.top>c.bottom);}
              var e=document.elementFromPoint(b.left+b.width/2,b.top+b.height/2);
              return {overlap:hit(p,b),
                      hitBtn:!!(e&&(e.id==='bugfixbtn'||(e.closest&&e.closest('#bugfixbtn')))),
                      pop:[Math.round(p.left),Math.round(p.top),Math.round(p.right),Math.round(p.bottom)],
                      btn:[Math.round(b.left),Math.round(b.top),Math.round(b.right),Math.round(b.bottom)]};
            }""")
            print("   气泡=%s ｜ 修复列表=%s ｜ 重叠=%s ｜ 按钮中心命中自己=%s"
                  % (ov["pop"], ov["btn"], ov["overlap"], ov["hitBtn"]))
            s.chk("A8 ★★气泡**不遮挡**同一行的「Bug 修复列表」（也不把它变成点不到）"
                  "—— 同 R143-o S20 那类缺陷",
                  ov["overlap"] is False and ov["hitBtn"] is True, str(ov))
        else:
            s.chk("A5 ★桌面**悬浮**即弹气泡（不是点击）且气泡不出屏", False, "无 #recqbtn")
            s.chk("A6 ★弹的就是用户逐字给的那句话 + 含两要点", False, "无 #recqbtn")

        if rec:
            pg.mouse.move(4, 4)
            pg.wait_for_timeout(350)
            off = pg.evaluate("()=>({on:document.getElementById('qpop').classList.contains('on'),"
                              "b:document.getElementById('recqbtn').classList.contains('on')})")
            s.chk("A7 ★鼠标移开 ⇒ 气泡与按钮态一起收起",
                  off["on"] is False and off["b"] is False, str(off))

        # ══════════════ ⑦a Bug 修复列表滚动条 ══════════════
        print("\n══ ⑦a Bug 修复列表滚动条 ══")
        pg.evaluate("()=>{if(typeof openSettings==='function')openSettings();}")
        pg.wait_for_timeout(300)
        try:
            pg.locator("#bugfixbtn").click()
            pg.wait_for_timeout(500)
            f1 = pg.evaluate(SB_PROBE)["fix"]
        except Exception as ex:
            f1 = {"has": False, "err": str(ex)[:80]}
        print("   %s" % f1)
        s.chk("D1a ★Bug 修复列表的滚动条被换成 **8px 细条**（改前 `auto`=原生粗条）",
              f1.get("has") and f1.get("w") == "8px", str(f1))
        s.chk("D1b ★圆头 + 有可见的墨色 thumb（改前 thumb 是 `rgba(0,0,0,0)` 全透明）",
              f1.get("has") and f1.get("thumbBR") == "99px"
              and "38, 34, 28" in str(f1.get("thumb")), str(f1.get("thumb")))
        pg.evaluate("()=>{var b=document.getElementById('fixclose');if(b)b.click();}")
        pg.wait_for_timeout(300)

        # ══════════════ ⑦b 说明书滚动条 ══════════════
        print("\n══ ⑦b 说明书滚动条 ══")
        pg.evaluate("()=>{if(typeof openSettings==='function')openSettings();}")
        pg.wait_for_timeout(300)
        try:
            pg.locator("#manualbtn").click()
            pg.wait_for_timeout(700)
            m1 = pg.evaluate(SB_PROBE)["man"]
        except Exception as ex:
            m1 = {"has": False, "err": str(ex)[:80]}
        print("   %s" % m1)
        s.chk("D2 ★说明书的滚动条也被换成 **8px 细条**（改前 `auto`）",
              m1.get("has") and m1.get("w") == "8px" and m1.get("ov") == "auto",
              str(m1))
        s.chk("D2 自检（**无判别力**）：布局宽度差 —— 覆盖式滚动条两版都读 0，只作同基线自检",
              m1.get("has") and m1.get("sbw") == 0, "实测 sbw=%s" % m1.get("sbw"))
        # （⑤「下载按钮挪到说明书末尾右下」由 `_verify_r143m_manual.py` 的 A9 钉着，不在这里重复。）
        pg.evaluate("()=>{var b=document.getElementById('manclose');if(b)b.click();}")
        pg.wait_for_timeout(300)

        # ══════════════ ⑥ 参数面板高度 + ⑦c 深色面板滚动条 ══════════════
        print("\n══ ⑥ 参数面板高 × 滚动条 ══")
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
        opened = True
        try:
            pg.locator('#menu [data-act="param"]').click()
        except Exception as ex:
            opened = False
            print("   !! 参数面板没打开：%s" % str(ex)[:80])
        pg.wait_for_timeout(500)
        a = pg.evaluate(MEASURE_PANEL) if opened else {"err": "closed"}
        s.chk("C0 前置：刚打开参数面板时「物理参数」**收着**（基准才干净）",
              (not a.get("err")) and a["physOpen"] is False, str(a.get("physOpen")))
        # ★像素基线（刚打开、收起态）—— 屏幕上面板真正画出来的高度
        pb0, px0 = (painted_panel(pg, "collapsed") if opened else (None, None))
        print("   刚打开：DOM #pbox h=%s ｜ 像素画出来 h=%s（rect=%s）"
              % (a["pbox"]["ch"] if not a.get("err") else "?",
                 px0 and px0["h"], px0))
        tog = toggle_phys(pg)
        pg.wait_for_timeout(500)
        b = pg.evaluate(MEASURE_PANEL) if opened else {"err": "closed"}
        pb1, px1 = (painted_panel(pg, "expanded") if opened else (None, None))
        c = None
        if tog == "clicked" and not b.get("err") and b["physOpen"] is True:
            toggle_phys(pg)
            pg.wait_for_timeout(500)
            c = pg.evaluate(MEASURE_PANEL)
        print("   收起=%s" % (a.get("pbox"),))
        print("   展开=%s" % (b.get("pbox"),))
        print("   再收=%s" % (c.get("pbox") if c else None))
        if a.get("err") or b.get("err"):
            for nm in ("C1", "C2", "C3", "D3"):
                s.chk("%s ★（前置失败：参数面板打不开）" % nm, False, str(a)[:100])
        else:
            d1 = b["pbox"]["ch"] - a["pbox"]["ch"]
            print("   #pbox 高：刚打开 %s → 展开 %s（差 %+d）｜改前 320 → 574（差 +254）"
                  % (a["pbox"]["ch"], b["pbox"]["ch"], d1))
            print("   #prows ch：收起 %s → 展开 %s ｜sh 展开 %s ｜overflowY=%s ｜maxH=%r"
                  % (a["prows"]["ch"], b["prows"]["ch"], b["prows"]["sh"],
                     b["prows"]["ov"], b["prows"]["mh"]))
            s.chk("C1 ★★展开「物理参数」后**面板高度 == 刚打开时**（差 ≤ 2px）——"
                  "改前会撑高 254px",
                  abs(d1) <= 2, "刚打开 %s → 展开 %s（差 %+d）"
                  % (a["pbox"]["ch"], b["pbox"]["ch"], d1))
            # ★C1b：**像素**独立量一遍（第一纪律：量产品真正用来画的那个量）
            if px0 and px1:
                dpx = px1["h"] - px0["h"]
                print("   像素：刚打开 y=%d..%d h=%d ｜ 展开 y=%d..%d h=%d（差 %+d）｜改前 320 → 574"
                      % (px0["top"], px0["bottom"], px0["h"],
                         px1["top"], px1["bottom"], px1["h"], dpx))
                s.chk("C1b ★★**屏幕上画出来的**面板高度也不变（差 ≤ 3px）"
                      "——DOM 与像素两条独立来源",
                      abs(dpx) <= 3, "像素 %s → %s（差 %+d）"
                      % (px0["h"], px1["h"], dpx))
                s.chk("C1c ★自检（**无判别力**）：像素量的面板高度与 DOM 的 `#pbox` 高度一致"
                      "（±3px）—— 只是证明「尺子量的就是那块面板」，不当牙用",
                      abs(px0["h"] - a["pbox"]["ch"]) <= 3, "像素 %s vs DOM %s"
                      % (px0["h"], a["pbox"]["ch"]))
            else:
                s.chk("C1b ★★**屏幕上画出来的**面板高度也不变（差 ≤ 3px）", False, "没截到图")
                s.chk("C1c ★自检（**无判别力**）：像素 vs DOM 一致（±3px）", False, "没截到图")
            s.chk("C2 ★★展开后 `#prows` 的 clientHeight 仍 == 收起态（差 ≤ 2px）——改前 248 → 502",
                  abs(b["prows"]["ch"] - a["prows"]["ch"]) <= 2 and b["prows"]["mh"] != "",
                  "收起 %s → 展开 %s ｜ maxHeight=%r"
                  % (a["prows"]["ch"], b["prows"]["ch"], b["prows"]["mh"]))
            s.chk("C3 ★★展开后**真的溢出**（`scrollHeight > clientHeight + 20`）且 `overflowY=='auto'`"
                  "—— 这才是「靠滑动条上下滑动」",
                  b["prows"]["sh"] > b["prows"]["ch"] + 20 and b["prows"]["ov"] == "auto",
                  "sh=%s ch=%s ov=%s" % (b["prows"]["sh"], b["prows"]["ch"], b["prows"]["ov"]))
            pr3 = pg.evaluate(SB_PROBE)["prows"]
            print("   #prows 滚动条 = %s" % pr3)
            s.chk("D3 ★参数面板（深底）的滚动条也是 8px 细条，且 thumb **换浅色**"
                  "（深底上墨色 thumb 看不出来）",
                  pr3.get("has") and pr3.get("w") == "8px"
                  and "244, 241, 234" in str(pr3.get("thumb")), str(pr3))

        print("")
        s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        if s.failed:
            print("  失败断言：%s" % s.failed)
        print("R143P_UI_ALL_OK: %s" % (not s.failed))


if __name__ == "__main__":
    main()
