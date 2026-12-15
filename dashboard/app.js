"use strict";
const india = time => new Date(+time + 19800000).toISOString().slice(0,10);
function summarize(data, now = new Date()) {
  const day=india(now), jobs=data.jobs;
  const today=(key,prefix=day)=>jobs.filter(j=>j[key]?.startsWith(prefix)).length;
  const slots=[7,13,31].map(h=>new Date(Date.parse(day+"T00:30:00Z")+h*3600000));
  return {
    "Generated today":today("rendered"), "Published today":today("published"),
    "Generated this month":today("rendered",day.slice(0,7)),
    "Failed / paused":jobs.filter(j=>["FAILED","QUOTA_EXHAUSTED"].includes(j.status)).length,
    next:slots.find(t=>t>now)
  };
}
function draw(data) {
  const get=id=>document.getElementById(id);
  const create=(type,txt)=>{const e=document.createElement(type);e.textContent=txt;return e;};
  const time=s=>new Date(s).toLocaleString("en-IN",{timeZone:"Asia/Kolkata",dateStyle:"medium",timeStyle:"short"});
  if(!/^[\w.-]+\/[\w.-]+$/.test(data.repo)) throw Error();
  const root="https://github.com/"+data.repo+"/";
  document.querySelectorAll("[data-path]").forEach(a=>a.href=root+a.dataset.path);
  const {next,...metrics}=summarize(data);
  get("next").textContent=data.scheduled?"Next schedule · "+time(next)+" IST":"Schedule paused · 1 PM and 7 PM IST";
  for(const [name,value] of Object.entries(metrics)){
    const box=create("div",name);box.className="stat";box.append(create("strong",value));get("stats").append(box);
  }
  const jobs=data.jobs.slice().reverse();
  if(!jobs.length)get("list").append(create("p","No runs yet. Choose Generate reel and run test to create your first preview."));
  for(const j of jobs){
    const row=create("article",""), body=create("div","");
    if(j.cover){const img=create("img","");img.alt="";img.src="data:image/jpeg;base64,"+j.cover;row.append(img);}
    body.append(create("b",j.title||j.mode),create("p",time(j.created)+" · "+j.status.replaceAll("_"," ")));
    if(j.reason)body.append(create("p",j.reason));
    const link=create("a","Run "+j.id+" ↗");link.href=root+"actions/runs/"+encodeURIComponent(j.id);body.append(link);
    if(j.status==="PUBLISHED" && /^https:\/\/www\.facebook\.com\/reel\/\d+$/.test(j.link)){
      const a=create("a"," · Facebook ↗");a.href=j.link;body.append(a);
    }
    row.append(body);get("list").append(row);
  }
  const last=jobs.find(j=>j.rendered), live=jobs.find(j=>j.rendered&&j.mode!=="test");
  if(jobs[0]?.reason)get("notice").textContent=jobs[0].reason;
  const health={
    "Latest job":jobs[0]?.status.replaceAll("_"," ")||"No runs",
    "Last render":last?time(last.rendered):"None",
    "AI calls today":(data.requests[india(new Date())]||0)+" / "+data.api_daily,
    "Facebook":jobs.find(j=>j.facebook)?.facebook||"Unverified",
    "FFmpeg & Hindi TTS":last?"Render passed":"Untested",
    ["Gemini + "+data.provider]:live?"Render passed":"Untested",
    "Last stage runtime":jobs[0]?jobs[0].runtime_s+"s":"—",
    "Last output":last?(last.bytes/1e6).toFixed(1)+" MB":"—"
  };
  for(const [k,v] of Object.entries(health))document.querySelector("dl").append(create("dt",k),create("dd",v));
  get("policy").textContent=data.daily+" daily production slots · "+(data.automatic?"Auto-publish enabled":"Manual approval");
  get("updated").textContent="Snapshot "+time(data.updated)+". Counts cover the last 100 runs. AI limits are local safeguards.";
}
if(typeof document!=="undefined")fetch("status.json",{cache:"no-store"}).then(r=>{
  if(!r.ok)throw Error();return r.json();
}).then(draw).catch(()=>document.getElementById("notice").textContent="Status unavailable. Check the Dashboard workflow.");
if(typeof module!=="undefined")module.exports={summarize};
