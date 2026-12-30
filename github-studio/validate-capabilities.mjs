import {readFile} from "node:fs/promises";
const data=JSON.parse(await readFile(new URL("./capabilities.json",import.meta.url),"utf8"));
const errors=[],mods=data.modules||[],items=mods.flatMap(m=>m.capabilities||[]),ids=items.map(x=>x.id);
if(data.schema!=="sam.github-studio.capabilities.v1") errors.push("wrong schema");
if(mods.length!==20) errors.push("expected 20 modules");
if(data.total!==500||items.length!==500) errors.push("expected exactly 500 capabilities");
if(new Set(ids).size!==ids.length) errors.push("duplicate capability ids");
for(const mod of mods){
  if(!mod.id||!mod.title||!mod.summary) errors.push("incomplete module metadata");
  if((mod.capabilities||[]).length!==25) errors.push(mod.id+" must contain 25 functions");
  for(const item of mod.capabilities||[]){
    if(!item.id||!item.title||!item.description) errors.push("incomplete capability "+item.id);
    if(!["available","proposed"].includes(item.status)) errors.push("invalid status "+item.id);
  }
}
if(errors.length){for(const error of errors) console.error("FAIL "+error);process.exitCode=1;}
else console.log("PASS: 20 modules, 500 unique capabilities, "+items.filter(x=>x.status==="available").length+" current Studio workflows.");