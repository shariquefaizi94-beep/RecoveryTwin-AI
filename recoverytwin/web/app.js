"use strict";
const $ = id => document.getElementById(id);
const ui = { live:false, demos:[], incidents:[], current:null, plan:null, sequence:0, busy:false };
const nice = n => new Intl.NumberFormat("en-US").format(n);
function node(tag, text, cls) {
  const el=document.createElement(tag);
  if(text!==undefined) el.textContent=text;
  if(cls) el.className=cls;
  return el;
}
async function request(path, body) {
  const options=body===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)};
  const r=await fetch(path,options);
  if(!r.ok) throw new Error("Request rejected ("+r.status+")");
  return r.json();
}
function renderScenarios(){
  $("scenarios").replaceChildren(...ui.incidents.map(i=>{
    const b=node("button"); b.type="button"; b.disabled=ui.busy; b.setAttribute("aria-pressed",String(ui.current?.incident.id===i.id));
    b.append(node("strong",i.title),node("span",i.symptom)); b.addEventListener("click",()=>loadScenario(i.id));return b;
  }));
}
async function loadScenario(id){
  const seq=++ui.sequence;ui.busy=true; $("execute").disabled=true; $("status").textContent="Evaluating "+id+"…";
  $("execution").textContent="";
  try{
    const r=ui.live?await request("api/evaluations",{incident_id:id}):ui.demos.find(x=>x.incident.id===id);
    if(seq!==ui.sequence)return;
    if(!r)throw new Error("Scenario unavailable");
    ui.current=r;ui.plan=r.plans.find(p=>p.plan.id===r.recommended_plan)||r.plans[0];ui.busy=false;
    $("status").textContent="Evaluation complete · "+r.plans.length+" alternatives · 12 simulated ticks";
    render();
  }catch(err){if(seq===ui.sequence){ui.busy=false;renderScenarios();$("status").textContent=err.message;}}
}
function render(){
  const r=ui.current,p=ui.plan; if(!r||!p)return;
  $("summary").hidden=false; $("incident-title").textContent=r.incident.title;
  $("diagnosis").textContent=r.incident.diagnosis;
  $("recommended").textContent=r.plans.find(x=>x.plan.id===r.recommended_plan)?.plan.title||"No eligible plan";
  renderScenarios();
  $("plans").replaceChildren(...r.plans.map(item=>{
    const b=node("button");b.type="button";b.disabled=ui.busy;b.setAttribute("aria-pressed",String(item.plan.id===p.plan.id));
    const title=node("div",undefined,"plan-title");
    title.append(node("strong",item.plan.title),node("span",item.gate.eligible?"ELIGIBLE":"BLOCKED",item.gate.eligible?"pass-label":"fail-label"));
    b.append(title,node("p",item.plan.description));
    b.addEventListener("click",()=>{ui.plan=item;$("execution").textContent="";render();});return b;
  }));
  const metrics=[["latency_ms","Latency"," ms"],["lag","Queue backlog",""],["connection_pressure_pct","Connection pressure","%"],["dropped","Messages discarded",""]];
  $("metrics").replaceChildren(...metrics.map(([key,label,unit])=>{
    const m=node("div",undefined,"metric");
    m.append(node("small",label),node("strong",nice(p.outcome.final[key])+unit,p.outcome.final[key]<=r.slo[key]?"pass":"fail"),
      node("em","No action: "+nice(r.baseline.final[key])+unit));return m;
  }));
  $("gate").className="gate "+(p.gate.eligible?"pass":"fail");
  $("gate").textContent=p.gate.eligible?"✓ Eligible in the synthetic safety and SLO gate": "Blocked · "+p.gate.reasons.join(" · ").replaceAll("_"," ");
  $("execute").disabled=!ui.live||!p.gate.eligible||ui.busy||Boolean(r.consumed);
  $("execute-note").textContent=ui.live?"One-time local confirmation. Applies only to the synthetic twin.":"Read-only snapshot. Run the local application to test approval and replay protection.";
  $("docs").replaceChildren(...r.knowledge.map(d=>{const el=node("div",undefined,"doc");el.append(node("strong",d.title),node("p",d.text),node("small",d.id));return el;}));
  const completed=r.execution?.plan_id===p.plan.id?r.execution:null;
  $("audit-summary").textContent="TraceProof policy verdict: "+(completed?.audit.status||p.audit_status);
  $("trace").textContent=completed?.trace||p.trace;
  $("hash").textContent="SHA-256: "+(completed?.trace_sha256||p.trace_sha256);
  chart();
}
function svg(tag,attrs,text){
  const el=document.createElementNS("http://www.w3.org/2000/svg",tag);
  Object.entries(attrs).forEach(([k,v])=>el.setAttribute(k,String(v)));
  if(text!==undefined)el.textContent=text;return el;
}
function chart(){
  if(!ui.current||!ui.plan)return;
  const r=ui.current,p=ui.plan,key=$("metric").value, a=r.baseline.timeline,b=p.outcome.timeline,threshold=r.slo[key];
  const limit=Math.max(1,threshold,...a.map(x=>x[key]),...b.map(x=>x[key]))*1.12;
  const x=i=>70+i*(550/12),y=v=>230-(v/limit)*200;
  const s=$("chart");s.replaceChildren();
  for(let i=0;i<5;i++){
    const v=limit*i/4, yy=y(v);
    s.append(svg("line",{x1:70,y1:yy,x2:620,y2:yy,stroke:"#293d52","stroke-width":1}));
    s.append(svg("text",{x:62,y:yy+4,"text-anchor":"end",fill:"#9eb0c4","font-size":12},nice(Math.round(v))));
  }
  for(let i=0;i<=12;i+=3)s.append(svg("text",{x:x(i),y:252,"text-anchor":"middle",fill:"#9eb0c4","font-size":12},i));
  s.append(svg("line",{x1:70,x2:620,y1:y(threshold),y2:y(threshold),stroke:"#8896ac","stroke-width":2,"stroke-dasharray":"6 5"}));
  for(const [data,color] of [[a,"#f2bc75"],[b,"#5ce3cc"]]){
    s.append(svg("polyline",{points:data.map((d,i)=>x(i)+","+y(d[key])).join(" "),fill:"none",stroke:color,"stroke-width":3,"stroke-linejoin":"round"}));
    const final=data.at(-1);s.append(svg("circle",{cx:x(12),cy:y(final[key]),r:4,fill:color}));
  }
  $("chart-desc").textContent="Final "+$("metric").selectedOptions[0].text.toLowerCase()+": no action "+nice(a.at(-1)[key])+" · selected plan "+nice(b.at(-1)[key])+" · SLO maximum "+nice(threshold)+". Synthetic 12-tick model.";
}
$("metric").addEventListener("change",chart);
$("execute").addEventListener("click",async()=>{
  if(ui.busy||!ui.live||!ui.plan?.gate.eligible||ui.current.consumed)return;
  const r=ui.current,plan=ui.plan.plan.id;ui.busy=true;render();
  try{
    const confirmation=await request("api/evaluations/"+r.run_id+"/approve",{plan_id:plan,confirm:true});
    r.consumed=true;
    const result=await request("api/evaluations/"+r.run_id+"/execute",{plan_id:plan,token:confirmation.token});
    r.execution=result;
    if(ui.current===r){$("execution").textContent="✓ Simulated recovery verified. Trace audit "+result.audit.status+". External actions: "+result.external_actions+"."; }
  }catch(err){if(ui.current===r)$("execution").textContent=err.message+"; select a new incident to start again.";}
  finally{if(ui.current===r){ui.busy=false; r.consumed=true; render();}}
});
async function init(){
  try{
    const h=await request("api/health");
    if(h.mode!=="synthetic-simulation-only")throw new Error("unexpected API");
    ui.incidents=await request("api/incidents");ui.live=true;$("mode").textContent="LOCAL API · SIMULATION";$("mode").className="chip live";
  }catch(_){
    try{ui.demos=await request("assets/demo.json");ui.incidents=ui.demos.map(x=>x.incident);$("mode").textContent="PUBLIC DEMO · READ ONLY";}
    catch(err){$("status").textContent="Unable to load demo data. Run the local API.";return;}
  }
  renderScenarios();loadScenario(ui.incidents[0].id);
}
init();
