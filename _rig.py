# -*- coding: utf-8 -*-
"""_rig.py —— **确定性步进夹具**（R131-63d 新增，本轮唯一的新仪器）。

## 为什么必须造它（先量后改的证据）
本会话前 12 个 diag（r200~r211）全部用 `pg.wait_for_timeout(ms)` 驱动，读数**不可重复**：
`_diag_r211.py` 同基线各跑 3 次，`step90` 在 0.0621~1.0040 之间乱跳、区间完全重叠
⇒ 无法判定「抖没抖」。根因在帧循环：

    function frame(now){
      requestAnimationFrame(frame);
      var dtReal=Math.min(0.033,Math.max(0.008,(now-lastT)/1000));   // ← 墙钟
      ...
      if(TIME_SCALE>0){ stepPhysics(dt); stepMatter(dt); ... }

`now` 来自 rAF ⇒ **每帧 dt 都是随机的**（无头浏览器尤其不规律），而 `stepMatter` 里
`MW.acc+=dt; while(MW.acc>=1/60&&n<4)` ⇒ 每帧跑 0~4 个子步不定（R131 的 Matter 子步架构）。
两条叠加 ⇒ 同一夹具两次运行的轨迹**本来就不该相同**，此前所有「抖/不抖」读数都只是噪声。

## 做法（不动产品一个字）
`add_init_script` 在页面任何脚本之前把 `requestAnimationFrame` 换成**手泵**：
回调进队列、不自动排期；`window.__tick(n,dtMs)` 用**固定 16.6667ms** 的假时间戳逐个唤醒。
`init()` 末尾那句 `requestAnimationFrame(frame)` 因此只是把 frame 放进队列，
之后每一次 `__tick` 都精确地推进 **1 帧、dt 恒 = 1/60** ⇒ 完全可复现。

    dt=0.0166667 → MW.acc 累积到 1/60 时跑一个子步 ⇒ 每帧恰好 1 个子步、恒定。

## 纪律
- **仪器自证**：`Rig.steps()` 返回真实执行帧数；夹具必须断言 `steps>0` 且物理确实在动
  （`posDelta>0`），否则读到的是「世界没跑」而不是「世界不抖」（vacuous 读数）。
- 抓取**不靠合成鼠标事件**：直接写 `pointer` + `grab` + `window.__ptrDown`。
  stepMatter 的 W 分支是**每帧权威摆放**（`G.x=clamp(p66.x-ox66,...)`），
  所以这是与产品同一条通道，不是绕过。
- 只**读**产品字段，不写任何产品字段（除夹具本身的构造与指针仿真）。

用法：
    from _rig import Rig
    with Rig() as r:
        r.build(FIXTURE_JS)          # 建场 + 断言夹具成立
        r.tick(60)                   # 静置 60 帧
        r.press("__B1")              # 抓住 B1（写 pointer/grab/__ptrDown）
        r.drag_to(x, y, 60)          # 60 帧内线性移动指针
        r.tick(120)                  # 按住不动 120 帧
        print(r.sample())            # 末态读数
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import file_url  # noqa: E402

# 桌面化（同 _harness 的 ★★R131-63 幽灵触摸说明：无头报 maxTouchPoints=10 ⇒ 面板折叠）。
# + rAF 手泵。必须在产品脚本之前生效 ⇒ 用 add_init_script。
BOOT = r"""
Object.defineProperty(navigator,'maxTouchPoints',{get:function(){return 0},configurable:true});
Object.defineProperty(navigator,'msMaxTouchPoints',{get:function(){return 0},configurable:true});
(function(){
  var RIG={q:[],now:0,steps:0,err:null,errs:[]};
  window.__rig=RIG;
  var _real=window.requestAnimationFrame.bind(window);
  window.__realRAF=_real;
  /* 手泵：rAF 只入队、不排期 */
  window.requestAnimationFrame=function(cb){RIG.q.push(cb);return RIG.q.length;};
  window.cancelAnimationFrame=function(){};
  window.__tick=function(n,dtMs){
    dtMs=(dtMs==null)?(1000/60):dtMs;
    for(var k=0;k<n;k++){
      RIG.now+=dtMs;
      var q=RIG.q;RIG.q=[];
      for(var i=0;i<q.length;i++){
        try{q[i](RIG.now);RIG.steps++;}
        catch(e){
          var s=String((e&&e.stack)||e);
          RIG.err=s;if(RIG.errs.length<8)RIG.errs.push(s);
        }
      }
      if(window.__recOn&&window.__sampler){
        try{window.__rec.push(window.__sampler());}
        catch(e2){
          /* ★★坑（_diag_r238 实测）：原写法 `window.__err.push&&window.__err.push(1)`
           *   在 `window.__err` 从未被定义时会**自己抛** "Cannot read properties of
           *   undefined (reading 'push')"，把「采样器抛异常」这个真信号**替换成**一个
           *   与夹具无关的报错（实测：C0 臂采样器读 null.anc 抛错，报出来的是 push 错，
           *   白查半小时）。改成显式存在性判断，并顺手记进 RIG.errs。 */
          RIG.err=String((e2&&e2.stack)||e2);
          if(RIG.errs.length<8)RIG.errs.push(RIG.err);
          if(window.__err&&window.__err.push)window.__err.push(1);
        }
      }
    }
    return {now:RIG.now,steps:RIG.steps};
  };
  /* 记录器：每 tick 采一帧（页面侧，零往返、零抖动） */
  window.__rec=[];
  window.__recOn=false;
  window.__sampler=null;
})();
"""


class Rig:
    """确定性步进会话：开页 → 建场 → 手泵推进 → 读数。"""

    def __init__(self, html="index.html", viewport=(1400, 900), headless=True):
        self.url = file_url(html)
        self.viewport = viewport
        self.headless = headless
        self.page = None
        self.pageerrors = []
        self._pw = None
        self._br = None

    # ---------------------------------------------------------------- 生命周期
    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        self._br = self._pw.chromium.launch(headless=self.headless)
        self.page = self._br.new_page(
            viewport={"width": self.viewport[0], "height": self.viewport[1]})
        self.page.add_init_script(BOOT)
        self.page.on("pageerror", lambda e: self.pageerrors.append(str(e)))
        self.page.goto(self.url)
        self.page.wait_for_timeout(400)      # 只等 DOM/脚本装载，不等物理
        return self

    def __exit__(self, *a):
        try:
            self._br.close()
        finally:
            self._pw.stop()
        return False

    # ---------------------------------------------------------------- 建场
    def reload(self):
        """重新导航（**每条臂必须独立 reload**）。实测（_tmp_r212dbg）：
        同一页内重建两次，Matter 自增 id 前进（5→9）⇒ 第二遍与第一遍不同；
        每次 reload 后 id 恒为 5 ⇒ 逐帧逐位相同。**夹具重建 ≠ 重开会话**。"""
        self.page.goto(self.url)
        self.page.wait_for_timeout(400)
        return self

    def clock_mode(self):
        """还原真实 rAF 并**接管已入队的回调**（墙钟对照臂用）。

        坑（本会话实测）：BOOT 在手泵模式下先装好了 `requestAnimationFrame`，
        于是产品 `init()` 末尾那句 `requestAnimationFrame(frame)` 只是把 frame **入队**，
        真实 rAF 链从未启动 ⇒ 墙钟臂采样恒 0 帧（第一版 r212 的 B 项就是这样「无法判定」的）。
        正解：把队列里的回调**转投**给真实 rAF，链条自己就跑起来了；
        另起一个真实 rAF 采样环（产品 `frame` 自己不会调采样器 —— `__tick` 才会）。"""
        return self.page.evaluate(
            """()=>{
                 window.requestAnimationFrame=window.__realRAF;
                 var q=window.__rig.q;window.__rig.q=[];
                 for(var i=0;i<q.length;i++)window.__realRAF(q[i]);
                 (function s(){
                    if(window.__recOn&&window.__sampler){
                      try{window.__rec.push(window.__sampler());}catch(e){}
                    }
                    window.__realRAF(s);
                 })();
                 return q.length;}""")

    def pump_mode(self):
        return self.page.evaluate(
            "()=>{window.__rig.q=[];return 1;}")

    def build(self, fixture_js, arg=None):
        """执行夹具 JS（一个返回对象的函数字符串）。返回夹具自报的状态。"""
        r = self.page.evaluate(fixture_js, arg)
        return r

    def probe(self, js, arg=None):
        return self.page.evaluate(js, arg)

    # ---------------------------------------------------------------- 推进
    def tick(self, n, dt_ms=None):
        return self.page.evaluate(
            "([n,d])=>window.__tick(n,d)", [n, dt_ms])

    def steps(self):
        return self.page.evaluate("()=>window.__rig.steps")

    def errors(self):
        return self.page.evaluate("()=>({err:window.__rig.err,errs:window.__rig.errs})")

    # ---------------------------------------------------------------- 抓取仿真
    def press(self, name, px=None, py=None):
        """抓住 window.<name> 指向的体：写 pointer + grab + __ptrDown。
        px/py 省略时取该体当前中心（W 体沿墨线抓，中心也在墨线上时有效——
        **本 rig 直接写字段，不走命中扫描**，所以中心即可）。"""
        return self.page.evaluate(
            """([nm,px,py])=>{
                 var B=window[nm];
                 if(!B)return {ok:false,why:'no body'};
                 if(px==null)px=B.x; if(py==null)py=B.y;
                 pointer.x=px;pointer.y=py;
                 window.__ptrDown=true;
                 grab.kind='body';grab.obj=B;
                 grab.gx=px-B.x;grab.gy=py-B.y;
                 grab.glx=grab.gx;grab.gly=grab.gy;
                 grab.lx=px;grab.ly=py;grab.t=0;grab.svx=0;grab.svy=0;
                 grab.start=px;grab.axis=null;grab.arc=null;
                 return {ok:true,gx:grab.gx,gy:grab.gy};}""",
            [name, px, py])

    def move(self, x, y):
        """把指针瞬移到 (x,y)（保持抓取）。"""
        return self.page.evaluate(
            "([x,y])=>{pointer.x=x;pointer.y=y;return 1;}", [x, y])

    def drag_to(self, x, y, frames):
        """在 frames 帧内把指针从当前位置**线性**移到 (x,y)，每帧推进一次物理。"""
        return self.page.evaluate(
            """([x,y,n])=>{
                 var x0=pointer.x,y0=pointer.y,out=[];
                 for(var i=1;i<=n;i++){
                   pointer.x=x0+(x-x0)*i/n;pointer.y=y0+(y-y0)*i/n;
                   window.__tick(1);
                 }
                 return {x:pointer.x,y:pointer.y};}""",
            [x, y, frames])

    def hold(self, x, y, frames):
        """指针停在 (x,y) 不动，推进 frames 帧（抓取保持）。"""
        return self.page.evaluate(
            """([x,y,n])=>{pointer.x=x;pointer.y=y;window.__tick(n);return 1;}""",
            [x, y, frames])

    def release(self):
        return self.page.evaluate(
            "()=>{window.__ptrDown=false;grab.kind=null;grab.obj=null;return 1;}")

    # ---------------------------------------------------------------- 记录器
    def rec_start(self, sampler_js):
        """装采样器并开始记录。sampler_js = ()=>[..] 返回数字数组（每次 tick 调一次）。"""
        return self.page.evaluate(
            """(src)=>{window.__rec=[];window.__sampler=eval('('+src+')');window.__recOn=true;return 1;}""",
            sampler_js)

    def rec_stop(self):
        return self.page.evaluate(
            "()=>{var n=window.__rec.length;window.__recOn=false;window.__sampler=null;return n;}")

    def rec_data(self):
        return self.page.evaluate("()=>window.__rec")
