const config = window.resumeInput.getConfig();
const title = document.getElementById("title");
const input = document.getElementById("sid");
const cancel = document.getElementById("cancel");
const confirm = document.getElementById("confirm");

title.textContent = String(config.title || "Resume Session");
input.placeholder = String(config.hint || "Enter Session ID");
cancel.textContent = String(config.cancelLabel || "Cancel");
confirm.textContent = String(config.confirmLabel || "OK");
document.body.style.zoom = String(Number(config.scale) || 1);

const submit = (value) => window.resumeInput.submit(value);
cancel.addEventListener("click", () => submit(null));
confirm.addEventListener("click", () => submit(input.value));
input.addEventListener("keydown", (event) => {
  if (event.key === "Enter") submit(input.value);
  if (event.key === "Escape") submit(null);
});
