const el=id=>document.getElementById(id)
const pct=x=>x==null?'—':(x*100).toFixed(1)+'%'
const put=(id,v)=>el(id).textContent=v
const node=(tag,text)=>{const e=document.createElement(tag);e.textContent=text;return e}
const label=q=>q.test+' ('+(q.kind==='during'?'days '+q.start+'–':q.kind==='by'?'by day ':'on day ')+q.end+')'
function table(id,headers,rows){
  const box=node('div',''),tbl=node('table','')
  box.tabIndex=0;box.className='iws-table'
  box.append(tbl)
  for(const [i,vals] of [headers,...rows].entries()){
    const row=tbl.insertRow()
    for(const val of vals){
      const cell=node(i?'td':'th','')
      cell.append(val);row.append(cell)
    }
  }
  el(id).replaceChildren(box)
}
put('event',D.event);put('comparison','Alternative world — '+D.alternative)
put('resolution',D.panel.resolution);put('broad',D.panel.broad)
const P=D.paths
put('anchor','If we knew the state on day '+P.day)
for(const t of D.timeline){
  const line=node('div',''),bar=node('span',''),ink=node('i','')
  ink.style.width=t.broad*100+'%';bar.append(ink)
  line.append('Day '+t.day,bar,pct(t.broad));el('chart').append(line)
  if(P.models[0].days[t.day])el('when').add(new Option(t.through,t.day,t.day===P.day,t.day===P.day))
}
function historyTable(){
  const row=D.timeline.find(t=>t.day===Number(el('when').value))
  const end=D.timeline[D.timeline.length-1]
  put('later',row.day<end.day&&row.broad<1?'If the broad event has not happened by day '+row.day+', its chance by day '+end.day+' is '+pct(Math.max(0,end.broad-row.broad)/(1-row.broad))+'.':'')
  const rows=P.models.map(m=>m.days[el('when').value])
  table('history',['Ordered state','Panel','Seat A','Seat B'],P.states.map((s,i)=>[s,pct((rows[0][i]+rows[1][i])/2),pct(rows[0][i]),pct(rows[1][i])]))
}
historyTable();el('when').onchange=historyTable
let choice=0
function endpoints(){
  Array.from(el('states').children).forEach((e,i)=>e.setAttribute('aria-pressed',String(choice===i)))
  table('outcomes',['Outcome','Direct','Weighted','In state '+(choice+1)],D.panel.targets.map((q,i)=>{
    const v=P.comparisons['t'+i];return [label(q),pct(v.direct),pct(v.implied),pct(v.conditional[choice])]
  }))
}
P.states.forEach((s,i)=>{
  const b=node('button','');b.className='iws-tile'
  b.append(node('b',pct(P.shares[i])),(i+1)+'. '+s)
  b.onclick=()=>{choice=i;endpoints()};el('states').append(b)
})
endpoints()
D.panel.signals.forEach((q,i)=>el('signal').add(new Option('Signal '+(i+1)+' · Day '+q.end,'s'+i)))
function showSignal(){
  const idx=el('signal').selectedIndex
  const entries=Object.entries(D.signals['s'+idx])
  put('signalname',label(D.panel.signals[idx])+' · '+pct(entries[0][1].chance))
  table('updates',['Outcome','Prior','If yes','If no'],entries.map(([k,v])=>[k==='narrow'?P.states[0]:k==='broad'?D.panel.broad:label(D.panel.targets[Number(k.slice(1))]),pct(v.prior),pct(v.yes),pct(v.no)]))
}
showSignal();el('signal').onchange=showSignal
const ids=Object.keys(D.prices),n=D.count
let data=null,selected=null,filters=[],request=0
async function load(){
  const turn=++request
  data=null;put('count','Reading worlds…')
  const bytes=Uint8Array.from(atob(D.simulations[+el('mode').value]),v=>v.charCodeAt(0))
  const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate'))
  const out=new Uint8Array(await new Response(stream).arrayBuffer())
  if(turn!==request)return
  if(out.length!==n*ids.length)throw Error('Unexpected simulation size')
  data=out;render()
}
function inspect(i){
  selected=i
  const id=ids[i],v=D.prices[id]
  const connections=D.links.filter(e=>e.keep&&(e.source===id||e.target===id)).map(e=>(e.source===id?'Influences ':'Responds to ')+D.prices[e.source===id?e.target:e.source].test+' · Lag '+e.lag+' days · Odds ×'+e.factor.toFixed(2))
  const details=[label(v),...v.providers.map((x,j)=>(j?'B':'A')+' · '+pct(x.yes)+' — '+x.why),'Reviewed links ('+connections.length+')',...connections]
  put('detail',details.join('\n\n'))
  el('deadline').replaceChildren(...v.ends.map((x,k)=>new Option((v.kind==='by'?'By day ':'Through day ')+x,k)))
  el('deadline').selectedIndex=v.ends.length-1
  el('selection').hidden=false;el('selection').scrollIntoView({block:'nearest'})
}
function render(){
  if(!data)return
  let valid=new Uint8Array(n).fill(1)
  el('filters').replaceChildren()
  filters.forEach(({i,k,yes},index)=>{
    for(let j=0;j<n;j++)if((data[i*n+j]<=k)!==yes)valid[j]=0
    const v=D.prices[ids[i]],btn=node('button','Remove '+(yes?'yes':'no')+' through day '+v.ends[k]+' · '+v.test)
    btn.onclick=()=>{filters.splice(index,1);render()};el('filters').append(btn)
  })
  const total=valid.reduce((a,b)=>a+b,0)
  put('count',total.toLocaleString('en-US')+' of '+n.toLocaleString('en-US')+' worlds')
  const rows=[]
  ids.forEach((id,i)=>{
    const v=D.prices[id],pivot=D.ratings[id].pivotal
    if((el('pivots').checked&&!pivot)||!v.test.toLowerCase().includes(el('search').value.toLowerCase()))return
    let yes=0
    for(let j=0;j<n;j++)if(valid[j]&&data[i*n+j]<v.ends.length)yes++
    const btn=node('button',(pivot?'Pivotal · ':'')+label(v))
    btn.onclick=()=>inspect(i)
    rows.push([btn,pct(v.p),pct(v.alternative),pct(total?yes/total:null),pct(v.providers[0].yes),pct(v.providers[1].yes)])
  })
  table('results',['Forecast','Direct','Alternative','In selection','Seat A','Seat B'],rows)
}
for(const side of ['yes','no'])el(side).onclick=()=>{filters.push({i:selected,k:+el('deadline').value,yes:side==='yes'});render()}
el('clear').onclick=()=>{filters=[];el('search').value='';el('pivots').checked=false;el('selection').hidden=true;render()}
el('search').oninput=render;el('pivots').onchange=render
el('mode').onchange=()=>load().catch(e=>put('count',String(e)));el('mode').onchange()

