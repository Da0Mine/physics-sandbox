# -*- coding: utf-8 -*-
"""_diag_r125a.py —— R125 定位仪器：参数面板里**每一行**的「默认」按钮，逐行实测是否回退

## 为什么还要查（R124 已修过一次、且 D8~D11 全绿）
用户 R124 之后仍报：
    「最新版难道不是这个吗 index.html —— 这个我调整参数之后，点默认按钮雀食没反应，也不退回去」
R124 的 D8~D11 只覆盖了**通用参数行**（`renderParamPanel` 里 push 进 `paramRows` 的那些）：
    · 弹簧 sk / slen
    · W 体 wmass
⇒ 它们绿，只能说明**那几行**是好的。

## 本轮查出来的**真盲区**
`renderParamPanel` 对 W 体有一个**独立渲染分支**（`index.html:6570` 一带）：
```js
if(paramBody.kind==='W'&&ids[i]==='wbounc'){appendPairRow(spec,'e');continue;}   // 弹性 bounce
if(paramBody.kind==='W'&&ids[i]==='wfrict'){appendPairRow(spec,'mu');continue;}  // 摩擦系数 μ
```
`appendPairRow` **不把行登记进 `paramRows`** ⇒
    · 上轮的 `rowMap()`（基于 `paramRows`）**根本看不见 μ / e 两行** ⇒ D8~D11 结构性地覆盖不到；
    · 而这两行恰好是 W 体面板的**头两行**，也是用户最常调的两行。
⇒ 本仪器改成**遍历 DOM**（`#prows` 的 `.prow` 子节点），与产品内部登记方式解耦。

## 量什么（每一行都走同一条链）
对「每一类器件 × 面板里的每一行」：
    1. 用 `applyParam` 把该行 **arm 成非默认值**（★不 arm 就是瞎判据 —— R123 纪律、R124 又差点再犯）
    2. 记下 arm 后的读数 + 该行「默认」按钮的**屏幕矩形**
    3. **真实鼠标**点该按钮
    4. 再读一次：**是否回到 `PARAM_DEFS[key].def`**
输出一张表：`器件 | 行 | 默认值 | arm 后 | 点击后 | 结论`。

## 纪律
- **定位仪器**：末行只报 `R125A_DONE`，**不带 `ALL_OK`** ⇒ 不会被 `_reg_all.sh` 的 `verdict()` 当守卫。
- 只读：不改产品。修不修由实测表决定。
- `applyParam` 只在**多处**被用作「造状态」的手段（这正是滑块/输入框最终调用的**同一个写入函数**），
  按钮那一侧**一律真实鼠标** —— 保证「点得着、点得动」这件事本身被测到。

跑法：`D:/python3.12.1/python.exe _diag_r125a.py [基线]`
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
  return {n:bodies.length, grav:(typeof GRAV!=='undefined')?GRAV:null};
}"""

