// grafik.js - grafik daya (Chart.js)
//   bandPlugin : warna latar sesuai kondisi tiap sampel
//   thrPlugin  : garis putus-putus ambang daya perangkat
//   chart      : grafik garis, 1 titik = 1 sampel PZEM
const bandPlugin={id:'bands',beforeDatasetsDraw(c){
  const {ctx,chartArea:a,scales:{x}}=c;if(!rows.length)return;
  const half=rows.length>1?(x.getPixelForValue(1)-x.getPixelForValue(0))/2:20;let s=0;
  for(let k=1;k<=rows.length;k++){
    if(k<rows.length&&rows[k].status===rows[s].status)continue;
    const st=rows[s].status,col=warna(st);
    const x0=Math.max(a.left,x.getPixelForValue(s)-half),x1=Math.min(a.right,x.getPixelForValue(k-1)+half);
    ctx.save();ctx.fillStyle=rgba(col,.14);ctx.fillRect(x0,a.top,x1-x0,a.bottom-a.top);ctx.fillStyle=col;ctx.fillRect(x0,a.top,x1-x0,4);
    if(x1-x0>50){ctx.font='600 12px system-ui';ctx.textAlign='center';ctx.fillText(st,(x0+x1)/2,a.top+18)}
    ctx.restore();s=k;}}};
const thrPlugin={id:'thr',afterDatasetsDraw(c){
  if(!prof)return;const {ctx,chartArea:a,scales:{y}}=c;const A=prof.ambang;const g={};
  [['mati','MATI','STANDBY'],['standby','STANDBY','IDLE'],['idle','IDLE','AKTIF']].forEach(([k,b,t])=>{(g[A[k]]=g[A[k]]||[]).push([b,t])});
  let xKanan=a.right,yLalu=null;
  for(const [v,pr] of Object.entries(g).sort((p,q)=>p[0]-q[0])){const py=y.getPixelForValue(+v);if(py<a.top||py>a.bottom)continue;
    const t=`${fmt(+v,v<10?2:1)} W: ${pr[0][0]} | ${pr[pr.length-1][1]}`;
    ctx.save();ctx.strokeStyle=css('--muted');ctx.setLineDash([6,5]);ctx.beginPath();ctx.moveTo(a.left,py);ctx.lineTo(a.right,py);ctx.stroke();ctx.setLineDash([]);
    ctx.font='11.5px system-ui';const w=ctx.measureText(t).width;
    xKanan=(yLalu!==null&&Math.abs(yLalu-py)<16)?xKanan-w-16:a.right;yLalu=py;   // geser label yang bertumpuk
    ctx.fillStyle=css('--card');ctx.fillRect(xKanan-w-10,py-15,w+8,14);
    ctx.fillStyle=css('--text');ctx.textAlign='right';ctx.fillText(t,xKanan-6,py-4);ctx.restore();}}};
const chart=(typeof Chart==='undefined')?null:new Chart(document.getElementById('chart'),{type:'line',
  data:{labels:[],datasets:[{data:[],borderColor:()=>css('--text'),borderWidth:1.5,tension:0,
    pointRadius:()=>rows.length<=600?2.3:0,pointHoverRadius:5,pointBorderWidth:0,pointBackgroundColor:c=>warna(rows[c.dataIndex]?.status)}]},
  options:{animation:false,maintainAspectRatio:false,interaction:{mode:'index',intersect:false},
    plugins:{legend:{display:false},tooltip:{displayColors:false,callbacks:{title:it=>'Pukul '+jam(rows[it[0].dataIndex].ts),
      label:it=>{const r=rows[it.dataIndex];return [`Daya: ${fmt(r.p,1)} W`,`Kondisi: ${r.status}`,`Sampel ke-${it.dataIndex+1}`]}}}},
    scales:{x:{title:{display:true,text:'Waktu (jam:menit:detik)',color:()=>css('--muted')},ticks:{color:()=>css('--muted'),maxTicksLimit:8,maxRotation:0},grid:{color:()=>css('--line')}},
            y:{beginAtZero:true,title:{display:true,text:'Daya (watt)',color:()=>css('--muted')},ticks:{color:()=>css('--muted')},grid:{color:()=>css('--line')}}}},
  plugins:[bandPlugin,thrPlugin]});
