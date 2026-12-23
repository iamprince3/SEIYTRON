import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {TAG_MAP,MAX_GAP_MS,validateSnapshot,normalizeSnapshot,deriveView,createObservationStore,validateWarehouse} from './telemetry.mjs';
import {mountFactoryLayer} from './factory-layer.mjs';

const NOW=1700000000000;
const source='SYNTHETIC_FIXTURE';
const run_id='DEMO-RUN-TEST';
const frame=(over={})=>({run_id,captured_ms:NOW,quality:'GOOD',source,state:20,batch_id:1,recipe:2,heartbeat:100,
  sim_sec:1.2345,batch_sec:1,filled_units:0,input_L:20,filled_L:0,reactor_L:20,holding_L:0,waste_L:0,
  mass_error_L:0,energy_kWh:0.001,temp_C:23,rpm:123,fault_active:0,fault_latched:0,
  recipe_locked:true,batch_complete:false,permit:true,ack:false,...over});
const opt={expectedRunId:run_id,expectedSource:source,nowMs:NOW};
const store=()=>createObservationStore({...opt,clock:()=>NOW});
const complete=()=>frame({state:110,permit:false,recipe:2,filled_units:80,batch_complete:true,filled_L:40,reactor_L:0,input_L:40,rpm:0});
function ledger(over={}){
  return {source_mode:source,training_only:true,batch:{run_id,batch_id:1,recipe:2,disposition:'RELEASED'},
    metrics:{released_units:80,available:50,dispatched:30},report_sha256:'a'.repeat(64),...over};
}
const next=(over={})=>frame({heartbeat:101,captured_ms:NOW+200,sim_sec:1.5,...over});

