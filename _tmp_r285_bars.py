# -*- coding: utf-8 -*-
"""R285 量测：`.mfrac` 分数线的**三种渲染路径**是否都还在（只读，先量后改）。

背景：R132-4 把分数线从 `.mnum` 的 `border-bottom` 改成独立元素 `.fracbar`，
但 `fracInsertBars` **只在 boss 平台构建时**跑 ⇒ 其它路径的 `.mfrac`
（公式菜单、参数面板、热键栏预览、以及 boss 自己的 `bossmeas` 量测域）
可能**丢掉横线**。本仪器逐路径量「横线是否存在」。

判据（每条路径）：`.mfrac` 的分数线**有效可见**。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig              # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

# 对每个 mfrac：量「有可见边框/背景的子孙数」+「.mnum 的 borderBottomWidth」
JF = r"""()=>{
  function barInfo(fr){
    var num=null;
    for(var c=0;c<fr.childNodes.length;c++){
      var nd=fr.childNodes[c];
      if(nd.nodeType===1&&nd.classList&&nd.classList.contains('mnum'))num=nd;
    }
    var cs=num?getComputedStyle(num):null;
    var bw=cs?parseFloat(cs.borderBottomWidth)||0:0;
    var nb=bw>0.3&&cs.borderBottomStyle!=='none'
           &&parseFloat(cs.borderBottomColor.replace(/[^0-9.,]/g,'').split(',')[3]||1)>0;
    /* 独立 .fracbar 元素 */
    var bars=fr.querySelectorAll(':scope > .fracbar,.bcharg.fracbar');
    var be=0,vis=0;
    for(var i=0;i<bars.length;i++){
      be++;
      var r=bars[i].getBoundingClientRect();
      if(r.width>0.5&&r.height>0.2)vis++;
    }
    return {border:bw,hasBorderBar:!!nb,nFracbar:be,nFracbarVis:vis,
            w:+fr.getBoundingClientRect().width.toFixed(2)};
  }
  var out={};
  /* ① 公式菜单（fmgrid 里的 .fmitem .fmname） */
  var menu=document.getElementById('fmgrid');
  var m=[];
  if(menu){
    var fs=menu.querySelectorAll('.mfrac');
    for(var i=0;i<fs.length&&i<6;i++)m.push(barInfo(fs[i]));
  }
  out.menu=m;
  /* ② 参数面板（paramRows 的公式预览，若存在） */
  var pn=document.querySelectorAll('#prows .mfrac');
  var p=[];
  for(var j=0;j<pn.length&&j<6;j++)p.push(barInfo(pn[j]));
  out.panel=p;
  /* ③ 全文任意 .mfrac 统计（含命令面板/提示等） */
  var all=document.querySelectorAll('.mfrac');
  var nB=0,nF=0,nNone=0;
  for(var k=0;k<all.length;k++){
    var bi=barInfo(all[k]);
    if(bi.nFracbarVis>0)nF++;
    else if(bi.hasBorderBar)nB++;
    else nNone++;
  }
  out.all={total:all.length,byBorder:nB,byFracbar:nF,none:nNone};
  return out;
}"""

print("=" * 90)
print("R285 分数线渲染路径")
print("=" * 90)

with Rig(html=HTML) as r:
    pg = r.page
    # 打开公式菜单
    try:
        pg.evaluate("()=>{openFormulaMenu();return 1;}")
    except Exception as e:
        print("  [warn] 菜单打开失败: %s" % e)
    pg.wait_for_timeout(400)
    d = r.probe(JF)
    print("\n① 公式菜单 .mfrac: %s" % d["menu"])
    print("② 参数面板 .mfrac: %s" % d["panel"])
    print("③ 全文 .mfrac 统计: %s" % d["all"])

    # ---- 分路径量分数线：菜单（未插 fracbar）vs boss 平台（插了 fracbar） ----
    per = r.probe(
        """()=>{
          function barOf(fr){
            var num=null;
            for(var c=0;c<fr.childNodes.length;c++){
              var nd=fr.childNodes[c];
              if(nd.nodeType===1&&nd.classList&&nd.classList.contains('mnum'))num=nd;
            }
            var cs=num?getComputedStyle(num):null;
            var bw=cs?(parseFloat(cs.borderBottomWidth)||0):0;
            var bars=fr.querySelectorAll('.bcharg.fracbar');
            var ok=0;
            for(var i=0;i<bars.length;i++){
              var r=bars[i].getBoundingClientRect();
              if(r.width>0.5&&r.height>0.2)ok++;
            }
            return {mnumBorder:bw,fracbar:bars.length,fracbarVis:ok,
                    hasVisual:(bw>0.3)||(ok>0)};
          }
          var menu=document.querySelectorAll('#fmgrid .mfrac');
          var mres=[];
          for(var i=0;i<menu.length&&i<5;i++)mres.push(barOf(menu[i]));
          return {menu:mres,nMenu:menu.length};}""")
    print("\n④ 逐条分数线（菜单，未插 fracbar）: %s  （共 %d 条）"
          % (per["menu"], per["nMenu"]))
    print("\n[errors] %s" % r.errors())
