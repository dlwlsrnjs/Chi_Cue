// Only counts, never a participant's typed text.
const metrics = {clicks:0, backspaces:0, scrollReversals:0, scrollEvents:0,
                 pointerDistance:0, lostFocus:0, resized:0};
let prev, y0=0, direction=0;
window.study = {metrics, submitted:false, aborted:false};
window.__HONEY_LOGGER__ = {
  submit(ok) { if(ok) study.submitted=true; },
  flush() {}
};
window.addEventListener('blur',()=>metrics.lostFocus++);
window.addEventListener('resize',()=>metrics.resized++);
document.addEventListener('click',()=>metrics.clicks++,true);
document.addEventListener('keydown',e=>{
  if(e.key==='Escape') study.aborted=true;
  if(e.key==='Backspace') metrics.backspaces++;
},true);
window.addEventListener('scroll',()=>{
  const d=Math.sign(scrollY-y0);
  if(d && d===-direction) metrics.scrollReversals++;
  if(d) direction=d;
  y0=scrollY;
  metrics.scrollEvents++;
});
// CDP captures the viewport but not the OS cursor. Both sources use this overlay.
const cursor=document.createElement('div');
cursor.style.cssText='pointer-events:none;position:fixed;left:0;top:0;z-index:2147483647;transform:translate(640px,360px)';
cursor.innerHTML='<svg width="18" height="23"><path d="M1 1V19L6 14L10 22L14 20L10 13H17Z" fill="white" stroke="black" stroke-width="1.4"/></svg>';
document.body.appendChild(cursor);
document.head.insertAdjacentHTML('beforeend','<style>* {cursor:none!important}</style>');
document.addEventListener('mousemove',e=>{
  const x=e.clientX,y=e.clientY;
  if(prev) metrics.pointerDistance+=Math.hypot(x-prev.x,y-prev.y);
  prev={x,y};
  cursor.style.transform='translate('+x+'px,'+y+'px)';
},true);
