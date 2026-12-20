(function () {
    'use strict';

    // Return today's calendar date in China Standard Time as YYYY-MM-DD.
    function todayInCst() {
        var parts = new Intl.DateTimeFormat('en-CA', {
            timeZone: 'Asia/Shanghai',
            year: 'numeric',
            month: '2-digit',
            day: '2-digit'
        }).formatToParts(new Date());
        var values = {};
        parts.forEach(function (part) {
            values[part.type] = part.value;
        });
        return values.year + '-' + values.month + '-' + values.day;
    }

    // B5: facility-type filter. All data is already on the page, so changing
    // the select only hides/shows existing cards and does not reload the page.
    var filter = document.getElementById('facility-filter');
    if (filter) {
        var list = document.getElementById(filter.getAttribute('data-filter-target'));
        var cards = list ? Array.prototype.slice.call(list.querySelectorAll('[data-facility-type]')) : [];
        var count = document.getElementById('facility-count');

        var applyFilter = function () {
            var selected = filter.value;
            var visible = 0;
            cards.forEach(function (card) {
                var match = selected === 'all' || card.getAttribute('data-facility-type') === selected;
                card.hidden = !match;
                if (match) {
                    visible += 1;
                }
            });
            if (count) {
                count.textContent = 'Showing ' + visible + ' of ' + cards.length + ' facilities';
            }
        };

        filter.addEventListener('change', applyFilter);
        applyFilter();
    }

    // B5: client-side usability validation. The same checks are repeated in PHP.
    var bookingForm = document.getElementById('booking-form');
    if (bookingForm) {
        var errorBox = document.getElementById('booking-error');

        bookingForm.addEventListener('submit', function (event) {
            var facility = bookingForm.elements.facility_id.value;
            var date = bookingForm.elements.booking_date.value;
            var slot = bookingForm.querySelector('input[name="slot_code"]:checked');
            var message = '';

            if (!facility) {
                message = 'Please choose a facility.';
            } else if (!date) {
                message = 'Please choose a booking date.';
            } else if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) {
                message = 'Please enter a valid booking date.';
            } else if (date <= todayInCst()) {
                message = 'The booking date must be later than today, judged in China Standard Time.';
            } else if (!slot) {
                message = 'Please choose one of the six time slots.';
            }

            if (message !== '') {
                event.preventDefault();
                errorBox.textContent = message;
                errorBox.hidden = false;
                errorBox.focus();
                return;
            }

            errorBox.hidden = true;
            errorBox.textContent = '';
        });
    }

    // B5: ask for confirmation before submitting a cancellation.
    var cancelForms = document.querySelectorAll('form.confirm-cancel');
    Array.prototype.forEach.call(cancelForms, function (form) {
        form.addEventListener('submit', function (event) {
            var message = form.getAttribute('data-message') || 'Are you sure?';
            if (!window.confirm(message)) {
                event.preventDefault();
            }
        });
    });
}());
