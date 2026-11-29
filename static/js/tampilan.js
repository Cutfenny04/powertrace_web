// tampilan.js - mengisi halaman dari data server
//   renderDevs()  kartu perangkat        renderProfil()  tabel ambang & referensi
//   latest()      angka & status (1 dtk) history()       grafik & lama kondisi (2 dtk)
//   summary()     energi & biaya (10 dtk)
function renderDevs(){
  const el=document.getElementById('devs');
  el.innerHTML=cfg.profil.map(p=>{const on=p.nama===cfg.perangkat_aktif;const st=on&&KONDISI.includes(last.status)?last.status:null;
    return `<button class="dev ${on?'on':''}" data-nama="${p.nama}" aria-pressed="${on}">
      <span class="ic">${svg(p.ikon)}</span><b>${p.nama}</b><small>${p.label_jenis}${p.dikalibrasi?' · dikalibrasi':''}</small>
      <span class="st">${on?`<span class="pill"><span class="dot" style="background:${st?warna(st):css('--mati')}"></span>${st||'aktif dipilih'}</span>`:'<span class="note">Pilih</span>'}</span></button>`}).join('')
    +`<button class="dev add" onclick="bukaTambah()"><span class="ic">${svg('lain').replace('stroke-width="1.7"','stroke-width="1.7" style="opacity:.6"')}</span><b>+ Tambah</b><small>perangkat baru</small></button>`;
  el.querySelectorAll('.dev[data-nama]').forEach(b=>b.onclick=()=>pilih(b.dataset.nama));
}
function renderProfil(){
  prof=cfg.profil.find(p=>p.nama===cfg.perangkat_aktif);if(!prof)return;
  const A=prof.ambang,ar=prof.arti;
  document.getElementById('profilInfo').innerHTML=`<b style="text-transform:capitalize">${prof.nama}</b> · ${prof.label_jenis} · ${prof.dikalibrasi?'ambang hasil kalibrasi/manual':'ambang bawaan dari data referensi'}`;
  const rentang={MATI:`< ${fmt(A.mati,2)} W`,STANDBY:`${fmt(A.mati,2)}–${fmt(A.standby,2)} W`,IDLE:`${fmt(A.standby,2)}–${fmt(A.idle,2)} W, stabil`,AKTIF:`≥ ${fmt(A.idle,2)} W atau naik-turun`};
  document.getElementById('ambangTbl').innerHTML='<tr><th>Kondisi</th><th>Daya</th><th>Artinya</th></tr>'+['MATI','STANDBY','IDLE','AKTIF'].filter(k=>dipakai(ar,k)).map(k=>
    `<tr><td><span class="pill" style="color:var(--text)"><span class="dot" style="background:${warna(k)}"></span>${k}</span></td><td>${rentang[k]}</td><td>${ar[k]}</td></tr>`).join('');
  document.getElementById('ref').innerHTML='<b>Data referensi:</b> '+prof.referensi;
  legend();
}
function legend(){
  if(!prof)return;const ar=prof.arti;
  document.getElementById('legend').innerHTML=KONDISI.map(k=>`<div class="lg ${dipakai(ar,k)?'':'off'}"><span class="sw" style="background:${warna(k)}"></span><div><b>${k}</b><div class="note">${ar[k]}</div></div></div>`).join('');
}
async function latest(){
  try{last=await j('/api/latest')}catch(e){document.getElementById('sumberTxt').textContent='Server tidak terhubung';return}
  for(const k of ['v','i','p','e','pf']){document.getElementById(k).firstChild.nodeValue=fmt(last[k],{v:1,i:3,p:1,e:3,pf:2}[k])}
  const s=document.getElementById('status');s.textContent=last.status;s.style.background=warna(last.status);
  document.getElementById('nama').textContent=last.perangkat||cfg?.perangkat_aktif||'-';
  document.getElementById('arti').textContent=prof&&prof.arti[last.status]?prof.arti[last.status]:'';
  document.getElementById('basis').textContent=last.p_level!=null?`Dari pola ${cfg?.window_detik??5} detik terakhir: daya tengah ${fmt(last.p_level,2)} W, naik-turun ${fmt(last.p_fluk,2)} W.`:'';
  document.getElementById('updated').textContent=last.ts?'Update terakhir '+jam(last.ts):'Belum ada data';
  const ok=last.ts&&Date.now()/1000-last.ts<5&&!/TERPUTUS/.test(last.status);
  document.getElementById('sumberDot').style.background=ok?css('--aktif'):css('--err');document.getElementById('sumberTxt').textContent=last.sumber||'-';
  const on=document.querySelector('.dev.on .st');if(on&&KONDISI.includes(last.status))on.innerHTML=`<span class="pill"><span class="dot" style="background:${warna(last.status)}"></span>${last.status}</span>`;
  if(kal.aktif)kal.sampel.push(last.p);
}
async function history(){
  const m=document.getElementById('rentang').value;
  rows=await j(`/api/history?menit=${m}&perangkat=${encodeURIComponent(cfg.perangkat_aktif)}`).catch(()=>[]);
  const dt=rows.length>1?(rows.at(-1).ts-rows[0].ts)/(rows.length-1):0;
  document.getElementById('info').textContent=rows.length?`${rows.length.toLocaleString('id-ID')} sampel · 1 sampel tiap ${fmt(dt,2)} detik (≈ ${fmt(dt?1/dt:0,2)} Hz) · semua sampel ditampilkan`:'Belum ada data untuk perangkat ini.';
  if(chart){chart.data.labels=rows.map(r=>jam(r.ts));chart.data.datasets[0].data=rows.map(r=>r.p);chart.update()}
  const dur={};for(let k=1;k<rows.length;k++){const d=rows[k].ts-rows[k-1].ts;if(d>0&&d<10)dur[rows[k-1].status]=(dur[rows[k-1].status]||0)+d}
  const tot=Object.values(dur).reduce((a,b)=>a+b,0);
  document.getElementById('durInfo').textContent=tot?`Dalam ${durasi(tot)} terakhir (rentang grafik)`:'Belum ada data.';
  document.getElementById('durBar').innerHTML=KONDISI.filter(k=>dur[k]).map(k=>`<div title="${k}" style="width:${dur[k]/tot*100}%;background:${warna(k)}"></div>`).join('');
  document.getElementById('durTbl').innerHTML=KONDISI.filter(k=>!prof||dipakai(prof.arti,k)).map(k=>`<tr><td><span class="pill" style="color:var(--text)"><span class="dot" style="background:${warna(k)}"></span>${k}</span></td><td>${durasi(dur[k]||0)}</td><td>${tot?fmt((dur[k]||0)/tot*100,0):0}%</td></tr>`).join('');
}
async function summary(){
  const s=await j('/api/summary').catch(()=>null);if(!s)return;
  const r=Object.entries(s.perangkat);
  document.getElementById('biayaTbl').innerHTML='<tr><th>Perangkat</th><th>kWh</th><th>Biaya</th></tr>'+(r.length?r.map(([n,d])=>`<tr><td style="text-transform:capitalize">${n}</td><td>${fmt(d.kwh,4)}</td><td>Rp${fmt(d.biaya_rp,2)}</td></tr>`).join(''):'<tr><td colspan="3" class="note">Belum ada data.</td></tr>')+
    `<tr><td class="note">Tarif</td><td colspan="2">Rp${fmt(s.tarif_per_kwh,2)}/kWh</td></tr>`;
}
async function loadConfig(){
  cfg=await j('/api/config');renderDevs();renderProfil();
  const g=document.getElementById('golongan');g.innerHTML=cfg.daftar_golongan.map(x=>`<option value="${x.id}" ${x.id===cfg.golongan?'selected':''}>${x.nama} · Rp${fmt(x.tarif,2)}</option>`).join('');
}
async function pilih(nama){await post('/api/perangkat',{nama});await loadConfig();rows=[];history();}
