"use strict";
const $ = id => document.getElementById(id);
function el(tag, text, parent) {
  const node=document.createElement(tag); node.textContent=text; parent.append(node); return node;
}
function render(data) {
  const root=$("results"); root.replaceChildren();
  el("h2", "Nearby inventory ("+data.inventory_count+")",root);
  el("p", data.notice,root);
  if (!data.assessments.length) el("p","No nearby verified/published inventory returned. This is not a claim that no parking exists.",root);
  for(const a of data.assessments) {
    const card=el("article","",root); el("h3",a.name,card);
    el("p",a.status.replaceAll("_"," ")+" · "+a.opening_assessment.replaceAll("_"," "),card);
    if(a.estimated_cost_eur!==null) el("p","Reviewed-rule estimate: €"+a.estimated_cost_eur,card);
    const list=el("ul","",card); for(const reason of a.reasons) el("li",reason,list);
  }
  for(const [title,contexts] of [["Regional guidance",data.external_context],["Internal evidence",data.internal_context]]) {
    el("h2",title,root);
    if(!contexts.length) el("p","No matching attributed context.",root);
    for(const c of contexts) {
      const card=el("article","",root); el("p",c.excerpt,card);
      try {const url=new URL(c.source_url); if(url.protocol==="https:"&&!url.username&&!url.password){let a=el("a",c.authority||c.document_id,card);a.href=url.href;a.target="_blank";a.rel="noopener noreferrer";}}catch{}
      el("p","Reviewed "+c.retrieved_on+" · Context only",card);
    }
  }
}
$("search").addEventListener("submit",async e=>{
  e.preventDefault(); $("submit").disabled=true; $("status").textContent="Searching local evidence…"; $("results").replaceChildren();
  try{
    const body={query:$("query").value,latitude:Number($("latitude").value),longitude:Number($("longitude").value),duration:Number($("duration").value),region:$("region").value||null,arrival:$("arrival").value||null,customer:$("customer").checked};
    const response=await fetch("/ask",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
    const data=await response.json(); if(!response.ok)throw Error(typeof data.detail==="string"?data.detail:"Check the form inputs.");
    render(data);$("status").textContent="Evidence search completed.";
  }catch(error){$("status").textContent=error.message||"Search failed.";}
  finally{$("submit").disabled=false;}
});
