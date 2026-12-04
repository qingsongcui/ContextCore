/* Website analytics only. No Google request before explicit analytics consent. */
(() => {
  'use strict';
  const id = document.querySelector('meta[name="ga4-measurement-id"]')?.content || '';
  if (!/^G-[A-Z0-9]+$/.test(id) || location.hostname !== 'senrelay.com') return;
  const key = 'senrelay-analytics-consent-v1';
  const lifetime = 180 * 86400000;
  const protectedSignal = navigator.globalPrivacyControl === true || navigator.doNotTrack === '1';
  let active = false;
  let panel;
  function savedChoice() {
    try {
      const value = JSON.parse(localStorage.getItem(key) || 'null');
      return value && Date.now() - value.at < lifetime ? value.choice : null;
    } catch { return null; }
  }
  function safeReferrer() {
    try { return document.referrer ? new URL(document.referrer).origin + '/' : ''; } catch { return ''; }
  }
  function pageFields() {
    return {page_location: location.origin + location.pathname, page_referrer: safeReferrer(), page_title: document.title};
  }
  function start() {
    if (active || protectedSignal) return;
    active = true;
    window['ga-disable-' + id] = false;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function(){ window.dataLayer.push(arguments); };
    window.gtag('consent', 'default', {analytics_storage:'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
    window.gtag('consent', 'update', {analytics_storage:'granted',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
    // Google tag UI can initialize before a destination config. Guard globally first.
    window.gtag('set', {send_page_view:false,allow_google_signals:false,allow_ad_personalization_signals:false,cookie_expires:5184000,...pageFields()});
    window.gtag('js', new Date());
    window.gtag('config', id, {send_page_view:false,allow_google_signals:false,allow_ad_personalization_signals:false,cookie_expires:5184000,...pageFields()});
    window.gtag('event', 'page_view', {...pageFields(),send_to:id});
    const script = document.createElement('script');
    script.async = true;
    script.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(id);
    document.head.appendChild(script);
    window.dispatchEvent(new Event('senrelay:analytics-ready'));
  }
  function removeCookies() {
    for (const piece of document.cookie.split(';')) {
      const name = piece.trim().split('=')[0];
      if (!/^_ga(?:_|$)/.test(name)) continue;
      for (const domain of ['', '; Domain=' + location.hostname, '; Domain=.' + location.hostname]) {
        document.cookie = name + '=; Max-Age=0; Path=/; SameSite=Lax' + domain;
      }
    }
  }
  function choose(choice) {
    try { localStorage.setItem(key, JSON.stringify({choice,at:Date.now()})); } catch { /* This page still respects the choice. */ }
    panel.hidden = true;
    if (choice === 'granted') start();
    else {
      window['ga-disable-' + id] = true;
      removeCookies();
      if (active) { active = false; location.reload(); }
    }
  }
  const allowed = new Set(['download_click','install_guide_view']);
  window.SenrelayAnalytics = Object.freeze({
    track(event) {
      if (!active || !allowed.has(event)) return;
      const clean = {lang: document.documentElement.lang.toLowerCase().startsWith('zh') ? 'zh' : 'en'};
      if (event === 'download_click') clean.destination = 'github_release';
      window.gtag('event', event, {...clean,...pageFields(),send_to:id});
    }
  });
  const zh = document.documentElement.lang.toLowerCase().startsWith('zh');
  panel = document.createElement('section');
  panel.className = 'analytics-consent';
  panel.setAttribute('aria-label', zh ? '可选 Google Analytics' : 'Optional Google Analytics');
  const copy = document.createElement('p');
  copy.textContent = zh ? '是否允许可选的 Google Analytics，帮助了解官网访问与下载入口点击？拒绝不影响下载或本机应用。本选择仅控制 Google Analytics，不控制 Microsoft Clarity 或 GitHub 服务。' : 'Allow optional Google Analytics for website visits and download-link clicks? Rejecting does not affect downloads or the local app. This choice controls Google Analytics, not Microsoft Clarity or GitHub services.';
  const actions = document.createElement('div');
  const reject = document.createElement('button');reject.type='button';reject.textContent=zh ? '拒绝分析' : 'Reject analytics';reject.addEventListener('click',()=>choose('denied'));
  const accept = document.createElement('button');accept.type='button';accept.textContent=zh ? '允许分析' : 'Allow analytics';accept.disabled=protectedSignal;accept.addEventListener('click',()=>choose('granted'));
  const policy = document.createElement('a');policy.href=zh ? '/zh/privacy.html' : '/privacy.html';policy.textContent=zh ? '隐私说明' : 'Privacy policy';
  actions.append(reject,accept,policy);panel.append(copy,actions);document.body.appendChild(panel);
  const preferences = document.createElement('button');preferences.type='button';preferences.className='analytics-preferences';preferences.textContent=zh ? '分析设置' : 'Analytics settings';
  preferences.addEventListener('click',()=>{panel.hidden=false;reject.focus();});document.body.appendChild(preferences);
  const choice = savedChoice();
  panel.hidden = choice !== null || protectedSignal;
  if (choice === 'granted') start();
})();
