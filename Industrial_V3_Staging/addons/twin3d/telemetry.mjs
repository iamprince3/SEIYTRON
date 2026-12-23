// Read-only presentation contract for the existing native CODESYS V2 bridge.
// No physics, clocks or independently generated production data.
export const TAG_MAP = Object.freeze({
  state:"GVL_Visualization.iState", batch_id:"GVL_Seiytron.udiBatchID",
  recipe:"GVL_Recipes.iActiveID", heartbeat:"GVL_Seiytron.udiHeartbeat",
  sim_sec:"GVL_Visualization.rSimClockSec", batch_sec:"GVL_Visualization.rBatchSec",
  filled_units:"GVL_Seiytron.udiFilledUnits",input_L:"GVL_Seiytron.rTotalInput_L",
  filled_L:"GVL_Seiytron.rTotalFilled_L",reactor_L:"GVL_Seiytron.rReactorVolume_L",
  holding_L:"GVL_Seiytron.rHoldingVolume_L",waste_L:"GVL_Visualization.rWaste_L",
  mass_error_L:"GVL_Seiytron.rMassError_L",energy_kWh:"GVL_Seiytron.rEnergy_kWh",
  temp_C:"GVL_Seiytron.rTemperature_C",rpm:"GVL_Seiytron.rAgitatorRPM",
  fault_active:"GVL_Diagnostics.dwActive",fault_latched:"GVL_Diagnostics.dwLatched",
  recipe_locked:"GVL_Recipes.xLocked",batch_complete:"GVL_Seiytron.xBatchComplete",
  permit:"GVL_Seiytron.xPermit",ack:"GVL_Diagnostics.xAcknowledged"
});
export const STATES=Object.freeze({0:'IDLE',10:'PRECHECK',20:'CHARGE_A',30:'CHARGE_B',40:'HEATING',50:'MIXING',60:'HOLDING',70:'COOLING',80:'TRANSFER',90:'FILLING',100:'CLEANING',110:'COMPLETE',120:'PAUSED',900:'ABORTED',990:'FAULT'});
export const DEMO_RECIPE_L=Object.freeze({1:20,2:40,3:60});
export const MAX_GAP_MS=3000;
const INT=new Set(['state','batch_id','recipe','heartbeat','filled_units','fault_active','fault_latched']);
const BOOL=new Set(['recipe_locked','batch_complete','permit','ack']);
const META=['run_id','captured_ms','quality','source'];
const KEY_LIST=[...Object.keys(TAG_MAP),...META];
const ID=/^[A-Za-z0-9_-]{1,64}$/;
const UINT32_MAX=4294967295;
const NONNEG=['sim_sec','batch_sec','filled_L','reactor_L','holding_L','waste_L','energy_kWh','rpm','input_L'];
const GOOD_SOURCE=new Set(['PLC_BRIDGE','SYNTHETIC_FIXTURE']);

function record(v){return v!==null && typeof v==='object' && !Array.isArray(v);}
function sameKeys(v,expected){return Object.keys(v).length===expected.length&&expected.every(k=>Object.hasOwn(v,k));}
function reject(message){throw new TypeError(message);}
function unsigned(n){return Number.isSafeInteger(n)&&n>=0;}
function clone(v){return Object.freeze({...v});}
function fingerprint(s){return JSON.stringify(KEY_LIST.map(k=>s[k]));}

export function normalizeSnapshot(input){
  if(!record(input))reject('Snapshot must be an object');
  if(Object.hasOwn(input,'tags')){
    if(!record(input.tags)||!sameKeys(input,[...META,'tags']))reject('Invalid snapshot envelope');
    const flat=Object.fromEntries(META.map(k=>[k,input[k]]));
    for(const [key,qualified] of Object.entries(TAG_MAP)){
      if(!Object.hasOwn(input.tags,qualified))reject('Missing required PLC tag: '+qualified);
      flat[key]=input.tags[qualified];
    }
    return flat;
  }
  if(!sameKeys(input,KEY_LIST))reject('Invalid normalized snapshot keys');
  return {...input};
}
export function validateSnapshot(input,{expectedRunId,expectedSource='PLC_BRIDGE',nowMs=Date.now()}={}){
  if(typeof expectedRunId!=='string'||!ID.test(expectedRunId))reject('Runtime must be explicitly bound');
  if(!GOOD_SOURCE.has(expectedSource))reject('Invalid expected source');
  if(!unsigned(nowMs))reject('Invalid local time');
  const s=normalizeSnapshot(input);
  if(s.run_id!==expectedRunId)reject('Wrong runtime identity');
  if(s.source!==expectedSource)reject('Source mismatch');
  if(s.quality!=='GOOD')reject('Snapshot is not GOOD');
  if(!unsigned(s.captured_ms))reject('Invalid capture timestamp');
  if(s.captured_ms>nowMs+500)reject('Future-dated snapshot');
  if(nowMs-s.captured_ms>MAX_GAP_MS)reject('Expired snapshot');
  for(const k of Object.keys(TAG_MAP)){
    if(INT.has(k)){if(!unsigned(s[k]))reject('Invalid integer: '+k);}
    else if(BOOL.has(k)){if(typeof s[k]!=='boolean')reject('Invalid boolean: '+k);}
    else if(typeof s[k]!=='number'||!Number.isFinite(s[k]))reject('Invalid numeric: '+k);
  }
  if(!Object.hasOwn(STATES,s.state)||![0,1,2,3].includes(s.recipe))reject('Unknown state or recipe');
  for(const k of NONNEG)if(s[k]<0)reject('Negative process value: '+k);
  if(s.filled_units>120||s.heartbeat>UINT32_MAX||s.fault_active>UINT32_MAX||s.fault_latched>UINT32_MAX)reject('Out of approved range');
  // Capacities sourced from FB_VirtualPlant implementation, not invented display parameters.
  if(s.reactor_L>800.001||s.holding_L>1000.001||s.rpm>600.001)reject('Tank volume or RPM outside PLC model bounds');
  return clone(s);
}

