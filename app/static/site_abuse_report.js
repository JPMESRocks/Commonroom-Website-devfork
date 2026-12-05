(() => {
  const form = document.querySelector('[data-site-abuse-form]');
  if (!form) return;
  const submit = form.querySelector('button[type="submit"]');
  const submitLabel = submit.textContent;
  const status = form.querySelector('.floating-abuse-status');

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (!form.reportValidity()) return;
    submit.disabled = true;
    submit.textContent = 'Sending…';
    status.hidden = true;
    status.classList.remove('is-error');
    try {
      const response = await fetch(form.action, {
        method: 'POST',
        headers: { 'X-Requested-With': 'XMLHttpRequest' },
        body: new FormData(form),
        credentials: 'same-origin',
      });
      const result = await response.json().catch(() => ({}));
      if (!response.ok || !result.message) {
        throw new Error(result.message || 'The report could not be submitted. Please reload and try again.');
      }
      form.reset();
      status.textContent = result.message;
    } catch (error) {
      status.textContent = error.message || 'The report could not be submitted. Please try again.';
      status.classList.add('is-error');
    } finally {
      status.hidden = false;
      submit.disabled = false;
      submit.textContent = submitLabel;
    }
  });
})();
