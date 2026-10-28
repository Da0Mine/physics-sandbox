# -*- coding: utf-8 -*-
"""_verify_r41.py —— R41 主守卫重建（原文件永久丢失，2026-09-24 按 2026-09-10.md 考古重建）

## 用户原话（2026-09-10，R41 + 细化 5 项 + 二轮 5 修复）
「m/M/g/a/v/摩擦系数(μ)/r/B/E/I 这些符号通过右键菜单的『参数』按钮调节，参数影响实际物理效果」
「g 没效果」（根因：面板显示全部参数行）⇒ 右键哪个字母就调哪个字母的参数
「很多个框，怎么没有写哪个是对哪个物体的」⇒ .pown 归属标注（R72）

## ★语义换代记录（重建判据以当前产品语义为准）
· grav（R71⑬）：右键 g 的参数**不再写本体 B.grav**，而是改**全局 GRAV**（含 engine.gravity.y
  同步）—— 当年「grav→B.grav 私有覆盖」的断言作废。
· massM（R41 二轮需求D）：独立 key 'massM' → B.massCap，与 m 的 B.mass 双向独立。
· 输入框（需求3）：无 clamp 任意数值直接 applyParam（slider 保留 min/max）；scale 有 `!(val>0)→1` 防护。
· 默认按钮（需求1）：每行一个「默认」，走 paramDefVal(B,spec)（R126 动态默认）。

## 15 条判据（+Z9）
  M1  真右键公式体 ⇒ #menu 弹出且 复制/参数 两个 item 可见
  M2  右键 g 字母 ⇒ 面板**单行** grav（.pown=='g'）——「右键哪个字母调哪个」
  M3  整体面板行序：mg ⇒ [mass, grav] 两行（paramDef 顺序）
  M4  mass 滑条 arm 2.5 ⇒ B.mass==2.5（applyParam 落物理）
  M5  mass 输入框 25（>slider.max=5）⇒ B.mass==25（输入框无 clamp）
  M6  「默认」按钮 ⇒ B.mass==1（spec.def；R124 IIFE 行绑定）
  M7  grav 行输入 1300 ⇒ GRAV==1300 且 engine.gravity.y==1.3（R71⑬ 全局语义）
  M8  GMm/r² 右键 M ⇒ 单行 massM；输入 8 ⇒ B.massCap==8 且 B.mass==1（M/m 独立）
  M9  B 场面板 bz 行 arm 2 ⇒ B.Bz==2
  M10 复制继承：mg arm mass=2.5 → copyBody ⇒ 新体 param.mass==2.5 且 mass==2.5
  M11 per-body 隔离：第二个 mg 的 mass 仍 1（面板读数 1）
  M12 面板「关闭」按钮 ⇒ #pbox 失去 .on
  M13 ½（无参字母）openMenu ⇒ 参数 item 隐藏
  M14 mv²/r 右键 r ⇒ scale 行 arm 2 ⇒ B.hw ×2（scaleParam→refresh 落几何）
  Z9  全程无 JS 异常

## 牙（变异体，_mk_mut_r41.py 造，红集两两不重叠）
  MA  applyParam 的 mass 分支不写 B.mass      ⇒ M4/M5/M6 红
  MB  copyBody 摘参数继承（6561）             ⇒ M10 红
  MC  specIdForLetter 摘 'g'→grav 映射        ⇒ M2/M7 红
  MD  applyParam 摘 massCap 写入              ⇒ M8 红

用法：`_verify_r41.py [基线.html]`；末行 `R41_ALL_OK: True`（守卫，在册 LEGACY→本轮起恢复）。
★夹具注意：公式体会下落撞墙碎裂（SHATTER_SPEED=1100，当年坑①）⇒ 全部臂 GRAV=0 隔离；
  面板 DOM 操作在 evaluate 内完成（set value + dispatch input/change）。
"""
import os
import sys

from playwright.sync_api import sync_playwright

import _diag_r118a as A

OK, FAILED = 0, []


def chk(name, cond, msg):
    global OK
    if cond:
        OK += 1; print("  OK   %s | %s" % (name, msg))
    else:
        FAILED.append(name); print("  FAIL %s | %s" % (name, msg))


def make_url(html):
    return "file:///" + os.path.abspath(html).replace("\\", "/")


