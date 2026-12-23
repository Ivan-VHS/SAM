import {buildRepoPath,isSensitiveFilePath,toBase64,assertRepositoryUploadSize,formatBytes,encodePathForApi} from "./core.mjs";
const API="https://api.github.com",VERSION="2022-11-28";
const state={token:null,user:null,repos:[],repo:null,path:"",files:[],pulse:"pulls",catalog:[],filtered:[],limit:30};
const $=s=>document.querySelector(s),$$=s=>Array.from(document.querySelectorAll(s));
function toast(message,kind){const node=$("#toast");node.textContent=message;node.className="toast show "+(kind||"");clearTimeout(toast.timer);toast.timer=setTimeout(()=>node.className="toast",4200);}
function status(message,kind){$("#uploadStatus").textContent=message;$("#uploadStatus").className="upload-status "+(kind||"");}
function connected(value){
  $("#connectionBadge").textContent=value?"● CONNECTED":"● NOT CONNECTED";$("#connectionBadge").classList.toggle("online",value);
  $("#disconnectButton").hidden=!value;$("#connectCard").hidden=value;$("#connectedStrip").hidden=!value;
  $("#repoSelect").disabled=!value;$("#branchInput").disabled=!value;$("#refreshTree").disabled=!value;$("#refreshPulse").disabled=!value;
  $("#uploadButton").disabled=!value||!state.repo||!state.files.length;
}
async function api(path,options={}){
  if(!state.token) throw new Error("Сначала подключи GitHub.");
  const response=await fetch(API+path,{...options,headers:{Accept:"application/vnd.github+json",Authorization:"Bearer "+state.token,"X-GitHub-Api-Version":VERSION,...(options.headers||{})}});
  const raw=response.status===204?"":await response.text();let data=null;
  if(raw){try{data=JSON.parse(raw);}catch{data={message:raw};}}
  const remaining=response.headers.get("x-ratelimit-remaining");
  if(remaining!==null) $("#rateBudget").textContent=remaining+" / "+(response.headers.get("x-ratelimit-limit")||"—");
  if(!response.ok){const error=new Error(data?.message||("GitHub API error "+response.status));error.status=response.status;throw error;}
  return data;
}
function repoBase(){
  if(!state.repo) throw new Error("Выбери репозиторий.");
  return "/repos/"+encodeURIComponent(state.repo.owner.login)+"/"+encodeURIComponent(state.repo.name);
}
async function loadRepos(){
  const repos=[];
  for(let page=1;page<=5;page++){
    const batch=await api("/user/repos?per_page=100&page="+page+"&sort=updated&affiliation=owner,collaborator,organization");
    repos.push(...batch);if(batch.length<100)break;
  }
  state.repos=repos;$("#repoCount").textContent=String(repos.length).padStart(2,"0");
  const select=$("#repoSelect");select.replaceChildren();
  for(const repo of repos){const option=document.createElement("option");option.value=repo.full_name;option.textContent=repo.full_name+(repo.private?" · private":"");select.append(option);}
  if(!repos.length)return;
  const preferred=repos.find(repo=>repo.full_name==="Ivan-VHS/SAM")||repos[0];select.value=preferred.full_name;chooseRepo(preferred.full_name);
}
async function connect(token){
  state.token=token;
  try{
    state.user=await api("/user");$("#userName").textContent=state.user.name||state.user.login;$("#userLogin").textContent="@"+state.user.login;
    $("#userAvatar").textContent=state.user.login.slice(0,2).toUpperCase();connected(true);await loadRepos();
    toast("GitHub подключён. Репозитории загружены.","success");
  }catch(error){state.token=null;connected(false);throw error;}
}
function chooseRepo(fullName){
  state.repo=state.repos.find(repo=>repo.full_name===fullName)||null;if(!state.repo)return;
  $("#branchInput").value=state.repo.default_branch||"main";state.path="";refreshTree();refreshPulse();
}
function renderBreadcrumbs(){
  const root=$("#breadcrumbs");root.replaceChildren();const home=document.createElement("button");
  home.type="button";home.textContent=state.repo?.name||"root";home.addEventListener("click",()=>{state.path="";refreshTree();});root.append(home);
  let path="";
  for(const part of(state.path?state.path.split("/"):[])){
    const sep=document.createElement("span");sep.textContent="/";path=path?path+"/"+part:part;
    const button=document.createElement("button");button.type="button";button.textContent=part;const target=path;
    button.addEventListener("click",()=>{state.path=target;refreshTree();});root.append(sep,button);
  }
}
function renderTree(items){
  const root=$("#fileList");root.replaceChildren();
  if(!items.length){root.textContent="В этой папке пока нет файлов.";return;}
  items.sort((a,b)=>a.type===b.type?a.name.localeCompare(b.name):a.type==="dir"?-1:1);
  for(const item of items){
    const row=document.createElement("div");row.className="file-row";const glyph=document.createElement("span");glyph.className="file-glyph";glyph.textContent=item.type==="dir"?"▰":"▤";
    const name=document.createElement("b");name.textContent=item.name;const info=document.createElement("small");info.textContent=item.type==="dir"?"DIRECTORY":formatBytes(item.size||0);
    const open=document.createElement("button");open.type="button";open.className="text-button";open.textContent=item.type==="dir"?"Открыть →":"Открыть ↗";
    open.addEventListener("click",()=>{if(item.type==="dir"){state.path=item.path;refreshTree();}else window.open(item.html_url,"_blank","noopener,noreferrer");});
    row.append(glyph,name,info,open);root.append(row);
  }
}
async function refreshTree(){
  if(!state.repo)return;renderBreadcrumbs();$("#browserMessage").textContent="Загрузка "+(state.path||"/")+"…";
  try{
    const branch=$("#branchInput").value.trim()||state.repo.default_branch;
    const url=repoBase()+"/contents"+(state.path?"/"+encodePathForApi(state.path):"")+"?ref="+encodeURIComponent(branch);
    const data=await api(url);renderTree(Array.isArray(data)?data:[data]);$("#browserMessage").textContent="Branch "+branch+" · "+(state.path||"/");
  }catch(error){$("#fileList").textContent=error.message;$("#browserMessage").textContent="Не удалось прочитать дерево.";}
}
function paintQueue(){
  const root=$("#uploadQueue");root.replaceChildren();$("#fileCount").textContent=String(state.files.length).padStart(2,"0");
  $("#uploadButton").disabled=!state.token||!state.repo||!state.files.length;
  if(!state.files.length){const empty=document.createElement("p");empty.className="empty-small";empty.textContent="Очередь пока пуста.";root.append(empty);return;}
  state.files.forEach((file,index)=>{
    const row=document.createElement("div");row.className="upload-file";const detail=document.createElement("div");detail.className="upload-detail";
    const name=document.createElement("b");name.textContent=file.webkitRelativePath||file.name;const size=document.createElement("small");size.textContent=formatBytes(file.size);detail.append(name,size);
    const remove=document.createElement("button");remove.className="text-button";remove.type="button";remove.textContent="×";remove.addEventListener("click",()=>{state.files.splice(index,1);paintQueue();});
    row.append(detail,remove);root.append(row);
  });
}
function addFiles(list){
  const keys=new Set(state.files.map(file=>(file.webkitRelativePath||file.name)+":"+file.size+":"+file.lastModified));
  for(const file of Array.from(list||[])){const key=(file.webkitRelativePath||file.name)+":"+file.size+":"+file.lastModified;if(!keys.has(key)){keys.add(key);state.files.push(file);}}
  paintQueue();
}
function scanTextForSecrets(text){
  return [/github_pat_[A-Za-z0-9_]{20,}/,/\bgh[pousr]_[A-Za-z0-9]{20,}\b/,/-----BEGIN [A-Z ]*PRIVATE KEY-----/,/\bAKIA[0-9A-Z]{16}\b/].some(pattern=>pattern.test(text));
}
async function inspectFile(file,path){
  if(isSensitiveFilePath(path))throw new Error("Заблокировано имя файла, похожее на секрет: "+path);
  if(file.size<=1024*1024&&(file.type.startsWith("text/")||/\.(env|ini|json|ya?ml|toml|cfg|conf|txt|pem|key)$/i.test(file.name))){
    if(scanTextForSecrets(await file.text()))throw new Error("В файле обнаружен токен или приватный ключ: "+file.name);
  }
}
async function existingSha(path){
  try{const file=await api(repoBase()+"/contents/"+encodePathForApi(path)+"?ref="+encodeURIComponent($("#branchInput").value.trim()||state.repo.default_branch));return file.sha||null;}
  catch(error){if(error.status===404)return null;throw error;}
}
async function uploadToRepo(){
  const branch=$("#branchInput").value.trim()||state.repo.default_branch,message=$("#commitMessage").value.trim(),directory=$("#targetDirectory").value.trim();
  if(!branch||!message)throw new Error("Заполни branch и commit message.");
  let done=0;
  for(const file of state.files){
    const path=buildRepoPath(directory,file.webkitRelativePath||file.name);assertRepositoryUploadSize(file.size);await inspectFile(file,path);
    const sha=await existingSha(path);if(sha&&!$("#overwriteExisting").checked)throw new Error(path+" уже существует. Разреши overwrite или измени путь.");
    const content=toBase64(new Uint8Array(await file.arrayBuffer()));
    const body={message,content,branch};if(sha)body.sha=sha;
    await api(repoBase()+"/contents/"+encodePathForApi(path),{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
    done++;status("Загружено "+done+" / "+state.files.length+" · "+path,"success");
  }
  state.files=[];paintQueue();await refreshTree();toast("Файлы отправлены в репозиторий.","success");
}
function releaseAssetUrl(template,name){
  return template.replace(/\{\?name,label\}$/,"").replace(/\{\/name\}$/,"")+"?name="+encodeURIComponent(name);
}
async function uploadReleaseAssets(){
  const tag=$("#releaseTag").value.trim();if(!tag)throw new Error("Укажи release tag.");
  const names=state.files.map(file=>file.name);if(new Set(names).size!==names.length)throw new Error("В Release assets имена должны быть уникальными.");
  const old=await api(repoBase()+"/releases/tags/"+encodeURIComponent(tag)).catch(error=>{if(error.status===404)return null;throw error;});
  if(old)throw new Error("Тег уже занят существующим релизом: "+tag);
  const release=await api(repoBase()+"/releases",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({
    tag_name:tag,target_commitish:$("#branchInput").value.trim()||state.repo.default_branch,name:$("#releaseTitle").value.trim()||tag,body:$("#releaseNotes").value,draft:true,prerelease:false
  })});
  let done=0;
  for(const file of state.files){
    await inspectFile(file,file.name);
    const response=await fetch(releaseAssetUrl(release.upload_url,file.name),{method:"POST",headers:{
      Accept:"application/vnd.github+json",Authorization:"Bearer "+state.token,"X-GitHub-Api-Version":VERSION,"Content-Type":file.type||"application/octet-stream"
    },body:file});
    const raw=await response.text();let data=null;try{data=raw?JSON.parse(raw):null;}catch{data={message:raw};}
    if(!response.ok)throw new Error(data?.message||("Release asset upload error "+response.status));
    done++;status("Draft Release создан · загружено "+done+" / "+state.files.length+" · "+file.name,"success");
  }
  state.files=[];paintQueue();status("Готово. Draft Release: "+release.html_url,"success");toast("Бинарные assets добавлены в черновой релиз.","success");
  window.open(release.html_url,"_blank","noopener,noreferrer");
}
async function startUpload(){
  if(!state.repo||!state.files.length)return;$("#uploadButton").disabled=true;status("Проверка и загрузка…");
  try{if($("#uploadMode").value==="release")await uploadReleaseAssets();else await uploadToRepo();}
  catch(error){status(error.message,"error");toast(error.message,"error");}
  finally{$("#uploadButton").disabled=!state.token||!state.repo||!state.files.length;}
}
function renderPulse(items,type){
  const root=$("#pulseContent");root.replaceChildren();
  if(!items.length){root.textContent="Открытых записей нет.";return;}
  for(const item of items){
    const row=document.createElement("div");row.className="pulse-row";const badge=document.createElement("span");badge.className="pulse-badge";
    badge.textContent=type==="pulls"?(item.draft?"DRAFT":"PR"):(item.conclusion||item.status||"RUN");
    const detail=document.createElement("div");detail.className="pulse-detail";const title=document.createElement("b");
    title.textContent=type==="pulls"?item.title:(item.name||"Workflow run");
    const small=document.createElement("small");small.textContent=type==="pulls"?"#"+item.number+" · "+(item.user?.login||"unknown")+" · "+item.head.ref+" → "+item.base.ref:(item.head_branch||"branch")+" · "+(item.event||"event")+" · "+new Date(item.updated_at).toLocaleString();
    detail.append(title,small);const link=document.createElement("a");link.href=item.html_url;link.target="_blank";link.rel="noopener noreferrer";link.textContent="Открыть ↗";
    row.append(badge,detail,link);root.append(row);
  }
}
async function refreshPulse(){
  if(!state.repo)return;$("#pulseContent").textContent="Загрузка…";
  try{
    if(state.pulse==="pulls")renderPulse(await api(repoBase()+"/pulls?state=open&per_page=20&sort=updated&direction=desc"),"pulls");
    else{const runs=await api(repoBase()+"/actions/runs?per_page=20");renderPulse(runs.workflow_runs||[],"actions");}
  }catch(error){$("#pulseContent").textContent=error.message;}
}
function renderCapabilities(){
  const query=$("#capabilitySearch").value.trim().toLowerCase(),module=$("#moduleFilter").value;
  state.filtered=state.catalog.filter(item=>(module==="all"||item.moduleId===module)&&(!query||(item.title+" "+item.description+" "+item.moduleTitle+" "+item.id).toLowerCase().includes(query)));
  $("#catalogSummary").textContent=state.filtered.length+" функций найдено · "+state.filtered.filter(item=>item.status==="available").length+" доступны в этой версии";
  state.limit=30;paintCapabilities();
}
function paintCapabilities(){
  const root=$("#capabilityGrid");root.replaceChildren();
  for(const item of state.filtered.slice(0,state.limit)){
    const card=document.createElement("article");card.className="capability-card";const head=document.createElement("div");head.className="capability-head";
    const group=document.createElement("span");group.textContent=item.moduleTitle;const stateLabel=document.createElement("i");
    stateLabel.className=item.status;stateLabel.textContent=item.status==="available"?"AVAILABLE":"ROADMAP";head.append(group,stateLabel);
    const title=document.createElement("b");title.textContent=item.title;const summary=document.createElement("p");summary.textContent=item.description;
    const id=document.createElement("small");id.textContent=item.id.toUpperCase();card.append(head,title,summary,id);root.append(card);
  }
  $("#showMoreCapabilities").hidden=state.limit>=state.filtered.length;
}
async function loadCapabilities(){
  const response=await fetch("./capabilities.json",{cache:"no-store"});if(!response.ok)throw new Error("Не удалось загрузить каталог возможностей.");
  const data=await response.json();state.catalog=data.modules.flatMap(module=>module.capabilities.map(item=>({...item,moduleId:module.id,moduleTitle:module.title})));
  const select=$("#moduleFilter");for(const module of data.modules){const option=document.createElement("option");option.value=module.id;option.textContent=module.title;select.append(option);}
  renderCapabilities();
}
$("#connectForm").addEventListener("submit",async event=>{
  event.preventDefault();const token=$("#tokenInput").value.trim();$("#tokenInput").value="";if(!token)return;
  try{await connect(token);}catch(error){toast("GitHub connection failed: "+error.message,"error");}
});
$("#disconnectButton").addEventListener("click",()=>{
  state.token=null;state.user=null;state.repos=[];state.repo=null;state.files=[];$("#repoCount").textContent="—";$("#repoSelect").replaceChildren();
  $("#fileList").textContent="GitHub отключён.";$("#pulseContent").textContent="GitHub отключён.";$("#rateBudget").textContent="—";$("#branchInput").value="main";
  paintQueue();connected(false);toast("GitHub session disconnected.");
});
$("#repoSelect").addEventListener("change",event=>chooseRepo(event.target.value));
$("#branchInput").addEventListener("change",refreshTree);$("#refreshTree").addEventListener("click",refreshTree);$("#refreshPulse").addEventListener("click",refreshPulse);
$("#uploadButton").addEventListener("click",startUpload);$("#clearQueue").addEventListener("click",()=>{state.files=[];paintQueue();});
$("#fileInput").addEventListener("change",event=>{addFiles(event.target.files);event.target.value="";});
$("#folderInput").addEventListener("change",event=>{addFiles(event.target.files);event.target.value="";});
$("#uploadMode").addEventListener("change",event=>{const release=event.target.value==="release";$("#repoUploadFields").hidden=release;$("#releaseUploadFields").hidden=!release;});
$("#dropzone").addEventListener("click",event=>{if(!event.target.closest("label"))$("#fileInput").click();});
$("#dropzone").addEventListener("keydown",event=>{if(event.key==="Enter"||event.key===" "){event.preventDefault();$("#fileInput").click();}});
for(const eventName of ["dragenter","dragover"])$("#dropzone").addEventListener(eventName,event=>{event.preventDefault();$("#dropzone").classList.add("dragging");});
for(const eventName of ["dragleave","drop"])$("#dropzone").addEventListener(eventName,event=>{event.preventDefault();$("#dropzone").classList.remove("dragging");});
$("#dropzone").addEventListener("drop",event=>addFiles(event.dataTransfer.files));
$$("[data-pulse]").forEach(button=>button.addEventListener("click",()=>{state.pulse=button.dataset.pulse;$$("[data-pulse]").forEach(tab=>tab.classList.toggle("active",tab===button));refreshPulse();}));
$("#capabilitySearch").addEventListener("input",renderCapabilities);$("#moduleFilter").addEventListener("change",renderCapabilities);
$("#showMoreCapabilities").addEventListener("click",()=>{state.limit+=30;paintCapabilities();});
connected(false);loadCapabilities().catch(error=>$("#capabilityGrid").textContent=error.message);