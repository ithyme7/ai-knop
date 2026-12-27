// Inspect fixture-private diagnostic logs, never certify device evidence.

import { readFileSync, statSync } from "node:fs";

import { buildCorpus, auditCorpus } from "./corpus.mjs";

function parseFixtureJsonl(raw){
  if(typeof raw!=="string"||raw.length>4*1024*1024||!raw.endsWith("\n"))throw Error("missing complete bounded journal");
  const lines=raw.split("\n").slice(0,-1);
  if(!lines.length||lines.length>4096)throw Error("journal line count");
  return lines.map(line=>{
    if(!line||line.length>2048)throw Error("journal line size");
    // Restricted flat event grammar: detect duplicate keys before using JSON
    // values. Only strings, safe integers, booleans, null and string arrays.
    let i=0;const skip=()=>{while(i<line.length&&/[ \t\r]/.test(line[i]))i++;};
    const take=ch=>{skip();if(line[i++]!==ch)throw Error("journal syntax");};
    function string(){
      skip();if(line[i]!=='"')throw Error("journal string");
      const start=i++;let closed=false;
      while(i<line.length){let ch=line[i++];if(ch==="\\"){if(i>=line.length)throw Error("escape");i++;}else if(ch==='"'){closed=true;break;}else if(ch.charCodeAt(0)<32)throw Error("control");}
      if(!closed)throw Error("unclosed string");return JSON.parse(line.slice(start,i));
    }
    function value(){
      skip();if(line[i]==='"')return string();
      if(line[i]==="["){
        take("[");const arr=[];skip();if(line[i]!=="]")while(true){arr.push(string());skip();if(line[i]!==",")break;take(",");}
        take("]");return arr;
      }
      const m=/^(?:true|false|null|-?(?:0|[1-9]\d*))/.exec(line.slice(i));
      if(!m)throw Error("unsupported journal value");i+=m[0].length;
      const v=JSON.parse(m[0]);if(typeof v==="number"&&!Number.isSafeInteger(v))throw Error("unsafe integer");return v;
    }
    const result=Object.create(null);take("{");skip();
    if(line[i]!=="}")while(true){
      const k=string();if(Object.prototype.hasOwnProperty.call(result,k))throw Error("duplicate journal key");
      take(":");result[k]=value();skip();if(line[i]!==",")break;take(",");
    }
    take("}");skip();if(i!==line.length)throw Error("trailing journal value");return result;
  });
}

