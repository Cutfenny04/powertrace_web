// dialog.js - jendela pop-up
//   Tambah perangkat, wizard Kalibrasi (langkah demi langkah, hitung mundur + bunyi),
//   Ubah ambang manual, Pakai ambang bawaan, Hapus perangkat

// ---------------------------------------------------------- tambah perangkat
function bukaTambah(){
  $('namaBaru').value='';$('errTambah').textContent='';
  $('presets').innerHTML=cfg.presets.map(p=>`<button type="button" class="preset ${p.jenis===pilihPreset?'sel':''}" data-j="${p.jenis}">${svg(p.ikon)}<span>${esc(p.label)}</span></button>`).join('');
  document.querySelectorAll('.preset').forEach(b=>b.onclick=()=>{pilihPreset=b.dataset.j;document.querySelectorAll('.preset').forEach(x=>x.classList.toggle('sel',x===b));infoPreset()});
  infoPreset();$('dlgTambah').showModal();$('namaBaru').focus();
}
function infoPreset(){const p=cfg.presets.find(x=>x.jenis===pilihPreset);const a=p.ambang;
  $('presetInfo').innerHTML=`<b>${esc(p.label)}</b> · ambang awal: MATI &lt; ${fmt(a.mati,2)} W · STANDBY &lt; ${fmt(a.standby,2)} W · IDLE &lt; ${fmt(a.idle,2)} W<br>${esc(p.referensi)}`}
async function simpanTambah(e){
  e.preventDefault();
  const nama=$('namaBaru').value.trim();
  if(!nama){$('errTambah').textContent='Isi nama perangkat dulu.';return}
  if(cfg.profil.some(p=>p.nama===nama.toLowerCase())){$('errTambah').textContent='Nama itu sudah ada. Pakai nama lain atau pilih kartunya.';return}
  await post('/api/perangkat',{nama,jenis:pilihPreset});$('dlgTambah').close();
  hapusPilihan();kembaliLive();await loadConfig();rows=[];ambilData();toast(`Perangkat <b class="cap">${esc(nama)}</b> ditambahkan dan dipilih.`);
}

// ---------------------------------------------------------- wizard kalibrasi
const LAMA_REKAM=15;
const PETUNJUK={MATI:'Buat perangkat dalam keadaan mati, tapi tetap tercolok ke POWERTRACE.',
  STANDBY:'Masukkan perangkat ke mode siaga (sleep, dimatikan lewat remote).',
  IDLE:'Perangkat menyala tapi didiamkan. Jangan dipakai selama perekaman.',
  AKTIF:'Pakai perangkat seperti biasa (berputar, mengisi daya, dipakai bekerja).'};
const kal={langkah:[],idx:0,level:{},fase:'siap',sampel:[],timer:null,sisa:0};

