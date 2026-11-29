// util.js - fungsi bantu + variabel bersama (dimuat paling awal)
//   css()    ambil warna dari style.css      warna()  warna per kondisi
//   fmt()    format angka gaya Indonesia     jam()    timestamp -> jam:menit:detik
//   j()/post() panggil API server
const KONDISI=['AKTIF','IDLE','STANDBY','MATI'];
const css=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const warna=s=>KONDISI.includes(s)?css('--'+s.toLowerCase()):css('--err');
const fmt=(x,d)=>x==null||isNaN(x)?'-':Number(x).toLocaleString('id-ID',{minimumFractionDigits:d,maximumFractionDigits:d});
const jam=ts=>new Date(ts*1000).toLocaleTimeString('id-ID');
const rgba=(c,a)=>{const n=parseInt(c.slice(1),16);return `rgba(${n>>16&255},${n>>8&255},${n&255},${a})`};
function durasi(s){s=Math.round(s);if(s<60)return s+' dtk';const m=Math.floor(s/60);if(m<60)return m+' mnt '+(s%60)+' dtk';return Math.floor(m/60)+' jam '+(m%60)+' mnt'}
const dipakai=(arti,k)=>!/^\(tidak dipakai/.test(arti[k]||'');
async function j(u,o){const r=await fetch(u,o);const d=await r.json().catch(()=>({}));if(!r.ok)throw new Error(d.pesan||'Gagal');return d}
const post=(u,b)=>j(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)});

// ---- variabel bersama, dipakai semua file js
let cfg = null;          // isi /api/config (profil, preset, golongan)
let prof = null;         // profil perangkat yang sedang dipilih
let rows = [];           // sampel untuk grafik (/api/history)
let last = {};           // sampel terakhir (/api/latest)
let pilihPreset = 'laptop';
