(() => {
  const get = id => document.getElementById(id);
  const amount = get("amount");
  const rate = get("rate");
  const tenure = get("tenure");
  const unit = get("unit");
  const repayment = get("repayment");
  const form = get("emi-form");
  const currency = new Intl.NumberFormat("en-IN", {style: "currency", currency: "INR"});
  const money = cents => currency.format(cents / 100);
  const formats = [value => value, money, money, money, money];
  let rows = [];
  let redraw = [];

  function update() {
    tenure.max = unit.value === "years" ? 50 : 600;
    get("tenure-slider").max = tenure.max;
    for (const input of [amount, rate, tenure]) {
      get(input.id + "-slider").value = input.value || 0;
    }
    if (!form.checkValidity()) {
      rows = [];
      redraw = [];
      repayment.hidden = true;
      for (const id of ["payment", "principal", "interest", "total"]) get(id).textContent = "—";
      get("emi-feedback").textContent = "Enter an amount from ₹0.01 to ₹9,99,99,99,999.99, a rate from 0 to 100%, and a whole tenure of up to 50 years or 600 months.";
      return;
    }
    const months = tenure.valueAsNumber * (unit.value === "years" ? 12 : 1);
    const result = calculateEMI(amount.valueAsNumber, rate.valueAsNumber, months);
    for (const id of ["payment", "principal", "interest", "total"]) get(id).textContent = money(result[id]);
    get("emi-feedback").textContent = months + " monthly instalments.";
    rows = result.rows;
    const fragment = document.createDocumentFragment();
    for (const row of rows) {
      const record = document.createElement("tr");
      row.forEach((value, index) => record.insertCell().textContent = formats[index](value));
      fragment.append(record);
    }
    get("schedule").replaceChildren(fragment);
    repayment.hidden = false;
    const breakdown = get("emi-doughnut");
    const balance = get("emi-balance");
    redraw = [
      LoanSenseChart(breakdown, {kind: "doughnut", labels: ["Principal (INR)", "Interest (INR)"],
        values: [result.principal / 100, result.interest / 100]}, breakdown.nextElementSibling),
      LoanSenseChart(balance, {kind: "line", series: [{label: "Month / outstanding balance (INR)",
        points: [[0, result.principal / 100], ...rows.map(row => [row[0], row[4] / 100])]}]}, balance.nextElementSibling)
    ];
  }
  const preset = new URLSearchParams(location.hash.slice(1) || location.search);
  if (preset.get("unit") === "months") unit.value = "months";
  for (const input of [amount, tenure]) {
    const candidate = preset.get(input.id);
    if (candidate && Number.isFinite(Number(candidate))) input.value = candidate;
  }
  form.addEventListener("submit", event => { event.preventDefault(); update(); });
  form.addEventListener("input", event => {
    if (event.target.id.endsWith("-slider")) get(event.target.id.replace("-slider", "")).value = event.target.value;
    update();
  });
  form.addEventListener("reset", () => {
    if (location.hash || location.search) history.replaceState(null, "", location.pathname);
    requestAnimationFrame(update);
  });
  window.addEventListener("resize", () => redraw.forEach(draw => draw()));
  get("csv").addEventListener("click", () => {
    if (!rows.length) return;
    const csv = ["Month,Instalment (INR),Principal (INR),Interest (INR),Outstanding balance (INR)",
      ...rows.map(([month, ...amounts]) => [month, ...amounts.map(value => (value / 100).toFixed(2))].join(","))].join("\r\n");
    const href = URL.createObjectURL(new Blob([csv], {type: "text/csv;charset=utf-8"}));
    const link = document.createElement("a");
    link.href = href;
    link.download = "loansense-amortization.csv";
    link.click();
    setTimeout(() => URL.revokeObjectURL(href), 1000);
  });
  update();
})();
