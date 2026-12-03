// grafik.js - grafik daya utama (Chart.js + plugin zoom)
//   Sumbu X = waktu sungguhan, jadi posisi zoom tidak bergeser saat data baru masuk.
//   pitaPlugin   : warna latar sesuai kondisi tiap bagian
//   ambangPlugin : garis putus-putus ambang daya perangkat
//   penandaPlugin: garis emas + teks penanda kejadian
//   pilihPlugin  : kotak rentang yang diseret
//   Mode seret: "pilih" (pilih rentang) atau "geser" (pan). Zoom: tombol +/−, Ctrl+scroll, cubit.
if(window.ChartZoom)Chart.register(window.ChartZoom);

const grafik={mode:'pilih',jeda:false,pilih:null,seret:null};

// bagi sampel menjadi bagian-bagian berkondisi sama (putus juga bila ada jeda > 10 dtk)
function segmen(){
  const out=[];let s=0;
  for(let k=1;k<=rows.length;k++){
    const putus=k===rows.length||rows[k].status!==rows[s].status||rows[k].ts-rows[k-1].ts>10;
    if(!putus)continue;
    out.push({st:rows[s].status,i0:s,i1:k-1,t0:rows[s].ts,t1:rows[k-1].ts});s=k;
  }
  return out;
}
const jedaSampel=()=>{if(rows.length<2)return 1;const d=[];for(let k=1;k<rows.length;k++){const x=rows[k].ts-rows[k-1].ts;if(x>0&&x<10)d.push(x)}d.sort((a,b)=>a-b);return d.length?d[Math.floor(d.length/2)]:1};

const pitaPlugin={id:'pita',beforeDatasetsDraw(c){
  if(!rows.length)return;const {ctx,chartArea:a,scales:{x}}=c;const h=jedaSampel()*500;
  ctx.save();
  for(const g of segmen()){
    const x0=Math.max(a.left,x.getPixelForValue(g.t0*1000-h)),x1=Math.min(a.right,x.getPixelForValue(g.t1*1000+h));
    if(x1<=x0)continue;const col=warna(g.st);
    ctx.fillStyle=rgba(col,.13);ctx.fillRect(x0,a.top,x1-x0,a.bottom-a.top);
    ctx.fillStyle=col;ctx.fillRect(x0,a.top,x1-x0,3);
    if(x1-x0>56){ctx.font='600 11px "Plex Mono",monospace';ctx.textAlign='center';ctx.fillStyle=css('--muted');ctx.fillText(g.st,(x0+x1)/2,a.top+17)}
  }
  ctx.restore();
}};

const ambangPlugin={id:'ambang',afterDatasetsDraw(c){
  if(!prof)return;const {ctx,chartArea:a,scales:{y}}=c;const A=prof.ambang;const g={};
  [['mati','MATI','STANDBY'],['standby','STANDBY','IDLE'],['idle','IDLE','AKTIF']].forEach(([k,b,t])=>{(g[A[k]]=g[A[k]]||[]).push([b,t])});
  let xKanan=a.right,yLalu=null;
  for(const [v,pr] of Object.entries(g).sort((p,q)=>p[0]-q[0])){
    const py=y.getPixelForValue(+v);if(py<a.top||py>a.bottom)continue;
    const t=`${fmt(+v,v<10?2:1)} W  ${pr[0][0]} | ${pr[pr.length-1][1]}`;
    ctx.save();ctx.strokeStyle=css('--dim');ctx.setLineDash([5,5]);ctx.beginPath();ctx.moveTo(a.left,py);ctx.lineTo(a.right,py);ctx.stroke();ctx.setLineDash([]);
    ctx.font='11px "Plex Mono",monospace';const w=ctx.measureText(t).width;
    xKanan=(yLalu!==null&&Math.abs(yLalu-py)<16)?xKanan-w-16:a.right;xKanan=Math.max(xKanan,a.left+w+12);yLalu=py;
    ctx.fillStyle=css('--surface');ctx.fillRect(xKanan-w-10,py-15,w+8,14);
    ctx.fillStyle=css('--muted');ctx.textAlign='right';ctx.fillText(t,xKanan-6,py-4);ctx.restore();
  }
}};

