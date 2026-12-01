// analisis.js - mengolah data yang sudah ada di halaman
//   aturPilihan()/isiPilihan()  ringkasan rentang yang diseret atau pita yang diklik
//   hitungSimulasi()            perkiraan biaya per bulan/tahun dari slider
//   ambilBanding()              grafik pembanding dua perangkat

// ---------------------------------------------------------- ringkasan rentang
function ringkas(t0,t1){
  const r=rows.filter(x=>x.ts>=t0-0.01&&x.ts<=t1+0.01);if(!r.length)return null;
  let e=0;const dur={};
  for(let k=1;k<r.length;k++){const d=r[k].ts-r[k-1].ts;if(d>0&&d<10){e+=(r[k-1].p||0)*d;dur[r[k-1].status]=(dur[r[k-1].status]||0)+d}}
  const ps=r.map(x=>x.p||0),avg=a=>a.reduce((s,x)=>s+x,0)/a.length;
  const dom=Object.entries(dur).sort((a,b)=>b[1]-a[1])[0];
  const kwh=e/3.6e6;
  return {n:r.length,t0:r[0].ts,t1:r.at(-1).ts,lama:r.at(-1).ts-r[0].ts,rata:avg(ps),min:Math.min(...ps),maks:Math.max(...ps),
    v:avg(r.map(x=>x.v||0)),i:avg(r.map(x=>x.i||0)),kwh,biaya:kwh*(cfg?.tarif_per_kwh||0),dominan:dom?dom[0]:r[0].status};
}
function aturPilihan(t0,t1,judul){grafik.pilih={t0,t1,judul};$('btnTandai').textContent='Tandai di awal pilihan';isiPilihan();chart&&chart.draw();if(simSumber()==='pilihan')hitungSimulasi()}
function hapusPilihan(){grafik.pilih=null;$('btnTandai').textContent='Tandai sekarang';$('pilihan').hidden=true;chart&&chart.draw();if(simSumber()==='pilihan')pilihSumber('grafik')}
function isiPilihan(){
  const p=grafik.pilih;if(!p)return;const s=ringkas(p.t0,p.t1);
  $('pilihan').hidden=false;$('pilihanJudul').textContent=p.judul;
  if(!s){$('pilihanWaktu').textContent='';$('pilihanStats').innerHTML='<div class="note">Tidak ada sampel di rentang ini.</div>';return}
  $('pilihanWaktu').textContent=`${jam(s.t0)} – ${jam(s.t1)} · ${durasi(s.lama)} · ${s.n} sampel`;
  const it=[['Daya rata-rata',fmt(s.rata,1)+' W'],['Daya min',fmt(s.min,1)+' W'],['Daya maks',fmt(s.maks,1)+' W'],
    ['Tegangan rata-rata',fmt(s.v,1)+' V'],['Arus rata-rata',fmt(s.i,3)+' A'],['Energi',fmt(s.kwh,5)+' kWh'],['Biaya',rp(s.biaya)],['Kondisi terbanyak',chip(s.dominan)]];
  $('pilihanStats').innerHTML=it.map(([a,b])=>`<div><span class="label">${a}</span><b>${b}</b></div>`).join('');
}
async function salinPilihan(){
  const p=grafik.pilih,s=p&&ringkas(p.t0,p.t1);if(!s)return;
  const teks=[`Perangkat\t${cfg.perangkat_aktif}`,`Jam mulai\t${jam(s.t0)}`,`Jam selesai\t${jam(s.t1)}`,`Durasi (dtk)\t${Math.round(s.lama)}`,
    `Daya rata-rata (W)\t${fmt(s.rata,1)}`,`Daya min (W)\t${fmt(s.min,1)}`,`Daya maks (W)\t${fmt(s.maks,1)}`,
    `Tegangan (V)\t${fmt(s.v,1)}`,`Arus (A)\t${fmt(s.i,3)}`,`Energi (kWh)\t${fmt(s.kwh,6)}`,`Kondisi terbanyak\t${s.dominan}`].join('\n');
  try{await navigator.clipboard.writeText(teks);toast('Angka rentang ini sudah disalin. Tempel di sheet catatan uji.')}
  catch(e){toast('Gagal menyalin otomatis. Blok angkanya lalu tekan Ctrl+C.')}
}

// ---------------------------------------------------------- simulasi biaya
const simSumber=()=>document.querySelector('input[name="simSrc"]:checked').value;
function pilihSumber(v){document.querySelector(`input[name="simSrc"][value="${v}"]`).checked=true;hitungSimulasi()}
function hitungSimulasi(){
  if(!cfg)return;const src=simSumber(),inp=$('simW');
  if(src==='grafik'){const s=rows.length?ringkas(rows[0].ts,rows.at(-1).ts):null;inp.value=s?s.rata.toFixed(1):'';inp.readOnly=true}
  else if(src==='pilihan'){const s=grafik.pilih&&ringkas(grafik.pilih.t0,grafik.pilih.t1);inp.value=s?s.rata.toFixed(1):'';inp.readOnly=true;if(!s)$('simKwh').textContent='Seret rentang dulu'}
  else inp.readOnly=false;
  const w=parseFloat(inp.value),jamH=+$('simJam').value,hari=+$('simHari').value;
  $('simJamTxt').textContent=fmt(jamH,jamH%1?1:0)+' jam';$('simHariTxt').textContent=hari+' hari';
  if(isNaN(w)){['simKwh','simBulan','simTahun'].forEach(id=>{if(!(src==='pilihan'&&id==='simKwh'))$(id).textContent='-'});return}
  const kwh=w*jamH*hari/1000,b=kwh*cfg.tarif_per_kwh;
  $('simKwh').textContent=fmt(kwh,2)+' kWh';$('simBulan').textContent=rp(b);$('simTahun').textContent=rp(b*12);
}

