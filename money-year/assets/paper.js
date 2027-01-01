'use strict';
const $=id=>document.getElementById(id);
const D=JSON.parse($('data').textContent), L=D.locale, rtl=D.dir==='rtl';
document.documentElement.lang=L; document.documentElement.dir=D.dir;
const tr=(k,v={})=>D.text[k].replace(/\{([a-z]+)\}/g,(_,name)=>v[name]);
const e=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const prose=x=>e(x).replace(/(?<=\d) (?=\d{3}(?:\D|$)|[€$£₽¥%])/g,'\u00a0');
const T=(k,v)=>e(tr(k,v)), title=tr('name')+' · '+D.year;
document.title=title;
const months=Array.from({length:12},(_,i)=>i), days=months.map(i=>new Date(Date.UTC(2000,i,10)));
const mo=mode=>days.map(d=>new Intl.DateTimeFormat(L,{month:mode,calendar:'gregory',timeZone:'UTC'}).format(d));
const names=mo('long'), shorts=mo('short'), letters=mo('narrow');
const sea='#006c72',rose='#a3264b',clay='#c35525',fog='#b2c5c6',blue='#41678d',ink='#212521';
const helper=(s,cl='')=>'<div class="small '+cl+'">'+s+'</div>';
const sum=a=>a.reduce((x,y)=>x+y,0), maxA=a=>a.reduce((m,v)=>Math.max(m,Math.abs(v)),1);
const median=a=>{let b=a.slice().sort((x,y)=>x-y),n=b.length;return n?(b[(n-1)>>1]+b[n>>1])/2:0};
const opt=(i,x)=>'<option value="'+i+'">'+e(x)+'</option>';
const row=(a,b,cl='')=>'<div class="row '+cl+'"><span>'+a+'</span><bdi>'+b+'</bdi></div>';
const tip=s=>' data-tip="'+e(s)+'" aria-label="'+e(s)+'"';
const arraySum=(...a)=>months.map(i=>sum(a.map(s=>s[i])));
const neg=a=>a.map(v=>-v);
const mapLabel=k=>k==='expense'&&D.scope==='household'?'familycost':k;
const flows=['financing','capital','settlement','internal','outside','unknown'];
let C,R,A,M,F,period,strict,costs,incomes,pr,notes,scale,ed,cur,amt,fmt,view,lead,custom,print=false;
let projectMode='remaining',selected=[],independent=false,chartID=0,expanded=false;
const valid=i=>C.months[i]!=='gap';
const lab=i=>e(shorts[i])+(C.months[i]==='partial'?'*':'');
const money=(n,signed=false)=> (signed&&n>0?'+':'')+fmt.format((n||0)/scale);
const num=(n,signed=false)=> (signed&&n>0?'+':'')+amt.format((n||0)/scale);
const pct=x=>new Intl.NumberFormat(L,{style:'percent',maximumFractionDigits:1}).format(x);
const kind=k=>R.filter(r=>r.k===k);
const value=(rs,idx=M)=>sum(rs.filter(r=>idx.includes(r.m)).map(r=>r.v));
const arr=(rs,s=1)=>{let a=months.map(()=>0);for(let r of rs)a[r.m]+=r.v*s;return a};
const total=a=>sum(M.map(i=>a[i]));
function groups(rs,key='name',sign=1){
 const bins=new Map();
 for(const r of rs){if(!bins.has(r[key]))bins.set(r[key],[]);bins.get(r[key]).push(r)}
 return Array.from(bins,([name,items])=>({name,items,a:arr(items,sign),v:sign*value(items)}))
   .sort((a,b)=>b.v-a.v||a.name.localeCompare(b.name,L));
}
function selectView(){
 C=D.panels[+$('currency').value];cur=C.currency;scale=10**C.digits;
 const f={minimumFractionDigits:0,maximumFractionDigits:C.digits};
 fmt=new Intl.NumberFormat(L,{style:'currency',currency:cur,...f});amt=new Intl.NumberFormat(L,f);
 period=+$('period').value;
 let allData=C.months.every(x=>x==='ok');
 $('period').options[0].textContent=tr(allData?'year':'seen')+' '+D.year;
 M=period===0?months:period<=4?months.slice((period-1)*3,period*3):[period-5];
 if(!period&&months.some(valid))M=months.slice(months.find(valid),months.filter(valid).at(-1)+1);
 F=M.filter(i=>C.months[i]==='ok');
 view=$('period').selectedOptions[0].textContent;
 if(period)view+=' '+D.year;
 else if(M.length<12)view=names[M[0]]+(M.length>1?' – '+names[M.at(-1)]:'')+' '+D.year;
 let has=C.cells.some(a=>a[4]);
 $('switch').hidden=!has;strict=has&&$('strict').checked;custom=!period&&!strict;
 ed=custom?C.editorial:C.editorial.account?{lead:'accounts',account:C.editorial.account}:{};
 R=C.cells.filter(a=>M.includes(a[0])).map(([m,k,name,project,est,pos,v])=>
   ({m,k:strict&&est?'unknown':k,name,project:strict&&est?'':project,est,v}));
 incomes=groups(kind('income'));costs=groups(kind('expense'),'name',-1);
 pr=groups(R.filter(r=>r.project),'project');
 A=Object.fromEntries(['income','expense','work','tax',...flows].map(k=>[k,arr(kind(k),['expense','work','tax'].includes(k)?-1:1)]));
 A.totalCost=arraySum(A.expense,A.work,A.tax); A.margin=arraySum(A.income,neg(A.totalCost));A.net=arr(R);
 if((!period&&total(A.net)!==C.net)||total(A.margin)+sum(flows.map(k=>total(A[k])))!==total(A.net))throw Error('Reconciliation failed');
 const spec=ed.lead||'auto';
 lead=spec==='auto'? (pr.length>2?'projects':!incomes.length?'balance':incomes.length===1?'earnings':costs.length?'spending':'margin'):spec;
 if((lead==='projects'&&!pr.length)||(lead==='spending'&&!costs.length)||(lead==='earnings'&&!incomes.length))lead='balance';
 notes=ed.notes||[];
}
function table(headers,lines,cl=''){
 return '<div class="scroll"><table class="'+cl+'"><thead><tr>'+headers.map(a=>'<th scope="col">'+a+'</th>').join('')+'</tr></thead><tbody>'+
 lines.map(r=>'<tr><th scope="row">'+r[0]+'</th>'+r.slice(1).map(s=>'<td>'+s+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
}
const legend=ds=>'<div class="legend">'+ds.map(d=>'<span><i style="background:'+d.c+'"></i>'+e(d.n)+'</span>').join('')+'</div>';
function exact(ds){
 return '<details class="exact"><summary>'+T('inspect')+'</summary>'+table([T('month'),...ds.map(d=>e(d.n))],M.map(i=>[lab(i),...ds.map(d=>valid(i)?num(d.a[i]):'×')]))+'</details>';
}
function tidy(v){
 if(v<=0)return 1;
 const order=10**Math.floor(Math.log10(v));
 return [1,2,2.5,5,10].find(n=>n*order>=v)*order||10*order;
}
const rect=(x,y,w,h,c,more='')=>'<rect x="'+x+'" y="'+y+'" width="'+Math.max(0,w)+'" height="'+Math.max(0,h)+'" fill="'+c+'" '+more+'/>';
const path=(d,c,w=1,attr='')=>'<path stroke="'+c+'" d="'+d+'" stroke-width="'+w+'" fill="none" '+attr+'/>';
const txt=(x,y,v,anchor='middle',col=ink,w=400,size=12)=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'" fill="'+col+'" font-weight="'+w+'" text-anchor="'+anchor+'">'+e(v)+'</text>';
// Columns encode interval totals. All values in a chart share one linear scale.
function stripes(x,y,w,h){
 let d='';
 for(let n=0;n<w+h;n+=6){
   let y0=Math.min(h,n),x0=n-y0,x1=Math.min(w,n);
   d+='M'+(x+x0)+' '+(y+y0)+'L'+(x+x1)+' '+(y+n-x1)
 }
 return d;
}
function columns(ds,mode='pair',hero=false){
 if(!ds.length)return '';
 ds=ds.map(d=>({...d}));
 if(M.length===1)return ds.map(d=>row(e(d.n),money(d.a[M[0]]))).join('');
 const stack=mode==='stack',diff=mode==='diff',ref=mode==='med'&&F.length>=3?median(F.map(i=>ds[0].a[i])):null;
 const w=print?(hero?470:650):Math.max(260,Math.floor($('paper').clientWidth*(hero&&innerWidth>900?(coverCalendar()?.65:.52):1)));
 const h=print?218:w<470?245:hero?310:256,small=w<510,top=hero?48:30,bot=h-28;
 let vals=M.filter(valid).flatMap(i=>stack?[sum(ds.map(d=>d.a[i]))]:ds.map(d=>d.a[i]));
 const step=tidy((Math.max(...vals,0)-Math.min(...vals,0))/4);
 const upper=Math.max(Math.min(...vals,0)===0?step:0,Math.ceil(Math.max(0,...vals)/step)*step),lower=Math.floor(Math.min(0,...vals)/step)*step;
 const ticks=Array.from({length:Math.round((upper-lower)/step)+1},(_,j)=>lower+step*j);
 const tickFmt=new Intl.NumberFormat(L,{notation:Math.max(upper,-lower)/scale>=10000?'compact':'standard',maximumSignificantDigits:4});
 const tick=n=>tickFmt.format(Math.abs(n)<step/100?0:n/scale);
 const left=Math.max(29,Math.max(...ticks.map(v=>tick(v).length))*6.8+10),right=w-6,dx=(right-left)/M.length;
 const X=i=>left+(M.indexOf(i)+.5)*dx,Y=v=>bot-(v-lower)/(upper-lower)*(bot-top);
 let hinted=false,hatched=false,svg='',over='',id='stripe'+(++chartID);
 svg+='<defs><pattern id="'+id+'" width="5" height="5" patternUnits="userSpaceOnUse"><path d="M0 5L5 0" stroke="#887b72" opacity=".42"/></pattern></defs>';
 for(let v of ticks)svg+=path('M'+left+' '+Y(v)+'H'+right,v===0?ink:'#d9cbbf',v===0?1.2:.9)+txt(left-7,Y(v)+4,tick(v),'end','#655c53',400,11.5);
 const rank=i=>stack?sum(ds.map(d=>d.a[i])):Math.max(...ds.map(d=>Math.abs(d.a[i])));
 const bestF=F.filter(i=>rank(i)===Math.max(...F.map(rank)));
 const best=bestF.length===1?bestF[0]:null;
 const hi=hero&&ed.annotation?ed.annotation.month-1:best;
 for(let i of M){
   const x=X(i),gap=!valid(i),partial=C.months[i]==='partial',bw=Math.min(64,dx*(small?.74:.67));
   if(gap||partial)svg+=rect(x-dx*.42,top,dx*.84,bot-top,'url(#'+id+')');
   let base=0;
   if(gap)svg+=txt(x,(top+bot)/2,'×','middle','#55493c',600,16);
   else ds.forEach((d,j)=>{
     let v=d.a[i],b=stack?base:0,y1=Y(b),y2=Y(b+v);
     let ww=stack?bw:bw/ds.length,xx=x-bw/2+(stack?0:j*ww);
     svg+=rect(xx+0.5,Math.min(y1,y2),ww-1,Math.abs(y1-y2),diff&&v<0?rose:d.c,partial?'opacity=".65"':'');
     const est=d.estimated?.[i];
     if(stack&&est>0&&est<=v){
      hatched=true;
      svg+='<path stroke="#fff1e5" stroke-width="1.5" opacity=".8" d="'+
       stripes(xx+.5,Y(b+v),ww-1,Y(b+v-est)-Y(b+v))+'"/>';
     }
     base+=v
   });
   const label=(dx<40?letters:shorts)[i]+(partial?'*':'');
   svg+=txt(x,bot+18,label,'middle',i===hi?ink:'#645b52',i===hi?700:400,dx<36?11:12);
   let msg=names[i]+(gap?' · '+tr('missing'):partial?' · '+tr('partial'):'');
   if(!gap)msg+='\n'+ds.map(d=>d.n+'  '+money(d.a[i])).join('\n')+(stack?'\n'+tr('total')+'  '+money(base):'');
   over+='<g tabindex="0" role="img" '+tip(msg)+'>'+rect(x-dx/2,top-5,dx,bot-top+26,'transparent','class="target"')+'</g>';
 }
 if(ref!==null&&ref>0){
   svg+=path('M'+left+' '+Y(ref)+'H'+right,ink,1.3,'stroke-dasharray="4 3"');
 }
 if(hero&&hi!==null&&valid(hi)&&rank(hi)>0){
   const peakIndex=stack?0:ds.findIndex(d=>Math.abs(d.a[hi])===rank(hi));
   const v=stack?rank(hi):ds[peakIndex].a[hi],x=X(hi)+(stack?0:Math.min(64,dx*(small?.74:.67))*((peakIndex+.5)/ds.length-.5));
   const label=ed.annotation?ed.annotation.text:shorts[hi]+'  ·  '+money(v);
   const tooLong=label.length*7.7>right-left;
   const callout=tooLong?shorts[hi]+'  ·  '+money(v):label;
   const tx=Math.max(left+callout.length*3.9,Math.min(right-callout.length*3.9,x));
   if(callout.length*7.9<right-left){ hinted=!tooLong;
     svg+=txt(tx,15,callout,'middle',ink,650,12.5)+path('M'+tx+' 21 L'+x+' 33 V'+(Y(Math.max(0,v))-4),ink,.9);
   }
 }
 let hint=ref!==null&&ref>0?' · '+T('typical')+' '+money(ref):'';
 return '<div class="plot">'+legend(diff?[{n:tr('surplus'),c:sea},{n:tr('deficit'),c:rose}]:ds)+
 '<svg role="group" direction="ltr" aria-label="'+e(ds.map(d=>d.n).join(', ')+' · '+cur)+'" viewBox="0 0 '+w+' '+h+'">'+svg+over+'</svg>'+
 helper(cur+hint+(M.length!==F.length?' · '+T('legend'):'')+(hero&&ed.annotation&&!hinted?' · '+e(ed.annotation.text):'')+(hatched?' · '+T('strictNote'):''),'footline')+exact(ds)+'</div>';
}
function bars(groups,signed=false){
 const low=Math.min(0,...groups.map(g=>g.v)),high=Math.max(0,...groups.map(g=>g.v));
 const pos=v=>100*(v-low)/(high-low||1),zero=pos(0);
 return groups.map(g=>'<div class="barrow"><span>'+e(g.name)+'</span><div class="track">'+
 '<i style="left:'+Math.min(zero,pos(g.v))+'%;width:'+Math.abs(pos(g.v)-zero)+'%;background:'+(g.v<0?rose:sea)+'"></i>'+
 '<u style="left:'+zero+'%"></u></div><bdi>'+money(g.v,signed)+'</bdi></div>').join('');
}
function projectRows(){
 const extra=R.filter(r=>!r.project&&['income','work'].includes(r.k));
 return table([T('project')+' · '+cur,T('paid'),T('direct'),T('remaining')],[...pr,...(extra.length?[{name:tr('unassigned'),items:extra}]:[])].map(g=>{
 let rev=value(g.items.filter(r=>r.k==='income')),paid=-value(g.items.filter(r=>r.k==='work'));
 return [e(g.name),num(rev),num(paid),'<strong>'+num(rev-paid,true)+'</strong>']
 }));
}
function matrix(gs,project=false){
 const size=maxA(gs.flatMap(g=>g.a));
 return '<div class="matrix">'+table([T(project?'project':'source')+' · '+cur,...M.map(lab),T('total')],gs.map(g=>[e(g.name),...M.map(i=>{
 let v=g.a[i],content=!valid(i)?'×':v?num(v):'·';
 const a=.1+.45*Math.abs(v)/size,clr=v<0?'168,38,77':'0,125,133';
 let msg=names[i]+(C.months[i]==='partial'?' *':'')+'\n'+g.name+'  '+(valid(i)?money(v):tr('missing'));
 if(project&&valid(i))msg+='\n'+tr('paid')+'  '+money(value(g.items.filter(r=>r.k==='income'),[i]))+'\n'+tr('direct')+'  '+money(-value(g.items.filter(r=>r.k==='work'),[i]));
 return '<span tabindex="0"'+tip(msg)+' style="background:rgba('+clr+','+(v?a:0)+')">'+content+'</span>';
 }),'<strong>'+num(g.v)+'</strong>']),'calendar')+'</div>';
}
function bridge(){
 let steps=[],last=0;
 function add(k,v,sub=false){if(v||sub)steps.push({k:mapLabel(k),from:sub?0:last,to:sub?v:last+v,v,sub});
 if(!sub)last+=v}
 for(const k of ['income','work','tax','expense'])add(k,total(A[k])*(k==='income'?1:-1));
 if(flows.some(k=>total(A[k]))&&last)add('margin',last,true);
 for(const k of flows)add(k,total(A[k]));
 add('net',last,true);
 const lo=Math.min(...steps.map(d=>d.to),0),hi=Math.max(...steps.map(d=>d.to),0),x=v=>100*(v-lo)/(hi-lo||1);
 return '<div class="cascade">'+steps.map(s=>'<div class="barrow '+(s.sub?'sub':'')+'"><span>'+T(s.k)+'</span><div class="track">'+
 '<i style="left:'+Math.min(x(s.from),x(s.to))+'%;width:'+Math.abs(x(s.from)-x(s.to))+'%;background:'+(s.sub?ink:s.v<0?rose:sea)+'"></i>'+
 '<u style="left:'+x(0)+'%"></u><u class="guide" style="left:'+x(s.to)+'%"></u></div><bdi>'+money(s.v,true)+'</bdi></div>').join('')+'</div>';
}
function chapter(k,ttl,body,content){
 const part=ed.chapters?.[k];
 return '<section id="'+k+'"><div class="chapter">'+T(k)+'</div><h2>'+(part?prose(part.title):ttl)+'</h2>'+
 (part?'<p class="intro">'+prose(part.body)+'</p>':'')+body+content+'</section>';
}
const asSeries=(k,c)=>({n:tr(mapLabel(k)),a:A[k],c});
const pair=()=>[asSeries('income',sea),asSeries('totalCost',rose)];
function coverArt(){
 if(M.length===1&&lead!=='accounts')return '<h3>'+T('onePeriod')+'</h3>'+bridge();
 let series=[],mode='pair';
 if(lead==='accounts'){
  const acct=ed.account;
  return '<h3>'+T('accountsChart')+'</h3>'+helper(T('accountInfo'))+
   columns([{n:acct.label,a:acct.series,c:rose},{n:tr('combinedTotal'),a:A.net,c:sea}],'pair',true);
 }
 if(lead==='projects')return '<h3>'+T('chartProjects')+'</h3>'+helper(T('remaining')+' · '+cur)+bars(pr.slice(0,7),true)+(pr.length>7?'<a class="link" href="#projects">'+T('projects')+' ('+pr.length+') ↓</a>':'');
 if(lead==='spending'){
   const picks=ed.focus?.length?ed.focus.map(n=>costs.find(g=>g.name===n)).filter(Boolean):costs.slice(0,1);
   const other=costs.filter(g=>!picks.includes(g));
   if(other.length)series.push({n:tr('others'),a:months.map(i=>sum(other.map(g=>g.a[i]))),c:fog});
   series.push(...picks.map((g,i)=>({n:g.name,a:g.a,c:i?sea:rose,estimated:strict?null:arr(g.items.filter(r=>r.est),-1)})));
   mode='stack';
   if(series.some(d=>d.a.some(v=>v<0))||series.length<2){series=[asSeries('expense',sea)];mode='med'}
 }else if(lead==='earnings')series=pair();
 else {series=[asSeries(lead==='balance'?'net':'margin',sea)];mode='diff'}
 return '<h3>'+T(lead==='spending'&&D.scope==='household'?'familycost':{spending:'chartSpend',earnings:'chartEarn',margin:'chartMargin',balance:'chartBalance'}[lead])+'</h3>'+columns(series,mode,true);
}
// Paths describe a stock-like cumulative change, never the isolated monthly amounts.
function trajectory(){
 if(M.length<4||F.length!==M.length||!R.length||M.every(i=>A.net[i]===A.margin[i]))return '';
 const running=a=>{let v=0;return a.map(n=>v+=n)};
 const ds=[{a:running(A.margin),n:tr('marginShort'),c:sea},{a:running(A.net),n:tr('netShort'),c:rose}];
 const w=print?665:$('paper').clientWidth,small=w<630||ds.some(d=>d.n.length>28||money(d.a[M.at(-1)]).length>28),h=print?151:small?219:260,b=h-27,t=18;
 const values=ds.flatMap(d=>d.a),hi=Math.max(0,...values),lo=Math.min(0,...values),step=tidy((hi-lo)/4);
 const min=Math.floor(lo/step)*step,max=Math.ceil(hi/step)*step;
 const fmtAxis=new Intl.NumberFormat(L,{notation:Math.max(-min,max)/scale>=10000?'compact':'standard',maximumSignificantDigits:4});
 const ticks=Array.from({length:Math.round((max-min)/step)+1},(_,i)=>min+i*step);
 const left=Math.max(...ticks.map(v=>fmtAxis.format(v/scale).length))*6.5+11;
 const x2=w-(small?7:Math.min(w*.45,Math.max(145,...ds.map(d=>Math.max(d.n.length,money(d.a[M.at(-1)]).length)*8.5+24))));
 const dx=(x2-left)/M.length,X=i=>left+dx*(i+1),Y=v=>t+(max-v)*(b-t)/(max-min||1);
 let s='',targets='';
 for(let v of ticks)s+=path('M'+left+' '+Y(v)+'H'+x2,v===0?ink:'#d9cbbf')+txt(left-7,Y(v)+4,fmtAxis.format(v/scale),'end','#655c53',400,11);
 const last=M.at(-1),order=ds.slice().sort((a,b)=>b.a[last]-a.a[last]);
 let labelY=Math.max(14,Math.min(b-47,Y(order[0].a[last])-3));
 for(const [j,d] of order.entries()){
  const end=Y(d.a[last]);
  let curve='M'+left+' '+Y(0);
  M.forEach((i,k)=>curve+='L'+X(k)+' '+Y(d.a[i]));
  s+=path(curve,d.c,2.5,d===ds[1]?'stroke-dasharray="6 3"':'');
  M.forEach((i,k)=>s+='<circle cx="'+X(k)+'" cy="'+Y(d.a[i])+'" r="'+(i===last?4:2.6)+'" fill="'+d.c+'"/>');
  if(!small){
   let y=j?Math.min(b-4,Math.max(labelY+38,end-3)):labelY;
   s+=path('M'+(x2+5)+' '+end+' L'+(x2+15)+' '+(y+2),d.c)+txt(x2+19,y,d.n,'start',d.c,650,12)+txt(x2+19,y+16,money(d.a[last],true),'start',d.c,600,13);
  }
 }
 M.forEach((i,k)=>{
  s+=txt(X(k),b+18,(dx<40?letters:shorts)[i],i===last&&small?'end':'middle','#645b52',400,11);
  const msg=names[i]+'\n'+ds.map(d=>d.n+'  '+money(d.a[i],true)).join('\n');
  targets+='<g role="img" tabindex="0"'+tip(msg)+'>'+rect(X(k)-dx/2,t,Math.min(dx,w-X(k)+dx/2),b-t,'transparent','class="target"')+'</g>';
 });
 return '<div class="plot trajectory"><h3>'+T('trajectory')+'</h3>'+helper(T('rolling',{currency:cur}))+
 (small?legend(ds.map(d=>({...d,n:d.n+' '+money(d.a[last],true)}))):'')+
 '<svg direction="ltr" role="group" aria-label="'+T('trajectory')+'" viewBox="0 0 '+w+' '+h+'">'+s+targets+'</svg>'+exact(ds)+'</div>';
}
function synopsis(flags,warning){
 const net=total(A.net),margin=total(A.margin),inc=total(A.income),other=net-margin;
 const un=-value(kind('unknown').filter(r=>r.v<0));
 const gaps=F.filter(i=>A.margin[i]<0);
 const incoming=value(kind('unknown').filter(r=>r.v>0));
 let headline;
 if(F.length<M.length)headline=T('gapTitle',{n:F.length,total:M.length});
 else if(incoming>0&&incoming>=Math.max(Math.abs(margin),un))headline=T('missingIn',{n:money(incoming)});
 else if(un>0&&un>=Math.abs(margin))headline=T('openTitle',{n:money(un)});
 else if(lead==='accounts')headline=T('sumTitle',{n:money(net,true)});
 else if(!incomes.length)headline=T('noIncome');
 else if(lead==='projects'&&pr[0]?.v>0&&pr[0].v!==pr[1]?.v)headline=T('best',{name:pr[0].name});
 else if(gaps.length&&F.length>=3)headline=T('squeeze',{n:gaps.length,total:F.length});
 else if(costs[0]?.v>0&&costs[0].v!==costs[1]?.v)headline=T('topSpend',{name:costs[0].name});
 else headline=T('sumTitle',{n:money(net,true)});
 const deck=(!inc&&!costs.length)?T('flowNote'):other||margin<0?
 T('difference',{net:money(margin,true),other:money(other,true)}):T('known',{inc:money(inc),net:money(margin)});
 let side=lead==='spending'&&ed.focus?.length?ed.focus.map(n=>costs.find(g=>g.name===n)).filter(Boolean):[];
 if(lead==='accounts'&&M.length>1)side=[{name:ed.account.label,v:total(ed.account.series)},{name:tr('combinedTotal'),v:total(A.net)}];
 let prominent=side.length?side.map(g=>row(e(g.name),money(g.v,lead==='accounts'),'large')).join(''):
 row(T(M.length===1?'margin':lead==='balance'?'net':'margin'),money(lead==='balance'&&M.length>1?net:margin,true),'large');
 let amountEst=sum(R.filter(r=>r.est).map(r=>Math.abs(r.v)));
 const fact=notes.length?'<p class="asideNote">'+prose(notes[0])+'</p>':'';
 const dial=coverCalendar();
 let supplemental='<div class="moreOnLead">'+(dial?'<div class="lead"><div>'+coverArt()+'</div><aside><div class="eyebrow">'+T('periodEnd')+' · '+cur+'</div>'+prominent+fact+'</aside></div>'+dayTable():
   (fact?'<div class="quote">'+fact+'</div>':'')+(lead==='accounts'&&side.length?'<div class="sides">'+prominent+'</div>':''))+'</div>';
 const unknown=(un?helper(T('withheld')+' · '+money(un)):'')+(incoming?helper(T('unknownIn')+' · '+money(incoming)):'');
 return makeHero(ed.headline?prose(ed.headline):headline,ed.deck?prose(ed.deck):deck,flags,warning)+unknown+supplemental+

 (amountEst?'<div class="uncertain">'+T('estimate')+' <bdi>'+money(amountEst)+'</bdi>. '+(strict?T('knownOnly'):'<button data-toggle="strict">'+T('strict')+' ↗</button>')+'</div>':'');
}
function driver(){
 if(F.length<3||costs.length<2)return '';
 const high=Math.max(...F.map(i=>A.expense[i])),peaks=F.filter(i=>A.expense[i]===high);
 if(peaks.length!==1||high<=0)return '';
 const p=peaks[0],others=F.filter(i=>i!==p),avg=a=>sum(others.map(i=>a[i]))/others.length;
 let groups=costs.map(g=>({name:g.name,v:g.a[p]-avg(g.a)})).filter(d=>Math.abs(d.v)>=.5).sort((a,b)=>Math.abs(b.v)-Math.abs(a.v));
 if(!groups.length)return '';
 let top=groups.slice(0,4);
 if(groups.length>4)top.push({name:tr('others'),v:sum(groups.slice(4).map(g=>g.v))});
 return '<div class="driver"><div><h3>'+T('driver')+'</h3>'+helper(T('vs',{month:names[p],n:others.length}))+
 '<bdi class="stat">'+money(high-avg(A.expense),true)+'</bdi></div><div>'+bars(top,true)+'</div></div>';
}
function mini(g,j,lo,hi){
 const x=i=>7+(M.indexOf(i)+.5)*286/M.length,y=v=>8+58*(hi-v)/(hi-lo||1);
 let w=Math.min(30,193/M.length),peak=Math.max(...F.map(i=>g.a[i]));
 let chart=path('M6 '+y(0)+'H294',ink);
 for(let i of M){
 let n=g.a[i],h=Math.abs(y(n)-y(0));
 if(valid(i))chart+=rect(x(i)-w/2,Math.min(y(n),y(0)),w,h,n<0?rose:n===peak&&peak>0&&F.includes(i)?sea:'#7fa7ab');
 else chart+=txt(x(i),35,'×');
 chart+=txt(x(i),83,C.months[i]==='partial'?'*':letters[i],'middle','#605951',400,11);
 }
 const hint=g.name+'\n'+M.map(i=>shorts[i]+(C.months[i]==='partial'?'*':'')+'   '+(valid(i)?money(g.a[i]):'×')).join('\n');
 return '<button class="mini" aria-pressed="'+selected.includes(j)+'" data-idx="'+j+'"'+tip(hint)+'><span class="row"><strong>'+e(g.name)+'</strong><bdi>'+money(g.v)+'</bdi></span><svg direction="ltr" viewBox="0 0 300 88">'+chart+'</svg></button>';
}
function tiles(){
 const top=costs.slice(0,expanded||print?costs.length:6),vals=costs.flatMap(g=>g.a);
 const one=selected.map(i=>costs[i]);
 return '<div class="controls"><h3>'+T('change')+'</h3><div class="switcher">'+['shared','own'].map((k,i)=>'<button data-scale="'+i+'" aria-pressed="'+(!!i===independent)+'">'+T(k)+'</button>').join('')+'</div></div>'+
 helper((print?T(independent?'own':'shared'):T(independent?'ownNote':'sharedNote'))+(!print&&independent?' '+T('select')+'.':'')+(F.length<M.length?' '+T('legend'):''))+
 '<div class="tiles">'+top.map((g,j)=>{const a=independent?g.a:vals;return mini(g,j,Math.min(0,...a),Math.max(0,...a))}).join('')+'</div>'+
 (costs.length>6&&!expanded?'<button class="link" data-expand="1">'+T('expand')+' ('+(costs.length-6)+') ↓</button>':'')+
 (one.length?'<div id="comparison"><div class="controls"><h3>'+T('compare')+'</h3><button class="link" data-clear="1">'+T('clear')+'</button></div>'+columns(one.map((g,i)=>({a:g.a,n:g.name,c:i?rose:sea})))+'</div>':'');
}
function scenario(){
 if(costs.length<2||!costs.some(g=>g.v>0))return '';
 return '<div class="experiment"><div><h3>'+T('whatIf')+'</h3>'+helper(T('whatIfNote'))+'</div><div><select id="omit" aria-label="'+T('excl')+'">'+
 opt(-1,tr('pick'))+costs.map((g,j)=>g.v>0?opt(j,g.name):'').join('')+'</select><div id="outcome" aria-live="polite"></div></div></div>';
}
function spending(){
 let intro=row(T('before'),money(-value(kind('expense').filter(r=>r.v<0))))+row(T('returns'),money(value(kind('expense').filter(r=>r.v>0))))+row(T('total'),money(total(A.expense)),'last');
 return chapter('spending',T(D.scope==='household'?'familycost':M.length===1?'expense':'costs'),'<div class="duo"><div>'+bars(costs)+'</div><div>'+intro+
 (F.length>1?row(T('typical')+' · '+T('month'),money(median(F.map(i=>A.expense[i])))):'')+'</div></div>',
 (lead!=='spending'&&M.length>1?columns([asSeries('expense',sea)],'med'):'')+
 (costs.some(g=>g.a.some(n=>n<0))?helper(T('negative')):'')+driver()+
 (M.length>1&&costs.length>1?'<div id="tiles">'+tiles()+'</div>':'')+scenario());
}
function earning(){
 const single=incomes.length===1;
 let sn=F.length>1?helper(T('singleNote',{v:money(median(F.map(i=>A.income[i]))),n:F.length})):'';
 let detail=(incomes.length>1&&total(A.income)>0&&incomes.every(g=>g.v>=0)?row(T('share'),pct(incomes[0].v/total(A.income))):'')+
 row(T('afterTax'),money(total(A.income)-total(A.work)-total(A.tax)))+
 (F.length>1?row(T('shortfall'),F.filter(i=>A.margin[i]<0).length+' / '+F.length):'');
 const work=groups([...kind('work'),...kind('tax')],'name',-1);
 return chapter('earnings',T(M.length===1?'sources':single?'single':'sources'),
 '<div class="duo"><div>'+(single?row(e(incomes[0].name),money(incomes[0].v),'large'):bars(incomes))+(kind('income').some(r=>r.v<0)?helper(T('nominal')):'')+sn+'</div><div>'+detail+'</div></div>',
 (M.length>1?(lead!=='earnings'?columns(pair()):single?columns([asSeries('margin',sea)],'diff'):columns([asSeries('income',sea)],'med')):'')+
 (!single&&M.length>1?matrix(incomes):'')+(work.length?'<h3 class="subhead">'+T('work')+' · '+T('tax')+'</h3>'+bars(work):''));
}
function projectCalendar(){
 const modes=['remaining','paid','direct'];
 const current=pr.map(g=>{
   let items=projectMode==='remaining'?g.items:g.items.filter(r=>r.k===(projectMode==='paid'?'income':'work'));
   let sign=projectMode==='direct'?-1:1;
   return {...g,a:arr(items,sign),v:sign*value(items)};
 });
 return '<div class="controls"><h3>'+T('timeline')+'</h3><div class="switcher">'+
 modes.map(k=>'<button data-mode="'+k+'" aria-pressed="'+(projectMode===k)+'">'+T(k)+'</button>').join('')+
 '</div></div>'+helper(T(projectMode)+' · '+cur+(F.length===M.length?'':' · '+T('legend')))+matrix(current,true);
}
function projects(){
 return chapter('projects',T('proceeds'),helper(T('projectNote')),(lead!=='projects'?rankShift():'')+projectRows()+
 (M.length>1?'<div id="projectcal">'+projectCalendar()+'</div>':''));
}
function balance(){
 const other=flows.filter(k=>kind(k).length);
 let gross=other.length?'<h3 class="subhead">'+T('ledger')+'</h3>'+table([cur,T('in'),T('out'),T('diff')],other.map(k=>{
 let r=kind(k);
 return [T(k),num(value(r.filter(x=>x.v>0))),num(-value(r.filter(x=>x.v<0))),num(value(r),true)];
 }))+helper(T('cutoff')):'';
 let pos='';
 if(!period&&C.positions){
 const [[c0,d0],[c1,d1]]=C.positions;
 pos='<h3 class="subhead">'+T('position')+'</h3>'+table([cur,T('start'),T('end'),T('diff')],[[T('cash'),num(c0),num(c1),num(c1-c0,true)],[T('debt'),num(d0),num(d1),num(d1-d0,true)]])+helper(T('scopeText'));
 }
 let main=((M.length===1&&lead!=='accounts')||!R.length?'':bridge());
 return chapter('balance',T(M.length===1||!R.length?'balance':'bridge'),main,
 gross+pos+(notes.length>1?'<div class="notes"><h3>'+T('note')+'</h3>'+notes.slice(1).map(s=>'<p>'+prose(s)+'</p>').join('')+'</div>':''));
}
function coverage(){
 const marks={ok:'✓',gap:'×',partial:'*','-':'·'};
 return '<footer id="coverage"><h3>'+T('coverage')+' · '+cur+'</h3>'+
 table([T('accounts'),...M.map(lab),...(period?[]:[T('count')+' · '+D.year])],C.accounts.map((g,i)=>['#'+(i+1),...M.map(m=>marks[g.months[m]]),...(period?[]:[g.count])]),'audit')+
 helper(T('coverageKey'))+helper(T(C.verified?'checked':'unchecked')+' · '+T('seen')+' · '+D.year)+
 '<p>'+T('sourceNote')+' '+(D.panels.length>1?T('separate')+' ':'')+T('sensitive')+'</p></footer>';
}
function render(){
 selectView();chartID=0;
 const empty=!M.some(valid);
 const body={};
 if(!period&&C.positions)body.balance=balance;
 if(R.length){
 if(costs.length)body.spending=spending;
 if(incomes.length)body.earnings=earning;
 if(pr.length)body.projects=projects;
 if(lead==='accounts'||M.length!==1||flows.some(k=>kind(k).length)||notes.length>1||ed.chapters?.balance)body.balance=balance
 }
 const keys=['balance','accounts'].includes(lead)?['balance','spending','earnings','projects']:lead==='projects'?['projects','earnings','spending','balance']:lead==='spending'?['spending','earnings','projects','balance']:['earnings','projects','spending','balance'];
 const active=keys.filter(k=>body[k]);
 const river=R.length?flowFeature():'';
 $('nav').innerHTML=['overview',...(river?['flow']:[]),...active,'coverage'].map(k=>'<a href="#'+k+'">'+T(k)+'</a>').join('');
 const flags=[view,cur,strict?tr('strict'):R.some(r=>r.est)?tr('included'):null].filter(Boolean).join('   /   ');
 const warning=[...(F.length<M.length?[tr('partialNote')]:[]),...D.omissions];
 const caution=warning.map(e).join(' ');
 const article=R.length?synopsis(flags,caution):'<div class="no-data"><div class="eyebrow">'+e(flags)+'</div><h1>'+T(empty?'noData':'zero')+'</h1><p class="limits">'+caution+'</p></div>';
 $('paper').innerHTML='<article id="overview">'+article+'</article>'+river+(R.length?pulse():'')+
 active.map(k=>body[k]()).join('')+coverage();
 if(print&&$('spending'))$('spending').insertAdjacentHTML('beforeend',printDates());
 const b=$('balance');
 if(b&&R.length)(b.querySelector('.intro')||b.querySelector('h2')).insertAdjacentHTML('afterend',trajectory());
 if(!coverCalendar()&&calendarPossible()&&dayData().filter(d=>d.v).length>65&&$('spending')){
   $('spending').insertAdjacentHTML('beforeend','<div class="hero circular extra"><div class="opening"><div class="micro">'+T('yearArt')+'</div><h2>'+T('concentration')+'</h2><p class="intro">'+T('spendNote')+'</p><div id="lens">'+lens()+'</div></div><div class="heroArt"><div id="wheelArt">'+wheelArt()+'</div>'+wheelExplain()+'</div></div>'+dayTable())
 }
 document.querySelectorAll('section').forEach((s,i)=>s.querySelector('.chapter').prepend(String(i+1).padStart(2,'0')+'   /   '));
}
function change(){
 $('tip').hidden=true;portion=50;chosenDay=null;flowView='all';selected=[];projectMode='remaining';independent=false;expanded=false;render();
}
function pop(el,x,y){
 const node=$('tip');
 if(!el||print){node.hidden=true;return}
 node.textContent=el.dataset.tip;node.hidden=false;
 const b=el.getBoundingClientRect();
 const left=x??b.left+b.width/2,top=y??b.bottom;
 node.style.left=Math.max(6,Math.min(innerWidth-node.offsetWidth-6,left+12))+'px';
 node.style.top=Math.max(4,top+node.offsetHeight+14>innerHeight?top-node.offsetHeight-10:top+12)+'px';
}
$('name').textContent=tr('name');$('special').textContent=tr('special');
$('issue').innerHTML=(D.demo?'<span>'+T('demo')+'</span>':'')+T(D.scope)+' <strong>'+D.year+'</strong>';
$('currency').innerHTML=D.panels.map((p,i)=>opt(i,p.currency)).join('');
$('currency').hidden=D.panels.length===1;
$('period').innerHTML=opt(0,tr('year'))+[1,2,3,4].map(q=>opt(q,tr('quarter',{q}))).join('')+names.map((n,i)=>opt(i+5,n)).join('');
for(let k of ['currency','period','strict']){$(k).setAttribute('aria-label',tr(k));$(k).onchange=change}
$('switch').querySelector('span').textContent=tr('strict');
$('print').textContent=tr('print');$('print').onclick=()=>window.print();
document.addEventListener('change',ev=>{
 if(ev.target.id==='omit'){
 const g=costs[+ev.target.value];
 $('outcome').innerHTML=g?row(T('actual'),money(total(A.margin),true))+row(T('scenario'),money(total(A.margin)+g.v,true),'last'):'';
 }
});
document.addEventListener('click',ev=>{
 const btn=ev.target.closest('button');
 if(!btn)return;
 pop(null);const d=btn.dataset;
 if(d.toggle){$('strict').checked=true;change();return}
 if(d.mode){
   projectMode=d.mode;$('projectcal').innerHTML=projectCalendar();
   $('projectcal').querySelector('[data-mode="'+d.mode+'"]').focus({preventScroll:true});return
 }
 if(!btn.closest('#tiles'))return;
 if(d.idx!==undefined){const j=+d.idx; selected=selected.includes(j)?selected.filter(i=>i!==j):[...selected,j].slice(-2)}
 if(d.expand)expanded=true;
 if(d.clear)selected=[];
 if(d.scale!==undefined)independent=!!+d.scale;
 $('tiles').innerHTML=tiles();
 const focus=d.idx!==undefined?'[data-idx="'+d.idx+'"]':d.scale!==undefined?'[data-scale="'+d.scale+'"]':'.mini';
 $('tiles').querySelector(focus)?.focus({preventScroll:true});pop(null);
 if(selected.length&&d.idx!==undefined)$('comparison')?.scrollIntoView({block:'nearest'});
});
document.addEventListener('pointermove',ev=>{if(ev.pointerType==='mouse')pop(ev.target.closest('[data-tip]'),ev.clientX,ev.clientY)});
document.addEventListener('pointerdown',ev=>{if(ev.pointerType!=='mouse')pop(ev.target.closest('[data-tip]'),ev.clientX,ev.clientY)});
document.addEventListener('focusin',ev=>pop(ev.target.closest('[data-tip]')));
document.addEventListener('focusout',()=>pop(null));
document.addEventListener('keydown',ev=>{if(ev.key==='Escape')pop(null)});
addEventListener('scroll',()=>pop(null),true);
function redraw(){
 const current=$('omit')?.value;
 render();
 if(current&&$('omit')){$('omit').value=current;$('omit').dispatchEvent(new Event('change',{bubbles:true}))}
}
let timer,lastWidth=innerWidth;
addEventListener('resize',()=>{if(!print&&lastWidth!==innerWidth){lastWidth=innerWidth;clearTimeout(timer);timer=setTimeout(redraw,120)}});
addEventListener('beforeprint',()=>{print=true;redraw()});
addEventListener('afterprint',()=>{print=false;redraw()});
change();
