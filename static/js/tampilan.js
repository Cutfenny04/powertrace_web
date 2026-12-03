// tampilan.js - mengisi halaman dari data server
//   renderDevs()   kartu perangkat           renderProfil()  tabel ambang & referensi
//   latest()       angka & status (1 dtk)    ambilData()     grafik, penanda, lama kondisi (2 dtk)
//   summary()      energi & biaya (10 dtk)   renderKejadian() daftar perubahan status + penanda
function renderDevs(){
  const el=$('devs');
  el.innerHTML=cfg.profil.map(p=>{const on=p.nama===cfg.perangkat_aktif;const st=on&&KONDISI.includes(last.status)?last.status:null;
    return `<button class="dev ${on?'on':''}" data-nama="${esc(p.nama)}" aria-pressed="${on}">
      <span class="ic">${svg(p.ikon)}</span><b>${esc(p.nama)}</b><small>${esc(p.label_jenis)}${p.dikalibrasi?' · dikalibrasi':''}</small>
      <span class="st">${on?(st?chip(st):'sedang dipilih'):'Pilih'}</span></button>`}).join('')
    +`<button class="dev add" id="devTambah"><span class="ic">${svg('tambah')}</span><b>Tambah</b><small>perangkat baru</small></button>`;
  el.querySelectorAll('.dev[data-nama]').forEach(b=>b.onclick=()=>pilih(b.dataset.nama));
  $('devTambah').onclick=bukaTambah;
}
function renderProfil(){
  prof=cfg.profil.find(p=>p.nama===cfg.perangkat_aktif);if(!prof)return;
  const A=prof.ambang,ar=prof.arti;
  $('profilInfo').innerHTML=`<b class="cap">${esc(prof.nama)}</b> · ${esc(prof.label_jenis)} · ${prof.dikalibrasi?'ambang hasil kalibrasi/manual':'ambang bawaan dari data referensi'}`;
  const rentang={MATI:`< ${fmt(A.mati,2)} W`,STANDBY:`${fmt(A.mati,2)}–${fmt(A.standby,2)} W`,IDLE:`${fmt(A.standby,2)}–${fmt(A.idle,2)} W, stabil`,AKTIF:`≥ ${fmt(A.idle,2)} W atau naik-turun`};
  $('ambangTbl').innerHTML='<tr><th>Kondisi</th><th>Daya</th><th>Artinya</th></tr>'+['MATI','STANDBY','IDLE','AKTIF'].filter(k=>dipakai(ar,k)).map(k=>
    `<tr><td>${chip(k)}</td><td>${rentang[k]}</td><td>${esc(ar[k])}</td></tr>`).join('');
  $('ref').innerHTML='<b>Data referensi:</b> '+esc(prof.referensi);
  legend();
}
function legend(){
  if(!prof)return;const ar=prof.arti;
  $('legend').innerHTML=KONDISI.map(k=>`<div class="lg ${dipakai(ar,k)?'':'off'}"><span class="sw" style="background:${warna(k)}"></span><div><b>${k}</b><div class="note">${esc(ar[k])}</div></div></div>`).join('');
}

let statusLalu=null,perangkatLalu=null;
async function latest(){
  try{last=await j('/api/latest')}catch(e){$('sumberTxt').textContent='Server tidak terhubung';$('sumberDot').style.background=css('--err');return}
  tween($('v'),last.v,1);tween($('i'),last.i,3);tween($('e'),last.e,3);tween($('pf'),last.pf,2);
  const pm=last.p_mentah??last.p;tween($('pMentah'),pm,1);
  $('pBersih').textContent=(last.p!=null&&pm!=null&&Math.abs(pm-last.p)>=0.05)?`Dihitung ${fmt(last.p,1)} W: di bawah batas ukur sensor`:'';
  const s=$('status');s.textContent=last.status;s.style.background=warna(last.status);s.style.color=tinta(last.status);
  $('nama').textContent=last.perangkat||cfg?.perangkat_aktif||'-';
  $('arti').textContent=prof&&prof.arti[last.status]?prof.arti[last.status]:'';
  $('basis').textContent=last.p_level!=null?`Dari ${cfg?.jendela_sampel??3} hasil baca terakhir: daya tengah ${fmt(last.p_level,2)} W, naik-turun ${fmt(last.p_fluk,2)} W.`:'';
  $('updated').textContent=last.ts?'Update terakhir '+jam(last.ts):'Belum ada data';
  const ok=last.ts&&Date.now()/1000-last.ts<5&&!/TERPUTUS/.test(last.status);
  $('sumberDot').style.background=ok?css('--aktif'):css('--err');
  $('sumberTxt').textContent=ok||!last.ts?(last.sumber||'-'):`Alat tidak mengirim data sejak ${jam(last.ts)}`;
  const on=document.querySelector('.dev.on .st');if(on&&KONDISI.includes(last.status))on.innerHTML=chip(last.status);

  // perubahan status: kartu berdenyut + notifikasi
  if(last.perangkat===perangkatLalu&&statusLalu&&last.status!==statusLalu&&KONDISI.includes(last.status)){
    s.classList.remove('ganti');void s.offsetWidth;s.classList.add('ganti');
    toast(`<span class="cap">${esc(last.perangkat)}</span>: <b>${esc(statusLalu)} → ${esc(last.status)}</b> · ${jam(last.ts)}`);
  }
  statusLalu=last.status;perangkatLalu=last.perangkat;
  kalSampel(last);presentasiIsi();
}