test('actual Python tag_map.json matches JS source contract exactly',()=>assert.deepEqual(TAG_MAP,JSON.parse(readFileSync(new URL('../../tag_map.json',import.meta.url),'utf8'))));
test('valid qualified tag envelope normalizes without substituting defaults',()=>{
  const s=frame(), raw={run_id,captured_ms:NOW,quality:'GOOD',source,
  tags:Object.fromEntries(Object.entries(TAG_MAP).map(([k,v])=>[v,s[k]]))};
  assert.deepEqual(normalizeSnapshot(raw),s);
  assert.deepEqual(validateSnapshot(raw,opt),s);
  delete raw.tags[TAG_MAP.reactor_L];assert.throws(()=>validateSnapshot(raw,opt),/Missing required/);
});
test('missing normalized tag, unknown extra keys, and numeric strings rejected',()=>{
  const {reactor_L,...missing}=frame();
  assert.throws(()=>validateSnapshot(missing,opt),/Invalid normalized/);
  assert.throws(()=>validateSnapshot(frame({extra:1}),opt),/Invalid normalized/);
  assert.throws(()=>validateSnapshot(frame({rpm:'123'}),opt),/Invalid numeric/);
});
test('nonfinite values, negative amounts, booleans as numbers rejected',()=>{
  for(const over of [{sim_sec:NaN},{temp_C:Infinity},{rpm:-1},{permit:1},{reactor_L:801},{filled_units:121},{rpm:601}])
    assert.throws(()=>validateSnapshot(frame(over),opt));
});
test('unknown runtime, wrong source, unknown state and missing runtime binding rejected',()=>{
  assert.throws(()=>createObservationStore({}),/Explicit runtime/);
  for(const o of [{run_id:'WRONG'},{source:'PLC_BRIDGE'},{state:9999},{recipe:4}])assert.throws(()=>validateSnapshot(frame(o),opt));
});
test('future, stale and non-GOOD observations rejected',()=>{
  for(const o of [{captured_ms:NOW+501},{captured_ms:NOW-MAX_GAP_MS-1},{quality:'STALE'},{quality:'INVALID'}])assert.throws(()=>validateSnapshot(frame(o),opt));
});
test('recipe-relative readable level distinguished from nominal capacity',()=>{
  const v=deriveView(validateSnapshot(frame({holding_L:10}),opt));
  assert.equal(v.reactorFractionNominal,20/800);assert.equal(v.holdingFractionNominal,10/1000);
  assert.equal(v.reactorGraphicFraction,.5);assert.equal(v.holdingGraphicFraction,.25);
  assert.equal(v.graphicScaleL,40);
  assert.equal(deriveView(frame({recipe:0})).reactorGraphicFraction,null);
});
test('all five flow indications match native state plus permit, not arbitrary fill values',()=>{
  for(const [state,k] of [[20,'rawA'],[30,'rawB'],[80,'transfer'],[90,'fill'],[100,'clean']]){
    const f=deriveView(frame({state})).flow;
    assert.equal(f[k],true);assert.equal(Object.values(f).filter(Boolean).length,1);
  }
  for(const state of [0,10,40,50,60,70,110,120,900,990])assert.ok(Object.values(deriveView(frame({state})).flow).every(x=>!x));
});
test('interlock/fault/recipe lock inhibit flow visualization conservatively',()=>{
  for(const o of [{permit:false},{fault_active:16},{fault_latched:4},{recipe_locked:false}])
    assert.ok(Object.values(deriveView(frame(o)).flow).every(x=>!x));
});
test('observed pose and markers depend solely on snapshot; pose remains finite',()=>{
  const v=deriveView(frame({filled_units:31}));assert.equal(v.filledMarkerCount,4);
  assert.equal(v.agitatorPose,deriveView(frame({filled_units:31})).agitatorPose);
  assert.equal(deriveView(frame({rpm:0})).agitatorPose,0);
  assert.ok(Number.isFinite(deriveView(frame({sim_sec:1e308,rpm:600})).agitatorPose));
});
test('initial store does not invent observations, live state or warehouse',()=>{
  const r=store().get();assert.equal(r.status,'WAITING');assert.equal(r.frame,null);assert.equal(r.warehouse,null);
  assert.equal(r.authenticatedOrigin,false);assert.equal(r.frozen,true);
});
test('valid new snapshot changes view but does not authenticate origin',()=>{
  const s=store();const r=s.accept(frame());assert.equal(r.status,'FRESH_FORMAT');
  assert.equal(r.authenticatedOrigin,false);assert.equal(r.view.stateName,'CHARGE_A');
  assert.ok(r.sourceLabel.includes('NOT LIVE'));
});
test('stale tick freezes last observed geometry and invalid data cannot replace it',()=>{
  const s=store();const first=s.accept(frame());let expired=s.tick(NOW+MAX_GAP_MS+1);
  assert.equal(expired.frozen,true);assert.equal(expired.frame,first.frame);assert.equal(expired.view,first.view);
  expired=s.accept(frame({reactor_L:999}),{nowMs:NOW});assert.equal(expired.frame,first.frame);assert.equal(expired.frozen,true);
});
test('duplicate heartbeat cannot heal invalidity or renew observation time',()=>{
  const s=store();s.accept(frame());s.accept(frame({rpm:999}));const same=s.accept(frame());
  assert.notEqual(same.status,'FRESH_FORMAT');
  assert.equal(s.get().frame.captured_ms,NOW);
  assert.equal(s.accept(frame({captured_ms:NOW+200}),{nowMs:NOW+200}).reason,'Conflicting repeated heartbeat');
});
test('out-of-order heartbeat, timestamp, simulation clock and batch freeze',()=>{
  for(const o of [{heartbeat:99},{captured_ms:NOW-1},{sim_sec:.1},{batch_id:0}]){
    const s=store();s.accept(frame());assert.equal(s.accept(next(o),{nowMs:NOW+200}).frozen,true);
  }
});
test('new fresh sample after gap is labelled gap, never claims continuous proof',()=>{
  const s=store();s.accept(frame());s.tick(NOW+4000);const r=s.accept(next({captured_ms:NOW+4000}),{nowMs:NOW+4000});
  assert.equal(r.status,'FRESH_FORMAT');assert.match(r.reason,/gap; continuous evidence not proven/);
});
test('ledger stock does not derive from fill count; requires explicit matching training report',()=>{
  const s=store();s.accept(complete());assert.equal(s.get().warehouse,null);
  let w=s.setWarehouse(ledger(),{receiptMs:NOW,nowMs:NOW}).warehouse;
  assert.equal(w.available,50);assert.equal(w.dispatched,30);assert.equal(w.stockMarkers,5);
  assert.equal(w.dispatchMarkers,3);assert.equal(w.disposition,'RELEASED');
});
test('wrong ledger runtime/recipe/batch or source rejected',()=>{
  for(const r of [ledger({batch:{run_id:'WRONG',batch_id:1,recipe:2,disposition:'RELEASED'}}),
    ledger({batch:{run_id,batch_id:9,recipe:2,disposition:'RELEASED'}}),
    ledger({batch:{run_id,batch_id:1,recipe:3,disposition:'RELEASED'}}),
    ledger({source_mode:'PLC_BRIDGE'}),ledger({training_only:false})])
    assert.throws(()=>validateWarehouse(r,complete(),{receiptMs:NOW,nowMs:NOW}));
});
test('inventory must conserve, release must match terminal snapshot',()=>{
  for(const r of [ledger({metrics:{released_units:80,available:60,dispatched:30}}),
    ledger({metrics:{released_units:79,available:49,dispatched:30}}),
    ledger({batch:{run_id,batch_id:1,recipe:2,disposition:'HOLD'}})])
    assert.throws(()=>validateWarehouse(r,complete(),{receiptMs:NOW,nowMs:NOW}));
  assert.throws(()=>validateWarehouse(ledger(),frame(),{receiptMs:NOW,nowMs:NOW}),/contradicts/);
});
test('missing/stale ledger receipt and invalid digest fail closed',()=>{
  for(const r of [{report:ledger(),receiptMs:undefined},{report:ledger(),receiptMs:NOW-3001},{report:ledger({report_sha256:'bad'}),receiptMs:NOW}])
    assert.throws(()=>validateWarehouse(r.report,complete(),{receiptMs:r.receiptMs,nowMs:NOW}));
});
test('new batch or phase clears matching ledger; stale source cannot update ledger',()=>{
  const s=store();s.accept(complete());s.setWarehouse(ledger(),{receiptMs:NOW,nowMs:NOW});
  s.tick(NOW+4000);const before=s.get().warehouse;
  assert.equal(s.setWarehouse(null,{receiptMs:NOW+4000,nowMs:NOW+4000}).warehouse,before);
  const r=s.accept(next({batch_id:2,captured_ms:NOW+4100}),{nowMs:NOW+4100});assert.equal(r.warehouse,null);
});
test('ledger expires even if process bridge stays fresh',()=>{
  const s=store();s.accept(complete());s.setWarehouse(ledger(),{receiptMs:NOW,nowMs:NOW});
  s.accept({...complete(),heartbeat:101,captured_ms:NOW+2000,sim_sec:4},{nowMs:NOW+2000});
  assert.equal(s.tick(NOW+3001).warehouse,null);assert.equal(s.get().status,'FRESH_FORMAT');
});

