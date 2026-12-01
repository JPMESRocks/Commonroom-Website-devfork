(function () {
  const root = document.getElementById("quick-feedback");
  if (!root) return;

  const toggle = root.querySelector(".quick-feedback-toggle");
  const tab = root.querySelector(".quick-feedback-tab");
  const panel = root.querySelector(".quick-feedback-panel");
  const close = root.querySelector(".quick-feedback-close");
  const form = panel.querySelector("form");
  const status = root.querySelector(".quick-feedback-status");
  const storageKey = "commonroomQuickFeedbackCollapsed";

  function setPanelOpen(open) {
    panel.hidden = !open;
    tab.setAttribute("aria-expanded", String(open));
    if (open) root.querySelector("#quick-feedback-message").focus();
  }

  function setCollapsed(collapsed) {
    root.classList.toggle("is-collapsed", collapsed);
    toggle.setAttribute("aria-expanded", String(!collapsed));
    toggle.setAttribute("aria-label", collapsed ? "Expand feedback tab" : "Collapse feedback tab");
    if (collapsed) setPanelOpen(false);
    try { localStorage.setItem(storageKey, collapsed ? "1" : "0"); } catch (error) {}
  }

  try {
    if (localStorage.getItem(storageKey) === "1") setCollapsed(true);
  } catch (error) {}

  toggle.addEventListener("click", function () {
    setCollapsed(!root.classList.contains("is-collapsed"));
  });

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
