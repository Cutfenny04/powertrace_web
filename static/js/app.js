// app.js - titik mulai: tema, sambungan tombol, lalu ambil data berkala (dimuat paling akhir)

// ---- tema terang/gelap (pilihan disimpan di browser ini saja)
(function(){try{const t=localStorage.getItem('pt-tema');if(t)document.documentElement.dataset.theme=t}catch(e){}})();
$('tema').onclick=()=>{const r=document.documentElement;const gelap=r.dataset.theme?r.dataset.theme==='dark':matchMedia('(prefers-color-scheme: dark)').matches;
  r.dataset.theme=gelap?'light':'dark';try{localStorage.setItem('pt-tema',r.dataset.theme)}catch(e){}
  if(chart)chart.update('none');if(chartCmp)chartCmp.update('none');legend();renderProfil();renderDevs();renderKejadian();if(grafik.pilih)isiPilihan()};

// ---- header
$('btnCsv').onclick=()=>{location.href='/api/export.csv'};
$('btnPresentasi').onclick=bukaPresentasi;$('tutupPresentasi').onclick=tutupPresentasi;
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!$('presentasi').hidden)tutupPresentasi()});
$('rentang').onchange=()=>{kembaliLive();hapusPilihan();ambilData()};

// ---- alat grafik
$('modePilih').onclick=()=>aturMode('pilih');$('modeGeser').onclick=()=>aturMode('geser');
$('zoomIn').onclick=()=>{chart&&chart.zoom(1.5);statusLive()};
$('zoomOut').onclick=()=>{chart&&chart.zoom(1/1.5);statusLive()};
$('zoomReset').onclick=kembaliLive;
$('btnJeda').onclick=()=>aturJeda(!grafik.jeda);
$('formTandai').onsubmit=async e=>{
  e.preventDefault();const teks=$('teksTandai').value.trim();if(!teks){$('teksTandai').focus();return}
  const ts=grafik.pilih?grafik.pilih.t0:null;   // ada rentang dipilih -> tandai di awal rentang
  try{await post('/api/penanda',{teks,ts});$('teksTandai').value='';toast(`Penanda <b>${esc(teks)}</b> ditambahkan.`);ambilData()}catch(err){toast(esc(err.message))}
};
$('pilihZoom').onclick=()=>grafik.pilih&&zoomKe(grafik.pilih.t0,grafik.pilih.t1);
$('pilihSalin').onclick=salinPilihan;
$('pilihSimulasi').onclick=()=>{pilihSumber('pilihan');document.querySelector('.simSrc').scrollIntoView({behavior:kurangGerak?'auto':'smooth',block:'center'})};
$('pilihHapus').onclick=hapusPilihan;

// ---- simulasi & bandingkan
document.querySelectorAll('input[name="simSrc"]').forEach(r=>r.onchange=hitungSimulasi);
['simW','simJam','simHari'].forEach(id=>$(id).oninput=hitungSimulasi);
['cmpA','cmpB','cmpMenit'].forEach(id=>$(id).onchange=ambilBanding);

// ---- profil & dialog
$('btnKal').onclick=bukaKalibrasi;$('btnAmbang').onclick=bukaAmbang;$('btnReset').onclick=resetAmbang;$('btnHapus').onclick=hapusPerangkat;
$('formTambah').onsubmit=simpanTambah;$('batalTambah').onclick=()=>$('dlgTambah').close();
$('formAmbang').onsubmit=simpanAmbang;$('batalAmbang').onclick=()=>$('dlgAmbang').close();
$('dlgKal').addEventListener('cancel',()=>clearInterval(kal.timer));
$('golongan').onchange=async e=>{await post('/api/golongan',{golongan:+e.target.value});await loadConfig();summary();hitungSimulasi();ambilBanding()};

// ---- masuk pengelola
$('formMasuk').onsubmit=kirimMasuk;$('batalMasuk').onclick=batalMasuk;$('dlgMasuk').addEventListener('cancel',batalMasuk);
$('btnMasuk').onclick=async()=>{if(sesi.pengelola){await fetch('/api/keluar',{method:'POST'});await cekSesi();toast('Keluar dari mode pengelola.')}else if(await mintaMasuk()){}};

// ---- mulai
aturMode('pilih');cekSesi();
loadConfig().then(()=>{latest();ambilData();summary();ambilBanding()});
setInterval(latest,1000);setInterval(ambilBaru,500);setInterval(ambilData,10000);   // ambilBaru: titik baru tiap hasil baca; ambilData: menyamakan penuh
setInterval(summary,10000);setInterval(ambilBanding,15000);
