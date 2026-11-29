// dialog.js - jendela pop-up
//   Tambah perangkat, Kalibrasi (rekam 15 detik per kondisi),
//   Ubah ambang manual, Pakai ambang bawaan, Hapus perangkat
function bukaTambah(){
  document.getElementById('namaBaru').value='';document.getElementById('errTambah').textContent='';
  document.getElementById('presets').innerHTML=cfg.presets.map(p=>`<button class="preset ${p.jenis===pilihPreset?'sel':''}" data-j="${p.jenis}">${svg(p.ikon)}<span>${p.label}</span></button>`).join('');
  document.querySelectorAll('.preset').forEach(b=>b.onclick=()=>{pilihPreset=b.dataset.j;document.querySelectorAll('.preset').forEach(x=>x.classList.toggle('sel',x===b));infoPreset()});
  infoPreset();dlgTambah.showModal();document.getElementById('namaBaru').focus();
}
function infoPreset(){const p=cfg.presets.find(x=>x.jenis===pilihPreset);const a=p.ambang;
  document.getElementById('presetInfo').innerHTML=`<b>${p.label}</b> · ambang awal: MATI &lt; ${fmt(a.mati,2)} W · STANDBY &lt; ${fmt(a.standby,2)} W · IDLE &lt; ${fmt(a.idle,2)} W<br>${p.referensi}`}
async function simpanTambah(){
  const nama=document.getElementById('namaBaru').value.trim();
  if(!nama){document.getElementById('errTambah').textContent='Isi nama perangkat dulu.';return}
  if(cfg.profil.some(p=>p.nama===nama.toLowerCase())){document.getElementById('errTambah').textContent='Nama itu sudah ada. Pakai nama lain atau pilih kartunya.';return}
  await post('/api/perangkat',{nama,jenis:pilihPreset});dlgTambah.close();await loadConfig();rows=[];history();
}

// ---- kalibrasi
const kal={aktif:null,sampel:[],level:{}};
function bukaKalibrasi(){
  kal.level={};document.getElementById('kalNama').textContent=prof.nama;document.getElementById('errKal').textContent='';
  const ar=prof.arti;
  document.getElementById('steps').innerHTML=['MATI','STANDBY','IDLE','AKTIF'].filter(k=>dipakai(ar,k)).map(k=>`
    <div class="step" id="st-${k}"><span class="pill" style="color:var(--text)"><span class="dot" style="background:${warna(k)}"></span>${k}</span>
      <div><div>${ar[k]}</div><div class="bar2"><i></i></div><div class="note hasil">Belum direkam</div></div>
      <button onclick="rekam('${k}')">Rekam 15 dtk</button></div>`).join('');
  ringkasKal();dlgKal.showModal();
}
function rekam(k){
  if(kal.aktif)return;kal.aktif=k;kal.sampel=[];const el=document.getElementById('st-'+k),bar=el.querySelector('.bar2 i'),btn=el.querySelector('button');btn.disabled=true;
  let t=0;const id=setInterval(()=>{t++;bar.style.width=(t/15*100)+'%';el.querySelector('.hasil').textContent=`Merekam… ${15-t} dtk lagi`;
    if(t>=15){clearInterval(id);const s=kal.sampel.filter(x=>x!=null).sort((a,b)=>a-b);kal.aktif=null;btn.disabled=false;btn.textContent='Ulangi';
      if(!s.length){el.querySelector('.hasil').textContent='Tidak ada data. Cek sambungan alat.';return}
      const med=s[Math.floor((s.length-1)/2)];kal.level[k]=med;el.querySelector('.hasil').textContent=`Daya tengah ${fmt(med,2)} W dari ${s.length} sampel (${fmt(s[0],2)}–${fmt(s.at(-1),2)} W)`;ringkasKal()}},1000);
}
function ringkasKal(){const e=Object.entries(kal.level);document.getElementById('kalHasil').innerHTML=e.length?'<b>Hasil rekam:</b> '+e.map(([k,v])=>`${k} ${fmt(v,2)} W`).join(' · ')+'<br>Rekam minimal AKTIF dan satu kondisi lain, lalu simpan.':'Belum ada kondisi yang direkam.'}
function tutupKal(){kal.aktif=null;dlgKal.close()}
async function simpanKal(){
  try{await post('/api/kalibrasi',{nama:prof.nama,level:kal.level});dlgKal.close();await loadConfig();history();}
  catch(e){document.getElementById('errKal').textContent=e.message}
}

// ---- ambang manual
function bukaAmbang(){const A=prof.ambang;aMati.value=A.mati;aStandby.value=A.standby;aIdle.value=A.idle;errAmbang.textContent='';dlgAmbang.showModal()}
async function simpanAmbang(){
  try{await post('/api/ambang',{nama:prof.nama,mati:aMati.value,standby:aStandby.value,idle:aIdle.value});dlgAmbang.close();await loadConfig();history()}
  catch(e){errAmbang.textContent=e.message}
}
async function resetAmbang(){await post('/api/ambang',{nama:prof.nama,reset:true});await loadConfig();history()}
async function hapusPerangkat(){
  const b=event.target;if(b.dataset.yakin!=='1'){b.dataset.yakin='1';b.textContent='Yakin hapus?';setTimeout(()=>{b.dataset.yakin='';b.textContent='Hapus'},3000);return}
  try{await j('/api/perangkat/'+encodeURIComponent(prof.nama),{method:'DELETE'});await loadConfig();history()}catch(e){b.textContent=e.message}
}
