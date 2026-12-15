/* Botón explícito para instalar la PWA del portal Olist Analytics (issue #44).
 * - Usa el evento beforeinstallprompt capturado tempranamente en <head> (window.__olistPwaPrompt).
 * - Si el navegador lo soporta (Chrome/Edge/Android), abre el modal nativo de instalación.
 * - En iOS Safari o cuando el navegador no dispara beforeinstallprompt, muestra instrucciones breves.
 * - Se oculta automáticamente si la app ya corre instalada (standalone) o si el usuario cierra el pill.
 */
(function () {
  "use strict";

  var DISMISS_KEY = "olist_pwa_dismissed";

  function estaInstalada() {
    return (
      (window.matchMedia && window.matchMedia("(display-mode: standalone)").matches) ||
      window.navigator.standalone === true ||
      (document.referrer && document.referrer.indexOf("android-app://") === 0)
    );
  }

  if (estaInstalada()) return;

  try {
    if (window.sessionStorage && window.sessionStorage.getItem(DISMISS_KEY) === "1") {
      return;
    }
  } catch (e) {}

  // Respaldo por si beforeinstallprompt llega después de cargar este script
  window.addEventListener("beforeinstallprompt", function (e) {
    e.preventDefault();
    window.__olistPwaPrompt = e;
  });

  function detectarPlataforma() {
    var ua = navigator.userAgent || "";
    var isIOS =
      /iPad|iPhone|iPod/.test(ua) ||
      (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
    if (isIOS) return "ios";
    if (/Android/i.test(ua)) return "android";
    return "desktop";
  }

  function inyectarEstilos() {
    if (document.getElementById("olist-pwa-style")) return;
    var css =
      "#olist-pwa-wrap{" +
      "position:fixed;right:1.15rem;bottom:1.15rem;z-index:999990;" +
      "display:inline-flex;align-items:center;gap:0.25rem;" +
      "background:#ED5700;color:#FFFFFF;border:1px solid rgba(255,255,255,0.22);" +
      "border-radius:999px;padding:0.25rem 0.35rem 0.25rem 0.25rem;" +
      "box-shadow:0 10px 26px rgba(42,26,18,0.22),0 2px 6px rgba(237,87,0,0.35);" +
      "font-family:Poppins,system-ui,-apple-system,sans-serif;" +
      "animation:olistPwaIn .35s cubic-bezier(.16,1,.3,1) both;" +
      "}" +
      "@media (max-width:768px){#olist-pwa-wrap{right:0.85rem;bottom:5.25rem;}}" +
      "#olist-pwa-btn{" +
      "appearance:none;border:0;background:transparent;color:#FFFFFF;cursor:pointer;" +
      "display:inline-flex;align-items:center;gap:0.45rem;" +
      "padding:0.42rem 0.7rem 0.42rem 0.65rem;border-radius:999px;" +
      "font:600 0.84rem/1 Poppins,system-ui,-apple-system,sans-serif;letter-spacing:0.01em;" +
      "}" +
      "#olist-pwa-btn:hover{background:rgba(255,255,255,0.14);}" +
      "#olist-pwa-btn:focus-visible,#olist-pwa-close:focus-visible,#olist-pwa-modal-close:focus-visible{" +
      "outline:2px solid #2A1A12;outline-offset:2px;" +
      "}" +
      "#olist-pwa-close{" +
      "appearance:none;border:0;background:rgba(42,26,18,0.18);color:#FFFFFF;cursor:pointer;" +
      "width:1.65rem;height:1.65rem;border-radius:999px;" +
      "display:inline-flex;align-items:center;justify-content:center;" +
      "font:600 0.95rem/1 system-ui,sans-serif;padding:0;" +
      "}" +
      "#olist-pwa-close:hover{background:rgba(42,26,18,0.32);}" +
      "#olist-pwa-backdrop{" +
      "position:fixed;inset:0;z-index:999999;background:rgba(42,26,18,0.48);" +
      "display:flex;align-items:center;justify-content:center;padding:1rem;" +
      "font-family:Poppins,system-ui,-apple-system,sans-serif;" +
      "}" +
      "#olist-pwa-modal{" +
      "background:#FBF6F1;color:#2A1A12;border:1px solid #E6CAB1;" +
      "border-top:4px solid #ED5700;border-radius:16px;max-width:24rem;width:100%;" +
      "padding:1.25rem 1.35rem;box-shadow:0 20px 48px rgba(42,26,18,0.28);" +
      "}" +
      "#olist-pwa-modal h3{margin:0 0 0.5rem;font-size:1.05rem;font-weight:700;color:#2A1A12;}" +
      "#olist-pwa-modal p{margin:0 0 0.65rem;font-size:0.86rem;line-height:1.45;color:#5A4336;}" +
      "#olist-pwa-modal ol{margin:0 0 1rem;padding-left:1.2rem;font-size:0.86rem;line-height:1.5;}" +
      "#olist-pwa-modal li{margin-bottom:0.35rem;}" +
      "#olist-pwa-modal-close{" +
      "appearance:none;border:0;background:#ED5700;color:#FFFFFF;cursor:pointer;" +
      "padding:0.55rem 1.1rem;border-radius:10px;font:600 0.85rem/1 Poppins,system-ui,sans-serif;" +
      "width:100%;" +
      "}" +
      "#olist-pwa-modal-close:hover{background:#B84200;}" +
      "@keyframes olistPwaIn{from{opacity:0;transform:translateY(10px) scale(.96)}to{opacity:1;transform:none}}" +
      "@media (prefers-reduced-motion:reduce){#olist-pwa-wrap{animation:none;}}";
    var st = document.createElement("style");
    st.id = "olist-pwa-style";
    st.textContent = css;
    document.head.appendChild(st);
  }

  function quitarUI() {
    var wrap = document.getElementById("olist-pwa-wrap");
    if (wrap) wrap.remove();
    var bd = document.getElementById("olist-pwa-backdrop");
    if (bd) bd.remove();
  }

  function mostrarInstrucciones() {
    if (document.getElementById("olist-pwa-backdrop")) return;
    var plat = detectarPlataforma();
    var titulo = "Instalar Olist Analytics";
    var intro = "Agregá el portal a tu pantalla de inicio para abrirlo como app:";
    var pasos = [];

    if (plat === "ios") {
      pasos = [
        "Abrí este enlace en <strong>Safari</strong> (en iPhone/iPad solo Safari permite instalar apps web).",
        "Tocá el botón <strong>Compartir</strong> (cuadrado con flecha hacia arriba) en la barra inferior.",
        "Elegí <strong>«Agregar a pantalla de inicio»</strong> y confirmá."
      ];
    } else if (plat === "android") {
      pasos = [
        "Abrí este enlace en <strong>Chrome</strong> (no desde el navegador interno de WhatsApp o Telegram).",
        "Tocá el menú <strong>⋮</strong> arriba a la derecha.",
        "Elegí <strong>«Instalar app»</strong> o <strong>«Agregar a la pantalla principal»</strong>."
      ];
    } else {
      pasos = [
        "En <strong>Chrome o Edge</strong>, buscá el ícono de instalación al final de la barra de direcciones.",
        "También podés abrir el menú <strong>⋮</strong> → <strong>Guardar y compartir</strong> → <strong>Instalar Olist Analytics</strong>."
      ];
    }

    var bd = document.createElement("div");
    bd.id = "olist-pwa-backdrop";
    bd.setAttribute("role", "dialog");
    bd.setAttribute("aria-modal", "true");
    bd.setAttribute("aria-labelledby", "olist-pwa-modal-title");
    bd.innerHTML =
      '<div id="olist-pwa-modal">' +
      '<h3 id="olist-pwa-modal-title">' + titulo + "</h3>" +
      "<p>" + intro + "</p>" +
      "<ol>" + pasos.map(function (p) { return "<li>" + p + "</li>"; }).join("") + "</ol>" +
      '<button type="button" id="olist-pwa-modal-close">Entendido</button>' +
      "</div>";

    function cerrar() {
      bd.remove();
      document.removeEventListener("keydown", onKey);
    }
    function onKey(ev) {
      if (ev.key === "Escape") cerrar();
    }

    bd.addEventListener("click", function (ev) {
      if (ev.target === bd) cerrar();
    });
    document.addEventListener("keydown", onKey);
    document.body.appendChild(bd);
    var closeBtn = document.getElementById("olist-pwa-modal-close");
    if (closeBtn) {
      closeBtn.addEventListener("click", cerrar);
      closeBtn.focus();
    }
  }

  function montarBoton() {
    if (estaInstalada() || document.getElementById("olist-pwa-wrap")) return;
    inyectarEstilos();

    var wrap = document.createElement("div");
    wrap.id = "olist-pwa-wrap";

    var btn = document.createElement("button");
    btn.id = "olist-pwa-btn";
    btn.type = "button";
    btn.setAttribute("aria-label", "Instalar aplicación Olist Analytics");
    btn.innerHTML =
      '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
      'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
      '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>' +
      '<polyline points="7 10 12 15 17 10"/>' +
      '<line x1="12" y1="15" x2="12" y2="3"/></svg>' +
      "<span>Instalar app</span>";

    btn.addEventListener("click", function () {
      var promptEvent = window.__olistPwaPrompt;
      if (promptEvent && typeof promptEvent.prompt === "function") {
        promptEvent.prompt();
        if (promptEvent.userChoice && typeof promptEvent.userChoice.then === "function") {
          promptEvent.userChoice.then(function (choice) {
            window.__olistPwaPrompt = null;
            if (choice && choice.outcome === "accepted") {
              quitarUI();
            }
          });
        } else {
          window.__olistPwaPrompt = null;
        }
      } else {
        mostrarInstrucciones();
      }
    });

    var close = document.createElement("button");
    close.id = "olist-pwa-close";
    close.type = "button";
    close.setAttribute("aria-label", "Ocultar botón de instalación");
    close.textContent = "×";
    close.addEventListener("click", function () {
      try {
        if (window.sessionStorage) window.sessionStorage.setItem(DISMISS_KEY, "1");
      } catch (e) {}
      quitarUI();
    });

    wrap.appendChild(btn);
    wrap.appendChild(close);
    document.body.appendChild(wrap);
  }

  window.addEventListener("appinstalled", function () {
    window.__olistPwaPrompt = null;
    quitarUI();
  });

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", montarBoton);
  } else {
    montarBoton();
  }
})();
