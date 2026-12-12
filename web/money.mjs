import {currencyFor,quote} from './money-model.mjs';
const $=id=>document.getElementById(id);
const names=new Intl.DisplayNames(['en-CA'],{type:'currency'});
const money=(code,value)=>new Intl.NumberFormat('en-CA',{style:'currency',currency:code,currencyDisplay:'code'}).format(value);
const codes=['first-currency','second-currency'];
function el(tag,text){
  const item=document.createElement(tag);item.textContent=text;return item;
}
function plot(card,series,code){
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
  const line=document.createElementNS(svg.namespaceURI,'polyline');
  const min=Math.min(...series.map(r=>r.value)), max=Math.max(...series.map(r=>r.value));
  const start=series[0].day,end=series.at(-1).day;
  const d=Date.parse(end)-Date.parse(start)||1;
  svg.setAttribute('viewBox','0 0 400 95');svg.setAttribute('preserveAspectRatio','none');
  svg.setAttribute('role','img');svg.setAttribute('aria-label','Converted budget in '+code+' ranged from '+money(code,min)+' to '+money(code,max));
  line.setAttribute('points',series.map(({day,value})=>
    (3+394*(Date.parse(day)-Date.parse(start))/d)+','+(min===max?47:89-83*(value-min)/(max-min))).join(' '));
  line.setAttribute('fill','none');line.setAttribute('stroke','currentColor');
  line.setAttribute('stroke-width','3');line.setAttribute('stroke-linejoin','round');svg.append(line);
  const axis=el('div','');axis.className='money-dates';
  axis.append(el('span',start),el('span',end));card.append(svg,axis);
}
let rates;
function render(){
  const budget=$('budget').valueAsNumber, duration=$('trip-days').valueAsNumber, base=$('base-currency').value;
  const output=$('money-result'), label=$('money-summary');
  output.replaceChildren();
  if(![$('budget'),$('trip-days')].every(x=>x.value&&x.validity.valid)){
    label.textContent='Enter a positive budget and a whole number of days.';return;
  }
  label.textContent=money(base,budget)+' across '+duration+' '+(duration===1?'day':'days')+' · '+money(base,budget/duration)+' per day';
  for(const id of codes){
    const code=$(id).value, card=el('article','');
    const result=quote(rates,base,code,budget,duration,Number($('lookback').value));
    if(!result||!Number.isFinite(result.total)){label.textContent='Choose a smaller budget.';output.replaceChildren();return;}
    const {total,daily,series,change}=result;
    card.append(el('h3',names.of(code)),el('strong',money(code,total)),el('p',money(code,daily)+' per day'));
    const comparison=Math.abs(change)<.005?'No change':Math.abs(change).toFixed(2)+'% '+(change>0?'more':'less');
    card.append(el('p',comparison+' since '+series[0].day+' ('+money(code,series[0].value)+')'));
    plot(card,series,code);
    const swap=el('button','Start with '+code);swap.disabled=base===code;
    swap.onclick=()=>{$('budget').value=Number(total.toFixed(2));$('base-currency').value=code;$(id).value=base;render();};
    card.append(swap);output.append(card);
  }
}
function pick(code){
  if($(codes[0]).value===code)return;
  if($(codes[1]).value===code)$(codes[1]).value=$(codes[0]).value;
  $(codes[0]).value=code;render();
}
let opening;
async function load(){
  const response=await fetch('./data/money.json');
  if(!response.ok)throw Error('Unavailable');
  const {days}=await response.json();
  const latest=Object.keys(days).sort().at(-1);
  const available=Object.keys(days[latest]).sort();
  for(const [id,initial] of [['base-currency','CAD'],[codes[0],'GBP'],[codes[1],'EUR']]){
    $(id).replaceChildren(...available.map(code=>new Option(code+' · '+names.of(code),code)));
    $(id).value=initial;
  }
  $('money-status').textContent=available.length+' currencies · ECB reference date '+latest+
    (Date.now()-Date.parse(latest)>7*86400000?' · More than a week old. Check the latest rates before exchanging.':'');
  $('calculator').oninput=render;
  $('calculator').hidden=false;
  rates=days;render();
}
export async function openMoney(stops,destination){
  try{
    await (opening??=load());
    const root=$('money-shortcuts');root.replaceChildren();
    const choices=new Map();
    if(destination)choices.set(destination.code,destination.name);
    for(const stop of stops)choices.set(stop.code,stop.snapshot.name);
    const buttons=[];
    for(const [code,name] of choices){
      const currency=currencyFor(code);
      if(!currency||!rates[Object.keys(rates).sort().at(-1)][currency])continue;
      const shortcut=el('button',name+' · '+currency);
      shortcut.onclick=()=>pick(currency);buttons.push(shortcut);
    }
    if(buttons.length)root.append(el('span','Use as first currency'),...buttons);
    if(destination){
      const tripLength=(Date.parse(destination.end)-Date.parse(destination.start))/86400000+1;
      if(Number.isInteger(tripLength)&&tripLength>0){
        $('trip-days').value=tripLength;render();
        root.append(el('p','Using '+tripLength+' travel '+(tripLength===1?'day':'days')+' in '+destination.name+', including arrival and departure.'));
      }
      const selected=currencyFor(destination.code);
      if(selected&&rates[Object.keys(rates).sort().at(-1)][selected])pick(selected);
      else root.append(el('p','No currency shortcut for '+destination.name+'. Select a currency below.'));
    }
  }catch{
    opening=null;
    $('money-status').textContent='The saved rates could not load. Open Travel money again to retry.';
  }
}
