# -*- coding: utf-8 -*-
"""临时探针（不入册）：存档「覆盖」按钮 + 同名拒收 —— 看画面 + 量行为。

用户两条需求：
  ① 「在存档页面每个存档后面加一个覆盖的按钮，就是将现在的覆盖这个存档记录，相当于延续这个的命名」
  ② 「不能同时命名两个相同的存档」
"""
import sys

from _harness import Suite

MAKE = r"""(names)=>{
  try{localStorage.removeItem(window.__scn.key);}catch(e){}
  window.openScenes();                 // 从 localStorage 重读（空）
  var res=[];
  for(var i=0;i<names.length;i++){
    // 每档造一点内容差异（挪一个物体的位置），免得三条完全一样看不出区别
    var r=window.__scn.save(names[i]);
    res.push(r);
  }
  return {n:window.__scn.list().length, names:window.__scn.list().map(function(x){return x.name;}),
          res:res};
}"""

DUP = r"""()=>{
  var a=window.__scn.save('重复名字');
  var b=window.__scn.save('重复名字');           // 第二次应 dup
  var list=window.__scn.list();
  var id=list[0].id;
  var rn=window.__scn.rename(list[1]?list[1].id:id,'重复名字');   // 改成同名应 dup
  return {first:a.ok, firstErr:a.err||null, second:b.ok, secondErr:b.err||null,
          renameDup:rn.err||null, n:list.length,
          names:list.map(function(x){return x.name;})};
}"""

OVR = r"""()=>{
  var list=window.__scn.list();
  var it=list[0], id=it.id, oldName=it.name, oldT=it.t, oldSig=it.sig;
  var r=window.__scn.overwrite(id);
  var it2=window.__scn.list()[0];
  return {ok:r.ok, retName:r.name,
          nameSame:it2.name===oldName, idSame:it2.id===id,
          tChanged:it2.t!==oldT, n:window.__scn.list().length,
          sameSig:it2.sig===oldSig};
}"""

SELFTEST = r"""()=>{
  // 重命名成**自己原来的名字**不该算冲突
  var it=window.__scn.list()[0];
  var r=window.__scn.rename(it.id,it.name);
  return {ok:r.ok, err:r.err||null};
}"""

STATUS = r"""()=>{
  var rows=DD.querySelectorAll('.scnit');
  var out=[];
  for(var i=0;i<rows.length;i++){
    var btns=[],bs=rows[i].querySelectorAll('.scnib');
    for(var j=0;j<bs.length;j++)btns.push(bs[j].textContent);
    out.push({name:(rows[i].querySelector('.scnnm')||{}).textContent||'',
              btns:btns, w:Math.round(rows[i].getBoundingClientRect().width)});
  }
  var box=DD.getElementById('scnbox').getBoundingClientRect();
  var lst=DD.getElementById('scnlist');
  return {rows:out, boxW:Math.round(box.width),
          listOverflow:lst.scrollWidth>lst.clientWidth+1,
          msg:(DD.getElementById('scnimp')||{}).textContent||''};
}"""


def main():
    htmls = sys.argv[1:] if len(sys.argv) > 1 else ["index.html"]
    for html in htmls:
        with Suite(html=html, viewport=(1432, 751)) as s:
            pg = s.page
            print("=" * 100)
            print("目标：%s" % html)
            print("=" * 100)
            pg.goto(s.url)
            pg.wait_for_timeout(800)

            mk = pg.evaluate(MAKE, ["弹簧实验", "斜面小车", "电学基座"])
            # ★openScenes 会重读 localStorage 并重渲染（scnRender 没暴露给探针）；save 本身不渲染。
            pg.evaluate("()=>{window.openScenes();}")
            print("造档 → %s" % mk)

            d = pg.evaluate(DUP)
            pg.evaluate("()=>{window.openScenes();}")
            print("同名拒收 → 首次=%s(%s)  第二次=%s(%s)  重命名撞名=%s  现有 %d 条 %s"
                  % (d["first"], d["firstErr"], d["second"], d["secondErr"],
                     d["renameDup"], d["n"], d["names"]))

            st = pg.evaluate(SELFTEST)
            print("改成自己原名 → ok=%s err=%s（应为 ok=True / err=None）" % (st["ok"], st["err"]))

            ui = pg.evaluate(STATUS)
            print("行数=%d  面板宽=%d  列表横向溢出=%s" % (len(ui["rows"]), ui["boxW"], ui["listOverflow"]))
            for r in ui["rows"]:
                print("   「%s」 按钮=%s 行宽=%d" % (r["name"], r["btns"], r["w"]))

            pg.screenshot(path="_tmp_scn_ui.png")
            print("截图 → _tmp_scn_ui.png")

            # 点一次【覆盖】（第 2 行），看回执条 + 名字是否延续
            row2 = pg.query_selector_all(".scnit")
            if len(row2) >= 2:
                btn = row2[1].query_selector('[data-role="ovr"]')
                if btn:
                    btn.click()
                    pg.wait_for_timeout(250)
                    st2 = pg.evaluate(STATUS)
                    print("点第 2 行「覆盖」→ 回执：%s" % st2["msg"])
                    ui2 = pg.evaluate(STATUS)
                    for r in ui2["rows"]:
                        print("   「%s」 按钮=%s" % (r["name"], r["btns"]))
            pg.screenshot(path="_tmp_scn_ui_after.png")
            print("截图 → _tmp_scn_ui_after.png")
    print("=" * 100)


if __name__ == "__main__":
    main()