function bukaKalibrasi(){
  kal.langkah=['MATI','STANDBY','IDLE','AKTIF'].filter(k=>dipakai(prof.arti,k));
  kal.idx=0;kal.level={};kal.fase='siap';clearInterval(kal.timer);
  $('kalNama').textContent=prof.nama;$('errKal').textContent='';renderKal();$('dlgKal').showModal();
}
function kalSampel(d){if(kal.fase==='rekam'&&d.p!=null)kal.sampel.push(d.p)}
function tombol(label,fn,kelas=''){const b=document.createElement('button');b.type='button';b.textContent=label;if(kelas)b.className=kelas;b.onclick=fn;return b}
function renderKal(){
  const n=kal.langkah.length,k=kal.langkah[kal.idx],body=$('kalBody'),aksi=$('kalAksi');aksi.innerHTML='';
  $('kalDots').innerHTML=kal.langkah.map((x,q)=>`<span class="${q<kal.idx||(kal.fase==='akhir')?'done':q===kal.idx?'now':''}" title="${x}"></span>`).join('');
  if(kal.fase==='akhir'){
    const a=hitungAmbangLokal(kal.level);
    body.innerHTML=`<div class="kalStep">Selesai</div><div class="kalJudul">Hasil rekam</div>
      <table class="tbl"><tr><th>Kondisi</th><th>Daya tengah</th></tr>${kal.langkah.map(x=>`<tr><td>${chip(x)}</td><td class="n">${kal.level[x]!=null?fmt(kal.level[x],2)+' W':'dilewati'}</td></tr>`).join('')}</table>
      ${a.ok?`<div class="kalPetunjuk">Ambang baru: MATI &lt; <b>${fmt(a.m,2)} W</b> · STANDBY &lt; <b>${fmt(a.s,2)} W</b> · IDLE &lt; <b>${fmt(a.i,2)} W</b></div>`:`<div class="kalPetunjuk">${esc(a.pesan)}</div>`}`;
    aksi.append(tombol('Ulangi dari awal',()=>{kal.idx=0;kal.level={};kal.fase='siap';renderKal()}),tombol('Tutup',tutupKal));
    if(a.ok)aksi.append(tombol('Simpan ambang',simpanKal,'primary'));
    return;
  }
  const head=`<div class="kalStep">Langkah ${kal.idx+1} dari ${n}</div><div class="kalJudul">${chip(k)}<span>${esc(prof.arti[k])}</span></div>
    <div class="kalPetunjuk">${PETUNJUK[k]}</div>`;
  if(kal.fase==='siap'){
    body.innerHTML=head+`<div class="note">Alat akan menghitung mundur 3 detik, lalu merekam ${LAMA_REKAM} detik dan mengambil daya tengahnya.</div>`;
    aksi.append(tombol('Tutup',tutupKal));
    if(k!=='AKTIF'&&!(k==='MATI'&&kal.langkah.length<=2))aksi.append(tombol('Lewati kondisi ini',lanjutKal));
    aksi.append(tombol('Mulai rekam',mulaiHitung,'primary'));
  }else if(kal.fase==='hitung'){
    body.innerHTML=head+`<div class="kalBesar" id="kalAngka">${kal.sisa}</div><div class="note" style="text-align:center">Bersiap…</div>`;
    aksi.append(tombol('Batal',batalRekam));
  }else if(kal.fase==='rekam'){
    const live=last.p!=null?fmt(last.p,1):'-';
    body.innerHTML=head+`<div class="kalBesar"><span id="kalLive">${live}</span><small> W</small></div>
      <div class="prog"><i id="kalProg" style="width:${(LAMA_REKAM-kal.sisa)/LAMA_REKAM*100}%"></i></div><div class="note" id="kalSisa">Merekam… ${kal.sisa} dtk lagi</div>`;
    aksi.append(tombol('Batal',batalRekam));
  }else if(kal.fase==='hasil'){
    const s=kal.sampel.filter(x=>x!=null).sort((a,b)=>a-b);
    body.innerHTML=head+(s.length?`<div class="kalHasil">Daya tengah <b>${fmt(kal.level[k],2)} W</b> dari ${s.length} sampel (rentang ${fmt(s[0],2)}–${fmt(s.at(-1),2)} W).</div>`
      :`<div class="kalHasil">Tidak ada data masuk. Cek sambungan alat, lalu ulangi.</div>`);
    aksi.append(tombol('Ulangi',()=>{kal.fase='siap';renderKal()}));
    if(s.length)aksi.append(tombol(kal.idx<n-1?'Lanjut':'Lihat hasil',lanjutKal,'primary'));
  }
}
function mulaiHitung(){
  kal.fase='hitung';kal.sisa=3;renderKal();bunyi(660);
  kal.timer=setInterval(()=>{kal.sisa--;
    if(kal.sisa>0){$('kalAngka').textContent=kal.sisa;bunyi(660)}
    else{clearInterval(kal.timer);mulaiRekam()}},1000);
}
function mulaiRekam(){
  kal.fase='rekam';kal.sisa=LAMA_REKAM;kal.sampel=[];renderKal();bunyi(990,180);
  kal.timer=setInterval(()=>{kal.sisa--;
    const p=$('kalProg');if(p)p.style.width=((LAMA_REKAM-kal.sisa)/LAMA_REKAM*100)+'%';
    const l=$('kalLive');if(l&&last.p!=null)l.textContent=fmt(last.p,1);
    const t=$('kalSisa');if(t)t.textContent=`Merekam… ${kal.sisa} dtk lagi`;
    if(kal.sisa<=0){clearInterval(kal.timer);bunyi(990,250);
      const s=kal.sampel.filter(x=>x!=null).sort((a,b)=>a-b);
      if(s.length)kal.level[kal.langkah[kal.idx]]=s[Math.floor((s.length-1)/2)];
      kal.fase='hasil';renderKal()}},1000);
}
function batalRekam(){clearInterval(kal.timer);kal.fase='siap';renderKal()}
function lanjutKal(){if(kal.idx<kal.langkah.length-1){kal.idx++;kal.fase='siap'}else kal.fase='akhir';renderKal()}
function tutupKal(){clearInterval(kal.timer);kal.fase='siap';$('dlgKal').close()}
// sama dengan hitung_ambang() di server/api.py, untuk pratinjau
function hitungAmbangLokal(level){
  const lv={...level};if(lv.AKTIF==null||Object.keys(lv).length<2)return {ok:false,pesan:'Rekam minimal kondisi AKTIF dan satu kondisi lain.'};
  if(lv.MATI==null)lv.MATI=0;const urut=['MATI','STANDBY','IDLE','AKTIF'].filter(k=>lv[k]!=null);
  for(let q=1;q<urut.length;q++)if(lv[urut[q-1]]>=lv[urut[q]])return {ok:false,pesan:'Daya tiap kondisi harus naik: MATI < STANDBY < IDLE < AKTIF. Ulangi rekam kondisi yang tertukar.'};
  const bts=k=>{const q=urut.indexOf(k);return Math.round((lv[urut[q]]+lv[urut[q+1]])/2*100)/100};
  const m=bts('MATI'),s=lv.STANDBY!=null?bts('STANDBY'):m,i=lv.IDLE!=null?bts('IDLE'):s;return {ok:true,m,s,i};
}
async function simpanKal(){
  try{await post('/api/kalibrasi',{nama:prof.nama,level:kal.level});tutupKal();await loadConfig();ambilData();toast('Ambang baru dari kalibrasi sudah disimpan.')}
  catch(e){$('errKal').textContent=e.message}
}

