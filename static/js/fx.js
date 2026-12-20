/* Motion + optional sound effects. Loaded after app.js.
   - Sounds are synthesised with the Web Audio API (no audio files) and are OFF by default.
   - The speaker button in the navbar turns them on; the choice is remembered. */
(function () {
  'use strict';
  var root = document.documentElement;
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;

  function store(k, v) {
    try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) {}
    return null;
  }

  /* ---------- sound engine ---------- */
  var ctx = null;
  function soundOn() { return store('hd-sound') === 'on'; }

  function getCtx() {
    if (!ctx) {
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      try { ctx = new AC(); } catch (e) { return null; }
    }
    return ctx;
  }

  // Browsers keep audio paused until the person has clicked something. resume() returns when it is allowed.
  function unlock() {
    var c = getCtx();
    if (!c) return Promise.reject();
    if (c.state === 'running') return Promise.resolve(c);
    return c.resume().then(function () { return c.state === 'running' ? c : Promise.reject(); });
  }

  // Everything passes through a gentle low-pass filter so nothing sounds harsh or "electronic".
  var master = null;
  function out(c) {
    if (!master) {
      master = c.createGain();
      master.gain.value = 0.9;
      var lp = c.createBiquadFilter();
      lp.type = 'lowpass'; lp.frequency.value = 3200; lp.Q.value = 0.4;
      master.connect(lp); lp.connect(c.destination);
    }
    return master;
  }

  // One soft note: smooth attack, natural decay and a quiet overtone, so it reads as a small bell or
  // glass tap (like mail and chat apps use) instead of a beep. glideTo lets a note fall slightly.
  function note(c, freq, start, dur, vol, glideTo) {
    var t = c.currentTime + start, dest = out(c);
    [[1, 1, dur], [2, 0.22, dur * 0.55], [3.01, 0.07, dur * 0.3]].forEach(function (p) {
      var o = c.createOscillator(), g = c.createGain();
      o.type = 'sine';
      o.frequency.setValueAtTime(freq * p[0], t);
      if (glideTo) o.frequency.exponentialRampToValueAtTime(glideTo * p[0], t + dur * 0.8);
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(vol * p[1], t + 0.008);   // 8 ms attack: no click
      g.gain.exponentialRampToValueAtTime(0.0001, t + p[2]);
      o.connect(g); g.connect(dest);
      o.start(t); o.stop(t + p[2] + 0.03);
    });
  }

  // Only four sounds, each one note, the way business apps do it. No sound on ordinary button clicks.
  var SOUNDS = {
    notify:  function (c) { note(c, 988, 0, 0.9, 0.075); },        // new notification: one soft bell
    success: function (c) { note(c, 659, 0, 0.32, 0.07); },        // saved / created / sound switched on
    error:   function (c) { note(c, 247, 0, 0.3, 0.085, 196); },   // problem: one low tone that falls slightly
    star:    function (c) { note(c, 784, 0, 0.12, 0.05); }         // star picked: the same quiet tap for every rating
  };

  // play right now (used for things the person just did, so audio is already allowed)
  function play(name, arg) {
    if (!soundOn()) return;
    unlock().then(function (c) { SOUNDS[name](c, arg); }, function () {});
  }

  // play something caused by the page loading: wait for the first click if the browser still blocks audio
  function playOnLoad(name) {
    if (!soundOn()) return;
    unlock().then(function (c) { SOUNDS[name](c); }, function () {
      var started = Date.now();
      var once = function () {
        document.removeEventListener('pointerdown', once, true);
        document.removeEventListener('keydown', once, true);
        if (Date.now() - started < 10000) play(name); // skip if it would feel stale
      };
      document.addEventListener('pointerdown', once, true);
      document.addEventListener('keydown', once, true);
    });
  }

  /* ---------- sound toggle button ---------- */
  function syncToggle() {
    var on = soundOn();
    root.setAttribute('data-sound', on ? 'on' : 'off');
    document.querySelectorAll('.sound-toggle').forEach(function (b) {
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
      if (b.classList.contains('nav-icon-btn')) b.setAttribute('title', on ? 'Sound effects: on' : 'Sound effects: off');
    });
  }
  document.querySelectorAll('.sound-toggle').forEach(function (b) {
    b.addEventListener('click', function () {
      store('hd-sound', soundOn() ? 'off' : 'on');
      syncToggle();
      play('success');
    });
  });
  syncToggle();

  /* ---------- feedback on actions ---------- */
  document.querySelectorAll('.stars input').forEach(function (inp) {
    inp.addEventListener('change', function () {
      play('star');
      var label = inp.parentNode.querySelector('label[for="' + inp.id + '"]');
      if (label && !reduce) { label.classList.remove('fx-pop'); void label.offsetWidth; label.classList.add('fx-pop'); }
    });
  });

  // theme change: brief crossfade instead of a hard flip
  var themeBtn = document.getElementById('themeToggle');
  if (themeBtn && !reduce) themeBtn.addEventListener('click', function () {
    root.classList.add('fx-theming');
    setTimeout(function () { root.classList.remove('fx-theming'); }, 450);
  });

  // after a form is sent, show a spinner on its button so people see something happened (and cannot double-submit)
  var busyButtons = [];
  document.addEventListener('submit', function (e) {
    var f = e.target;
    if (e.defaultPrevented || !f || (f.method || '').toLowerCase() !== 'post') return;
    var btn = e.submitter || f.querySelector('button[type="submit"], button:not([type])');
    if (!btn || !btn.classList.contains('btn') || btn.classList.contains('fx-busy')) return;
    // wait one tick: disabling a button during submit would drop its name/value from the request
    setTimeout(function () {
      btn.dataset.fxHtml = btn.innerHTML;
      btn.classList.add('fx-busy');
      btn.setAttribute('aria-busy', 'true');
      btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>' + btn.textContent.trim();
      busyButtons.push(btn);
    }, 0);
  });
  // coming back with the browser's Back button must not show a stuck spinner
  window.addEventListener('pageshow', function (e) {
    if (!e.persisted) return;
    busyButtons.splice(0).forEach(function (b) {
      if (b.dataset.fxHtml !== undefined) b.innerHTML = b.dataset.fxHtml;
      b.classList.remove('fx-busy');
      b.removeAttribute('aria-busy');
    });
  });

  /* ---------- page entrance (dashboard + login) ---------- */
  function rise(list, base, step) {
    Array.prototype.forEach.call(list, function (el, i) {
      el.style.setProperty('--fx-d', (base + i * step) + 'ms');
      el.classList.add('fx-rise');
    });
  }

  if (!reduce) {
    rise(document.querySelectorAll('.hero'), 0, 0);
    rise(document.querySelectorAll('.stat-card'), 90, 70);
    var chartCards = [];
    document.querySelectorAll('.chart-box').forEach(function (box) {
      var card = box.closest('.card');
      if (card) chartCards.push(card);
    });
    rise(chartCards, 330, 90);
    rise(document.querySelectorAll('.auth-feature'), 250, 110);
    rise(document.querySelectorAll('.auth-form .card'), 150, 0);
  }

  // stat numbers count up from zero
  if (!reduce) document.querySelectorAll('.stat-card .num').forEach(function (el, i) {
    var target = parseInt(el.textContent.replace(/[^0-9-]/g, ''), 10);
    if (!isFinite(target) || target <= 0) return;
    var delay = 130 + i * 70, dur = 750, t0 = null;
    el.textContent = '0';
    function frame(ts) {
      if (t0 === null) t0 = ts;
      var p = Math.min(1, (ts - t0) / dur), eased = 1 - Math.pow(1 - p, 3);
      el.textContent = String(Math.round(target * eased));
      if (p < 1) requestAnimationFrame(frame); else el.textContent = String(target);
    }
    setTimeout(function () { requestAnimationFrame(frame); }, delay);
  });

  /* ---------- notifications: bell ring + ding when new items arrived ---------- */
  var bell = document.getElementById('bellBtn');
  var unread = 0;
  if (bell) {
    var dot = bell.querySelector('.dot');
    unread = dot ? parseInt(dot.textContent, 10) || 0 : 0;
    if (unread && !reduce) setTimeout(function () { bell.classList.add('fx-ring'); }, 700);
  }

  /* ---------- one sound per page load, by what the page is telling the person ---------- */
  var cue = null;
  if (document.querySelector('.alert-danger')) cue = 'error';
  else if (document.querySelector('.alert-success')) cue = 'success';
  else if (bell) {
    var last = parseInt(store('hd-unread') || '0', 10) || 0;
    if (unread > last) cue = 'notify';
  }
  if (bell) store('hd-unread', String(unread));
  if (cue) playOnLoad(cue);
})();