# 造体 + 右键菜单（真实鼠标在 Python 侧）；菜单结构判读在 evaluate
# ★公式体的右键不在画布上（cv.contextmenu 只管 W/S/T），在**字形 DOM 元素**上（611 行）；
# ★spawnWhole 有 pop 出场动画（scale 0.425→1，~400ms）⇒ 等 SCALE_SETTLE 后再取 rect 中心
SETUP_M1 = r"""(arg)=>{
  clearAll(); GRAV=0;                            // 隔离：防公式体落地碎裂（当年坑①）
  if(typeof ensureMatter==='function')ensureMatter();
  var B=spawnWhole(WHOLE_PRESETS[0],arg.x,arg.y);   // mg
  if(!B)return {err:'no-body'};
  if(!B.massG||!B.massG.el)return {err:'no-glyph-el'};
  return {ok:true,n:bodies.length,x:B.x,y:B.y};
}"""

RECT_M1 = r"""()=>{
  var B=bodies[bodies.length-1];
  var r=B.massG.el.getBoundingClientRect();
  return {cx:r.x+r.width/2,cy:r.y+r.height/2,sc:B.massG.el.style.transform};
}"""

DUMP_MENU = r"""()=>{var m=document.getElementById('menu');
  function vis(it){return it&&!it.classList.contains('hide');}
  return {on:m.classList.contains('on'),
          copy:vis(m.querySelector('[data-act=\"copy\"]')),
          param:vis(m.querySelector('[data-act=\"param\"]'))};}"""

# 打开面板（程序化 openParams；右键字母路径由 M1 的真右键 + openMenu 显隐共同覆盖）
OPEN_P = r"""(arg)=>{
  clearAll(); GRAV=0;
  if(typeof ensureMatter==='function')ensureMatter();
  var B=spawnWhole(WHOLE_PRESETS[arg.preset],arg.x,arg.y);
  if(!B)return {err:'no-body'};
  var d=null;
  if(arg.letter){
    for(var i=0;i<B.mem.length;i++){if(B.mem[i].type===arg.letter){d=B.mem[i];break;}}
    if(!d&&B.massG&&B.massG.type===arg.letter)d=B.massG;
    if(!d)return {err:'no-letter-'+arg.letter};
  }
  if(arg.viaMenu){openMenu(B,arg.x,arg.y,d);}    // 走菜单显隐路径（M13）
  else{openParams(B,d);}
  /* ★★★2026-10-28：**只数参数行**。R133（2026-10-06，用户要求「新增物体运动轨迹显示」）
     在参数面板末尾追加了一块非参数区块（.plab=「运动轨迹」、无 .pown 归属），
     本探针 2026-09-24 定型时还没有它 ⇒ M2/M3/M8/M9 因"多一行"假红。
     判据语义不变（仍是"右键哪个字母只调那个字母"），只把非参数行排除在计数外。
     ⚠ 不能按 .pown 为空来筛：PARAM_OWNER 缺映射时**真参数行**也会是空串。 */
  var rows=(function(){var all=document.querySelectorAll('#prows > .prow'),o=[];
    for(var i=0;i<all.length;i++){
      var lb=(all[i].querySelector('.plab')||{}).textContent||'';
      if(lb.indexOf('运动轨迹')>=0)continue;
      o.push(all[i]);
    }
    return o;})();  var out={ok:true,nb:bodies.length,nrows:rows.length,
           owns:[],labels:[],hw:B.hw,           // hw 供 M14 判 scale（B 无法跨 evaluate 序列化）
           on:document.getElementById('pbox').classList.contains('on')};
  for(var j=0;j<rows.length;j++){
    out.owns.push((rows[j].querySelector('.pown')||{}).textContent||'');
    out.labels.push((rows[j].querySelector('.plab')||{}).textContent||'');
  }
  out.menuParamHide=(function(){var it=document.querySelector('#menu [data-act=\"param\"]');
    return it?it.classList.contains('hide'):null;})();
  window.__B=B; window.__d=d;
  return out;
}"""

