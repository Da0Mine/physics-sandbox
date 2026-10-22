var f=(cfg)=>{
  clearAll(); ensureMatter(); TIME_SCALE=0; GRAV=2600;
  var out={bars:[]};
  for(var i=0;i<cfg.bars.length;i++){
    var s=cfg.bars[i],G=makeGround(s.x,s.y,260);
    G.th=s.th;
    Matter.Body.setStatic(G.mb,true);
    Matter.Body.setPosition(G.mb,{x:G.x,y:G.y});
    Matter.Body.setAngle(G.mb,s.th);
    applyParam(G,PARAM_DEFS['wbounc'],0);
    applyParam(G,PARAM_DEFS['wfrict'],0.08);
    out.bars.push({e:+G.mb.restitution.toFixed(3),mu:+G.mb.friction.toFixed(3)});
  }
  var r=70,pts=[];
  for(var k=0;k<32;k++){var a=k/32*6.2832;pts.push([cfg.bx+Math.cos(a)*r,cfg.by+Math.sin(a)*r]);}
  var B=mkBoundary(pts,{shape:'circle',rad:r,closed:true});
  applyParam(B,PARAM_DEFS['wbounc'],0);
  applyParam(B,PARAM_DEFS['wfrict'],0.08);
  Matter.Body.setPosition(B.mb,{x:cfg.bx,y:cfg.by});
  Matter.Body.setVelocity(B.mb,{x:cfg.bvx/60,y:cfg.bvy/60});
  Matter.Body.setAngularVelocity(B.mb,4.30/60);
  Matter.Sleeping.set(B.mb,false);
  window.__D={ball:B,minRl:1e9,maxOm:0};
  window.__samp=function(){
    var mb=window.__D.ball.mb,o={x:+mb.position.x.toFixed(2),y:+mb.position.y.toFixed(2),
      vx:+(mb.velocity.x*60).toFixed(1),vy:+(mb.velocity.y*60).toFixed(1),
      spd:+(Math.hypot(mb.velocity.x,mb.velocity.y)*60).toFixed(1),
      om:+(mb.angularVelocity*60).toFixed(2),pairs:[]};
    var pl=(MW&&MW.engine&&MW.engine.pairs&&MW.engine.pairs.list)||[];
    for(var i=0;i<pl.length;i++){
      var p=pl[i];
      if(p.bodyA!==mb&&p.bodyB!==mb)continue;
      if(!p.isActive||!p.collision)continue;
      var sp=p.collision.supports;
      if(sp&&sp.length){
        var rx=sp[0].x-mb.position.x,ry=sp[0].y-mb.position.y;
        var rl=Math.hypot(rx,ry);
        if(rl<window.__D.minRl)window.__D.minRl=rl;
        o.rl=+rl.toFixed(2);
      }
      o.pairs.push(+Math.hypot(p.collision.penetration?p.collision.penetration.x:0,
                               p.collision.penetration.y:0).toFixed(2));
    }
    var aw=Math.abs(mb.angularVelocity*60);
    if(aw>window.__D.maxOm)window.__D.maxOm=aw;
    return o;
  };
  window.__step=function(n){
    var arr=[];
    for(var k=0;k<n;k++){
      var dt=1/60;
      stepPhysics(dt);stepMatter(dt);stepSprings(dt);collideBodies();stepGravity(dt);
      arr.push(window.__samp());
    }
    return arr;
  };
  return out;
};