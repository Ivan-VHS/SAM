const $ = (selector) => document.querySelector(selector);
const REPO = "https://github.com/Ivan-VHS/SAM";
let catalog; let filter = "all"; let query = "";
function safePath(value, allowEmpty) {
  if (typeof value !== "string" || (!allowEmpty && !value) || value.startsWith("/") || value.includes("\\") || (value && value.split("/").some(part => !part || part === "." || part === ".."))) throw new Error("Unsafe repository path in integration catalog");
  return value;
}
function repoUrl(root, path, kind) {
  const full = [root, path].filter(Boolean).join("/").split("/").map(encodeURIComponent).join("/");
  return REPO + "/" + (kind || "blob") + "/main/" + full;
}
function make(tag, className, text) { const node=document.createElement(tag); if(className) node.className=className; if(text!==undefined) node.textContent=text; return node; }
async function copyText(value, button) { try { await navigator.clipboard.writeText(value); const old=button.textContent; button.textContent="COPIED"; window.setTimeout(()=>button.textContent=old,1300); } catch { button.textContent="COPY BLOCKED"; } }
function validate(value) {
  if (!value || value.schema!=="ivhs.sam.integrations.frontend.v1" || value.repository!=="Ivan-VHS/SAM" || !Array.isArray(value.projects)) throw new Error("Unsupported integrations catalog");
  for (const project of value.projects) { safePath(project.root,project.id==="sam"); safePath(project.entry,false); safePath(project.docs,false); if(!Array.isArray(project.features)||!Array.isArray(project.commands)) throw new Error("Invalid project catalog"); for(const feature of project.features) safePath(feature.path,false); }
  if(value.projects.map(project=>project.id).join(",")!=="sam,ynifed,memento") throw new Error("All three product pillars must be present");
  return value;
}
function visibleFeatures(project) { return project.features.filter(feature=>{ const text=[project.name,project.summary,feature.name,feature.detail,feature.path,feature.group].join(" ").toLowerCase(); return (!query||text.includes(query))&&(filter==="all"||filter===project.id||filter===feature.group); }); }
function renderFilters() {
  const root=$("#filters"); root.replaceChildren();
  const options=[["all","ALL PILLARS"],["sam","SAM"],["ynifed","YNIFED"],["memento","MEMENTO"],["policy","POLICY"],["orchestration","ORCHESTRATION"],["archive","ARCHIVE"],["native","NATIVE"],["compiler","COMPILER"],["storage","STORAGE"],["domain","RIFT DOMAIN"],["apps","APPS"],["reaper","REAPER"]];
  for(const option of options){ const button=make("button","filter"+(filter===option[0]?" active":""),option[1]); button.type="button"; button.setAttribute("aria-pressed",String(filter===option[0])); button.addEventListener("click",()=>{filter=option[0];renderFilters();renderProjects();}); root.append(button); }
}
function renderStats() {
  const root=$("#stats"); root.replaceChildren(); const total=catalog.projects.reduce((sum,project)=>sum+project.features.length,0);
  const stats=[[catalog.projects.length,"SYSTEM PILLARS"],[total,"CATALOGUED CAPABILITIES"],[(catalog.integrationMesh&&catalog.integrationMesh.flows.length)||0,"CROSS-PROJECT FLOWS"]];
  for(const stat of stats){const box=make("div","stat");box.append(make("b","",String(stat[0])),make("span","",stat[1]));root.append(box);}
}
function renderProject(project) {
  const section=make("section","project "+project.accent); const head=make("div","project-head"); const identity=make("div","project-identity");
  identity.append(make("p","eyebrow",project.eyebrow),make("h2","",project.name),make("p","summary",project.summary));
  const meta=make("div","project-meta");meta.append(make("span","license",project.license),make("span","state",project.status));
  const actions=make("div","actions"); const source=make("a","action primary","OPEN SOURCE TREE ↗"); source.href=repoUrl(project.root,"","tree");source.target="_blank";source.rel="noopener noreferrer";
  const docs=make("a","action","PROJECT DOCS ↗");docs.href=repoUrl(project.root,project.docs);docs.target="_blank";docs.rel="noopener noreferrer";actions.append(source,docs);head.append(identity,meta,actions);section.append(head);
  const features=visibleFeatures(project);const featureHead=make("div","feature-head");featureHead.append(make("h3","","CAPABILITY MAP"),make("span","count",features.length+" / "+project.features.length+" MODULES"));section.append(featureHead);
  const grid=make("div","feature-grid");for(const feature of features){const card=make("article","feature");const top=make("div","feature-top");top.append(make("span","group",feature.group.toUpperCase()),make("span","dot","●"));card.append(top,make("h4","",feature.name),make("p","",feature.detail));const footer=make("div","feature-footer");footer.append(make("code","",feature.path));const link=make("a","","SOURCE ↗");link.href=repoUrl(project.root,feature.path);link.target="_blank";link.rel="noopener noreferrer";footer.append(link);card.append(footer);grid.append(card);} if(!features.length)grid.append(make("p","empty","Нет совпадений в этом рабочем пространстве."));section.append(grid);
  const run=make("details","runbook");run.append(make("summary","","LOCAL RUNBOOK / COMMANDS"));for(const command of project.commands){const line=make("div","command-line");const code=make("code","",command);const button=make("button","copy","COPY");button.type="button";button.addEventListener("click",()=>copyText(command,button));line.append(code,button);run.append(line);}section.append(run);return section;
}
function renderProjects(){const root=$("#projects");root.replaceChildren();const visible=catalog.projects.filter(project=>filter==="all"||filter===project.id||visibleFeatures(project).length>0);for(const project of visible)root.append(renderProject(project));if(!visible.length)root.append(make("p","empty","Ничего не найдено. Попробуй другой поисковый запрос."));}
function renderMesh(){const mesh=catalog.integrationMesh;if(!mesh||!Array.isArray(mesh.flows))return;$("#meshSubtitle").textContent=mesh.subtitle||"";$("#meshContract").href=repoUrl("",mesh.contract);const root=$("#meshFlows");root.replaceChildren();for(const flow of mesh.flows){const article=make("article","mesh-flow");article.append(make("p","eyebrow",flow.id.toUpperCase()),make("h3","",flow.name));const track=make("ol","mesh-steps");flow.steps.forEach((step,index)=>{const item=make("li","mesh-step");item.append(make("span","mesh-owner",String(index+1).padStart(2,"0")+" / "+step.owner),make("p","",step.action));track.append(item);});article.append(track);root.append(article);}}
async function start(){try{const response=await fetch("./catalog.json",{cache:"no-store",headers:{Accept:"application/json"}});if(!response.ok)throw new Error("HTTP "+response.status);catalog=validate(await response.json());renderStats();renderFilters();renderProjects();renderMesh();$("#search").addEventListener("input",event=>{query=event.target.value.trim().toLowerCase();renderProjects();});document.addEventListener("keydown",event=>{if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==="k"){event.preventDefault();$("#search").focus();}if(event.key==="/"&&document.activeElement!==$("#search")){event.preventDefault();$("#search").focus();}if(event.key==="Escape"){$("#search").value="";query="";renderProjects();}});}catch(error){$("#projects").append(make("p","error","Integration catalogue could not be loaded: "+error.message));}}
start();
