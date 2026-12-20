// Sends the contact, booking and newsletter forms without leaving the page.
//
// Two delivery modes, chosen in js/config.js:
//   1. apiBaseUrl set  -> our own backend API (backend/), which saves each
//                         submission in the database.
//   2. apiBaseUrl empty -> FormSubmit (https://formsubmit.co), which emails it.
//
// Security notes:
// - Every message shown to the visitor is set with .text(), never .html(),
//   so nothing a visitor or a server sends back can run as code.
// - Input is trimmed, length-limited and checked before it is sent; the
//   backend validates everything again (never trust the browser alone).
// - A hidden "_honey" field catches bots; filled-in submissions are dropped.
// - Each form has a short cooldown so one browser can't flood the inbox.
$(document).ready(function () {
    var CONFIG = window.TRAVELISTA_CONFIG || {};
    var API = (CONFIG.apiBaseUrl || '').replace(/\/+$/, '');
    var COOLDOWN_MS = 30 * 1000;
    var EMAIL_RE = /^[^\s@<>()[\]\\,;:"]+@[^\s@<>()[\]\\,;:"]+\.[A-Za-z]{2,63}$/;

    // form kind -> API endpoint and how its fields map to the API's JSON
    var API_ROUTES = {
        contact: {
            path: '/api/contact',
            fields: { name: 'name', email: 'email', subject: 'subject', message: 'message' }
        },
        booking: {
            path: '/api/bookings',
            fields: {
                visitor_name: 'name', visitor_email: 'email', visitor_phone: 'phone',
                Tour_Date: 'start_date', Tour_finish_date: 'end_date', Tour_package: 'package',
                Number_of_People: 'people', Comments: 'comments'
            }
        },
        newsletter: { path: '/api/newsletter', fields: { email: 'email' } }
    };

    function kindOf(form) {
        return form.data('form') || (form.attr('id') === 'myForm' ? 'contact' : 'newsletter');
    }

    // One cooldown per kind of form, so subscribing to the newsletter
    // doesn't block sending a contact message straight after.
    function key(form) { return 'tv_last_submit_' + kindOf(form); }
    function lastSent(form) {
        try { return parseInt(sessionStorage.getItem(key(form)) || '0', 10); } catch (e) { return 0; }
    }
    function markSent(form) {
        try { sessionStorage.setItem(key(form), String(Date.now())); } catch (e) { /* storage blocked */ }
    }

    function apiPayload(form, kind) {
        var map = API_ROUTES[kind].fields, out = { _honey: form.find('[name="_honey"]').val() || '' };
        $.each(map, function (from, to) {
            var v = $.trim(form.find('[name="' + from + '"]').val() || '');
            out[to] = (to === 'people') ? parseInt(v, 10) : v;
        });
        return JSON.stringify(out);
    }

    function apiError(xhr) {
        var r = xhr && xhr.responseJSON;
        if (xhr && xhr.status === 429) return 'Too many requests. Please wait a minute and try again.';
        if (r && r.errors && r.errors.length) {
            return r.errors.map(function (e) { return e.field.replace(/_/g, ' ') + ': ' + e.message; }).join(' · ');
        }
        return (r && typeof r.detail === 'string') ? r.detail : 'Sorry, something went wrong. Please try again later.';
    }

    $('form.js-ajax-form').on('submit', function (e) {
        e.preventDefault();
        var form = $(this);
        var kind = kindOf(form);
        var button = form.find('button, input[type="submit"]').first();
        var isInput = button.is('input');
        var original = isInput ? button.val() : button.html();
        var alertBox = form.find('.alert-msg');

        function show(msg, ok) {
            alertBox.css('color', ok ? '#2e7d32' : '#c62828').text(msg).fadeIn();
        }

        // Bot trap: humans never see or fill this field.
        if ($.trim(form.find('input[name="_honey"]').val() || '') !== '') {
            form.trigger('reset');
            return;
        }

        // Browser's own checks (required, pattern, min/max, dates)
        if (this.checkValidity && !this.checkValidity()) {
            if (this.reportValidity) this.reportValidity();
            return;
        }

        // Trim every text field and enforce its maxlength before sending.
        var valid = true;
        form.find('input[type="text"], input[type="email"], input[type="tel"], textarea').not('[name="_honey"]').each(function () {
            var field = $(this);
            var value = $.trim(field.val());
            var max = parseInt(field.attr('maxlength'), 10);
            if (max && value.length > max) value = value.slice(0, max);
            field.val(value);
            if (field.prop('required') && !value) valid = false;
        });
        var email = form.find('input[type="email"]').val();
        if (!valid) { show('Please fill in all required fields.', false); return; }
        if (email && !EMAIL_RE.test(email)) { show('Please enter a valid email address.', false); return; }

        var wait = COOLDOWN_MS - (Date.now() - lastSent(form));
        if (wait > 0) {
            show('Please wait ' + Math.ceil(wait / 1000) + ' seconds before sending again.', false);
            return;
        }

        var request;
        if (API && API_ROUTES[kind]) {
            request = {
                url: API + API_ROUTES[kind].path,
                method: 'POST',
                contentType: 'application/json',
                dataType: 'json',
                data: apiPayload(form, kind),
                timeout: 15000
            };
        } else {
            // Only ever post to FormSubmit's AJAX endpoint.
            var action = form.attr('action') || '';
            if (action.indexOf('https://formsubmit.co/') !== 0) { show('This form is not configured correctly.', false); return; }
            request = {
                url: action.replace('https://formsubmit.co/', 'https://formsubmit.co/ajax/'),
                method: 'POST',
                dataType: 'json',
                data: form.serialize(),
                timeout: 15000
            };
        }

        button.prop('disabled', true);
        if (isInput) button.val('Sending...'); else if (kind !== 'newsletter') button.text('Sending...');
        alertBox.hide();

        $.ajax(request).done(function (res) {
            markSent(form);
            var next = form.data('success-redirect');
            if (next) {
                window.location.href = next;  // same-site page set in the HTML, never from the response
                return;
            }
            show((res && typeof res.message === 'string') ? res.message : 'Thank you! Your message has been sent.', true);
            form.trigger('reset');
        }).fail(function (xhr) {
            show(apiError(xhr), false);
        }).always(function () {
            button.prop('disabled', false);
            if (isInput) button.val(original); else button.html(original);
        });
    });
});
