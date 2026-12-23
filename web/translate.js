// Translate presentation strings only. Preserve input values, paths, identifiers and JSON.
(() => {
  'use strict';
  const {languages,values}=window.auditMessages;
  let code='ko';
  const originals=new WeakMap();
  const attrs=['aria-label','data-col','title','placeholder'];
  const protectedFields='script,style,pre,code,textarea,#language,#folders,.project-name,#title,.job-top strong,.lib-examples button,.lib-options b,.db-row strong,.job-table tbody th';
  const text=key=>values[code]?.[key]??values.en[key]??key;
  function translate(source){
    const key=source.trim();
    if(code==='ko'||!/[가-힣]/.test(key))return source;
    let result;
    if(Object.hasOwn(values.en,key))result=text(key);
    else if(key.startsWith('예) '))result='e.g. '+key.slice(3);
    else if(key.startsWith('＋ '))result='＋ '+text(key.slice(2));
    else{
      const clean=key.replace(/(\d)(?:건|종|개)(?=$|[\s·/)])/gu,'$1');
      result=clean.split(/( · | \/ )/).map(piece=>{
        if(Object.hasOwn(values.en,piece))return text(piece);
        const prefix=piece.match(/^(.+?) (\d[\d.,:/ -]*|v\d.*|[\w.-]+)$/);
        if(prefix&&Object.hasOwn(values.en,prefix[1]))return text(prefix[1])+' '+prefix[2];
        return piece.replace(/[가-힣]+/gu,k=>text(k));
      }).join('');
    }
    return source.replace(key,()=>result);
  }
  function update(node,attr){
    const current=attr?node.getAttribute(attr):node.data;
    if(!current)return;
    let record=originals.get(node);
    const last=record?.[attr];
    const source=last?.rendered===current?last.source:current;
    if(!/[가-힣]/.test(source))return;
    const rendered=translate(source);
    if(!record){record={};originals.set(node,record)}
    record[attr]={source,rendered};
    if(rendered!==current){
      if(attr)node.setAttribute(attr,rendered);
      else node.data=rendered;
    }
  }
  function apply(node){
    if(node.nodeType===Node.TEXT_NODE){
      if(!node.parentElement?.closest(protectedFields))update(node,'');
      return;
    }
    if(node.nodeType!==Node.ELEMENT_NODE||node.closest(protectedFields))return;
    if(node.tagName==='OPTION'&&!node.hasAttribute('value'))node.value=node.textContent;
    for(const key of attrs)if(node.hasAttribute(key))update(node,key);
    for(const child of node.childNodes)apply(child);
  }
  const observer=new MutationObserver(records=>{
    if(code==='ko')return;
    for(const change of records){
      if(change.type==='childList'){
        for(const child of change.addedNodes)apply(child);
      }else if(change.type==='characterData')apply(change.target);
      else if(!change.target.closest(protectedFields))update(change.target,change.attributeName);
    }
  });
  function updateTitle(){
    const brand=document.querySelector('.brand')?.textContent.trim();
    if(!brand)return;
    const heading=document.querySelector('.page:not([hidden]) h1');
    if(heading)document.title=heading.firstChild.textContent.trim()+' | '+brand;
    else if(document.getElementById('data')){
      // Keep the project name verbatim, even for reports saved before the rename.
      const separator=document.title.lastIndexOf(' · ');
      if(separator>=0)document.title=document.title.slice(0,separator)+' · '+brand;
    }
  }
  function setLanguage(next){
    observer.disconnect();
    const previous=code;
    code=Object.hasOwn(languages,next)?next:'ko';
    document.documentElement.lang=code;
    document.documentElement.dir=['ar','fa'].includes(code)?'rtl':'ltr';
    if(previous!=='ko'||code!=='ko')apply(document.body);
    if(code!=='ko')observer.observe(document.body,{subtree:true,childList:true,characterData:true,attributeFilter:attrs});
    updateTitle();
  }
  function setup(initial,save){
    const select=document.getElementById('language');
    for(const [value,label] of Object.entries(languages))select.add(new Option(label,value));
    setLanguage(initial);
    select.value=code;
    select.onchange=async()=>{
      select.disabled=true;
      try{
        const wanted=select.value;
        if(await save(wanted))setLanguage(wanted);
      }finally{select.value=code;select.disabled=false}
    };
  }
  window.auditLocale={setup,updateTitle};
  document.addEventListener('DOMContentLoaded',()=>{
    if(document.getElementById('data')&&!document.getElementById('language'))setLanguage(document.documentElement.lang);
  },{once:true});
})();
