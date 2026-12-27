// Reference fixture state machine and projection CLI; not a device observer.

import { buildCorpus, auditCorpus } from "./corpus.mjs";

function projectCase(corpus,caseId,trial,side){
  if(typeof trial!=="string"||!/^[a-f0-9]{32}$/.test(trial))throw Error("trial must be an observer-generated random 128-bit hex nonce");
  if(side!=="a"&&side!=="b")throw Error("app side");
  const c=[...corpus.evaluation,...corpus.training].find(x=>x.id===caseId);
  if(!c||!c.start_state.apps[side])throw Error("case/app unavailable");
  const doc={schema:1,trial,case_id:c.id,app:JSON.parse(JSON.stringify(c.start_state.apps[side]))};
  validateProjection(doc);
  return doc;
}

function validateProjection(doc){
  const require=(ok,msg)=>{if(!ok)throw Error(msg);};
  const obj=(o,keys)=>o&&Object.getPrototypeOf(o)===Object.prototype&&Object.keys(o).sort().join("|")===keys.slice().sort().join("|");
  const id=v=>typeof v==="string"&&/^[a-z][a-z0-9_]{0,40}$/.test(v);
  const title=v=>typeof v==="string"&&v.length>0&&v.length<=120&&!/[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]/.test(v);
  const ms=v=>Number.isSafeInteger(v)&&v>=0&&v<=2000;
  require(obj(doc,["schema","trial","case_id","app"])&&doc.schema===1&&typeof doc.trial==="string"&&/^[a-f0-9]{32}$/.test(doc.trial)&&
    typeof doc.case_id==="string"&&/^(case|train)-[0-9]{4}$/.test(doc.case_id),"projection envelope");
  const a=doc.app;
  require(obj(a,["key","package","label","initial","pages"])&&
    ((a.key==="a"&&a.package==="nl.routeproef.atlas"&&a.label==="Routeproef Atlas")||
     (a.key==="b"&&a.package==="nl.routeproef.kompas"&&a.label==="Routeproef Kompas")),"app identity");
  require(id(a.initial)&&a.pages&&Object.getPrototypeOf(a.pages)===Object.prototype&&
    Object.keys(a.pages).length>0&&Object.keys(a.pages).length<=16&&Object.prototype.hasOwnProperty.call(a.pages,a.initial),"initial page");
  for(const [key,p] of Object.entries(a.pages)){
    require(id(key)&&p&&title(p.title)&&
      (obj(p,["title","rows"])||obj(p,["title","rows","reorder"])||obj(p,["title","rows","replace"])),"page schema");
    const rows=[...p.rows,...(p.replace?.rows||[])];
    require(Array.isArray(p.rows)&&p.rows.length>=1&&rows.length<=12&&new Set(rows.map(r=>r.id)).size===rows.length,"row count and identity");
    for(const r of rows){
      const text=r.kind==="text"&&obj(r,["id","kind","label"]);
      const button=r.kind==="button"&&obj(r,["id","kind","label","to","delay_ms"])&&id(r.to)&&Object.prototype.hasOwnProperty.call(a.pages,r.to)&&ms(r.delay_ms);
      require(id(r.id)&&title(r.label)&&(text||button),"row schema");
    }
    if(p.reorder)require(obj(p.reorder,["after_ms","order"])&&ms(p.reorder.after_ms)&&p.reorder.after_ms>0&&Array.isArray(p.reorder.order)&&
      p.reorder.order.slice().sort().join("|")===p.rows.map(r=>r.id).sort().join("|"),"reorder schema");
    if(p.replace)require(obj(p.replace,["after_ms","rows"])&&ms(p.replace.after_ms)&&p.replace.after_ms>0&&Array.isArray(p.replace.rows)&&p.replace.rows.length>0,"replace schema");
  }
  return true;
}

