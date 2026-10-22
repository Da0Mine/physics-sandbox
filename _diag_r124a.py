# -*- coding: utf-8 -*-
"""_diag_r124a.py —— **定位仪器**（不入册）：弹簧面板「默认」按钮到底有没有生效

## 用户实测报告（2026-09-23，原话）
> 那个弹簧出生也不是110啊，我这里显示的是0.423，并且点默认也没变化

拆成两个独立问题：

**Q1「显示 0.423 ≠ 110」是单位问题还是值不对？**
  预期：内部 `B.len = 110` px（= `makeSpring` 长度钳制下限 `SPR_SPAWN_LEN`），
  面板按 SI 显示 `SI = 内部值 / siK`，而 `slen.siK = PX_PER_M = 260`
  ⇒ `110/260 = 0.4231 m` —— **同一件事，只是单位**。本探针把两侧都打出来对账。
  （v1 实测：对得上，0.4231 m。）

**Q2「点默认没变化」是真 bug 还是观察偏差？**
  链路：`默认` 按钮 → `applyParam(paramBody, spec, spec.def)` → `sk` 分支写 `B.ks`、
  `slen` 分支走 `springSetLen(B,170)`。按理两行都该回到 `spec.def`（150 / 170）。
  ⇒ 本探针**先把两行设成非默认值**（`armed`，否则「点默认前后本来就一样」= 瞎判据），
    再点默认看是否回落。

## v2 相对 v1 的两处修订（都是仪器问题，不是产品）
1. ★**夹具先造 A≠B**：v1 直接对**出生状态**点默认 —— 而 `B.ks` 出生就是 150 == `spec.def`、
   `B.len` 出生 110 ≠ 170。于是 `sk` 那条「不变」是**本该不变**，对照臂自己就是瞎的。
   （这正是 R123 刚写进纪律的「必须造出 A≠B 的状态」，本轮又犯了一次。）
2. ★**改用真实鼠标点击**（playwright 移到按钮中心再按下/松开），不再用 `el.click()` ——
   排除「DOM 合成事件没触发监听器」这一层怀疑。
3. 加**第二对照**：同一个「默认」按钮机制也用在 W 体的 `wmass` 行上 ⇒ 可判断是「全坏」还是「只有弹簧坏」。

## 纪律
- **定位仪器**：刻意**不设 ALL_OK 判据**（末行只报 `R124A_DONE`），免得日后被 `verdict()` 当守卫。
- 只读：不改产品。修不修由用户看过实测表后定。

跑法：`D:/python3.12.1/python.exe _diag_r124a.py`
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
_BASE = sys.argv[1] if len(sys.argv) > 1 else "index.html"
HTML = _BASE if os.path.isabs(_BASE) else os.path.join(HERE, _BASE)
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900

SETUP = r"""(arg)=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
    if(typeof removeMatterBody==='function')removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();
  return {n:bodies.length};
}"""

# ---- helper 一次挂到 window（页面作用域在多次 evaluate 之间是持久的）----
HELPERS = r"""()=>{
  window.__H={
    rowMap:function(){var r={};for(var i=0;i<paramRows.length;i++)r[paramRows[i].spec.key]=paramRows[i];return r;},
    defBtn:function(PR){var row=PR.nu.parentNode,bs=row.getElementsByTagName('button');return bs.length?bs[0]:null;},
    snap:function(B){
      var r=window.__H.rowMap();
      var s={x:B.x,len:B.len,ks:B.ks,mMul:B.mMul,damp:B.damp,
             pvSlen:paramV(B,'slen'),pvSk:paramV(B,'sk'),pvWmass:paramV(B,'wmass'),
             pvSdamp:paramV(B,'sdamp')};
      if(r.slen){s.inpSlen=+r.slen.nu.value;s.txtSlen=r.slen.val.textContent;}
      if(r.sk){s.inpSk=+r.sk.nu.value;}
      if(r.wmass){s.inpWmass=+r.wmass.nu.value;}
      return s;
    },
    btnRect:function(key){
      var r=window.__H.rowMap();if(!r[key])return null;
      var b=window.__H.defBtn(r[key]);if(!b)return null;
      /* ★R143-p：与 `_diag_r126a.py::btn` 同款预防 —— `#prows` 现在会滚动（面板高度封顶），
         靠下的行可能落在可视区外，直接量 rect 会点空。量坐标前先把该行滚进来。
         （当前调用点 `wmass`/`sk`/`slen` 都在靠上的位置、本来不会中招；这里加的是
           "规格变了、下一次加行时别踩" 的防线，行为对现有点位是 no-op。） */
      var box=document.getElementById('prows');
      if(box&&box.clientHeight>0){
        var row=window.__H.defBtn(r[key]).parentNode;
        if(row){
          var rt=row.getBoundingClientRect(), pt=box.getBoundingClientRect();
          if(rt.top<pt.top-0.5){box.scrollTop+=(rt.top-pt.top);}
          else if(rt.bottom>pt.top+box.clientHeight+0.5){
            box.scrollTop+=(rt.bottom-(pt.top+box.clientHeight));
          }
        }
      }
      var bb=b.getBoundingClientRect();
      return {x:bb.x+bb.width/2,y:bb.y+bb.height/2,w:bb.width,h:bb.height,
              text:b.textContent,dis:!!b.disabled,html:b.outerHTML.slice(0,90)};
    }
  };
  return true;
}"""

# ---- 造弹簧 + 造 W 方块，两边的参数行都 arm 成非默认值 ----
ARM = r"""(arg)=>{
  var out={err:null,cfg:{},rects:{}};
  try{
    var SP=placeDevice('spring',700,400);
    if(!SP){out.err='placeDevice("spring") 没造出弹簧';return out;}
    window.__SP=SP;
    openParams(SP);
    out.cfg={defKeys:(typeof paramDef==='function')?paramDef(SP):null,
             siK:(PARAM_DEFS.slen?PARAM_DEFS.slen.siK:null),
             pxPerM:(typeof PX_PER_M!=='undefined')?PX_PER_M:null,
             slenDef:PARAM_DEFS.slen.def,skDef:PARAM_DEFS.sk.def,
             sdampDef:PARAM_DEFS.sdamp.def,
             spawnLen:(typeof SPR_SPAWN_LEN!=='undefined')?SPR_SPAWN_LEN:null,
             paramBodyIsSP:(paramBody===SP),
             rows:(function(){var a=[];for(var i=0;i<paramRows.length;i++)a.push(paramRows[i].spec.key);return a;})()};
    out.born=window.__H.snap(SP);

    // ★arm：把三个参数都设成**非默认值**（走 applyParam = 滑块/输入框的真实写入通道）
    //   ★sdamp 是**最后一行** —— 若「默认」按钮的 handler 因 `var spec` 共享而全部指向它，
    //     那么点**任何**一行的默认都只会让 sdamp 回落，这就是本轮的实锤检验。
    applyParam(SP,PARAM_DEFS.sk,PARAM_DEFS.sk.def+50);          // 200
    applyParam(SP,PARAM_DEFS.slen,PARAM_DEFS.slen.def+50);      // 220
    applyParam(SP,PARAM_DEFS.sdamp,PARAM_DEFS.sdamp.def+5);     // 5.8
    renderParamPanel();
    out.armed=window.__H.snap(SP);
    out.rects.sk=window.__H.btnRect('sk');
    out.rects.slen=window.__H.btnRect('slen');
  }catch(e){out.err=String(e)+' @ '+(e&&e.stack?String(e.stack).split('\n')[1]:'');}
  return out;
}"""

# ---- 造一个 W 方块，arm 它的 wmass，拿「默认」按钮位置（第二对照）----
ARM_W = r"""(arg)=>{
  var out={err:null,rects:{},cfg:{}};
  try{
    var o=shapeOutline('rect',200,200,340,320);
    var W=mkBoundary(o.pts,{shape:o.shape});
    window.__W=W;                                // 保持引用
    // ★2026-09-23 清理：这一行原来还写了 `window.__SP.hidden=0` —— 一次**无效写入**：
    //   `grep -n "\.hidden" index.html` 命中 **0**，产品里根本没有 `hidden` 这个属性。
    //   静默留着会让人以为「沙盒有 hidden 语义」，故删掉（行为不变：删前后 r61 32/32 全绿）。
    openParams(W);
    out.cfg={defKeys:(typeof paramDef==='function')?paramDef(W):null,
             wmassDef:(PARAM_DEFS.wmass?PARAM_DEFS.wmass.def:null),
             rows:(function(){var a=[];for(var i=0;i<paramRows.length;i++)a.push(paramRows[i].spec.key);return a;})()};
    out.born=window.__H.snap(W);
    if(PARAM_DEFS.wmass){applyParam(W,PARAM_DEFS.wmass,PARAM_DEFS.wmass.def+1);renderParamPanel();}
    out.armed=window.__H.snap(W);
    out.rects.wmass=window.__H.btnRect('wmass');
  }catch(e){out.err=String(e)+' @ '+(e&&e.stack?String(e.stack).split('\n')[1]:'');}
  return out;
}"""

SNAP_SP = r"""()=>window.__H.snap(window.__SP)"""
SNAP_W = r"""()=>window.__H.snap(window.__W)"""

# 给 sk 行的按钮挂一个**探针自己的** click 监听器（区分「事件没到」与「产品 handler 有问题」）
DIAG_ARM = r"""()=>{
  var r=window.__H.rowMap(), b=window.__H.defBtn(r.sk);
  window.__D={probe:0};
  if(b)b.addEventListener('click',function(){window.__D.probe++;});
  return {hasBtn:!!b,paramBodyIsSP:(paramBody===window.__SP),
          paramBodyNull:(paramBody===null)};
}"""

DIAG_READ = r"""()=>{
  var r=window.__H.rowMap();
  var b=r.sk?window.__H.defBtn(r.sk):null;
  var bb=b?b.getBoundingClientRect():null;
  var el=bb?document.elementFromPoint(bb.x+bb.width/2,bb.y+bb.height/2):null;
  return {probeClicks:window.__D.probe,
          paramBodyIsSP:(paramBody===window.__SP),
          paramBodyNull:(paramBody===null),
          elemAtBtn:el?(el.tagName+'|'+(el.textContent||'').slice(0,8)):null,
          btnIsElemAt:(el===b)};
}"""


def show(tag, s, keys):
    bits = []
    for k in keys:
        bits.append("%s=%s" % (k, s.get(k)))
    print("   %-9s %s" % (tag, "  ".join(bits)))


def main():
    print("被测基线: %s" % os.path.basename(HTML))
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(1000)
        print("SETUP: %s" % pg.evaluate(SETUP, {"scn": "R124A"}))
        pg.evaluate(HELPERS)

        arm = pg.evaluate(ARM)
        if arm.get("err"):
            print("!! ARM 异常：%s" % arm["err"])
            br.close()
            print("\nR124A_DONE")
            return 1
        cfg = arm["cfg"]
        print("\n== Q1 对账（110px 与 0.423m 是不是同一件事）==")
        print("   面板行: %s" % cfg["rows"])
        print("   slen 的 siK=%s（PX_PER_M=%s）；SPR_SPAWN_LEN=%s px"
              % (cfg["siK"], cfg["pxPerM"], cfg["spawnLen"]))
        print("   出生长度按 SI 显示 = %s/%s = %.4f m；def=%s px ⇒ %.4f m"
              % (cfg["spawnLen"], cfg["siK"], cfg["spawnLen"] / cfg["siK"],
                 cfg["slenDef"], cfg["slenDef"] / cfg["siK"]))
        print("   ★用户看到 0.423 ⇒ %s"
              % ("与内部 110px 换算值一致 ⇒ 同一件事（只是单位）"
                 if abs(cfg["spawnLen"] / cfg["siK"] - 0.423) < 0.002 else "**对不上，要查**"))
        print("   paramBody 就是那根弹簧？ %s" % cfg["paramBodyIsSP"])

        print("\n== Q2 弹簧面板（先 arm 成非默认，再**真实鼠标**点「默认」）==")
        show("born", arm["born"], ["len", "ks", "pvSdamp", "pvSlen", "pvSk", "inpSlen"])
        show("armed", arm["armed"], ["len", "ks", "pvSdamp", "pvSlen", "pvSk", "inpSlen"])
        for k in ("sk", "slen"):
            r = arm["rects"].get(k)
            print("   按钮 %-5s rect=%s" % (k, r))

        # ---- 诊断：把「鼠标移动」「点击到达」「handler 执行」三层分开 ----
        diag_pre = pg.evaluate(DIAG_ARM)
        print("   诊断(点前)      : %s" % diag_pre)
        r = arm["rects"].get("sk")
        if r:
            pg.mouse.move(r["x"], r["y"])              # ★只移动，不按下
            pg.wait_for_timeout(150)
            print("   诊断(仅移动到按钮): %s" % pg.evaluate(DIAG_READ))
            pg.mouse.down(); pg.mouse.up()             # 真实按下 + 松开
            pg.wait_for_timeout(250)
            print("   诊断(真实点击后) : %s" % pg.evaluate(DIAG_READ))
        after_sk = pg.evaluate(SNAP_SP)
        show("afterSk", after_sk, ["len", "ks", "pvSdamp", "pvSlen", "pvSk", "inpSlen"])

        # ---- 真实鼠标点 slen 行的「默认」----
        rect2 = pg.evaluate("()=>window.__H.btnRect('slen')")
        if rect2:
            pg.mouse.click(rect2["x"], rect2["y"])
            pg.wait_for_timeout(250)
        after_slen = pg.evaluate(SNAP_SP)
        show("afterSlen", after_slen, ["len", "ks", "pvSdamp", "pvSlen", "pvSk", "inpSlen"])

        # ---- 第二对照：W 方块的 wmass 行 ----
        print("\n== 第二对照：W 方块面板（wmass 行）==")
        armw = pg.evaluate(ARM_W)
        if armw.get("err"):
            print("!! ARM_W 异常：%s" % armw["err"])
        else:
            print("   面板行: %s   wmass.def=%s" % (armw["cfg"]["rows"], armw["cfg"]["wmassDef"]))
            show("born", armw["born"], ["mMul", "pvWmass", "inpWmass"])
            show("armed", armw["armed"], ["mMul", "pvWmass", "inpWmass"])
            rw = armw["rects"].get("wmass")
            print("   按钮 wmass rect=%s" % rw)
            if rw:
                pg.mouse.click(rw["x"], rw["y"])
                pg.wait_for_timeout(250)
            after_w = pg.evaluate(SNAP_W)
            show("afterW", after_w, ["mMul", "pvWmass", "inpWmass"])
        br.close()

    print("\n== 读数 ==")
    print("   弹簧 sk  : %s →(arm) %s →(点默认) %s   期望回 %s"
          % (arm["born"]["ks"], arm["armed"]["ks"], after_sk["ks"], cfg["skDef"]))
    print("   弹簧 slen: %s →(arm) %s →(点默认) %s   期望回 %s"
          % (arm["born"]["len"], arm["armed"]["len"], after_slen["len"], cfg["slenDef"]))
    sd_def = cfg["sdampDef"]
    d_arm, d_after = arm["armed"]["pvSdamp"], after_sk["pvSdamp"]
    print("   ★实锤检验 sdamp（面板**最后一行**）：%s →(arm) %s →(点 sk 行的默认) %s   期望回 %s"
          % (arm["born"]["pvSdamp"], d_arm, d_after, sd_def))
    sk_ok = (arm["armed"]["ks"] != cfg["skDef"]) and (after_sk["ks"] == cfg["skDef"])
    sl_ok = (arm["armed"]["len"] != cfg["slenDef"]) and (after_slen["len"] == cfg["slenDef"])
    if (d_arm != sd_def) and (d_after == sd_def) and (after_sk["ks"] != cfg["skDef"]):
        print("   ⇒ ★★根因确认：点 sk 行的「默认」，**回落的是最后一行 sdamp**，而被点的 ks 没动")
        print("      ⇒ handler 里的 `spec` 是循环末尾的值（`var` 是函数作用域 + 闭包共享）")
    elif sk_ok and not sl_ok:
        print("   ⇒ ★对照臂正常（sk 回落），**slen 通道失效** ⇒ 缺陷在 slen")
    elif not sk_ok:
        print("   ⇒ ★连对照臂 sk 都没回落（已排除合成事件、已造 A≠B）⇒ 需继续查 handler 绑定")
    else:
        print("   ⇒ 两条都正常 ⇒ 与用户观察不符，需按用户真实手势复现")

    print("\n== 页面异常 ==")
    print(errs[:5] if errs else "无")
    print("\nR124A_DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