# 面板行操作：滑条/输入框/默认按钮（evaluate 内 set + dispatch）
ROW_OP = r"""(arg)=>{
  var rows=(function(){var all=document.querySelectorAll('#prows > .prow'),o=[];for(var i=0;i<all.length;i++){var lb=(all[i].querySelector('.plab')||{}).textContent||'';if(lb.indexOf('运动轨迹')>=0)continue;o.push(all[i]);}return o;})();  /* R133 运动轨迹块不算参数行 */
  var row=rows[arg.row];
  if(!row)return {err:'no-row'};
  if(arg.op==='slider'){
    var sl=row.querySelector('input[type=\"range\"]');
    sl.value=arg.val;
    sl.dispatchEvent(new Event('input',{bubbles:true}));
  }else if(arg.op==='input'){
    var nu=row.querySelector('input[type=\"number\"]');
    nu.value=arg.val;
    nu.dispatchEvent(new Event('change',{bubbles:true}));
  }else if(arg.op==='default'){
    var btn=row.querySelector('.presets button');
    if(!btn)return {err:'no-default-btn'};
    btn.click();
  }else if(arg.op==='close'){
    var pc=document.querySelector('#pbox .pclose');
    if(!pc)return {err:'no-pclose'};
    pc.click();
  }
  var B=window.__B;
  return {ok:true,mass:B.mass,massCap:B.massCap,Bz:B.Bz,GRAV:GRAV,
          gy:(typeof MW!=='undefined'&&MW&&MW.engine)?MW.engine.gravity.y:null,
          hw:B.hw,hw0:arg.hw0||0,
          pboxOn:document.getElementById('pbox').classList.contains('on')};
}"""

