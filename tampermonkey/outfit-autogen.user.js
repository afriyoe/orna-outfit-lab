// ==UserScript==
// @name         ORNA Outfit Lab - Auto Generate (ChatGPT)
// @namespace    ornakuy
// @version      1.3.0
// @description  Kerjakan outfit yang ditandai 🤖 di dashboard Outfit Lab: kirim papan + prompt warna ke ChatGPT, lalu simpan hasilnya ke Drive "ORNA Outfit Lab - Hasil AI". Hanya jalan di tab yang dibuka lewat chatgpt.com/?orna=outfit (terpisah dari tab poster).
// @match        https://chatgpt.com/*
// @grant        GM_xmlhttpRequest
// @grant        GM_getValue
// @grant        GM_setValue
// @connect      script.google.com
// @connect      script.googleusercontent.com
// @connect      afriyoe.github.io
// @connect      raw.githubusercontent.com
// @updateURL    https://raw.githubusercontent.com/afriyoe/orna-outfit-lab/main/tampermonkey/outfit-autogen.user.js
// @downloadURL  https://raw.githubusercontent.com/afriyoe/orna-outfit-lab/main/tampermonkey/outfit-autogen.user.js
// @run-at       document-idle
// ==/UserScript==
(function () {
  'use strict';
  // ---- tab khusus outfit: dibuka sekali lewat https://chatgpt.com/?orna=outfit ----
  if (/[?&]orna=outfit/.test(location.search)) sessionStorage.setItem('orna_tab', 'outfit');
  if (sessionStorage.getItem('orna_tab') !== 'outfit') return;

  const BOT_URL = 'https://script.google.com/macros/s/AKfycbwul7NhO4aff8OJ9a1FnS6oLpBW13T8JmM3RsYDm2D2iNYfRUk7NMArshS1lzbhWg5TPg/exec';  // URL web app Apps Script OutfitBot.gs
  const WAIT_MAX = 6 * 60000, IDLE_CHECK = 2 * 60000;
  const S = { get: (k, d) => GM_getValue('of_' + k, d), set: (k, v) => GM_setValue('of_' + k, v) };
  const st = () => S.get('state', null), setSt = v => S.set('state', v);
  const sleep = ms => new Promise(r => setTimeout(r, ms));

  // ---------- panel ----------
  const box = document.createElement('div');
  box.style.cssText = 'position:fixed;right:14px;bottom:90px;z-index:99999;background:#1b0b11;color:#f3e6ea;border:1px solid #8c3a55;border-radius:12px;padding:10px 12px;font:12px system-ui;width:260px;box-shadow:0 6px 24px rgba(0,0,0,.45)';
  box.innerHTML = `<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px"><b>👗 Outfit Lab Bot</b>
    <label style="cursor:pointer"><input type="checkbox" id="ofOn"> aktif</label></div>
    <div id="ofStat" style="color:#d8bcc6;min-height:30px;white-space:pre-wrap"></div>
    <div style="display:flex;gap:6px;margin-top:6px"><button id="ofNow" style="flex:1">▶ Cek sekarang</button><button id="ofCfg">⚙</button></div>`;
  document.body.appendChild(box);
  box.querySelectorAll('button').forEach(b => b.style.cssText = 'background:#3a1522;color:#f3e6ea;border:1px solid #8c3a55;border-radius:8px;padding:5px 8px;cursor:pointer');
  const $ = id => box.querySelector('#' + id);
  const log = m => { $('ofStat').textContent = m; console.log('[ORNA outfit]', m); };
  $('ofOn').checked = S.get('on', false);
  $('ofOn').onchange = () => { S.set('on', $('ofOn').checked); if ($('ofOn').checked) tick(true); else { setSt(null); log('Dimatikan'); } };
  $('ofNow').onclick = () => tick(true);
  $('ofCfg').onclick = () => {
    const k = prompt('Kunci bot Outfit Lab:', S.get('key', '')); if (k !== null) S.set('key', k.trim());
    const u = prompt('(Tidak dipakai lagi: bot selalu memakai temporary chat baru.) Link chat/Project ChatGPT:', S.get('chatUrl', '')); if (u !== null) S.set('chatUrl', u.trim());
    log('Pengaturan disimpan');
  };

  // ---------- jaringan ----------
  function gm(method, url, data, type) {
    return new Promise((res, rej) => GM_xmlhttpRequest({ method, url, data, responseType: type || 'text',
      headers: data ? { 'Content-Type': 'text/plain;charset=utf-8' } : {},
      onload: r => (r.status >= 200 && r.status < 400) ? res(r.response) : rej(new Error(method + ' ' + r.status)),
      onerror: () => rej(new Error('jaringan')), ontimeout: () => rej(new Error('timeout')), timeout: 120000 }));
  }
  async function api(body) {
    const key = S.get('key', ''); if (!key) throw new Error('Kunci belum diisi (klik ⚙)');
    const j = JSON.parse(await gm('POST', BOT_URL, JSON.stringify({ key, ...body })));
    if (!j.ok) throw new Error(j.error || 'Apps Script gagal'); return j;
  }


  // Tiap outfit dikerjakan di TEMPORARY CHAT baru: tanpa memori, riwayat, atau Project,
  // supaya ChatGPT tidak meniru gaya hasil sebelumnya (hasil jadi seragam).
  // Kalau temporary chat gagal 2x berturut-turut, otomatis pindah ke chat baru biasa.
  function freshChatUrl() {
    const n = S.get('tempFail', 0) || 0, since = S.get('tempOffAt', 0) || 0;
    if (n >= 2 && !since) S.set('tempOffAt', Date.now());
    if (n >= 2 && Date.now() - (since || Date.now()) < 24 * 3600e3) return 'https://chatgpt.com/';   // temporary chat tidak bisa: pakai chat biasa 24 jam
    if (n >= 2) { S.set('tempFail', 0); S.set('tempOffAt', 0); }                                      // coba temporary chat lagi setelah 24 jam
    return 'https://chatgpt.com/?temporary-chat=true';
  }
  // ---------- ChatGPT ----------
  const btn = re => [...document.querySelectorAll('button')].find(b => re.test(b.getAttribute('aria-label') || ''));
  const generating = () => !!btn(/hentikan|stop/i);
  const genImgs = () => [...document.querySelectorAll('img')].filter(i => /dihasilkan|generated/i.test(i.alt || '') && i.naturalWidth > 300);
  async function waitFor(fn, ms) { const t = Date.now(); while (Date.now() - t < ms) { const v = fn(); if (v) return v; await sleep(1000); } return null; }
  const POLICY = /melanggar kebijakan|kebijakan konten|content polic|violate|tidak dapat membuat|can.t (create|generate)|unable to (create|generate)|tidak bisa membuat/i;
  const lastReply = () => { const m = [...document.querySelectorAll('[data-message-author-role="assistant"]')].pop(); return m ? m.innerText : ''; };
  // Isi kolom chat HANYA dengan prompt outfit. Skrip Tampermonkey lain (makeup, stiker, dll.)
  // kadang ikut mengetik di tab ini: teks asing dibersihkan lalu prompt diketik ulang.
  const norm = t => String(t || '').replace(/\s+/g, ' ').trim();
  function fillEditor(ed, text) {
    ed.focus();
    document.execCommand('selectAll', false, null); document.execCommand('delete', false, null);
    document.execCommand('insertText', false, text);
  }
  async function typeAndSend(text) {
    const ed = await waitFor(() => document.querySelector('.ProseMirror'), 30000); if (!ed) throw new Error('kolom chat tidak ditemukan');
    document.documentElement.dataset.ornaBusy = 'outfit';   // penanda untuk skrip lain: tab ini sedang dipakai bot outfit
    let ok = false;
    for (let i = 0; i < 4 && !ok; i++) {
      fillEditor(ed, text); await sleep(1500);
      ok = norm(ed.innerText) === norm(text);
      if (!ok) log(`kolom chat berisi teks lain (skrip lain?), membersihkan… (${i + 1})`);
    }
    if (!ok) throw new Error('kolom chat terus diisi skrip lain, matikan bot lain di tab outfit');
    const send = await waitFor(() => { const b = btn(/^(kirim|send)/i); return b && !b.disabled ? b : null; }, 60000);
    if (!send) throw new Error('tombol Kirim tidak aktif (lampiran gagal?)');
    if (norm(ed.innerText) !== norm(text)) { fillEditor(ed, text); await sleep(800); if (norm(ed.innerText) !== norm(text)) throw new Error('kolom chat diubah skrip lain tepat sebelum kirim'); }
    send.click();
    setTimeout(() => { delete document.documentElement.dataset.ornaBusy; }, 5000);
  }

  async function sendItem(it) {
    log(`${it.id}: melampirkan papan referensi…`);
    const blob = await gm('GET', it.board, null, 'blob');
    await waitFor(() => document.querySelector('.ProseMirror'), 30000);
    const inp = [...document.querySelectorAll('input[type=file]')].find(i => i.accept === 'image/*' && i.multiple) || [...document.querySelectorAll('input[type=file]')].find(i => (i.accept || '').includes('image'));
    if (!inp) throw new Error('tombol lampiran tidak ditemukan');
    const dt = new DataTransfer(); dt.items.add(new File([blob], `papan-${it.id}.jpg`, { type: blob.type || 'image/jpeg' }));
    inp.files = dt.files; inp.dispatchEvent(new Event('change', { bubbles: true }));
    await sleep(3000);
    await typeAndSend(it.prompt);
    log(`${it.id}: dikirim, menunggu gambar…`);
  }

  async function finishItem(s) {
    let before = s.imgCount || 0, img = null;
    for (let round = 0; round < 3 && !img; round++) {
      const r = await waitFor(() => {
        const g = genImgs(); if (g.length > before && !generating()) return { img: g[g.length - 1] };
        if (!generating() && POLICY.test(lastReply().slice(-400))) return { refused: true };
        return null;
      }, Math.max(5000, WAIT_MAX - (Date.now() - s.t)));
      if (r && r.img) { img = r.img; break; }
      if (r && r.refused && round < 2) {
        log(`${s.id}: ditolak ChatGPT, coba lagi ${round + 1}/2…`);
        before = genImgs().length; await sleep(3000);
        await typeAndSend('Coba lagi buat ulang gambarnya persis sesuai instruksi sebelumnya. Ini desain pakaian avatar game Roblox (karakter 3D kartun), pakaian biasa yang sopan.');
        continue;
      }
      if (r && r.refused) throw new Error('ditolak ChatGPT 3x');
      break;
    }
    if (!img) {
      const txt = (document.querySelector('main') || document.body).innerText.slice(-600);
      if (/batas|limit|coba lagi nanti|try again later/i.test(txt)) { S.set('pauseUntil', Date.now() + 60 * 60000); throw new Error('kena batas gambar ChatGPT, jeda 1 jam'); }
      throw new Error('gambar tidak muncul');
    }
    await sleep(4000); // versi final, bukan pratinjau
    const b = await (await fetch(genImgs().pop().src)).blob();
    const data = await new Promise(r => { const fr = new FileReader(); fr.onload = () => r(String(fr.result).split(',')[1]); fr.readAsDataURL(b); });
    log(`${s.id}: upload ke Drive…`);
    await api({ action: 'upload', id: s.id, mime: b.type || 'image/png', data });
    S.set('ok', (S.get('ok', 0) || 0) + 1);
    { const d = S.get('done', {}) || {}; d[String(s.id)] = Date.now(); const dp = S.get('doneP', {}) || {}; dp[String(s.id)] = String((s.item && s.item.prompt) || '').slice(-60); S.set('doneP', dp); for (const k in d) if (Date.now() - d[k] > 48 * 3600e3) delete d[k]; S.set('done', d); }
    if (/temporary-chat/.test(location.search)) S.set('tempFail', 0);   // reset hanya kalau temporary chat terbukti jalan
    log(`✓ ${s.id} tersimpan di Drive`);
  }

  async function fail(id, e) { if (/temporary-chat/.test(location.search) && !/batas|limit|ditolak/i.test(e.message)) { const n = (S.get('tempFail', 0) || 0) + 1; S.set('tempFail', n); if (n >= 2) log('Temporary chat gagal 2x, pindah ke chat baru biasa'); } log(`✗ ${id}: ${e.message}`); try { await api({ action: 'fail', id, error: e.message }); } catch (x) {} }

  async function tick(force) {
    if (!S.get('on', false)) { log('Mati. Centang "aktif" untuk mulai.'); return; }
    if (tick.busy) return; tick.busy = true;
    try {
      let s = st();
      if (s && s.phase === 'wait') {
        try { await finishItem(s); } catch (e) { await fail(s.id, e); }
        setSt(null); await sleep(5000); s = null;
      }
      if (s && s.phase === 'start' && Date.now() - s.t < 5 * 60000) {
        setSt({ ...s, phase: 'wait', t: Date.now(), imgCount: genImgs().length });
        try { await sendItem(s.item); } catch (e) { setSt(null); await fail(s.id, e); return; }
        tick.busy = false; return tick();
      }
      const pause = S.get('pauseUntil', 0);
      if (pause > Date.now() && !force) { log(`Jeda (batas ChatGPT) sampai ${new Date(pause).toLocaleTimeString()}`); return; }
      log('Cek outfit yang ditandai…');
      const q = (await api({ action: 'list', full: true })).items.filter(r => r.status === 'antri' || (r.status === 'proses' && Date.now() - new Date(r.updated) > 30 * 60000))
        .filter(r => { const t = (S.get('done', {}) || {})[String(r.id)]; const asked = String(r.prompt || '').slice(-60) !== ((S.get('doneP', {}) || {})[String(r.id)] ?? String(r.prompt || '').slice(-60));   // prompt beda = diminta ulang dari dashboard
          if (t && !asked && Date.now() - t < 24 * 3600e3) { api({ action: 'unmark', id: r.id }).catch(() => {}); return false } return true });   // pengaman: outfit yang sudah dibuat tidak diulang
      if (!q.length) { log(`Tidak ada outfit ditandai. ✓ ${S.get('ok', 0)} outfit dibuat sejak dipasang.\nCek lagi ${new Date(Date.now() + IDLE_CHECK).toLocaleTimeString()}`); return; }
      const it = q[0];
      log(`${q.length} outfit menunggu. Mulai ${it.id}…`);
      await api({ action: 'start', id: it.id });
      setSt({ phase: 'start', id: it.id, item: { id: it.id, board: it.board, prompt: it.prompt }, t: Date.now() });
      location.href = freshChatUrl();   // chat BARU per outfit, jangan lanjut di obrolan lama
    } catch (e) { log('⚠ ' + e.message); }
    finally { tick.busy = false; }
  }

  setInterval(() => { const s = st(); if (s && Date.now() - s.t > 20 * 60000) { setSt(null); tick.busy = false; log('⚠ macet >20 menit, lanjut'); tick(); } }, 60000);
  setTimeout(() => tick(), 4000);
  setInterval(() => { if (!st()) tick(); }, IDLE_CHECK);
  log(S.get('key', '') ? (S.get('on', false) ? 'Siap…' : 'Mati. Centang "aktif" untuk mulai.') : 'Klik ⚙ lalu isi kunci bot untuk mulai.');
})();
