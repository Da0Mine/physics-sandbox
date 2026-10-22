# -*- coding: utf-8 -*-
"""诊断（不入册）：存档面板的**目视**截图（用户 ①：「重命名 / 覆盖 / 加载 不是很能区分出来」）。

走**产品自己的保存路径**（`scnSave`）造三条真实存档（含一条长名字，看名字格被挤到多短），
再 `openScenes()` 打开面板截图。

输出：`_diag_r143k_scn_ui.png`（整面板）+ `_diag_r143k_scn_ui_rows.png`（列表区放大）
末行：`R143K_SCNUI_SHOT: True`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402


def main():
    tgt = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("target = %s" % tgt)
    with Suite(html=tgt, viewport=(1432, 751)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        # 造三条存档（真走产品保存路径），其中一条名字很长
        r = pg.evaluate("""()=>{
          var out=[];
          out.push(scnSave('弹力的方向'));
          out.push(scnSave('杆球模型受力'));
          out.push(scnSave('斜面上两个物块用细线连接的匀加速运动'));
          return out;
        }""")
        print("scnSave 结果：%s" % r)
        pg.evaluate("()=>{openScenes();}")
        pg.wait_for_timeout(400)
        info = pg.evaluate("""()=>{
          var rows=document.querySelectorAll('#scnlist .scnit');
          var out=[];
          for(var i=0;i<rows.length;i++){
            var bs=rows[i].querySelectorAll('.scnib');
            var b=[];
            for(var k=0;k<bs.length;k++){
              var cs=getComputedStyle(bs[k]);
              b.push({t:bs[k].textContent, cls:bs[k].className,
                      w:+bs[k].getBoundingClientRect().width.toFixed(1),
                      bg:cs.backgroundColor, bd:cs.borderColor, col:cs.color,
                      bw:cs.borderTopWidth});
            }
            var nm=rows[i].querySelector('.scnnm');
            out.push({row:rows[i].getBoundingClientRect().width,
                      nmW:nm?+nm.getBoundingClientRect().width.toFixed(1):null,
                      nmTxt:nm?nm.textContent:null, btns:b});
          }
          var box=document.getElementById('scnbox').getBoundingClientRect();
          return {box:[+box.x.toFixed(0),+box.y.toFixed(0),+box.width.toFixed(0),+box.height.toFixed(0)],
                  rows:out};
        }""")
        print("面板 rect=%s" % info["box"])
        for i, rw in enumerate(info["rows"]):
            print("行%d 宽=%.0f 名字格=%.1f「%s」" % (i + 1, rw["row"], rw["nmW"], rw["nmTxt"]))
            for b in rw["btns"]:
                print("     %-4s %-22s 宽%5.1f  底=%-22s 框=%-24s 字=%s"
                      % (b["t"], b["cls"], b["w"], b["bg"], b["bd"], b["col"]))
        pg.screenshot(path="_diag_r143k_scn_ui.png")
        bx = info["box"]
        pg.screenshot(path="_diag_r143k_scn_ui_rows.png",
                      clip={"x": bx[0] - 6, "y": bx[1] + 150, "width": bx[2] + 12,
                            "height": min(200, bx[3] - 150)})
        print("R143K_SCNUI_SHOT:", True)


if __name__ == "__main__":
    main()
