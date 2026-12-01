// presentasi.js - mode presentasi untuk proyektor: layar penuh, angka besar,
// grafik kecil 2 menit terakhir. Buka lewat tombol "Presentasi", tutup dengan Esc.
function bukaPresentasi(){
  $('presentasi').hidden=false;presentasiIsi();
  const el=document.documentElement;if(el.requestFullscreen)el.requestFullscreen().catch(()=>{});
}
function tutupPresentasi(){
  $('presentasi').hidden=true;
  if(document.fullscreenElement&&document.exitFullscreen)document.exitFullscreen().catch(()=>{});
}
function presentasiIsi(){
  if($('presentasi').hidden)return;
  $('pNama').textContent=last.perangkat||cfg?.perangkat_aktif||'-';
  const s=$('pStatus');s.textContent=last.status||'-';s.style.background=warna(last.status);s.style.color=tinta(last.status);
  $('pArti').textContent=prof&&prof.arti[last.status]?prof.arti[last.status]:'';
  tween($('pDaya'),last.p_mentah??last.p,1);
  $('pV').textContent=fmt(last.v,1)+' V';$('pI').textContent=fmt(last.i,3)+' A';$('pPf').textContent=fmt(last.pf,2);$('pE').textContent=fmt(last.e,3)+' kWh';
  gambarSpark();
}
// garis daya 2 menit terakhir, digambar langsung di canvas
function gambarSpark(){
  const cv=$('pSpark'),dpr=window.devicePixelRatio||1,w=cv.clientWidth,h=cv.clientHeight;if(!w)return;
  cv.width=w*dpr;cv.height=h*dpr;const c=cv.getContext('2d');c.scale(dpr,dpr);c.clearRect(0,0,w,h);
  const now=Date.now()/1000,r=rows.filter(x=>x.ts>now-120);if(r.length<2)return;
  const mx=Math.max(1,...r.map(x=>x.p||0))*1.15,X=t=>(t-(now-120))/120*w,Y=p=>h-6-(p/mx)*(h-12);
  c.strokeStyle='rgba(255,255,255,.12)';c.lineWidth=1;for(let q=1;q<4;q++){c.beginPath();c.moveTo(0,h*q/4);c.lineTo(w,h*q/4);c.stroke()}
  c.beginPath();r.forEach((x,q)=>q?c.lineTo(X(x.ts),Y(x.p||0)):c.moveTo(X(x.ts),Y(x.p||0)));
  c.strokeStyle='#D4AF37';c.lineWidth=2.5;c.stroke();
  c.lineTo(X(r.at(-1).ts),h);c.lineTo(X(r[0].ts),h);c.closePath();c.fillStyle='rgba(212,175,55,.12)';c.fill();
}