const penandaPlugin={id:'penanda',afterDatasetsDraw(c){
  if(!penanda.length)return;const {ctx,chartArea:a,scales:{x}}=c;
  ctx.save();ctx.font='600 11px "Plex Sans",sans-serif';let lalu=-1e9,baris=0;
  for(const m of penanda){
    const px=x.getPixelForValue(m.ts*1000);if(px<a.left||px>a.right)continue;
    ctx.strokeStyle=css('--accent');ctx.lineWidth=1.5;ctx.setLineDash([2,3]);ctx.beginPath();ctx.moveTo(px,a.top+22);ctx.lineTo(px,a.bottom);ctx.stroke();ctx.setLineDash([]);
    const w=Math.min(ctx.measureText(m.teks).width,150)+12;baris=px-lalu<w+6?(baris+1)%3:0;lalu=px;
    const ty=a.top+24+baris*20;let tx=Math.min(px,a.right-w);
    ctx.fillStyle=css('--accent');ctx.fillRect(tx,ty,w,17);
    ctx.fillStyle=css('--accentInk');ctx.textAlign='left';ctx.fillText(m.teks.length>24?m.teks.slice(0,23)+'…':m.teks,tx+6,ty+12.5);
  }
  ctx.restore();
}};

const pilihPlugin={id:'pilih',afterDatasetsDraw(c){
  const {ctx,chartArea:a,scales:{x}}=c;let x0,x1;
  if(grafik.seret){x0=grafik.seret.x0;x1=grafik.seret.x1}
  else if(grafik.pilih){x0=x.getPixelForValue(grafik.pilih.t0*1000);x1=x.getPixelForValue(grafik.pilih.t1*1000)}
  else return;
  const l=Math.max(a.left,Math.min(x0,x1)),r=Math.min(a.right,Math.max(x0,x1));if(r<=l)return;
  ctx.save();ctx.fillStyle=rgba(css('--accent'),.2);ctx.fillRect(l,a.top,r-l,a.bottom-a.top);
  ctx.strokeStyle=css('--accent');ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(l,a.top);ctx.lineTo(l,a.bottom);ctx.moveTo(r,a.top);ctx.lineTo(r,a.bottom);ctx.stroke();ctx.restore();
}};

const chart=(typeof Chart==='undefined')?null:new Chart($('chart'),{type:'line',
  data:{datasets:[{data:[],parsing:{xAxisKey:'x',yAxisKey:'y'},borderColor:()=>css('--text'),borderWidth:1.4,tension:0,spanGaps:false,
    pointRadius:()=>rows.length<=600?2.4:0,pointHoverRadius:5,pointBorderWidth:0,
    pointBackgroundColor:c=>warna(c.raw?.st)}]},
  options:{animation:false,maintainAspectRatio:false,interaction:{mode:'nearest',axis:'x',intersect:false},
    plugins:{legend:{display:false},
      tooltip:{displayColors:false,backgroundColor:'#1C1C24',titleFont:{family:'Plex Mono'},bodyFont:{family:'Plex Sans'},
        callbacks:{title:it=>'Pukul '+jam(it[0].raw.x/1000),
          label:it=>{const r=it.raw.r;const t=[`Daya: ${fmt(r.p,1)} W`];
            if(r.p_mentah!=null&&Math.abs(r.p_mentah-r.p)>=0.05)t.push(`Terbaca sensor/LCD: ${fmt(r.p_mentah,1)} W`);
            return t.concat([`Kondisi: ${r.status}`,`Hasil baca ke-${rows.indexOf(r)+1}`])}}},
      zoom:{limits:{x:{min:'original',max:'original',minRange:10000}},
        zoom:{wheel:{enabled:true,modifierKey:'ctrl'},pinch:{enabled:true},mode:'x',onZoomComplete:()=>statusLive()},
        pan:{enabled:false,mode:'x',onPanComplete:()=>statusLive()}}},
    scales:{x:{type:'linear',title:{display:true,text:'Waktu (jam:menit:detik)',color:()=>css('--muted')},
        ticks:{color:()=>css('--muted'),maxTicksLimit:7,maxRotation:0,callback:v=>jam(v/1000),font:{family:'Plex Mono'}},grid:{color:()=>css('--line')}},
      y:{beginAtZero:true,title:{display:true,text:'Daya (watt)',color:()=>css('--muted')},ticks:{color:()=>css('--muted'),font:{family:'Plex Mono'}},grid:{color:()=>css('--line')}}}},
  plugins:[pitaPlugin,ambangPlugin,penandaPlugin,pilihPlugin]});

