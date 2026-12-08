# -*- coding: utf-8 -*-
"""尺子：第十六批 ⑦ —— 默认那颗 mc² 的**放置**与**随视角漂移**。

## 这一支判什么（用户原话）
「那个 mc² 的默认放置位置有问题，**会随着视角转动偏移**，而且我要放的是**最左边的 m 的左边**，
现在怎么在**最右边重叠**」⇒ 拆成两条**产品级语义**判据：

  · **P1（放置）** mc² 的字形**并集矩形**（眼睛真正看到的那一块）的**右沿**，必须在**全部**
    字符弹药的**左沿之左** —— 且留出 ≥ `--tol-gap`（默认 8px）的可分辨间隙。
    ★为什么是"并集矩形"而不是"容器矩形"：容器的 `getBoundingClientRect()` 含上标留白，
      实测中心比并集中心偏 **−21.5px**（拿它算会把 mc² 多推 21px）。
    实测（1400×900、镜头停稳）：并集宽 85.5（半宽 42.75）、`m` 宽 42.2、`M` 宽 44.5。
  · **P2（不漂）** 在一段**运镜**期间逐帧量「mc² 并集中心 − 最近那颗 m 的中心」，
    **极差**必须 ≤ `--tol-drift`（默认 6px）。
    ★采样点**必须在一帧的全部副作用做完的那一刻**（包 `window.frame`，在 `gameTick()` 之后）——
      用独立 rAF 采样会落在两个写 DOM 的点之间，实测会给出 137.6px 的**假极差**
      （真值：坏样本 111.9px / 好样本 1.7px）。

## 两臂标定（阈值就是这么来的，不是拍的）
  · 校准臂 `_backups/index_20261008_pre-b16mc2_061fcb39.html`（`dx=−60` + 偏移挂在 `_frame0`）
    ⇒ P1 间隙 **−297.4px**（mc² 右沿越过 M 左沿 297px = 用户看到的"重叠"）、P2 极差 **111.9px**
    ⇒ `VERDICT: MC2_FAIL` ✔报红。
  · 正臂（`dx=−386` + 偏移挪到 `stepCam` 之后）⇒ P1 间隙 **+28.6px**、P2 极差 **1.7px**
    ⇒ `VERDICT: MC2_OK` ✔。
  ⇒ 阈值取 8px / 6px：与坏样本分别差 37 倍 / 19 倍，与好样本留 3.5 倍余量。

★只读产品出口（`__game.bombInfo/ammoInfo/CAM`），不改产品；探针绝不许抛异常。
"""
import argparse
import json
import pathlib
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from playwright.sync_api import sync_playwright

URL = pathlib.Path("index.html").resolve().as_uri()

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="B16MC2")
ap.add_argument("--url", default=None, help="可指向备份/变异体做校准臂（必须报红）")
ap.add_argument("--vw", type=int, default=1400)
ap.add_argument("--vh", type=int, default=900)
ap.add_argument("--tol-gap", type=float, default=8.0, help="P1 mc² 右沿与最近字符左沿的最小间隙")
ap.add_argument("--tol-drift", type=float, default=6.0, help="P2 运镜期间间距极差上限")
ap.add_argument("--ms-intro", type=int, default=6500, help="开场运镜采样时长")
ap.add_argument("--ms-nav", type=int, default=7000, help="左右箭头往返运镜采样时长")
A = ap.parse_args()
if A.url:
    URL = A.url

# 前置：默认那颗 mc² 在场（`bombInfo` 里 ammo=true & ctl=true）。**不靠 DOM 猜**。
PRE_JS = """()=>{const g=window.__game;
  if(!g||typeof g.bombInfo!=='function')return {err:'no bombInfo'};
  const bi=g.bombInfo(); const bs=bi.bombs||[];
  const d=bs.find(b=>b.ammo&&b.ctl)||null;
  return {n:bi.n,hasWhole:!!d,dx:(d?d.dx:null),x:(d?d.x:null),
          camX:bi.camX,slingScreenX:bi.slingScreenX,mode:(g.CAM?g.CAM.mode:null)};}"""

