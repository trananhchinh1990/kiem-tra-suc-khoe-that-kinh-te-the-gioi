/* Dung chung cho the-gioi.html va viet-nam.html: dinh dang so, khung thoi gian, bieu do, sang/toi, nut chuyen nhanh */
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const nf=(v,d=0)=>v==null||!isFinite(v)?"–":v.toLocaleString("vi-VN",{minimumFractionDigits:d,maximumFractionDigits:d});
const pc=(v,d=1,sign=false)=>v==null?"–":(sign&&v>0?"+":"")+nf(v,d)+"%";
const ym=s=>{const[a,b]=s.split("-");return b+"/"+a},dmy=s=>s.split("-").reverse().join("/");

/* ---------------- Khung thời gian ---------------- */
function wkey(s){const d=new Date(s+"T00:00:00Z"),k=(d.getUTCDay()+6)%7;d.setUTCDate(d.getUTCDate()-k);return d.toISOString().slice(0,10)}
const keyOf=(s,tf)=>tf=="D"?s:tf=="W"?wkey(s):tf=="M"?s.slice(0,7):s.slice(0,4);
const kLabel=(k,tf)=>tf=="D"?dmy(k):tf=="W"?"Tuần "+dmy(k):tf=="M"?ym(k):k;
function agg(dates,vals,tf,how="last",years=0){
 let i0=0;if(years){const last=new Date(dates[dates.length-1]);last.setFullYear(last.getFullYear()-years);const c=last.toISOString().slice(0,10);while(i0<dates.length&&dates[i0]<c)i0++}
 const x=[],v=[];let ck=null,s=0,n=0,lv=null;
 const push=()=>{if(ck!=null){x.push(ck);v.push(how=="mean"?(n?s/n:null):lv)}};
 for(let i=i0;i<dates.length;i++){const k=keyOf(dates[i],tf);if(k!==ck){push();ck=k;s=0;n=0;lv=null}const y=vals[i];if(y!=null){s+=y;n++;lv=y}}
 push();let j=0;while(j<v.length&&v[j]==null)j++;return{x:x.slice(j),v:v.slice(j)}}
const pStart=(k,tf)=>tf=="Y"?k+"-01":k.slice(0,7),pEnd=(k,tf)=>tf=="Y"?k+"-12":k.slice(0,7);
function bands(x,tf,pha,cur){const P=pha.map(p=>[p.bat_dau,p.ket_thuc]);if(cur&&cur.trang_thai=="xau")P.push([cur.bat_dau,"9999-12"]);
 const out=[];for(const[a,b]of P){let i0=-1,i1=-1;x.forEach((k,i)=>{if(pEnd(k,tf)>=a&&pStart(k,tf)<b){if(i0<0)i0=i;i1=i}});if(i0>=0)out.push([i0,i1])}
 out.sort((p,q)=>p[0]-q[0]);const mg=[];for(const r of out){const l=mg[mg.length-1];if(l&&r[0]<=l[1]+1)l[1]=Math.max(l[1],r[1]);else mg.push([...r])}return mg}

