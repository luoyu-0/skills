"use strict";
const data = JSON.parse(document.getElementById("data").textContent);
const layers = {foundation:"基础知识",modules:"业务与模块",flows:"流程与协作",design:"架构与设计"};
const statusNames = {confirmed:"已确认",inferred:"推断",unverified:"待确认"};
const conventions = {documented:"文档明确的规范",enforced:"工具落实的规则",observed:"代码中观察到的惯例"};
const index = new Map();
for (const group of ["modules","topics","flows","designs","evidence"]) {
  for (const item of data[group]) index.set(item.id, {...item, group});
}
const main = document.getElementById("main");
function element(tag, text, cls) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (cls) el.className = cls;
  return el;
}
function link(id, title) {
  const a = element("a", title);
  a.href = "#" + id;
  return a;
}
function heading(title, level = 2, root = main) { root.append(element("h" + level, title)); }
function paragraph(text, cls) { main.append(element("p", text, cls)); }
function badge(status) {return element("span", statusNames[status], "badge " + status);}
function references(ids, root = main) {
  if (!ids.length) return;
  const box = element("div", undefined, "evidence-links");
  box.append(element("span", "代码依据"));
  for (const id of ids) box.append(link(id, index.get(id).path));
  root.append(box);
}
function rows(items, root = main) {
  if (!items.length) {root.append(element("p", "此部分尚未覆盖，详见覆盖说明。", "empty")); return;}
  const ul = element("ul", undefined, "rows");
  for (const item of items) {
    const li = element("li");
    li.append(link(item.id, item.title || item.path || item.id));
    if (item.status) li.append(document.createTextNode(" "), badge(item.status));
    if (item.summary) li.append(element("p", item.summary));
    ul.append(li);
  }
  root.append(ul);
}
function section(title, text) { heading(title); paragraph(text); }
function svg(tag, attrs = {}, text) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key,value] of Object.entries(attrs)) el.setAttribute(key, value);
  if (text !== undefined) el.textContent = text;
  return el;
}
function graph(nodes, edges, sequence = false) {
  const width = sequence ? Math.max(640, nodes.length * 190) : 650;
  const height = sequence ? Math.max(160, edges.length * 86 + 120) : Math.max(150, nodes.length * 100 + 20);
  const frame = element("div", undefined, "graph");
  frame.tabIndex = 0;
  frame.setAttribute("aria-label", "可滚动关系图；下方附文字关系与依据");
  const drawing = svg("svg", {width, height, viewBox:"0 0 " + width + " " + height, role:"img", "aria-label":sequence ? "消息时序图" : "模块或流程关系图"});
  const defs = svg("defs");
  const marker = svg("marker", {id:"arrow",viewBox:"0 0 10 10",refX:9,refY:5,markerWidth:7,markerHeight:7,orient:"auto-start-reverse"});
  marker.append(svg("path",{d:"M 0 0 L 10 5 L 0 10 z",style:"fill:#648976;stroke:none"})); defs.append(marker); drawing.append(defs);
  const positions = new Map(nodes.map((n,i)=>[n.id, sequence ? {x:95+i*190,y:26} : {x:160,y:40+i*100}]));
  if (sequence) for (const p of positions.values()) drawing.append(svg("line",{x1:p.x,x2:p.x,y1:50,y2:height-10,"stroke-dasharray":"4 5"}));
  edges.forEach((edge,i)=>{
    const a=positions.get(edge.from), b=positions.get(edge.to);
    let path, tx, ty;
    if (sequence) {
      const y=95+i*86;
      path=a.x===b.x ? "M "+a.x+" "+y+" h 50 v 25 h -50" : "M "+a.x+" "+y+" L "+b.x+" "+y;
      tx=(a.x+b.x)/2; ty=y-12;
    } else {
      const bend=340+(i%4)*60;
      path="M 300 "+a.y+" C "+bend+" "+a.y+" "+bend+" "+b.y+" 300 "+b.y;
      if (edge.from===edge.to) path="M 300 "+a.y+" C 420 "+(a.y-45)+" 420 "+(a.y+45)+" 300 "+(a.y+12);
      tx=bend+5; ty=(a.y+b.y)/2;
    }
    drawing.append(svg("path",{d:path,"marker-end":"url(#arrow)",class:edge.status==="confirmed"?"":"uncertain"}));
    drawing.append(svg("text",{x:tx,y:ty,"text-anchor":sequence?"middle":"start"},String(i+1)));
  });
  for (const node of nodes) {
    const p=positions.get(node.id), w=sequence?170:280;
    const target=node.module_id || (index.has(node.id)?node.id:null);
    const group=svg(target?"a":"g", target ? {href:"#"+target} : {});
    group.append(svg("rect",{x:p.x-w/2,y:p.y-22,width:w,height:44,rx:5}));
    const text=svg("text",{x:p.x,y:p.y+5,"text-anchor":"middle"},node.label.length>18?node.label.slice(0,17)+"…":node.label);
    group.append(text,svg("title",{},node.label)); drawing.append(group);
  }
  frame.append(drawing); main.append(frame);
  const list=element("ol");
  const labels=new Map(nodes.map(n=>[n.id,n.label]));
  for (const edge of edges) {
    const li=element("li",labels.get(edge.from)+" → "+labels.get(edge.to)+"："+edge.label+" ");
    li.append(badge(edge.status)); references(edge.evidence_ids,li); list.append(li);
  }
  main.append(list);
}
function itemsFor(layer, moduleId) {
  let items=data.topics.filter(x=>x.layer===layer);
  if (layer==="flows") items=items.concat(data.flows);
  if (layer==="design") items=items.concat(data.designs);
  return moduleId ? items.filter(x=>x.module_ids.includes(moduleId)) : items;
}
function coverage() {
  section("已覆盖",data.coverage.included.join("\n") || "未声明");
  section("未覆盖与排除",data.coverage.excluded.join("\n") || "未声明");
  heading("待确认问题");
  paragraph(data.questions.join("\n") || "本次未记录待确认问题。");
  heading("各模块的知识层覆盖");
  for (const mod of data.modules) {
    const missing=Object.keys(layers).filter(layer=>!itemsFor(layer,mod.id).length);
    paragraph(mod.title+"："+(missing.length?"未覆盖 "+missing.map(x=>layers[x]).join("、"):"四层均有内容"));
  }
  const detail=element("details");
  detail.append(element("summary","查看分析时的工作区状态"),element("pre",data.repository.snapshot.worktree || "无未提交改动或未启用 Git"));
  main.append(detail);
  paragraph("这是生成时的快照。重新运行 check 命令可检查代码是否变化；页面不会后台监控仓库。","note");
}
function render() {
  let id;
  try {id=decodeURIComponent(location.hash.slice(1)) || "home";} catch {id="invalid";}
  main.replaceChildren();
  const crumb=element("div",undefined,"crumb"); crumb.append(link("home","项目总览"));
  if(id!=="home") crumb.append(element("span","/"),element("span",index.get(id)?.title || layers[id.replace("layer-","")] || (id==="coverage"?"覆盖与版本":"代码证据")));
  main.append(crumb);
  if(id==="home") {
    heading(data.repository.name,1); paragraph(data.repository.summary,"lead");
    paragraph("分析于 "+data.repository.snapshot.captured_at+" · "+(data.repository.snapshot.commit?.slice(0,10)||"无 Git 提交"),"meta");
    const tabs=element("div",undefined,"layers");
    Object.entries(layers).forEach(([key,title],i)=>{const a=link("layer-"+key,"");a.append(element("small","学习层次 "+(i+1)),element("strong",title));tabs.append(a);}); main.append(tabs);
    heading("项目模块地图"); paragraph("点击节点进入模块，沿着关系查看职责与协作。虚线表示推断或待确认关系。","meta");
    graph(data.modules.map(m=>({id:m.id,label:m.title})),data.relations);
    rows(data.modules);
    heading("推荐阅读路线"); rows(data.reading_order.map(x=>index.get(x)));
    heading("分析范围"); paragraph(data.coverage.included.join("；"));main.append(link("coverage","查看排除项、待确认问题与快照"));
  } else if(id==="coverage") {heading("覆盖与版本",1);coverage();}
  else if(id.startsWith("layer-") && layers[id.slice(6)]) {heading(layers[id.slice(6)],1);rows(itemsFor(id.slice(6)));}
  else if(index.has(id)) {
    const obj=index.get(id);
    heading(obj.title || obj.path,1);
    if(obj.status) main.append(badge(obj.status));
    if(obj.module_ids) {const related=element("div",undefined,"evidence-links");for(const m of obj.module_ids)related.append(link(m,index.get(m).title));main.append(related);}
    if(obj.group==="modules") {
      paragraph(obj.summary,"lead"); heading("代码入口");
      for(const path of obj.entrypoints) main.append(element("p",path,"meta"));
      for(const [key,title] of Object.entries(layers)){heading(title);rows(itemsFor(key,obj.id));}
      const edges=data.relations.filter(e=>e.from===obj.id||e.to===obj.id);
      if(edges.length){heading("上下游关系");const ids=new Set(edges.flatMap(e=>[e.from,e.to]));graph(data.modules.filter(m=>ids.has(m.id)).map(m=>({id:m.id,label:m.title})),edges);}
    } else if(obj.group==="topics") {
      if(obj.convention) paragraph(conventions[obj.convention],"note");
      paragraph(obj.body);
    } else if(obj.group==="flows") {paragraph(obj.summary,"lead");graph(obj.nodes,obj.edges,obj.kind==="sequence");}
    else if(obj.group==="designs") {
      for(const [key,title] of Object.entries({problem:"问题与背景",implementation:"实现与证据",idea:"设计思想与角色映射",benefits:"收益",costs:"代价",boundaries:"适用边界"}))section(title,obj[key]);
      heading("学习路径与思考");const ul=element("ol");for(const step of obj.learning)ul.append(element("li",step));main.append(ul);
    } else if(obj.group==="evidence") {
      paragraph(obj.path+(obj.start_line?":"+obj.start_line+(obj.end_line?"–"+obj.end_line:""):"")+" "+(obj.symbol||""),"meta");
      if(obj.excerpt)main.append(element("pre",obj.excerpt));
      else paragraph("此证据未附摘录，请按上面的仓库相对路径与行号或符号查阅。","note");
      paragraph("证据对应分析快照，不会自动随当前代码更新。","meta");
    }
    if(obj.evidence_ids)references(obj.evidence_ids);
  } else {heading("未找到这个学习条目",1);paragraph("链接可能来自其他快照，请返回总览重新选择。");main.append(link("home","返回总览"));}
  const footer=element("footer","资料来自静态分析与已记录的验证。推断和待确认项已标注；模式识别不等于质量认证。");
  main.append(footer);
  document.title=(main.querySelector("h1")?.textContent || "仓库学习地图")+" · Repo Learner";
  document.querySelectorAll("nav a").forEach(a=>{if(a.hash==="#"+id)a.setAttribute("aria-current","page");else a.removeAttribute("aria-current");});
}
const nav=document.getElementById("navigation");nav.append(link("home","项目总览"));
nav.append(element("h2","按知识层次学习"));
for(const [key,title] of Object.entries(layers))nav.append(link("layer-"+key,title));
nav.append(element("h2","按项目模块探索"));
for(const mod of data.modules)nav.append(link(mod.id,mod.title));
nav.append(link("coverage","覆盖与版本"));
document.getElementById("search").addEventListener("input",event=>{
  const value=event.target.value.trim().toLocaleLowerCase(), results=document.getElementById("results");results.replaceChildren();
  if(!value)return;
  const found=[...index.values()].filter(x=>JSON.stringify(x).toLocaleLowerCase().includes(value));
  results.append(element("p","找到 "+found.length+" 个条目"));
  for(const obj of found)results.append(link(obj.id,obj.title||obj.path));
});
window.addEventListener("hashchange",()=>{render();main.focus();window.scrollTo(0,0);});
render();
