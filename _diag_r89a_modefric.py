"""
_diag_r89a_modefric.py —— 只打印数据。用户⑥：「换到高中模式后再换回来，无论怎么调节摩擦系数和
碰撞系数都没效果了」。

【R89a2 顺序修正】bug 复现的必要顺序是「**从未调过参** → 切高中 → 切回大学 → 再调参」：
  首版（R89a）先调 μ=0.3 再切模式，体已有 wFrict ⇒ applyWFrict 对它永远生效，复现不了。
  代码事实（R89a 已定位，此顺序用于坐实）：
    · applyWFrict 行7018：wFrict==null 时 高中→写 mb.friction=0；大学→v=null **早退不恢复 0.08**
      ⇒ 往返后 mb.friction 钉死在 0（且 frictionStatic 也是 0）。
    · applyWBounc 行7035：wBounc==null 恒早退；但高中期间 applyWFrict→applyEffRest 已把
      mb.restitution 写成 wEffE(high)=0，切回后同样钉死在 0（默认圆本应 BALL_REST）。
    · 模式切换处理器（行8633）只调 applyWFrict —— 覆盖不全。
  「再调参没效果」的验证重点：调参路径本身（applyParam→applyWFrict）对 wFrict 非 null 的体
  是通的 —— 所以要区分「完全没效果」vs「只有**默认圆的 restitution** 被钉死」。
  本诊断新增：真 DOM 交互（renderParamPanel 面板里的数字框 onchange）验证 UI 层也通。

要分清的四种可能（先量后改，不许猜）：
  A. **写入丢失**：面板把值写进了 B.wFrict/wBounc，但真正决定碰撞的字段（mb.friction /
     mb.restitution / parts[*] / pair.*）没跟着变 —— 那问题在 applyWFrict/applyWBounc 或提交处。
  B. **读侧被模式卡住**：字段写对了，但物理读的是一个仍按旧模式算的派生量
     （wEffMu / wEffE / effRest / wAirDef 都读 PHYS_MODE），或 pair 覆盖把值盖掉了。
  C. **配对覆盖残留**：W 体的 μ/e 面板走的是**配对表**（bodyPid 键 + '@ground'），
     模式切换会不会让 pOv 的键对不上（例如体被重建 ⇒ _pid 变了）？
  D. **面板显示与物理不同源**：读数变了而 mb.* 没变（正是 R76 用户①踩过的「读数 0 而照旧有摩擦」）。
  ⇒ 所以必须**同时**打印：实体字段 / Matter 体字段 / parts / 活动 pair / 地面 / 面板读数。

走**产品真路径**：
  · 造体 = `TOOL.mode='shape'` + 真鼠标拖（与 _probe_r88 组 H 同一条）
  · 切模式 = 真点 `#smenu .sbtn[data-mode=...]`
  · 调参数 = 真调 `applyParam(B, PARAM_DEFS.wfrict/wbounc, v)`（面板每一条滑块/输入框最终都走它）
    + 真面板交互（selectBody → renderParamPanel → 真数字框 onchange）
  · 配对覆盖 = 真调 `setPairOv(B,'@ground','mu',v)`（配对表那一行走它）
  每一步之后都**等几帧**再读（pair 值只在帧里被 refreshAllPairs/refreshWPairs 刷）。

用法： D:/python3.12.1/python.exe _diag_r89a_modefric.py [index.html]
"""
import sys

from _harness import Suite

