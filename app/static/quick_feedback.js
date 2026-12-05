(function () {
  const root = document.getElementById("quick-feedback");
  if (!root) return;

  const tab = root.querySelector(".quick-feedback-tab");
  const panel = root.querySelector(".quick-feedback-panel");
  const close = root.querySelector(".quick-feedback-close");
  const form = panel.querySelector("form");
  const status = root.querySelector(".quick-feedback-status");
  function setPanelOpen(open) {
    panel.hidden = !open;
    tab.setAttribute("aria-expanded", String(open));
    if (open) root.querySelector("#quick-feedback-message").focus();
  }

  tab.addEventListener("click", function (event) {
    event.preventDefault();
    setPanelOpen(panel.hidden);
  });

  tab.addEventListener("keydown", function (event) {
    if (event.key === " ") {
      event.preventDefault();
      tab.click();
    }
  });

  close.addEventListener("click", function () {
    setPanelOpen(false);
    tab.focus();
  });

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && !panel.hidden) {
      setPanelOpen(false);
      tab.focus();
    }
  });

  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    if (!form.reportValidity()) return;
    const submit = form.querySelector('button[type="submit"]');
    submit.disabled = true;
    status.hidden = true;
    try {
      const response = await fetch(form.action, {
        method: "POST",
        body: new FormData(form),
        credentials: "same-origin"
      });
      if (!response.ok || !response.redirected) throw new Error("Feedback was not accepted");
      form.reset();
      status.textContent = "Thank you. Your feedback has been sent.";
      status.hidden = false;
    } catch (error) {
      status.textContent = "Your message could not be sent. Please try again or use the detailed feedback page.";
      status.hidden = false;
    } finally {
      submit.disabled = false;
    }
  });
})();
