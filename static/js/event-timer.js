(function() {
    function formatRemaining(ms) {
        if (ms <= 0) return '0 мин';
        var d = Math.floor(ms / 86400000);
        var h = Math.floor((ms % 86400000) / 3600000);
        var m = Math.floor((ms % 3600000) / 60000);
        var s = Math.floor((ms % 60000) / 1000);
        var parts = [];
        if (d > 0) parts.push(d + ' дн.');
        if (h > 0) parts.push(h + ' ч.');
        if (m > 0 || parts.length) parts.push(m + ' мин.');
        if (d === 0 && h === 0) parts.push(s + ' сек.');
        return parts.join(' ');
    }

    function updateTimer(block) {
        var startStr = block.getAttribute('data-start');
        var endStr = block.getAttribute('data-end');
        var isLimited = block.getAttribute('data-time-limited') === '1';
        if (!startStr || !endStr) return;
        var start = new Date(startStr);
        var end = new Date(endStr);
        var now = new Date();
        var before = block.querySelector('.timer-before');
        var during = block.querySelector('.timer-during');
        var after = block.querySelector('.timer-after');
        if (!before || !during || !after) return;

        before.style.display = 'none';
        during.style.display = 'none';
        after.style.display = 'none';

        var valBefore = before.querySelector('.timer-value');
        var valDuring = during.querySelector('.timer-value');
        if (now < start && isLimited && valBefore) {
            before.style.display = '';
            valBefore.textContent = formatRemaining(start - now);
        } else if (now >= start && now <= end && isLimited && valDuring) {
            during.style.display = '';
            valDuring.textContent = formatRemaining(end - now);
        } else if (now > end && isLimited) {
            after.style.display = '';
        }
    }

    function tick() {
        document.querySelectorAll('.event-timer').forEach(updateTimer);
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', function() {
            tick();
            setInterval(tick, 1000);
        });
    } else {
        tick();
        setInterval(tick, 1000);
    }
})();
