# -*- coding: utf-8 -*-
"""A/B 差分：方块之间的摩擦到底有没有「下带上」。

用户原话：「那些方块，怎么上面的方块会受到下面的静摩擦力，但是下面运动时，
却带动不了上面的?」

产品的真因有两条（见 index.html 的 buildTower / patchFrict 注释）：
  ① W 体出厂动摩擦 `WFRICT_DEF=0.08` —— 一滑就脱开（静摩擦却是 0.6，所以「站得住但带不动」）；
  ② `applyWFrict` 会把 `mb.friction` 按 0.08 重写 ⇒ 必须每帧补写（patchFrict）。

夹具设计（**只量水平方向**，把重力/倾倒的干扰剔除干净）：
  搭 1 列 2 层的塔 ⇒ 让**下面那块**每 16ms 强制设成水平 150px/s 匀速滑动 0.3s
  ⇒ 量**上面那块**的水平速度峰值与位移峰值。
  · 有摩擦 ⇒ 上面那块被接触面拖走，速度/位移明显；
  · 摩擦 ≈ 0 ⇒ 水平方向没有任何力，上面那块只在原地掉。
  ★水平方向唯一的力源就是接触面摩擦 ⇒ 这个量干净、可解释，不是「看起来动没动」。
  ★★滑动距离必须**小于一个方块宽**（150px/s × 0.3s = 45px < SQ=64）：第一版用
    400px/s×0.3s=120px，下层在 0.1s 内就从上层底下滑走了，接触一断摩擦再大也没用
    ⇒ 量到 3.2px 的「无差别」是夹具自废，不是产品没修好。

A/B 两组都跑，差分必须显著（Δx(0.6) ≥ 3 倍 Δx(0.08) 且 Δx(0.6) > 20px），
否则说明摩擦压根没进物理（例如被 applyWFrict 抹回 0.08）。
"""
import json
import sys
from playwright.sync_api import sync_playwright

URL = "file:///" + __file__.replace("\\", "/").rsplit("/", 1)[0] + "/index.html"
BOX = {"x": 1176, "y": 57}          # 面板里的 'm'（探针同一套坐标口径）

SETUP = """(mu)=>{
  const g=window.__game;
  g.TUNE.bFrict=mu;                  // patchFrict 每帧按它补写 ⇒ 切 A/B 就是切这个数
  var made=g.rebuild({rows:2,cols:1});
  var fr=bodies.filter(b=>b._fragile&&!b.dead).sort((a,b)=>b.y-a.y);  // y 大 = 下面
  window.__fr={low:fr[fr.length-1]||null, up:fr[0]||null};
  return {made:made, n:fr.length,
          y:fr.map(b=>Math.round(b.y)),
          f:fr.map(b=>(b.mb&&b.mb.friction!=null)?+b.mb.friction.toFixed(3):null)};
}"""

PUSH = """(ms)=>{
  const s=window.__fr;
  if(!s||!s.low||!s.low.mb)return false;
  const B=s.low, U=s.up;
  window.__up0 = U? {x:U.x,y:U.y} : {x:0,y:0};
  window.__lo0 = B.x;                                  // ★下层**自己**的起始 x
  window.__peak=0; window.__peakDX=0;
  window.__timer=setInterval(()=>{
    if(B.dead||!B.mb)return;
    Matter.Body.setVelocity(B.mb,{x:150/60,y:0});       // 150px/s：0.3s 只走 45px < 一个方块宽
    if(Matter.Sleeping)Matter.Sleeping.set(B.mb,false);
    if(U&&!U.dead){
      var v=Math.abs(U._pvvx||0);
      if(v>window.__peak)window.__peak=v;
      var dx=Math.abs(U.x-window.__up0.x);
      if(dx>window.__peakDX)window.__peakDX=dx;
    }
  },16);
  setTimeout(()=>{clearInterval(window.__timer);},ms);
  return true;
}"""