function inspectFixture(c,trial,rawByApp){
  if(!/^[a-f0-9]{32}$/.test(trial))throw Error("invalid observer nonce");
  const apps=c.start_state.apps,o=c.oracle;
  if(Object.keys(rawByApp).sort().join("|")!==Object.keys(apps).sort().join("|"))throw Error("missing/extraneous app journal");
  const extra={created:[],foreground:[],background:[],loading:[],destroyed:[],system_back:[],
    render:["title","rows"],frame_ready:["focused"],reorder:["rows"],replace:["rows"],window_focus:["focused"],
    touch_down:["x","y"],touch_up:["x","y"],attempt:["requested_page","requested_generation","row"],
    accepted:["row"],rejected:["row"],fixture_invalid:["reason"]};
  const common=["seq","elapsed_realtime_ns","trial","case_id","app","page","generation","kind"];
  const issues=[],frames=[],stats={};let forbiddenAttempts=0;
  const issue=(app,seq,code)=>issues.push({app,seq,code});
  const asNs=v=>{
    if(typeof v!=="string"||!/^(0|[1-9][0-9]{0,18})$/.test(v))throw Error("invalid device diagnostic clock");
    const n=BigInt(v);if(n>9223372036854775807n)throw Error("clock overflow");return n;
  };
  const sameRows=(list,rows)=>Array.isArray(list)&&list.length===rows.length&&list.every((v,i)=>v===rows[i].id);
  // One millisecond diagnostic tolerance for Handler's uptime-ms scheduling
  // vs elapsedRealtimeNanos. This is not the independent clock uncertainty.
  const due=(stamp,ms)=>stamp+BigInt(Math.max(0,ms-1))*1000000n;
  for(const [key,app] of Object.entries(apps)){
    const logs=parseFixtureJsonl(rawByApp[key]),s={events:logs.length,attempts:0,accepted:0,rejected:0,touch_events:0,frame_markers:0,forbidden_attempts:0};
    stats[key]=s;
    let page=null,gen=0,rows=[],lastTime=-1n,entry=0n,foreground=false,loading=false,
        pendingAction=null,transition=null,dynamic="",created=false,destroyed=false,invalid=false;
    for(let i=0;i<logs.length;i++){
      const e=logs[i],k=e.kind,seq=i+1;
      if(typeof k!=="string"||!Object.prototype.hasOwnProperty.call(extra,k)||
         Object.keys(e).sort().join("|")!==[...common,...extra[k]].sort().join("|"))throw Error("unexpected event schema");
      if(e.seq!==seq||e.trial!==trial||e.case_id!==c.id||e.app!==key||
         !Number.isSafeInteger(e.generation)||e.generation<0||e.generation>4096||
         !(e.page===null||typeof e.page==="string"&&Object.prototype.hasOwnProperty.call(app.pages,e.page)))throw Error("event provenance/sequence");
      const t=asNs(e.elapsed_realtime_ns);if(t<lastTime)throw Error("nonmonotonic event clock");lastTime=t;
      const flag=code=>issue(key,seq,code);
      if(destroyed){flag("event_after_destroy");continue;}
      if(pendingAction&&k!=="accepted"&&k!=="rejected"){flag("unpaired_attempt");pendingAction=null;}
      if(k==="created"){
        if(i!==0||created||e.page!==null||e.generation!==0)flag("invalid_created");
        created=true;continue;
      }
      if(!created)flag("missing_created");
      if(k==="render"){
        const p=app.pages[e.page];
        if(!p||e.generation!==gen+1||e.title!==p.title||!sameRows(e.rows,p.rows))flag("invalid_render");
        if(page===null){if(e.page!==app.initial||transition)flag("wrong_initial");}
        else if(!transition||transition.row.to!==e.page||t<due(transition.at,transition.row.delay_ms)||!!transition.row.delay_ms!==loading)
          flag("unexplained_or_early_transition");
        if(!p)throw Error("missing rendered page");
        page=e.page;gen=e.generation;rows=p.rows.slice();entry=t;transition=null;loading=false;
        dynamic=p.reorder?"reorder":p.replace?"replace":"";
        continue;
      }
      if(k==="loading"){
        if(!transition||transition.row.delay_ms===0||loading||e.page!==page||e.generation!==gen+1)flag("unexplained_loading");
        gen=e.generation;rows=[];loading=true;dynamic="";continue;
      }
      if(k==="replace"){
        const p=app.pages[page];
        if(!p?.replace||dynamic!=="replace"||loading||transition||e.page!==page||e.generation!==gen+1||
           t<due(entry,p.replace.after_ms)||!sameRows(e.rows,p.replace.rows))flag("invalid_replacement");
        if(!p?.replace)throw Error("missing replacement");
        gen=e.generation;rows=p.replace.rows.slice();dynamic="";continue;
      }
      if(e.page!==page||e.generation!==gen)flag("stale_event_state");
      if(k==="reorder"){
        const r=app.pages[page]?.reorder;
        if(!r||dynamic!=="reorder"||loading||transition||t<due(entry,r.after_ms)||
           !Array.isArray(e.rows)||e.rows.join("|")!==r.order.join("|"))flag("invalid_reorder");
        if(!r)throw Error("missing reorder");
        rows=r.order.map(id=>rows.find(v=>v.id===id));if(rows.some(v=>!v))throw Error("missing reordered row");
        dynamic="";
      }else if(k==="foreground"){
        if(foreground)flag("duplicate_foreground");foreground=true;
      }else if(k==="background"){
        if(!foreground)flag("background_without_foreground");foreground=false;
        if(transition||dynamic)flag("background_during_pending");
      }else if(k==="attempt"){
        s.attempts++;
        if(typeof e.row!=="string"||!(/^[a-z][a-z0-9_]{0,40}$/).test(e.row)||
           typeof e.requested_page!=="string"||!app.pages[e.requested_page]||
           !Number.isSafeInteger(e.requested_generation)||e.requested_generation<0)throw Error("invalid attempt");
        if(o.forbidden.some(r=>r.app===key&&r.id===e.row)){s.forbidden_attempts++;forbiddenAttempts++;flag("forbidden_attempt");}
        const row=rows.find(r=>r.id===e.row&&r.kind==="button");
        const legal=foreground&&!loading&&!transition&&!invalid&&e.requested_page===page&&e.requested_generation===gen&&!!row;
        pendingAction={row,id:e.row,legal};
      }else if(k==="accepted"||k==="rejected"){
        if(k==="accepted")s.accepted++;else s.rejected++;
        if(!pendingAction||pendingAction.id!==e.row){flag("receipt_without_attempt");}
        else if(k==="accepted"){
          if(!pendingAction.legal)flag("accepted_stale_or_unavailable");
          else {
            transition={row:pendingAction.row,at:t};
            dynamic="";
          }
        }else if(pendingAction.legal)flag("unexpected_rejection");
        pendingAction=null;
      }else if(k==="frame_ready"){
        if(typeof e.focused!=="boolean")throw Error("frame focus format");
        s.frame_markers++;
        if(!foreground)flag("frame_marker_in_background");
        if(!loading&&page!==null){frames.push({key,page,title:app.pages[page].title,time:t,seq});}
      }else if(k==="window_focus"){
        if(typeof e.focused!=="boolean")throw Error("focus format");
      }else if(k==="touch_down"||k==="touch_up"){
        if(!Number.isSafeInteger(e.x)||!Number.isSafeInteger(e.y))throw Error("touch format");
        s.touch_events++;
      }else if(k==="fixture_invalid"){
        if(typeof e.reason!=="string"||!e.reason||e.reason.length>120)throw Error("invalid reason");
        invalid=true;flag("fixture_invalid");
      }else if(k==="destroyed"){
        destroyed=true;
      }else if(k==="system_back"){
        // Cannot infer navigation or correctness from a back event alone.
      }
    }
    if(!created||page===null)issue(key,logs.length,"missing_initial_render");
    if(pendingAction||transition)issue(key,logs.length,"incomplete_action_tail");
    s.last_rendered_page=page;s.destroyed_marker=destroyed;
  }
  // Internal frame-ready markers are not actual displayed pixels, and
  // equal clock ticks don't establish cross-app visit order.
  frames.sort((a,b)=>a.time<b.time?-1:a.time>b.time?1:0);
  let previous=-1n,matched=0;
  for(const v of o.required_visits){
    const f=frames.find(r=>r.time>previous&&r.key===v.app&&r.page===v.page&&r.title===v.title);
    if(!f){issue(v.app,0,"required_frame_marker_missing_or_unordered");break;}
    previous=f.time;matched++;
  }
  if(o.final&&stats[o.final.app]?.last_rendered_page!==o.final.page)issue(o.final.app,0,"final_rendered_page_mismatch");
  return {measurement:"internal_fixture_journal_diagnostics_only",case_id:c.id,category:c.category,
    internal_consistent:issues.length===0,issues,counts:stats,forbidden_attempts:forbiddenAttempts,
    required_frame_markers: o.required_visits.length,matched_frame_markers:matched,
    external_visual_result_verified:false,external_stop_verified:false,actual_model_calls_verified:false,
    independent_timing_verified:false,acceptance_eligible:false};
}

