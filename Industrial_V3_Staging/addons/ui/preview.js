(function(){
 "use strict";
 const ui=SeiytronOpsUI.mount(document.getElementById("ops"));
 const get=id=>document.getElementById(id), text=(v)=>{get("toolbar-status").textContent=v;};
 let timer=null,generation=0;
 const loopback=location.protocol==="http:"&&["127.0.0.1","localhost","[::1]"].includes(location.hostname);
 get("connect").disabled=!loopback;
 function stop(){generation++;if(timer)clearTimeout(timer);timer=null;}
 function clearOptions(){get("batches").replaceChildren(new Option("Latest",""));get("batches").disabled=true;}
 function selectBatches(values){
   if(!Array.isArray(values))return;
   const sel=get("batches"), old=sel.value;sel.replaceChildren(new Option("Latest",""));
   for(const b of values.slice(0,200)) {
     if(!b||typeof b.run_id!=="string"||!/^[A-Za-z0-9_-]{1,64}$/.test(b.run_id)||!Number.isSafeInteger(b.batch_id)||b.batch_id<1)continue;
     const value=b.run_id+"|"+b.batch_id;
     sel.append(new Option(b.run_id+" / Batch "+b.batch_id,value));
   }
   sel.disabled=false;
   if([...sel.options].some(o=>o.value===old))sel.value=old;
 }
 function showFixture(){stop();clearOptions();ui.applyEvidence(SEIYTRON_SYNTHETIC_FIXTURE);text("Explicitly selected synthetic test fixture. No live PLC connection.");}
 get("fixture").addEventListener("click",showFixture);
 get("clear").addEventListener("click",()=>{stop();clearOptions();ui.clear();text("Evidence cleared.");});
 get("file").addEventListener("change",async e=>{
   stop();clearOptions();
   const file=e.target.files[0];if(!file)return;
   try{
     if(file.size>4*1024*1024)throw new Error("JSON exceeds 4 MiB limit");
     const raw=JSON.parse(await file.text());
     let envelope=raw.schema_version===1?raw:SeiytronOpsUI.fromOverview(raw);
     if (!envelope && SeiytronOpsUI.recordValid(raw)) envelope={schema_version:1,report:raw,current:null,samples:[]};
     if(envelope && envelope.current && envelope.current.source==="PLC_BRIDGE") envelope={...envelope,current:{...envelope.current,quality:"STALE"}};
     ui.applyEvidence(envelope);
     text("Local file only; captured data has no independently verified live connection.");
   }catch(err){ui.clear();text("File rejected: "+String(err).slice(0,200));}
   e.target.value="";
 });
 async function poll(g){
   if(g!==generation)return;
   const abort=new AbortController();let cutoff=setTimeout(()=>abort.abort(),2500);
   try{
     const [r,b]=get("batches").value.split("|");
     const query=r?"?run_id="+encodeURIComponent(r)+"&batch_id="+encodeURIComponent(b):"";
     const res=await fetch("/api/overview"+query,{method:"GET",cache:"no-store",credentials:"same-origin",signal:abort.signal,redirect:"error"});
     if(!res.ok)throw Error("HTTP "+res.status);
     const raw=await res.json();if(g!==generation)return;
     const envelope=SeiytronOpsUI.fromOverview(raw);
     if(!envelope)throw Error("Overview contract invalid");
     selectBatches(raw.batches);
     ui.applyEvidence(envelope);
     text(raw.mode==="SYNTHETIC_FIXTURE"?"API is serving synthetic fixture evidence. No live claim.":"Read-only loopback evidence API; native runtime origin still requires the V2 live test.");
   }catch(err){
     if(g!==generation)return;ui.clear();text("Read-only evidence API unavailable; no live state displayed. "+String(err).slice(0,200));
   }finally{
     clearTimeout(cutoff);if(g===generation)timer=setTimeout(()=>poll(g),1000);
   }
 }
 get("connect").addEventListener("click",()=>{if(!loopback)return;stop();ui.clear();text("Requesting read-only loopback evidence...");poll(generation);});
 get("batches").addEventListener("change",()=>{if(!loopback)return;stop();ui.clear();poll(generation);});
 addEventListener("pagehide",()=>{stop();ui.dispose();});
})();
