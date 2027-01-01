// The art is redrawn from the selected currency and coverage, never from merchant text.
let portion=50, flowView='all', chosenDay=null;
const moneyDay=(n)=>new Intl.NumberFormat(L,{maximumFractionDigits:0}).format(n);
let dayMemo;
function dayData(){
 if(dayMemo&&dayMemo.panel===C&&dayMemo.months===M&&dayMemo.strict===strict)return dayMemo.data;
 const format=new Intl.DateTimeFormat(L,{calendar:'gregory',timeZone:'UTC',day:'numeric',month:'short'});
 const data=C.daily.filter(d=>M.includes(d[0])).map(([m,d,status,v,est,refund,ret,inc,plus],i)=>({
   i,m,d,status,date:format.format(new Date(Date.UTC(2000,m,d))),
   v:v+(strict?0:est),est:strict?0:est,refund:refund+(strict?0:ret),income:inc+(strict?0:plus)
 }));
 dayMemo={panel:C,months:M,strict,data};
 return data;
}
function concentrate(days,share){
 const order=days.filter(d=>d.v>0&&d.status==='ok').sort((a,b)=>b.v-a.v||a.i-b.i);
 let gross=sum(order.map(d=>d.v)),amount=0,n=0;
 for(let d of order){
  amount+=d.v;n++;
  if(BigInt(amount)*100n>=BigInt(gross)*BigInt(share))break;
 }
 return {order,gross,amount,n,ids:new Set(order.slice(0,n).map(d=>d.i))};
}
function calendarPossible(){
 return !period&&F.length===12&&C.daily.every(d=>d[2]==='ok')&&dayData().filter(d=>d.v>0).length>=24;
}
function coverCalendar(){
 const mode=C.editorial.cover;
 return calendarPossible()&&(mode==='calendar'||(mode!=='story'&&lead==='spending'&&dayData().filter(d=>d.v>0).length>=90));
}
const ringPoint=(r,a)=>[+(280+Math.sin(a)*r).toFixed(3),+(280-Math.cos(a)*r).toFixed(3)];
const arc=(r,a,b)=>'M'+ringPoint(r,a)+'A'+r+' '+r+' 0 0 1 '+ringPoint(r,b);
function wheelArt(){
 const days=dayData(),{order,amount,n,ids,gross}=concentrate(days,portion);
 if(!gross)return '';
 const size=2*Math.PI/days.length,max=order[0].v;
 let s='',marks='',hits='';
 const centreR=97;
 const summary=tr('daySummary',{v:money(amount),total:money(gross)});
 for(let r of [centreR+2,138,178,218,250])s+='<circle cx="280" cy="280" r="'+r+'" fill="none" stroke="#d4bfae" stroke-width=".8" '+(r!==250?'stroke-dasharray="1 3"':'')+'/>';
 for(let m of months){
   const start=days.findIndex(d=>d.m===m),count=days.filter(d=>d.m===m).length;
   const a=start*size,b=(start+count)*size;
   s+=path(arc(86,a+.012,b-.012),'#947e6a',1);
   s+=path('M'+ringPoint(90,a)+'L'+ringPoint(252,a),'#d0bcaa',.8);
   s+=path(arc(246,a+.008,b-.008),ink,1.3);
   let [x,y]=ringPoint(269,(a+b)/2);
   const label=shorts[m].replace('.','').slice(0,6).toLocaleUpperCase(L);
   s+=txt(x,y+5,label,'middle',ink,650,Math.min(12.5,50/label.length));
 }
 days.forEach(o=>{
   const a=(o.i+.5)*size,accent=ids.has(o.i),col=accent?'#b12245':'#00787d';
   const radius=centreR+137*Math.sqrt(o.v/max),p=ringPoint(radius,a);
   s+=path('M'+ringPoint(o.d%5===0?234:240,a)+'L'+ringPoint(243,a),'#79695b',o.d%5===0?1.15:.7);
   if(o.v){
    const l=centreR+137*Math.sqrt(o.v/max);
    const out='M'+ringPoint(centreR,a-size*.435)+'L'+ringPoint(l,a-size*.435)+'L'+ringPoint(l,a+size*.435)+'L'+ringPoint(centreR,a+size*.435)+'Z';
    s+='<path class="ray" data-key="'+o.i+'" style="--step:'+o.i+'" d="'+out+'" fill="'+col+'"/>';
    if(accent)marks+='<circle cx="'+p[0]+'" cy="'+p[1]+'" r="4.3" stroke="#fff1e5" stroke-width="1.5" fill="'+col+'"/>';
    if(o.est)marks+='<circle cx="'+p[0]+'" cy="'+p[1]+'" r="7" stroke="'+ink+'" fill="none" stroke-width="1.5"/>';
   }else s+=path('M'+ringPoint(centreR,a)+'L'+ringPoint(centreR+4,a),'#aa9c88',1);
   hits+='<path data-day="'+o.i+'" d="M'+ringPoint(88,a-size/2)+'L'+ringPoint(248,a-size/2)+'L'+ringPoint(248,a+size/2)+'L'+ringPoint(88,a+size/2)+'Z" fill="transparent"/>';
 });
 const mid='<g class="centre" id="dayCentre">'+wheelCenter(n,pct(amount/gross),null)+'</g>';
 return '<svg class="wheel" tabindex="0" role="slider" aria-label="'+T('yearArt')+'" aria-valuemin="1" aria-valuemax="'+days.length+'" aria-valuenow="1" aria-valuetext="'+e(summary)+'" direction="ltr" viewBox="-10 -10 580 580">'+
 s+marks+mid+'<path id="pointerLine" stroke="#171a19" stroke-width="1.6" stroke-dasharray="2 2"/>'+hits+'</svg>';
}
function wheelCenter(n,share,o){
 const x=280;
 if(o){
  let moneyText=money(o.v);
  return txt(x,247,o.date,'middle',ink,620,19)+txt(x,288,moneyText,'middle',rose,650,Math.min(28,220/moneyText.length))+
   txt(x,315,tr(o.est?'included':'before'),'middle',ink,400,12);
 }
 return txt(x,243,tr('chosen').toLocaleUpperCase(L),'middle',ink,600,12)+
 '<text text-anchor="middle" fill="#aa2046" class="dialnum" x="280" y="303">'+moneyDay(n)+'</text>'+
 txt(x,328,share,'middle',ink,620,18);
}
function lens(){
 const {n,amount,gross,order}=concentrate(dayData(),portion);
 return '<div class="lens"><div class="micro">'+T('portion')+'</div><div class="thresholds">'+
 [25,50,75,90].map(x=>'<button data-portion="'+x+'" aria-pressed="'+(x===portion)+'">'+pct(x/100)+'</button>').join('')+
 '</div><div class="captionArt" aria-live="polite"><strong>'+T('spendDays')+' · '+moneyDay(n)+' / '+moneyDay(order.length)+'</strong> · '+T('daySummary',{v:money(amount),total:money(gross)})+'</div></div>';
}
function wheelExplain(){
 return '<div class="wheelCaption"><span class="dotkey"></span>'+T('selectedDays')+' <span class="dotkey rest"></span>'+T('restDays')+
 '</div><div class="small wheelExplain">'+T('rays')+'</div>';
}
function dayTable(){
 const days=dayData(),{order,gross}=concentrate(days,portion);
 let run=0;
 const line=o=>[e(o.date)+(o.est?' *':''),money(o.v),money(o.refund),money(o.income),pct((run+=o.v)/gross)];
 return '<details class="daylist"><summary>'+T('dateList')+' · '+order.length+'</summary>'+
 helper(T('dayTotal')+' · '+cur+' · '+T('scaleNote')+(order.some(o=>o.est)?' * '+T('included'):''))+
 table([T('date'),T('before'),T('returns'),T('income'),T('accumulated')],order.map(line))+'</details>';
}
function wheelFocus(index){
 if(!$('dayCentre'))return;
 const days=dayData(),o=days[index];
 chosenDay=o?index:null;
 if(!o){
  const c=concentrate(days,portion);
  $('dayCentre').innerHTML=wheelCenter(c.n,pct(c.amount/c.gross),null);$('pointerLine').setAttribute('d','');
  const w=document.querySelector('.wheel');
  w.setAttribute('aria-valuenow','1');
  w.setAttribute('aria-valuetext',tr('daySummary',{v:money(c.amount),total:money(c.gross)}));return;
 }
 const a=(index+.5)*2*Math.PI/days.length;
 $('dayCentre').innerHTML=wheelCenter(0,0,o);$('pointerLine').setAttribute('d','M'+ringPoint(87,a)+'L'+ringPoint(245,a));
 const w=document.querySelector('.wheel');
 w.setAttribute('aria-valuenow',index+1);w.setAttribute('aria-valuetext',o.date+' · '+money(o.v));
}
function season(){
 const series=M.map(i=>({i,n:A.margin[i],v:A.net[i],ok:valid(i)}));
 const max=maxA(series.map(x=>x.n));
 return '<div class="seasons"><div class="row"><strong>'+T('monthByMonth')+'</strong><span>'+T('margin')+' · '+cur+'</span></div>'+
 '<div class="months">'+series.map(({i,n,v,ok})=>{
 const msg=names[i]+'\n'+(ok?(C.months[i]==='partial'?tr('partial')+'\n':'')+tr('income')+'  '+money(A.income[i])+'\n'+tr('totalCost')+'  '+money(A.totalCost[i])+'\n'+tr('margin')+'  '+money(n,true)+'\n'+tr('net')+'  '+money(v,true):tr('missing'));
 return '<button data-month="'+i+'"'+tip(msg)+' '+(!ok?'disabled':'')+'><span class="monthbar"><i style="height:'+(44*Math.abs(n)/max)+'%;'+(n<0?'top:50%;background:'+rose:'bottom:50%;background:'+sea)+'"></i></span>'+
 '<span>'+(ok?lab(i):'×')+'</span></button>'
 }).join('')+'</div>'+helper(T('monthHint')+(F.length===M.length?'':' · '+T('legend')))+'</div>';
}
function rankShift(){
 if(pr.length<2||pr.length>8||!pr.some(g=>g.items.some(r=>r.k==='work')))return '';
 const list=pr.map((g,id)=>({id,name:g.name,paid:value(g.items.filter(r=>r.k==='income')),after:g.v}));
 const left=list.slice().sort((a,b)=>b.paid-a.paid);
 if(new Set(list.map(d=>d.paid)).size!==list.length||new Set(list.map(d=>d.after)).size!==list.length||left.every((d,i)=>d.id===i))return '';
 const col=d=>d.id===0?'#006a70':d.id===left[0].id?'#aa2449':'#796e62';
 const lineEnd=(d,i,r)=>'<div class="rank-end" data-rank="'+d.id+'" tabindex="0" style="--tone:'+col(d)+'"'+tip(d.name+'\n'+tr('paid')+'  '+money(d.paid)+'\n'+tr('remaining')+'  '+money(d.after))+'><span>'+e(d.name)+'</span><bdi>'+money(r?d.after:d.paid)+'</bdi></div>';
 const h=left.length*100;
 return '<div class="rankbox"><h3>'+T('slopeTitle')+'</h3><div class="ranktitle"><span>'+T('paid')+'</span><span>'+T('remaining')+'</span></div><div class="ranks" style="--n:'+list.length+'"><div>'+left.map((d,i)=>lineEnd(d,i,false)).join('')+'</div>'+
 '<svg direction="ltr" preserveAspectRatio="none" viewBox="0 0 100 '+h+'">'+left.map((d,i)=>'<path data-rank="'+d.id+'" vector-effect="non-scaling-stroke" stroke="'+col(d)+'" stroke-width="'+(d.id===0?3.5:2)+'" fill="none" d="M0 '+(100*i+50)+'L100 '+(100*d.id+50)+'"/>').join('')+'</svg>'+
 '<div>'+list.map((d,i)=>lineEnd(d,i,true)).join('')+'</div></div>'+helper(T('slopeRank'))+'</div>';
}
function newsline(){
 const make=(key,v,style='')=>'<div class="ticker '+style+'"><span>'+T(key)+'</span><bdi>'+money(v,key==='margin'||key==='net')+'</bdi></div>';
 return '<div class="newsline">'+make('income',total(A.income))+make(mapLabel('expense'),total(A.expense))+
 make('margin',total(A.margin),total(A.margin)<0?'crimson':'marine')+make('net',total(A.net))+'</div>';
}
// A two-sided reconciliation. No ribbon links an individual payer to a merchant.
function traffic(mode){
 const sources=[],uses=[];
 function push(name,amount,dir,group){
  if(!amount)return;
  const book=amount*dir>0?sources:uses;
  book.push({name,v:Math.abs(amount),group});
 }
 for(const g of incomes)push(g.name,g.v,1,'in');
 for(const g of costs)push(g.name,g.v,-1,'cost');
 for(const k of ['work','tax'])push(tr(k),total(A[k]),-1,'work');
 if(mode==='all')for(const k of flows)push(tr(k),total(A[k]),1,k==='unknown'?'unknown':'extra');
 const net=mode==='all'?total(A.net):total(A.margin);
 push(tr(mode==='all'?(net<0?'netDraw':'netRise'):(net<0?'opGap':'opPlus')),net,-1,'net');
 const shrink=list=>{
  list.sort((a,b)=>b.v-a.v);
  if(list.length<8)return list;
  const main=list.filter(d=>d.group==='net'||d.group==='unknown');
  const rest=list.filter(d=>!main.includes(d));
  const split=6-main.length;
  return [...main,...rest.slice(0,split),{v:sum(rest.slice(split).map(d=>d.v)),name:tr('moreFlows'),group:'more',items:rest.slice(split)}].sort((a,b)=>b.v-a.v);
 };
 const size=sum(sources.map(d=>d.v));
 if(size!==sum(uses.map(d=>d.v)))throw Error('Flow mismatch');
 return {left:shrink(sources),right:shrink(uses),size};
}
function flowDrawing(){
 const {left,right,size}=traffic(flowView);
 if(!size)return '';
 const horizontal=print||innerWidth>=720,w=1000,mid=w/2;
 const col=['#48cac2','#91dfd3','#59bfc3','#89bbcf','#89b2cd','#75b7c7','#719f93'];
 const debit=['#ed8181','#e35364','#fcad76','#ea996c','#dfbf82','#dd8e94','#b4aca4'];
 const color=(d,i,r)=>d.group==='net'?'#ffde90':d.group==='unknown'?'#ded2ea':d.group==='extra'?'#97a6c1':d.group==='work'?'#c2af9c':(r?debit:col)[i];
 const n=Math.max(left.length,right.length),H=Math.max(306,n*52+12),volume=H*.78;
 function lane(list,isRight){
  let sumV=0,labels='',ribbons='';
  const height=d=>d.v/size*volume;
  const offset=list.map(d=>height(d));
  const slot=print?40:43;
  const lengths=offset.map(v=>Math.max(v+6,slot));
  const totalH=sum(lengths);
  const fitted=H/Math.max(H,totalH);
  let y=(H-totalH*fitted)/2;
  for(const [i,d] of list.entries()){
   const k=d.v/size,thick=height(d)*fitted;
   const yy=y+lengths[i]*fitted/2;
   const u=yy-thick/2, z=H/2-volume*fitted/2+sumV*fitted;
   const x0=isRight?mid+5:mid-5, x1=isRight?w-10:10;
   const dpath=(a,b)=>'C'+(x0*.53+x1*.47)+' '+a+' '+(x0*.47+x1*.53)+' '+b+' '+x1+' '+b;
   const band='M'+x0+' '+z+dpath(z,u)+' L'+x1+' '+(u+thick)+' C'+(x0*.47+x1*.53)+' '+(u+thick)+' '+(x0*.53+x1*.47)+' '+(z+thick)+' '+x0+' '+(z+thick)+'Z';
   const label=d.name+'\n'+money(d.v)+'  ·  '+pct(k)+(d.items?'\n'+d.items.map(v=>v.name+'  '+money(v.v)).join('\n'):'');
   const c=color(d,i,isRight),id=(isRight?'r':'l')+i;
   ribbons+='<g data-stream="'+id+'" '+tip(label)+'><path d="'+band+'" fill="'+c+'" opacity=".82" stroke="#142b30" stroke-width=".55" vector-effect="non-scaling-stroke"/>'+
    rect(isRight?x1:0,u,10,thick,c)+rect(isRight?mid:x0-1,z,6,thick,c)+'</g>';
   labels+='<button type="button" class="flowlabel" data-stream="'+id+'" '+tip(label)+' style="--pct:'+100*yy/H+'%;--paint:'+c+'"><span>'+e(d.name)+'</span><bdi>'+money(d.v)+'</bdi></button>';
   sumV+=height(d);y+=lengths[i]*fitted;
  }
  return {ribbons,labels,fitted};
 }
 const a=lane(left,false),b=lane(right,true);
 // Use the same amount-to-width scale on both sides. Fit large and tiny items without stretching.
 const q=Math.min(a.fitted,b.fitted);
 function uniform(part){
  if(q===part.fitted)return part.ribbons;
  const f=q/part.fitted;
  return '<g transform="translate(0 '+(H*(1-f)/2)+') scale(1 '+f+')">'+part.ribbons+'</g>';
 }
 function labels(part){
  const f=q/part.fitted;
  return part.labels.replace(/--pct:([.0-9]+)%/g,(_,p)=>'--pct:'+(50+(Number(p)-50)*f)+'%');
 }
 const maxSize=print?'':';min-height:'+Math.ceil(H/q*(horizontal?1.2:1.55))+'px';
 const readout='<div class="flowline"><span>'+T('from')+'</span><bdi>'+money(size)+'</bdi><span>'+T('to')+'</span></div>';
 const details=(title,rows)=>table([T(title),cur,T('partOf')],rows.flatMap(d=>d.items||[d]).map(d=>[e(d.name),num(d.v),pct(d.v/size)]));
 const data='<details class="flowdata"><summary>'+T('flowDetails')+'</summary>'+details('from',left)+details('to',right)+'</details>';
 return readout+'<div class="stream" style="--h:'+Math.ceil(H/q)+'px'+maxSize+'"><div class="sources">'+labels(a)+'</div><svg direction="ltr" role="img" aria-label="'+T('flowTitle')+'" viewBox="0 0 '+w+' '+H+'" preserveAspectRatio="none">'+uniform(a)+uniform(b)+'</svg><div class="uses">'+labels(b)+'</div></div>'+
 '<div class="streamfoot">'+T(flowView==='all'?'flowNet':'flowBase')+' '+T('flowCaption')+'</div>'+data;
}
function flowFeature(){
 const all=traffic('all'),base=traffic('operating');
 if(!all.size||Math.max(all.left.length,all.right.length)<2||M.length<2)return '';
 const toggle=base.size&&flows.some(k=>total(A[k]));
 if(!toggle)flowView='all';
 return '<div class="featureFlow" id="flow"><div class="micro">'+T('flow')+' &nbsp; / &nbsp; '+cur+'</div>'+
 '<div class="flowhead"><h2>'+T('flowTitle')+'</h2>'+(toggle?'<div class="switcher">'+
 ['operating','all'].map(k=>'<button data-flow="'+k+'" aria-pressed="'+(k===flowView)+'">'+T(k==='all'?'flowAll':'flowOffice')+'</button>').join('')+'</div>':'')+'</div>'+
 '<div id="flowdrawing">'+flowDrawing()+'</div></div>';
}
function makeHero(head,deck,flags,warning){
 const dial=coverCalendar(),ranks=lead==='projects'&&M.length>1?rankShift():'';
 const marked=ed.emphasis?head.replace(prose(ed.emphasis),()=>'<em>'+prose(ed.emphasis)+'</em>'):head;
 const desc='<div class="opening"><div class="eyebrow">'+e(flags)+'</div><h1>'+marked+'</h1><p class="deck">'+deck+'</p>';
 const extras=dial?'<div id="lens">'+lens()+'</div>':M.length>=3?season():'';
 const image=dial?'<div id="wheelArt">'+wheelArt()+'</div>'+wheelExplain():ranks||coverArt();
 const body='<div class="hero '+(dial?'circular':ranks?'ranked':'straight')+'">'+desc+extras+'</div><div class="heroArt">'+image+'</div></div>';
 return body+newsline()+(warning?'<p class="limits">'+warning+'</p>':'');
}
function highlight(node){
 const art=node?.closest('[data-rank],[data-stream]');
 document.querySelectorAll('.dimmed').forEach(t=>t.classList.remove('dimmed'));
 if(!art)return;
 const attr=art.hasAttribute('data-rank')?'data-rank':'data-stream',val=art.getAttribute(attr);
 if(attr==='data-stream'&&$('flowdrawing')){
    const name=art.dataset.tip.split('\n');
    const readout=document.querySelector('.flowline bdi');
    if(readout)readout.textContent=name[1];
 }
 const local=art.closest('.ranks,.stream');
 local?.querySelectorAll('['+attr+']').forEach(t=>{
   const other=t.getAttribute(attr);
   if(other!==val&&(attr==='data-rank'||other[0]===val[0]))t.classList.add('dimmed');
 });
}
function clearFocus(){
 const note=document.querySelector('.flowline bdi');
 if(note)note.textContent=money(traffic(flowView).size);
}
document.addEventListener('pointerover',ev=>{
 const target=ev.target.closest('[data-day],[data-rank],[data-stream]');
 if(target?.dataset.day!==undefined)wheelFocus(+target.dataset.day);
 if(target?.hasAttribute('data-rank')||target?.hasAttribute('data-stream'))highlight(target);
});
document.addEventListener('pointerout',ev=>{
 if(ev.target.closest('.wheel')&&!ev.relatedTarget?.closest?.('.wheel')&&ev.pointerType==='mouse')wheelFocus(null);
 if(ev.target.closest('[data-rank],[data-stream]')&&!ev.relatedTarget?.closest?.('[data-rank],[data-stream]')){highlight(null);clearFocus()}
});
document.addEventListener('focusin',ev=>{if(ev.target.closest('[data-rank],[data-stream]'))highlight(ev.target)});
document.addEventListener('focusout',ev=>{if(ev.target.closest('[data-rank],[data-stream]')){highlight(null);clearFocus()}if(ev.target.closest('.wheel'))wheelFocus(null)});
document.addEventListener('keydown',ev=>{
 if(!ev.target.closest('.wheel'))return;
 const inc={ArrowLeft:-1,ArrowRight:1,ArrowUp:1,ArrowDown:-1,Home:0,End:0,Escape:0};
 if(!Object.hasOwn(inc,ev.key))return;
 ev.preventDefault();
 const n=C.daily.length;
 wheelFocus(ev.key==='Escape'?null:ev.key==='Home'?0:ev.key==='End'?n-1:((chosenDay??-1)+inc[ev.key]+n)%n);
});
document.addEventListener('click',ev=>{
 const btn=ev.target.closest('button');
 if(!btn)return;
 const {flow,portion:q,month}=btn.dataset;
 if(flow){
  flowView=flow;document.querySelectorAll('[data-flow]').forEach(n=>n.setAttribute('aria-pressed',n.dataset.flow===flowView));
  $('flowdrawing').innerHTML=flowDrawing();pop(null);
 }
 if(q){
  portion=+q;chosenDay=null;$('wheelArt').innerHTML=wheelArt();$('lens').innerHTML=lens();
  document.querySelector('[data-portion="'+q+'"]').focus({preventScroll:true});
 }
 if(month!==undefined){
  $('period').value=+month+5;change();window.scrollTo(0,0);
 }
});