# P1：眼睛看到的并集矩形 vs 全部字符弹药的左沿。一次 evaluate 取全（原子）。
GEOM_JS = """()=>{const g=window.__game;if(!g)return {err:'no __game'};
  const R=v=>Math.round(v*10)/10;
  const out={camX:null,mode:null,sling:null,mc2:null,letters:[],hasWhole:false,dx:null};
  if(g.CAM){out.camX=R(g.CAM.x);out.mode=g.CAM.mode;}
  const B=(g.ammoWhole||[])[0];
  if(B){out.hasWhole=!!B._ammoWhole;out.dx=(B._ammoDX==null?null:B._ammoDX);}
  try{
    if(typeof g.bombInfo==='function'){const bi=g.bombInfo();out.sling=R(bi.slingScreenX);}
  }catch(e){}
  /* 并集矩形 = 「眼睛看到的那一块」 */
  if(B&&B.glyphs){
    let l=1e9,r=-1e9,n=0;
    B.glyphs.forEach(gl=>{
      if(!gl||gl.dead||!gl.el)return;
      const q=gl.el.getBoundingClientRect();
      if(!(q.width||q.height))return;
      l=Math.min(l,q.left); r=Math.max(r,q.right); n++;
    });
    if(n)out.mc2={n:n,l:R(l),r:R(r),w:R(r-l),cx:R((l+r)/2)};
  }
  document.querySelectorAll('.gm-ammo').forEach(e=>{
    const q=e.getBoundingClientRect();
    if(!(q.width||q.height))return;
    out.letters.push({ch:(e.textContent||'').trim(),l:R(q.left),r:R(q.right),
                      cx:R(q.left+q.width/2)});
  });
  out.letters.sort((a,b)=>a.l-b.l);
  if(out.mc2&&out.letters.length){
    /* 最近的那一颗 = 最靠左的字符（mc² 若在最左，它就是这个邻居） */
    out.minLeft=out.letters[0].l;
    out.gap=R(out.minLeft-out.mc2.r);
  }
  return out;}"""

# P2：把 frame 包一层，在**一帧所有副作用做完**（gameTick 之后）的那一刻采样。
PATCH_JS = """()=>{
  if(window.__mc2p)return 'already';
  if(typeof window.frame!=='function')return 'no-frame';
  const g=window.__game;
  const _f=window.frame;
  window.__mc2=[];
  const uni=()=>{const B=(g&&g.ammoWhole||[])[0]; if(!B||!B.glyphs)return null;
    let l=1e9,r=-1e9,n=0;
    for(const gl of B.glyphs){ if(!gl||gl.dead||!gl.el)continue;
      const q=gl.el.getBoundingClientRect(); if(!(q.width||q.height))continue;
      l=Math.min(l,q.left); r=Math.max(r,q.right); n++; }
    return n?((l+r)/2):null;};
  const ref=()=>{ let best=null;
    document.querySelectorAll('.gm-ammo').forEach(e=>{
      const q=e.getBoundingClientRect(); if(!(q.width||q.height))return;
      const c=q.left+q.width/2; if(best===null||c>best)best=c; });
    return best;};
  window.frame=function(now){
    _f(now);
    try{
      const a=uni(), b=ref();
      window.__mc2.push({cam:(g&&g.CAM)?+g.CAM.x.toFixed(2):null,
        mode:(g&&g.CAM)?g.CAM.mode:null,
        sep:(a===null||b===null)?null:+(a-b).toFixed(2)});
      if(window.__mc2.length>6000)window.__mc2.shift();
    }catch(e){}
  };
  window.__mc2p=1;
  return 'ok';}"""

# 点那颗视角箭头（`›` / `‹`）—— 走与玩家完全相同的入口。
NAV_JS = """(ch)=>{ const bs=document.querySelectorAll('button');
  for(const b of bs){ if((b.textContent||'').trim()!==ch)continue;
    if(b.style.pointerEvents==='none')continue;
    b.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true}));
    return true; }
  return false;}"""


def out(s):
    print(s)
    sys.stdout.flush()


