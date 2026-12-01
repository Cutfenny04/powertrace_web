// ikon.js - ikon SVG tiap jenis perangkat (kunci = "ikon" di data_perangkat.py)
const IKON={
 laptop:'<path d="M4 6h16v10H4z"/><path d="M2 19h20"/>',
 gaming:'<path d="M4 6h16v10H4z"/><path d="M2 19h20"/><path d="M9 11h3M10.5 9.5v3M15 10.5h.01"/>',
 tv:'<rect x="3" y="5" width="18" height="12" rx="1.5"/><path d="M8 21h8M12 17v4"/>',
 monitor:'<rect x="3" y="4" width="18" height="12" rx="1.5"/><path d="M9 20h6M12 16v4"/>',
 kipas:'<circle cx="12" cy="10" r="1.6"/><path d="M12 8.4C12 5 9 3.5 8 5.5s2 3 4 2.9M13.6 10c3.4 0 4.9 3 2.9 4s-3-2-2.9-4M10.4 10.6c-1.8 2.9-5.1 2.6-4.9.4s3.6-1.4 4.9-.4"/><path d="M12 12v8M8.5 21h7"/>',
 hp:'<rect x="7" y="2.5" width="10" height="19" rx="2"/><path d="M11 18.5h2"/>',
 proyektor:'<rect x="2.5" y="8" width="19" height="9" rx="2"/><circle cx="16" cy="12.5" r="2.5"/><path d="M6 12.5h4M5 17v2M19 17v2"/>',
 dispenser:'<path d="M8 3h8v5H8z"/><path d="M6 8h12v13H6z"/><path d="M10 13h1M13 13h1M11 16v2"/>',
 tambah:'<path d="M12 5v14M5 12h14"/>',
 lain:'<path d="M9 3v5M15 3v5"/><path d="M7 8h10v4a5 5 0 0 1-10 0z"/><path d="M12 17v4"/>'};
const svg=k=>`<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${IKON[k]||IKON.lain}</svg>`;
