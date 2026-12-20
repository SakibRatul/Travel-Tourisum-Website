/*!
 * Travelista – browser-side security helpers
 * Loaded in <head> on every page, before anything else runs.
 *
 * GitHub Pages cannot send custom HTTP security headers, so the pages carry a
 * Content-Security-Policy <meta> tag and this script covers what a meta tag
 * cannot (framing protection) plus a few defensive checks.
 */
(function () {
    'use strict';

    // 1. Clickjacking protection.
    //    "frame-ancestors" is ignored in a <meta> CSP, so refuse to run inside
    //    someone else's frame and break out to the real page instead.
    if (window.top !== window.self) {
        // Hide the page first: browsers often block a framed page from
        // navigating the top window, and a hidden page cannot be used for
        // UI-redressing.
        var hide = document.createElement('style');
        hide.textContent = 'html{display:none!important}';
        (document.head || document.documentElement).appendChild(hide);
        try {
            window.top.location.replace(window.self.location.href);
        } catch (e) { /* navigation blocked – the page stays hidden */ }
    }

    // 2. Harden links once the page is ready.
    document.addEventListener('DOMContentLoaded', function () {
        var here = window.location.hostname;
        var links = document.querySelectorAll('a[href]');
        for (var i = 0; i < links.length; i++) {
            var a = links[i];
            var href = a.getAttribute('href') || '';

            // Never allow script URLs (e.g. javascript:, data:, vbscript:) in links.
            if (/^\s*(javascript|data|vbscript):/i.test(href)) {
                a.removeAttribute('href');
                continue;
            }

            // External links: new tab, no access to window.opener, no referrer leak.
            if (a.hostname && a.hostname !== here && /^https?:$/.test(a.protocol)) {
                a.setAttribute('target', '_blank');
                a.setAttribute('rel', 'noopener noreferrer');
            }
        }
    });
})();
