var f=(arg)=>{
  clearAll(); GRAV=0;
  if(typeof ensureMatter==='function')ensureMatter();
  PHYS_MODE=arg.mode;
  var o=shapeOutline('rect',370,260,430,320);
  var B=mkBoundary(o.pts,{shape:'rect',closed:true});
  if(!B||!B.mb)return {err:'no-block'};
  Matter.Sleeping.set(B.mb,false);
  B.mb.frictionAir=0; B.mb.friction=0; B.mb.restitution=0;
  var S=makeSpring(400,300,400,470);
  S.len=170;
  if(arg.dirlock){
    S.dirLock={mx:S.x,my:S.y,ux:0,uy:1,auto:false};
  }
  if(arg.anchored){ S.anc[0]={B:B}; springAnchorOffset(S,0); }
  S.anc[1]=null;
  refreshSpringGeom(S);
  window.__B=B; window.__S=S;
  /* ---- 单帧取证：stepSprings 之后、stepMatter 之前读宿主速度变化 ---- */
  var v0={x:B.mb.velocity.x,y:B.mb.velocity.y};
  var p0={x:B.mb.position.x,y:B.mb.position.y};
  var na=0; for(var k=0;k<2;k++){var a=S.anc[k]; if(a&&a.B&&!a.B.dead)na++;}
  var off0=null,off1=null;
  if(S.dirLock){
    for(var i=0;i<2;i++){
      var a2=S.anc[i]; if(!a2||!a2.B||a2.B.dead)continue;
      var p=springAnchoredWorld(S,i), e=(i===0)?S.e0:S.e1;
      var oo=Math.hypot(p.x-e.x,p.y-e.y);
      if(i===0)off0=+oo.toFixed(3); else off1=+oo.toFixed(3);
    }
  }
  stepSprings(1/60);
  var v1={x:B.mb.velocity.x,y:B.mb.velocity.y};
  var dpx=(B.mb.position.x-p0.x), dpy=(B.mb.position.y-p0.y);
  return {ok:true,mode:PHYS_MODE,na:na,dirlock:!!S.dirLock,
          e0=[+S.e0.x.toFixed(2),+S.e0.y.toFixed(2)],
          e1=[+S.e1.x.toFixed(2),+S.e1.y.toFixed(2)],
          rail:[+((S.dirLock&&S.dirLock.mx)||0).toFixed(2),+((S.dirLock&&S.dirLock.my)||0).toFixed(2)],
          off0:off0,off1:off1,
          v0:[+v0.x.toFixed(6),+v0.y.toFixed(6)],
          v1:[+v1.x.toFixed(6),+v1.y.toFixed(6)],
          dv:+Math.hypot(v1.x-v0.x,v1.y-v0.y).toFixed(6),
          dp:+Math.hypot(dpx,dpy).toFixed(6)};
};