# ---- helper：**遍历 DOM** 枚举面板行（与 paramRows 解耦 —— 这正是本轮盲区的成因）----
HELPERS = r"""()=>{
  window.__R={
    keyByLabel:function(){
      var m={};
      for(var k in PARAM_DEFS){var s=PARAM_DEFS[k];if(s&&s.label)m[s.label]=k;}
      return m;
    },
    // ★★R125 修正（第一版**自己撞名**了）：原来按 `.plab` 文本反查 key，但
    //   `质量 mass` 被 mass/rodmass/wmass **三个参数共用**（`弹性 bounce` → bounc/wbounc、
    //   `摩擦系数 μ` → frict/wfrict 同样重复）⇒ 反查会随机命中其中一个 ⇒ 对杆的
    //   「质量 mass」行 arm/读的是 `wmass` 而不是 `rodmass` ⇒ **假红 NO-REVERT**。
    //   正解：**行序 = `paramDef()` 的 ids 顺序**（renderParamPanel 就是按 ids 逐个 append 行的，
    //   两个分支都会 append 一行）⇒ 用 ids[i] 给第 i 个 `.prow` 定 key，彻底不看标签。
    idsOf:function(){
      if(paramLetter&&typeof paramDefForLetter==='function')return paramDefForLetter(paramBody,paramLetter);
      return (typeof paramDef==='function')?paramDef(paramBody):[];
    },
    rows:function(){
      var ids=window.__R.idsOf(), L=window.__R.keyByLabel();
      var rs=prows.children,pr=[],out=[];
      for(var i=0;i<rs.length;i++)if((' '+rs[i].className+' ').indexOf(' prow ')>-1)pr.push(rs[i]);
      var byOrder=(ids.length===pr.length);
      for(var i=0;i<pr.length;i++){
        var r=pr[i];
        var lab=r.querySelector('.plab'),v=r.querySelector('.prval');
        var bs=r.getElementsByTagName('button'),bt=null;
        for(var j=0;j<bs.length;j++)if(bs[j].textContent==='默认')bt=bs[j];
        var key=byOrder?ids[i]:((lab&&L[lab.textContent])?L[lab.textContent]:null);
        var d=key?PARAM_DEFS[key]:null;
        var br=null;
        if(bt){var bb=bt.getBoundingClientRect();
          br={x:bb.x+bb.width/2,y:bb.y+bb.height/2,w:Math.round(bb.width),h:Math.round(bb.height)};}
        out.push({idx:i,
          label:lab?lab.textContent:null, key:key, keyFrom:(byOrder?'ids':'label'),
          def:d?d.def:null, cur:(key&&paramBody)?paramV(paramBody,key):null,
          val:v?v.textContent:null,
          btn:br, nbtn:bs.length, btntxt:(bt?bt.textContent:null)});
      }
      return out;
    },
    // ★arm：造一个**非默认**且在量程内的值（走 applyParam = 滑块/输入框最终调用的同一函数）
    arm:function(key){
      var s=PARAM_DEFS[key];
      var lo=(s.min!=null)?s.min:0, hi=(s.max!=null)?s.max:1, st=s.step||0.1;
      var d=s.def, v=d+st*3;
      if(!(v>lo&&v<hi))v=d-st*3;
      if(!(v>lo&&v<hi))v=(d!==hi)?hi:lo;
      if(v===d)v=(d<=(lo+hi)/2)?hi:lo;
      applyParam(paramBody,s,v);renderParamPanel();
      return {set:v,def:d};
    },
    read:function(key){
      var rr=window.__R.rows();
      for(var i=0;i<rr.length;i++)if(rr[i].key===key)return rr[i];
      return null;
    },
    grav:function(){return (typeof GRAV!=='undefined')?GRAV:null;},
    setGrav:function(v){if(typeof GRAV!=='undefined'){GRAV=v;if(MW)MW.engine.gravity.y=v/1000;}return GRAV;},
    // ★★R125 新增：**全量审计 `def` 是否真的可用**。
    //   病理：`def: 某常量` 而该常量用 `var` 声明在 PARAM_DEFS **之后** ⇒ `var` 只提升声明、
    //   不提升赋值 ⇒ 求值时该常量为 `undefined` ⇒ 该行的「默认」按钮把 `undefined` 喂给
    //   `applyParam`（`val=+val||0` ⇒ 0）⇒ 落到量程下限，**不是默认值**。
    //   这正是用户报的「点默认不回去」的**另一条通道**（与 R124 的闭包共享并列）。
    //   ★R125 扩面 + 分清两类：**字段根本不写**是「合法缺省」（如 siK 取 `spec.siK||1`），
    //     **写了却求值成 undefined/NaN** 才是「var 提升」那一类硬缺陷。只把后者当缺陷。
    defAudit:function(){
      var out=[],F=['min','max','step','siK','def'];
      for(var k in PARAM_DEFS){
        var s=PARAM_DEFS[k];if(!s||s.key===undefined)continue;
        var bad=[],miss=[];
        for(var f=0;f<F.length;f++){
          var fld=F[f];
          if(!Object.prototype.hasOwnProperty.call(s,fld)){miss.push(fld);continue;}
          if(typeof s[fld]!=='number'||isNaN(s[fld]))bad.push(fld+'='+String(s[fld]));
        }
        out.push({key:k,bad:bad,miss:miss,def:(typeof s.def==='number')?s.def:null});
      }
      return out;
    },
    // 该行「默认」按钮真实会写入的值 = applyParam 的入口表达式 `+val||0`
    defApplied:function(key){
      var s=PARAM_DEFS[key];var v=+s.def||0;return v;
    }
  };
  return true;
}"""