// Minimal Three-related API stub: validates module scene ownership, transforms, markers,
// resource count and lifecycle. It is NOT WebGL or actual browser/Three rendering proof.
class V3{
  constructor(x=0,y=0,z=0){this.set(x,y,z);}
  set(x,y,z){this.x=x;this.y=y;this.z=z;return this;}
  subVectors(a,b){return this.set(a.x-b.x,a.y-b.y,a.z-b.z);}
  addVectors(a,b){return this.set(a.x+b.x,a.y+b.y,a.z+b.z);}
  multiplyScalar(n){return this.set(this.x*n,this.y*n,this.z*n);}
  length(){return Math.hypot(this.x,this.y,this.z);}
  normalize(){return this.multiplyScalar(1/this.length());}
}
class Object3D{
 constructor(){this.children=[];this.position=new V3();this.scale=new V3(1,1,1);this.rotation={y:0};this.quaternion={setFromUnitVectors(){}};this.visible=true;this.userData={};}
 add(o){this.children.push(o);o.parent=this;}
 remove(o){this.children=this.children.filter(x=>x!==o);o.parent=null;}
 traverse(f){f(this);for(const o of this.children)o.traverse(f);}
}
class Group extends Object3D{}
class Geometry{constructor(){this.disposed=false;}dispose(){this.disposed=true;}}
class Material{constructor(o){this.color={value:o.color,setHex(n){this.value=n;}};this.disposed=false;}dispose(){this.disposed=true;}}
class Mesh extends Object3D{constructor(g,m){super();this.geometry=g;this.material=m;this.isMesh=true;}}
const THREE={Group,Vector3:V3,Mesh,MeshStandardMaterial:Material,BoxGeometry:Geometry,CylinderGeometry:Geometry,ConeGeometry:Geometry};
function mount(){
 const scene=new Group(),original=new Group();scene.add(original);
 const layer=mountFactoryLayer({THREE,scene,expectedRunId:run_id,expectedSource:source,origin:[1,2,3],clock:()=>NOW});
 return {scene,original,layer};
}
test('module mounts a bounded optional scene group while preserving existing scene',()=>{
 const {scene,original,layer}=mount();assert.equal(scene.children.length,2);assert.equal(scene.children[0],original);
 assert.deepEqual([layer.group.position.x,layer.group.position.y,layer.group.position.z],[1,2,3]);
 const b=layer.getResourceBudget();assert.ok(b.ownedMeshes<160);assert.ok(b.ownedMaterials<30);
 assert.equal(b.ownedGeometries,3);assert.equal(b.ownedTextures,0);assert.equal(b.ownedLights,0);assert.equal(b.ownedRenderers,0);
});
test('module binds P&ID station IDs and never changes host camera without explicit call',()=>{
 const {layer}=mount();const ids=layer.group.children.filter(x=>x.userData.schematic&&!x.userData.fictional).map(x=>x.name);
 assert.deepEqual(ids,['RAW-A','RAW-B','R-101','H-102','F-201','QA-301','WH-401','DS-501']);
 const camera={position:new V3(8,8,8),lookAt(...v){this.target=v;}};
 layer.update(frame());layer.tick(NOW+100);assert.deepEqual([camera.position.x,camera.position.y,camera.position.z],[8,8,8]);
 assert.equal(layer.selectView('MISSING',camera),false);assert.equal(layer.selectView('OVERVIEW',camera),true);
 assert.deepEqual([camera.position.x,camera.position.y,camera.position.z],[16,22,31]);assert.deepEqual(camera.target,[2,3,3]);
});
test('scene geometry responds to accepted frame and freezes exactly on stale',()=>{
 const {layer}=mount();const reactor=layer.group.children.find(x=>x.name==='R-101');
 const fluid=reactor.children.find(x=>x.isMesh&&x.material.color.value===0x0b948a);
 assert.equal(fluid.visible,false);
 layer.update(frame());assert.equal(fluid.visible,true);const h=fluid.scale.y,y=fluid.position.y;
 assert.equal(h,1.75);layer.tick(NOW+3001);assert.equal(fluid.scale.y,h);assert.equal(fluid.position.y,y);
 layer.update(frame({reactor_L:800.5}));assert.equal(fluid.scale.y,h);assert.equal(layer.getStatus().frozen,true);
});
test('scene disposes only layer-owned resources and removes own group',()=>{
 const {scene,original,layer}=mount();const mesh=layer.group.children.find(x=>x.isMesh);const g=mesh.geometry,m=mesh.material;
 layer.dispose();layer.dispose();assert.deepEqual(scene.children,[original]);assert.equal(g.disposed,true);assert.equal(m.disposed,true);
 assert.throws(()=>layer.update(frame()),/disposed/);
});
test('warehouse markers remain absent until matching ledger and freeze when stale',()=>{
 const {layer}=mount();const wh=layer.group.children.find(x=>x.name==='WH-401');
 const ds=layer.group.children.find(x=>x.name==='DS-501');
 const whMarkers=wh.children.filter(x=>x.material?.color?.value===0x437ba5);
 const dsMarkers=ds.children.filter(x=>x.material?.color?.value===0xb37425);
 assert.equal(whMarkers.length,12);assert.equal(dsMarkers.length,12);
 layer.update(complete());
 assert.equal(whMarkers.filter(x=>x.visible).length,0);assert.equal(dsMarkers.filter(x=>x.visible).length,0);
 layer.updateWarehouse(ledger(),{receiptMs:NOW,nowMs:NOW});
 assert.equal(whMarkers.filter(x=>x.visible).length,5);assert.equal(dsMarkers.filter(x=>x.visible).length,3);
 layer.tick(NOW+MAX_GAP_MS+1);assert.equal(whMarkers.filter(x=>x.visible).length,5);
 assert.equal(layer.getStatus().frozen,true);
});
test('pipe indications are muted on stale and source values stay frozen',()=>{
 const {layer}=mount();layer.update(frame());const clear=()=>layer.group.children.filter(x=>x.isMesh&&x.material?.color?.value===0x0b948a);
 assert.ok(clear().length>0);layer.tick(NOW+4000);assert.equal(clear().length,0);
 assert.equal(layer.getStatus().view.flow.rawA,true); // last observation remains evidence
});
test('resource inventory of the add-on is reported without host renderer',t=>{
 const {layer}=mount();t.diagnostic(JSON.stringify(layer.getResourceBudget()));
});
test('release cannot display as current if terminal fault or recipe lock conflict observed',()=>{
 for(const over of [{fault_active:1},{fault_latched:4},{recipe_locked:false}])
  assert.throws(()=>validateWarehouse(ledger(),{...complete(),...over},{receiptMs:NOW,nowMs:NOW}),/contradicts/);
 const s=store();s.accept(complete());s.setWarehouse(ledger(),{receiptMs:NOW,nowMs:NOW});
 assert.equal(s.accept({...complete(),heartbeat:101,captured_ms:NOW+250,fault_active:1},{nowMs:NOW+250}).warehouse,null);
});
test('backward clock invalidates current freshness; new process sample expires old stock before tick',()=>{
 const s=store();s.accept(complete());assert.equal(s.tick(NOW-501).frozen,true);
 const t=store();t.accept(complete());t.setWarehouse(ledger(),{receiptMs:NOW,nowMs:NOW});
 t.accept({...complete(),heartbeat:101,captured_ms:NOW+2000,sim_sec:4},{nowMs:NOW+2000});
 assert.equal(t.accept({...complete(),heartbeat:102,captured_ms:NOW+3001,sim_sec:5},{nowMs:NOW+3001}).warehouse,null);
});