// ---------------------------------------------------------- bandingkan
const chartCmp=(typeof Chart==='undefined')?null:new Chart($('chartCmp'),{type:'line',
  data:{datasets:[
    {label:'A',data:[],borderColor:()=>css('--cmpA'),backgroundColor:()=>css('--cmpA'),borderWidth:1.6,pointRadius:0,tension:0},
    {label:'B',data:[],borderColor:()=>css('--cmpB'),backgroundColor:()=>css('--cmpB'),borderWidth:1.6,pointRadius:0,tension:0}]},
  options:{animation:false,maintainAspectRatio:false,interaction:{mode:'nearest',axis:'x',intersect:false},
    plugins:{legend:{labels:{color:()=>css('--text'),boxWidth:12,font:{family:'Plex Sans'}}},
      tooltip:{backgroundColor:'#1C1C24',callbacks:{title:it=>'Detik ke-'+Math.round(it[0].parsed.x),label:it=>`${it.dataset.label}: ${fmt(it.parsed.y,1)} W`}}},
    scales:{x:{type:'linear',title:{display:true,text:'Detik sejak awal data',color:()=>css('--muted')},ticks:{color:()=>css('--muted'),font:{family:'Plex Mono'}},grid:{color:()=>css('--line')}},
      y:{beginAtZero:true,title:{display:true,text:'Daya (watt)',color:()=>css('--muted')},ticks:{color:()=>css('--muted'),font:{family:'Plex Mono'}},grid:{color:()=>css('--line')}}}}});

function isiPilihanBanding(){
  const a=$('cmpA'),b=$('cmpB'),pa=a.value,pb=b.value;
  const opsi=cfg.profil.map(p=>`<option value="${esc(p.nama)}">${esc(p.nama)}</option>`).join('');
  a.innerHTML=opsi;b.innerHTML=opsi;
  a.value=cfg.profil.some(p=>p.nama===pa)?pa:cfg.perangkat_aktif;
  b.value=cfg.profil.some(p=>p.nama===pb)&&pb!==a.value?pb:(cfg.profil.find(p=>p.nama!==a.value)||cfg.profil[0]).nama;
}
async function ambilBanding(){
  if(!cfg||!chartCmp)return;const m=$('cmpMenit').value;const nm=[$('cmpA').value,$('cmpB').value];
  const data=await Promise.all(nm.map(n=>j(`/api/history?menit=${m}&perangkat=${encodeURIComponent(n)}&terakhir=1`).catch(()=>[])));
  const baris=[];
  data.forEach((r,k)=>{
    const t0=r.length?r[0].ts:0;const d=[];
    r.forEach((x,q)=>{if(q&&x.ts-r[q-1].ts>10)d.push({x:r[q-1].ts-t0+1,y:null});d.push({x:x.ts-t0,y:x.p})});
    chartCmp.data.datasets[k].data=d;chartCmp.data.datasets[k].label=nm[k];
    const ps=r.map(x=>x.p||0);let e=0;for(let q=1;q<r.length;q++){const dt=r[q].ts-r[q-1].ts;if(dt>0&&dt<10)e+=(r[q-1].p||0)*dt}
    const rata=ps.length?ps.reduce((a,b)=>a+b,0)/ps.length:null;
    baris.push({nama:nm[k],warna:k?'--cmpB':'--cmpA',n:r.length,rata,min:ps.length?Math.min(...ps):null,maks:ps.length?Math.max(...ps):null,
      kapan:r.length?new Date(r[0].ts*1000).toLocaleString('id-ID',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}):'belum ada data',
      bulan:rata!=null&&cfg?rata*8*30/1000*cfg.tarif_per_kwh:null});
  });
  chartCmp.update('none');
  $('cmpTbl').innerHTML='<tr><th>Perangkat</th><th>Data dari</th><th>Sampel</th><th>Rata-rata</th><th>Min</th><th>Maks</th><th>Biaya/bulan*</th></tr>'+
    baris.map(b=>`<tr><td><span class="sw" style="display:inline-block;vertical-align:-1px;margin-right:6px;background:var(${b.warna})"></span><span class="cap">${esc(b.nama)}</span></td><td>${b.kapan}</td><td class="n">${b.n}</td>
      <td class="n">${fmt(b.rata,1)} W</td><td class="n">${fmt(b.min,1)} W</td><td class="n">${fmt(b.maks,1)} W</td><td class="n">${b.bulan==null?'-':rp(b.bulan)}</td></tr>`).join('')+
    '<tr><td colspan="7" class="note">*Bila dipakai 8 jam sehari, 30 hari, dengan daya rata-rata di atas.</td></tr>';
}
