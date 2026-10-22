function springEndCaps(B){
  window.__capN=(window.__capN||0)+1;
  if(!B||B.rope||B.hinge)return;
  var _nA0=(B.anc&&B.anc[0]&&B.anc[0].B)?1:0,_nA1=(B.anc&&B.anc[1]&&B.anc[1].B)?1:0;
  if(_nA0+_nA1===2)return;                       // 两端都锚定 ⇒ 没有未锚端 ⇒ 没有端帽
  /* ★★R132-8b（用户 2026-10-01：「弹簧一边没有接物体时…物体撞上时也像是撞到弹簧一样，
   *  弹簧被压缩，物体被弹开」）——**端帽重写版**。设计纲领：**几何永不因压缩而移动**。
   *
   * 三条铁律（都是本轮实测踩出来的，别改回去）：
   *
   * ① **端点基准恒为 `B.e0/B.e1` 本身，压缩量绝不回写端点。**
   *    `_capCmp` 是**纯视觉 + 纯力**的状态量：视觉由 `drawSpring` 消费（见彼处），
   *    力由本函数消费（f = ks·cmp，保守力 ⇒ 能弹回）。
   *    为什么：只要压缩量参与几何，判据基准就会随状态漂移，形成**正反馈**——
   *      · 版1（基准=当前端点 e，无限宽位置闸）：`springMirror` 的镜像板（static +
   *        `restitution:0`）先把物体撞停，实测 vx −480→0，物体停在**板面**外 26px；
   *      · 版2（基准=自然位置 eN=e+u·cmp，位置闸推到 eN+reach）：闸门随 cmp 右移
   *        ⇒ 物体被越推越远、cmp 越涨，实测 `e1` 冻在 603.73、cmp 冻在 75.99、
   *        物体**原地不动永不弹开**（_tmp_r306）；
   *      · 版3（基准=eN，两端帽各推一次）：双端自由弹簧的两端对同一物体**互推**
   *        （实测 i=0 向左 76px、i=1 又向右 16px，位置乱套、cmp 冻结）。
   *    改成「几何不动 + 纯视觉压缩」后所有反馈环一次性消失。
   *
   * ② **最近端归属**：一根双端自由弹簧的**两个**端帽都"看得见"同一个物体，
   *    必须裁决它归谁——否则就是版3 的互推。判据：物体中心到哪个自由端更近。
   *
   * ③ **碰撞组隔离必须有**：物体一旦进入端帽带就放进 `SPR_CGROUP`
   *    （= 与弹簧镜像薄板同组 ⇒ Matter 窄相位直接跳过这一对）。
   *    已锚端分支早在 R131-17d 就做了（彼处注释：「否则物体先被 mirror 板的非弹性碰撞
   *    停死，动能被 Matter 吃掉，弹不回来，实测反弹仅 29px/s」），
   *    自由端分支当时漏了同款一行 ⇒ 弹簧撞上去像撞墙。
   *
   * 判据阈值：轴向 `reach = 真实投影半宽 ru + SPR_CAP_T/2`、横向带 `±(SPR_CAP_W/2 + rn)`。
   *   `ru/rn` 走 `projHalfExtent`（以质心为原点、遍历 parts）——
   *   旧口径 `(AABBw+AABBh)/4` 是「平均半径」，被细长体长边主导 ⇒ 512×60 的横躺条带
   *   算出 143px 假半径，在 136px 外就被判「压着端帽」并逐帧被推开 = 用户报的
   *   「弹簧隔空把物体推走」（REC `rec_2026-10-01-02-58-21.json`：W2 全程 vx≡0 睡着，
   *   却被搬了 145.05px）。修后同款几何一帧位移 **0.000px**（_tmp_r300 B 臂）。 */
  var _len=(B.len||0);
  var _maxCmp=Math.max(0,_len-Math.max(8,_len*0.12));
  var _fe=[];
  if(!_nA0)_fe.push({i:0,e:B.e0,o:B.e1});
  if(!_nA1)_fe.push({i:1,e:B.e1,o:B.e0});
  var _hits=[],_maxPen=0,_hitEnd=null;
  for(var j=0;j<bodies.length;j++){
    var b=bodies[j];
    if(b.dead||!b.mb||b.mb.isStatic||b===B)continue;
    if(B.anc[0]&&B.anc[0].B===b)continue;
    if(B.anc[1]&&B.anc[1].B===b)continue;
    var _bf=null,_bd=1e18;
    for(var fi=0;fi<_fe.length;fi++){
      var _f=_fe[fi];
      var _adx=b.mb.position.x-_f.e.x,_ady=b.mb.position.y-_f.e.y;
      var _dd=_adx*_adx+_ady*_ady;
      if(_dd<_bd){_bd=_dd;_bf=_f;}
    }
    if(!_bf)continue;
    var _dxo=_bf.o.x-_bf.e.x,_dyo=_bf.o.y-_bf.e.y,_dl=Math.hypot(_dxo,_dyo)||1e-6;
    var ux=_dxo/_dl,uy=_dyo/_dl;                 // 向内（指向另一端）
    var oxw=-ux,oyw=-uy;                         // 向外（远离弹簧体）
    var _ph=projHalfExtent(b.mb,ux,uy);
    var rx=b.mb.position.x-_bf.e.x, ry=b.mb.position.y-_bf.e.y;
    var ptOut=-(rx*ux+ry*uy), ptNorm=rx*(-uy)+ry*ux;
    if(Math.abs(ptNorm)>SPR_CAP_W/2+_ph.n)continue;   // 法向超出横档宽
    var pReach=_ph.u+SPR_CAP_T/2;
    var penRaw=pReach-ptOut;
    if(penRaw<=0)continue;
    var pen=penRaw>_maxCmp?_maxCmp:penRaw;
    _hits.push({b:b,pen:pen,raw:penRaw,ox:oxw,oy:oyw});
    if(pen>_maxPen)_maxPen=pen;
    _hitEnd=_bf.i;
  }
  /* 压缩状态量：接触帧**瞬间跟上涨**（可比上一帧小 ⇒ 物体回退时视觉跟着回），
   * 无接触帧每帧衰减 18% ⇒ 「压扁 → 弹开 → 弹簧自己回弹恢复」三段都看得见。 */
  if(_hits.length){
    var _c=Math.max(_maxPen,(B._capCmp||0)*0.94);
    if(_c>_maxCmp)_c=_maxCmp;
    B._capCmp=_c;B._capEIdx=_hitEnd;
  }else if(B._capCmp){
    B._capCmp*=0.82;
    if(B._capCmp<0.05){B._capCmp=0;B._capEIdx=null;}
  }
  var _capCmp=B._capCmp||0;
  for(var h=0;h<_hits.length;h++){
    var H=_hits[h],hb=H.b;
    if(!hb._capG){
      if(typeof setCGroup==='function')setCGroup(hb.mb,SPR_CGROUP);
      hb._capG=true;(B._capGL||(B._capGL=[])).push(hb);
    }
    /* ① 保守回复力 f = ks·cmp 沿向外 —— 物体减速到 0 后被原速弹回（能量不丢） */
    var _fCap=(B.ks||SPR_KS_DEF)*_capCmp;
    if(_fCap>0){
      var _v=hb.mb.velocity||{x:0,y:0};
      var _dv=_fCap/(hb.mb.mass||1)*(1/60)*(1/60);   // 与产品力律同口径 dv=f/m·dt/60
      Matter.Body.setVelocity(hb.mb,{x:_v.x+H.ox*_dv,y:_v.y+H.oy*_dv});
    }
    /* ② 防穿透兜底：压过最小工作长度才把**超出部分**推回（不做全量硬挡 ⇒ 不会「急停」） */
    if(H.raw>_maxCmp){
      var _ov=H.raw-_maxCmp+0.5;
      Matter.Body.setPosition(hb.mb,{x:hb.mb.position.x+H.ox*_ov,y:hb.mb.position.y+H.oy*_ov});
    }
  }
  if(!_hits.length&&B._capGL&&B._capGL.length){
    for(var _gi=0;_gi<B._capGL.length;_gi++){
      var _gb=B._capGL[_gi];
      if(_gb&&_gb.mb){if(typeof setCGroup==='function')setCGroup(_gb.mb,0);_gb._capG=false;}
    }
    B._capGL.length=0;
  }
}
