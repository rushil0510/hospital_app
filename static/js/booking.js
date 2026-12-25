// Load free slots from the server whenever the date changes
var dateInput = document.getElementById("date");
var box = document.getElementById("slots");

function message(text) {
  box.innerHTML = '<span class="text-muted">' + text + "</span>";
}

dateInput.addEventListener("change", function () {
  var chosen = dateInput.value;
  message("Loading...");
  fetch(box.dataset.url + "?date=" + encodeURIComponent(chosen))
    .then(function (response) { return response.json(); })
    .then(function (data) {
      if (chosen !== dateInput.value) { return; }   // an older reply
      if (!data.slots.length) { message("No free slots on this date."); return; }
      box.innerHTML = "";
      data.slots.forEach(function (slot, i) {
        box.insertAdjacentHTML("beforeend",
          '<input type="radio" class="btn-check" name="slot" id="s' + i + '" value="' + slot + '" required>' +
          '<label class="btn btn-outline-primary" for="s' + i + '">' + slot + "</label>");
      });
    })
    .catch(function () { message("Could not load slots. Refresh and try again."); });
});
