const test=require("node:test"), assert=require("node:assert/strict");
const {summarize}=require("../dashboard/app.js");
test("load snapshot and roll over in IST",()=>{
 const data=require("../dashboard/status.json");
 const now=new Date("2026-01-15T18:59Z");
 data.jobs=[{rendered:"2026-01-16",published:"2026-01-16"},{status:"FAILED"}];
 const result=summarize(data,now);
 assert.equal(result["Published today"],1);
 assert.equal(result["Failed / paused"],1);
 assert.equal(result.next.toISOString(),"2026-01-16T07:30:00.000Z");
});