# ---- 造器件 + 开面板（W 体两形 + 器件若干；造不出的如实报错，不猜）----
PLACE = r"""(arg)=>{
  var out={err:null,dev:arg.dev};
  try{
    var B=null;
    if(arg.dev==='W-rect'){
      var o=shapeOutline('rect',200,180,340,300);
      B=mkBoundary(o.pts,{shape:o.shape});
    }else if(arg.dev==='W-circle'){
      var o2=shapeOutline('circle',200,170,330,300);
      B=mkBoundary(o2.pts,{shape:o2.shape});
    }else if(arg.dev==='W-poly'){
      // 手绘开链笔画：总长 8×28=224 ≥ BND_MIN_LEN=50；开链必须显式 closed:false
      // ★点必须写成**数组** [x,y]（mkBoundary/makeGround 的既有口径），写成 {x,y} 会返回 null
      var pts=[];for(var t=0;t<=8;t++)pts.push([200+t*28,200+((t%3)*18)]);
      B=mkBoundary(pts,{closed:false,shape:'poly'});
    }else{
      B=placeDevice(arg.dev,700,400);
    }
    if(!B){out.err='placeDevice/shapeOutline 没造出 '+arg.dev;return out;}
    window.__B=B;openParams(B);
    out.kind=B.kind;
    out.name=(typeof bodyName==='function')?bodyName(B):'';
    out.nrows=prows.children.length;
  }catch(e){out.err=String(e)+' @ '+(e&&e.stack?String(e.stack).split('\n')[1]:'');}
  return out;
}"""

DEVS = ['W-rect', 'W-circle', 'W-poly', 'spring', 'rope', 'rod', 'belt', 'hinge', 'ground']


