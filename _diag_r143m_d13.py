# -*- coding: utf-8 -*-
"""诊断（不入册）：`_verify_r61.py` 的 **D13 间歇性红** 的机制定位。

现象：`点地面「长度 length」行的「默认」⇒ 290 → 290` —— 单跑 1 红 1 绿（R143-l 那次是 FLAKY）。
本探针把 D13 那一段**逐字照抄**下来（GRD_ARM / GRD_READ），在同一会话里连做 6 次，
每次把「点击前后」的现场全打出来：

  · 按钮矩形 + **`elementFromPoint(中心)`** 是谁（点没点到底？是不是被面板/手柄盖住？）
  · 点击前 / 后 `paramV(G,'gndlen')`
  · 点击后该行还在不在、值文本是什么
  · 面板矩形（位置有没有在两次读取之间变过）

判据（打印即可，本文件只做定位，不下结论）：
  · 若 `elementFromPoint` **不是**那个按钮 ⇒ 「按不到」（R143-l 同类：别的层盖住）
  · 若 `elementFromPoint` 是按钮、但值没变 ⇒ 「点到了但没生效」（产品侧）
  · 若 rect 在两次读之间**变了** ⇒ 面板在帧间重排 ⇒ 点空

末行：`R143M_D13_MEASURED: True`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1400, 900

# ↓↓↓ 与 _verify_r61.py 的 GRD_ARM **逐字相同**（纪律：复现别人的夹具必须逐字照抄）↓↓↓
GRD_ARM = r"""()=>{
  var out={err:null,cfg:{},rect:null};
  try{
    var G=placeDevice('ground',700,600);
    if(!G){out.err='placeDevice("ground") 没造出地面';return out;}
    window.__G=G;openParams(G);
    out.cfg={def:PARAM_DEFS.gndlen.def,
             spawn:(typeof GROUND_SPAWN_LEN!=='undefined')?GROUND_SPAWN_LEN:null,
             born:paramV(G,'gndlen')};
    // ★先 arm 成非默认值（不 arm 就是瞎判据）
    applyParam(G,PARAM_DEFS.gndlen,PARAM_DEFS.gndlen.def+30);
    renderParamPanel();
    out.armed=paramV(G,'gndlen');
    var ids=paramDef(G),rs=prows.children,pr=[];
    for(var i=0;i<rs.length;i++)if((' '+rs[i].className+' ').indexOf(' prow ')>-1)pr.push(rs[i]);
    for(var j=0;j<pr.length;j++){
      if(ids[j]!=='gndlen')continue;
      var bs=pr[j].getElementsByTagName('button');
      for(var b=0;b<bs.length;b++)if(bs[b].textContent==='默认'){
        var bb=bs[b].getBoundingClientRect();
        out.rect={x:bb.x+bb.width/2,y:bb.y+bb.height/2};}
    }
    if(!out.rect)out.err='没找到 gndlen 行的「默认」按钮';
  }catch(e){out.err=String(e)+' @ '+(e&&e.stack?String(e.stack).split('\n')[1]:'');}
  return out;
}"""
GRD_READ = r"""()=>({v:paramV(window.__G,'gndlen'),len:window.__G.len})"""

# ↓↓↓ 诊断用：把「现场」一次取全（r61 里没有这些，所以它是瞎的）↓↓↓
SITE = r"""([x,y])=>{
  var e=document.elementFromPoint(x,y);
  var pb=document.getElementById('pbox'),pr=pb.getBoundingClientRect();
  var ids=paramDef(window.__G),rs=prows.children,prs=[],row=null,btn=null,br=null;
  for(var i=0;i<rs.length;i++)if((' '+rs[i].className+' ').indexOf(' prow ')>-1)prs.push(rs[i]);
  for(var j=0;j<prs.length;j++){
    if(ids[j]!=='gndlen')continue;
    row=prs[j];
    var bs=row.getElementsByTagName('button');
    for(var b=0;b<bs.length;b++)if(bs[b].textContent==='默认')btn=bs[b];
  }
  if(btn){var q=btn.getBoundingClientRect();br=[+q.x.toFixed(1),+q.y.toFixed(1),+q.width.toFixed(1),+q.height.toFixed(1)];}
  return {at:(x==null)?null:(e?{tag:e.tagName,cls:String(e.className||''),
                  txt:(e.textContent||'').slice(0,10),
                  isTheBtn:(e===btn),inPbox:!!e.closest('#pbox')}:null),
          panelOn:pb.classList.contains('on'),
          panelRect:[Math.round(pr.x),Math.round(pr.y),Math.round(pr.width),Math.round(pr.height)],
          panelStyle:[pb.style.left,pb.style.top],
          rowN:prs.length, rowLabs:(function(){var a=[];for(var i=0;i<prs.length;i++){
            var l=prs[i].querySelector('.plab');a.push(l?l.textContent:null);}return a;})(),
          btnRect:br,
          disp:(row&&row.querySelector('.prval'))?row.querySelector('.prval').textContent:null,
          v:paramV(window.__G,'gndlen'),
          gIsStatic:!!(window.__G.mb&&window.__G.mb.isStatic),
          gPos:(window.__G.mb)?[+window.__G.mb.position.x.toFixed(1),+window.__G.mb.position.y.toFixed(1)]:null};}"""


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        bad = 0
        for k in range(1, 7):
            g = pg.evaluate(GRD_ARM)
            if g.get("err"):
                print("  run%d GRD_ARM 失败：%s" % (k, g["err"])); bad += 1; continue
            r0 = g["rect"]
            before = pg.evaluate(SITE, [r0["x"], r0["y"]])
            pg.mouse.click(r0["x"], r0["y"])
            pg.wait_for_timeout(220)
            after = pg.evaluate(GRD_READ)
            site1 = pg.evaluate(SITE, [None, None])
            ok = (after["v"] is not None
                  and abs(after["v"] - (g["cfg"]["spawn"] or -1)) <= 1e-9)
            if not ok:
                bad += 1
            print("  run%d %s  按住前 v=%s｜点击后 v=%s（期望 %s）" %
                  (k, "OK  " if ok else "FAIL", before["v"], after["v"], g["cfg"]["spawn"]))
            print("        点击处 elementFromPoint = %s" % (before["at"],))
            print("        按钮矩形=%s  面板矩形=%s style=%s  面板开=%s  G 静止=%s G.pos=%s"
                  % (before["btnRect"], before["panelRect"], before["panelStyle"],
                     before["panelOn"], before["gIsStatic"], before["gPos"]))
            print("        该行 %d 行 / labs=%s / disp 点击前=%r 后=%r"
                  % (before["rowN"], before["rowLabs"], before["disp"], site1["disp"]))
        print("")
        print("  6 次里红 %d 次" % bad)
        print("页内异常：", s.pageerrors[:3])
        print("R143M_D13_MEASURED: True")


if __name__ == "__main__":
    main()