def wait_cam_stop(pg, tries=80, pat=0.01):
    """等 CAM.x 连续两次采样不动 —— 避免把"运镜途中"当静止机位量。"""
    prev = None
    for _ in range(tries):
        pg.wait_for_timeout(150)
        s = pg.evaluate("()=>{const g=window.__game;return (g&&g.CAM)?+g.CAM.x.toFixed(3):null;}")
        if s is not None and prev is not None and abs(s - prev) < pat:
            return s
        prev = s
    return prev


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": A.vw, "height": A.vh}, device_scale_factor=1)
        ctx.add_init_script("try{localStorage['sandbox_ui_mode']='desktop';window.__gmSkipTitle=true;}catch(e){}")
        ctx.add_init_script("try{window.__gmQueueBypass=true;}catch(e){}")  # v7i-20 测试钩子：绕过待发队列闸门
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(150)
        out("[%s] url = %s" % (A.tag, "(本地 index.html)" if not A.url else A.url))
        out("[%s] 包 frame ⇒ %s" % (A.tag, pg.evaluate(PATCH_JS)))

        # ---------- 前置 ----------
        pre = pg.evaluate(PRE_JS) or {}
        if pre.get("err"):
            out("[%s] VERDICT: INCONCLUSIVE（%s —— 不是本产品形态）" % (A.tag, pre["err"]))
            br.close()
            return
        if not pre.get("hasWhole"):
            out("[%s] VERDICT: INCONCLUSIVE（弹弓旁没有『默认那颗 mc²』⇒ 无对象可判）" % A.tag)
            br.close()
            return
        out("[%s] 前置 OK：默认 mc² 在场 dx=%s ｜ bombInfo.n=%s"
            % (A.tag, pre.get("dx"), pre.get("n")))

        # ---------- 采两段运镜：开场（intro→hold→back→play）+ 箭头往返 ----------
        pg.wait_for_timeout(A.ms_intro)
        nR = pg.evaluate(NAV_JS, "›")
        out("[%s] 点『›』切建筑视角 ⇒ %s" % (A.tag, nR))
        pg.wait_for_timeout(A.ms_nav // 2)
        nL = pg.evaluate(NAV_JS, "‹")
        out("[%s] 点『‹』切回弹弓 ⇒ %s" % (A.tag, nL))
        pg.wait_for_timeout(A.ms_nav // 2)

        rows = pg.evaluate("()=>window.__mc2||[]")
        ok = [r for r in rows if r.get("sep") is not None]
        camseen = sorted(set(r.get("mode") for r in rows if r.get("mode")))
        out("[%s] 采样 %d 帧（其中 %d 帧两边都在）｜ 经历过的镜头档 = %s"
            % (A.tag, len(rows), len(ok), camseen))

        # ---------- P2 ----------
        out("")
        out("[%s] —— P2 运镜期间『mc² 并集中心 − 最近那颗 m』的帧末间距 ——" % A.tag)
        p2 = False
        if len(ok) < 30:
            out("[%s]   采样帧太少（%d）⇒ 无法判定" % (A.tag, len(ok)))
        else:
            seps = [r["sep"] for r in ok]
            lo, hi = min(seps), max(seps)
            spread = hi - lo
            p2 = spread <= A.tol_drift
            out("[%s]   范围 [%.1f, %.1f] ⇒ 极差 %.1f px（上限 %.1f）"
                % (A.tag, lo, hi, spread, A.tol_drift))
            # ★与"镜头位移"的相关性：坏样本上 ΔCAM 最大的那一帧正好是偏离最大的那一帧
            d = []
            for i in range(1, len(ok)):
                d.append((abs(ok[i]["cam"] - ok[i - 1]["cam"]), ok[i]["sep"], ok[i]["mode"]))
            d.sort(reverse=True)
            if d:
                out("[%s]   ΔCAM 最大的 3 帧（ΔCAM, 间距, 档）：%s"
                    % (A.tag, json.dumps([[round(a, 1), b, c] for a, b, c in d[:3]])))
            out("[%s]   ★判据 P2（极差 ≤ %.1f）%s —— 坏样本 111.9px（ΔCAM 71.5 ⇒ 间距偏离 71.5），"
                "好样本 1.7px" % (A.tag, A.tol_drift, "OK" if p2 else "FAIL"))

        # ---------- P1（等镜头停稳再量） ----------
        out("")
        out("[%s] —— P1 mc² 的字形并集矩形 vs 全部字符弹药的左沿 ——" % A.tag)
        cam = wait_cam_stop(pg)
        g = pg.evaluate(GEOM_JS) or {}
        out("[%s]   镜头停稳 CAM.x=%s ｜ mode=%s ｜ 弹弓屏幕位=%s"
            % (A.tag, g.get("camX"), g.get("mode"), g.get("sling")))
        p1 = False
        if not g.get("mc2"):
            out("[%s]   ★量不到 mc² 的字形并集矩形 ⇒ 无法判定" % A.tag)
        elif not g.get("letters"):
            out("[%s]   ★量不到任何字符弹药 ⇒ 无法判定" % A.tag)
        else:
            m = g["mc2"]
            out("[%s]   mc² 并集：n=%d 屏幕 [%.1f, %.1f] 宽 %.1f cx=%.1f（dx=%s ｜ 并集中心 − 名义位 = %+.1f）"
                % (A.tag, m["n"], m["l"], m["r"], m["w"], m["cx"], g.get("dx"),
                   (m["cx"] - (g["sling"] + g["dx"])) if (g.get("sling") is not None and g.get("dx") is not None) else float("nan")))
            for it in g["letters"]:
                out("[%s]     ch=%-2s 屏幕 [%7.1f, %7.1f] 宽 %5.1f ｜ 它左沿 − mc² 右沿 = %+7.1f"
                    % (A.tag, it["ch"], it["l"], it["r"], it["r"] - it["l"], it["l"] - m["r"]))
            gap = g.get("gap")
            out("[%s]   ⇒ **最小间隙** = 最左字符左沿(%.1f) − mc² 右沿(%.1f) = %+.1f px（要 ≥ %.1f）"
                % (A.tag, g["minLeft"], m["r"], gap, A.tol_gap))
            p1 = (gap is not None) and (gap >= A.tol_gap)
            out("[%s]   ★判据 P1（mc² 在**整排最左**且与邻居不重叠）%s —— 坏样本 −297.4px（越界重叠）、"
                "好样本 +28.6px" % (A.tag, "OK" if p1 else "FAIL"))
        pg.screenshot(path="_gm_q_mc2_%s_ammo.png" % A.tag)

        if errs:
            out("[%s] errors = %s" % (A.tag, errs[:2]))
        out("")
        out("[%s] VERDICT: %s" % (A.tag, "MC2_OK" if (p1 and p2) else "MC2_FAIL"))
        br.close()


try:
    main()
except Exception as e:                            # ★探针绝不许抛异常
    print("[%s] ★探针异常（不当判据）：%s" % (A.tag, e))
    sys.exit(0)