COPY_ARM = r"""()=>{
  var B=window.__B;
  B.param.mass=2.5;B.mass=2.5;                   // arm（与 M4 同口径：面板已验过写入链）
  var n0=bodies.length;
  copyBody(B);
  if(bodies.length!==n0+1)return {err:'no-copy'};
  var B2=bodies[bodies.length-1];
  return {ok:true,p2:B2.param?B2.param.mass:null,m2:B2.mass};
}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("== R41 主守卫重建（右键参数面板：单行/双向/默认/隔离/继承） —— 基线 %s =="
          % os.path.basename(html))
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(make_url(html))
        pg.wait_for_timeout(900)

        # ---- M1 真右键（字形元素上，等 pop 动画落定）⇒ 菜单两 item ----
        d = pg.evaluate(SETUP_M1, {"x": 500, "y": 300})
        if "err" in d:
            chk("M1 右键菜单两 item", False, d["err"])
        else:
            pg.wait_for_timeout(600)
            r = pg.evaluate(RECT_M1)
            pg.mouse.click(r["cx"], r["cy"], button="right")
            pg.wait_for_timeout(200)
            m = pg.evaluate(DUMP_MENU)
            chk("M1 真右键公式体 ⇒ 菜单弹出且 复制/参数 可见",
                m["on"] and m["copy"] and m["param"],
                "menu.on=%s copy=%s param=%s" % (m["on"], m["copy"], m["param"]))
        pg.evaluate("()=>closeMenu()")

        # ---- M2 右键 g 字母 ⇒ 单行 grav ----
        d = pg.evaluate(OPEN_P, {"preset": 0, "x": 500, "y": 300, "letter": "g"})
        if "err" in d:
            chk("M2 右键 g ⇒ 单行 grav", False, d["err"])
        else:
            chk("M2 右键 g 字母 ⇒ 面板单行 grav（.pown=='g'）",
                d["nrows"] == 1 and d["owns"] == ["g"],
                "rows=%d owns=%s labels=%s" % (d["nrows"], d["owns"], d["labels"]))

        # ---- M3 整体面板行序 [mass, grav] ----
        d = pg.evaluate(OPEN_P, {"preset": 0, "x": 500, "y": 300, "letter": None})
        chk("M3 mg 整体面板 ⇒ [mass, grav] 两行（paramDef 顺序）",
            "err" not in d and d["nrows"] == 2 and d["owns"] == ["m", "g"],
            "rows=%s owns=%s" % (d.get("nrows"), d.get("owns")))

        # ---- M4 mass 滑条 ----
        d = pg.evaluate(OPEN_P, {"preset": 0, "x": 500, "y": 300, "letter": "m"})
        if "err" in d:
            chk("M4 mass 滑条落物理", False, d["err"])
        else:
            d = pg.evaluate(ROW_OP, {"row": 0, "op": "slider", "val": 2.5})
            chk("M4 mass 滑条 arm 2.5 ⇒ B.mass==2.5",
                "err" not in d and abs(d["mass"] - 2.5) < 1e-9,
                "mass=%s" % d.get("mass"))

        # ---- M5 输入框无 clamp（25 > slider.max=5）----
        d = pg.evaluate(OPEN_P, {"preset": 0, "x": 500, "y": 300, "letter": "m"})
        if "err" in d:
            chk("M5 输入框无上限", False, d["err"])
        else:
            d = pg.evaluate(ROW_OP, {"row": 0, "op": "input", "val": 25})
            chk("M5 mass 输入框 25（>max=5）⇒ B.mass==25（无 clamp）",
                "err" not in d and abs(d["mass"] - 25) < 1e-9,
                "mass=%s" % d.get("mass"))

        # ---- M6 默认按钮（★arm 直写 B.param/mass 绕开被测的 applyParam 链——
        #      否则变异体上「arm 不进去 ⇒ mass 恒 1 ⇒ 点默认碰巧绿」，判据没牙）----
        d = pg.evaluate(OPEN_P, {"preset": 0, "x": 500, "y": 300, "letter": "m"})
        if "err" in d:
            chk("M6 默认按钮", False, d["err"])
        else:
            pg.evaluate("""()=>{var B=bodies[bodies.length-1];
              B.param.mass=2.5;B.mass=2.5;}""")
            d = pg.evaluate(ROW_OP, {"row": 0, "op": "default"})
            chk("M6 「默认」按钮 ⇒ B.mass==1（spec.def）",
                "err" not in d and abs(d["mass"] - 1) < 1e-9,
                "mass=%s" % d.get("mass"))

        # ---- M7 grav 全局语义（R71⑬；★面板输入口径=SI m/s²，内部=×siK）----
        d = pg.evaluate(OPEN_P, {"preset": 0, "x": 500, "y": 300, "letter": "g"})
        if "err" in d:
            chk("M7 grav 全局", False, d["err"])
        else:
            sik = pg.evaluate("()=>PARAM_DEFS.grav.siK")   # 260
            inp = 1300.0 / sik                             # 5 m/s² → GRAV 1300 px/s²
            d = pg.evaluate(ROW_OP, {"row": 0, "op": "input", "val": inp})
            ok = ("err" not in d and abs(d["GRAV"] - 1300) < 1e-6 and
                  d["gy"] is not None and abs(d["gy"] - 1.3) < 1e-9)
            chk("M7 grav 行输入 5 m/s² ⇒ 全局 GRAV==1300 且 engine.gy==1.3",
                ok, "GRAV=%s gy=%s（输入=%s×siK=%s；R71⑬：g 参数=全局重力）"
                % (d.get("GRAV"), d.get("gy"), inp, sik))

        # ---- M8 GMm 右键 M 只调 M ----
        d = pg.evaluate(OPEN_P, {"preset": 6, "x": 500, "y": 300, "letter": "M"})
        if "err" in d:
            chk("M8 GMm 右键 M 独立", False, d["err"])
        else:
            single = (d["nrows"] == 1 and d["owns"] == ["M"])
            d = pg.evaluate(ROW_OP, {"row": 0, "op": "input", "val": 8})
            chk("M8 GMm/r² 右键 M ⇒ 单行 massM；输入 8 ⇒ massCap==8 且 mass==1",
                single and "err" not in d and abs(d["massCap"] - 8) < 1e-9
                and abs(d["mass"] - 1) < 1e-9,
                "单行=%s massCap=%s mass=%s" % (single, d.get("massCap"), d.get("mass")))

        # ---- M9 B 场 bz 行 ----
        d = pg.evaluate(r"""(arg)=>{
          clearAll(); GRAV=0;
          if(typeof ensureMatter==='function')ensureMatter();
          var B=spawnField('B',arg.x,arg.y,0,0);
          if(!B)return {err:'no-B'};
          openParams(B,null);
          var rows=(function(){var all=document.querySelectorAll('#prows > .prow'),o=[];for(var i=0;i<all.length;i++){var lb=(all[i].querySelector('.plab')||{}).textContent||'';if(lb.indexOf('运动轨迹')>=0)continue;o.push(all[i]);}return o;})();  /* R133 运动轨迹块不算参数行 */
          window.__B=B;
          return {ok:true,nrows:rows.length,owns:[(rows[0].querySelector('.pown')||{}).textContent]};
        }""", {"x": 500, "y": 300})
        if "err" in d:
            chk("M9 B 场 bz 行", False, d["err"])
        else:
            d2 = pg.evaluate(ROW_OP, {"row": 0, "op": "slider", "val": 2})
            chk("M9 B 场面板 bz 行 arm 2 ⇒ B.Bz==2",
                d["nrows"] == 1 and "err" not in d2 and abs(d2["Bz"] - 2) < 1e-9,
                "rows=%s owns=%s Bz=%s" % (d["nrows"], d["owns"], d2.get("Bz")))

        # ---- M10 复制继承 ----
        d = pg.evaluate(OPEN_P, {"preset": 0, "x": 500, "y": 300, "letter": None})
        if "err" in d:
            chk("M10 复制继承", False, d["err"])
        else:
            d = pg.evaluate(COPY_ARM)
            chk("M10 mg arm mass=2.5 → 复制 ⇒ 新体 param.mass==2.5 且 mass==2.5",
                "err" not in d and abs((d["p2"] or 0) - 2.5) < 1e-9
                and abs((d["m2"] or 0) - 2.5) < 1e-9,
                "param.mass=%s mass=%s" % (d.get("p2"), d.get("m2")))

        # ---- M11 per-body 隔离 ----
        d = pg.evaluate(r"""(arg)=>{
          clearAll(); GRAV=0;
          if(typeof ensureMatter==='function')ensureMatter();
          var B1=spawnWhole(WHOLE_PRESETS[0],400,250);
          B1.param.mass=2.5;B1.mass=2.5;
          var B2=spawnWhole(WHOLE_PRESETS[0],700,250);
          openParams(B2,null);
          var row=document.querySelectorAll('#prows > .prow')[0];
          var nu=row.querySelector('input[type=\"number\"]');
          return {ok:true,m2:B2.mass,nu:nu.value,
                  p1:B1.param.mass,p2:B2.param?B2.param.mass:null};
        }""", {})
        chk("M11 体1 arm mass=2.5 ⇒ 体2 面板读数仍 1（参数 per-body 隔离）",
            "err" not in d and abs(d["m2"] - 1) < 1e-9 and abs(float(d["nu"]) - 1) < 1e-6,
            "体2.mass=%s 面板读数=%s" % (d.get("m2"), d.get("nu")))

        # ---- M12 关闭按钮 ----
        d = pg.evaluate(OPEN_P, {"preset": 0, "x": 500, "y": 300, "letter": None})
        if "err" in d:
            chk("M12 关闭按钮", False, d["err"])
        else:
            d = pg.evaluate(ROW_OP, {"row": 0, "op": "close"})
            chk("M12 面板「关闭」 ⇒ #pbox 失去 .on",
                "err" not in d and d["pboxOn"] is False,
                "pboxOn=%s" % d.get("pboxOn"))

        # ---- M13 无参字母 ⇒ 参数 item 隐藏 ----
        d = pg.evaluate(r"""(arg)=>{
          clearAll(); GRAV=0;
          if(typeof ensureMatter==='function')ensureMatter();
          var B=spawnWhole(WHOLE_PRESETS[5],arg.x,arg.y);   // ½mv²：mem 含 HALF（无参）
          if(!B)return {err:'no-body'};
          var dHalf=null;
          var cand=[B.massG].concat(B.mem);
          for(var i=0;i<cand.length;i++){if(cand[i]&&cand[i].type===HALF){dHalf=cand[i];break;}}
          if(!dHalf)return {err:'no-HALF'};
          openMenu(B,arg.x,arg.y,dHalf);
          var it=document.querySelector('#menu [data-act=\"param\"]');
          return {ok:true,hide:it?it.classList.contains('hide'):null,menuOn:true};
        }""", {"x": 500, "y": 300})
        chk("M13 右键 ½（无参字母）⇒ 参数 item 隐藏",
            "err" not in d and d.get("hide") is True,
            "hide=%s %s" % (d.get("hide"), d.get("err", "")))

        # ---- M14 scale=2 ⇒ 碰撞框 ×2 ----
        d = pg.evaluate(OPEN_P, {"preset": 4, "x": 500, "y": 300, "letter": "r"})
        if "err" in d:
            chk("M14 scale 落几何", False, d["err"])
        else:
            hw0 = d["hw"]
            d = pg.evaluate(ROW_OP, {"row": 0, "op": "slider", "val": 2, "hw0": hw0})
            chk("M14 mv²/r 右键 r ⇒ scale arm 2 ⇒ B.hw ×2（refresh 落几何）",
                "err" not in d and hw0 > 0 and abs(d["hw"] - 2 * hw0) < 1.0,
                "hw0=%.1f hw=%s（期望 %.1f）" % (hw0, d.get("hw"), 2 * hw0))

        chk("Z9 全程无 JS 异常", not errs, "%s" % (errs[:3] if errs else "无"))
        br.close()
    print("================================")
    print("R41: pass=%d fail=%d" % (OK, len(FAILED)))
    if FAILED:
        print("失败项：", FAILED)
    print("R41_ALL_OK: %s" % (not FAILED))
    return 0 if not FAILED else 1


if __name__ == "__main__":
    sys.exit(main())