function showEffects(){
 const effects=D.effects, entries=Object.entries(effects)
 const signed=(n,d=2)=>n==null?'—':(n<0?'−':n>0?'+':'')+Math.abs(n).toFixed(d)
 const pp=x=>signed(x)+' pp'
 const multiple=x=>x==null?'—':Number(x.toPrecision(3))+'×'
 const precise=x=>Number((100*x).toPrecision(4))+'%'
 const num=x=>x==null?'—':Number(x.toPrecision(5)).toLocaleString('en-US',{maximumSignificantDigits:5})
 const extent=a=>a.map(precise).join(' to ')
 put('alt',D.alternative)
 const measures=Object.values(D.quantities.measures)
 el('quantityBox').hidden=!measures.length
 for(const m of measures){
   const info=node('details','')
   info.append(node('summary',m.quantity+' · '+(m.change==null?'No pooled estimate':num(m.alternative)+' → '+num(m.scenario)+' '+m.unit+' ('+(m.change>0?'+':'')+num(m.change)+')')),node('p',label(effects[m.id])))
   for(const [i,row] of m.estimates.entries()){
     info.append(node('strong','Seat '+(i?'B':'A')))
     for(const key of ['alternative','scenario']){
       const v=row[key]
       if(v)info.append(node('p',(key==='scenario'?'Opening':'Alternative')+' mean '+num(v[0])+' '+m.unit+'. P10 / P50 / P90 are '+v.slice(1).map(num).join(' / ')+'.'))
     }
     info.append(node('p',row.why))
   }
   el('measures').append(info)
 }
 D.focus.forEach((title,i)=>el('collection').add(new Option('Focus · '+title,'f'+i)))
 function detail(k){
   const v=effects[k],t=v.timing
   for(const b of el('effectRows').querySelectorAll('button'))b.setAttribute('aria-pressed',String(b.dataset.id===k))
   put('effectCode',v.group.toUpperCase()+' · '+k+(v.pivotal?' · Pivotal':''))
   put('effectName',label(v))
   const notes=[]
   if(v.comparison==='definition')notes.push('A premise fixes the answer by definition.')
   if(v.comparison==='check')notes.push('Check whether the two premises allow a fair comparison.')
   if(!v.usable)notes.push('This outcome did not pass both quality reviews.')
   if(v.opposite)notes.push('The two forecasters disagree on the direction.')
   if(v.multiple==null)notes.push('A zero baseline has no finite multiple.')
   put('effectFlag',notes.join(' '))
   el('bars').replaceChildren()
   for(const [name,x] of [['Opening',v.p],['Alternative',v.alternative]]){
     const meter=node('div',''),track=node('div',''),ink=node('span',''),b=node('b',name)
     meter.className='meter';track.className='track';ink.style.width=100*x+'%'
     track.append(ink);b.append(node('strong',precise(x)));meter.append(b,track);el('bars').append(meter)
   }
   put('effectP',pp(v.change_pp));put('bySeat','Seat A '+pp(v.seat_pp[0])+'. Seat B '+pp(v.seat_pp[1])+'.')
   put('recallCount',v.hits+' of '+v.lists)
   put('recallNote',v.either+' lists matched by at least one reviewer. Smoothed discovery surprise is '+v.discovery_bits.toFixed(2)+' bits.')
   put('researchP',pp(v.revision_pp));put('researchNote','Unaided '+precise(v.prior)+', researched '+precise(v.p)+'. The distributions differ by '+v.revision_bits.toFixed(4)+' bits.')
   el('curveBox').hidden=!t
   const holder=el('timingSummary')
   holder.replaceChildren()
   if(!t){
     holder.append(node('p',v.kind==='by'?'No paired timing estimate. '+v.missing_timing.join(' '):'This measures a state or an interval. It has no first-occurrence estimate.'))
     return
   }
   holder.append(node('b',signed(t.days,1)+' days of expected waiting time through day '+v.end),
     node('p','Positive means later. Allowing any date inside each interval gives '+signed(t.low,1)+' to '+signed(t.high,1)+' days.'),
     node('p','Chance of missing the deadline is '+precise(t.scenario.miss)+' in the opening and '+precise(t.alternative.miss)+' in the alternative.'),
     node('p',t.conditional_days==null?'One world has no hits to compare.':'Among those reaching the milestone in each world, the mean date shifts by '+signed(t.conditional_days,1)+' days. The groups may differ.'),
     node('p','Possible chance of a later result is '+extent(t.later)+'. Earlier is '+extent(t.earlier)+'. The forecasts do not determine how individual histories pair up.'))
   if(t.speed_days!=null)holder.append(node('p','Of the total shift, '+signed(t.speed_days,1)+' days come from timing among successes and '+signed(t.incidence_days,1)+' from the chance of missing the deadline.'))
   const svg=document.createElementNS('http://www.w3.org/2000/svg','svg')
   svg.setAttribute('viewBox','0 0 500 205');svg.setAttribute('aria-hidden','true')
   function mark(tag,attrs,text){
     const x=document.createElementNS(svg.namespaceURI,tag)
     for(const [key,val] of Object.entries(attrs))x.setAttribute(key,val)
     if(text)x.textContent=text
     svg.append(x)
   }
   for(const y of [0,50,100]){
     mark('text',{x:0,y:174-y*1.55,'font-size':16},y+'%')
     mark('line',{x1:50,x2:490,y1:169-y*1.55,y2:169-y*1.55,stroke:'black'})
   }
   for(const [key,color] of [['scenario','var(--green)'],['alternative','var(--pink)']]){
     const points=t.ends.map((day,j)=>(50+440*day/v.end)+','+(169-155*t[key].cdf[j]))
     mark('polyline',{points:'50,169 '+points.join(' '),fill:'none',stroke:color,'stroke-width':5,'stroke-dasharray':key==='scenario'?'none':'8 5'})
   }
   mark('text',{x:50,y:198},'Start');mark('text',{x:490,y:198,'text-anchor':'end'},'Day '+v.end)
   el('curve').replaceChildren(svg,node('span','Solid green shows the opening. Dashed pink shows the alternative. Lines join interval ends.'))
   table('cdfTable',['Day','Opening','Alternative','Change'],t.ends.map((day,j)=>[day,precise(t.scenario.cdf[j]),precise(t.alternative.cdf[j]),pp(100*(t.scenario.cdf[j]-t.alternative.cdf[j]))]))
 }
 function draw(){
   const scope=el('collection').value,sort=el('rank').value,query=el('effectSearch').value.trim().toLowerCase()
   const subset=D.highlights[scope]||D.quantities.focus[scope]?.tests
   const score=v=>({abs:Math.abs(v.change_pp),rel:v.multiple?Math.abs(Math.log2(v.multiple)):-1,multiple:v.multiple??-1,up:v.change_pp,down:-v.change_pp,time:v.timing?Math.abs(v.timing.days):-1,revision:v.revision_bits,recall:v.discovery_bits})[sort]
   const selected=entries.filter(([k,v])=>(subset?subset.includes(k):scope==='all'||scope===v.group||v[scope]===true)&&(k+' '+v.test).toLowerCase().includes(query))
     .sort(([,a],[,b])=>score(b)-score(a)||Math.abs(b.change_pp)-Math.abs(a.change_pp))
   put('effectCount',selected.length+' of '+entries.length+' forecasts. Select a row for details below.')
   const headers=['Outcome','Opening','Alternative','Change','Multiple','Wait (days)','Recall','Revision']
   table('effectRows',headers,selected.map(([k,v])=>{
     const button=node('button',(v.comparison==='definition'?'By definition · ':v.opposite?'Disagreement · ':'')+label(v))
     button.dataset.id=k;button.onclick=()=>{detail(k);el('effectDetail').scrollIntoView({block:'nearest'})}
     return [button,precise(v.p),precise(v.alternative),pp(v.change_pp),multiple(v.multiple),signed(v.timing?.days,1),v.hits+'/'+v.lists,pp(v.revision_pp)]
   }))
   for(const cell of el('effectRows').querySelectorAll('td'))cell.dataset.head=headers[cell.cellIndex]
   el('effectDetail').hidden=!selected.length
   if(selected.length)detail(selected[0][0])
 }
 for(const id of ['rank','collection','effectSearch'])el(id).oninput=draw
 draw()
}
showEffects()
