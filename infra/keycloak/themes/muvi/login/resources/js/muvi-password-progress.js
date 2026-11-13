const form = document.getElementById("kc-passwd-update-form");
const status = document.getElementById("muvi-password-progress");
const submit = form?.querySelector('input[name="login"]');

if (form && status && submit) {
  form.addEventListener("submit", (event) => {
    if (!event.defaultPrevented && event.submitter?.name !== "cancel-aia") {
      status.textContent = status.dataset.saving;
    }
  });

  window.addEventListener("pageshow", (event) => {
    if (event.persisted) {
      status.textContent = "";
      submit.disabled = false;
    }
  });
}
