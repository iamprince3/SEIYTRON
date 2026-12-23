const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const ui=require('../dashboard.js');
const source=fs.readFileSync(path.join(__dirname,'../fixture.js'),'utf8');
const fixture=vm.runInNewContext(source+'\nSEIYTRON_SYNTHETIC_FIXTURE');
const clone=x=>JSON.parse(JSON.stringify(x));
const now=fixture.current.captured_ms;
function bridge(){
 const e=clone(fixture);e.mode="PLC_BRIDGE";e.report.source_mode="PLC_BRIDGE";
 e.current.source="PLC_BRIDGE";e.report.batch.terminal.source="PLC_BRIDGE";
 for(const s of e.samples)s.source="PLC_BRIDGE";
 return e;
}
test('missing evidence remains unknown',()=>{const v=ui.buildView(null,now);assert.equal(v.status,'NO DATA');assert.equal(v.current,null);assert.equal(v.report,null)});
test('explicit synthetic report never claims live',()=>{const v=ui.buildView(fixture,now);assert.equal(v.status,'SYNTHETIC FIXTURE');assert.equal(v.tone,'fixture');assert.match(v.notice,/never live/i);assert.equal(v.diagnosis.fresh,false)});
test('fixture report has actual generated disposition and conserved stock',()=>{const r=ui.buildView(fixture,now).report;assert.equal(r.batch.disposition,'RELEASED');assert.equal(r.metrics.released_units,40);assert.equal(r.metrics.dispatched,10);assert.equal(r.metrics.available,30);assert.equal(r.stockConserved,true)});
test('fresh bridge label qualifies without independent live proof',()=>{const v=ui.buildView(bridge(),now);assert.equal(v.status,'RECENT BRIDGE EVIDENCE');assert.match(v.notice,/not independent live proof/i)});
test('age above 3s stale',()=>{const v=ui.buildView(bridge(),now+3001);assert.equal(v.status,'STALE / INVALID');assert.equal(v.diagnosis.fresh,false)});
test('sample quality invalid fails fresh observation',()=>{const e=bridge();e.current.quality="INVALID";assert.equal(ui.buildView(e,now).status,'STALE / INVALID')});
test('future timestamp rejected',()=>{const e=bridge();e.current.captured_ms=now+501;const v=ui.buildView(e,now);assert.equal(v.status,'EVIDENCE REJECTED');assert.equal(v.current,null)});
test('wrong runtime rejected',()=>{const e=bridge();e.current.run_id="different";assert.equal(ui.buildView(e,now).current,null)});
test('wrong batch rejected',()=>{const e=bridge();e.current.batch_id=2;assert.equal(ui.buildView(e,now).current,null)});
test('source mismatch rejected',()=>{const e=bridge();e.current.source='SYNTHETIC_FIXTURE';assert.equal(ui.buildView(e,now).current,null)});
test('missing tag rejected and does not default to zero',()=>{const e=bridge();delete e.current.temp_C;assert.equal(ui.buildView(e,now).current,null)});
test('invalid numeric or boolean values rejected',()=>{const e=bridge();e.current.rpm="100";assert.equal(ui.buildView(e,now).current,null);e.current=clone(bridge().current);e.current.permit=1;assert.equal(ui.buildView(e,now).current,null)});
test('report without digest rejected',()=>{const e=bridge();delete e.report.report_sha256;assert.equal(ui.buildView(e,now).report,null)});
test('stock mismatch identified',()=>{const e=bridge();e.report.metrics.available=44;const v=ui.buildView(e,now);assert.equal(v.report.stockConserved,false);assert.match(v.problems.join(' '),/reconciled/)});
test('diagnosis must match observed heartbeat and timestamp',()=>{const e=bridge();e.diagnosis.heartbeat=100;const v=ui.buildView(e,now);assert.equal(v.diagnosis,null);assert.match(v.problems.join(' '),/not tied/)});
test('selected historical batch may have no current capture',()=>{const e=bridge();e.current=null;const v=ui.buildView(e,now);assert.equal(v.status,'HISTORICAL RECORD');assert.equal(v.diagnosis,null)});
test('trend filters duplicate and cross-run sample',()=>{const e=bridge(),s=clone(e.samples[0]);e.samples.push(s,{...s,heartbeat:999,run_id:'different'});assert.equal(ui.buildView(e,now).trend.length,fixture.samples.length)});
test('trend separates non-GOOD sample and >3s gap',()=>{const e=bridge();e.samples[2].quality='INVALID';for(let i=5;i<e.samples.length;i++)e.samples[i].captured_ms+=4000;const data=ui.buildView(e,now).trend;const segs=ui.chartSeries(data,'temp');assert.equal(segs.length,3);assert.equal(segs.flat().length,data.length-1)});
test('trend bounded to 360 genuine captures',()=>{const e=bridge();e.samples=Array.from({length:400},(_,i)=>({...e.samples[0],heartbeat:i,captured_ms:i*1000}));assert.equal(ui.buildView(e,now).trend.length,360)});
test('API maps selected ledger and sample with matching connection identity',()=>{const e=bridge();const api={mode:e.mode,selected:e.report,latest:e.current,diagnostic:e.diagnosis,history:e.samples,connection:{quality:'GOOD',run_id:e.current.run_id,heartbeat:e.current.heartbeat}};const v=ui.buildView(ui.fromOverview(api),now);assert.equal(v.status,'RECENT BRIDGE EVIDENCE');assert.equal(v.trend.length,e.samples.length)});
test('API connection stale cannot upgrade fresh timestamp to GOOD',()=>{const e=bridge();const v=ui.buildView(ui.fromOverview({mode:e.mode,selected:e.report,latest:e.current,connection:{quality:'STALE',run_id:e.current.run_id,heartbeat:e.current.heartbeat}}),now);assert.equal(v.status,'STALE / INVALID')});
test('API connection runtime mismatch cannot claim current quality',()=>{const e=bridge();const v=ui.buildView(ui.fromOverview({mode:e.mode,selected:e.report,latest:e.current,connection:{quality:'GOOD',run_id:'different',heartbeat:e.current.heartbeat}}),now);assert.equal(v.status,'STALE / INVALID')});
test('API history selection does not mix current data from other batch',()=>{const e=bridge();const v=ui.buildView(ui.fromOverview({mode:e.mode,selected:e.report,latest:{...e.current,batch_id:2},connection:{quality:'GOOD',run_id:e.current.run_id,heartbeat:e.current.heartbeat}}),now);assert.equal(v.current,null);assert.equal(v.status,'HISTORICAL RECORD')});
test('API may report idle without any batch record',()=>{const e=bridge(), s={...e.current,state:0,batch_id:0,recipe:0};const v=ui.buildView(ui.fromOverview({mode:e.mode,latest:s,connection:{quality:'GOOD',run_id:s.run_id,heartbeat:s.heartbeat}}),now);assert.equal(v.current.state,0);assert.equal(v.report,null)});
test('unbound workforce context ignored',()=>{const e=bridge();e.context={run_id:'different',batch_id:1,source:e.mode,training_only:true};assert.equal(ui.buildView(e,now).context,null)});
test('MES context binds explicitly to same runtime and batch',()=>{const e=bridge();e.context={run_id:e.current.run_id,batch_id:e.current.batch_id,source:e.mode,training_only:true,work_order_id:'WO-DEMO'};assert.equal(ui.buildView(e,now).context.work_order_id,'WO-DEMO')});
test('only local assets and GET endpoint in entrypoint',()=>{const html=fs.readFileSync(path.join(__dirname,'../index.html'),'utf8');assert.doesNotMatch(html,/(?:src|href)="https?:\/\//);const js=fs.readFileSync(path.join(__dirname,'../preview.js'),'utf8');assert.match(js,/method:"GET"/);assert.match(js,/fetch\("\/api\/overview"/);assert.doesNotMatch(js,/method:"(?:POST|PUT|DELETE|PATCH)"/)});

// Minimal DOM doubles exercise the actual mount/render path without pretending
// to verify browser layout. No jsdom or browser install required.
class Element {
 constructor(doc,tag){this.ownerDocument=doc;this.tagName=tag;this.children=[];this.dataset={};this.style={};this.attributes={};this.className='';this.classList={add:c=>{this.className+=' '+c;}};this.textContent='';}
 append(...args){this.children.push(...args);}
 replaceChildren(...args){this.children=args;}
 setAttribute(k,v){this.attributes[k]=String(v);}
}
class Document {
 createElement(tag){return new Element(this,tag);}
 createElementNS(ns,tag){return new Element(this,tag);}
}
const traverse=e=>[e,...e.children.flatMap(traverse)];
test('mount actual read-only renderer shows unknown then fixture panels, charts and rows',()=>{
 const doc=new Document(),root=doc.createElement('section'),app=ui.mount(root);
 try{
  let all=traverse(root);assert.ok(all.some(x=>x.textContent==='NO DATA'));
  app.applyEvidence(fixture,now);all=traverse(root);
  assert.ok(all.some(x=>x.textContent==='SYNTHETIC FIXTURE'));
  assert.ok(all.some(x=>x.textContent==='RELEASED'));
  assert.ok(all.some(x=>x.textContent==='RECONCILED'));
  assert.equal(all.filter(x=>x.tagName==='svg').length,5);
  assert.ok(all.filter(x=>x.tagName==='tr').length>=40);
  assert.ok(!all.some(x=>['button','form'].includes(x.tagName)));
  app.clear();assert.ok(traverse(root).some(x=>x.textContent==='NO DATA'));
 }finally{app.dispose();}
});
test('DOM hostile ledger strings only appear as text, not created elements',()=>{
 const doc=new Document(),root=doc.createElement('section'),app=ui.mount(root),e=clone(fixture);
 e.report.batch.hold_reason='<img src=x onerror=alert(1)>';
 try{app.applyEvidence(e,now);const all=traverse(root);assert.ok(all.some(x=>x.textContent===e.report.batch.hold_reason));assert.ok(!all.some(x=>x.tagName==='img'));}finally{app.dispose();}
});
test('DOM idle observation without record renders state, no forged batch disposition',()=>{
 const doc=new Document(),root=doc.createElement('section'),app=ui.mount(root),e=bridge(),s={...e.current,state:0,batch_id:0,recipe:0};
 try{app.applyEvidence(ui.fromOverview({mode:e.mode,latest:s,connection:{quality:'GOOD',run_id:s.run_id,heartbeat:s.heartbeat}}),now);const all=traverse(root);assert.ok(all.some(x=>x.textContent==='IDLE'));assert.ok(!all.some(x=>x.textContent==='RELEASED'));}finally{app.dispose();}
});
