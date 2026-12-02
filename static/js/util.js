// util.js - fungsi bantu + variabel bersama (dimuat paling awal)
//   css()      ambil warna dari style.css        warna()   warna per kondisi
//   fmt()      format angka gaya Indonesia       jam()     timestamp -> jam:menit:detik
//   j()/post() panggil API server                tween()   angka bergerak halus
//   toast()    notifikasi kecil                  bunyi()   bip pendek (kalibrasi)
const KONDISI=['AKTIF','IDLE','STANDBY','MATI'];
const $=id=>document.getElementById(id);
const css=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const warna=s=>KONDISI.includes(s)?css('--'+s.toLowerCase()):css('--err');
const tinta=s=>KONDISI.includes(s)?css('--'+s.toLowerCase()+'Ink'):css('--errInk');
const fmt=(x,d)=>x==null||isNaN(x)?'-':Number(x).toLocaleString('id-ID',{minimumFractionDigits:d,maximumFractionDigits:d});
const rp=x=>'Rp'+fmt(x,x<1000?2:0);
const jam=ts=>new Date(ts*1000).toLocaleTimeString('id-ID',{hour12:false});
const rgba=(c,a)=>{if(!c||c[0]!=='#')return c;const n=parseInt(c.slice(1),16);return `rgba(${n>>16&255},${n>>8&255},${n&255},${a})`};
function durasi(s){s=Math.round(s);if(s<60)return s+' dtk';const m=Math.floor(s/60);if(m<60)return m+' mnt '+(s%60)+' dtk';return Math.floor(m/60)+' jam '+(m%60)+' mnt'}
const dipakai=(arti,k)=>!/^\(tidak dipakai/.test(arti[k]||'');
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function j(u,o,ulang=true){
  const r=await fetch(u,o);const d=await r.json().catch(()=>({}));
  // 401 = perlu kata sandi pengelola: minta masuk dulu, lalu ulangi permintaan yang sama sekali
  if(r.status===401&&ulang&&!u.startsWith('/api/masuk')){if(await mintaMasuk())return j(u,o,false)}
  if(!r.ok)throw new Error(d.pesan||'Gagal');return d}

// ---- masuk sebagai pengelola (hanya muncul bila server dijalankan dengan --sandi)
let sesi={perlu_sandi:false,pengelola:true},_masukSelesai=null;
async function cekSesi(){sesi=await fetch('/api/sesi').then(r=>r.json()).catch(()=>sesi);
  const b=$('btnMasuk');b.hidden=!sesi.perlu_sandi;b.textContent=sesi.pengelola?'Keluar':'Masuk pengelola'}
function mintaMasuk(){
  $('sandi').value='';$('errMasuk').textContent='';$('dlgMasuk').showModal();$('sandi').focus();
  return new Promise(res=>{_masukSelesai=res});
}
async function kirimMasuk(e){
  e.preventDefault();
  const r=await fetch('/api/masuk',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({sandi:$('sandi').value})});
  const d=await r.json().catch(()=>({}));
  if(!r.ok){$('errMasuk').textContent=d.pesan||'Gagal masuk';return}
  $('dlgMasuk').close();await cekSesi();toast('Masuk sebagai pengelola.');if(_masukSelesai){_masukSelesai(true);_masukSelesai=null}
}
function batalMasuk(){$('dlgMasuk').close();if(_masukSelesai){_masukSelesai(false);_masukSelesai=null}}
const post=(u,b)=>j(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)});
const chip=s=>`<span class="chip" style="background:${warna(s)};color:${tinta(s)}">${esc(s)}</span>`;
const kurangGerak=matchMedia('(prefers-reduced-motion: reduce)').matches;

// angka bergerak halus dari nilai lama ke nilai baru
function tween(el,to,d){
  if(!el)return;
  if(to==null||isNaN(to)){el.textContent='-';el._v=null;return}
  const from=el._v;el._v=to;
  if(from==null||kurangGerak||Math.abs(to-from)<Math.pow(10,-d)){el.textContent=fmt(to,d);return}
  const t0=performance.now(),dur=450;cancelAnimationFrame(el._raf);
  const step=t=>{const k=Math.min(1,(t-t0)/dur),e=1-Math.pow(1-k,3);el.textContent=fmt(from+(to-from)*e,d);if(k<1)el._raf=requestAnimationFrame(step)};
  el._raf=requestAnimationFrame(step);
}

function toast(html,ms=4500){
  const t=document.createElement('div');t.className='toast';t.innerHTML=html;$('toasts').appendChild(t);
  setTimeout(()=>t.remove(),ms);
  while($('toasts').children.length>3)$('toasts').firstChild.remove();
}

let audio=null;
function bunyi(frek=880,ms=120){
  try{audio=audio||new (window.AudioContext||window.webkitAudioContext)();const o=audio.createOscillator(),g=audio.createGain();
    o.frequency.value=frek;o.type='sine';g.gain.value=.08;o.connect(g).connect(audio.destination);o.start();o.stop(audio.currentTime+ms/1000)}catch(e){}
  try{navigator.vibrate&&navigator.vibrate(ms)}catch(e){}
}

// ---- variabel bersama, dipakai semua file js
let cfg=null;          // isi /api/config (profil, preset, golongan)
let prof=null;         // profil perangkat yang sedang dipilih
let rows=[];           // sampel untuk grafik (/api/history)
let last={};           // sampel terakhir (/api/latest)
let penanda=[];        // penanda kejadian di grafik
let pilihPreset='laptop';
