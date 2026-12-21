// No key values, DOM text, or form values. Reset after the human briefing.
const metrics = {};
let prev, lastClick, y0, direction, targets, actions, chords;
window.study = {metrics, submitted:false, aborted:false};
function resetMetrics() {
  Object.assign(metrics, {clicks:0, backspaces:0, scrollReversals:0, scrollEvents:0,
    pointerDistance:0, lostFocus:0, resized:0, revisits:0});
  prev = lastClick = null;
  y0 = scrollY;
  direction = 0;
  targets = new Map();
  actions = [];
  chords = [];
}
resetMetrics();
function travel(x,y) {
  if(prev) metrics.pointerDistance+=Math.hypot(x-prev.x,y-prev.y);
  prev={x,y};
}
function action() { actions.push(performance.now()); }
function finishMetrics() {
  const gaps = actions.slice(1).map((t,i)=>t-actions[i]).filter(d=>d>300);
  const mean = a => a.reduce((s,v)=>s+v,0)/a.length;
  const avg = mean(gaps);
  metrics.pauseCV = gaps.length>=2 ? Math.sqrt(mean(gaps.map(g=>(g-avg)**2)))/avg : null;
  metrics.pauseGaps = gaps.length;
  metrics.curvature = chords.length ? mean(chords) : null;
  metrics.curvatureSegments = chords.length;
  metrics.distanceKpx = metrics.pointerDistance/1000;
  return window.study;
}
window.__HONEY_LOGGER__ = {
  submit(ok) { if(ok) study.submitted=true; },
  flush() {}
};
window.addEventListener('blur',()=>metrics.lostFocus++);
window.addEventListener('resize',()=>metrics.resized++);
document.addEventListener('click',e=>{
  action();
  metrics.clicks++;
  const el = e.target.closest('button,a,input,select,textarea,[role="option"]') || e.target;
  const id = el.dataset.k ? 'article:'+el.dataset.k : el.id || el;
  const count = (targets.get(id)||0)+1;
  targets.set(id,count);
  if(count===2) metrics.revisits++;
  const x=e.clientX, y=e.clientY;
  if(!e.detail) return;
  travel(x,y);
  if(lastClick) {
    const chord=Math.hypot(x-lastClick.x,y-lastClick.y);
    if(chord>40) chords.push((metrics.pointerDistance-lastClick.distance)/chord);
  }
  lastClick={x,y,distance:metrics.pointerDistance};
},true);
document.addEventListener('keydown',e=>{
  action();
  if(e.key==='Escape') study.aborted=true;
  if(e.key==='Backspace') metrics.backspaces++;
},true);
document.addEventListener('input',action,true);
document.addEventListener('wheel',action,true);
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
  travel(x,y);

  cursor.style.transform='translate('+x+'px,'+y+'px)';
},true);
