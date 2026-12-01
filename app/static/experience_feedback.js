(function () {
  document.querySelectorAll('[data-experience-feedback]').forEach(function (card) {
    var context = card.dataset.experienceFeedback;
    var start = card.querySelector('[data-experience-feedback-start]');
    var followups = card.querySelector('[data-experience-feedback-followups]');
    var thanks = card.querySelector('[data-experience-feedback-thanks]');
    var error = card.querySelector('[data-experience-feedback-error]');
    var results = document.getElementById('tag-search-results');
    var searchInput = document.getElementById('tag-search-input');
    var choice = null;
    var answeredKey = 'commonroom:experience-feedback:' + context + ':answered';

    try {
      if (localStorage.getItem(answeredKey) === '1') {
        card.hidden = true;
        return;
      }
    } catch (ignored) {}
    function showWhenTagSearchHasRun() {
      if (context !== 'tag_search') {
        card.hidden = false;
        return;
      }
      card.hidden = !(searchInput && searchInput.value.trim() && results && results.children.length);
    }
    showWhenTagSearchHasRun();
    if (context === 'tag_search' && results) {
      new MutationObserver(showWhenTagSearchHasRun).observe(results, { childList: true });
      if (searchInput) searchInput.addEventListener('input', showWhenTagSearchHasRun);
    }

    function save(followUp) {
      var body = new FormData();
      body.append('context', context);
      body.append('choice', choice || 'message');
      body.append('follow_up', followUp);
      var csrfToken = document.querySelector('meta[name="csrf-token"]');
      if (csrfToken) body.append('csrf_token', csrfToken.getAttribute('content'));
      fetch('/experience-feedback', {
        method: 'POST',
        body: body,
        credentials: 'same-origin',
        headers: { 'X-Requested-With': 'XMLHttpRequest' }
      }).then(function (response) {
        if (!response.ok) throw new Error('Feedback could not be saved');
        try { localStorage.setItem(answeredKey, '1'); } catch (ignored) {}
        if (start) start.hidden = true;
        if (followups) followups.hidden = true;
        thanks.hidden = false;
      }).catch(function () { error.hidden = false; });
    }

    card.querySelectorAll('[data-experience-feedback-choice]').forEach(function (button) {
      button.addEventListener('click', function () {
        choice = button.dataset.experienceFeedbackChoice;
        if (choice === 'yes' && context !== 'privacy') save('yes');
        else if (choice === 'no' && context === 'privacy') save('none');
        else {
          if (start) start.hidden = true;
          if (followups) followups.hidden = false;
        }
      });
    });
    card.querySelectorAll('[data-experience-feedback-follow-up]').forEach(function (button) {
      button.addEventListener('click', function () { save(button.dataset.experienceFeedbackFollowUp); });
    });
  });
})();