// setiap hasil baca baru dari sensor langsung masuk ke grafik (dicek tiap 0,5 dtk)
let _ambilBaru=false;
async function ambilBaru(){
  if(_ambilBaru||grafik.jeda||!cfg||!rows.length)return;_ambilBaru=true;
  try{
    const baru=await j(`/api/history?menit=${$('rentang').value}&perangkat=${encodeURIComponent(cfg.perangkat_aktif)}&sejak=${rows.at(-1).ts}`);
    if(baru.length&&!grafik.jeda){
      rows.push(...baru);const batas=Date.now()/1000-$('rentang').value*60;while(rows.length&&rows[0].ts<batas)rows.shift();
      gambarGrafik();tulisInfo();
    }
  }catch(e){}finally{_ambilBaru=false}
}
function tulisInfo(){
  const dt=rows.length>1?(rows.at(-1).ts-rows[0].ts)/(rows.length-1):0;
  $('info').textContent=rows.length?`${rows.length.toLocaleString('id-ID')} hasil baca sensor · jarak rata-rata ${fmt(dt,2)} detik antar-baca · semua hasil baca ditampilkan`:'Belum ada data untuk perangkat ini.';
}

async function ambilData(){
  if(!cfg)return;
  const m=$('rentang').value,dev=encodeURIComponent(cfg.perangkat_aktif);
  penanda=await j(`/api/penanda?menit=${m}&perangkat=${dev}`).catch(()=>penanda);
  if(!grafik.jeda){
    rows=await j(`/api/history?menit=${m}&perangkat=${dev}`).catch(()=>[]);
    gambarGrafik();
  }else if(chart)chart.draw();
  tulisInfo();
  // lama tiap kondisi
  const dur={};for(let k=1;k<rows.length;k++){const d=rows[k].ts-rows[k-1].ts;if(d>0&&d<10)dur[rows[k-1].status]=(dur[rows[k-1].status]||0)+d}
  const tot=Object.values(dur).reduce((a,b)=>a+b,0);
  $('durInfo').textContent=tot?`Dalam ${durasi(tot)} terakhir (rentang grafik)`:'Belum ada data.';
  $('durBar').innerHTML=KONDISI.filter(k=>dur[k]).map(k=>`<div title="${k}" style="width:${dur[k]/tot*100}%;background:${warna(k)}"></div>`).join('');
  $('durTbl').innerHTML=KONDISI.filter(k=>!prof||dipakai(prof.arti,k)).map(k=>`<tr><td>${chip(k)}</td><td class="n">${durasi(dur[k]||0)}</td><td class="n">${tot?fmt((dur[k]||0)/tot*100,0):0}%</td></tr>`).join('');
  renderKejadian();
  if(grafik.pilih)isiPilihan();
  hitungSimulasi();
}

// daftar perubahan status (dari sampel) + penanda, terbaru di atas
function renderKejadian(){
  const ev=[];
  for(let k=1;k<rows.length;k++)if(rows[k].status!==rows[k-1].status)ev.push({ts:rows[k].ts,jenis:'status',dari:rows[k-1].status,ke:rows[k].status});
  penanda.forEach(m=>ev.push({ts:m.ts,jenis:'penanda',teks:m.teks,id:m.id}));
  ev.sort((a,b)=>b.ts-a.ts);
  const el=$('events');
  if(!ev.length){el.innerHTML='<li class="empty">Belum ada perubahan kondisi atau penanda di rentang grafik ini.</li>';return}
  el.innerHTML=ev.slice(0,60).map(e=>`<li><button data-ts="${e.ts}"><time>${jam(e.ts)}</time>
    <span>${e.jenis==='status'?`${chip(e.dari)} → ${chip(e.ke)}`:`<span class="tag"></span>${esc(e.teks)}`}</span>
    ${e.jenis==='penanda'?`<span class="x" data-hapus="${e.id}" role="button" aria-label="Hapus penanda">hapus</span>`:'<span></span>'}</button></li>`).join('');
  el.querySelectorAll('button[data-ts]').forEach(b=>b.onclick=async ev=>{
    const h=ev.target.closest('[data-hapus]');
    if(h){ev.stopPropagation();await j('/api/penanda/'+h.dataset.hapus,{method:'DELETE'}).catch(()=>{});ambilData();return}
    const t=+b.dataset.ts;zoomKe(t-30,t+30);document.getElementById('chartWrap').scrollIntoView({behavior:kurangGerak?'auto':'smooth',block:'center'});
  });
}

async function summary(){
  const s=await j('/api/summary').catch(()=>null);if(!s)return;
  const r=Object.entries(s.perangkat);
  $('biayaTbl').innerHTML='<tr><th>Perangkat</th><th>kWh</th><th>Biaya</th></tr>'+(r.length?r.map(([n,d])=>`<tr><td class="cap">${esc(n)}</td><td class="n">${fmt(d.kwh,4)}</td><td class="n">${rp(d.biaya_rp)}</td></tr>`).join(''):'<tr><td colspan="3" class="note">Belum ada data.</td></tr>')+
    `<tr><td class="note">Tarif</td><td colspan="2" class="n">Rp${fmt(s.tarif_per_kwh,2)}/kWh</td></tr>`;
}
async function loadConfig(){
  cfg=await j('/api/config');renderDevs();renderProfil();isiPilihanBanding();
  $('golongan').innerHTML=cfg.daftar_golongan.map(x=>`<option value="${x.id}" ${x.id===cfg.golongan?'selected':''}>${esc(x.nama)} · Rp${fmt(x.tarif,2)}</option>`).join('');
  $('simTarif').textContent=`Tarif Rp${fmt(cfg.tarif_per_kwh,2)}/kWh`;
}
async function pilih(nama){
  await post('/api/perangkat',{nama});hapusPilihan();kembaliLive();await loadConfig();rows=[];statusLalu=null;ambilData();
}
