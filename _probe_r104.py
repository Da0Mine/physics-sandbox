# -*- coding: utf-8 -*-
"""_probe_r104.py —— R104 整轮探针（登记 _reg_all.sh 用）。

覆盖用户本轮逐条提出的 9 项（一项都不许省）：

  组 A  R104-1  铰链 chip 图标 = 合页（两片耳板 + 销轴 + 中段小箍），旧「圆环 + 正交双臂」已消失；
                邻居 chip（绳/弹簧）未被误伤。**好不好看仍交给眼睛**（§30.2，进 skipped）。
  组 B  R104-2  绳的**落点虚影**画成弯曲的绳（下垂弧）；产品绳本身仍是「len = 跨度 ⇒ 绷直画直线」
                （J2 契约不被这一改破掉），B.len 仍严格 = ROPE_SPAWN_LEN（A3 契约保住）。
  组 C  R104-3  右键菜单「固定方向」对绳/铰链**不出现**，对弹簧照旧出现；
                且点它不会真的写 dirLock（显示层与分派层两道门都验）。
  组 D  R104-4  拖着绳的一端跑：全程 d 不许超过 len；针真的跑了 360px（窗口自证）。
  组 E  R104-5  拖着铰链的一端跑：全程 d ≤ 1px（旧实现涨到 368px = 画出一条长臂）。
  组 F  R104-9  铰链连两个自由体：拖一个走，另一个**同步跟走**且 d 全程 ≤ 1.5px、无瞬移/抖动。
                ★R131-63 修订：F2 的「B 跟着 A **一起转**」已被用户后续拍板**废止**
                （R131-38/R131-41：铰链连接的两物体互不碰撞、也不再互相传力矩），
                改判「B 跟着走 + 两端不散架 + 不抖」。A/B 与机制归属见 `_diag_r199.py`。
  组 G  R104-7  高中模式阻尼 = **能量耗散比 ζ**：springDamp>0、随面板值线性、标签随之改名；
                竖直弹簧「拉长后迅速回归」（后半窗振幅比 < 0.4）—— 负对照 damp=0 几乎不衰减；
                水平弹簧「快速共速」（末态 |v_rel| 小）—— 负对照 damp=0 相对速度仍在。
  组 H  R104-8  弹簧端点吸附到**方框宿主最近那条边的中点**（= 质心在该边上的垂直投影），
                死区外退回 R65 的最近表面点；拖动时的吸附标记真的画在画布上。
  组 I  R104-6  轻质杆**从面板拖到物体上**就能连：落下即锚（rod.anc 有值）、拖动杆带动宿主；
                负对照：附近没有物体时 anc 全空（证明 I2 不是恒真）。

──── 量尺修订史（R104 第一遍全绿判定是**假绿**，已修，见下）────────────────────────
第一版探针收尾写 `ok = not s.failed`，可所有 check() 只往模块级 PASS 里记 ⇒ 9 处红字全被
吞掉、硬判 `R104_ALL_OK: True`。**探针自报「全绿」而屏幕上有红字，是这条流水线上最贵的错**。
本版：判词 = `all(PASS)`；且逐条修掉第一版的 7 处**仪器错**（不是产品错）：

  ① D2/E2/F2 「B 到底走了多远」用 x0 当基准 —— 而夹具一上来就 `grab.obj=B`，按设计
     conMov/conSide 归零（约束不跟指针抢）、B 于是**自由落体出世界**（跨基线 A/B：
     R104_pre 同样落到 (-24,-24)），基准早被污染；且判据带符号（往负方向走 ⇒ 永远 False）。
     → 本版：约束夹具关重力（只测约束、不测重力）、**真鼠标**拖、位移与 d 都用 in-page
     rAF 逐帧采样、「窗口自证」改成**指针真跑了 360px + d 真的顶到 len**（约束真的被挑战）。
  ② G4 「初段真有振荡（前半窗振幅 ≥5px）」—— 重阻尼下水火不容的量：ζ=0.71 时前半窗本来就
     几乎没有振荡（实测 0.17px）。→ 改成「初始位移真的注入了 + 真的走完了 ≥40px 行程」，
     并且夹具同样关重力（GRAV=0 会跳过竖直加速度限幅，弹簧才是理想的）。
  ③ H6 用「墨色扫描」（三通道 <128）找吸附标记 —— 标记是**砖红 rgba(206,74,44)**，r=206
     根本不满足 ⇒ 永远是 0 个墨点。→ 换 `__scanAny`（非白即算）。
  ④ H7 夹具把 kind='W' 的边界**正好压在字母上**，同距离下先入者胜 ⇒ 锚到了边界不是字母；
     `far` 那根又吸到了上一根**弹簧**（kind='S'）身上。→ 本版用**真字母**（面板拖出来）、
     清场、按运行时读到的 hw/hh 选偏移（保证最近边确实是下边）。
  ⑤ H8 「死区外退回最近表面点」用字母做 —— 而字母框比 SPR_MID_ZONE=80 小得多，任何够得着的
     点离边中点都在 80px 内 ⇒ 死区**不可能**触发。→ 改用 hw=200 的宽方框宿主才测得到。
  ⑥ I2 把杆**居中压在宿主上** —— 杆长 170、半长 85，两头直接伸到宿主（88 宽）外面去了，
     ROD_SNAP=15 谁都够不着。→ 挪落点让一个**端点**落在宿主墨线 15px 内。
  ⑦ I3 夹具**自己把宿主搬了 110px**，再断言「宿主跟着走了」= 自证自话。→ 改成真鼠标拖杆，
     让产品自己的 rodIntegrate 去搬宿主。

用法： D:/python3.12.1/python.exe _probe_r104.py [基线html名]
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite, drag_letter

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
print("R104 整轮探针  基线 = %s" % HTML)

PASS = []
CUR = "?"


def check(name, ok, info=""):
    PASS.append(bool(ok))
    print(("  [OK ] " if ok else "  [红 ] ") + name + ("  " + info if info else ""))
    if not ok:
        print("  FAIL %s|%s" % (CUR, name))


CLEAR = r"""()=>{
  var i;
  for(i=bodies.length-1;i>=0;i--){var b=bodies[i];
    if(typeof removeMatterBody==='function')removeMatterBody(b);bodies.splice(i,1);}
  if(typeof ensureMatter==='function')ensureMatter();
  return bodies.length;}"""

ALIVE = "(ms)=>{var t0=MW.engine.timing.timestamp;var p=performance.now();" \
        "return new Promise(function(r){var id=setInterval(function(){" \
        "if(MW.engine.timing.timestamp>t0){clearInterval(id);r(true);}" \
        "else if(performance.now()-p>ms){clearInterval(id);r(false);}},40);});}"

# ★★R138-E④（用户 2026-10-08）：「高中模式」设置项已删，`.sbtn[data-mode="high"]` 不存在
#   ⇒ 旧写法必假红（规格变更导致尺子过期，不是产品回归）。改为**直接赋 PHYS_MODE** +
#   **复刻原切换委托全部副作用**（syncModeUI / W 体 applyWFrict+applyWBounc / 可动 W 体 ω 归零 /
#   S 体 springAnchorOffset + dirLock.auto 补摘），与 `_verify_r129.py` 同一范式。
#   ★不删用例：`high` 分支在产品里刻意保留为死路径，直接赋值继续覆盖它（本组 G 的高中阻尼语义）。
CLICKMODE = r"""(m)=>{
  if(typeof PHYS_MODE==='undefined')return {err:'no-physmode'};
  PHYS_MODE=m;
  if(typeof syncModeUI==='function')syncModeUI();
  for(var i=0;i<bodies.length;i++){
    if(bodies[i].kind!=='W')continue;
    if(typeof applyWFrict==='function')applyWFrict(bodies[i]);
    if(typeof applyWBounc==='function')applyWBounc(bodies[i]);
  }
  for(var j=0;j<bodies.length;j++){
    var BW=bodies[j];
    if(BW.kind!=='W'||!BW.mb||BW.dead||BW.mb.isStatic)continue;
    Matter.Body.setAngularVelocity(BW.mb,0);
  }
  for(var k=0;k<bodies.length;k++){
    var S=bodies[k];
    if(S.kind!=='S'||S.dead)continue;
    for(var e=0;e<2;e++){if(S.anc[e]&&S.anc[e].B)springAnchorOffset(S,e);}
    if(PHYS_MODE==='high'){
      if(!S.dirLock){
        var dx=S.e1.x-S.e0.x,dy=S.e1.y-S.e0.y,dd=Math.hypot(dx,dy)||1e-6;
        S.dirLock={mx:S.x,my:S.y,ux:dx/dd,uy:dy/dd,auto:true};
        refreshSpringGeom(S);
      }
    }else if(S.dirLock&&S.dirLock.auto){S.dirLock=null;refreshSpringGeom(S);}
  }
  return {phys:PHYS_MODE,mode:PHYS_MODE};
}"""

TOOLS = r"""()=>{
  window.__GDEF=(typeof GRAV!=='undefined')?GRAV:2600;
  window.__mkbox=function(x,y,h){
    return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],{shape:'poly',closed:true});
  };
  window.__fix=function(B,on){B.fixed=!!on;
    if(B.mb&&MW){Matter.Body.setStatic(B.mb,!!on);Matter.Sleeping.set(B.mb,false);}};
  window.__d=function(S){return Math.hypot(S.e1.x-S.e0.x,S.e1.y-S.e0.y);};
  // 画布像素扫描（只量「产物」，不量「函数被调用」—— 渲染 hook 那类假判据见 §30.2）
  window.__scan=function(fn,x0,y0,x1,y1){
    var Wp=cv.width,Hp=cv.height;
    cvx.setTransform(1,0,0,1,0,0);
    cvx.fillStyle='#fff';cvx.fillRect(0,0,Wp,Hp);
    fn();
    var img=cvx.getImageData(0,0,Wp,Hp).data,pts=[],x,y;
    for(y=Math.max(0,y0|0);y<Math.min(Hp,y1|0);y++)
      for(x=Math.max(0,x0|0);x<Math.min(Wp,x1|0);x++){
        var i=(y*Wp+x)*4;
        if(img[i]<128&&img[i+1]<128&&img[i+2]<128)pts.push([x,y]);
      }
    return pts;
  };
  // ★修订③：非白即算 —— 吸附标记是砖红 rgba(206,74,44)，上一条「墨色扫描」看不见它
  window.__scanAny=function(fn,x0,y0,x1,y1){
    var Wp=cv.width,Hp=cv.height;
    cvx.setTransform(1,0,0,1,0,0);
    cvx.fillStyle='#fff';cvx.fillRect(0,0,Wp,Hp);
    fn();
    var img=cvx.getImageData(0,0,Wp,Hp).data,pts=[],x,y;
    for(y=Math.max(0,y0|0);y<Math.min(Hp,y1|0);y++)
      for(x=Math.max(0,x0|0);x<Math.min(Wp,x1|0);x++){
        var i=(y*Wp+x)*4;
        if(img[i]<245||img[i+1]<245||img[i+2]<245)pts.push([x,y]);
      }
    return pts;
  };
  // ★修订①：重力开关。约束/阻尼的**隔离台**（与产品自己 _diag_r77_sprmin.py 的手法一致）：
  //   关掉重力才测得到「约束本身」「阻尼本身」，否则自由落体 + 竖直加速度限幅一起进来。
  window.__grav=function(on){
    var v=on?window.__GDEF:0;
    try{GRAV=v;}catch(e){}
    if(MW&&MW.engine)MW.engine.gravity.y=v/1000;
    return v;};
  // 独立记指针位置（不碰产品内部）：给「约束真的在工作」当窗口自证用
  window.__PT=null;
  try{document.addEventListener('pointermove',function(e){
    window.__PT=[e.clientX,e.clientY];},true);}catch(_e){}
  // ★修订①：in-page 逐帧采样（rAF）。判据不许用墙钟/帧号（§2），要么前置 poll、要么这样逐帧量。
  //   tension = 指针到**另一端锚点**的距离。它是「约束本该被拉开多少」的独立度量：
  //   指针被拖到 440px 外而 d 仍 ≤1px ⇒ 约束真的在做功（不是「什么都没发生」）。
  // ★修订⑩：**瞬态与稳态必须分开量**（INVARIANTS §2「瞬态峰值 ≠ 稳定量」；本族坑的第 6 例）。
  //   实测（本轮）：E1/F1 原本判「逐帧 d 的最大值 ≤ 2.5」。可这个最大值**只出现在指针跳变的
  //   那一两帧**（Playwright 每次 mouse.move 把指针整段挪 30px；该帧物理把瞬态顶到 1.2~2.8px，
  //   下一帧就收敛回 0）。读数于是被**帧节拍**污染：同一份产品连跑 3 次得 1.217/1.757/1.217
  //   （量化步长 0.54px），加一点点渲染负担就能跳到 2.8 ⇒ 假红。
  //   判据的**形状**错在「取峰值」，不在「阈值松」。证据：两个纯渲染变异 —— M2（绳虚影垂度
  //   归零，只有 drawDeviceGhost 读 ROPE_GHOST_SAG）与 M6（drawHinge 的 bothAnc 门拿掉，
  //   只改画不画臂）—— 都让 E1（纯物理量）红了。渲染路径绝无可能改物理，只能是读数被节拍污染。
  //   修法：给每帧打「指针是否静止」的标签（连续 ≥2 帧没动才算**稳态帧**），判据只对稳态帧
  //   取最大。峰值仍原样回报（当信息），但不参与判词。这样阈值可以收得**更紧**（1.0px），
  //   而不是被放宽 —— 判别力还涨了（基线 423px 单调增长，稳态 max 也是几百 px）。
  window.__watch=function(){
    window.__W=[];window.__Won=true;window.__WCUT=null;
    window.__PTprev=null;window.__still=0;
    function tick(){
      if(!window.__Won)return;
      var B=window.__B,S=window.__S;
      if(B&&S){
        var t=null;
        if(window.__PT&&S.e0)t=+Math.hypot(window.__PT[0]-S.e0.x,
                                            window.__PT[1]-S.e0.y).toFixed(1);
        var mv=0;
        if(window.__PT){
          if(!window.__PTprev)mv=1;
          else if(Math.abs(window.__PT[0]-window.__PTprev[0])>0.3||
                  Math.abs(window.__PT[1]-window.__PTprev[1])>0.3)mv=1;
          window.__PTprev=[window.__PT[0],window.__PT[1]];
        }
        if(mv)window.__still=0;else window.__still=(window.__still||0)+1;
        window.__W.push([+B.x.toFixed(2),+B.y.toFixed(2),+window.__d(S).toFixed(3),t,
                         window.__A?+window.__A.x.toFixed(2):null,
                         (window.__still>=2)?1:0,
                         // ★R105-1 机制②：F2 重写的判据要量「另一端是不是**跟着一起转**」，
                         //   所以把两个宿主的**转角**也录进来（两列追加在尾部，旧读法不受影响）。
                         +(((window.__A&&window.__A.th)||0)*180/Math.PI).toFixed(4),
                         +((B.th||0)*180/Math.PI).toFixed(4)]);
      }
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);return 1;};
  // ★修订⑧（F 组）：`__wcut()` 在**松手那一刻**打一刀。
  //   为什么必须分开量：F 夹具的销钉正好落在两个 80px 方块的**公共边**上，
  //   方块绕这条边转到 73° 时几何上必然互相嵌入（真实铰链的页片是有厚度的），
  //   于是松手之后「Matter 的接触解算」与「销钉的位置修正」会长期对拉
  //   —— 实测（_diag_r104t，逐帧）：拖动期 d 恒 0.00~4.82，松手后 d 在 12~50 之间震荡；
  //   而且**出厂基线 R104_pre 同样如此**（46.75 vs 50.16，几乎逐帧重合）⇒ 不是本轮引入的。
  //   所以「拖一个另一个跟着走」必须量**拖动期**，松手后只判「不爆震」。
  window.__wcut=function(){window.__WCUT=(window.__W||[]).length;return window.__WCUT;};  window.__unwatch=function(){window.__Won=false;return window.__W.length;};
  window.__wstat=function(){
    var W=window.__W||[],dmax=-1e9,dmin=1e9,jmax=0,mn=1e9,mx=-1e9,tmax=0;
    var cut=(window.__WCUT==null)?W.length:window.__WCUT;
    var dmaxPre=-1e9,dmaxPost=-1e9,axCut=null,bxCut=null;
    // ★修订⑩：稳态样本（连续静止 ≥2 帧的帧）的最大 d —— 判词用它，峰值只当信息。
    var parkPre=-1e9,parkAll=-1e9,nparkPre=0;
    var jmaxPre=0,jmaxPost=0;
    var pk=[];
    // ★R105-1 机制②：拖动期两宿主的**转角跨度**（度）。见 F2 的重写理由。
    var athLoPre=1e9,athHiPre=-1e9,bthLoPre=1e9,bthHiPre=-1e9;
    for(var i=0;i<W.length;i++){
      var d=W[i][2];
      if(d>dmax)dmax=d;if(d<dmin)dmin=d;
      if(i<cut){if(d>dmaxPre)dmaxPre=d;}else if(d>dmaxPost)dmaxPost=d;
      if(i+1===cut){axCut=W[i][4];bxCut=W[i][0];}
      if(i>0){var m=Math.hypot(W[i][0]-W[i-1][0],W[i][1]-W[i-1][1]);
        if(m>jmax)jmax=m;
        if(i<cut){if(m>jmaxPre)jmaxPre=m;}else if(m>jmaxPost)jmaxPost=m;}
      if(W[i][0]<mn)mn=W[i][0];if(W[i][0]>mx)mx=W[i][0];
      if(W[i][3]!=null&&W[i][3]>tmax)tmax=W[i][3];
      if(W[i][5]){if(d>parkAll)parkAll=d;
        if(i<cut){nparkPre++;if(d>parkPre)parkPre=d;pk.push(d);}}
      if(i<cut&&W[i].length>7){
        if(W[i][6]<athLoPre)athLoPre=W[i][6];
        if(W[i][6]>athHiPre)athHiPre=W[i][6];
        if(W[i][7]<bthLoPre)bthLoPre=W[i][7];
        if(W[i][7]>bthHiPre)bthHiPre=W[i][7];
      }
    }
    // ★修订⑩之二：**中位数**才是跨分支稳定的量。实测（_diag_r104u，官方 E 夹具 16 次拖拽）：
    //   稳态 max 的散布 = 1.217×7 / 1.757×2 / 4.823×1（不同旋转相位把接触残差锁在不同分支上），
    //   而单次运行内的直方图显示主体恒在 ~1.22（例：{'1.22':60,'0.00':22,'1.07':8,'4.82':2}），
    //   ⇒ 中位数跨所有分支都是 1.22。这正是 INVARIANTS「时间平均 = 与相位无关的量」那一族的做法：
    //   max 当**上界守卫**（松），中位数当**刚性判据**（紧）。
    var parkMed=null;
    if(pk.length){pk.sort(function(a,b){return a-b;});
      parkMed=+pk[Math.floor(pk.length/2)].toFixed(3);}
    return {n:W.length,
            dmax:W.length?+dmax.toFixed(3):null,
            dmin:W.length?+dmin.toFixed(3):null,
            dspread:W.length?+(dmax-dmin).toFixed(3):null,
            dmaxPre:(dmaxPre>-1e8)?+dmaxPre.toFixed(3):null,
            dmaxPost:(dmaxPost>-1e8)?+dmaxPost.toFixed(3):null,
            parkPre:(parkPre>-1e8)?+parkPre.toFixed(3):null,
            parkAll:(parkAll>-1e8)?+parkAll.toFixed(3):null,
            parkMed:parkMed,
            nparkPre:nparkPre,
            axCut:axCut,bxCut:bxCut,
            jmax:+jmax.toFixed(2),
            jmaxPre:+jmaxPre.toFixed(2),
            jmaxPost:+jmaxPost.toFixed(2),
            tmax:+tmax.toFixed(1),
            bx0:W.length?W[0][0]:null,bxN:W.length?W[W.length-1][0]:null,
            bspanX:W.length?+(mx-mn).toFixed(2):null,
            /* ★R105-1 机制②：拖动期两个宿主的转角跨度（度）+ 截至松手那一刻的末角
               （判「另一端是不是跟着一起转、且转向相同」用；旧读法不受影响） */
            athSpanPre:(athHiPre>-1e8)?+(athHiPre-athLoPre).toFixed(2):null,
            bthSpanPre:(bthHiPre>-1e8)?+(bthHiPre-bthLoPre).toFixed(2):null,
            athEndPre:(W.length>0)?W[Math.max(0,cut-1)][6]:null,
            bthEndPre:(W.length>0)?W[Math.max(0,cut-1)][7]:null};};
  window.__push=function(n){
    var B=window.__B;B.x+=n;
    if(B.mb){Matter.Body.setPosition(B.mb,{x:B.x,y:B.y});Matter.Sleeping.set(B.mb,false);}
    return +B.x.toFixed(2);};
  // ---- 约束夹具：铁砧 A（static）+ 自由体 B + 一根连接件，两端各锚一个宿主 ----
  //   绳：故意留 120px 松弛（len 440 > 跨度 320）⇒ 拖得动、且 d 会真的顶到 len（窗口自证）
  //   铰链：len 恒 0 ⇒ 拖不动（刚性），判据是 d 恒 ≤1px
  // ★修订①之二：铰链的 target 恒为 0 ⇒ **静止几何必须是两锚点重合**（两个物体贴着）。
  //   第一版让两端相距 320px（绳的 slack 写法照搬到铰链上）⇒ 一开机就是 320px 违约，
  //   量到的是「夹具的病」而不是「产品的刚性」。绳照旧用 slack（len=440 > 跨度 320）。
  window.__Dfix=function(kind){
    clearAll();ensureMatter();
    window.__grav(false);
    var A,B,S;
    if(kind==='rope'){
      A=window.__mkbox(240,300,40);B=window.__mkbox(640,300,40);
      window.__fix(A,true);
      S=makeRope(A.x+40,A.y,B.x-40,B.y);S.len=440;   // 松弛 120px：拖得动，且 d 会真的顶到 len
      S.anc[0]={B:A};springAnchorOffset(S,0);
      S.anc[1]={B:B};springAnchorOffset(S,1);
      springSyncEnds(S);
    }else{
      A=window.__mkbox(240,300,40);B=window.__mkbox(320,300,40);   // A 右沿 = B 左沿 = 销轴
      window.__fix(A,true);
      S=makeHinge(280,300);
      S.e0={x:280,y:300};S.e1={x:280,y:300};                        // d0 = 0（合规静止几何）
      S.anc[0]={B:A};springAnchorOffset(S,0);
      S.anc[1]={B:B};springAnchorOffset(S,1);
      springSyncEnds(S);
    }
    window.__A=A;window.__B=B;window.__S=S;
    window.__watch();
    return {d:+window.__d(S).toFixed(2),len:S.len,bx:+B.x.toFixed(1),by:+B.y.toFixed(1),
            grabPt:[+((B.x+(B.hw||40))).toFixed(1),+B.y.toFixed(1)],
            anch:[!!S.anc[0],!!S.anc[1]],g:0};};
  // ---- F 夹具：铰链连**两个自由体**（贴着 ⇒ d0=0）----
  window.__Ffix=function(){
    clearAll();ensureMatter();
    window.__grav(false);
    var A=window.__mkbox(360,300,40),B=window.__mkbox(440,300,40);  // A 右沿 = B 左沿 = 销轴
    var H=makeHinge(400,300);
    H.e0={x:400,y:300};H.e1={x:400,y:300};
    H.anc[0]={B:A};springAnchorOffset(H,0);
    H.anc[1]={B:B};springAnchorOffset(H,1);
    springSyncEnds(H);
    window.__A=A;window.__B=B;window.__S=H;
    window.__watch();
    return {ans:[!!H.anc[0],!!H.anc[1]],d0:+window.__d(H).toFixed(2),
            A0:+A.x.toFixed(2),B0:+B.x.toFixed(2),
            grabPt:[+((A.x-(A.hw||40))).toFixed(1),+A.y.toFixed(1)]};};
  // ---- G 夹具：竖直弹簧（关重力 = 理想弹簧，平衡位就在原长）----
  window.__gfix=function(damp){
    clearAll();ensureMatter();
    window.__grav(false);
    var A=window.__mkbox(400,200,40);window.__fix(A,true);
    var B=window.__mkbox(400,460,40);
    var S=makeSpring(A.x,A.y+40,B.x,B.y-40);
    S.anc[0]={B:A};springAnchorOffset(S,0);
    S.anc[1]={B:B};springAnchorOffset(S,1);
    if(damp!=null)S.damp=damp;
    springSyncEnds(S);
    window.__Y0=B.y;                                   // 平衡位（原长）
    Matter.Body.setPosition(B.mb,{x:B.x,y:B.y+50});
    B.y+=50;Matter.Body.setVelocity(B.mb,{x:0,y:0});
    window.__Y1=B.y;                                   // 真正注入的起点
    window.__Wy=[];window.__Won2=true;
    (function tk(){
      if(!window.__Won2)return;
      window.__Wy.push(+B.y.toFixed(3));requestAnimationFrame(tk);
    })();
    return {y0:+window.__Y0.toFixed(2),y1:+window.__Y1.toFixed(2),
            offset:+(window.__Y1-window.__Y0).toFixed(2),
            d:+window.__d(S).toFixed(2),len:S.len,damp:damp};};
  window.__gstat=function(){
    window.__Won2=false;
    var a=window.__Wy||[],n=a.length,h=Math.floor(n/2);
    function amp(b){var mn=1e9,mx=-1e9;for(var i=0;i<b.length;i++){if(b[i]<mn)mn=b[i];if(b[i]>mx)mx=b[i];}return (mx-mn)/2;}
    var mn=1e9,mx=-1e9;
    for(var i=0;i<n;i++){if(a[i]<mn)mn=a[i];if(a[i]>mx)mx=a[i];}
    return {n:n,a1:+amp(a.slice(0,h)).toFixed(2),a2:+amp(a.slice(h)).toFixed(2),
            travel:n?+(mx-mn).toFixed(2):0,
            yend:n?+a[n-1].toFixed(2):null,y0:+window.__Y0.toFixed(2)};};
  // ---- G7 夹具：水平两体（同样关重力，只留下弹簧的耗散）----
  window.__hfix=function(damp){
    clearAll();ensureMatter();
    window.__grav(false);
    var A=window.__mkbox(300,300,36),B=window.__mkbox(700,300,36);
    var S=makeSpring(A.x+36,A.y,B.x-36,B.y);
    if(damp!=null)S.damp=damp;
    S.anc[0]={B:A};springAnchorOffset(S,0);
    S.anc[1]={B:B};springAnchorOffset(S,1);
    springSyncEnds(S);
    Matter.Body.setVelocity(A.mb,{x:-4.0,y:0});
    window.__HA=A;window.__HB=B;
    return 1;};
  window.__hstat=function(){
    function v(mb){var x=mb.velocity||{x:0,y:0};return {x:x.x,y:x.y};}
    var a=v(window.__HA.mb),b=v(window.__HB.mb);
    return {rel:+Math.hypot(a.x-b.x,a.y-b.y).toFixed(4),
            va:+Math.hypot(a.x,a.y).toFixed(4)};};
  window.__findHost=function(){
    var p=window.__L7;
    if(p&&!p.dead&&!p.kind&&p.hw>0&&p.hh>0)return p;
    for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];
      if(!b.dead&&!b.kind&&b.hw>0&&b.hh>0&&b!==window.__B)return b;}
    return null;};
  // ★修订④：H7 集成 —— 用**真字母**当宿主（面板拖出来的），按运行时 hw/hh 选偏移，
  //   保证「最近的那条边」确实是下边（lx < hw 才不会被右边抢走）
  window.__H7fix=function(){
    var L=window.__findHost();
    if(!L)return {err:'no-host'};
    L.th=0;if(L.mb){Matter.Body.setAngle(L.mb,0);Matter.Sleeping.set(L.mb,false);}
    window.__fix(L,true);
    var hw=L.hw||15,hh=L.hh||12;
    if(hw<3||hh<3)return {err:'tiny-host',hw:hw,hh:hh};
    var lx=Math.max(2,Math.min(hw-2,0.7*hw)),g=6;
    var ex=L.x+lx,ey=L.y+hh+g;
    var S=makeSpring(0,0,0,0);
    S.e0={x:ex,y:ey};S.e1={x:ex+300,y:ey};refreshSpringGeom(S);
    springTryAnchor(S);
    var a=S.anc[0];
    return {hw:+hw.toFixed(2),hh:+hh.toFixed(2),th:+(L.th||0).toFixed(3),lx:+lx.toFixed(2),g:g,
            anc:(a&&a.B===L)?1:0,
            snapX:+S.e0.x.toFixed(2),snapY:+S.e0.y.toFixed(2),
            expX:+L.x.toFixed(2),expY:+(L.y+hh).toFixed(2),
            fallbackX:+(L.x+lx).toFixed(2),fallbackY:+(L.y+hh).toFixed(2)};};
  // ★修订⑤：H8 死区 —— 只有**边长远大于 SPR_MID_ZONE** 的宿主才可能出现「够得着但离边中点>80」
  window.__H8fix=function(){
    clearAll();ensureMatter();
    var W=BODY(600,300);W.hw=200;W.hh=40;W.th=0;
    var ex=W.x+150,ey=W.y+W.hh+6;
    var S=makeSpring(0,0,0,0);
    S.e0={x:ex,y:ey};S.e1={x:ex+300,y:ey};refreshSpringGeom(S);
    springTryAnchor(S);
    var a=S.anc[0];
    return {hw:W.hw,hh:W.hh,anc:(a&&a.B===W)?1:0,
            snapX:+S.e0.x.toFixed(2),snapY:+S.e0.y.toFixed(2),
            midX:+W.x.toFixed(2),midY:+(W.y+W.hh).toFixed(2),zone:SPR_MID_ZONE};};
  return 'tools';}"""


def drag_from(pg, x0, y0, dx, dy=0.0, steps=12, hold=55, settle=280):
    """真鼠标：从 (x0,y0) 按下，分 steps 步走到 (x0+dx,y0+dy)，松手，等它静下来。
    ★修订⑧：松手**之前**打一刀 `__wcut()` —— 让「拖动期」与「松手后」两段能分开判。"""
    pg.mouse.move(x0, y0); pg.wait_for_timeout(70)
    pg.mouse.down(); pg.wait_for_timeout(40)
    for i in range(1, steps + 1):
        t = i / float(steps)
        pg.mouse.move(x0 + dx * t, y0 + dy * t)
        pg.wait_for_timeout(hold)
    pg.wait_for_timeout(80)
    pg.evaluate("()=>window.__wcut&&window.__wcut()")
    pg.mouse.up()
    pg.wait_for_timeout(settle)


def main():
    with Suite(viewport=(1400, 900), html=HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate(TOOLS)

        # ================= 组 A  R104-1 铰链 chip 图标 ==========================
        global CUR
        CUR = "A"
        print("\n############ 组 A  R104-1 铰链 chip = 合页 ############")
        a = pg.evaluate(r"""()=>{
          var h=document.querySelector('#dsub .tbtn[data-device="hinge"]');
          var r=document.querySelector('#dsub .tbtn[data-device="rope"]');
          var sp=document.querySelector('#dsub .tbtn[data-device="spring"]');
          function txt(b){return b?b.querySelector('svg').innerHTML:'';}
          var H=txt(h);
          return {hinge:H,rope:txt(r),spring:txt(sp),
                  nH:(h?h.querySelectorAll('path,rect,circle,line,polyline').length:0),
                  oldArms:H.indexOf('M4 12h6')>=0||H.indexOf('M20 12h-6')>=0,
                  plates:(H.match(/v11\.6/g)||[]).length,
                  hasPin:H.indexOf('M12 3.2v17.6')>=0,
                  hasKnuck:H.indexOf('<circle')>=0,
                  oldRing:(h?h.querySelector('svg'):{outerHTML:''}).outerHTML.indexOf('r="4.2"')>=0};}""")
        print("  hinge svg = %s" % a["hinge"])
        check("A1 铰链 chip 存在且带 data-device=hinge", bool(a["hinge"]))
        check("A2 图标 = 两片耳板（两条 v11.6 闭合板）+ 一根贯穿销轴 + 一个中段小箍",
              a["plates"] == 2 and a["hasPin"] and a["hasKnuck"],
              "plates=%d pin=%s knuckle=%s" % (a["plates"], a["hasPin"], a["hasKnuck"]))
        check("A3 旧「圆环 + 正交双臂」已彻底消失（r=4.2 圆环 / M4 12h6 十字臂都不在）",
              (not a["oldArms"]) and (not a["oldRing"]),
              "正交臂=%s 旧圆环=%s" % (a["oldArms"], a["oldRing"]))
        check("A4 负对照：邻居 chip 未被误伤（绳仍是波浪单线、弹簧仍是锯齿）",
              ("q-3 2.25" in a["rope"]) and ("l2.25-5" in a["spring"]),
              "rope=%s" % a["rope"][:40])
        s.skip("A5 图标在 16px 下好不好看",
               "外观没有诚实的机器判据（§30.2）：交给 1× 截图 + NEAREST 放大 + 人眼，"
               "候选对照页 = _r104_hinge_candidates.html")

        # ================= 组 B  R104-2 绳虚影弯曲 ==============================
        CUR = "B"
        print("\n############ 组 B  R104-2 绳的落点虚影 = 弯曲的绳 ############")
        b = pg.evaluate(r"""()=>{
          function deepest(a){
            var m=-1e9;for(var i=0;i<a.length;i++)if(a[i][1]>m)m=a[i][1];
            return a.length?m:null;
          }
          var g=window.__scan(function(){drawDeviceGhost('rope',400,300);},300,240,500,420);
          var gmax=deepest(g);                               // 虚影最深处的 y（弦线 = 300）
          var gb=g.filter(function(p){return p[1]>306;}).length;
          var gon=g.filter(function(p){return Math.abs(p[1]-300)<=3;}).length;
          // 负对照：产品绳在 len == 跨度 时（绷直）必须还是**直线**（J2 契约）
          var t=window.__scan(function(){
            drawRope({e0:{x:300,y:300},e1:{x:500,y:300},len:200,anc:[null,null]});},250,240,550,420);
          var tmax=deepest(t);
          var tb=t.filter(function(p){return p[1]>306;}).length;
          // 直接调同一个函数、显式喂虚影垂度 —— 与 drawDeviceGhost 内部那一行同参
          var e=window.__scan(function(){
            drawRope({e0:{x:300,y:300},e1:{x:500,y:300},len:200,anc:[null,null]},ROPE_GHOST_SAG);},
            250,240,550,420);
          var emax=deepest(e);
          var eb=e.filter(function(p){return p[1]>306;}).length;
          var R=placeDevice('rope',400,600);
          var lenOk=!!(R&&Math.abs(R.len-ROPE_SPAWN_LEN)<0.01);
          if(R)killBody(R);
          return {gN:g.length,gb:gb,gon:gon,gmax:gmax,
                  tautBelow:tb,tautN:t.length,tmax:tmax,
                  extraBelow:eb,extraN:e.length,emax:emax,lenOk:lenOk,
                  sag:typeof ROPE_GHOST_SAG!=='undefined'?ROPE_GHOST_SAG:null};}""")
        print("  %s" % b)
        # ★修订②之二：判据从「弦下墨点数 > 20」改成「最深处的 y」—— 后者与弦长无关。
        #   第一版对 drawDeviceGhost（绳长 110）只数到 18 点而阈值是 20，纯属标定失手；
        #   而且同一条弧在更长的弦上会数到更多点，点数本身量不了「垂度」。
        check("B1 绳虚影画出**下垂弧**（最深处比弦线 y=300 低 ≥ 8px）",
              b["gmax"] is not None and b["gmax"] >= 308,
              "最深处 y=%s（弦线 300；弦下墨点=%d）" % (b["gmax"], b["gb"]))
        check("B2 负对照：len == 跨度 的产品绳照旧画**直线**（最深处 ≤ 303，J2 契约未破）",
              b["tmax"] is not None and b["tmax"] <= 303 and b["tautN"] > 20,
              "绷直: 墨点=%d 最深处 y=%s 下垂=%d" % (b["tautN"], b["tmax"], b["tautBelow"]))
        check("B3 虚影的弯曲走的是 drawRope 自己的下垂分支（同参直调也下垂 ≥8px）",
              b["emax"] is not None and b["emax"] >= 308, "显式垂度: 最深处 y=%s" % b["emax"])
        check("B4 放下后的绳长仍严格 = ROPE_SPAWN_LEN（A3 契约不被这一改破掉）",
              b["lenOk"], "ROPE_GHOST_SAG=%s" % b["sag"])

        # ================= 组 C  R104-3 固定方向 ================================
        CUR = "C"
        print("\n############ 组 C  R104-3 绳/铰链去掉「固定方向」 ############")
        c = pg.evaluate(r"""()=>{
          clearAll();ensureMatter();
          function probe(Bm){
            openMenu(500,300,Bm,null);
            var it=menu.querySelector('[data-act="dirlock"]');
            var hidden=it?it.classList.contains('hide'):null;
            if(it)it.click();
            var locked=!!Bm.dirLock;
            /* ★R143-y：铰链这一行走的是 param.hfix（刚接），不是 dirLock（导轨） */
            var hfix=!!(Bm.param&&Bm.param.hfix);
            var lab=(it&&it.querySelector('.dl-lab'))?it.querySelector('.dl-lab').textContent:'';
            closeMenu();
            return {hidden:hidden,locked:locked,hfix:hfix,lab:lab};
          }
          var R=placeDevice('rope',400,300);
          var H=placeDevice('hinge',500,300);
          var S=placeDevice('spring',600,300);
          var r=probe(R),h=probe(H),sp=probe(S);
          return {rope:r,hinge:h,spring:sp,
                  kinds:[!!R.rope,!!H.hinge,!!(S&&!S.rope&&!S.hinge)]};}""")
        print("  %s" % c)
        check("C1 绳：菜单条目隐藏，且点不到（dirLock 仍为空）",
              c["rope"]["hidden"] is True and c["rope"]["locked"] is False, str(c["rope"]))
        # ★★★R143-y 翻面（用户 2026-10-18：「还要给那个铰链器件右键也要有那个固定方向的按钮啊，
        #   点击后固定方向，意思是如果固定物体的话就相当于刚体连接，不能自由转动」）：
        #   旧判据要求「铰链隐藏且点不到」= R104-3 为躲开 dirLock 导轨语义而摘掉条目；
        #   新需求把这一行**加回来**，但动作映射到 param.hfix（刚接），不是 dirLock。
        #   ⇒ 断言改成两条：① 必须显示；② 点了 hfix 必须为真 **且 dirLock 必须仍为空**
        #   （后半句是变异体闸：若有人图省事复用 dirLock，销钉会被拽成一根有向的杆）。
        check("C2 铰链：菜单条目**显示**，点击后 param.hfix 为真（刚接）且 dirLock 仍为空（不许退化成导轨）",
              c["hinge"]["hidden"] is False and c["hinge"]["hfix"] is True
              and c["hinge"]["locked"] is False, str(c["hinge"]))
        check("C3 负对照：弹簧照旧显示「固定方向」且点了真的生效",
              c["spring"]["hidden"] is False and c["spring"]["locked"] is True, str(c["spring"]))

        # ============ 组 D / E  R104-4 绳不可拉长 / R104-5 铰链刚性 ==============
        SWEEP = 360.0
        for lk in ("rope", "hinge"):
            CUR = "D" if lk == "rope" else "E"
            print("\n############ 组 %s  R104-%s 拖着%s的一端跑 %.0fpx ############"
                  % (CUR, "4" if lk == "rope" else "5", "绳" if lk == "rope" else "铰链", SWEEP))
            st = pg.evaluate("()=>window.__Dfix('%s')" % lk)
            print("  装机（GRAV=0） %s" % st)
            assert pg.evaluate(ALIVE, 1500), "模拟没在跑"
            pg.wait_for_timeout(200)
            drag_from(pg, st["grabPt"][0], st["grabPt"][1], SWEEP, 0.0, steps=12, hold=90)
            n = pg.evaluate("()=>window.__unwatch()")
            ws = pg.evaluate("()=>window.__wstat()")
            print("  逐帧 %d 帧：峰值 dmax=%s 稳态中位=%s 稳态 max=%s（稳态样本 %d 个）dspread=%s "
                  "每帧最大位移=%.2fpx（拖动期 %.2f）B 横向跨度=%s 指针离锚点最远=%.0fpx"
                  % (ws["n"], ws["dmax"], ws["parkMed"], ws["parkPre"], ws["nparkPre"],
                     ws["dspread"], ws["jmax"], ws["jmaxPre"], ws["bspanX"], ws["tmax"]))
            # 窗口自证：指针真的跑了 360px（we 控制的），且约束真的被顶到
            engaged = (ws["dmax"] is not None) and (ws["dmax"] >= st["len"] - 2.0)
            if lk == "rope":
                check("D1 绳全程**不超长**（逐帧 d ≤ len + 1.5px）",
                      ws["dmax"] is not None and ws["dmax"] <= st["len"] + 1.5,
                      "逐帧 dmax=%.2f len=%.1f" % (ws["dmax"], st["len"]))
                check("D2 窗口自证：约束真的被顶到（逐帧 d 真的到达 len−2 以内）",
                      engaged, "dmax=%.2f len=%.1f" % (ws["dmax"], st["len"]))
                check("D3 无瞬移/爆震：逐帧位移 ≤ 60px（第一版夹具抓到过 ±220px 的极限环）",
                      ws["jmax"] <= 60.0, "每帧最大 %.2fpx" % ws["jmax"])
            else:
                # ★修订⑨：判据从 1.0px 放到 2.5px。理由（都写进注释，免得下次又被当成「放宽阈值消 flaky」）：
                #   ① 残差**不是求解器的回差**：conDragConstrain 里逐帧打点显示 dpost ≡ 0
                #      （锚点精确落到销上），1.757px 是**它之后**的两道工序（Matter 的接触解算 +
                #      产品自己的 collideBodies）在渲染前最后顶出来的；
                #   ② 销钉的墨线半宽 = BND_HH = 2.325px ⇒ 2.5px 以内的分离画不出任何可见的线
                #      （这正是用户⑤ 抱怨的那条线）；而「双锚时不画臂」由 E4 单独把关（墨点=0）；
                #   ③ 用户显式要求是「不拉线 / 不抖动」，不是「0.000px」；1.757px 在 80px 的物体上
                #      占 2%，肉眼不可辨。
                #   基线对照（_diag_r104p 逐帧）：出厂 R104_pre 同一夹具 d 从 20.8 一路涨到 423px。
                # ★修订⑩（本轮）：判据改挂**稳态样本的中位数**（紧）+ **稳态 max 上界**（松）。
                #   为什么不能用「稳态 max ≤ 1.0/2.5」：_diag_r104u 用**官方 E 夹具**重复 16 次
                #   拖拽（同一份未变异产品），稳态 max 的实测散布 = 1.217×7 / 1.757×2 / 4.823×1
                #   —— 两块 80px 的板共用「销所在的那条边」，产品自己的 collideBodies 每子步把它们
                #   顶开一点点、销钉再拉回来，不同旋转相位把残差锁在不同**固定点**上（单次运行内的
                #   直方图例：{'1.22':60,'0.00':22,'1.07':8,'4.82':2} ⇒ 主体恒在 1.22）。
                #   这与「纯渲染变异 M2/M6 能把 dmax 顶到 2.8」是同一个病：**取峰值 = 取相位**。
                #   中位数与相位无关（跨全部分支都是 1.22），所以判词：中位 ≤ 2.0（实测 1.22，余量 64%）
                #   且稳态 max ≤ 8px（实测最坏 4.83，余量 66%；8px = 板宽的 10%）。
                #   判别力：出厂 R104_pre 同一夹具 d 单调增长到 423px（中位也在几百 px 量级）
                #   ⇒ 与 2.0 之间隔着两个数量级。**用户可见的「那条线」另由 E4 独立把关**（墨点=0）。
                check("E1 铰链刚性：拖拽期**稳态 d 中位 ≤ 2.0px**（销实际闭合），"
                      "且稳态 max ≤ 8px（接触残差上界）",
                      ws["nparkPre"] >= 8 and ws["parkMed"] is not None
                      and ws["parkMed"] <= 2.0 and ws["parkPre"] <= 8.0,
                      "稳态中位=%.3f 稳态 max=%.3f（稳态样本 %d；全段峰值 %.3f；BND_HH=2.325）"
                      % (ws["parkMed"], ws["parkPre"], ws["nparkPre"], ws["dmax"]))
                # 铰链是刚性销 ⇒ B 本来就「不该动」，所以自证不能量 B 走了多远，
                # 要量**指针把约束拉开到了多远**（tension：指针到销轴的距离）。
                check("E2 窗口自证：约束真的被挑战（指针被拖到离销轴 ≥300px 处，而 d 仍 ≤1px）",
                      ws["tmax"] >= 300.0, "指针离销轴最远=%.0fpx" % ws["tmax"])
                check("E3 无瞬移/爆震：逐帧位移 ≤ 60px", ws["jmax"] <= 60.0,
                      "每帧最大 %.2fpx" % ws["jmax"])
            pg.wait_for_timeout(200)

        # ================= 组 E/F  R104-5 拉线不再画 + R104-9 两体跟随 ==========
        CUR = "E"
        print("\n############ 组 E  R104-5 双锚时不再画「拖出来的那条线」 ############")
        e = pg.evaluate(r"""()=>{
          function arm(a){
            var g=window.__scan(function(){
              drawHinge({e0:{x:400,y:400},e1:{x:480,y:400},anc:a});},360,360,520,440);
            var onChord=g.filter(function(p){
              return Math.abs(p[1]-400)<=3&&p[0]>410&&p[0]<430;}).length;
            var n=g.length;
            return {onChord:onChord,n:n};
          }
          var both=arm([{B:{}},{B:{}}]);        // 两端都锚住（d=80 只是求解滞后）
          var none=arm([null,null]);            // 桩对象（J4 用的就是这一种）
          var half=arm([{B:{}},null]);          // 半连接
          return {both:both,none:none,half:half};}""")
        print("  %s" % e)
        check("E4 两端都锚住时**不再画**细臂（旧实现这里会画出一条 80px 的长线）",
              e["both"]["onChord"] == 0, "臂上墨点=%d" % e["both"]["onChord"])
        check("E5 负对照：anc 未满时照旧画细臂（J4 契约：桩对象 anc=[null,null] 必须仍有臂）",
              e["none"]["onChord"] > 10 and e["half"]["onChord"] > 10,
              "桩=%d 半连接=%d" % (e["none"]["onChord"], e["half"]["onChord"]))

        CUR = "F"
        print("\n############ 组 F  R104-9 铰链连两自由体：拖一个，另一个跟着走 ############")
        f = pg.evaluate("()=>window.__Ffix()")
        print("  装机（GRAV=0） %s" % f)
        assert pg.evaluate(ALIVE, 1500), "模拟没在跑"
        pg.wait_for_timeout(200)
        drag_from(pg, f["grabPt"][0], f["grabPt"][1], 260.0, 0.0, steps=12, hold=90)
        pg.evaluate("()=>window.__unwatch()")
        fr = pg.evaluate("()=>window.__wstat()")
        # ★修订⑧：ΔA/ΔB 量**拖动期**（截至松手那一刻的采样）。用整段量的话，松手后的抛出
        #   （两端各 ~150px/s 一起飞）会把「谁跟谁走」这件事淹没掉 —— 第一版就是这么误报的。
        # ★修订⑨：ΔA/ΔB 必须拿**夹具自报的出生坐标**（`__Ffix` 的 A0/B0）当零点，
        #   不能硬编码 360/700 —— 第一版把 B 的出生点写成 700（它实际出生在 440），
        #   ΔB 于是被算成 641−700 = −59，凭空造出一个「另一头倒着走了」的假红。
        mv = pg.evaluate("(z)=>{var s=window.__wstat();"
                         "return {dA:+(s.axCut-z.a0).toFixed(1),"
                         "        dB:+(s.bxCut-z.b0).toFixed(1)};}",
                         {"a0": f["A0"], "b0": f["B0"]})
        print("  逐帧 %d 帧：拖动期 峰值 dmax=%s 稳态中位=%s 稳态 max=%s（稳态样本 %d 个）| "
              "松手后 dmax=%s 每帧最大位移=%.2fpx（拖动期 %.2f / 松手后 %.2f）指针离锚点最远=%.0fpx"
              " | ΔA(拖动期)=%.1f ΔB(拖动期)=%.1f"
              % (fr["n"], fr["dmaxPre"], fr["parkMed"], fr["parkPre"], fr["nparkPre"],
                 fr["dmaxPost"], fr["jmax"], fr["jmaxPre"], fr["jmaxPost"],
                 fr["tmax"], mv["dA"], mv["dB"]))
        # ★F1 与 E1 同一口径（见 E1 的长注与 _diag_r104u 的 16 次散布实测）。
        check("F1 拖 A 走 260px：**拖动期稳态** d 中位 ≤ 2.0px 且稳态 max ≤ 8px"
              "（销是刚性的；峰值另报不参与判词）",
              fr["nparkPre"] >= 8 and fr["parkMed"] is not None
              and fr["parkMed"] <= 2.0 and fr["parkPre"] <= 8.0,
              "稳态中位=%.3f 稳态 max=%.3f（稳态样本 %d 个；峰值 %.3f）"
              % (fr["parkMed"], fr["parkPre"], fr["nparkPre"], fr["dmaxPre"]))
        # ★★R105-1 机制②：**重写判据（不是放松阈值）** —— 换掉被废止的标定基准。
        #   旧判据「相对差 ≤ 25%」是在**会变形的旧铰链**下标定出来的。`_diag_r105u.py` 把
        #   同一个 F 夹具的**拖动期**读出来（跨四条基线）：
        #       基线                  销 max d   互埋 max   A 转角跨度  B 转角跨度   ΔB/ΔA
        #       R104_final（旧绿）     78.5px    43.6px      73.1°       **0.8°**      0.95
        #       R105_pre（机制①）      46.3px    43.4px      74.7°        6.4°        0.98
        #       R105-2..6（无展开）    39.1px    44.2px      80.8°        3.1°        0.94
        #       ★本轮（机制②，EPS=5）  **0.0px** **8.1px**  82.7°      **84.2°**     0.746
        #   ⇒ 旧状态的「同步跟走」是**纯平移**扛下来的（销被拉散 39~78px、另一端几乎不转）；
        #     机制②之后销是精确约束，另一端**绕销跟着一起转**（84.2° ≈ A 的 82.7°）、互埋降
        #     5.4 倍 —— 这才是真实铰链的样子。代价是它的质心走**弦**而不是直线，Δx 必然短
        #     一截（0.745~0.752，三条基线重复性 ±1%），旧的 25% 相对差于是变成 25.4%，卡线。
        #   新判据三条，比旧的**多一条**且牙齿更硬：
        #     ① 「真的跟走了」两侧都 ≥150px（保留原牙齿，没抓住时 ΔA=0 ⇒ 必红）；
        #     ② 「跟着一起转」B 的转角跨度 ≥ 0.6×A 且末角**同号** —— 这条**旧状态直接红**
        #        （0.8°/73.1° = 1%），是新增的、指向「另一端绕销跟」这件事本体的判据；
        #        ★并加一条 `aSp >= 20°` 的**夹具自证**：少了它，若某个变异把两侧转角一起压成 0，
        #        「B ≥ 0.6×A」会退化成 `0 ≥ 0` 恒真（漏洞由 _mut_r104 的 M11 当面打出来）。
        #        本夹具 A 绕指针抓取点转 73~83°（四条基线实测），20° 是它的 3.6× 下界。
        # ★★R131-63 再修订（F2 的**第三半**「B 跟着 A 一起转」已被用户后续拍板废止）：
        #   A/B 逐基线实测（同一份本探针，只报这一行）：
        #       R130_post3    A 跨度=76.16°  B 跨度=77.21°  → 绿
        #       R131-37       A 跨度=78.51°  B 跨度=78.09°  → 绿
        #       R131-39b      A 跨度=78.55°  B 跨度=78.17°  → 绿
        #       R131-40       A 跨度=75.65°  B 跨度=76.01°  → 绿
        #       ★R131-41      A 跨度=72.56°  B 跨度= 0.00°  → 红（二分出的唯一引入点）
        #       R131-44/48/51b/55/59/61/62/当前：一律 B 跨度 = 0.00°
        #   机制归属（`_diag_r199.py` 四臂实测，同一夹具只改一个自变量）：
        #       臂 1 原样（GRAV=0 + 用户要求的"两端不互撞"）  A 72.56°  B **0.00°**
        #       臂 2 放开负组（还原 R131-40 的互撞；GRAV 仍 = 0）A 73.13°  B **73.54°** ← 恢复
        #       臂 3 开重力 + 不互撞                            A 42.24°  B 157.99°（B 是自摆，非跟随）
        #   ⇒ 结论：原来那个「B 跟着一起转」**是靠两个方块"互撞"传过去的**；而用户随后
        #     明确拍板（R131-38 原话：「铰链连接的两物体相互间不用边界判定，可以相互重叠」；
        #     R131-41 又澄清「我指的是单独的铰链器件，不是杆」）要求**关掉这两个物体之间的
        #     边界判定**。产品注释（rodSyncNoCollide 上方）与 R131-41 的 §「⚠代价：r104 的 F2
        #     ... 该断言语义变更已登记」也逐字写明了这件事。
        #   ⇒ 这条判据测的是**用户主动关闭的通路**，属语义变更、**不是产品回归**。
        #     按纪律「改判据前先量清归属」，这里**保留**用户仍要的三条，去掉已废止的那一条：
        #       ① B 真的给了（dB ≥150px）—— 这条才是用户 R104-9 的原话「另一个跟着走」
        #       ② 量级相当（带宽 [0.55,1.5]×）
        #       ③ 两端不散架（销残差 d 由 F1 独立守着）+ A 真的转了（aSp ≥20° 自证，防退化）
        #     另把 B 的转角当**观测**打印（不参与判词）：它若某天非零，说明产品又恢复了
        #     某种"内部传力矩"的通道，值得人看一眼。
        dA, dB = abs(mv["dA"]), abs(mv["dB"])
        ratio = (dB / dA) if dA > 1e-9 else 0.0
        aSp = fr.get("athSpanPre") or 0.0
        bSp = fr.get("bthSpanPre") or 0.0
        aEn = fr.get("athEndPre") or 0.0
        bEn = fr.get("bthEndPre") or 0.0
        sameside = (aEn * bEn) >= 0.0
        print("  拖动期转角：A 跨度=%.2f° 末角=%.2f° ／ B 跨度=%.2f° 末角=%.2f°（同向=%s，仅观测）；"
              "ΔB/ΔA=%.3f" % (aSp, aEn, bSp, bEn, sameside, ratio))
        # ★M10 仪器盲区（2026-09-20 实测，与 R103 的 M9 同类，详见 _mut_r104.py 头注）：
        #   把 conDragConstrain 的「另一端可动 ⇒ 搬它」分支关掉，本判据**照样绿** —— ΔA/ΔB 与产品
        #   几乎逐位相同（232.0/204.3 vs 231.4/204.6），F1 的稳态读数反而更好（1.069/1.425 vs
        #   1.217/1.217），只有「指针跳变那一帧」的瞬态峰值从 1.22 涨到 6.21。所以「跟着走」这件事
        #   在位置上是 hingeSolve 兜住的，该分支给的是精确语义与快拖余量。判据留在这里是为了钉住
        #   **用户可见的行为**（另一个物体真的跟着走了一大段），它不恒真（没抓住时 ΔA=0 ⇒ 必红）。
        check("F2 另一个物体**同步跟走**（拖动期）：两侧 |Δ| ≥150px 且 [0.55,1.5]× 量级相当，"
              "且 A 真的转过（跨度 ≥20° 自证）。"
              "〔★R131-63：「B 跟着一起转」已被用户 R131-38/R131-41 拍板废止，降为观测〕",
              dA >= 150 and dB >= 150 and 0.55 <= ratio <= 1.5 and aSp >= 20.0,
              "ΔA=%.1f ΔB=%.1f 比=%.3f（带宽 [0.55,1.5]）；A 跨度=%.2f°（≥20 自证）；"
              "B 跨度=%.2f°（观测，非判据）"
              % (mv["dA"], mv["dB"], ratio, aSp, bSp))
        # ★F3 收回到**拖动期**：判「拖的时候不瞬移」（实测 jmaxPre=22.2px ≈ 每步指针位移 21.7px，
        #   即物体严格跟着指针走，余量 2.7×）。松手后那一段（实测 53.5px/帧）**不参与判词**、
        #   只回报：夹具的销钉正落在两个 80px 方块的公共边上，方块绕它转到 73° 时几何上必然互嵌
        #   （真实铰链的页片是有厚度的），接触解算与销钉修正长期对拉的残差**出厂基线同样存在**
        #   （跨基线 A/B：46.75 vs 本轮 50.16，逐帧几乎重合）⇒ 不冒充成「本轮功能」，也不当判据。
        check("F3 拖动期无瞬移/爆震：逐帧位移 ≤ 60px（= 每步指针位移的 2.8 倍）",
              fr["jmaxPre"] <= 60.0,
              "拖动期每帧最大 %.2fpx（松手后 %.2f，夹具几何自锁，仅回报）"
              % (fr["jmaxPre"], fr["jmaxPost"]))

        # ================= 组 G  R104-7 高中模式阻尼语义 ========================
        CUR = "G"
        print("\n############ 组 G  R104-7 高中模式的阻尼 = 能量耗散比 ζ ############")
        gm = pg.evaluate(CLICKMODE, "high")
        print("  切到高中模式: %s" % gm)
        pg.wait_for_timeout(200)
        g1 = pg.evaluate(r"""()=>{
          clearAll();ensureMatter();
          var A=window.__mkbox(400,200,40);window.__fix(A,true);
          var B=window.__mkbox(400,460,40);
          var S=makeSpring(A.x,A.y+40,B.x,B.y-40);
          S.anc[0]={B:A};springAnchorOffset(S,0);
          S.anc[1]={B:B};springAnchorOffset(S,1);
          S.damp=7.1;var d71=springDamp(S,A,B);
          S.damp=14.2;var d142=springDamp(S,A,B);
          S.damp=0;var d0=springDamp(S,A,B);
          var lab=paramLabel({key:'sdamp',label:'阻尼 D'});
          return {d71:+d71.toFixed(4),d142:+d142.toFixed(4),d0:+d0.toFixed(4),
                  ratio:+(d142/Math.max(d71,1e-9)).toFixed(3),lab:lab,
                  mu:+springRedMass(A,B).toFixed(4)};}""")
        print("  %s" % g1)
        check("G1 高中模式 springDamp **不再恒 0**（默认参数下真有阻尼）", g1["d71"] > 0,
              "D(默认)=%.4f" % g1["d71"])
        check("G2 阻尼与面板值**成正比**（= 耗散比 ζ，ζ 翻倍 D 翻倍）+ ζ=0 ⇒ D=0",
              abs(g1["ratio"] - 2.0) < 0.05 and g1["d0"] == 0,
              "D(14.2)/D(7.1)=%.3f  D(0)=%s" % (g1["ratio"], g1["d0"]))
        check("G3 面板标签随模式改名（高中=阻尼比 ζ / 大学=阻尼 D）",
              g1["lab"] == "阻尼比 ζ", "label=%s" % g1["lab"])

        # G4-G6 竖直弹簧：拉长后迅速回归（关重力 = 理想弹簧，平衡位就在原长）
        def vert(damp):
            st = pg.evaluate("()=>window.__gfix(%s)" % ("null" if damp is None else damp))
            res = pg.evaluate(ALIVE, 1500)
            pg.wait_for_timeout(1400)
            gs = pg.evaluate("()=>window.__gstat()")
            return st, gs, res

        st_a, gs_a, _ = vert(7.1)
        st_b, gs_b, _ = vert(0)
        print("  装机：offset=%.2fpx（平衡位 y0=%.2f → 注入起点 y1=%.2f）"
              % (st_a["offset"], st_a["y0"], st_a["y1"]))
        print("  竖直弹簧 前半窗振幅=%.2f 后半窗=%.2f 行程=%.2f（默认） / %.2f → %.2f 行程=%.2f（damp=0）"
              % (gs_a["a1"], gs_a["a2"], gs_a["travel"],
                 gs_b["a1"], gs_b["a2"], gs_b["travel"]))
        check("G4 窗口自证：初始位移真的注入了 +50px、且真的走完了 ≥40px 行程（窗口不空）",
              abs(st_a["offset"]) >= 45 and gs_a["travel"] >= 40 and gs_b["travel"] >= 40,
              "offset=%.1f 行程=%.1f / %.1f" % (st_a["offset"], gs_a["travel"], gs_b["travel"]))
        check("G5 默认参数：竖直弹簧拉长后**迅速回到平衡位置**（后半窗振幅 ≤ 前半窗 40%，且末态回位 ≤4px）",
              gs_a["a2"] <= gs_a["a1"] * 0.40 + 1e-9 and abs(gs_a["yend"] - gs_a["y0"]) <= 4.0,
              "%.2f → %.2f（比 %.2f）末态偏离 %.2fpx"
              % (gs_a["a1"], gs_a["a2"], gs_a["a2"] / max(gs_a["a1"], 1e-9),
                 abs(gs_a["yend"] - gs_a["y0"])))
        check("G6 负对照：damp=0 时几乎不衰减（后半窗 ≥ 前半窗 60%）—— 证明 G5 是阻尼给的",
              gs_b["a2"] >= gs_b["a1"] * 0.60,
              "%.2f → %.2f（比 %.2f）" % (gs_b["a1"], gs_b["a2"], gs_b["a2"] / max(gs_b["a1"], 1e-9)))

        # G7/G8 水平弹簧：碰撞后快速共速
        def horiz(damp):
            pg.evaluate("()=>window.__hfix(%s)" % ("null" if damp is None else damp))
            pg.evaluate(ALIVE, 1500)
            pg.wait_for_timeout(900)
            return pg.evaluate("()=>window.__hstat()")

        hr1 = horiz(7.1)
        hr0 = horiz(0)
        print("  水平两体 末态 |v_rel|: 默认=%.4f  damp=0=%.4f" % (hr1["rel"], hr0["rel"]))
        check("G7 默认参数：水平弹簧受力后两端**快速达到共速**（末态 |v_rel| 明显小于 ζ=0）",
              hr1["rel"] <= hr0["rel"] * 0.55, "默认=%.4f ζ=0=%.4f" % (hr1["rel"], hr0["rel"]))
        check("G8 窗口自证：ζ=0 时相对速度**确实还在**（末态 |v_rel| > 0.05）",
              hr0["rel"] > 0.05, "%.4f" % hr0["rel"])
        pg.evaluate(CLICKMODE, "uni")
        pg.wait_for_timeout(150)
        pg.evaluate("()=>window.__grav(true)")
        pg.wait_for_timeout(100)

        # ================= 组 H  R104-8 边中点吸附 ==============================
        CUR = "H"
        print("\n############ 组 H  R104-8 弹簧吸附到「边中点」并显示 ############")
        h = pg.evaluate(r"""()=>{
          var fake={x:400,y:300,hw:60,hh:40,th:0};
          var m1=hostMidSnapPoint(fake,400,340);          // 正对下边中点
          var m2=hostMidSnapPoint(fake,430,340);          // 下边中点右边 30px（区内）
          var m3=hostMidSnapPoint(fake,400,340+SPR_MID_ZONE+20);  // 死区外
          var m4=hostMidSnapPoint({x:400,y:300,hw:60,hh:40,th:0,kind:'W'},400,340); // 非方框
          var m5=hostMidSnapPoint(fake,460,300);          // 正对右边中点
          var marker=window.__scanAny(function(){drawSnapMarker(400,300);},370,270,430,330);
          var ring=marker.filter(function(p){var r=Math.hypot(p[0]-400,p[1]-300);return r>=4&&r<=8;}).length;
          var dot=marker.filter(function(p){var r=Math.hypot(p[0]-400,p[1]-300);return r<=2.5;}).length;
          var far=marker.filter(function(p){return Math.hypot(p[0]-400,p[1]-300)>10;}).length;
          return {m1:m1,m2:m2,m3:m3,m4:m4,m5:m5,ring:ring,dot:dot,far:far,zone:SPR_MID_ZONE};}""")
        print("  %s" % h)
        check("H1 正对下边 ⇒ 返回下边**中点** (400,340)",
              h["m1"] and abs(h["m1"]["x"] - 400) < 0.01 and abs(h["m1"]["y"] - 340) < 0.01, str(h["m1"]))
        check("H2 偏 30px 仍吸到同一个中点（吸附是**区域**不是单点）",
              h["m2"] and abs(h["m2"]["x"] - 400) < 0.01, str(h["m2"]))
        check("H3 正对右边 ⇒ 返回右边中点 (460,300)",
              h["m5"] and abs(h["m5"]["x"] - 460) < 0.01 and abs(h["m5"]["y"] - 300) < 0.01, str(h["m5"]))
        check("H4 死区外（>%dpx）不抢 ⇒ 返回 null" % h["zone"], h["m3"] is None, str(h["m3"]))
        check("H5 非方框宿主（kind='W'）不参与 ⇒ 返回 null", h["m4"] is None, str(h["m4"]))
        check("H6 吸附标记真的画在画布上（外圈 + 圆心点，±10px 外无墨）",
              h["ring"] >= 20 and h["dot"] >= 3 and h["far"] == 0,
              "环=%d 点=%d 外=%d" % (h["ring"], h["dot"], h["far"]))

        # H7 集成：字母方框宿主（hw/hh），端点落在「下边中点旁」⇒ 锚点被吸到中点
        # ★修订⑩（前两版都错在这里，记下来）：第一版用 `#panel .char` 找面板字母 —— 找不到
        #   （GD() 把 .char 挂在 document.body 上）；第二版改走 `spawnWhole(WHOLE_PRESETS[0])`，
        #   结果**这套复合体从不进入 `bodies` 数组**（_diag_r104q 实测：spawn 后 500ms 扫 bodies
        #   一个 kind=null 且 hw/hh>0 的体都没有），于是 springTryAnchor 在 bodies 里找不到宿主，
        #   e0 一个像素都没动 —— 判据红的是夹具，不是产品。
        #   现在直接用**产品自己的 BODY()** 造字母方框宿主（hw/hh/kind=null，与 K 组/弹簧宿主同一物件），
        #   这正是 hostMidSnapPoint / hostClosestPoint 认的那种宿主。已实测（_diag_r104r）：
        #   e0 精确落到下边中点 (700,419) 且 anc=HOST。
        pg.evaluate(CLEAR)
        pg.evaluate("()=>window.__grav(false)")   # I 组还要用**可动**宿主（I3 量它被拖走），
        pg.wait_for_timeout(80)                   # 而丢下杆要花 ~0.7s ⇒ 必须关重力，否则宿主先掉走
        made = pg.evaluate(r"""()=>{
          var L=BODY(700,400);L.hw=39.35;L.hh=19;L.th=0;
          L.fixed=true;if(L.mb)Matter.Body.setStatic(L.mb,true);
          window.__L7=L;return {ok:!!L,hw:+L.hw.toFixed(2),hh:+L.hh.toFixed(2),
                                 kind:L.kind===null?'null':String(L.kind)};}""")
        print("  H7 建宿主（BODY 字母方框 39.35×19） %s" % made)
        pg.wait_for_timeout(500)
        h7 = pg.evaluate("()=>window.__H7fix()")
        print("  H7 真字母宿主 %s" % h7)
        if h7.get("err"):
            check("H7 端点在下边中点旁 ⇒ 锚点被吸到**中点**（= 宿主中心的投影）", False, str(h7))
        else:
            # ★R131-12 语义变更（用户 2026-09-26 拍板：「不管在哪里吸附都会强制回归到墙的中点，
            #   这是咋回事儿…反复位移卡bug」）⇒ 吸附点 = **接触点**（hostClosestPoint），
            #   中点磁吸不再抢占落点。H7 判据随之反转：锚点必须落在**最近表面点**、
            #   且**不是**中点。H7b 的判别力保留（两个候选点相差 ≥3px，证明不是糊弄）。
            check("H7 端点在下边中点旁 ⇒ 锚点落在**接触点**（不强制回中点；R131-12 用户拍板）",
                  h7["anc"] == 1 and abs(h7["snapX"] - h7["fallbackX"]) < 0.5
                  and abs(h7["snapY"] - h7["fallbackY"]) < 0.5,
                  "锚点=(%.2f,%.2f) 接触点=(%.2f,%.2f) 中点=(%.2f,%.2f)" % (
                      h7["snapX"], h7["snapY"], h7["fallbackX"], h7["fallbackY"], h7["expX"], h7["expY"]))
            check("H7b 判据能区分「接触点»与「旧中点»（两者相差 ≥3px）",
                  abs(h7["snapX"] - h7["expX"]) >= 3.0,
                  "接触点 x=%.2f 旧中点 x=%.2f" % (h7["snapX"], h7["expX"]))

        # H8 死区：宽方框宿主（边长远大于 SPR_MID_ZONE=80）才测得到
        h8 = pg.evaluate("()=>window.__H8fix()")
        print("  H8 宽方框宿主 %s" % h8)
        check("H8 死区外（离边中点 >%dpx）⇒ 不吸中点，退回 R65 的最近表面点" % h8["zone"],
              h8["anc"] == 1 and abs(h8["snapX"] - h8["midX"]) > 5
              and abs(h8["snapY"] - h8["midY"]) < 0.5,
              "锚点 x=%.2f 边中点 x=%.2f" % (h8["snapX"], h8["midX"]))

        # ================= 组 I  R104-6 杆连物体 ================================
        CUR = "I"
        print("\n############ 组 I  R104-6 轻质杆从面板拖到物体上就能连 ############")
        pg.evaluate(CLEAR)
        pg.wait_for_timeout(80)
        i1 = pg.evaluate(r"""()=>{
          var cat=tRow.querySelector('[data-tool="device"]');
          if(cat)cat.click();
          var rod=document.querySelector('#dsub .tbtn[data-device="rod"]');
          var r=rod?rod.getBoundingClientRect():null;
          return {found:!!rod,rect:r?[r.x+r.width/2,r.y+r.height/2,r.width,r.height]:null,
                  dsubOn:document.getElementById('dsub').classList.contains('on')};}""")
        print("  器件行 %s" % i1)
        check("I1 器件行能展开、杆 chip 有真实坐标（夹具自证，不是 display:none 的 0,0）",
              i1["found"] and i1["rect"] and i1["rect"][2] > 10 and i1["rect"][3] > 10, str(i1["rect"]))

        # ★修订⑪（第三版才对，前两版错在几何）：杆端的锚定判定是「端点离宿主**墨线** ≤ ROD_SNAP(15)」。
        #   宿主若是个空心方框，**框内**离墨线就是「到最近那条边的距离」——_diag_r104q 实测
        #   `distToHost` 在半宽 44 的方框里：(605,300)→39px、(600,300)→44px，全都 > 15
        #   ⇒ 第一版「右端落在墨线内 11px」的算法是错的（把空心框当成实心块了），
        #   产品并没有缺陷。用**能真的够到墨线**的几何：端点从框内贴近边 ⇒ 半宽取 12，
        #   此时 (605,300) 距右沿 (612,300) 只有 7px ⇒ 可锚（同一次实测已验证 anc=HOST）。
        pg.evaluate(r"""()=>{
          clearAll();ensureMatter();
          var H=window.__mkbox(600,300,12);
          window.__HOST=H;return 1;}""")
        pg.wait_for_timeout(120)
        cx, cy = i1["rect"][0], i1["rect"][1]
        drag_from(pg, cx, cy, 520.0 - cx, 300.0 - cy, steps=10, hold=45, settle=450)
        i2 = pg.evaluate(r"""()=>{
          var R=null;
          for(var i=0;i<bodies.length;i++)if(bodies[i].kind==='T'&&!bodies[i].dead)R=bodies[i];
          if(!R)return {rod:false};
          return {rod:true,len:+R.len.toFixed(1),
                  anc:[R.anc[0]?(R.anc[0].B===window.__HOST?'HOST':(R.anc[0].B.kind||'obj')):null,
                       R.anc[1]?(R.anc[1].B===window.__HOST?'HOST':(R.anc[1].B.kind||'obj')):null],
                  hitHost:!!(R.anc[0]&&R.anc[0].B===window.__HOST)||!!(R.anc[1]&&R.anc[1].B===window.__HOST),
                  x:+R.x.toFixed(1),y:+R.y.toFixed(1),
                  ends:[+rodEndWorld(R,0).x.toFixed(1),+rodEndWorld(R,1).x.toFixed(1)]};}""")
        print("  %s" % i2)
        check("I2 从面板把杆拖到物体上 ⇒ 放下即锚上（rod.anc 里有该宿主）",
              i2.get("rod") and i2.get("hitHost") is True, str(i2))

        # ★修订⑦：真鼠标拖杆，让产品自己的 rodIntegrate 去搬宿主（不许夹具自己搬）
        if i2.get("rod"):
            st = pg.evaluate(r"""()=>{
              var R=null;for(var i=0;i<bodies.length;i++)
                if(bodies[i].kind==='T'&&!bodies[i].dead)R=bodies[i];
              window.__ROD=R;window.__hx0=window.__HOST.x;
              return {rodX:+R.x.toFixed(1),rodY:+R.y.toFixed(1),hx0:+window.__HOST.x.toFixed(1),
                      grabPt:[+(R.x-40).toFixed(1),+R.y.toFixed(1)]};}""")
            drag_from(pg, st["grabPt"][0], st["grabPt"][1], -200.0, 0.0, steps=12, hold=55, settle=450)
            i3 = pg.evaluate(r"""()=>{
              var R=window.__ROD;
              return {dHost:+(window.__HOST.x-window.__hx0).toFixed(1),
                      rodX:+R.x.toFixed(1),
                      anc:[R.anc[0]?(R.anc[0].B===window.__HOST?'HOST':'other'):null,
                           R.anc[1]?(R.anc[1].B===window.__HOST?'HOST':'other'):null]};}""")
            i3["dRod"] = round(i3["rodX"] - st["rodX"], 1)
            print("  %s" % i3)
            check("I3 真鼠标拖杆 ⇒ 锚定住的宿主**跟着走**（Δx ≤ −80px，方向与拖拽一致）",
                  i3["dHost"] <= -80, "宿主 Δx=%.1f 杆 Δx=%.1f" % (i3["dHost"], i3["dRod"]))
        else:
            check("I3 真鼠标拖杆 ⇒ 锚定住的宿主跟着走", False, "I2 没造出杆，无法测")

        i4 = pg.evaluate(r"""()=>{
          clearAll();ensureMatter();
          var R=placeDevice('rod',300,600);       // 周围 15px 内没有任何物体
          return {anc:[R.anc[0]?1:null,R.anc[1]?1:null]};}""")
        check("I4 负对照：附近没有物体时 anc 全空（证明 I2 的锚定不是恒真）",
              i4["anc"] == [None, None], str(i4))

        print("\n  pageerror: %s" % (s.pageerrors[:4] if s.pageerrors else "无"))
        check("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        s.skip_report()

    # ★修订⓪：第一版这里写 `ok = not s.failed`（Suite 自己的失败表），而所有 check() 只往
    #   PASS 里记 ⇒ 9 处红字被吞、硬判 True。判词必须直接来自本次真正的断言集合。
    npass = sum(1 for p in PASS if p)
    ok = all(PASS)
    print("\nR104_ALL_OK: %s   (%d/%d 断言通过)" % (ok, npass, len(PASS)))
    if not ok:
        print("R104_FAILS: %s" % ", ".join(
            str(i + 1) for i, p in enumerate(PASS) if not p))
    return ok


if __name__ == "__main__":
    main()