def main():
    print("被测基线: %s" % os.path.basename(HTML))
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(900)
        st = pg.evaluate(SETUP, {"scn": "R125A"})
        pg.wait_for_timeout(150)
        pg.evaluate(HELPERS)
        grav0 = st.get("grav")

        # ---- 全量审计：PARAM_DEFS 每个 key 的 `def` 在**运行时**是不是可用的数字 ----
        audit = pg.evaluate("()=>window.__R.defAudit()")
        print("\n== PARAM_DEFS 数值字段运行时审计（%d 个 key × min/max/step/siK/def）==" % len(audit))
        bad_def = [a for a in audit if a["bad"]]
        for a in bad_def:
            print("  ★ %-14s %s" % (a["key"], "，".join(a["bad"])))
        if not bad_def:
            print("  硬缺陷（字段**写了**却求值成 undefined/NaN ⇒ var 提升那一类）：**无** ✅")
        else:
            print("  ⇒ 这些字段为 undefined ⇒ 面板该行会把 undefined 喂给 applyParam"
                  "（入口 `val=+val||0` ⇒ 0）\n"
                  "     ⇒ 落到**量程下限**而不是默认值 —— 正是「点默认不回去」的**另一条通道**")
        miss = [a for a in audit if a["miss"]]
        if miss:
            print("  ○ 字段未写（**合法缺省**，取代码默认，不算缺陷）共 %d 个 key，例：%s"
                  % (len(miss), "；".join("%s→%s" % (a["key"], "/".join(a["miss"]))
                                          for a in miss[:5])))
        if len(sys.argv) > 2 and sys.argv[2] == "audit":
            br.close()
            print("\nR125A_DONE")
            return 0

        results = []
        for dev in DEVS:
            info = pg.evaluate(PLACE, {"dev": dev})
            if info.get("err"):
                print("\n== %s ==  SKIP：%s" % (dev, info["err"]))
                continue
            rows = pg.evaluate("()=>window.__R.rows()")
            print("\n== %s（kind=%s 名=%s，面板 %s 行，查到 %d 行）=="
                  % (dev, info.get("kind"), info.get("name"),
                     info.get("nrows"), len(rows)))
            for row in rows:
                key = row.get("key")
                tag = "%s/%s" % (dev, key or (row.get("label") or "?"))
                if not key:
                    print("  [SKIP] %-18s 标签 %-12s 未知参数（无 PARAM_DEFS 对应）"
                          % (tag, row.get("label")))
                    results.append((tag, None, None, None, None, "UNKNOWN"))
                    continue
                if not row.get("btn"):
                    print("  [SKIP] %-18s 这一行**没有**「默认」按钮（nbtn=%d，标签 %s）"
                          % (tag, row.get("nbtn"), row.get("label")))
                    results.append((tag, row.get("def"), None, None, None, "NOBTN"))
                    continue
                a = pg.evaluate("(k)=>window.__R.arm(k)", key)
                r2 = pg.evaluate("(k)=>window.__R.read(k)", key)
                if not r2 or not r2.get("btn"):
                    print("  [SKIP] %-18s arm 后行/按钮消失" % tag)
                    results.append((tag, row.get("def"), None, None, None, "GONE"))
                    continue
                b = r2["btn"]
                pg.mouse.click(b["x"], b["y"])
                pg.wait_for_timeout(200)
                r3 = pg.evaluate("(k)=>window.__R.read(k)", key)
                armed, after, dfn = r2.get("cur"), (r3 or {}).get("cur"), row.get("def")
                # 判据：arm 必须真的偏离默认；点击后必须回到默认
                arm_ok = (armed is not None and dfn is not None
                          and abs(float(armed) - float(dfn)) > 1e-9)
                back_ok = (after is not None and dfn is not None
                           and abs(float(after) - float(dfn)) <= 1e-6)
                verdict = "OK" if (arm_ok and back_ok) else (
                    "ARM-FAIL" if not arm_ok else "NO-REVERT")
                results.append((tag, dfn, armed, after, r2.get("val"), verdict))
                src = "" if r2.get("keyFrom") == "ids" else "  ⚠key 是**按标签猜的**（行序与 ids 不匹配）"
                print("  [%-9s] %-22s 默认=%-7s arm后=%-9s 点击后=%-9s 显示值=%s%s"
                      % (verdict, tag, dfn, armed, after, r2.get("val"), src))

        # 复原全局重力（arm grav 行会改全局 GRAV）
        if grav0 is not None:
            pg.evaluate("(v)=>window.__R.setGrav(v)", grav0)
        br.close()

    print("\n== 汇总（只列**没回退**或异常的）==")
    bad = [r for r in results if r[5] not in ("OK",)]
    if not bad:
        print("  全部有「默认」按钮的行都能回退 ✅（本基线上没复现出用户症状）")
    else:
        for tag, dfn, armed, after, val, v in bad:
            print("  %-9s %-20s 默认=%s arm后=%s 点击后=%s" % (v, tag, dfn, armed, after))
    print("\n== 页面异常 ==")
    print(errs[:5] if errs else "无")
    print("\nR125A_DONE")          # ★不带 ALL_OK —— 定位仪器不入册
    return 0


if __name__ == "__main__":
    sys.exit(main())
