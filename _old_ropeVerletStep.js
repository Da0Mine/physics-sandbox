function ropeVerletStep(B,dt){
  var ns=B.nodes;
  if(!ns||!ns.length)return;
  /* ★R131-8 绷直态直线精确解：端距 ≥ len−eps 时唯一满足约束的构型就是直线，
   *  直接铺点并清速度、整帧跳过积分/碰撞 —— 出生即直、绷直期间零晃动。 */
  var dxe=B.e1.x-B.e0.x,dye=B.e1.y-B.e0.y,de=Math.hypot(dxe,dye)||1e-6;
  if(de>=(B.len||0)-ROPE_TAUT_EPS){
    var uxe=dxe/de,uye=dye/de,nn=ns.length+1;
    for(var i0=0;i0<ns.length;i0++){var tt=(i0+1)/nn,nd0=ns[i0];
      nd0.x=B.e0.x+dxe*tt;nd0.y=B.e0.y+dye*tt;nd0.px=nd0.x;nd0.py=nd0.y;}
    /* ★★R131-11（用户：「绳子还是会穿透空中的物体」）：绷直 ≠ 免碰撞 —— 绷直分支原来
     *  铺完直线就 return，障碍压在绳线上时节点全部在物体内、**永远**不推出（实测
     *  _diag_r131f C 案：绷直绳+方块压线 nodeIn=4 恒 3s 不收敛，绳从方块正中切过）。
     *  修法：铺点后做一次推出——障碍上的节点贴到最近表面外 1px，绳沿障碍表面凸出。
     *  物理上「无余量还硬弯」对无质量绳没有严格解（轻绳不推物体），取视觉正确。
     *  无障碍时 AABB 不相交 ⇒ 一趟 bounds 粗筛后零成本，绷直快路径不受影响。 */
    if(Matter.Query&&Matter.Query.point){
      var mbs0=ropeCollidables(B);
      if(mbs0.length){
        var bx0=Math.min(B.e0.x,B.e1.x),by0=Math.min(B.e0.y,B.e1.y),
            bx1=Math.max(B.e0.x,B.e1.x),by1=Math.max(B.e0.y,B.e1.y);
        for(var q3=0;q3<mbs0.length;q3++){
          var b3=mbs0[q3],bd3=b3.bounds;
          if(bd3.max.x<bx0||bd3.min.x>bx1||bd3.max.y<by0||bd3.min.y>by1)continue;
          for(var j3=0;j3<ns.length;j3++){
            var nd3=ns[j3];
            if(nd3.x<bx0||nd3.x>bx1||nd3.y<by0||nd3.y>by1)continue;
            var h3=Matter.Query.point([b3],nd3);
            if(h3&&h3.length){
              var hB3=null;
              for(var k3=0;k3<bodies.length;k3++)if(bodies[k3].mb===b3){hB3=bodies[k3];break;}
              if(!hB3)continue;
              var qq=(typeof hostClosestPoint==='function')?hostClosestPoint(hB3,nd3.x,nd3.y):null;
              if(qq){
                var ox3=qq.x-b3.position.x,oy3=qq.y-b3.position.y,ol3=Math.hypot(ox3,oy3)||1;
                nd3.x=qq.x+ox3/ol3;nd3.y=qq.y+oy3/ol3;nd3.px=nd3.x;nd3.py=nd3.y;
              }
            }
          }
        }
      }
    }
    return;
  }
  var g=GRAV*dt*dt;
  var mbs=ropeCollidables(B);
  var i,k,nd;
  // ① verlet 积分
  for(i=0;i<ns.length;i++){
    nd=ns[i];
    var vx=(nd.x-nd.px)*ROPE_VERLET_DAMP, vy=(nd.y-nd.py)*ROPE_VERLET_DAMP;
    nd.px=nd.x;nd.py=nd.y;
    nd.x+=vx;nd.y+=vy+g;
  }
  // ②③ 段长约束（e0/e1 两端钉死、来回各一遍）+ 碰撞阻断（每轮末以碰撞为准）
  // ★R131-6（用户截图：绷直绳画成一段一段锯齿且持续跳动）：段约束原版**双向**（受压也
  //   硬推开）——绳是柔索**只抗拉不抗压**；两钉死端之间受压的链像细杆柱一样屈曲成锯齿，
  //   加上每帧重力注入与碰撞推出的打架 = 锯齿形态 + 永不收敛的跳动（实测 _diag_r131b P 案：
  //   垂距偏差 0.58→3.66px 持续增长、逐帧跳动 0.16→0.78px 不收敛）。改成**只拉不推**
  //   （d>segLen 才收）：松弛段自由下垂，绷直段拉成直线，锯齿与跳动同源消失。
  for(var it=0;it<ROPE_COLLIDE_ITER;it++){
    var px_=B.e0.x,py_=B.e0.y;
    for(i=0;i<ns.length;i++){          // 正向：e0 端钉死
      nd=ns[i];
      var dx1=nd.x-px_,dy1=nd.y-py_,d1=Math.hypot(dx1,dy1)||1e-6;
      if(d1>B._segLen){
        var f1=(d1-B._segLen)/d1;
        nd.x-=dx1*f1;nd.y-=dy1*f1;
      }
      px_=nd.x;py_=nd.y;
    }
    px_=B.e1.x;py_=B.e1.y;
    for(i=ns.length-1;i>=0;i--){       // 反向：e1 端钉死
      nd=ns[i];
      var dx2=nd.x-px_,dy2=nd.y-py_,d2=Math.hypot(dx2,dy2)||1e-6;
      if(d2>B._segLen){
        var f2=(d2-B._segLen)/d2;
        nd.x-=dx2*f2;nd.y-=dy2*f2;
      }
      px_=nd.x;py_=nd.y;
    }
    if(Matter.Query&&Matter.Query.point&&mbs.length){
      for(i=0;i<ns.length;i++){
        nd=ns[i];
        var hits=Matter.Query.point(mbs,{x:nd.x,y:nd.y});
        if(hits&&hits.length){
          var hitMb=hits[0],hB=null;
          for(k=0;k<bodies.length;k++)if(bodies[k].mb===hitMb){hB=bodies[k];break;}
          if(!hB)continue;
          /* ★R131-11（用户：「绳子还是会穿透空中的物体」）：最近表面点取**本帧起始位置**
           *  （px/py=积分前位置，verlet 语义天然保留）而不是切进体内后的当前位置——
           *  后者会让相邻节点被推到障碍的**不同侧面**（上面的贴顶、下面的贴底），
           *  段直接横穿物体=视觉穿透（_diag_r131f A 案：nodeIn=7 恒定、绳从板中间过）。
           *  用起始位置选面 ⇒ 绳从哪侧来就贴哪侧表面，实现真正的「绕行」。 */
          var q=(typeof hostClosestPoint==='function')?hostClosestPoint(hB,nd.px,nd.py):null;
          if(!q)q=(typeof hostClosestPoint==='function')?hostClosestPoint(hB,nd.x,nd.y):null;
          if(q){
            var oxq=q.x-hitMb.position.x,oyq=q.y-hitMb.position.y,ol=Math.hypot(oxq,oyq)||1;
            nd.x=q.x+oxq/ol;nd.y=q.y+oyq/ol;    // 推出表面 1px（防 Query 边界抖动）
            nd.px=nd.x;nd.py=nd.y;              // 推出不攒速度（轻绳无质量，位置修正不注能）
          }
        }
      }
    }
  }
  /* ★R131-8 静止冻结：本帧最大节点位移低于 ROPE_SETTLE ⇒ px/py 对齐 x/y（verlet 速度
   *  清零），链彻底停住 —— 否则 0.995 的阻尼要几十帧才耗干净，肉眼就是「绳子还在自己动」。 */
  var _mv=0;
  for(var i2=0;i2<ns.length;i2++){var nd2=ns[i2];
    var mvi=Math.abs(nd2.x-nd2.px)+Math.abs(nd2.y-nd2.py);if(mvi>_mv)_mv=mvi;}
  if(_mv<ROPE_SETTLE){
    for(i2=0;i2<ns.length;i2++){ns[i2].px=ns[i2].x;ns[i2].py=ns[i2].y;}
  }
}
// 光滑铰链：长度恒 0（两锚点重合）。不设 ks/damp —— 它是**约束**不是弹簧。