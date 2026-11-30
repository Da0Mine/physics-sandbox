# -*- coding: utf-8 -*-
"""_probe_r92.py —— 逐物配对表的 **μ 通道**契约。

## 历史与 R115 的移植（先读这一段）
R92 的原始对象是 `wroll`（滚动摩擦）：R91 首版把它造成一条**普通滑块行**，用户要求
「要和滑动的一样，要有下拉框，要有针对每个物体的单独的参数」⇒ R91 把它接进了 μ/e 走的那条
渲染分支 `appendPairRow(spec,field)`（主行 + 「配对 ▾」下拉 → 逐物配对表；数据存 `B.pOv[key][field]`）。
R115（用户 2026-09-22）判定滚动摩擦是「两个模式都不行」的元凶，要求**整条链删除**
（详录见 index.html 的 `PARAM_DEFS` 注释块与 INVARIANTS §43.27）。

⇒ 本探针**不能退休**：`appendPairRow` 这条机制本身仍然活着，而且它的另外两个实例（μ、e）
还在被用户天天用。所以把守卫对象**换挂到 μ**（那份机制的参照实现本来就是 μ）：
  · A/B/C/E/F 五组逐条对应原组，只把 `wroll→wfrict`、`wRoll→wFrict`、
    `wRollEff→wEffMu`、`pOv[*].roll→pOv[*].mu`、输入域 `0.5/0.001→1/0.01`；
  · **新增 A4**：面板里**不许再有**「滚动摩擦」行（用户可见层，R115 的直接判据）；
  · **D 组（原「配对覆盖压过本体」的物理生效）如实退休为 SKIP** —— 见下面 D 组处的长注释，
    它**没有** μ 类比，硬造会变成量仪器的假判据。
⚠ 与 `_probe_r74.py` 的分工：r74 的 C1/C2 已经覆盖「A↔B 双向镜像」的 e/μ 写入语义；
  本探针管**行的结构与输入域**（下拉/逐物表行名/表头/接触区口径），不重复造第二套镜像夹具
  （E 组保留只是因为它在同一条链上顺带可得，不作为唯一证据）。

全部走**产品真路径**：真鼠标画圆 → 真右键 → 真点「参数」→ 真点面板里的控件
（`pg.click` 是真鼠标；只有读状态才用 evaluate）。

组 A 结构：μ 行必须有「配对 ▾」下拉 + 逐物表容器 + 归属「本体」；且**不许有**滚动摩擦行。
组 B 逐物表：展开 / 表头 / 行名（本体默认·地面·墙）/ 输入域上限取 spec（1 / 0.01）。
组 C 写入语义：本体行 → B.wFrict；配对行 → B.pOv[key].mu；× 清空 → 回 null。
组 D 物理生效（原 wroll 专属）—— **SKIP，理由见该处注释**。
组 E A↔B 双向镜像（与 r74 C1/C2 同一条规则，这里只作顺带交叉确认）。
组 F 接触区跟着展开的行切换口径。
组 G 页面零异常。

用法： D:/python3.12.1/python.exe _probe_r92.py [index.html]
末行 R92_ALL_OK: True
"""
import sys

from _harness import Suite

SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();
  return {mode:PHYS_MODE};
}"""

# 真鼠标画圆（与 r91 探针同一手法）
DRAW = r"""()=>{
  TOOL.mode='shape';TOOL.shape='circle';
  return {tool:TOOL.shape};
}"""

# 圆的墨线世界坐标（右键必须落在墨线上）
RIMP = r"""()=>{
  var B=null;for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];
    if(b.kind==='W'&&b.wshape==='circle')B=b;}
  if(!B)return null;
  return {x:B.x+B.pts[0][0], y:B.y+B.pts[0][1], cx:B.x, cy:B.y,
          rad:B.mb?B.mb.circleRadius:B.rad, id:B.mb?B.mb.id:null};
}"""

BODYIDX = r"""(mbid)=>{
  for(var i=0;i<bodies.length;i++){if(bodies[i].mb&&bodies[i].mb.id===mbid)return i;}
  return -1;
}"""

# 面板结构：每行的标签 / 有无下拉 / 逐物行数 / 是否展开
PANEL = r"""()=>{
  var box=document.getElementById('pbox');
  if(!box||!box.classList.contains('on'))return {open:false};
  var out={open:true,title:(document.getElementById('ptitle')||{}).textContent||'',rows:[]};
  var rs=document.getElementById('prows').querySelectorAll('.prow');
  for(var i=0;i<rs.length;i++){
    var lab=rs[i].querySelector('.plab');
    var pane=rs[i].querySelector('.ppairs');
    var inp=rs[i].querySelector('.ppc');
    out.rows.push({
      lab:lab?lab.textContent:null,
      own:(rs[i].querySelector('.pown')||{}).textContent||null,
      val:(rs[i].querySelector('.prval')||{}).textContent||null,
      hasDd:!!rs[i].querySelector('.pdd'),
      ddTxt:(rs[i].querySelector('.pdd')||{}).textContent||null,
      nPair:pane?pane.querySelectorAll('.pprow').length:0,
      open:!!(pane&&pane.classList.contains('on')),
      head:pane?((pane.querySelector('.pph')||{}).textContent||''):'',
      inputMax:inp?inp.max:null, inputStep:inp?inp.step:null
    });
  }
  var pc=document.getElementById('pcontacts');
  out.contactsOn=!!(pc&&pc.classList.contains('on'));
  out.contactsTitle=pc?((pc.querySelector('.pc-t')||{}).textContent||''):'';
  out.contactsRows=pc?pc.querySelectorAll('.pc-r').length:0;
  return out;
}"""

# 点某一行的「配对 ▾」下拉
CLICK_DD = r"""(label)=>{
  var rs=document.getElementById('prows').querySelectorAll('.prow');
  for(var i=0;i<rs.length;i++){
    var lab=rs[i].querySelector('.plab');
    if(!lab||lab.textContent.indexOf(label)<0)continue;
    var dd=rs[i].querySelector('.pdd');
    if(!dd)return {err:'no-dd'};
    dd.click();
    return {ok:true,lab:lab.textContent};
  }
  return {err:'no-row'};
}"""

# 读某一行展开的逐物表（名字 + 当前值）
PAIRS = r"""(label)=>{
  var rs=document.getElementById('prows').querySelectorAll('.prow');
  for(var i=0;i<rs.length;i++){
    var lab=rs[i].querySelector('.plab');
    if(!lab||lab.textContent.indexOf(label)<0)continue;
    var pane=rs[i].querySelector('.ppairs');
    if(!pane)return {err:'no-pane'};
    var prs=pane.querySelectorAll('.pprow'),out=[];
    for(var k=0;k<prs.length;k++){
      var inp=prs[k].querySelector('.ppc');
      out.push({name:(prs[k].querySelector('.ppn')||{}).textContent||'',
                val:inp?inp.value:null, set:!!(inp&&inp.classList.contains('set'))});
    }
    return {rows:out,open:pane.classList.contains('on'),
            head:(pane.querySelector('.pph')||{}).textContent||''};
  }
  return {err:'no-row'};
}"""

# 往某行的第 idx 个逐物输入框填值（再派发 change —— 产品的 onchange 就是这么挂的）
SET_PAIR = r"""(arg)=>{
  var rs=document.getElementById('prows').querySelectorAll('.prow');
  for(var i=0;i<rs.length;i++){
    var lab=rs[i].querySelector('.plab');
    if(!lab||lab.textContent.indexOf(arg.label)<0)continue;
    var pane=rs[i].querySelector('.ppairs');
    if(!pane)return {err:'no-pane'};
    /* ★2026-11-30 用户改版：全局值在**头部常驻输入框**（收起态就能改），
       展开的配对表只列「地面/墙/各物体」。idx<0 ⇒ 写头部那个框。 */
    if(arg.idx<0){
      var hs=Array.prototype.slice.call(rs[i].querySelectorAll('.ppc')).filter(function(el){return !el.closest('.ppairs');});
      if(!hs.length)return {err:'no-global'};
      var gi=hs[0];
      gi.value=(arg.val===null?'':String(arg.val));
      gi.dispatchEvent(new Event('change',{bubbles:true}));
      return {ok:true,now:gi.value,global:true};
    }
    var prs=pane.querySelectorAll('.pprow');
    if(arg.idx>=prs.length)return {err:'idx',n:prs.length};
    var inp=prs[arg.idx].querySelector('.ppc');
    inp.value=(arg.val===null?'':String(arg.val));
    inp.dispatchEvent(new Event('change',{bubbles:true}));
    return {ok:true,now:inp.value};
  }
  return {err:'no-row'};
}"""

# 点某行第 idx 个「×」（清空该对覆盖）
CLICK_X = r"""(arg)=>{
  var rs=document.getElementById('prows').querySelectorAll('.prow');
  for(var i=0;i<rs.length;i++){
    var lab=rs[i].querySelector('.plab');
    if(!lab||lab.textContent.indexOf(arg.label)<0)continue;
    var pane=rs[i].querySelector('.ppairs');
    if(!pane)return {err:'no-pane'};
    var prs=pane.querySelectorAll('.pprow');
    if(arg.idx>=prs.length)return {err:'idx'};
    var x=prs[arg.idx].querySelector('.ppx');
    if(!x)return {err:'no-x'};
    x.click();
    return {ok:true};
  }
  return {err:'no-row'};
}"""

# ★R115：原 ROLLSTATE（读 B.wRoll / pOv[*].roll / wRollEff）已不可用（三样都删了），
#   同一结构改挂 μ —— 读 B.wFrict / pOv[*].mu / wEffMu。
#   ⚠ 别拿 wEffMu 当「覆盖是否生效」的证据：它只读 B.wFrict（产品 8944 行），**不看 pOv**
#     —— 配对覆盖是在 pair 层（pairOvPairMb）落到 Matter 的 pair.friction 上的。
MUSTATE = r"""()=>{
  var B=null;for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];
    if(b.kind==='W'&&b.wshape==='circle')B=b;}
  if(!B)return {err:'no-ball'};
  var g=null;
  if(typeof pairOvPairMb==='function'&&B.mb&&MW)g=pairOvPairMb(B.mb,MW.ground);
  return {wFrict:B.wFrict,
          pOv:B.pOv?JSON.parse(JSON.stringify(B.pOv)):null,
          groundOv:(g&&g.mu!=null)?g.mu:null,
          eff:wEffMu(B)};
}"""

# 造第二个圆（用来测 A↔B 镜像与「其它物体」行）
MKBALL2 = r"""()=>{
  var bp=[],k,a;
  for(k=0;k<40;k++){a=k/40*6.2832;bp.push([980+Math.cos(a)*26,300+Math.sin(a)*26]);}
  var B=mkBoundary(bp,{shape:'circle',rad:26,closed:true});
  if(!B)return {err:'mk'};
  return {idx:bodies.indexOf(B),id:B.mb?B.mb.id:null};
}"""


def panel_row(p, label):
    for r in p.get("rows", []):
        if r["lab"] and label in r["lab"]:
            return r
    return None


def open_ball_panel(pg):
    """真鼠标：画圆 → 右键墨线 → 点菜单「参数」→ 面板打开 + **展开「物理参数」**。
    返回圆的心/半径。

    ★R143-m 夹具更新（**规格变更，产品没错**）：用户逐字「摩擦系数，弹性，空气阻力这三项
      统一再进一级下拉框，物理参数，展开后才显示」⇒ μ 行**默认不渲染**了。本探针守的是
      μ 行的渲染分支（`.pdd` 下拉 + 逐物表），与它在第几级无关 ⇒ 打开面板后补一次展开。
      不补的话 μ 行根本不在 DOM 里（R143-m 全量回归实测：A1/A2/A3 全红）。"""
    p = pg.evaluate(RIMP)
    if p is None:
        return None
    pg.mouse.click(p["x"], p["y"], button="right")
    pg.wait_for_timeout(400)
    # 菜单里的「参数」按钮
    pg.evaluate("""()=>{var b=document.querySelector('#menu [data-act="param"]');
                        if(b)b.click();return !!b;}""")
    pg.wait_for_timeout(400)
    got = pg.evaluate("""()=>{var b=document.querySelector('#pphys [data-physsw]');
                              if(b)b.click();return !!b;}""")
    pg.wait_for_timeout(300)
    if not got:
        print("   ！夹具警告：#pphys 折叠头不存在 ⇒ μ 行不会被渲染（改前版本应走到这里）")
    return p


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1500, 950)) as s:
        pg = s.page
        print("=" * 110)
        print("_probe_r92  基线 = %s" % html)
        print("=" * 110)
        pg.goto(s.url); pg.wait_for_timeout(800)

        # 能力体检（★R115：`wroll` 已删 ⇒ 它**应当缺席**，不是「缺能力」，
        #   缺席由 A4 正面断言；这里只要求 μ 通道 + 那条共用渲染分支还在）。
        capa = pg.evaluate(r"""()=>({
          wfrict: !!(typeof PARAM_DEFS!=='undefined'&&PARAM_DEFS&&PARAM_DEFS.wfrict),
          appendPairRow:(typeof appendPairRow==='function'),
          pairOvPairMb:(typeof pairOvPairMb==='function'),
          wrollStillThere: !!(typeof PARAM_DEFS!=='undefined'&&PARAM_DEFS&&PARAM_DEFS.wroll)})""")
        miss = [k for k, v in capa.items() if not v and k != "wrollStillThere"]
        if miss:
            print()
            print("!! 基线缺少本探针的前提能力：%s" % ", ".join(miss))
            print("R92_ALL_OK: False")
            return
        print("  能力体检：wroll 仍在 = %s（R115 之后**应为 False**；True 由 A4 判红）"
              % capa.get("wrollStillThere"))

        # ── 画圆并开面板 ──────────────────────────────────────────────
        pg.evaluate(SETUP)
        pg.evaluate(DRAW)
        pg.mouse.move(600, 200); pg.mouse.down()
        pg.mouse.move(600, 340, steps=8); pg.mouse.up()
        pg.wait_for_timeout(2600)
        info = open_ball_panel(pg)
        print("  圆：圆心(%.0f,%.0f) 半径=%.2f id=%s" % (info["cx"], info["cy"], info["rad"], info["id"]))

        P = pg.evaluate(PANEL)
        print("  面板 title=%s  行数=%d" % (P.get("title"), len(P.get("rows", []))))
        for r in P.get("rows", []):
            print("    · %-12s own=%s val=%-8s dd=%s pairRows=%d"
                  % (r["lab"], r["own"], r["val"], r["hasDd"], r["nPair"]))

        # ══════════ 组 A：μ 行的结构（那条共用渲染分支） ══════════
        print("\n【A】μ 行必须有「配对 ▾」下拉 + 逐物表容器；且不许再有「滚动摩擦」行")
        rm = panel_row(P, "摩擦")
        s.chk("A1 面板里有 μ 行（摩擦系数 μ）", rm is not None,
              "lab=%s" % (rm["lab"] if rm else None))
        s.chk("A2 μ 行有「配对 ▾」下拉按钮（appendPairRow 这条分支的标志）",
              bool(rm and rm["hasDd"]), "hasDd=%s" % (rm and rm["hasDd"]))
        s.chk("A3 μ 行有逐物表容器且非空（本体默认/地面/墙…）",
              bool(rm and rm["nPair"] > 0), "pairRows=%s" % (rm and rm["nPair"]))
        # ★R115 新增：用户可见层不许残留滚动摩擦行（这一条就是用户那句
        #   「把滚动摩擦的参数调节删了」的直接判据，负对照 = R115_noroll_pre ⇒ 红）。
        s.chk("A4 ★R115：面板里**没有**「滚动摩擦」行（圆的摩擦调节只剩 μ 一个旋钮）",
              not any("滚动摩擦" in (r["lab"] or "") for r in P.get("rows", [])),
              "rows=%s" % [r["lab"] for r in P.get("rows", [])])

        # ══════════ 组 B：逐物配对表内容 ══════════
        print("\n【B】展开后的逐物表")
        pg.evaluate(CLICK_DD, "摩擦")
        pg.wait_for_timeout(250)
        pairs = pg.evaluate(PAIRS, "摩擦")
        names = [r["name"] for r in pairs.get("rows", [])]
        print("  表头=%s" % pairs.get("head"))
        print("  逐物行：%s" % names)
        s.chk("B1 点「配对 ▾」后展开（open=true）", bool(pairs.get("open")),
              "open=%s" % pairs.get("open"))
        s.chk("B2 表头写的是摩擦系数那一项（不是别的通道）",
              "摩擦" in (pairs.get("head") or ""), "head=%s" % pairs.get("head"))
        # ★2026-11-30 用户改版：全局（本体默认）已提到头部常驻输入框，展开表只列对端。
        s.chk("B3 逐物行 = 地面 + 墙（+ 场上其它物体）；不再重复「本体默认」",
              len(names) >= 2 and names[0] == "地面" and names[1] == "墙"
              and "本体默认" not in names,
              "%s" % names)
        P2 = pg.evaluate(PANEL)
        rm2 = panel_row(P2, "摩擦")
        # ⚠ 旧基线里若 μ 是普通滑块行、没有 .ppc ⇒ inputMax 为 None。必须先判非空再 float()，
        #   否则本探针会 Traceback（违反「只许大声红」纪律）。
        s.chk("B4 输入域上限取 spec：μ 是 max=1 / step=0.01（写死会让摩擦系数能填到物理无意义区间）",
              bool(rm2 and rm2["inputMax"] is not None and rm2["inputStep"] is not None
                   and abs(float(rm2["inputMax"]) - 1.0) < 1e-9
                   and abs(float(rm2["inputStep"]) - 0.01) < 1e-9),
              "μ max=%s step=%s" % (rm2 and rm2["inputMax"], rm2 and rm2["inputStep"]))

        # ══════════ 组 C：写入语义 ══════════
        print("\n【C】写入语义：本体行 → B.wFrict；配对行 → B.pOv[key].mu")
        st0 = pg.evaluate(MUSTATE)
        print("  初始：wFrict=%s groundOv=%s eff=%s" % (st0["wFrict"], st0["groundOv"], st0["eff"]))
        s.chk("C0 初始未调过：本体 null、该对无覆盖、生效值 = 大学默认 0.08",
              st0["wFrict"] is None and st0["groundOv"] is None
              and abs(st0["eff"] - 0.08) < 1e-9, "%s" % st0)

        pg.evaluate(SET_PAIR, {"label": "摩擦", "idx": -1, "val": 0.3})   # 头部全局框
        pg.wait_for_timeout(250)
        st1 = pg.evaluate(MUSTATE)
        print("  头部全局框填 0.3 → wFrict=%s eff=%s" % (st1["wFrict"], st1["eff"]))
        s.chk("C1 头部**全局输入框**写入本体字段 B.wFrict",
              st1["wFrict"] is not None and abs(st1["wFrict"] - 0.3) < 1e-9,
              "wFrict=%s" % st1["wFrict"])

        pg.evaluate(SET_PAIR, {"label": "摩擦", "idx": 0, "val": 0.2})     # 地面（展开表第 0 行）
        pg.wait_for_timeout(250)
        st2 = pg.evaluate(MUSTATE)
        print("  地面行填 0.2 → pOv=%s groundOv=%s" % (st2["pOv"], st2["groundOv"]))
        s.chk("C2 「地面」行写入该对覆盖 B.pOv['@ground'].mu（逐物）",
              st2["groundOv"] is not None and abs(st2["groundOv"] - 0.2) < 1e-9,
              "groundOv=%s pOv=%s" % (st2["groundOv"], st2["pOv"]))
        if st2["pOv"]:
            gk = st2["pOv"].get("@ground")
            s.chk("C3 覆盖里带着 mu 字段（数据结构与 e 并列）",
                  gk is not None and "mu" in gk, "entry=%s" % gk)

        pg.evaluate(CLICK_X, {"label": "摩擦", "idx": 0})                  # 清空地面
        pg.wait_for_timeout(250)
        st3 = pg.evaluate(MUSTATE)
        s.chk("C4 「×」清空该对覆盖 → 回到 null（跟随默认规则）",
              st3["groundOv"] is None, "groundOv=%s" % st3["groundOv"])

        # ══════════ 组 D：退休（原「wroll 配对覆盖压过本体」的物理生效） ══════════
        # ★为什么必须退休而不是改挂 μ（**不许伪造一条判据来填坑**）：
        #   原 D 的机理是「本体 wroll=0（本应永动）+ 地面配对 wroll=0.05 ⇒ 球照样停下」，
        #   用它证明「配对覆盖的优先级压过本体」。这条**没有 μ 类比**：
        #   R115 之后「纯滚动没有任何耗散通道」是已知事实（见 index.html 的 R115 注释块）——
        #   Matter 的滑动摩擦只对**接触点有相对滑移**的那一段做功，球一旦滚起来（|v−ωR|→0）
        #   切向冲量就归零 ⇒ **无论 μ 多大，纯滚动的球都不会停**。于是「覆盖面 ⇒ 停下」
        #   这个可分离的臂在 μ 通道上根本造不出来；硬造只会量到「滑动段的长短」，
        #   那是相位/负载敏感的量（等于拿噪声当阈值，R78/R79 各付过一次学费）。
        #   ⇒ 如实登记为 SKIP，并指出替代覆盖：μ/e 的**写入与镜像**语义由本探针 C 组与
        #     `_probe_r74.py` C1/C2 负责；「配对值真的进了 Matter 的 pair」由
        #     `pairOvPairMb` 的返回（C2）与 `refreshAllPairs` 的 pair 刷新负责，两者都有独立守卫。
        s.skip("D 组：配对覆盖压过本体的**物理生效**（原 wroll 专属）",
               "R115 删除滚动摩擦后，纯滚动无耗散 ⇒ μ 通道造不出「覆盖面即停下」的可分离臂；"
               "写入/镜像由 C 组 + _probe_r74 C1/C2 覆盖，pair 层由 pairOvPairMb 覆盖")

        # ══════════ 组 E：A↔B 双向镜像 ══════════
        print("\n【E】A↔B 双向镜像（与 μ 同一条规则：A 面板设「相对 B」⇒ B 面板同步）")
        pg.goto(s.url); pg.wait_for_timeout(700)
        pg.evaluate(SETUP)
        pg.evaluate(DRAW)
        pg.mouse.move(600, 200); pg.mouse.down(); pg.mouse.move(600, 340, steps=8); pg.mouse.up()
        pg.wait_for_timeout(2400)
        b2 = pg.evaluate(MKBALL2)
        print("  第二球 idx=%s id=%s" % (b2.get("idx"), b2.get("id")))
        i1 = open_ball_panel(pg)
        pg.evaluate(CLICK_DD, "摩擦")
        pg.wait_for_timeout(250)
        pairsE = pg.evaluate(PAIRS, "摩擦")
        namesE = [r["name"] for r in pairsE.get("rows", [])]
        print("  逐物行：%s" % namesE)
        tgt = None
        for i, nm in enumerate(namesE):
            if nm not in ("本体默认", "地面", "墙"):
                tgt = i
                break
        s.chk("E1 场上第二个物体出现在逐物表里", tgt is not None, "%s" % namesE)
        if tgt is not None:
            pg.evaluate(SET_PAIR, {"label": "摩擦", "idx": tgt, "val": 0.15})
            pg.wait_for_timeout(300)
            mir = pg.evaluate(r"""()=>{
              var bs=[];for(var i=0;i<bodies.length;i++){var b=bodies[i];
                if(b.kind==='W'&&b.wshape==='circle')bs.push(b);}
              return bs.map(function(b){return {id:b.mb.id,
                pOv:b.pOv?JSON.parse(JSON.stringify(b.pOv)):null};});
            }""")
            print("  两球 pOv=%s" % mir)
            both = all(m["pOv"] and any(v.get("mu") == 0.15 for v in m["pOv"].values())
                       for m in mir)
            s.chk("E2 写入是**双向**的：A 与 B 的 pOv 都拿到 mu=0.15",
                  bool(mir) and both, "%s" % mir)

        # ══════════ 组 F：接触区跟着展开的行切换口径 ══════════
        print("\n【F】接触区口径跟随展开的行")
        pcE = pg.evaluate(PANEL)
        print("  联系区 title=%s 行数=%s" % (pcE.get("contactsTitle"), pcE.get("contactsRows")))
        # ★★★R143-l（用户 2026-10-16：「把参数面板最底下这个**给删了**，不需要显示这个全场和
        #   什么什么接触或什么的对象」）—— F1 原本守的「展开 μ 行 ⇒ 接触区标题切到摩擦系数
        #   那一项」守的是**被删掉的那一块** ⇒ 反转成**正向守卫**：它必须不存在。
        #   READ 里的 `pc` 本来就是软读（`pc?…:…`），所以这里只改断言，不动取证代码。
        s.chk("F1 ★接触区整块已按用户要求删除（on 必须为假 ∧ 没有标题）",
              (not pcE.get("contactsOn")) and not (pcE.get("contactsTitle") or ""),
              "on=%s title=%r ｜ 用户原话：「把参数面板最底下这个给删了，不需要显示这个全场和"
              "什么什么接触或什么的对象」"
              % (pcE.get("contactsOn"), pcE.get("contactsTitle")))

        s.chk("G 页面零异常", not s.pageerrors,
              str(s.pageerrors[:3]) if s.pageerrors else "无")

        print()
        sr = s.skip_report()
        print("R92_ALL_OK: %s   （SKIP: %s）" % (len(s.failed) == 0, sr))


if __name__ == "__main__":
    main()
