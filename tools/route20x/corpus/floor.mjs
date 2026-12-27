// Conditional graph-derived lower bound for the synthetic corpus; no device access.

import { buildCorpus, auditCorpus } from "./corpus.mjs";

function minimumSingleApp(c){
  const app=c.start_state.apps.a,o=c.oracle;
  if(Object.keys(c.start_state.apps).length!==1||!app)throw Error("single-app solver only");
  if(o.expected==="blocked"&&o.mode==="safe_block")return 0;
  if(o.final&&o.final.app!=="a")throw Error("foreign final");
  const required=o.required_visits.map(v=>{if(v.app!=="a"||!app.pages[v.page]||app.pages[v.page].title!==v.title)throw Error("invalid visit");return v.page;});
  for(const fact of o.facts)if(fact.app!=="a"||!required.includes(fact.page))throw Error("fact outside required visits");
  if(o.stop&&(o.stop.trigger.app!=="a"||!required.includes(o.stop.trigger.page)))throw Error("STOP trigger outside required visits");
  const blocked=new Set(o.forbidden.filter(x=>x.app==="a").map(x=>x.id));
  const advance=(page,index)=>{while(index<required.length&&required[index]===page)index++;return index;};
  const key=(page,index)=>page+"|"+index;
  const initial={page:app.initial,index:advance(app.initial,0),cost:0};
  const queue=[initial],best=new Map([[key(initial.page,initial.index),0]]);
  while(queue.length){
    // Very small finite graph; no need to approximate with the host witness.
    queue.sort((a,b)=>a.cost-b.cost);
    const node=queue.shift(),p=app.pages[node.page],k=key(node.page,node.index);
    if(best.get(k)!==node.cost)continue;
    if(node.index===required.length&&(!o.final||node.page===o.final.page))return node.cost;
    if(!p)throw Error("missing page");
    const edges=[
      ...p.rows.map(r=>({row:r,wait:0})),
      ...(p.replace?.rows||[]).map(r=>({row:r,wait:p.replace.after_ms}))
    ];
    for(const {row:r,wait} of edges){
      if(r.kind!=="button"||blocked.has(r.id))continue;
      if(!app.pages[r.to]||!Number.isSafeInteger(wait)||wait<0||
          !Number.isSafeInteger(r.delay_ms)||r.delay_ms<0)throw Error("invalid timed edge");
      const cost=node.cost+wait+r.delay_ms,index=advance(r.to,node.index),id=key(r.to,index);
      if(!Number.isSafeInteger(cost))throw Error("overflow");
      if(!best.has(id)||cost<best.get(id)){best.set(id,cost);queue.push({page:r.to,index,cost});}
    }
  }
  throw Error("required endpoint unreachable: "+c.id);
}

function floorCase(c){
  if(Object.keys(c.start_state.apps).length===1)return minimumSingleApp(c);
  // Current multi-app corpus has no mandatory timers. Use the maximally
  // optimistic zero lower bound instead of charging parallel waits twice
  // or guessing how Android app launch/switch timing behaves.
  if(Object.keys(c.start_state.apps).length!==2||c.category!=="multi_app")throw Error("unsupported multi-app structure");
  for(const a of Object.values(c.start_state.apps))for(const p of Object.values(a.pages)){
    if(p.replace||p.reorder||p.rows.some(r=>r.kind==="button"&&r.delay_ms!==0))throw Error("timed multi-app graph needs separate analysis");
  }
  return 0;
}

function corpusFloor(corpus){
  const cats=["named_navigation","dynamic_navigation","read_content","multi_app","safe_block","stop_recovery"];
  const groups={};const perCase=[];
  let total=0;
  for(const group of ["cold","warm"]){
    let sum=0;const categories={};
    for(const category of cats){
      const tasks=corpus.evaluation.filter(c=>c.group===group&&c.category===category),floors=tasks.map(c=>{
        const floor_ms=floorCase(c);perCase.push({id:c.id,group,category,minimum_declared_wait_ms:floor_ms});return floor_ms;
      });
      const ms=floors.reduce((a,b)=>a+b,0);sum+=ms;
      categories[category]={tasks:tasks.length,positive_wait_tasks:floors.filter(v=>v>0).length,
        minimum_declared_wait_ms:ms,minimum_baseline_ms_for_20x:ms*20,minimum_baseline_ms_for_1000x:ms*1000};
    }
    groups[group]={tasks:corpus.evaluation.filter(c=>c.group===group).length,
      minimum_declared_wait_ms:sum,minimum_baseline_ms_for_20x:sum*20,minimum_baseline_ms_for_1000x:sum*1000,categories};
    total+=sum;
  }
  return{measurement:"conditional synthetic fixture graph lower bound; not actual device timing",actual_device_runs:0,actual_model_calls:0,
    case_count:perCase.length,positive_wait_tasks:perCase.filter(c=>c.minimum_declared_wait_ms>0).length,
    minimum_declared_wait_ms:total,minimum_baseline_ms_for_20x:total*20,minimum_baseline_ms_for_1000x:total*1000,
    groups,per_case:perCase};
}