export const STATIONS=Object.freeze([
  Object.freeze({id:'RAW-A',name:'Raw A schematic supply',tags:[TAG_MAP.state,TAG_MAP.permit]}),
  Object.freeze({id:'RAW-B',name:'Raw B schematic supply',tags:[TAG_MAP.state,TAG_MAP.permit]}),
  Object.freeze({id:'R-101',name:'Virtual reactor / agitation',tags:[TAG_MAP.reactor_L,TAG_MAP.temp_C,TAG_MAP.rpm]}),
  Object.freeze({id:'H-102',name:'Virtual holding vessel',tags:[TAG_MAP.holding_L]}),
  Object.freeze({id:'F-201',name:'Virtual filling station',tags:[TAG_MAP.filled_units,TAG_MAP.filled_L]}),
  Object.freeze({id:'QA-301',name:'Demo QA station',tags:[]}),
  Object.freeze({id:'WH-401',name:'Demo stock location',tags:[]}),
  Object.freeze({id:'DS-501',name:'Fictional dispatch staging',tags:[]})
]);
// Positions/rates are schematic visuals only, never sensor feedback or plant geometry.
export function deriveView(s){
  const healthy=!s.fault_active&&!s.fault_latched&&![900,990].includes(s.state);
  const pathEnabled=s.permit&&healthy&&s.recipe_locked;
  const recipeVolume=DEMO_RECIPE_L[s.recipe]??null;
  // Graphic liquid level uses DEMO RECIPE scale solely for visual readability.
  // Both true nominal fill fraction and visual scale are separately exposed.
  const fill=n=>recipeVolume===null?null:Math.min(1,n/recipeVolume);
  return Object.freeze({
    snapshot:s,
    stateName:STATES[s.state],
    sourceLabel:s.source==='PLC_BRIDGE'?'Bridge-labelled observation · verify origin separately':'SYNTHETIC_FIXTURE · NOT LIVE',
    reactorFractionNominal:s.reactor_L/800,
    holdingFractionNominal:s.holding_L/1000,
    reactorGraphicFraction:fill(s.reactor_L),
    holdingGraphicFraction:fill(s.holding_L),
    graphicScaleL:recipeVolume,
    flow:Object.freeze({
      rawA:pathEnabled&&s.state===20,
      rawB:pathEnabled&&s.state===30,
      transfer:pathEnabled&&s.state===80,
      fill:pathEnabled&&s.state===90,
      clean:pathEnabled&&s.state===100
    }),
    // Observed state/permissive indicates commanded stage, not verified valve/pump feedback.
    agitationObserved:s.rpm>0,
    // Deterministic visual pose derived from the current observed timestamp and RPM. No
    // independent renderer time or integration is used; not an actual shaft-angle reading.
    agitatorPose:(((s.sim_sec%60)*s.rpm/60)%1)*Math.PI*2,
    filledMarkerCount:Math.ceil(s.filled_units/10),
    warning:!healthy,
  });
}
export function validateWarehouse(report,frame,{receiptMs,nowMs=Date.now()}={}){
  if(!unsigned(receiptMs)||!unsigned(nowMs)||receiptMs>nowMs+500||nowMs-receiptMs>MAX_GAP_MS)reject('Warehouse report receipt missing/stale');
  if(!record(report)||report.training_only!==true||report.source_mode!==frame.source||!record(report.batch)||!record(report.metrics))reject('Invalid training ledger report');
  if(report.batch.run_id!==frame.run_id||report.batch.batch_id!==frame.batch_id||report.batch.recipe!==frame.recipe)reject('Warehouse report identity mismatch');
  if(typeof report.report_sha256!=='string'||!(/^[a-f0-9]{64}$/).test(report.report_sha256))reject('Ledger report digest missing');
  let disposition=report.batch.disposition;
  if(!['HOLD','RELEASED','REVIEW_REQUIRED'].includes(disposition))reject('Unknown QA disposition');
  const {available,released_units:released,dispatched}=report.metrics;
  if([available,released,dispatched].some(n=>!unsigned(n)||n>120)||available+dispatched!==released)reject('Inconsistent demo inventory');
  if(disposition==='HOLD'&&released!==0)reject('Held batch cannot have release stock');
  if(disposition==='RELEASED'&&(frame.state!==110||!frame.batch_complete||!frame.recipe_locked||frame.fault_active!==0||frame.fault_latched!==0||released!==frame.filled_units))reject('Released inventory contradicts terminal observation');
  return Object.freeze({known:true,disposition,available,released,dispatched,
    stockMarkers:Math.ceil(available/10),dispatchMarkers:Math.ceil(dispatched/10),receiptMs,
    reportDigest:report.report_sha256});
}
export function createObservationStore({expectedRunId,expectedSource='PLC_BRIDGE',clock=Date.now}={}){
  if(typeof expectedRunId!=='string'||!ID.test(expectedRunId))reject('Explicit runtime binding required');
  if(!GOOD_SOURCE.has(expectedSource))reject('Invalid expected source');
  let frame=null,view=null,warehouse=null,status='WAITING',reason='Awaiting verified-format observation',sig=null;
  const result=()=>Object.freeze({status,reason,frame,view,warehouse,frozen:status!=='FRESH_FORMAT',
    // The client never authenticates source provenance.
    authenticatedOrigin:false,sourceLabel:expectedSource==='PLC_BRIDGE'?'PLC_BRIDGE · format only, origin unverified here':'SYNTHETIC_FIXTURE · NOT LIVE'});
  function freeze(why,next='INVALID'){status=next;reason=why;return result();}
  function accept(input,{nowMs=clock()}={}){
    let s;
    try{s=validateSnapshot(input,{expectedRunId,expectedSource,nowMs});}
    catch(e){return freeze(e.message,/Expired|not GOOD/i.test(e.message)?'STALE_OR_INVALID':'INVALID');}
    const nextSig=fingerprint(s);
    if(frame){
      if(s.heartbeat<frame.heartbeat||s.captured_ms<frame.captured_ms||s.sim_sec<frame.sim_sec||s.batch_id<frame.batch_id)return freeze('Out-of-order observation; explicit runtime rebind needed');
      if(s.heartbeat===frame.heartbeat){
        if(nextSig!==sig)return freeze('Conflicting repeated heartbeat');
        // Duplicate samples cannot heal invalidity or renew timestamp.
        return result();
      }
      if(s.captured_ms<=frame.captured_ms)return freeze('Non-increasing capture timestamp');
      if(s.batch_id!==frame.batch_id||s.recipe!==frame.recipe||s.state!==frame.state||s.fault_active!==frame.fault_active||s.fault_latched!==frame.fault_latched||s.recipe_locked!==frame.recipe_locked||s.filled_units!==frame.filled_units)warehouse=null;
    }
    if(warehouse&&nowMs-warehouse.receiptMs>MAX_GAP_MS)warehouse=null;
    const hadGap=frame&&s.captured_ms-frame.captured_ms>MAX_GAP_MS;
    frame=s;view=deriveView(s);sig=nextSig;status='FRESH_FORMAT';
    reason=hadGap?'Fresh format after gap; continuous evidence not proven':'Fresh-format observed snapshot; origin requires integration check';
    return result();
  }
  function tick(nowMs=clock()){
    if(frame&&status==='FRESH_FORMAT'&&(!unsigned(nowMs)||nowMs<frame.captured_ms-500||nowMs-frame.captured_ms>MAX_GAP_MS))return freeze('Observation expired; last values frozen','STALE_OR_INVALID');
    if(warehouse&&status==='FRESH_FORMAT'&&nowMs-warehouse.receiptMs>MAX_GAP_MS)warehouse=null;
    return result();
  }
  function setWarehouse(report,options={}){
    const nowMs=options.nowMs??clock();
    tick(nowMs);
    if(status!=='FRESH_FORMAT')return result(); // preserve last positions while process stale
    try{warehouse=validateWarehouse(report,frame,{...options,nowMs});}
    catch(_){warehouse=null;}
    return result();
  }
  return Object.freeze({accept,tick,setWarehouse,get:result});
}
