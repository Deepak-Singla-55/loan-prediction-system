(() => {
  const colors = ["#167c6b", "#c14d62", "#2b6ca8", "#905db0", "#99610e", "#237e94", "#746a33", "#415678"];
  const format = new Intl.NumberFormat("en-IN", {maximumFractionDigits: 2});
  function chart(canvas, data, info, table) {
    const context = canvas.getContext("2d");
    const series = data.series || [];
    const entries = data.values
      ? data.values.map((value, index) => ({label: data.labels[index], value, color: colors[index % colors.length]}))
      : series.flatMap((group, index) => group.points.map(([x, y]) => ({
          label: group.label, x, value: y, color: colors[index % colors.length]
        })));
    let targets = [];
    let selected = -1;
    function describe(entry) {
      return entry.x === undefined ? format.format(entry.value) :
        format.format(entry.x) + " / " + format.format(entry.value);
    }
    function select(index) {
      selected = index;
      const entry = entries[index];
      info.textContent = entry ? entry.label + " · " + describe(entry) :
        (entries.length ? "Hover or use arrow keys to inspect." : "No data for this chart.");
    }
    if (table) {
      const grid = document.createElement("table");
      const header = grid.createTHead().insertRow();
      for (const label of ["Label", data.series ? "X / Y" : "Value"]) {
        const cell = document.createElement("th");
        cell.scope = "col";
        cell.textContent = label;
        header.append(cell);
      }
      const body = grid.createTBody();
      for (const entry of entries) {
        const row = body.insertRow();
        row.insertCell().textContent = entry.label;
        row.insertCell().textContent = describe(entry);
      }
      table.replaceChildren(grid);
    }
    function draw() {
      const width = canvas.clientWidth;
      const height = canvas.clientHeight;
      if (!width || !height) return;
      const ratio = window.devicePixelRatio || 1;
      canvas.width = width * ratio;
      canvas.height = height * ratio;
      context.scale(ratio, ratio);
      targets = [];
      context.font = "11px system-ui";
      context.fillStyle = "#354c66";
      if (!entries.length || (data.kind === "doughnut" && !entries.some(item => item.value))) {
        context.fillText("No data for this chart.", 8, 25);
        return;
      }
      if (data.kind === "doughnut") {
        const x = width / 2;
        const y = height / 2;
        const radius = Math.min(x, y) * .73;
        const total = entries.reduce((sum, item) => sum + item.value, 0);
        let angle = 0;
        entries.forEach((entry, index) => {
          const end = angle + Math.PI * 2 * entry.value / total;
          context.beginPath();
          context.strokeStyle = entry.color;
          context.lineWidth = 23;
          context.arc(x, y, radius, angle - Math.PI / 2, end - Math.PI / 2);
          context.stroke();
          targets.push({index, hit: (px, py) => {
            const distance = Math.hypot(px - x, py - y);
            const direction = (Math.atan2(py - y, px - x) + Math.PI * 2.5) % (Math.PI * 2);
            return Math.abs(distance - radius) <= 13 && direction >= entry.start && direction < end;
          }});
          entry.start = angle;
          angle = end;
        });
        context.fillStyle = "#354c66";
        context.textAlign = "center";
        context.fillText(format.format(total), x, y + 4);
        return;
      }
      if (data.kind === "horizontal") {
        const slot = (height - 16) / entries.length;
        const left = Math.min(width * .53, 172);
        const max = entries.reduce((value, entry) => Math.max(value, entry.value), 1);
        entries.forEach((entry, index) => {
          const y = 8 + index * slot;
          context.fillStyle = "#354c66";
          context.fillText(entry.label.replaceAll("_", " "), 0, y + slot * .65, left - 4);
          context.fillStyle = entry.color;
          context.fillRect(left, y + 2, (width - left) * entry.value / max, Math.max(1, slot - 4));
          targets.push({index, hit: (_, py) => py >= y && py < y + slot});
        });
        return;
      }
      const left = Math.min(68, width * .26);
      const base = height - 32;
      const plotWidth = width - left - 12;
      const plotHeight = base - 14;
      const maxY = entries.reduce((max, entry) => Math.max(max, entry.value), 1);
      const maxX = entries.reduce((max, entry) => Math.max(max, entry.x || 0), 1);
      const minY = entries.reduce((min, entry) => Math.min(min, entry.value), 0);
      const xScale = value => left + value / maxX * plotWidth;
      const yScale = value => base - (value - minY) / (maxY - minY) * plotHeight;
      for (let tick = 0; tick <= 4; tick++) {
        const value = minY + (maxY - minY) * tick / 4;
        const y = yScale(value);
        context.strokeStyle = "#d9e5f0";
        context.beginPath();
        context.moveTo(left, y);
        context.lineTo(width - 8, y);
        context.stroke();
        context.fillStyle = "#354c66";
        context.fillText(format.format(value), 0, y + 4, left - 5);
      }
      if (series.length) {
        for (let tick = 0; tick <= 4; tick++) {
          context.textAlign = tick === 4 ? "right" : "center";
          context.fillText(format.format(maxX * tick / 4), xScale(maxX * tick / 4), base + 19, plotWidth / 4);
        }
        if (data.kind === "line") series.forEach((group, index) => {
          context.beginPath();
          context.strokeStyle = colors[index % colors.length];
          context.lineWidth = 2;
          group.points.forEach(([x, y], point) => {
            if (point === 0) context.moveTo(xScale(x), yScale(y));
            else context.lineTo(xScale(x), yScale(y));
          });
          context.stroke();
        });
        entries.forEach((entry, index) => {
          const x = xScale(entry.x);
          const y = yScale(entry.value);
          if (data.kind === "scatter") {
            context.fillStyle = entry.color;
            context.beginPath();
            context.arc(x, y, 3, 0, Math.PI * 2);
            context.fill();
          }
          targets.push({index, hit: (px, py) => Math.hypot(px - x, py - y) < 8});
        });
        return;
      }
      const slot = plotWidth / entries.length;
      const labelEvery = Math.ceil(57 / slot);
      entries.forEach((entry, index) => {
        const x = left + index * slot;
        const zero = yScale(0);
        const y = yScale(entry.value);
        context.fillStyle = entry.color;
        context.fillRect(x + slot * .12, Math.min(zero, y), slot * .76, Math.abs(zero - y));
        if (index % labelEvery === 0) {
          context.fillStyle = "#354c66";
          context.fillText(entry.label, x + 1, base + 17, Math.max(1, slot * labelEvery - 4));
        }
        targets.push({index, hit: px => px >= x && px < x + slot});
      });
    }
    canvas.onpointermove = event => {
      const bounds = canvas.getBoundingClientRect();
      select(targets.find(target => target.hit(event.clientX - bounds.left, event.clientY - bounds.top))?.index ?? -1);
    };
    canvas.onpointerleave = () => select(-1);
    canvas.onkeydown = event => {
      if (!entries.length || !["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(event.key)) return;
      event.preventDefault();
      const step = ["ArrowRight", "ArrowDown"].includes(event.key) ? 1 : -1;
      select(selected === -1 ? 0 : (selected + step + entries.length) % entries.length);
    };
    select(-1);
    draw();
    return draw;
  }
  const saved = document.getElementById("chart-data");
  const drawDashboard = saved ? JSON.parse(saved.textContent).map((data, index) => {
    const canvas = document.querySelectorAll(".charts canvas")[index];
    return chart(canvas, data, canvas.parentElement.querySelector(".chart-info"),
      canvas.parentElement.querySelector(".chart-table"));
  }) : [];
  if (drawDashboard.length) window.addEventListener("resize", () => drawDashboard.forEach(draw => draw()));
  window.LoanSenseChart = chart;
})();
