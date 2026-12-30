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
