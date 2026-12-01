(function () {
  const question = document.querySelector('[data-post-feedback-question]');
  const missing = document.querySelector('[data-post-feedback-missing]');
  const twoWeeks = 14 * 24 * 60 * 60 * 1000;

  function recentlyAnswered(key) {
    try { return Number(localStorage.getItem(key)) > Date.now(); }
    catch (error) { return false; }
  }

  function remember(key) {
    try { localStorage.setItem(key, String(Date.now() + twoWeeks)); }
    catch (error) { /* The answer is still saved on the server. */ }
  }

  function submit(form, onSuccess) {
    form.addEventListener('submit', function (event) {
      event.preventDefault();
      const button = event.submitter || form.querySelector('button[type="submit"]');
      const data = new FormData(form);
      if (button && button.name) data.set(button.name, button.value);
      if (button) button.disabled = true;
      const card = form.closest('.post-feedback-card');
      const errorMessage = card.querySelector('.post-feedback-error');
      errorMessage.hidden = true;
      fetch(form.action, {
        method: 'POST',
        body: data,
        credentials: 'same-origin',
        headers: { 'X-Requested-With': 'XMLHttpRequest' }
      })
        .then(function (response) {
          if (!response.ok) throw new Error('Feedback could not be saved');
          return response.json();
        })
        .then(onSuccess)
        .catch(function () { errorMessage.hidden = false; })
        .finally(function () { if (button) button.disabled = false; });
    });
  }

  if (missing) {
    const storageKey = 'commonroom:post-feedback:missing:until';
    if (recentlyAnswered(storageKey)) {
      missing.hidden = true;
    } else {
      const form = missing.querySelector('[data-post-feedback-form="missing"]');
      if (form) submit(form, function () {
        remember(storageKey);
        missing.querySelector('details').hidden = true;
        missing.querySelector('.post-feedback-thanks').hidden = false;
      });
    }
  }

  if (question) {
    const storageKey = 'commonroom:post-feedback:question:until';
    if (recentlyAnswered(storageKey)) {
      question.hidden = true;
      return;
    }
    const start = question.querySelector('[data-post-feedback-form="start"]');
    const followups = question.querySelectorAll('[data-post-feedback-choice]');
    if (start) submit(start, function (result) {
      remember(storageKey);
      start.hidden = true;
      followups.forEach(function (form) {
        form.hidden = form.dataset.postFeedbackChoice !== result.choice;
      });
    });
    followups.forEach(function (form) {
      submit(form, function () {
        remember(storageKey);
        form.hidden = true;
        question.querySelector('.post-feedback-thanks').hidden = false;
      });
    });
  }
})();