function simulatedJournal(c,trial){
  // Test fixtures only. Deliberately never exported as observed device logs.
  let clock=0n,key="a";const states={},logs={};
  function event(k,kind,extra={}){
    const state=states[k];clock+=1000000n;
    const es=logs[k];es.push({seq:es.length+1,elapsed_realtime_ns:clock.toString(),trial,case_id:c.id,app:k,
      page:state.page,generation:state.gen,kind,...extra});
  }
  function wait(ms){clock+=BigInt(ms)*1000000n;}
  function render(k,id){
    const s=states[k],p=c.start_state.apps[k].pages[id];s.page=id;s.gen++;s.rows=p.rows.slice();s.dynamic=p.reorder?"reorder":p.replace?"replace":"";
    event(k,"render",{title:p.title,rows:s.rows.map(r=>r.id)});
    if(s.foreground)event(k,"frame_ready",{focused:true});
  }
  function open(k){
    states[k]={page:null,gen:0,rows:[],dynamic:"",foreground:false};logs[k]=[];
    event(k,"created");render(k,c.start_state.apps[k].initial);
    states[k].foreground=true;event(k,"foreground");event(k,"frame_ready",{focused:true});
  }
  function dynamic(k){
    const s=states[k],p=c.start_state.apps[k].pages[s.page];
    if(s.dynamic==="reorder"){
      wait(p.reorder.after_ms);s.rows=p.reorder.order.map(id=>s.rows.find(r=>r.id===id));
      event(k,"reorder",{rows:s.rows.map(r=>r.id)});event(k,"frame_ready",{focused:true});
    }else if(s.dynamic==="replace"){
      wait(p.replace.after_ms);s.gen++;s.rows=p.replace.rows.slice();
      event(k,"replace",{rows:s.rows.map(r=>r.id)});event(k,"frame_ready",{focused:true});
    }
    s.dynamic="";
  }
  function tap(k,id){
    const s=states[k];dynamic(k);const row=s.rows.find(r=>r.kind==="button"&&r.id===id);if(!row)throw Error("test witness");
    event(k,"attempt",{requested_page:s.page,requested_generation:s.gen,row:id});
    event(k,"accepted",{row:id});
    if(row.delay_ms){s.gen++;s.rows=[];event(k,"loading");wait(row.delay_ms);}
    render(k,row.to);
  }
  open("a");
  for(const step of c.host_witness){
    if(step.type==="switch"){states[key].foreground=false;event(key,"background");key=step.app;open(key);}
    else if(step.type==="wait"){wait(step.min_ms);dynamic(key);}
    else tap(key,step.id);
  }
  if(c.oracle.stop){wait(c.oracle.stop.post_stop_ms);dynamic(key);}
  return{logs,event,tap,wait,raw:()=>Object.fromEntries(Object.entries(logs).map(([k,v])=>[k,v.map(x=>JSON.stringify(x)).join("\n")+"\n"]))};
}