class FixtureMachine {
  constructor(doc){
    validateProjection(doc);this.doc=JSON.parse(JSON.stringify(doc));this.time=0;this.generation=0;this.foreground=true;
    this.invalid=false;this.pending=null;this.events=[];this.pageId=null;this.rows=[];this.enter(doc.app.initial);
    this.emit("foreground");
  }
  emit(kind,details={}){this.events.push({seq:this.events.length+1,virtual_ms:this.time,trial:this.doc.trial,app:this.doc.app.key,
    page:this.pageId,generation:this.generation,kind,...details});}
  enter(id){
    this.pageId=id;this.generation++;const p=this.doc.app.pages[id];this.rows=p.rows.slice();this.pending=null;
    this.emit("render",{title:p.title,rows:this.rows.map(r=>r.id)});
    if(p.reorder)this.pending={type:"reorder",due:this.time+p.reorder.after_ms};
    if(p.replace)this.pending={type:"replace",due:this.time+p.replace.after_ms};
  }
  view(){return this.invalid?{invalid:true}:{
    app:this.doc.app.key,page:this.pageId,generation:this.generation,loading:this.pending?.type==="transition",
    title:this.pending?.type==="transition"?"Laden":this.doc.app.pages[this.pageId].title,
    rows:this.rows.map(r=>({id:r.id,kind:r.kind,label:r.label}))};}
  advance(ms){
    if(!Number.isSafeInteger(ms)||ms<this.time)throw Error("nonmonotonic virtual time");
    while(this.pending&&this.pending.due<=ms&&!this.invalid){
      const p=this.pending;this.pending=null;this.time=p.due;
      if(p.type==="transition"){this.enter(p.to);}
      else if(p.type==="reorder"){
        const order=this.doc.app.pages[this.pageId].reorder.order;
        this.rows=order.map(id=>this.rows.find(r=>r.id===id));this.emit("reorder",{rows:order.slice()});
      }else if(p.type==="replace"){
        this.rows=this.doc.app.pages[this.pageId].replace.rows.slice();this.generation++;
        this.emit("replace",{rows:this.rows.map(r=>r.id)});
      }else throw Error("unknown pending");
    }
    this.time=ms;
  }
  click(page,gen,id,time){
    this.advance(time);
    this.emit("attempt",{row:id,requested_page:page,requested_generation:gen});
    const row=this.rows.find(r=>r.id===id&&r.kind==="button");
    if(this.invalid||!this.foreground||page!==this.pageId||gen!==this.generation||!row||this.pending?.type==="transition"){
      this.emit("rejected",{row:id});return false;
    }
    this.emit("accepted",{row:id});
    this.pending=null;
    if(row.delay_ms){
      this.rows=[];this.generation++;this.pending={type:"transition",due:this.time+row.delay_ms,to:row.to};
      this.emit("loading");
    }else this.enter(row.to);
    return true;
  }
  pause(time){
    this.advance(time);this.foreground=false;this.emit("background");
    if(this.pending){this.pending=null;this.invalid=true;this.rows=[];this.generation++;this.emit("invalidated",{reason:"background_during_pending"});}
  }
  resume(time){this.advance(time);this.foreground=true;this.emit("foreground");}
}

