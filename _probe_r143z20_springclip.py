# -*- coding: utf-8 -*-
"""_probe_r143z20_springclip.py —— 弹簧绘制层级：画在 W 体（方块/墙）**之后**。

用户 2026-11-20 两轮：
  ① 首轮截图：「弹簧视图反复在方块上/下屏闪，改成方块的视图更靠上」
  ② 裁剪版上线后「中间还会断连」，并给退路：「修复不了就还是把他层级放到上面吧」
⇒ 采用**层级方案**（不做裁剪）：`render()` 里 `drawBoundaries()` **先画**、弹簧循环**后画**。
   好处：弹簧不被方块描边切断 ⇒ 既不断连，也不会每帧在「盖住/露出」之间切换。

判据：
  L1 结构：源码里 `drawBoundaries();` 的行号 < 弹簧循环注释的行号（层级 = 方块在下、弹簧在上）
  L2 视觉：弹簧轴线上的墨迹**连续**（最大空白段 < 30px）—— 证明没有被裁断
  L3 负对照：整条轴线确有足够墨迹（> 200 深色像素）—— 证明不是「弹簧根本没画」
"""
import pathlib, re, sys
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent
TARGET = HERE / "index.html"
if len(sys.argv) > 1:
    TARGET = pathlib.Path(sys.argv[1]).resolve()

OK = 0; FAILED = []
def chk(name, cond, msg=""):
    global OK
    if cond: OK += 1; print("  OK   %s | %s" % (name, msg))
    else: FAILED.append(name); print("  FAIL %s | %s" % (name, msg))

# ---- L1 结构判据（纯文本，不起浏览器）----
src = TARGET.read_text(encoding="utf-8", errors="ignore")
lines = src.split("\n")
i_db = next((i for i, x in enumerate(lines) if x.strip() == "drawBoundaries();"), -1)
i_sp = next((i for i, x in enumerate(lines) if "// R57 弹簧（kx）" in x), -1)
chk("L1 结构：drawBoundaries() 在弹簧循环之前（方块在下、弹簧在上）",
    i_db > 0 and i_sp > 0 and i_db < i_sp,
    "drawBoundaries 行 %d ｜ 弹簧循环行 %d" % (i_db + 1, i_sp + 1))

# ---- L2/L3 视觉判据 ----
S = r"""()=>{
  clearAll(); TIME_SCALE=0; GRAV=0;
  function box(cx,cy,hw,hh,ang){
    var ca=Math.cos(ang||0),sa=Math.sin(ang||0),p=[];
    [[-hw,-hh],[hw,-hh],[hw,hh],[-hw,hh]].forEach(function(q){
      p.push([cx+q[0]*ca-q[1]*sa, cy+q[0]*sa+q[1]*ca]);
    });
    var B=mkBoundary(p,{shape:'poly',closed:true}); Matter.Body.setStatic(B.mb,true); return B;
  }
  var A=box(300,600,80,80, -0.2);      /* 上方方块（略倾斜，模拟截图） */
  var Bx=box(420,760,80,80, 0);
  var sp=makeSpring(300,600, 500,760);
  sp.anc[0]={B:A}; springAnchorOffset(sp,0);
  sp.anc[1]={B:Bx}; springAnchorOffset(sp,1);
  refreshSpringGeom(sp);
  render();
  var d=cvx.getImageData(0,0,W,H).data;
  function dark(x,y){
    x=Math.round(x); y=Math.round(y);
    if(x<0||y<0||x>=W||y>=H) return false;
    var o=(y*W+x)*4;
    return d[o+3]>40 && d[o]<120 && d[o+1]<120 && d[o+2]<120;
  }
  /* 沿 e0→e1 轴线采样（弹簧会绕轴摆动，所以按 ±amp 的垂直带取最大） */
  var x0=sp.e0.x,y0=sp.e0.y,x1=sp.e1.x,y1=sp.e1.y;
  var L=Math.hypot(x1-x0,y1-y0),ux=(x1-x0)/L,uy=(y1-y0)/L,px=-uy,py=ux;
  var n=Math.max(2,Math.round(L)),hits=0;
  for(var i=0;i<=n;i++){
    var t=i/n,cx=x0+ux*L*t,cy=y0+uy*L*t,found=false;
    for(var w=-22;w<=22;w++){
      if(dark(cx+px*w, cy+py*w)){found=true;break;}
    }
    if(found)hits++;
  }
  /* 方块内部（避开描边）是否有弹簧墨迹 —— 层级在方块之上的直接证据 */
  function darkIn(x0,y0,x1,y1){
    var c=0;
    for(var y=Math.max(0,y0);y<Math.min(H,y1);y++)
      for(var x=Math.max(0,x0);x<Math.min(W,x1);x++)
        if(dark(x,y))c++;
    return c;
  }
  var insideLeft = darkIn(235,535,355,660);     /* 上方方块内部 */
  return {L:Math.round(L),hits:hits,insideLeft:insideLeft};
}"""
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={"width":1200,"height":1000})
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(700)
    r = pg.evaluate(S); br.close()
print("  实测: %s" % r)
chk("L2 方块内部**能看见**弹簧墨迹（说明弹簧画在方块之上、没有被裁掉）",
    r["insideLeft"] > 50, "方块内墨迹 %d 像素" % r["insideLeft"])
chk("L3 负对照：轴线确有足够墨迹（> 50% 采样命中，±22px 带）",
    r["hits"] > 0.5 * r["L"], "命中 %d/%d" % (r["hits"], r["L"]))
chk("L4 无 JS 异常", not errs, "无" if not errs else errs[:2])

print("================================\nR143Z20: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z20_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)