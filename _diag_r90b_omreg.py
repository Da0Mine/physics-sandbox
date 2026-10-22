"""
_diag_r90b_omreg.py —— 只打印数据。钉死 ⑦「先快→突然减速→匀速不停」的机理。

假设（待证实）：kick 后圆先**滑动**（ω≈0），滑动摩擦一边减速 v、一边加速 ω，
v 收敛到 ω·R（纯滚动）后不再有耗散通道（air=0 + Matter 无滚动阻力）⇒ 恒速永动。
判据：减速段结束后 |v − ω·R| ≈ 0（单位统一到 px/s 与 rad/s）。
单位：mb.velocity=px/子步、×240=px/s（项目约定）；angularVelocity 同理 ×240 = rad/s。

用法： D:/python3.12.1/python.exe _diag_r90b_omreg.py [index.html]
"""
import sys

from _harness import Suite

SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  return {mode:PHYS_MODE};
}"""

START = r"""()=>{
  var B=null,i;
  for(i=bodies.length-1;i>=0;i--){if(bodies[i].kind==='W'&&bodies[i].wshape==='circle')B=bodies[i];}
  if(!B)return {err:'no-ball'};
  window.__B=B;
  window.__S=[];
  Matter.Sleeping.set(B.mb,false);
  Matter.Body.setVelocity(B.mb,{x:240/60,y:0});   // 240 px/s（setVelocity 单位=px/1/60s）
  var n=90;
  (function tick(){
    if(window.__S.length>=n)return;
    var mb=window.__B.mb;
    window.__S.push({vx:+(mb.velocity.x*240).toFixed(1),
                     om:+(mb.angularVelocity*240).toFixed(4),
                     sl:!!mb.isSleeping});
    requestAnimationFrame(tick);
  })();
  return {ok:true,rad:B.rad};
}"""

FETCH = r"""()=>{
  var B=window.__B;
  return {S:window.__S, rad:B.rad, R:B.mb.circleRadius,
          vx_end:+(B.mb.velocity.x*240).toFixed(2),
          om_end:+(B.mb.angularVelocity*240).toFixed(4)};
}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 100)
        print("_diag_r90b_omreg  基线 = %s" % html)
        print("=" * 100)
        pg.goto(s.url); pg.wait_for_timeout(700)
        pg.evaluate(SETUP)
        pg.evaluate("(sh)=>{TOOL.mode='shape';TOOL.shape='circle';return sh;}", "circle")
        pg.mouse.move(400, 150); pg.mouse.down()
        pg.mouse.move(400, 320)
        pg.mouse.up()
        pg.wait_for_timeout(2600)             # 落地睡稳
        r0 = pg.evaluate(START)
        pg.wait_for_timeout(5400)             # 90 帧
        q = pg.evaluate(FETCH)
        R = q["R"]
        print("圆半径 R=%.1f px" % R)
        S = q["S"]
        print("%-6s %-10s %-12s %-10s %-10s" % ("帧", "vx(px/s)", "ω(rad/s)", "ω·R(px/s)", "|v−ωR|"))
        for i in range(0, len(S), 6):
            wR = S[i]["om"] * R
            print("%-6d %-10.1f %-12.4f %-10.1f %-10.2f%s"
                  % (i, S[i]["vx"], S[i]["om"], wR, abs(S[i]["vx"] - wR),
                     "  [SLEEP]" if S[i]["sl"] else ""))
        print("\n末态：vx=%.2f px/s ω=%.4f rad/s ω·R=%.2f px/s  |v−ωR|=%.3f"
              % (q["vx_end"], q["om_end"], q["om_end"] * R, abs(q["vx_end"] - q["om_end"] * R)))
        print("页面异常：%s" % (str(s.pageerrors[:3]) if s.pageerrors else "无"))


if __name__ == "__main__":
    main()
