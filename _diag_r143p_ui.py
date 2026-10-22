# -*- coding: utf-8 -*-
"""_diag_r143p_ui.py —— R143-p 一次性诊断：**先量后改**。

要量的四件事（都要在改前基线上量一遍，才有阈值余量）：
  ① `#recqbtn` 是否存在 + 与 `#quitipbtn` 的样式是否同源 + 气泡文案
  ② `UPDATE_LOG[0]` / `REC_APP_VER`
  ⑥ 参数面板：收起态 vs 展开态的 `#prows` / `#pbox` 高度、`#prows` 的 overflowY
  ⑦ 三条滚动容器的**渲染滚动条宽度** = `offsetWidth - clientWidth`
     （`.fixtabwrap` = Bug 修复列表｜`#manbody` = 说明书｜`#prows` = 参数面板）

用法：`python _diag_r143p_ui.py [html]`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1400, 900

# ── 参数面板：造一个 W 体、真右键 → 参数 ──────────────────────────────────────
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

MEASURE_PANEL = r"""()=>{
  var pr=document.getElementById('prows'),pb=document.getElementById('pbox');
  if(!pr)return {err:'no-prows'};
  var cs=getComputedStyle(pr);
  function sb(el){
    if(!el)return null;
    var cs2=getComputedStyle(el);
    var bw=(parseFloat(cs2.borderLeftWidth)||0)+(parseFloat(cs2.borderRightWidth)||0);
    return {ow:el.offsetWidth,cw:el.clientWidth,sh:el.scrollHeight,ch:el.clientHeight,
            sbw:el.offsetWidth-el.clientWidth-bw,bw:bw,
            ov:cs2.overflowY,ovx:cs2.overflowX,mh:el.style.maxHeight};
  }
  return {prows:sb(pr),pbox:sb(pb),
          ovY:cs.overflowY, maxH:pr.style.maxHeight,
          physOpen:(typeof physOpenField!=='undefined'&&paramBody)?(physOpenField===paramBody):null,
          baseH:(typeof physBaseH!=='undefined')?physBaseH:null};
}"""


def main():
    print("=" * 78)
    print(" 诊断对象: %s" % HTML)
    print("=" * 78)
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)

        # ── ② 更新记录 ────────────────────────────────────────────────────
        print("\n【② 更新记录】")
        u = pg.evaluate(r"""()=>({
          ver:(typeof REC_APP_VER==='string')?REC_APP_VER:(typeof APP_VER==='string'?APP_VER:null),
          n:(typeof UPDATE_LOG!=='undefined')?UPDATE_LOG.length:null,
          top:(typeof UPDATE_LOG!=='undefined'&&UPDATE_LOG[0])?UPDATE_LOG[0]:null,
          vers:(typeof UPDATE_LOG!=='undefined')?UPDATE_LOG.slice(0,6).map(function(x){return x.v;}):null
        })""")
        print("   REC_APP_VER = %r" % u["ver"])
        print("   UPDATE_LOG 条数 = %s ｜ 前 6 个版本号 = %s" % (u["n"], u["vers"]))
        print("   UPDATE_LOG[0] = %s" % u["top"])

        # ── ① 问号按钮 ────────────────────────────────────────────────────
        print("\n【① 问号按钮】")
        pg.evaluate("()=>{if(typeof openSettings==='function')openSettings();}")
        pg.wait_for_timeout(350)
        q = pg.evaluate(r"""()=>{
          function st(id){
            var b=document.getElementById(id);if(!b)return null;
            var cs=getComputedStyle(b),r=b.getBoundingClientRect();
            return {cls:String(b.className),w:Math.round(r.width),h:Math.round(r.height),
                    radius:cs.borderRadius,fs:cs.fontSize,ff:cs.fontFamily,fw:cs.fontWeight,
                    bg:cs.backgroundColor,bd:cs.borderColor,color:cs.color,
                    pad:cs.padding,ml:cs.marginLeft,mr:cs.marginRight,
                    vis:r.width>0&&r.height>0};
          }
          var bx=document.getElementById('recqbtn');
          var srow=bx?bx.closest('.srow'):null;
          var sib=[];
          if(srow){var c=srow.children;for(var i=0;i<c.length;i++)sib.push((c[i].id||c[i].className)+'='+ (c[i].textContent||'').trim().slice(0,12));}
          return {rec:st('recqbtn'),quit:st('quitipbtn'),
                  slab:srow?((srow.querySelector('.slab')||{}).textContent||'').trim():null,
                  sibs:sib,
                  tx:(typeof QPOP_TEXT!=='undefined'&&QPOP_TEXT.recqbtn)?QPOP_TEXT.recqbtn:null,
                  hasBind:(typeof bindQBtn==='function')};
        }""")
        for k in ("rec", "quit"):
            print("   %s = %s" % (k.upper(), q[k]))
        print("   所在 .srow 的标签 = %r" % q["slab"])
        print("   .srow 子元素 = %s" % q["sibs"])
        print("   QPOP_TEXT.recqbtn = %r" % q["tx"])

        pop = None
        if q["rec"]:
            pg.hover("#recqbtn")
            pg.wait_for_timeout(350)
            pop = pg.evaluate(r"""()=>{
              var p=document.getElementById('qpop'),b=document.getElementById('recqbtn');
              var r=p.getBoundingClientRect();
              return {on:p.classList.contains('on'),btnOn:b.classList.contains('on'),
                      txt:(p.innerHTML||''),plain:(p.textContent||'').trim(),
                      L:Math.round(r.left),T:Math.round(r.top),R:Math.round(r.right),B:Math.round(r.bottom),
                      inVp:r.left>=0&&r.top>=0&&r.right<=window.innerWidth+1&&r.bottom<=window.innerHeight+1};
            }""")
            print("   hover 后：#qpop.on = %s ｜ 按钮 .on = %s ｜ 不出屏 = %s"
                  % (pop["on"], pop["btnOn"], pop["inVp"]))
            print("   气泡文本 = %r" % pop["plain"])
            print("   气泡 HTML = %r" % pop["txt"])
            pg.mouse.move(4, 4)
            pg.wait_for_timeout(300)
            off = pg.evaluate("()=>({on:document.getElementById('qpop').classList.contains('on'),"
                              "b:document.getElementById('recqbtn').classList.contains('on')})")
            print("   移开后 = %s" % off)

        # ── ⑦a Bug 修复列表 滚动条 ────────────────────────────────────────
        print("\n【⑦a Bug 修复列表 滚动条】")
        try:
            pg.locator("#bugfixbtn").click()
            pg.wait_for_timeout(500)
            f = pg.evaluate(r"""()=>{
              var el=document.querySelector('#fixbox .fixtabwrap');
              if(!el)return {err:'no-fixtabwrap'};
              var cs=getComputedStyle(el);
              var bw=(parseFloat(cs.borderLeftWidth)||0)+(parseFloat(cs.borderRightWidth)||0);
              return {ow:el.offsetWidth,cw:el.clientWidth,sh:el.scrollHeight,ch:el.clientHeight,
                      sbw:el.offsetWidth-el.clientWidth-bw,ov:cs.overflowY,vis:el.offsetHeight>0};
            }""")
            print("   %s" % f)
        except Exception as ex:
            print("   打不开（%s）" % str(ex)[:90])
        pg.evaluate("()=>{var b=document.getElementById('fixclose');if(b)b.click();}")
        pg.wait_for_timeout(300)

        # ── ⑦b 说明书 滚动条 ─────────────────────────────────────────────
        print("\n【⑦b 说明书 滚动条】")
        pg.evaluate("()=>{if(typeof openSettings==='function')openSettings();}")
        pg.wait_for_timeout(300)
        mb = pg.evaluate("()=>{var b=document.getElementById('manualbtn');return !!b;}")
        print("   #manualbtn 存在 = %s" % mb)
        try:
            pg.locator("#manualbtn").click()
            pg.wait_for_timeout(600)
            m = pg.evaluate(r"""()=>{
              var el=document.getElementById('manbody');
              if(!el)return {err:'no-manbody'};
              var cs=getComputedStyle(el);
              var bw=(parseFloat(cs.borderLeftWidth)||0)+(parseFloat(cs.borderRightWidth)||0);
              var f=document.querySelector('#manual .mfoot');
              return {ow:el.offsetWidth,cw:el.clientWidth,sh:el.scrollHeight,ch:el.clientHeight,
                      sbw:el.offsetWidth-el.clientWidth-bw,ov:cs.overflowY,vis:el.offsetHeight>0,
                      ncard:document.querySelectorAll('#manbody .mcard').length,
                      foot:!!f, footTxt:f?(f.textContent||'').trim():null};
            }""")
            print("   %s" % m)
        except Exception as ex:
            print("   打不开（%s）" % str(ex)[:90])
        pg.evaluate("()=>{var b=document.getElementById('manclose');if(b)b.click();}")
        pg.wait_for_timeout(300)

        # ── ⑥ 参数面板高度 ───────────────────────────────────────────────
        print("\n【⑥ 参数面板高度（收起 → 展开 → 再收起）】")
        sp = pg.evaluate(SETUP_PANEL)
        pg.wait_for_timeout(250)
        pg.mouse.click(sp["x"], sp["y"], button="right")
        pg.wait_for_timeout(350)
        try:
            pg.locator('#menu [data-act="param"]').click()
        except Exception as ex:
            print("   !! 打不开参数菜单：%s" % str(ex)[:80])
        pg.wait_for_timeout(500)

        a = pg.evaluate(MEASURE_PANEL)
        print("   刚打开（物理参数收起）= %s" % a)
        # 真点「物理参数」折叠块
        pg.evaluate(r"""()=>{
          var hs=document.querySelectorAll('#prows .prow');
          for(var i=0;i<hs.length;i++){
            if((hs[i].textContent||'').indexOf('物理参数')>=0){
              var b=hs[i].querySelector('button');if(b){b.click();return 'clicked';}}
          }
          return 'notfound';
        }""")
        pg.wait_for_timeout(500)
        b = pg.evaluate(MEASURE_PANEL)
        print("   展开「物理参数」后     = %s" % b)
        # 再收起
        pg.evaluate(r"""()=>{
          var hs=document.querySelectorAll('#prows .prow');
          for(var i=0;i<hs.length;i++){
            if((hs[i].textContent||'').indexOf('物理参数')>=0){
              var b=hs[i].querySelector('button');if(b){b.click();return 'clicked';}}
          }
          return 'notfound';
        }""")
        pg.wait_for_timeout(500)
        c = pg.evaluate(MEASURE_PANEL)
        print("   再收起                = %s" % c)

        if not a.get("err") and not b.get("err") and not c.get("err"):
            print("\n   ── 关键读数 ──")
            print("   #pbox  高: 收起 %s → 展开 %s → 收起 %s"
                  % (a["pbox"]["ow"] and a["pbox"]["ch"], b["pbox"]["ch"], c["pbox"]["ch"]))
            print("   #prows 高: 收起 %s → 展开 %s → 收起 %s ｜ maxHeight=%r/%r/%r"
                  % (a["prows"]["ow"] and a["prows"]["ch"], b["prows"]["ch"], c["prows"]["ch"],
                     a["prows"]["mh"], b["prows"]["mh"], c["prows"]["mh"]))
            print("   #prows scrollHeight: 收起 %s → 展开 %s ｜ clientHeight: 收起 %s → 展开 %s"
                  % (a["prows"]["sh"], b["prows"]["sh"], a["prows"]["ch"], b["prows"]["ch"]))
            print("   #prows 滚动条宽: 收起 %s → 展开 %s ｜ overflowY=%s"
                  % (a["prows"]["sbw"], b["prows"]["sbw"], a["prows"]["ov"]))
            print("   #prows scrollHeight>clientHeight 展开时 = %s"
                  % (b["prows"]["sh"] > b["prows"]["ch"] + 1))
            print("   physBaseH = %s ｜ physOpen = %s/%s/%s"
                  % (a["baseH"], a["physOpen"], b["physOpen"], c["physOpen"]))

        # ── 滑块几何（⑥ 封顶后到底谁被裁掉） ─────────────────────────────
        print("\n【滑块几何（展开态）】")
        pg.evaluate(r"""()=>{
          var hs=document.querySelectorAll('#prows .prow');
          for(var i=0;i<hs.length;i++){
            if((hs[i].textContent||'').indexOf('物理参数')>=0){
              var b=hs[i].querySelector('button');if(b){b.click();return 'clicked';}}
          }
          return 'notfound';
        }""")
        pg.wait_for_timeout(500)
        sl = pg.evaluate(r"""()=>{
          var pr=document.getElementById('prows'),pb=document.getElementById('pbox');
          var prr=pr.getBoundingClientRect(),pbr=pb.getBoundingClientRect();
          var ls=document.querySelectorAll('#prows input[type=range]'),out=[];
          for(var i=0;i<ls.length;i++){
            var el=ls[i],r=el.getBoundingClientRect(),cs=getComputedStyle(el);
            var mn=+el.min||0,mx=+el.max||100,v=+el.value||0;
            var p=(mx>mn)?(v-mn)/(mx-mn):0.5;
            /* 用 elementFromPoint 判「这个滑块能不能被点到」（口径同 L 系列那条纪律） */
            var cx=r.left+r.width*0.5,cy=r.top+r.height*0.5;
            var hit=document.elementFromPoint(cx,cy);
            out.push({i:i,top:+r.top.toFixed(1),bottom:+r.bottom.toFixed(1),
                      left:+r.left.toFixed(1),width:+r.width.toFixed(1),h:+cs.height.replace('px',''),
                      inProws:(r.top>=prr.top-1&&r.bottom<=prr.bottom+1),
                      inBox:(r.top>=pbr.top-1&&r.bottom<=pbr.bottom+1),
                      tx:Math.round(r.left+2+(r.width-4)*p),
                      ax:Math.round(r.left+2+(r.width-4)*0.85),
                      hit:(hit&&hit.id)?hit.id:((hit&&hit.className)?String(hit.className).slice(0,20):String(hit&&hit.tagName))});
          }
          return {n:ls.length,prows:{top:+prr.top.toFixed(1),bottom:+prr.bottom.toFixed(1),
                                     ch:pr.clientHeight,sh:pr.scrollHeight,st:pr.scrollTop,
                                     sbw:pr.offsetWidth-pr.clientWidth},
                  pbox:{top:+pbr.top.toFixed(1),bottom:+pbr.bottom.toFixed(1)},items:out};
        }""")
        print("   #prows rect=%s ｜ #pbox rect=%s ｜ 共 %d 个滑块"
              % (sl["prows"], sl["pbox"], sl["n"]))
        for it in sl["items"]:
            print("     滑块%d top=%.1f bottom=%.1f left=%.1f w=%.1f h=%s ｜在prows内=%s ｜在box内=%s "
                  "｜ tx=%d 命中元素=%s"
                  % (it["i"], it["top"], it["bottom"], it["left"], it["width"], it["h"],
                     it["inProws"], it["inBox"], it["tx"], it["hit"]))


        print("\n  页面异常：%s" % (s.pageerrors[:3] or "无"))
        print("DIAG_DONE")


if __name__ == "__main__":
    main()