READ = """()=>{
  const s=window.__fr, u=s&&s.up, l=s&&s.low;
  /* ★量 Matter 里**真正生效的那一份**：`pair.friction`。它是建 pair 时从两个 body
   *   拷过去的副本（主程序注释：「pair.friction 只在 collisionStart 算一次」）——
   *   写 body.friction 不会回头改已存在的 pair。这决定了「下带上」到底有多强。 */
  let pairs=null;
  try{
    const list=(MW&&MW.engine&&MW.engine.pairs&&MW.engine.pairs.list)||[];
    pairs=list.filter(p=>p&&p.bodyA&&p.bodyB&&(p.bodyA._gmB||p.bodyB._gmB))
              .map(p=>({f:+((p.friction!=null?p.friction:-1)).toFixed(3),
                        fs:+((p.frictionStatic!=null?p.frictionStatic:-1)).toFixed(3),
                        act:!!p.isActive}));
  }catch(e){pairs='ERR:'+e.message;}
  return {
    upPeakV: Math.round(window.__peak||0),
    upPeakDX: Math.round((window.__peakDX||0)*10)/10,
    /* ★基准改成**下层自己的起始 x**（PUSH 里记的 __lo0）。
     *   原先写死 730 —— 那是塔心还在弹弓附近的年代。现在 TOWER_GAP=1500、
     *   塔心 1670，`l.x-730` 会报出 ~1000 的假位移（量尺过期，不是产品问题）。 */
    underShift: (l&&window.__lo0!=null)? Math.round(l.x-window.__lo0) : null,
    upFrict: (u&&u.mb)? +u.mb.friction.toFixed(3) : null,
    lowFrict: (l&&l.mb)? +l.mb.friction.toFixed(3) : null,
    pairs: pairs
  };
}"""


MID = """()=>{
  const fr=bodies.filter(b=>b._fragile&&!b.dead&&b.mb&&!b.mb.isStatic);
  const rel=[];
  for(let i=0;i<fr.length;i++)for(let j=i+1;j<fr.length;j++){
    const A=fr[i],C=fr[j];
    const dy=C.y-A.y, dx=C.x-A.x;
    if(Math.abs(dy)>64*1.35)continue;
    if(Math.abs(dx)>64*0.88)continue;
    const up=(dy<0)?A:C, lo=(dy<0)?C:A;
    const r=(lo._pvvx||0)-(up._pvvx||0);
    rel.push({dx:Math.round(dx),dy:Math.round(dy),upv:Math.round(up._pvvx||0),
              lov:Math.round(lo._pvvx||0),rel:Math.round(r)});
  }
  return {n:fr.length, hit:rel, lastDt:(typeof lastDt!=='undefined'?lastDt:'NA'),
          capT: (typeof TUNE!=='undefined'&&window.__game)? window.__game.TUNE.bFrict : 'NA'};
}"""


def run(mu, tag):
    with sync_playwright() as p:
        br = p.chromium.launch()
        ctx = br.new_context(viewport={"width": 1280, "height": 900})
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';}catch(e){}")
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(1400)
        a = pg.evaluate(SETUP, mu)
        print("[mu=%.2f] setup = %s" % (mu, json.dumps(a, ensure_ascii=False)))
        pg.wait_for_timeout(700)                       # 等塔落稳
        pg.evaluate(PUSH, 300)
        pg.wait_for_timeout(150)
        print("[mu=%.2f] mid  = %s" % (mu, json.dumps(pg.evaluate(MID), ensure_ascii=False)))
        pg.wait_for_timeout(270)
        r = pg.evaluate(READ)
        print("[mu=%.2f] %s -> %s | errors=%s" % (mu, tag, json.dumps(r, ensure_ascii=False),
                                                  errs[:2] if errs else "无"))
        br.close()
        return r


a = run(0.60, "有摩擦")
b = run(0.08, "旧行为")
da, db = abs(a.get("upPeakDX") or 0), abs(b.get("upPeakDX") or 0)
va, vb = abs(a.get("upPeakV") or 0), abs(b.get("upPeakV") or 0)
print("-" * 62)
print("上层被带动的峰值：摩擦%.2f = %.1fpx / %dpx·s⁻¹    旧行为0.08 = %.1fpx / %dpx·s⁻¹"
      % (a.get("upFrict") or 0, da, va, db, vb))
ok = (da > 20.0) and (da >= db * 3.0)
print("GM_FRICT_OK: %s" % ok)
sys.exit(0 if ok else 1)