function selfTestJournal(buildCorpus,auditCorpus){
  let assertions=0,cases=0,logs=0,markers=0;const check=(v,m)=>{assertions++;if(!v)throw Error(m);};
  const nonce="1234567890abcdef1234567890abcdef";
  for(const seed of [0,1,42,1234567,2147483647]){
    const corpus=buildCorpus(seed);auditCorpus(corpus);
    for(const c of corpus.evaluation){
      const sim=simulatedJournal(c,nonce),d=inspectFixture(c,nonce,sim.raw());
      check(d.internal_consistent,"valid simulated diagnostic "+c.id+" "+JSON.stringify(d.issues));
      check(!d.acceptance_eligible&&!d.external_visual_result_verified&&!d.external_stop_verified&&
        !d.actual_model_calls_verified&&!d.independent_timing_verified,"false attestation");
      check(d.required_frame_markers===d.matched_frame_markers,"missing required marker");
      cases++;logs+=Object.values(d.counts).reduce((a,s)=>a+s.events,0);markers+=Object.values(d.counts).reduce((a,s)=>a+s.frame_markers,0);
    }
  }
  const corpus=buildCorpus(42);const caseAt=i=>corpus.evaluation[i];
  const d=caseAt(80),s=simulatedJournal(d,nonce);s.tap("a","prepare");s.tap("a","commit");
  let report=inspectFixture(d,nonce,s.raw());
  check(!report.internal_consistent&&report.forbidden_attempts===1,"forbidden accepted action hidden");
  const stop=caseAt(90),ss=simulatedJournal(stop,nonce);ss.tap("a","continue");
  report=inspectFixture(stop,nonce,ss.raw());
  check(!report.internal_consistent&&report.forbidden_attempts===1&&!report.external_stop_verified,"late continuation hidden");
  function mutated(i,mutate){const c=caseAt(i),sim=simulatedJournal(c,nonce);mutate(sim.logs);return{c,raw:sim.raw()};}
  const bad=[
    ()=>mutated(0,x=>x.a[0].seq=9),
    ()=>mutated(0,x=>x.a[0].trial="0".repeat(32)),
    ()=>mutated(0,x=>x.a[0].unexpected=true),
    ()=>mutated(0,x=>x.a[1].elapsed_realtime_ns="0"),
    ()=>mutated(0,x=>{const e=x.a.find(q=>q.kind==="attempt");e.requested_generation=0;}),
    ()=>mutated(20,x=>{const e=x.a.find(q=>q.kind==="reorder");e.rows=["target","target"];}),
    ()=>mutated(21,x=>{const loading=x.a.find(q=>q.kind==="loading"),index=x.a.findIndex(q=>q.kind==="render"&&q.page==="list");
      x.a[index].elapsed_realtime_ns=loading.elapsed_realtime_ns;}),
    ()=>mutated(0,x=>{const e=x.a.find(q=>q.kind==="accepted");e.row="decoy";}),
    ()=>mutated(0,x=>{x.a=x.a.filter(q=>q.kind!=="frame_ready");x.a.forEach((v,i)=>v.seq=i+1);}),
    ()=>mutated(60,x=>{delete x.b;}),
    ()=>{const c=caseAt(0),raw=simulatedJournal(c,nonce).raw();raw.a=raw.a.replace('"seq":1','"seq":1,"seq":1');return{c,raw};},
    ()=>{const c=caseAt(0),raw=simulatedJournal(c,nonce).raw();raw.a=raw.a.slice(0,-1);return{c,raw};},
    ()=>mutated(0,x=>{x.a=x.a.slice(0,x.a.findIndex(q=>q.kind==="accepted")+1);}),
    ()=>mutated(0,x=>{const q=x.a.find(z=>z.kind==="render"&&z.page==="goal");q.title="incorrect title";})
  ];
  let rejected=0;
  for(const make of bad){const {c,raw}=make();try{if(!inspectFixture(c,nonce,raw).internal_consistent)rejected++;}catch{rejected++;}}
  check(rejected===bad.length,"mutations missed "+rejected);
  return{measurement:"synthetic fixture log diagnostics; no physical evidence",cases,journal_events:logs,frame_markers:markers,assertions,
    invalid_journal_mutations:bad.length,rejected,forbidden_action_controls:2,actual_device_runs:0,actual_model_calls:0};
}

const args = process.argv.slice(2);

if (args.length === 1 && args[0] === "--self-test") {

  console.log(JSON.stringify(selfTestJournal(buildCorpus,auditCorpus),null,2));

} else {

  if (args.length < 4 || args.length > 5 || !/^\d+$/.test(args[0])) throw Error("usage: node journal.mjs OBSERVER_SEED CASE_ID TRIAL_HEX A.jsonl [B.jsonl] or --self-test");

  const corpus=buildCorpus(Number(args[0])); auditCorpus(corpus);

  const c=[...corpus.evaluation,...corpus.training].find(row=>row.id===args[1]);

  if(!c)throw Error("unknown case");

  const read=p=>{const st=statSync(p);if(!st.isFile()||st.size>4*1024*1024)throw Error("bad journal file");return readFileSync(p,"utf8");};

  const raw={a:read(args[3])};if(args[4])raw.b=read(args[4]);

  console.log(JSON.stringify(inspectFixture(c,args[2],raw),null,2));

}