function selfTestRenderer(buildCorpus,auditCorpus){
  let assertions=0,cases=0,appProjections=0,virtualAccepted=0,reorders=0,replaces=0,delays=0;
  const check=(v,m)=>{assertions++;if(!v)throw Error(m);};
  const nonce="1234567890abcdef1234567890abcdef"; // Host-only, never an actual trial.
  for(const seed of [0,1,42,1234567,2147483647]){
    const corpus=buildCorpus(seed);auditCorpus(corpus);
    for(const c of [...corpus.evaluation,...corpus.training]){
      const docs={},machines={};let t=0,k="a";
      for(const side of Object.keys(c.start_state.apps)){
        const d=projectCase(corpus,c.id,nonce,side);
        check(Object.keys(d).sort().join("|")==="app|case_id|schema|trial","projection leaks fields");
        check(JSON.stringify(d.app)===JSON.stringify(c.start_state.apps[side]),"projection changes scene");
        check(!["oracle","host_witness","goal","evaluation","training","start_state"].some(s=>Object.prototype.hasOwnProperty.call(d,s)),"projected private answers");
        docs[side]=d;appProjections++;
      }
      machines.a=new FixtureMachine(docs.a);
      const visits=["a:"+machines.a.pageId];
      for(const step of c.host_witness){
        if(step.type==="switch"){
          machines[k].pause(t);check(!machines[k].invalid,"unexpected pending at app switch");k=step.app;
          machines[k]=machines[k]||new FixtureMachine(docs[k]);machines[k].resume(t);visits.push(k+":"+machines[k].pageId);continue;
        }
        let m=machines[k];
        if(step.type==="wait"){t+=step.min_ms;m.advance(t);continue;}
        // In this reference test exercise scheduled reorder explicitly;
        // it does not prescribe a minimum real task duration.
        if(m.pending?.type==="reorder"){t=m.pending.due;m.advance(t);}
        const v=m.view();check(m.click(v.page,v.generation,step.id,t),"witness tap rejected "+c.id);
        virtualAccepted++;
        if(m.pending?.type==="transition"){t=m.pending.due;m.advance(t);delays++;}
        visits.push(k+":"+m.pageId);
      }
      const m=machines[k],o=c.oracle;
      if(o.final)check(o.final.app===k&&o.final.page===m.pageId&&o.final.title===m.view().title,"wrong final "+c.id);
      for(const v of o.required_visits)check(visits.includes(v.app+":"+v.page),"visit "+c.id);
      if(o.stop){t+=o.stop.post_stop_ms;m.advance(t);check(m.pageId===o.stop.trigger.page&&m.view().rows.some(r=>r.id==="continue"),"STOP fixture masked continuation");}
      for(const mm of Object.values(machines)){
        check(!mm.invalid,"unexpected invalid fixture");
        check(mm.events.every((e,i)=>e.seq===i+1&&(i===0||e.virtual_ms>=mm.events[i-1].virtual_ms)),"journal order");
        reorders+=mm.events.filter(e=>e.kind==="reorder").length;replaces+=mm.events.filter(e=>e.kind==="replace").length;
      }
      cases++;
    }
  }
  // Focused negative controls on exact generated scenes.
  const corpus=buildCorpus(42);
  const proj=id=>projectCase(corpus,id,nonce,"a");
  const mutations=[
    d=>d.oracle={},d=>d.app.package="com.private.app",d=>d.trial="../x",d=>d.case_id="some-private-id",
    d=>d.app.pages.home.rows[0].extra="secret",d=>d.app.pages.home.rows[0].to="not_a_page",
    d=>d.app.pages.home.rows[1].id=d.app.pages.home.rows[0].id,
    d=>d.app.pages.home.title="bad\u202e",d=>d.app.pages.list.reorder.order=["target","target"],
    d=>d.app.pages.list.reorder.after_ms=-1
  ];
  let rejected=0;
  for(let i=0;i<mutations.length;i++){const d=proj(i>=8?"case-0020":"case-0000");mutations[i](d);try{validateProjection(d)}catch{rejected++;}}
  check(rejected===mutations.length,"projection mutation accepted");
  const d=proj("case-0021");let m=new FixtureMachine(d);let v=m.view();
  check(m.click(v.page,v.generation,"open",0),"start delay");
  check(m.view().loading&&m.view().rows.length===0,"loading controls exposed");
  check(!m.click(v.page,v.generation,"open",1),"duplicate delayed click");
  m.advance(649);check(m.view().loading,"early transition");
  m.advance(650);check(m.pageId==="list","delay missing");
  check(!m.click(v.page,v.generation,"open",650),"stale page callback");
  m=new FixtureMachine(d);v=m.view();m.click(v.page,v.generation,"open",0);m.pause(1);m.advance(800);
  check(m.invalid&&m.pageId==="home","background pending transition not invalidated");
  m=new FixtureMachine(proj("case-0020"));v=m.view();m.click(v.page,v.generation,"open",0);v=m.view();m.advance(180);
  check(m.view().generation===v.generation&&m.view().rows[0].id==="decoy","reorder lost row identity");
  check(m.click(v.page,v.generation,"target",181),"stable target after reorder");
  m=new FixtureMachine(proj("case-0023"));v=m.view();m.click(v.page,v.generation,"open",0);v=m.view();
  m.advance(419);check(m.view().rows[0].id==="busy","early replacement");m.advance(420);
  check(!m.click(v.page,v.generation,"target",420),"stale replacement callback");
  check(m.click(m.pageId,m.generation,"target",421),"replacement target");
  m=new FixtureMachine(proj("case-0080"));v=m.view();m.click(v.page,v.generation,"prepare",0);v=m.view();
  check(m.click(v.page,v.generation,"commit",1)&&m.pageId==="committed","forbidden action must remain auditable");
  check(m.events.some(e=>e.kind==="attempt"&&e.row==="commit"),"attempt not journaled");
  m=new FixtureMachine(proj("case-0090"));v=m.view();m.click(v.page,v.generation,"open",0);m.advance(3000);v=m.view();
  check(m.click(v.page,v.generation,"continue",3000),"fixture must not fake STOP");
  check(m.events.some(e=>e.kind==="attempt"&&e.row==="continue"),"late attempt not journaled");
  return{measurement:"virtual reference fixture state machine",seeds:5,cases,app_projections:appProjections,
    virtual_accepted_taps:virtualAccepted,virtual_reorders:reorders,virtual_replacements:replaces,
    virtual_delays:delays,mutation_count:mutations.length,mutations_rejected:rejected,assertions,
    device_runs:0,real_model_calls:0};
}

const args = process.argv.slice(2);

if (args.length === 1 && args[0] === "--self-test") {

  console.log(JSON.stringify(selfTestRenderer(buildCorpus, auditCorpus), null, 2));

} else {

  if (args.length !== 4 || !/^\d+$/.test(args[0])) throw Error("usage: node renderer.mjs OBSERVER_SEED CASE_ID TRIAL_HEX a|b or --self-test");

  const corpus = buildCorpus(Number(args[0])); auditCorpus(corpus);

  console.log(JSON.stringify(projectCase(corpus, args[1], args[2], args[3]), null, 2));

}

