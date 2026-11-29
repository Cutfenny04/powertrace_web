// app.js - titik mulai: tema, tombol, lalu ambil data berkala (dimuat paling akhir)
// ---- tema terang/gelap
(function(){try{const t=localStorage.getItem('pt-tema');if(t)document.documentElement.dataset.theme=t}catch(e){}})();
document.getElementById('tema').onclick=()=>{const r=document.documentElement;const gelap=r.dataset.theme?r.dataset.theme==='dark':matchMedia('(prefers-color-scheme: dark)').matches;
  r.dataset.theme=gelap?'light':'dark';try{localStorage.setItem('pt-tema',r.dataset.theme)}catch(e){};if(chart)chart.update();legend();};

// ---- tombol & pilihan
document.getElementById('golongan').onchange=async e=>{await post('/api/golongan',{golongan:+e.target.value});summary()};
document.getElementById('rentang').onchange=history;

// ---- mulai
loadConfig().then(()=>{latest();history();summary()});
setInterval(latest,1000);setInterval(history,2000);setInterval(summary,10000);
