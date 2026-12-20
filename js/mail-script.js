// Sends the contact and newsletter forms through FormSubmit (https://formsubmit.co)
// without leaving the page. Works on static hosting such as GitHub Pages.
$(document).ready(function () {
    $('form.js-ajax-form').on('submit', function (e) {
        e.preventDefault();
        var form = $(this);
        var button = form.find('button').first();
        var alertBox = form.find('.alert-msg');
        var buttonHtml = button.html();
        var endpoint = form.attr('action').replace('formsubmit.co/', 'formsubmit.co/ajax/');

        button.prop('disabled', true);
        if (form.attr('id') === 'myForm') button.text('Sending...');
        alertBox.hide();

        $.ajax({
            url: endpoint,
            method: 'POST',
            dataType: 'json',
            data: form.serialize()
        }).done(function () {
            alertBox.css('color', '#2e7d32').text('Thank you! Your message has been sent.').fadeIn();
            form.trigger('reset');
        }).fail(function () {
            alertBox.css('color', '#c62828').text('Sorry, something went wrong. Please try again later.').fadeIn();
        }).always(function () {
            button.prop('disabled', false).html(buttonHtml);
        });
    });
});
