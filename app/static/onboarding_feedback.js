(function () {
  const card = document.querySelector('[data-onboarding-feedback]');
  if (!card) return;

  const choiceForm = card.querySelector('[data-onboarding-feedback-choice]');
  const detailSection = card.querySelector('[data-onboarding-feedback-detail]');
  const detailForm = card.querySelector('[data-onboarding-feedback-detail-form]');
  const thanks = card.querySelector('.onboarding-feedback-thanks');
  const error = card.querySelector('.onboarding-feedback-error');

  function submit(form, onSuccess) {
    form.addEventListener('submit', function (event) {
      event.preventDefault();
      const button = event.submitter || form.querySelector('button[type="submit"]');
      const data = new FormData(form);
      if (button && button.name) data.set(button.name, button.value);
      if (button) button.disabled = true;
      error.hidden = true;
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
        .catch(function () { error.hidden = false; })
        .finally(function () { if (button) button.disabled = false; });
    });
  }

  submit(choiceForm, function (result) {
    choiceForm.hidden = true;
    thanks.hidden = false;
    detailSection.hidden = result.choice === 'clear' || result.has_detail;
  });

  submit(detailForm, function () {
    detailSection.hidden = true;
    thanks.textContent = 'Thank you. Your detail was saved.';
  });
})();