// isi grafik dari rows (dipanggil tampilan.js)
function gambarGrafik(){
  if(!chart)return;const d=[];
  rows.forEach((r,k)=>{if(k&&r.ts-rows[k-1].ts>10)d.push({x:(rows[k-1].ts+1)*1000,y:null});d.push({x:r.ts*1000,y:r.p,st:r.status,r})});
  chart.data.datasets[0].data=d;
  if(rows.length)chart.options.plugins.zoom.limits.x={min:rows[0].ts*1000,max:rows.at(-1).ts*1000,minRange:10000};
  chart.update('none');statusLive();
}
const diperbesar=()=>chart&&chart.isZoomedOrPanned&&chart.isZoomedOrPanned();
function statusLive(){
  const b=$('badgeLive');
  if(grafik.jeda){b.textContent='DIJEDA';b.classList.add('beku')}
  else if(diperbesar()){b.textContent='DIPERBESAR';b.classList.add('beku')}
  else{b.textContent='LIVE';b.classList.remove('beku')}
}
function zoomKe(t0,t1){if(!chart)return;chart.zoomScale('x',{min:t0*1000,max:t1*1000},'none');statusLive()}
function kembaliLive(){if(chart){chart.resetZoom('none')}if(grafik.jeda)aturJeda(false);statusLive()}

function aturMode(m){
  grafik.mode=m;
  $('modePilih').classList.toggle('on',m==='pilih');$('modePilih').setAttribute('aria-pressed',m==='pilih');
  $('modeGeser').classList.toggle('on',m==='geser');$('modeGeser').setAttribute('aria-pressed',m==='geser');
  if(chart){chart.options.plugins.zoom.pan.enabled=m==='geser';chart.update('none')}
  $('chart').style.touchAction=m==='geser'?'none':'pan-y';
}
function aturJeda(v){
  grafik.jeda=v;const b=$('btnJeda');b.setAttribute('aria-pressed',v);b.textContent=v?'Lanjutkan':'Jeda';statusLive();
  if(!v)ambilData();
}

// ---- seret untuk memilih rentang, klik pita untuk ringkasan satu kondisi
(function(){
  const cv=$('chart');
  const xKe=px=>chart.scales.x.getValueForPixel(px)/1000;
  cv.addEventListener('pointerdown',e=>{
    if(!chart||grafik.mode!=='pilih'||e.button>0)return;
    const a=chart.chartArea;if(e.offsetX<a.left||e.offsetX>a.right||e.offsetY<a.top||e.offsetY>a.bottom)return;
    grafik.seret={x0:e.offsetX,x1:e.offsetX,id:e.pointerId};
  });
  cv.addEventListener('pointermove',e=>{
    const s=grafik.seret;if(!s||s.id!==e.pointerId)return;
    s.x1=Math.max(chart.chartArea.left,Math.min(chart.chartArea.right,e.offsetX));
    if(Math.abs(s.x1-s.x0)>6&&!s.tangkap){try{cv.setPointerCapture(e.pointerId)}catch(_){ }s.tangkap=true}
    chart.draw();
  });
  const selesai=e=>{
    const s=grafik.seret;if(!s||s.id!==e.pointerId)return;grafik.seret=null;
    if(Math.abs(s.x1-s.x0)<=6){            // klik: pilih satu pita kondisi
      const t=xKe(s.x0);const g=segmen().find(g=>t>=g.t0-1&&t<=g.t1+1);
      if(g)aturPilihan(g.t0,g.t1,`Kondisi ${g.st}`);else chart.draw();
      return;
    }
    const t0=xKe(Math.min(s.x0,s.x1)),t1=xKe(Math.max(s.x0,s.x1));aturPilihan(t0,t1,'Rentang dipilih');
  };
  cv.addEventListener('pointerup',selesai);cv.addEventListener('pointercancel',()=>{grafik.seret=null;chart&&chart.draw()});
})();
