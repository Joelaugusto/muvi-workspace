const toast = document.getElementById("muvi-recovery-toast");
const dismiss = toast?.querySelector("button");

if (dismiss) {
  dismiss.hidden = false;
  dismiss.addEventListener("click", () => {
    toast.remove();
    document.getElementById("muvi-recovery-login")?.focus();
  });
}
