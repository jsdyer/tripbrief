import {matchingYears, compare, challenge} from './passport-model.mjs';

const $=id=>document.getElementById('passport-'+id);
const node=(tag,text='',className='')=>Object.assign(document.createElement(tag),{textContent:text,className});
const count=v=>v.toLocaleString('en-CA');
const yearLabel=e=>e.year.slice(0,4)+'–'+e.year.slice(-2);
let pending;
export function openPassports(){
  if(!pending) pending=init().catch(()=>{
    $('loading').textContent='The historical list could not load. Use the annual reports below.';
    pending=null;
  });
  return pending;
}
async function init(){
  const response=await fetch('./data/passports.json');
  if(!response.ok)throw new Error();
  const editions=await response.json();
  const year=$('year'),rank=$('rank'),deck=$('deck');
  let selected, revealed=false;
  year.replaceChildren(...editions.map(e=>new Option(yearLabel(e),e.year)));
  const fromLink=new URL(location.href).searchParams.get('report');
  if(editions.some(e=>e.year===fromLink))year.value=fromLink;
  function source(edition){
    const link=node('a',yearLabel(edition)+' report ↗');
    link.href=edition.source+'#'+edition.anchor;
    return link;
  }
  function inspect(name) {
    const figures=matchingYears(editions,selected);
    $('compare').replaceChildren(node('h3',name+' · '+selected.measure));
    if(figures.length===1) $('compare').append(node('p','Only this edition uses this measure. No comparison is available.'));
    const values=figures.map(e=>compare(e,name)?.value);
    const max=Math.max(1,...values.filter(Number.isFinite));
    figures.forEach((e,i)=>{
      const record=node('div','','comparable');
      const bar=node('span','','bar');
      if(values[i]!=null)bar.style.setProperty('--fill',100*values[i]/max+'%');
      record.append(source(e),bar,node('strong',values[i]==null?'Unlisted':count(values[i])));
      $('compare').append(record);
    });
    if(figures.length>1)$('compare').append(node('small','Bars compare this destination only, from zero to its highest listed count. Unlisted means outside that edition’s published list.'));
    for(const b of deck.children)b.setAttribute('aria-pressed',b.dataset.name===name);
  }
  function reveal(guess,focus=true){
    const result=challenge(selected,Number(rank.value),guess);
    const guessed=compare(selected,guess);
    const prefix=guess?(result.correct?'You found it! ':guess+' was #'+guessed.rank+'. '):'';
    $('score').textContent=prefix+result.answers.join(' and ')+' ranked #'+result.rank+' with '+count(result.count)+' in '+yearLabel(selected)+'. Choose a stamp to see the source counts.';
    revealed=true;
    const table=$('rows');
    table.replaceChildren();
    deck.replaceChildren();
    for(const [name,total] of selected.rows){
      const position=compare(selected,name).rank;
      const b=node('button','','visa revealed');
      b.dataset.name=name;
      if(result.answers.includes(name))b.classList.add('solution');
      b.append(node('span','#'+position),node('strong',name),node('small',count(total)));
      b.onclick=()=>inspect(name);
      deck.append(b);
      const tr=node('tr');
      tr.append(node('td',position),node('th',name),node('td',count(total)));
      table.append(tr);
    }
    $('results').hidden=false;
    $('reveal').textContent='Play again';
    inspect(guess||result.answers[0]);
    if(focus)deck.querySelector('[aria-pressed=true]').focus({preventScroll:true});
  }
  function deal(){
    revealed=false;
    $('score').textContent='Pick a destination for spot #'+rank.value+'. The stamps start in alphabetical order.';
    $('results').hidden=true;
    $('source').replaceChildren(source(selected));
    $('reveal').textContent='Reveal the list';
    deck.replaceChildren();
    for(const [name] of [...selected.rows].sort(([a],[b])=>a.localeCompare(b))){
      const b=node('button','','visa');
      b.append(node('span',yearLabel(selected)),node('strong',name),node('small','?'));
      b.onclick=()=>reveal(name);
      deck.append(b);
    }
  }
  function newSheet(){
    selected=editions.find(e=>e.year===year.value);
    $('caption').textContent=selected.caption;
    $('measure').textContent=selected.measure;
    $('metric').textContent=selected.measure+' · top '+selected.rows.length+' · checked '+selected.retrieved;
    $('lost').textContent=count(selected.lost);
    $('stolen').textContent=count(selected.stolen);
    $('limits').textContent=matchingYears(editions,selected).length===1?
      'This table counts passport services. Later reports count passports issued, so we keep these measures separate.':
      'These are passports issued in the lost or stolen passport table. Compare only with editions using that measure.';
    rank.replaceChildren(...selected.rows.map(([,v],i)=>i===0||v!==selected.rows[i-1][1]?new Option('#'+(i+1),i+1):null).filter(Boolean));
    deal();
  }
  year.onchange=()=>{
    newSheet();
    const url=new URL(location.href);
    url.searchParams.set('report',year.value);
    window.history.replaceState(null,'',url);
  };
  rank.onchange=deal;
  $('reveal').onclick=()=>{if(revealed)deal();else reveal('',false);};
  $('shuffle').onclick=()=>{
    const options=[...rank.options].filter(o=>o.value!==rank.value);
    if(options.length)rank.value=options[Math.floor(Math.random()*options.length)].value;
    deal();
  };
  newSheet();
  $('loading').hidden=true;
  $('game').hidden=false;
}
