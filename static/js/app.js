/* theme toggle, flash auto-dismiss, confirm dialogs, chart helper */
(function () {
  var root = document.documentElement;
  var btn = document.getElementById('themeToggle');
  if (btn) btn.addEventListener('click', function () {
    var next = root.getAttribute('data-bs-theme') === 'dark' ? 'light' : 'dark';
    root.setAttribute('data-bs-theme', next);
    try { localStorage.setItem('hd-theme', next); } catch (e) {}
    window.dispatchEvent(new Event('themechange'));
  });

  document.querySelectorAll('.alert.auto-dismiss').forEach(function (el) {
    setTimeout(function () {
      if (window.bootstrap) bootstrap.Alert.getOrCreateInstance(el).close();
    }, 6000);
  });

  document.querySelectorAll('form[data-confirm]').forEach(function (f) {
    f.addEventListener('submit', function (e) {
      if (!confirm(f.getAttribute('data-confirm'))) e.preventDefault();
    });
  });

  // charts: one helper so every chart follows the light/dark theme
  var charts = [];
  function theme() {
    if (!window.Chart) return;
    var dark = root.getAttribute('data-bs-theme') === 'dark';
    Chart.defaults.color = dark ? '#c7cbe8' : '#4b5170';
    Chart.defaults.borderColor = dark ? 'rgba(255,255,255,.09)' : 'rgba(30,27,75,.08)';
    Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
  }
  window.hdChart = function (id, config) {
    var el = document.getElementById(id);
    if (!el || !window.Chart) return;
    theme();
    config.options = config.options || {};
    config.options.maintainAspectRatio = false;
    charts.push(new Chart(el, config));
  };
  window.addEventListener('themechange', function () {
    theme();
    charts.forEach(function (c) { c.update(); });
  });
})();

/* show / hide password: adds an eye button to every password box */
(function () {
  document.querySelectorAll('input[type="password"]').forEach(function (input) {
    var wrap = document.createElement('div');
    wrap.className = 'pw-wrap' + (input.classList.contains('w-auto') ? ' pw-inline' : '');
    // margin classes (mb-3 etc.) belong on the wrapper so the eye button stays centred on the box
    Array.prototype.slice.call(input.classList).forEach(function (c) {
      if (/^m[tb]-\d$/.test(c)) { input.classList.remove(c); wrap.classList.add(c); }
    });
    input.parentNode.insertBefore(wrap, input);
    wrap.appendChild(input);
    input.classList.add('pw-input');

    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'pw-toggle';
    btn.setAttribute('aria-label', 'Show password');
    btn.setAttribute('title', 'Show password');
    btn.innerHTML = '<i class="bi bi-eye"></i>';
    wrap.appendChild(btn);

    btn.addEventListener('click', function () {
      var show = input.type === 'password';
      input.type = show ? 'text' : 'password';
      btn.innerHTML = show ? '<i class="bi bi-eye-slash"></i>' : '<i class="bi bi-eye"></i>';
      var label = show ? 'Hide password' : 'Show password';
      btn.setAttribute('aria-label', label);
      btn.setAttribute('title', label);
      input.focus();
    });
  });
})();