// A calendar aligns the same day of each month. Only complete months enter the comparison.
function pulse(){
 const validDays=dayData().filter(o=>F.includes(o.m)&&o.status==='ok');
 const amounts=validDays.filter(o=>o.v>0).map(o=>o.v);
 if(F.length<3||amounts.length<6)return '';
 const mid=Math.ceil(median(amounts));
 const bins=[mid,mid*2,mid*5];
 const swatch=['#ebddce','#afcfcb','#65a8a6','#006d73','#a32348'];
 const dot='<i class="pay"></i>';
 const mark=o=>'<button data-tile="'+o.i+'" style="--row:'+(F.indexOf(o.m)+2)+';--col:'+(o.d+1)+';background:'+swatch[o.v===0?0:1+bins.filter(b=>o.v>b).length]+'" tabindex="'+(o===validDays[0]?0:-1)+'"'+
 tip(o.date+' · '+D.year+'\n'+tr('before')+'  '+money(o.v)+(o.est?' *':'')+'\n'+tr('returns')+'  '+money(o.refund)+'\n'+tr('income')+'  '+money(o.income))+'>'+(o.income>0?dot:'')+'</button>';
 const legend=swatch.map((c,i)=>'<span><i style="background:'+c+'"></i>'+(i===0?moneyDay(0):(i===4?'&gt; ':'≤ ')+money(bins[Math.min(2,i-1)]))+'</span>').join('');
 const axis=(row,col,label)=>'<b style="--row:'+row+';--col:'+col+'">'+label+'</b>';
 const labels=F.map((m,i)=>axis(i+2,1,e(shorts[m]))).join('')+Array.from({length:31},(_,i)=>axis(1,i+2,moneyDay(i+1))).join('');
 return '<div class="pulse"><div class="micro">'+T('rhythm')+' &nbsp; / &nbsp; '+cur+'</div><h2>'+T('pulseHeading')+'</h2>'+
 repeatNote(validDays)+'<div class="key">'+legend+'<span>'+dot+T('payMarker')+'</span></div>'+
 '<div class="daygrid" style="--rows:'+F.length+'">'+labels+validDays.map(mark).join('')+'</div>'+
 helper(T('pulseNote')+(validDays.some(o=>o.est)?' * '+T('included'):'')+' · '+T('pulseFull'))+'</div>';
}
document.addEventListener('keydown',ev=>{
 const cell=ev.target.closest('[data-tile]');
 if(!cell)return;
 const rotated=innerWidth<=680,dx=rotated?1:0;
 const move={ArrowRight:[dx,1-dx],ArrowLeft:[-dx,dx-1],ArrowDown:[1-dx,dx],ArrowUp:[dx-1,-dx]};
 if(!Object.hasOwn(move,ev.key))return;
 ev.preventDefault();
 const [y,x]=move[ev.key];
 const r=+cell.style.getPropertyValue('--row')+y,c=+cell.style.getPropertyValue('--col')+x;
 const target=[...document.querySelectorAll('[data-tile]')].find(o=>+o.style.getPropertyValue('--row')===r&&+o.style.getPropertyValue('--col')===c);
 if(target){cell.tabIndex=-1;target.tabIndex=0;target.focus()}
});
function repeatNote(series){
 if(F.length<4)return '';
 // Keep ties out of the numerator and all complete months in the denominator.
 const facts=[];
 for(const [field,key] of [['income','payRepeat'],['v','spendRepeat']]){
  const count=Array(32).fill(0);
  for(const m of F){
   const ranked=series.filter(o=>o.m===m&&o[field]>0).sort((a,b)=>b[field]-a[field]);
   if(ranked.length&&ranked[0][field]!==ranked[1]?.[field])count[ranked[0].d]++;
  }
  const freq=Math.max(...count);
  if(freq>F.length/2)facts.push('<p><bdi>'+moneyDay(count.indexOf(freq))+'</bdi><span>'+T(key,{k:moneyDay(freq),n:moneyDay(F.length)})+'</span></p>');
 }
 return facts.length?'<div class="repeats">'+facts.join('')+'</div>':'';
}
function printDates(){
 if(!print||!coverCalendar())return '';
 const {order,gross}=concentrate(dayData(),portion);
 let acc=0;
 const display=order.slice(0,10);
 return '<div class="bestdates"><h3>'+T('selectedDays')+'</h3>'+
 table([T('date'),T('before'),T('returns'),T('income'),T('accumulated')],display.map(o=>[e(o.date)+(o.est?' *':''),money(o.v),money(o.refund),money(o.income),pct((acc+=o.v)/gross)]))+
 helper(T('dayTotal')+' · '+cur+(display.some(o=>o.est)?' · * '+T('included'):''))+'</div>';
}
