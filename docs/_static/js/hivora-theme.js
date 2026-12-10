/*
 * Hell-/Dunkelmodus fuer die Doku.
 *
 * Verhaelt sich wie der ThemeProvider des hivora-cloud Frontends
 * (hivora-frontend/src/components/theme-provider.tsx):
 *
 *   - drei Zustaende: "light", "dark", "system" (Standard "system")
 *   - die aufgeloeste Variante liegt als Klasse auf <html>
 *   - gespeichert unter demselben localStorage-Schluessel wie im Frontend,
 *     damit die Einstellung mitwandert, falls Doku und App jemals unter
 *     derselben Origin liegen
 *
 * Das erstmalige Setzen der Klasse passiert bereits inline im <head>
 * (siehe _templates/layout.html), damit beim Laden nichts aufblitzt.
 * Diese Datei kuemmert sich nur um die Bedienelemente.
 */
(function () {
  "use strict";

  var STORAGE_KEY = "vite-ui-theme";
  var root = document.documentElement;
  var media = window.matchMedia("(prefers-color-scheme: dark)");

  function readStored() {
    try {
      return window.localStorage.getItem(STORAGE_KEY);
    } catch (err) {
      // Privater Modus o. Ae. – dann bleibt es bei "system".
      return null;
    }
  }

  function writeStored(theme) {
    try {
      window.localStorage.setItem(STORAGE_KEY, theme);
    } catch (err) {
      /* Speichern ist optional; die Auswahl gilt trotzdem fuer diese Seite. */
    }
  }

  function apply(theme) {
    var resolved = theme === "system" ? (media.matches ? "dark" : "light") : theme;
    root.classList.remove("light", "dark");
    root.classList.add(resolved);
    root.setAttribute("data-hivora-theme", theme);
    markActive(theme);
  }

  function markActive(theme) {
    var buttons = document.querySelectorAll("[data-hivora-theme-set]");
    for (var i = 0; i < buttons.length; i++) {
      var isActive = buttons[i].getAttribute("data-hivora-theme-set") === theme;
      buttons[i].classList.toggle("is-active", isActive);
      buttons[i].setAttribute("aria-checked", isActive ? "true" : "false");
    }
  }

  function init() {
    var current = readStored() || "system";

    var buttons = document.querySelectorAll("[data-hivora-theme-set]");
    for (var i = 0; i < buttons.length; i++) {
      buttons[i].addEventListener("click", function (event) {
        var theme = event.currentTarget.getAttribute("data-hivora-theme-set");
        writeStored(theme);
        apply(theme);
      });
    }

    apply(current);
  }

  // Im Systemmodus dem Betriebssystem folgen, ohne dass neu geladen wird.
  var onSystemChange = function () {
    if ((readStored() || "system") === "system") {
      apply("system");
    }
  };

  if (typeof media.addEventListener === "function") {
    media.addEventListener("change", onSystemChange);
  } else if (typeof media.addListener === "function") {
    media.addListener(onSystemChange); // Safari < 14
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
