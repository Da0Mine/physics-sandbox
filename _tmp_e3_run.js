var g=(arg)=>{
  var B=window.__B,S=window.__S;
  var vx=arg.vx||0, vy=arg.vy||0;
  Matter.Body.setVelocity(B.mb,{x:vx/60,y:vy/60});
  var x0=B.mb.position.x,y0=B.mb.position.y;
  for(var s=0;s<60;s++){
    stepPhysics(1/60);stepMatter(1/60);stepSprings(1/60);collideBodies();
  }
  return {v:[+B.mb.velocity.x.toFixed(6),+B.mb.velocity.y.toFixed(6)],
          d:+Math.hypot(B.mb.position.x-x0,B.mb.position.y-y0).toFixed(3),
          sgnv:+Math.hypot(B.mb.velocity.x,B.mb.velocity.y).toFixed(6)};
};