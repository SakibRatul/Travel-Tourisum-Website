// Booking form helpers
(function () {
    // Earliest selectable date is tomorrow
    var t = new Date();
    t.setDate(t.getDate() + 1);
    var tomorrow = t.toISOString().slice(0, 10);

    var start = document.querySelector('#checkin-date') || document.querySelector('input[name="Tour_Date"]');
    var end = document.querySelector('#checkout-date') || document.querySelector('input[name="Tour_finish_date"]');
    if (start) {
        start.setAttribute('min', tomorrow);
        start.addEventListener('change', function () {
            if (end) end.setAttribute('min', this.value);
        });
    }
    if (end) end.setAttribute('min', tomorrow);

    // FormSubmit needs a full URL to redirect back to after a booking
    var next = document.querySelector('.js-next');
    if (next) next.value = new URL('congratulation.html', window.location.href).href;
})();
