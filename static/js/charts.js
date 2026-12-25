// Draw the dashboard charts from data that Flask read from the database
var data = JSON.parse(document.getElementById("chart-data").textContent);

function draw(id, type, info, colors) {
  new Chart(document.getElementById(id), {
    type: type,
    data: {
      labels: info.labels,
      datasets: [{ label: "Appointments", data: info.values, backgroundColor: colors }]
    },
    options: type === "doughnut" ? {} : {
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, ticks: { precision: 0 } } }
    }
  });
}

var statusColors = { "Confirmed": "#0d6efd", "Completed": "#198754",
                     "Cancelled": "#dc3545", "No-Show": "#ffc107" };
draw("daily", "bar", data.daily, "#0d6efd");
draw("monthly", "bar", data.monthly, "#198754");
draw("status", "doughnut", data.status,
     data.status.labels.map(function (name) { return statusColors[name]; }));
