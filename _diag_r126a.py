# -*- coding: utf-8 -*-
"""_diag_r126a.py —— R126 定位仪器：「点『默认』之后，值回没回到**它出生时的那个值**」

## 用户原话（本轮授权）
    「你这个弹簧的默认长度和初始长度不一致啊，肯定以初始长度为准啊」

## 判据（**纯黑盒**，不看 `PARAM_DEFS` 的任何字段）
对「每一类器件 × 面板里的每一行」：
    ① 出生读数 `born` = 刚放下、用户没碰过任何参数时该行的读数（`paramV`）
    ② 用 `applyParam` 把它 arm 成**非出生值**（滑块/输入框的真实写入通道）
    ③ **真实鼠标**点该行的「默认」按钮
    ④ 再读一次 ⇒ **必须 == born**
    ⇒ 不等 = 用户看到的现象「点默认会跳到一个我没见过的值」。

### 为什么 v1 的判据要换掉（★自己出的假红，如实记录）
v1 比的是 `PARAM_DEFS[key].def`（静态字段）。修完弹簧/绳之后，**圆的弹性那行仍然报红** ——
但那是**尺子坏了**：该行的病理恰恰是「默认值不可能是常数」（圆 = `BALL_REST`=0.52、其它 = 0），
修法就是把它改成动态口径 ⇒ 静态 `def` 当然还是 0。
⇒ 两把尺子打架时先判哪把坏了（MEMORY §0.2）。正解是**不读内部字段**：按钮写进去什么，
就读出来什么 —— 黑盒量法不循环论证，也不受实现方式影响。

## 本仪器同时保留的一段静态审计（有无副作用，只读）
`PARAM_DEFS` 里**写了**的数值字段（min/max/step/siK/def）在运行时必须是可用数字 ——
`def: 某常量` 而该常量用 `var` 声明在参数表**之后** ⇒ 求值那一刻是 `undefined`
⇒ `+val||0` ⇒ 落到量程下限（R102/R125 各踩一次）。**字段没写**是合法缺省，不算缺陷。

## 纪律
- **定位仪器**：末行只报 `R126A_DONE`，不带 `ALL_OK` ⇒ 不被 `_reg_all.sh` 的 `verdict()` 当守卫。
- 只读产品：修不修由实测表决定；本文件不改任何产品代码。
- 造不出的器件如实报 ERR，不猜、不补参数。

跑法：`D:/python3.12.1/python.exe _diag_r126a.py [基线] [mode=uni|high]`
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
_BASE = sys.argv[1] if len(sys.argv) > 1 else "index.html"
MODE = sys.argv[2] if len(sys.argv) > 2 else "uni"
HTML = _BASE if os.path.isabs(_BASE) else os.path.join(HERE, _BASE)
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900

SETUP = r"""(arg)=>{
  function wipe(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
      if(typeof removeMatterBody==='function')removeMatterBody(B);bodies.splice(i,1);}
    paramBody=null;paramLetter=null;
    if(typeof paramRows!=='undefined'&&paramRows)paramRows.length=0;
    if(typeof renderParamPanel==='function')renderParamPanel();
  }
  wipe();
  if(arg.mode==='high'&&typeof setPhysMode==='function')setPhysMode('high');
  else if(arg.mode==='uni'&&typeof setPhysMode==='function')setPhysMode('uni');
  if(typeof ensureMatter==='function')ensureMatter();
  return {n:bodies.length, mode:(typeof PHYS_MODE!=='undefined')?PHYS_MODE:null,
          grav:(typeof GRAV!=='undefined')?GRAV:null};
}"""

# ---- 造器件 + 开面板 + 逐行取「出生读数」与按钮矩形（DOM 行序 = paramDef 的 ids 顺序）----
PLACE = r"""(arg)=>{
  function wipe(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
      if(typeof removeMatterBody==='function')removeMatterBody(B);bodies.splice(i,1);}
    paramBody=null;paramLetter=null;
    if(typeof paramRows!=='undefined'&&paramRows)paramRows.length=0;
    if(typeof renderParamPanel==='function')renderParamPanel();
  }
  var out={dev:arg.dev, err:null, kind:null, name:null, rows:[]};
  try{
    wipe();
    var B=null;
    if(arg.dev==='W-rect'){
      var o=shapeOutline('rect',560,300,780,430); B=mkBoundary(o.pts,{shape:o.shape});
    }else if(arg.dev==='W-circle'){
      /* ★★★R143-k（尺子修复）：原来这里 **漏传 `rad`** ⇒ 造出来的是一个「圆形的 W 体」但
         `B.rad === undefined` —— 而 `wEffE` 的圆分支是 `(B.wshape==='circle' && B.rad) ? BALL_REST : 0`
         ⇒ **那个体的真实恢复系数是 0**（实测 `mbRest=0`、`wEffE=0`），与 `wBouncDef`（只看
         `wshape==='circle'` ⇒ 0.52）**天生对不上**。产品自己建圆的口径是
         `mkBoundary(r.pts,{shape:r.shape,rad:r.rad,...})`（形状工具落体那条路）⇒ **一定带 `rad`**。
         证据（R143-k 实测同一份 `o2`）：
           · 不传 rad ⇒ `{wBouncDef:0.52, wEffE:0, effRest:0, paramV:0, mbRest:0}`
           · 传 rad   ⇒ `{wBouncDef:0.52, wEffE:0.52, effRest:0.52, paramV:0.52, mbRest:0.52}` ← 自洽
         ⇒ 判据（D15 出生读数 == 点默认后读数）在**真圆**上成立；旧夹具是**尺子**坏了，不是产品回归。 */
      var o2=shapeOutline('circle',600,300,740,440);
      B=mkBoundary(o2.pts,{shape:o2.shape,rad:o2.rad});
    }else if(arg.dev==='W-poly'){
      var pts=[];for(var t=0;t<=8;t++)pts.push([560+t*28,300+((t%3)*18)]);
      B=mkBoundary(pts,{closed:false,shape:'poly'});
    }else{
      B=placeDevice(arg.dev,700,380);
    }
    if(!B){out.err='造不出 '+arg.dev;return out;}
    window.__B=B;
    out.kind=B.kind; out.name=(typeof bodyName==='function')?bodyName(B):'';
    openParams(B);
    out.rows=__R126.rows();
  }catch(e){out.err=String(e)+' @ '+(e&&e.stack?String(e.stack).split('\n')[1]:'');}
  return out;
}"""

# ---- 页面侧工具：枚举行 / arm 指定行 / 读指定行（★arm 与读都只走产品自己的函数）----
HELPERS = r"""()=>{
  /* ★★★R143-m 夹具修复（**规格变更，产品没错**）：
     用户逐字「摩擦系数，弹性，空气阻力这三项统一再进一级下拉框，物理参数，展开后才显示」
     ⇒ W 体面板里多了一行**折叠头** `#pphys`（「物理参数」，class 也是 `prow`），
       而它**不在** `paramDef()` 的 ids 里。
     `rows()`/`btn()` 原来靠「第 i 个 `.prow` ↔ `ids[i]`」的**下标对齐**取行 ——
       折叠头插在 wmass 与 wfrict 之间 ⇒ 从 i=1 起全部错位
       （实测：`W-circle/wbounc` 报「该行没有「默认」按钮」，因为 ids[1]='wfrict' 对上了折叠头）。
     ⇒ 这里统一走 `plist()`：① 先把「物理参数」组**展开**（收起时那三行根本不渲染）；
       ② 再把 `#pphys` 折叠头从列表里**剔除**，恢复 `pr[i] ↔ ids[i]` 的下标对齐。
       剔的只有这一个具名 id（它是区块标题、不是一个参数），其它 `.prow` 一律照旧入列。 */
  function plist(){
    var dd=document.querySelector('#pphys [data-physsw]');
    if(dd&&!dd.classList.contains('open'))dd.click();     /* 幂等：只在收起时点一次 */
    var rs=prows.children,pr=[];
    for(var i=0;i<rs.length;i++){
      if((' '+rs[i].className+' ').indexOf(' prow ')<0)continue;
      if(rs[i].id==='pphys')continue;
      pr.push(rs[i]);
    }
    return pr;
  }
  window.__R126={
    plist:plist,
    rows:function(){
      var B=window.__B;
      var ids=(paramLetter&&typeof paramDefForLetter==='function')
              ?paramDefForLetter(B,paramLetter):paramDef(B);
      var pr=plist();
      var out=[];
      for(var i=0;i<pr.length;i++){
        var r=pr[i],id=ids[i]||null;
        var lab=r.querySelector('.plab'),v=r.querySelector('.prval');
        var bs=r.getElementsByTagName('button'),bt=null;
        for(var j=0;j<bs.length;j++)if(bs[j].textContent==='默认')bt=bs[j];
        out.push({idx:i,id:id,label:lab?lab.textContent:null,
                  disp:v?v.textContent:null,
                  born:(id&&B)?paramV(B,id):null,
                  hasBtn:!!bt,
                  defRaw:(id&&PARAM_DEFS[id])?PARAM_DEFS[id].def:null,
                  defType:(id&&PARAM_DEFS[id])?typeof PARAM_DEFS[id].def:null});
      }
      return out;
    },
    // arm 成**非出生值**且尽量落在量程内 —— 走 applyParam（滑块/输入框的真实写入函数）
    arm:function(idx){
      var B=window.__B, rr=window.__R126.rows(), row=rr[idx];
      if(!row||!row.id)return {err:'行不存在/无 key'};
      var s=PARAM_DEFS[row.id];
      var lo=(s.min!=null)?s.min:0, hi=(s.max!=null)?s.max:1, st=s.step||0.1;
      var born=row.born, v=born+st*3;
      if(v===born||!(v>=lo&&v<=hi))v=born-st*3;
      if(v===born||!(v>=lo&&v<=hi))v=(born<=(lo+hi)/2)?hi:lo;
      if(v===born){return {err:'造不出非出生值（born='+born+' 量程 ['+lo+','+hi+']）'};}
      applyParam(B,s,v);
      renderParamPanel();
      var r2=window.__R126.rows()[idx];
      return {set:v, born:born, afterArm:r2?r2.born:null, btn:r2?r2.btn:null};
    },
    btn:function(idx){
      var rr=window.__R126.rows(), row=rr[idx];
      if(!row)return null;
      var pr=plist();          /* ★R143-m：与 rows() 同一份列表（已展开「物理参数」、已剔折叠头） */
      var r=pr[idx];if(!r)return null;
      var bs=r.getElementsByTagName('button'),bt=null;
      for(var j=0;j<bs.length;j++)if(bs[j].textContent==='默认')bt=bs[j];
      if(!bt)return null;
      /* ★★★R143-p 夹具修正（**规格变更，产品没错** —— 与 `plist()` 那次同类）：
         用户逐字「那个参数面板改成就是**初始打开时那么大小**，如果里面有展开项展开了，
         就靠**滑动条**来上下滑动」⇒ `#prows` 现在**会滚动**（产品里那段 maxHeight 封顶）。
         后果：`plist()` 展开「物理参数」后，靠下的行（实测 `W-circle/wbounc`，top=688）
         **掉在 `#prows` 可视区外**（容器 bottom=614）—— 直接量 rect 会拿到面板外的坐标，
         真鼠标点下去命中 `cv`（画布）⇒ 点空。实测症状 = D15 报
         `W-circle/wbounc: 出生 0.52 → 点后 0.55`（0.55 是 arm 值，说明**一下都没点中**）。
         ⇒ 量坐标前先把该行滚进 `#prows` 的可视区。**只动 `#prows` 自己的 scrollTop**，
           不调 `scrollIntoView`（那会顺带滚窗口/祖先，副作用面更大）。
         ★判据本身一个字没改、也没放宽 —— 改的只是"点之前先把目标滚到能点到的地方"。 */
      var box=document.getElementById('prows');
      if(box&&box.clientHeight>0){
        var rt=r.getBoundingClientRect(), pt=box.getBoundingClientRect();
        if(rt.top<pt.top-0.5){box.scrollTop+=(rt.top-pt.top);}
        else if(rt.bottom>pt.top+box.clientHeight+0.5){
          box.scrollTop+=(rt.bottom-(pt.top+box.clientHeight));
        }
      }
      var bb=bt.getBoundingClientRect();
      return {x:bb.x+bb.width/2,y:bb.y+bb.height/2};
    },
    // ★R126：把当前被测本体**钉成静态** —— DOM 交互类量测的「静场」前置。
    //   坑（本仪器第四轮实测）：产品是**直接** `Matter.Engine.update(MW.engine,1000/240)`
    //   （`index.html:10230`）⇒ `timing.timeScale` 无效；`MW.engine.enabled=false` 也无效
    //   （实测 400ms 仍位移 145px）。⇒ 唯一可靠的口径是**钉住本体**（本项目「钉住一律
    //   `Matter.Body.setStatic`」那条），位置与接触都不再变化，面板也就不会在帧间重排。
    settle:function(){
      var B=window.__B;
      if(B&&B.mb){
        if(typeof Matter!=='undefined'&&Matter.Body&&Matter.Body.setStatic){
          Matter.Body.setStatic(B.mb,true);
          if(Matter.Sleeping&&Matter.Sleeping.set)Matter.Sleeping.set(B.mb,false);
        }
        B.fixed=true;
      }
      return !!(B&&B.mb);
    },
    read:function(idx){
      var rr=window.__R126.rows(), row=rr[idx];
      return row?{v:row.born,disp:row.disp,label:row.label,id:row.id}:null;
    },
    // ★R126 诊断：点击无效时把「现场」打出来（不猜 —— 到底点到了谁、面板还在不在、本体对不对）
    crime:function(a){
      var e=document.elementFromPoint(a.x,a.y);
      return {
        elm:e?{tag:e.tagName,cls:String(e.className||''),
               txt:(e.textContent||'').slice(0,24),
               inPbox:!!e.closest('#pbox')}:null,
        panelOn:pbox.classList.contains('on'),
        bodyIsTarget:(paramBody===window.__B),
        bodyNull:(paramBody===null),
        pboxTop:pbox.style.top,pboxLeft:pbox.style.left,
        pboxRect:(function(){var r=pbox.getBoundingClientRect();
          return {x:r.x,y:r.y,w:Math.round(r.width),h:Math.round(r.height)};})()
      };
    },
    // 静态审计：PARAM_DEFS 里**写了**的数值字段在运行时必须是可用数字
    defAudit:function(){
      var F=['min','max','step','siK','def'],bad=[],miss=[],n=0;
      for(var k in PARAM_DEFS){
        var s=PARAM_DEFS[k];if(!s||s.key===undefined)continue;n++;
        var b=[],m=[];
        for(var f=0;f<F.length;f++){
          var fld=F[f];
          if(!Object.prototype.hasOwnProperty.call(s,fld)){m.push(fld);continue;}
          if(typeof s[fld]!=='number'||isNaN(s[fld]))b.push(fld+'='+String(s[fld]));
        }
        if(b.length)bad.push({key:k,bad:b});
        if(m.length)miss.push({key:k,miss:m});
      }
      return {n:n,bad:bad,nmiss:miss.length};
    }
  };
  return true;
}"""

DEVS = ['W-rect', 'W-circle', 'W-poly', 'spring', 'rope', 'rod', 'belt', 'hinge', 'ground']


def fmt(v):
    if v is None:
        return "None"
    if isinstance(v, float):
        return "%.6g" % v
    return str(v)


def main():
    print("被测基线: %s   模式: %s" % (os.path.basename(HTML), MODE))
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(900)
        st = pg.evaluate(SETUP, {"mode": MODE})
        pg.wait_for_timeout(150)
        pg.evaluate(HELPERS)
        print("世界初始: bodies=%s  模式=%s  GRAV=%s" % (st.get("n"), st.get("mode"), st.get("grav")))

        audit = pg.evaluate("()=>window.__R126.defAudit()")
        print("\n== 静态审计（只读）：PARAM_DEFS %d 个 key ==" % audit["n"])
        if audit["bad"]:
            for a in audit["bad"]:
                print("  ★ %-14s %s" % (a["key"], "，".join(a["bad"])))
        else:
            print("  写了却是 undefined/NaN 的数值字段：**无** ✅（字段未写 %d 个 key，属合法缺省）"
                  % audit["nmiss"])

        mism, ncmp, nskip = [], 0, 0
        for dev in DEVS:
            info = pg.evaluate(PLACE, {"dev": dev})
            if info.get("err"):
                print("\n== %-9s ==  ERR：%s" % (dev, info["err"]))
                continue
            print("\n== %-9s（kind=%s 名=%s，面板 %d 行）==" %
                  (dev, info.get("kind"), info.get("name"), len(info["rows"])))
            for row in info["rows"]:
                tag = "%s/%s" % (dev, row.get("id") or (row.get("label") or "?"))
                if not row.get("id"):
                    print("  [SKIP] %-20s 标签 %-14s 无 PARAM_DEFS 对应" % (tag, row.get("label")))
                    nskip += 1
                    continue
                if not row.get("hasBtn"):
                    print("  [ n/a] %-20s 布尔开关行（产品本来就没有「默认」按钮）" % tag)
                    nskip += 1
                    continue
                pg.evaluate("()=>window.__R126.settle()")   # ★静场：钉住本体（见 settle 的说明）
                ar = pg.evaluate("(i)=>window.__R126.arm(i)", row["idx"])
                if ar.get("err"):
                    print("  [SKIP] %-20s arm 失败：%s" % (tag, ar["err"]))
                    nskip += 1
                    continue
                if abs((ar.get("afterArm") if ar.get("afterArm") is not None else -99)
                       - row["born"]) < 1e-12:
                    print("  [SKIP] %-20s arm 没造出偏离（仍 %s）" % (tag, fmt(row["born"])))
                    nskip += 1
                    continue
                rect = pg.evaluate("(i)=>window.__R126.btn(i)", row["idx"])
                if not rect:
                    print("  [SKIP] %-20s 重渲染后找不到按钮" % tag)
                    nskip += 1
                    continue
                pg.mouse.click(rect["x"], rect["y"])
                pg.wait_for_timeout(180)
                rd = pg.evaluate("(i)=>window.__R126.read(i)", row["idx"]) or {}
                ncmp += 1
                born, armed, after = row["born"], ar.get("afterArm"), rd.get("v")
                if after is not None and abs(after - born) < 1e-9:
                    print("  [ OK ] %-20s 出生=%-9s arm→%-9s 点默认→%-9s  显示 %-10s ✅"
                          % (tag, fmt(born), fmt(armed), fmt(after), rd.get("disp")))
                else:
                    print("  [★MIS] %-19s 出生=%-9s arm→%-9s 点默认→%-9s  显示 %-10s ← 没回到出生值"
                          % (tag, fmt(born), fmt(armed), fmt(after), rd.get("disp")))
                    mism.append((tag, born, after, rd.get("disp")))

        print("\n== 汇总 ==")
        print("  对账 %d 行；跳过 %d 行（无按钮/布尔/arm 造不出偏离）" % (ncmp, nskip))
        if not mism:
            print("  ★「点『默认』== 回到出生值」**全部一致** ✅（本基线全绿）")
        else:
            print("  ★不一致 %d 行 —— 用户点「默认」会跳到「出生时都不是这个数」的值：" % len(mism))
            for tag, born, after, disp in mism:
                print("      · %-20s 出生 %-9s → 点默认后 %-9s（显示 %s）"
                      % (tag, fmt(born), fmt(after), disp))
        print("\n== 页面异常 ==\n" + ("\n".join(errs) if errs else "无"))
        br.close()
    print("\nR126A_DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
