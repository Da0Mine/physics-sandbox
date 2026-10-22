function rodXPBDVel(RODS){
  for(var i=0;i<RODS.length;i++){
    var B=RODS[i];
    if(!B||B.dead||!B._xps)continue;
    var xps=B._xps;B._xps=null;
    if(!B._xpsFree)continue;
    for(var k=0;k<xps.length;k++){
      var h=xps[k][0];
      if(!h||h.dead||!h.mb||h.mb.isSleeping)continue;
      if(grab&&grab.kind==='body'&&grab.obj===h)continue;
      var q=(1/60)/ROD_SUB_DT;
      Matter.Body.setVelocity(h.mb,{x:(h.mb.position.x-xps[k][1])*q,
                                    y:(h.mb.position.y-xps[k][2])*q});
      /* ★ω 重建只对**简单体（parts==1）**开放：复合体（墨迹链）上 Engine 的 angle 积分与
       *  位置相位 setAngle 的口径差会使 Δθ 系统性偏大 ⇒ ω 越写越大（实测 mfull2 墨迹臂
       *  E 8s 冲到 1.1e9；与 R131-9 M4 静置自爬同源）。复合体只重建平动、旋转仍归
       *  原两相位（衰减归「遗留毛病 3」账，不比基线差）。 */
      if(h.mb.parts.length===1&&!(PHYS_MODE==='high'&&h.wshape==='circle'))
        Matter.Body.setAngularVelocity(h.mb,(h.mb.angle-xps[k][3])*q);
    }
  }
}
/* ★R105-4（先量后改：_diag_r105b 组 B）：拖动中的轻质杆 = 拖**整个装配体** —— 已锚定的
 * 宿主必须**逐子步**被摆回杆端，不能只在 pointermove 里跟。
 *
 * 实测（_diag_r105b 组 B：方块 80×80@700,600 + 杆一端锚在它顶边，真鼠标抓杆身上提 160px）：
 *   · 拖到高处**停住不动 1.5s** → 杆端与锚点的残差稳在 **231.5px**（方块一路掉到 y=677.7
 *     = 落地，杆留在 y=331.1）；松手后残差回到 0.000 = 用户报的「拖到高处不松手，连接的
 *     物体会自己脱离下落，松手才回弹」。
 *   · 拖动期（指针在动）也不干净，峰值 59px —— 因为宿主的位姿归 Matter：它是在**子步里**
 *     被重力带下去的，而 pointermove 只在事件到达时补一次位移。指针不动 ⇒ 一个事件都没有。
 *
 * 所以位置驱动的落点必须在**子步的求解之后**（stepMatter 的 240Hz 循环里），而不是事件里。
 * 语义上是 R100①「已锚定的端由宿主位姿决定」的镜像：**拖拽期反过来，宿主归杆端**（拖拽端
 * 在约束里永远是权威，与 R93①③ / conSide 同一条纪律）。位移精确等于残差 ⇒ 本子步结束时
 * 残差恒 0，不是「慢慢收敛」；同时清掉宿主速度 ⇒ 不会攒下「松手后突然弹飞」的动能。
 * 另一端是**铁砧**（static / 右键固定）时跳过 —— 那种情形宿主动不了，不归这里管。
 * 只对「杆正在被指针抓着」调用（见 stepMatter 子步循环与 pointermove 的 T 分支），
 * 其余时刻宿主位姿照旧由 rodSyncAnchors 决定，两条路径互为逆运算、松手那一刻无缝。 */