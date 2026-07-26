(function () {
  "use strict";

  var script = document.currentScript;
  var isProductionHost = /(^|\.)kazbek-meretukov\.ru$/i.test(window.location.hostname);
  var metrikaId = script && script.dataset.metrikaId;
  var mailId = script && script.dataset.mailId;
  var attributionKeys = [
    "utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term", "yclid", "gclid"
  ];
  var storageKey = "school_attribution";
  var journeyKey = "school_attribution_journey";
  var maxAge = 30 * 24 * 60 * 60 * 1000;

  function readJson(key, fallback) {
    try {
      return JSON.parse(window.localStorage.getItem(key) || "") || fallback;
    } catch (_) {
      return fallback;
    }
  }

  function saveAttribution() {
    try {
      var params = new URLSearchParams(window.location.search);
      var current = {};
      attributionKeys.forEach(function (key) {
        var value = params.get(key);
        if (value) current[key] = value.slice(0, 1000);
      });
      var stored = readJson(storageKey, {});
      if (stored.savedAt && Date.now() - stored.savedAt > maxAge) stored = {};
      var merged = Object.assign({}, stored, current, { savedAt: Date.now() });
      if (!merged.referrer && document.referrer && !document.referrer.includes(window.location.host)) {
        merged.referrer = document.referrer.slice(0, 1000);
      }
      window.localStorage.setItem(storageKey, JSON.stringify(merged));

      var journey = readJson(journeyKey, []);
      if (!Array.isArray(journey)) journey = [];
      var touchpoint = Object.assign({}, current, {
        path: window.location.pathname + window.location.search,
        at: new Date().toISOString()
      });
      var fingerprint = JSON.stringify(touchpoint).replace(/"at":"[^"]+",?/, "");
      var previous = journey.length ? JSON.stringify(journey[journey.length - 1]).replace(/"at":"[^"]+",?/, "") : "";
      if (fingerprint !== previous) journey.push(touchpoint);
      window.localStorage.setItem(journeyKey, JSON.stringify(journey.slice(-25)));
    } catch (_) {
      // Заявка должна работать даже при запрете localStorage.
    }
  }

  function ensureHidden(form, name, value) {
    if (!value) return;
    var input = form.querySelector('input[name="' + name + '"]');
    if (!input) {
      input = document.createElement("input");
      input.type = "hidden";
      input.name = name;
      form.appendChild(input);
    }
    input.value = typeof value === "string" ? value : JSON.stringify(value);
  }

  function hydrateLeadForms() {
    var attribution = readJson(storageKey, {});
    var journey = readJson(journeyKey, []);
    document.querySelectorAll('form[action$="/forms/lead"]').forEach(function (form) {
      attributionKeys.concat(["referrer"]).forEach(function (key) {
        ensureHidden(form, key, attribution[key]);
      });
      ensureHidden(form, "utm_journey", journey);
      form.addEventListener("submit", function () {
        var button = form.querySelector('button[type="submit"]');
        if (!button) return;
        button.disabled = true;
        button.setAttribute("aria-busy", "true");
        button.dataset.label = button.textContent || "";
        button.textContent = "Отправляем…";
      });
    });
  }

  function loadAnalytics() {
    if (!isProductionHost) return;
    if (metrikaId) {
      window.ym = window.ym || function () { (window.ym.a = window.ym.a || []).push(arguments); };
      window.ym.l = Date.now();
      var ymScript = document.createElement("script");
      ymScript.async = true;
      ymScript.src = "https://mc.yandex.ru/metrika/tag.js?id=" + encodeURIComponent(metrikaId);
      document.head.appendChild(ymScript);
      window.ym(Number(metrikaId), "init", {
        ssr: true, webvisor: true, clickmap: true, accurateTrackBounce: true, trackLinks: true
      });
      window.ym(Number(metrikaId), "getClientID", function (clientId) {
        document.querySelectorAll('form[action$="/forms/lead"]').forEach(function (form) {
          ensureHidden(form, "ym_client_id", clientId);
        });
      });
    }
    if (mailId) {
      window._tmr = window._tmr || [];
      window._tmr.push({ id: mailId, type: "pageView", start: Date.now() });
      var mailScript = document.createElement("script");
      mailScript.async = true;
      mailScript.src = "https://top-fwz1.mail.ru/js/code.js";
      document.head.appendChild(mailScript);
    }
  }

  function trackSuccessfulLead() {
    var params = new URLSearchParams(window.location.search);
    if (params.get("lead") !== "ok") return;
    if (metrikaId && typeof window.ym === "function") window.ym(Number(metrikaId), "reachGoal", "send_form");
    if (mailId && window._tmr && window._tmr.push) {
      window._tmr.push({ type: "reachGoal", id: Number(mailId), goal: "send" });
    }
    params.delete("lead");
    var query = params.toString();
    window.history.replaceState({}, "", window.location.pathname + (query ? "?" + query : "") + window.location.hash);
  }

  saveAttribution();
  document.addEventListener("DOMContentLoaded", function () {
    hydrateLeadForms();
    loadAnalytics();
    trackSuccessfulLead();
  });
})();
