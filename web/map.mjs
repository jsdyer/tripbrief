// Coordinates are in the bundled 1080 × 540 equirectangular drawing.
export const views={
  World:[540,270,1], 'North America':[249,122,2.8], Caribbean:[343,213,10],
  'South America':[360,333,2.3], Europe:[579,119,5], Mediterranean:[586,165,6],
  Africa:[598,267,2.1], 'Middle East':[681,184,5], Asia:[840,164,2],
  'Southeast Asia':[879,245,4], 'Australia and Pacific':[917,327,2.5],
  'South Pacific islands':[76,314,4], Antarctica:[540,510,2]
};
export const colours=['#328376','#f1c24c','#dc682a','#922444'];
export function frame(x,y,zoom){
  const z=Math.max(1,Math.min(48,zoom)),w=1080/z,h=540/z;
  return {x:Math.max(0,Math.min(1080-w,x-w/2)),y:Math.max(0,Math.min(540-h,y-h/2)),w,h,z};
}
export function fit(shapes){
  if(!shapes.length)return frame(...views.World);
  const edges=shapes.map(({pin:[x,y],span})=>{
    const width=Math.max(19,span*1.35);
    return [x-width/2,y-width/4,x+width/2,y+width/4];
  });
  const [l,t,r,b]=[0,1,2,3].map(i=>(i<2?Math.min:Math.max)(...edges.map(e=>e[i])));
  return frame((l+r)/2,(t+b)/2,Math.min(1080/(r-l),540/(b-t),30));
}
const NS='http://www.w3.org/2000/svg';
function svg(tag,attrs={},text){
  const el=document.createElementNS(NS,tag);
  for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);
  if(text!==undefined)el.textContent=text;
  return el;
}
function control(text,action,title){
  const b=document.createElement('button');b.type='button';b.textContent=text;
  b.title=title;b.setAttribute('aria-label',title);b.addEventListener('click',action);return b;
}
export function createMap(root,shapes,levels,choose,trip=false){
  let box=frame(...views.World),visible=new Map(),active='',numbered=[],drag=null,moved=false;
  const bar=document.createElement('div');bar.className='map-bar';
  const menu=document.createElement('select');menu.setAttribute('aria-label','Map area');
  menu.add(new Option('Custom view',''));menu.options[0].disabled=true;
  for(const name of Object.keys(views))menu.add(new Option(name,name));
  menu.value='World';menu.onchange=()=>set(frame(...views[menu.value]),menu.value);
  const zoom=k=>set(frame(box.x+box.w/2,box.y+box.h/2,box.z*k));
  const less=control('−',()=>zoom(.5),'Zoom out'),more=control('+',()=>zoom(2),'Zoom in');
  bar.append(menu,less,more,control('World',()=>set(frame(...views.World),'World'),'Show the whole world'));
  const map=svg('svg',{viewBox:'0 0 1080 540',class:'atlas',tabindex:0,role:'img',
    'aria-label':trip?'Numbered trip destinations. Choose a stop below for its details.':'Canadian travel advisory levels. The destination list below gives the same choices in text.',
    'aria-description':'Use plus and minus to zoom, arrow keys to pan and Home for the whole world.'});
  const defs=svg('defs'),pattern=svg('pattern',{id:root.id+'-lines',patternUnits:'userSpaceOnUse',width:7,height:7});
  pattern.append(svg('path',{d:'M-2 2L2 -2M0 7L7 0M5 9L9 5',stroke:'#fff','stroke-opacity':.68,'stroke-width':1.6}));
  defs.append(pattern);
  const sea=svg('g',{'pointer-events':'none'});
  for(let i=90;i<1080;i+=90)sea.append(svg('path',{d:'M'+i+' 0V540',class:'meridian'}));
  for(let i=90;i<540;i+=90)sea.append(svg('path',{d:'M0 '+i+'H1080',class:i===270?'equator':'meridian'}));
  const land=svg('g'),dots=svg('g'),labels=svg('g',{'pointer-events':'none'});
  const oceans=svg('g',{class:'oceans','pointer-events':'none'});
  for(const [name,x,y] of [['PACIFIC',130,264],['ATLANTIC',422,287],['INDIAN',778,338],['PACIFIC',1013,269]]){
    oceans.append(svg('text',{x,y,'text-anchor':'middle'},name));
  }
  map.append(defs,sea,land,oceans,labels,dots);
  const paths=new Map();
  for(const [code,shape] of Object.entries(shapes)){
    const group=svg('g',{'data-place':code}),outline=svg('path',{d:shape.d,'fill-rule':'evenodd',class:'land'}),
      stripes=svg('path',{d:shape.d,'fill-rule':'evenodd',fill:'url(#'+root.id+'-lines)','pointer-events':'none'});
    group.append(outline,stripes);land.append(group);paths.set(code,{group,outline,stripes});
  }
  const info=document.createElement('p');info.className='map-readout';
  function describe(code){
    const row=visible.get(code);
    info.textContent=row?row.name+' · '+levels[row.level]+(row.regional?' · Regional advice applies':''):
      trip?'Select a numbered stop or use its name below.':visible.size?'Choose a coloured destination or use the list below.':'No matches. Clear a filter to see more destinations.';
  }
  function drawPins(){
    if(!map.clientWidth)return;
    const unit=box.w/map.clientWidth;
    pattern.setAttribute('patternTransform','scale('+unit+')');
    dots.replaceChildren();labels.replaceChildren();
    oceans.style.display=box.z===1?'':'none';
    // Only print names that fit at this scale. Every destination is also in the list.
    if(!trip){
      const occupied=[];
      const priority=Array.from(visible.values()).filter(c=>shapes[c.code]).sort((a,b)=>
        Number(b.code===active)-Number(a.code===active)||shapes[b.code].size-shapes[a.code].size);
      for(const row of priority){
        const {pin:[px,py],size}=shapes[row.code];
        if((box.z===1 || size<40*unit*unit) && row.code!==active)continue;
        const small=size<40*unit*unit, y=py+(small||row.code===active?16:0)*unit;
        const width=(row.name.length*3.5+6)*unit, height=9*unit;
        if(px-width<box.x||px+width>box.x+box.w||y-height<box.y||y+height>box.y+box.h)continue;
        if(occupied.some(([x0,y0,w])=>Math.abs(x0-px)<w+width&&Math.abs(y0-y)<height*2))continue;
        occupied.push([px,y,width]);
        labels.append(svg('text',{x:px,y:y+4*unit,'text-anchor':'middle',class:'map-name','font-size':11.5*unit,'stroke-width':3*unit},row.name));
      }
    }
    const pins=trip?numbered:[...visible.keys()].filter(code=>code!==active).concat(active);
    for(const code of pins){
      const row=visible.get(code),shape=shapes[code];
      if(!row||!shape)continue;
      const [x,y]=shape.pin,marked=trip||code===active;
      if(!marked&&(shape.size>40*unit*unit||box.z<2))continue;
      const g=svg('g',{'data-place':code,transform:'translate('+x+' '+y+') scale('+unit+')',class:'pin'});
      g.append(svg('circle',{r:marked?10:4,stroke:'#fff','stroke-width':marked?2:1,fill:marked?'#142f40':colours[row.level]}));
      if(marked)g.append(svg('text',{'text-anchor':'middle',y:4,fill:'white','font-size':12,'font-weight':800},trip?numbered.indexOf(code)+1:'•'));
      dots.append(g);
    }
  }
  function set(next,label=''){
    box=next;map.setAttribute('viewBox',[box.x,box.y,box.w,box.h].join(' '));
    menu.value=box.z===1?'World':label;
    less.disabled=box.z===1;more.disabled=box.z===48;
    map.classList.toggle('zoomed',box.z>1);drawPins();
  }
  const key=e=>e.target.closest('[data-place]')?.dataset.place;
  map.addEventListener('pointerover',e=>{if(!drag)describe(key(e)||active);});
  map.addEventListener('pointerleave',()=>describe(active));
  map.addEventListener('pointerdown',e=>{
    moved=false;
    if(box.z>1 && e.isPrimary)drag={x:e.clientX,y:e.clientY,box};
  });
  map.addEventListener('pointermove',e=>{
    if(!drag||!e.isPrimary||!e.buttons)return;
    const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
    if(!moved&&Math.hypot(dx,dy)<5)return;
    moved=true;map.setPointerCapture(e.pointerId);
    const b=drag.box,unit=b.w/map.clientWidth;
    set(frame(b.x+b.w/2-dx*unit,b.y+b.h/2-dy*unit,b.z));
  });
  for(const type of ['pointerup','pointercancel','lostpointercapture'])map.addEventListener(type,()=>{drag=null;});
  map.addEventListener('click',e=>{const code=key(e);if(!moved&&visible.has(code))choose(code);});
  map.addEventListener('keydown',e=>{
    const delta={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
    if(delta)set(frame(box.x+box.w*(.5+delta[0]/4),box.y+box.h*(.5+delta[1]/4),box.z));
    else if(['+','='].includes(e.key))zoom(2);
    else if(e.key==='-')zoom(.5);
    else if(e.key==='Home')set(frame(...views.World),'World');
    else return;
    e.preventDefault();
  });
  root.replaceChildren(bar,map,info);
  new ResizeObserver(drawPins).observe(map);
  set(box);
  return {
    show(rows,selected='',stops=[]){
      visible=new Map(rows.map(c=>[c.code,c]));active=selected;numbered=stops;
      for(const [code,{group,outline,stripes}] of paths){
        const row=visible.get(code);
        group.classList.toggle('available',!!row);
        outline.setAttribute('fill',row?colours[row.level]:'#ccd5d6');
        outline.classList.toggle('chosen',!!row&&code===active);
        stripes.style.display=row?.regional?'':'none';
      }
      describe(active);
      if(trip)set(fit(stops.map(c=>shapes[c]).filter(Boolean)));
      else drawPins();
    },
    reset(){set(frame(...views.World),'World');},
    locate(code){if(shapes[code])set(fit([shapes[code]]));}
  };
}
