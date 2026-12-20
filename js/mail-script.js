// Sends the contact and newsletter forms through FormSubmit (https://formsubmit.co)
// without leaving the page. Works on static hosting such as GitHub Pages.
//
// Security notes:
// - Every message shown to the visitor is set with .text(), never .html(),
//   so nothing a visitor or the server sends back can run as code.
// - Input is trimmed, length-limited and checked before it is sent.
// - A hidden "_honey" field catches bots; filled-in submissions are dropped.
// - A short cooldown stops the same browser from flooding the inbox.
$(document).ready(function () {
    var COOLDOWN_MS = 30 * 1000;
    var EMAIL_RE = /^[^\s@<>()[\]\\,;:"]+@[^\s@<>()[\]\\,;:"]+\.[A-Za-z]{2,63}$/;

    // One cooldown per kind of form, so subscribing to the newsletter
    // doesn't block sending a contact message straight after.
    function key(form) { return 'tv_last_submit_' + (form.attr('id') || 'newsletter'); }
    function lastSent(form) {
        try { return parseInt(sessionStorage.getItem(key(form)) || '0', 10); } catch (e) { return 0; }
    }
    function markSent(form) {
        try { sessionStorage.setItem(key(form), String(Date.now())); } catch (e) { /* storage blocked */ }
    }

    $('form.js-ajax-form').on('submit', function (e) {
        e.preventDefault();
        var form = $(this);
        var button = form.find('button').first();
        var alertBox = form.find('.alert-msg');
        var buttonHtml = button.html();

        function show(msg, ok) {
            alertBox.css('color', ok ? '#2e7d32' : '#c62828').text(msg).fadeIn();
        }

        // Bot trap: humans never see or fill this field.
        if ($.trim(form.find('input[name="_honey"]').val() || '') !== '') {
            form.trigger('reset');
            return;
        }

        // Trim every field and enforce its maxlength before sending.
        var valid = true;
        form.find('input[type="text"], input[type="email"], textarea').not('[name="_honey"]').each(function () {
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

        // Only ever post to FormSubmit's AJAX endpoint.
        var action = form.attr('action') || '';
        if (action.indexOf('https://formsubmit.co/') !== 0) { show('This form is not configured correctly.', false); return; }
        var endpoint = action.replace('https://formsubmit.co/', 'https://formsubmit.co/ajax/');

        button.prop('disabled', true);
        if (form.attr('id') === 'myForm') button.text('Sending...');
        alertBox.hide();

        $.ajax({
            url: endpoint,
            method: 'POST',
            dataType: 'json',
            data: form.serialize(),
            timeout: 15000
        }).done(function () {
            markSent(form);
            show('Thank you! Your message has been sent.', true);
            form.trigger('reset');
        }).fail(function () {
            show('Sorry, something went wrong. Please try again later.', false);
        }).always(function () {
            button.prop('disabled', false).html(buttonHtml);
        });
    });
});