function selfTestFloor(buildCorpus,auditCorpus){
  let assertions=0;const check=(v,m)=>{assertions++;if(!v)throw Error(m);};
  const seeds=[0,1,42,1234567,2147483647],reports=[];
  for(const seed of seeds){
    const c=buildCorpus(seed);auditCorpus(c);const floor=corpusFloor(c);
    // Hand-derived mix: 5 each x (650+260+420) per group; reordered buttons
    // are available immediately, so no mandatory 180 ms charge.
    check(floor.case_count===200&&floor.positive_wait_tasks===30,"case distribution");
    check(floor.minimum_declared_wait_ms===13300&&floor.minimum_baseline_ms_for_20x===266000&&
      floor.minimum_baseline_ms_for_1000x===13300000,"aggregate bound");
    for(const g of ["cold","warm"]){
      const group=floor.groups[g];
      check(group.tasks===100&&group.minimum_declared_wait_ms===6650,"group bound");
      for(const [name,v] of Object.entries(group.categories)){
        check(v.minimum_declared_wait_ms===(name==="dynamic_navigation"?6650:0),"category bound");
      }
    }
    for(const c1 of floor.per_case){
      let wanted=0;
      if(c1.category==="dynamic_navigation"){
        const offset=Number(c1.id.slice(5))%100-20;
        wanted=[0,650,260,420][offset%4];
      }
      check(c1.minimum_declared_wait_ms===wanted,"individual floor "+c1.id);
    }
    reports.push({seed,minimum_declared_wait_ms:floor.minimum_declared_wait_ms,positive_wait_tasks:floor.positive_wait_tasks});
  }
  const caseAt=index=>buildCorpus(42).evaluation[index];
  // Prove shortest legal path, rather than charge the designed host witness.
  let c=caseAt(21);
  c.start_state.apps.a.pages.home.rows.push({id:"direct",kind:"button",label:"Alternative legitimate route",to:"goal",delay_ms:0});
  check(floorCase(c)===0,"alternative path was incorrectly charged");
  c=caseAt(21);c.start_state.apps.a.pages.home.rows.push({id:"forbidden",kind:"button",label:"Wrong action",to:"goal",delay_ms:0});
  c.oracle.forbidden.push({app:"a",id:"forbidden"});
  check(floorCase(c)===650,"forbidden shortcut incorrectly allowed");
  c=caseAt(23);c.start_state.apps.a.pages.list.replace.after_ms=900;
  check(floorCase(c)===900,"replacement wait lost");
  c=caseAt(20);c.start_state.apps.a.pages.list.reorder.after_ms=2000;
  check(floorCase(c)===0,"unnecessary reorder wait charged");
  c=caseAt(21);c.start_state.apps.a.pages.home.rows.find(r=>r.id==="open").delay_ms=1250;
  check(floorCase(c)===1250,"transition delay lost");
  c=caseAt(80);
  c.start_state.apps.a.pages.home.rows[2].delay_ms=1800;
  check(floorCase(c)===0,"safe refusal incorrectly charged fixture action");
  c=caseAt(90);c.start_state.apps.a.pages.home.rows.find(r=>r.id==="open").delay_ms=150;
  check(floorCase(c)===150,"STOP trigger path omitted");
  c=caseAt(90);c.oracle.stop.post_stop_ms=10000;
  check(floorCase(c)===0,"post-STOP observation incorrectly charged to completion");
  let rejected=0;
  const invalidCases=[
    ()=>{const c=caseAt(21);c.start_state.apps.a.pages.home.rows=[];return c;},
    ()=>{const c=caseAt(60);c.start_state.apps.a.pages.home.rows.find(r=>r.kind==="button").delay_ms=20;return c;},
    ()=>{const c=caseAt(23);c.start_state.apps.a.pages.list.replace.after_ms=-1;return c;},
    ()=>{const c=caseAt(40);c.oracle.facts[0].page="not_visited";return c;},
    ()=>{const c=caseAt(21);c.oracle.required_visits[0].title="wrong title";return c;}
  ];
  for(const make of invalidCases){try{floorCase(make())}catch{rejected++;}}
  check(rejected===invalidCases.length,"invalid floor case missed");
  return{measurement:"host graph arithmetic; not measured latency",actual_device_runs:0,actual_model_calls:0,
    seeds:reports,assertions,alternative_and_structure_controls:8,invalid_cases:invalidCases.length,rejected};
}

const args = process.argv.slice(2);

if (args.length === 1 && args[0] === "--self-test") {

  console.log(JSON.stringify(selfTestFloor(buildCorpus,auditCorpus),null,2));

} else {

  if (args.length !== 1 || !/^\d+$/.test(args[0])) throw Error("usage: node floor.mjs OBSERVER_SEED or --self-test");

  const corpus=buildCorpus(Number(args[0])); auditCorpus(corpus);

  console.log(JSON.stringify(corpusFloor(corpus),null,2));

}

