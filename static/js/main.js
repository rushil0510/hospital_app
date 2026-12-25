// Stop a form being sent twice by double-clicking
document.querySelectorAll("form").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    if (event.defaultPrevented) { return; }   // user pressed Cancel
    var button = form.querySelector("button");
    if (button) { button.disabled = true; }
  });
});