/* ---------------- Biểu đồ đường SVG ---------------- */
function chart(el,{x,series,bands=[],hlines=[],log=false,fmt=v=>nf(v),h=300,ymin=null,ymax=null,tf="M",areas=[],xlab=null}){
 const W0=Math.round(el.getBoundingClientRect().width)||820,w=Math.max(300,W0),sm=w<560;if(sm)h=Math.round(Math.min(h,w*.72));const m={l:sm?44:56,r:sm?8:14,t:12,b:26},iw=w-m.l-m.r,ih=h-m.t-m.b,n=x.length;
 const all=[...series.flatMap(s=>s.v),...areas.flatMap(a=>[...a.lo,...a.hi])].filter(v=>v!=null&&isFinite(v)&&(!log||v>0));
 if(!all.length){el.setAttribute("viewBox",`0 0 ${w} 60`);el.innerHTML=`<text x="${w/2}" y="34" text-anchor="middle">Chưa có số liệu cho khung này</text>`;return}
 let lo=ymin??Math.min(...all,...hlines.map(l=>l.y)),hi=ymax??Math.max(...all,...hlines.map(l=>l.y));
 const T=log?Math.log10:v=>v;let a=T(lo),b=T(hi);if(a==b){a-=1;b+=1}const pad=(b-a)*.05;if(ymin==null)a-=pad;if(ymax==null)b+=pad;
 const X=i=>m.l+(n<2?iw/2:i/(n-1)*iw),Y=v=>m.t+ih-(T(v)-a)/(b-a)*ih;
 let s="";
 for(const[i0,i1]of bands){const hw=n>1?iw/(n-1)/2:4;const x0=Math.max(m.l,X(i0)-hw),x1=Math.min(w-m.r,X(i1)+hw);s+=`<rect x="${x0}" y="${m.t}" width="${Math.max(2,x1-x0)}" height="${ih}" fill="var(--band)"/>`}
 let ticks=[];if(log){for(let e=Math.floor(a);e<=Math.ceil(b);e++)for(const k of[1,2,5]){const v=k*10**e;if(T(v)>=a&&T(v)<=b)ticks.push(v)}if(ticks.length<3){const st=niceStep((hi-lo)/4);ticks=[];for(let v=Math.ceil(lo/st)*st;v<=hi;v+=st)ticks.push(v)}}
 else{const st=niceStep((b-a)/5);for(let v=Math.ceil(a/st)*st;v<=b;v+=st)ticks.push(+v.toFixed(10))}
 for(const v of ticks)s+=`<line x1="${m.l}" x2="${w-m.r}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)"/><text x="${m.l-6}" y="${Y(v)+4}" text-anchor="end">${fmt(v)}</text>`;
 const yr=k=>k.slice(0,4),nY=new Set(x.map(yr)).size;
 const marks=x.map((k,i)=>[k,i]).filter(([k,i])=>nY>=3?(i==0||yr(x[i-1])!=yr(k)):(i==0||pStart(x[i-1],tf)!=pStart(k,tf)));
 if(marks.length>1&&marks[1][1]-marks[0][1]<n*0.05)marks.shift();
 const every=Math.max(1,Math.ceil(marks.length/(sm?6:12)));
 if(xlab)x.forEach((k,i)=>{s+=`<text x="${X(i)}" y="${h-8}" text-anchor="middle">${xlab(k,i)}</text>`});
 else marks.forEach(([k,i],j)=>{if(j%every==0){const p=pStart(k,tf);s+=`<text x="${X(i)}" y="${h-8}" text-anchor="middle">${nY>=3?yr(k):p.slice(5)+"/"+p.slice(2,4)}</text>`}});
 for(const ar of areas){const pts=ar.hi.map((v,i)=>X(i).toFixed(1)+","+Y(v).toFixed(1)).concat(ar.lo.map((v,i)=>[i,v]).reverse().map(([i,v])=>X(i).toFixed(1)+","+Y(v).toFixed(1)));s+=`<polygon points="${pts.join(" ")}" fill="${ar.c||"var(--acc)"}" opacity="${ar.o||.2}"/>`}
 for(const l of hlines)s+=`<line x1="${m.l}" x2="${w-m.r}" y1="${Y(l.y)}" y2="${Y(l.y)}" stroke="${l.c||"var(--mut)"}" stroke-dasharray="5 4"/>`+(l.t?`<text x="${m.l+4}" y="${Y(l.y)-4}" style="fill:${l.c||"var(--mut)"}">${l.t}</text>`:"");
 for(const se of series){let d="",pen=false;se.v.forEach((v,i)=>{if(v==null||!isFinite(v)||(log&&v<=0)){pen=false;return}d+=(pen?"L":"M")+X(i).toFixed(1)+","+Y(v).toFixed(1);pen=true});
  s+=`<path d="${d}" fill="none" stroke="${se.c||"var(--acc)"}" stroke-width="${se.w||1.8}" stroke-linejoin="round"/>`;
  if(n<=24)se.v.forEach((v,i)=>{if(v!=null)s+=`<circle cx="${X(i)}" cy="${Y(v)}" r="2.5" fill="${se.c||"var(--acc)"}"/>`})}
 s+=`<line class="cur" x1="0" x2="0" y1="${m.t}" y2="${m.t+ih}" stroke="var(--mut)" visibility="hidden"/>`;
 el.setAttribute("viewBox",`0 0 ${w} ${h}`);el.innerHTML=s;
 const tip=$("#tip"),cur=el.querySelector(".cur");
 const mv=(cx,cy)=>{const r=el.getBoundingClientRect(),px=(cx-r.left)/r.width*w;const i=Math.max(0,Math.min(n-1,Math.round((px-m.l)/iw*(n-1))));
  cur.setAttribute("x1",X(i));cur.setAttribute("x2",X(i));cur.setAttribute("visibility","visible");
  tip.innerHTML=`<b>${xlab?xlab(x[i],i):kLabel(x[i],tf)}</b> `+series.filter(se=>se.v[i]!=null).map(se=>(series.length>1?se.n+": ":"")+fmt(se.v[i])).join(" · ");
  tip.style.display="block";tip.style.left=Math.max(4,Math.min(cx+12,innerWidth-tip.offsetWidth-8))+"px";tip.style.top=cy-36+"px"};
 el.onmousemove=e=>mv(e.clientX,e.clientY);el.ontouchstart=e=>mv(e.touches[0].clientX,e.touches[0].clientY);el.ontouchmove=e=>mv(e.touches[0].clientX,e.touches[0].clientY);
 el.onmouseleave=el.ontouchend=()=>{tip.style.display="none";cur.setAttribute("visibility","hidden")};
}
function niceStep(r){const p=10**Math.floor(Math.log10(r)),f=r/p;return(f<1.5?1:f<3?2:f<7?5:10)*p}

/* ---------------- Giao diện sáng / tối ---------------- */
const THEMES=[["","◐ Tự động"],["light","☀ Sáng"],["dark","☾ Tối"]];
function paintTheme(){const t=document.documentElement.dataset.theme||"";$("#theme").textContent=THEMES.find(x=>x[0]==t)[1]}
$("#theme").onclick=()=>{const t=document.documentElement.dataset.theme||"",i=(THEMES.findIndex(x=>x[0]==t)+1)%3,n=THEMES[i][0];
 if(n)document.documentElement.dataset.theme=n;else delete document.documentElement.dataset.theme;try{n?localStorage.setItem("theme",n):localStorage.removeItem("theme")}catch(e){}paintTheme()};
paintTheme();

/* ---------------- Nút chuyển nhánh ---------------- */
try{const n=document.body.dataset.nhanh;if(n)localStorage.setItem("nhanh",n)}catch(e){}