# 造一个落在**地面**上的方块，让「方块↔地面」这一对真的存在（pair 只在接触后才在 list 里）
SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  window.__pm=(typeof PHYS_MODE!=='undefined')?PHYS_MODE:'?';
  return {mode:window.__pm,groundY:groundY,nBodies:bodies.length};
}"""

# 真路径造体：TOOL.mode='shape' + 真鼠标拖（拖到地面上方，靠重力落下去坐实接触）
ARM = r"""()=>({mode:(function(){TOOL.mode='shape';TOOL.shape='rect';return TOOL.mode;})(),
                shape:TOOL.shape,phys:PHYS_MODE})"""

# 全链读数：实体 / Matter 体 / parts / 活动 pair / 地面 / 面板
READ = r"""()=>{
  var out={phys:PHYS_MODE,err:null};
  var B=null,i,k;
  for(i=bodies.length-1;i>=0;i--){if(bodies[i].kind==='W'){B=bodies[i];break;}}
  if(!B){out.err='no-W';return out;}
  function bs(b){
    if(!b)return null;
    var m={f:b.friction,fs:b.frictionStatic,r:b.restitution,air:b.frictionAir,
           isStatic:!!b.isStatic,label:b.label||''};
    if(b.parts&&b.parts.length>1){
      m.parts=b.parts.map(function(q){return {f:q.friction,fs:q.frictionStatic,r:q.restitution,air:q.frictionAir};});
    }
    return m;
  }
  out.box={pid:(typeof bodyPid==='function')?bodyPid(B):null,
           wFrict:(B.wFrict==null)?'null':B.wFrict,
           wBounc:(B.wBounc==null)?'null':B.wBounc,
           wAir:(B.wAir==null)?'null':B.wAir,
           wMuIdeal:(typeof wMuIdeal==='function')?wMuIdeal(B):'?',
           wEffMu:(typeof wEffMu==='function')?wEffMu(B):'?',
           wEffE:(typeof wEffE==='function')?wEffE(B):'?',
           effRest:(typeof effRest==='function')?effRest(B):'?',
           pOv:B.pOv?JSON.parse(JSON.stringify(B.pOv)):null,
           mb:bs(B.mb)};
  out.ground=bs(MW?MW.ground:null);
  out.panel={};
  try{
    // R89a 修仪器错①：paramV 真签名是 paramV(B,'wfrict') 字符串 id —— 传 spec 对象会抛
    // TypeError 落进 catch，面板列全 None（首版就是这样，同源性根本没量到）。
    out.panel.wfrict=(typeof paramV==='function')?paramV(B,'wfrict'):'?';
    out.panel.wbounc=(typeof paramV==='function')?paramV(B,'wbounc'):'?';
  }catch(e){out.panel.err=String(e);}
  var pairs=[];
  if(MW&&B.mb){
    var L=MW.engine.pairs.list;
    for(k=0;k<L.length;k++){
      var pr=L[k],pa=pr.bodyA.parent||pr.bodyA,pb=pr.bodyB.parent||pr.bodyB;
      if(pa!==B.mb&&pb!==B.mb)continue;
      var other=(pa===B.mb)?pb:pa;
      var ov=(typeof pairOvPairMb==='function')?pairOvPairMb(pa,pb):null;
      pairs.push({other:(typeof matterBodyLabel==='function')?matterBodyLabel(other):(other.label||'?'),
                  friction:pr.friction,frictionStatic:pr.frictionStatic,restitution:pr.restitution,
                  ov_mu:ov?ov.mu:null,ov_e:ov?ov.e:null});
    }
  }
  out.pairs=pairs;
  out.boxPos={x:Math.round(B.x*10)/10,y:Math.round(B.y*10)/10,
              vy:Math.round((B.mb?B.mb.velocity.y:0)*1000)/1000,
              contactGround:(B.y+B.hh)>=groundY-0.6};
  return out;
}"""

# 真调参数（面板滑块/输入框的最终落点）
SETP = r"""()=>{
  var B=null,i;
  for(i=bodies.length-1;i>=0;i--){if(bodies[i].kind==='W'){B=bodies[i];break;}}
  if(!B)return {err:'no-W'};
  var r={};
  if(window.__mu!=null){r.mu=applyParam(B,PARAM_DEFS.wfrict,window.__mu);}
  if(window.__e!=null){r.e=applyParam(B,PARAM_DEFS.wbounc,window.__e);}
  return r;
}"""

# 真调配对覆盖（面板「配对 ▾ → 地面」那一行）
SETOV = r"""()=>{
  var B=null,i;
  for(i=bodies.length-1;i>=0;i--){if(bodies[i].kind==='W'){B=bodies[i];break;}}
  if(!B)return {err:'no-W'};
  setPairOv(B,'@ground','mu',window.__ovmu);
  if(typeof refreshPairUI==='function')refreshPairUI();
  return {pOv:B.pOv};
}"""

CLICKMODE = r"""(m)=>{
  var b=document.querySelector('#smenu .sbtn[data-mode="'+m+'"]');
  if(!b)return {err:'no-btn',have:(document.querySelectorAll('#smenu .sbtn').length)};
  b.click();
  return {phys:PHYS_MODE,clicked:m};
}"""

# R89a2 新增：真 DOM 交互 —— 打开该体的参数面板，把「摩擦系数」配对表「本体默认」行的
# 数字框用真实 onchange 置值（用户操作 = 在框里输数字 + 回车/失焦，最终走 inp.onchange）。
DOMSET = r"""(arg)=>{
  var idx=arg.idx,field=arg.field,val=arg.val;   // field: 'wfrict'|'wbounc'
  var target=bodies[idx];
  if(!target||target.kind!=='W')return {err:'no-W',idx:idx};
  // R89a 修仪器错③：产品里没有 selectBody，开面板真名是 openParams(B,d)
  openParams(target,null);
  // 找到对应 spec 的行（W 体 μ/e 走 appendPairRow，「本体默认」行的 input.ppc）
  var rows=document.querySelectorAll('#prows .prow');
  var hit=null;
  for(i=0;i<rows.length;i++){
    var lab=rows[i].querySelector('.plab');
    if(lab&&(lab.textContent.indexOf(field==='wfrict'?'摩擦':'弹性')>=0)){hit=rows[i];break;}
  }
  if(!hit)return {err:'no-row',rows:rows.length};
  var inp=hit.querySelector('input.ppc');
  if(!inp)return {err:'no-pair-input'};
  inp.value=String(val);
  inp.dispatchEvent(new Event('change',{bubbles:true}));
  return {ok:true,field:field,val:val,
          wFrict:target.wFrict,wBounc:target.wBounc,
          panelShown:hit.querySelector('.prval').textContent};
}"""


def dump(pg, tag):
    q = pg.evaluate(READ)
    if q.get("err"):
        print("  %-26s → %s" % (tag, q)); return q
    b, g, p = q["box"], q["ground"], q["panel"]
    print("  %-26s [%s]" % (tag, q["phys"]))
    print("     实体: wFrict=%-6s wBounc=%-6s wAir=%-6s | wMuIdeal=%-5s wEffMu=%-6s wEffE=%-6s effRest=%-6s"
          % (b["wFrict"], b["wBounc"], b["wAir"], b["wMuIdeal"], b["wEffMu"], b["wEffE"], b["effRest"]))
    print("     面板: μ=%-6s e=%-6s    (若与实体字段不同源 ⇒ 就是「读数/物理两张皮」)"
          % (p.get("wfrict"), p.get("wbounc")))
    print("     Matter体: friction=%-6s frictionStatic=%-6s restitution=%-6s air=%-8s static=%s"
          % (b["mb"]["f"], b["mb"]["fs"], b["mb"]["r"], b["mb"]["air"], b["mb"]["isStatic"]))
    if b["mb"].get("parts"):
        seg = " ".join("(f%s fs%s r%s)" % (x["f"], x["fs"], x["r"]) for x in b["mb"]["parts"][:4])
        print("     体 parts(%d): %s%s" % (len(b["mb"]["parts"]), seg,
                                           " …" if len(b["mb"]["parts"]) > 4 else ""))
    print("     地面: friction=%-6s frictionStatic=%-6s restitution=%-6s"
          % (g["f"], g["fs"], g["r"]) if g else "     地面: 无")
    print("     pOv=%s" % b["pOv"])
    print("     活动 pair(%d): %s" % (len(q["pairs"]), "; ".join(
        "%s[f=%.3f fs=%.3f r=%.3f ov_mu=%s ov_e=%s]" % (x["other"], x["friction"], x["frictionStatic"],
                                                        x["restitution"], x["ov_mu"], x["ov_e"])
        for x in q["pairs"]) if q["pairs"] else "（无接触对）"))
    print("     位置 x=%.1f y=%.1f vy=%.3f 贴地=%s" % (q["boxPos"]["x"], q["boxPos"]["y"],
                                                       q["boxPos"]["vy"], q["boxPos"]["contactGround"]))
    sys.stdout.flush()
    return q


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 116)
        print("_diag_r89a_modefric  基线 = %s" % html)
        print("=" * 116)

        pg.goto(s.url); pg.wait_for_timeout(700)
        st = pg.evaluate(SETUP)
        print("\n【0】清场：mode=%s groundY=%s 剩余体 %s" % (st["mode"], st["groundY"], st["nBodies"]))

        ar = pg.evaluate(ARM)
        print("【0】武装矩形工具：%s" % ar)
        pg.mouse.move(500, 300); pg.mouse.down()
        for k in range(1, 9):
            pg.mouse.move(500 + 12 * k, 300 + 9 * k)
        pg.mouse.up()
        pg.wait_for_timeout(2500)          # 等它落到地面并坐实接触（pair 才会进 list）
        print("\n【1】初始（大学模式，未调过任何参数）")
        q1 = dump(pg, "初始")

        print("\n【2】真点「高中模式」按钮（**不调参**直接切 —— bug 的必要顺序）")
        print("     点击结果 %s" % pg.evaluate(CLICKMODE, "high"))
        pg.wait_for_timeout(500)
        dump(pg, "刚切到高中(未调参)")

        print("\n【3】真点「大学模式」按钮切回来（**问题的现场**：mb.friction 被 applyWFrict 早退钉在 0？）")
        print("     点击结果 %s" % pg.evaluate(CLICKMODE, "uni"))
        pg.wait_for_timeout(500)
        dump(pg, "切回大学(未再调参)")

        print("\n【4】切回后再调 μ=0.55 / e=0.90（applyParam 路径 —— 用户说这一步没效果）")
        pg.evaluate("()=>{window.__mu=0.55;window.__e=0.90;}")
        print("     applyParam 返回 %s" % pg.evaluate(SETP))
        pg.wait_for_timeout(400)
        dump(pg, "切回后调 μ=.55 e=.9")

        # 取当前 W 体引用供 DOMSET 用（R89a 修仪器错②：DOMSET 的「B」必须直接当实体用，
        # 传 {idx} 这种包装对象会 no-W —— JSON 里拿不到实体引用，改为按序号反查）
        BIDX = pg.evaluate(r"""()=>{var i;
          for(i=bodies.length-1;i>=0;i--){if(bodies[i].kind==='W')return i;}
          return -1;}""")

        print("\n【5】真 DOM 交互：打开参数面板，摩擦行「本体默认」数字框 onchange 置 0.25")
        r5 = pg.evaluate(DOMSET, {"idx": BIDX, "field": "wfrict", "val": 0.25})
        print("     DOMSET 返回 %s" % r5)
        pg.wait_for_timeout(400)
        dump(pg, "DOM 摩擦行 μ=.25")

        print("\n【6】真 DOM 交互：弹性行「本体默认」数字框 onchange 置 0.70")
        r6 = pg.evaluate(DOMSET, {"idx": BIDX, "field": "wbounc", "val": 0.70})
        print("     DOMSET 返回 %s" % r6)
        pg.wait_for_timeout(400)
        dump(pg, "DOM 弹性行 e=.70")

        print("\n【7】改用**配对表**直接设「相对地面」μ=0.70（另一条写入路径）")
        pg.evaluate("()=>{window.__ovmu=0.70;}")
        print("     setPairOv 返回 %s" % pg.evaluate(SETOV))
        pg.wait_for_timeout(400)
        dump(pg, "配对覆盖 μ=0.70")

        print("\n【8】对照：新建第二个方块（当前大学模式、未调参），验证**新体**默认值是否正常")
        pg.evaluate(ARM)
        pg.mouse.move(800, 260); pg.mouse.down()
        for k in range(1, 8):
            pg.mouse.move(800 + 14 * k, 260 + 10 * k)
        pg.mouse.up()
        pg.wait_for_timeout(2200)
        dump(pg, "新体默认(对照)")

        print("\n【9】页面异常：%s" % (str(s.pageerrors[:3]) if s.pageerrors else "无"))


if __name__ == "__main__":
    main()