// ---------------------------------------------------------- ambang manual, reset, hapus
function bukaAmbang(){const A=prof.ambang;$('aMati').value=A.mati;$('aStandby').value=A.standby;$('aIdle').value=A.idle;$('errAmbang').textContent='';$('dlgAmbang').showModal()}
async function simpanAmbang(e){
  e.preventDefault();
  try{await post('/api/ambang',{nama:prof.nama,mati:$('aMati').value,standby:$('aStandby').value,idle:$('aIdle').value});$('dlgAmbang').close();await loadConfig();ambilData();toast('Ambang disimpan.')}
  catch(err){$('errAmbang').textContent=err.message}
}
async function resetAmbang(){await post('/api/ambang',{nama:prof.nama,reset:true});await loadConfig();ambilData();toast('Ambang dikembalikan ke data referensi.')}
async function hapusPerangkat(e){
  const b=e.currentTarget;
  if(b.dataset.yakin!=='1'){b.dataset.yakin='1';b.textContent='Klik lagi untuk hapus';setTimeout(()=>{b.dataset.yakin='';b.textContent='Hapus'},3000);return}
  try{await j('/api/perangkat/'+encodeURIComponent(prof.nama),{method:'DELETE'});b.dataset.yakin='';b.textContent='Hapus';await loadConfig();ambilData()}catch(err){b.textContent=err.message}
}
