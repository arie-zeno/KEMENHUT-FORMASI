(function () {
  "use strict";

  const DATA = window.FORMASI_DATA;
  if (!DATA || !Array.isArray(DATA.records)) {
    document.getElementById("meta-count").textContent = "Data tidak ditemukan";
    return;
  }

  const records = DATA.records;
  const $ = (id) => document.getElementById(id);
  const fmt = (n) => Number(n).toLocaleString("id-ID");
  const pct = (a, b) => (b ? Math.round((a / b) * 1000) / 10 : 0);

  const COLORS = {
    Sudah: "#1f6b3a",
    Belum: "#c9891f",
    Iya: "#1f6b3a",
    Tidak: "#c9891f",
    "Tidak diisi": "#c3cfc1",
  };
  const FALLBACK = ["#1f6b3a", "#2f8f5b", "#5aa97a", "#c9891f", "#a7bbaa"];

  function countBy(list, fn) {
    const map = new Map();
    for (const item of list) {
      const key = fn(item);
      map.set(key, (map.get(key) || 0) + 1);
    }
    return map;
  }

  function sortedEntries(map, direction) {
    return [...map.entries()].sort((a, b) =>
      direction === "alpha" ? a[0].localeCompare(b[0], "id") : b[1] - a[1]
    );
  }

  function create(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  /* ---------- State ---------- */
  const formasiCounts = countBy(records, (r) => r.formasi);

  const hashParams = new URLSearchParams(location.hash.replace(/^#/, ""));
  const hashFormasi = hashParams.get("f");
  const initialFormasi =
    hashFormasi && (hashFormasi === "all" || formasiCounts.has(hashFormasi))
      ? hashFormasi
      : "all";

  const state = {
    formasi: initialFormasi,
    jenjang: "all",
    sertifikat: "all",
    submit: "all",
    q: "",
  };

  function setHash() {
    try {
      history.replaceState(null, "", "#" + new URLSearchParams({ f: state.formasi }));
    } catch (e) {
      /* file:// or sandboxed contexts may reject replaceState */
    }
  }

  function isFiltered() {
    return (
      state.jenjang !== "all" ||
      state.sertifikat !== "all" ||
      state.submit !== "all" ||
      state.q !== ""
    );
  }

  function currentList() {
    return records.filter((r) => {
      if (state.formasi !== "all" && r.formasi !== state.formasi) return false;
      if (state.jenjang !== "all" && r.jenjang !== state.jenjang) return false;
      if (state.sertifikat !== "all" && r.sertifikat !== state.sertifikat) return false;
      if (state.submit !== "all" && r.submit !== state.submit) return false;
      if (state.q) {
        const hay = `${r.nama} ${r.prodi} ${r.daerah} ${r.prov}`.toLowerCase();
        if (!hay.includes(state.q)) return false;
      }
      return true;
    });
  }

  /* ---------- Populate selects ---------- */
  function fillSelect(id, entries, allLabel) {
    const select = $(id);
    select.replaceChildren();
    const all = create("option", null, allLabel);
    all.value = "all";
    select.append(all);
    for (const [value, count] of entries) {
      const opt = create("option", null, `${value} (${fmt(count)})`);
      opt.value = value;
      select.append(opt);
    }
  }

  function initControls() {
    const formasiSelect = $("formasi");
    formasiSelect.replaceChildren();
    const allOpt = create("option", null, `Semua formasi — ${fmt(records.length)}`);
    allOpt.value = "all";
    formasiSelect.append(allOpt);
    for (const [name, count] of sortedEntries(formasiCounts, "alpha")) {
      const opt = create("option", null, `${name} — ${fmt(count)}`);
      opt.value = name;
      formasiSelect.append(opt);
    }
    formasiSelect.value = state.formasi;

    fillSelect("jenjang", sortedEntries(countBy(records, (r) => r.jenjang), "count"), "Semua jenjang");
    fillSelect("sertifikat", sortedEntries(countBy(records, (r) => r.sertifikat), "count"), "Semua status");
    fillSelect("submit", sortedEntries(countBy(records, (r) => r.submit), "count"), "Semua status");

    formasiSelect.addEventListener("change", () => {
      state.formasi = formasiSelect.value;
      setHash();
      render();
    });
    $("jenjang").addEventListener("change", (e) => {
      state.jenjang = e.target.value;
      render();
    });
    $("sertifikat").addEventListener("change", (e) => {
      state.sertifikat = e.target.value;
      render();
    });
    $("submit").addEventListener("change", (e) => {
      state.submit = e.target.value;
      render();
    });
    $("search").addEventListener("input", (e) => {
      state.q = e.target.value.trim().toLowerCase();
      render();
    });
    $("reset").addEventListener("click", () => {
      state.jenjang = "all";
      state.sertifikat = "all";
      state.submit = "all";
      state.q = "";
      $("jenjang").value = "all";
      $("sertifikat").value = "all";
      $("submit").value = "all";
      $("search").value = "";
      render();
    });
    $("export").addEventListener("click", exportCSV);
  }

  /* ---------- Renderers ---------- */
  function renderBars(container, entries, total) {
    container.replaceChildren();
    if (!entries.length) {
      container.append(create("p", "card-sub", "Belum ada data untuk filter ini."));
      return;
    }
    const max = entries.reduce((m, e) => Math.max(m, e[1]), 1);
    for (const [label, count] of entries) {
      const row = create("div", "bar-row");
      const name = create("div", "bar-label", label);
      name.title = label;

      const track = create("div", "bar-track");
      const fill = create("div", "bar-fill");
      fill.style.width = `${(count / max) * 100}%`;
      track.append(fill);

      const meta = create("div", "bar-meta", `${fmt(count)} · ${pct(count, total)}%`);
      row.append(name, track, meta);
      container.append(row);
    }
  }

  function renderDonut(container, entries, total, centerLabel) {
    container.replaceChildren();
    const wrap = create("div", "donut-wrap");

    const donut = create("div", "donut");
    if (total > 0) {
      let acc = 0;
      const stops = [];
      entries.forEach(([label, count], i) => {
        const color = COLORS[label] || FALLBACK[i % FALLBACK.length];
        const start = (acc / total) * 360;
        acc += count;
        const end = (acc / total) * 360;
        stops.push(`${color} ${start}deg ${end}deg`);
      });
      donut.style.background = `conic-gradient(${stops.join(", ")})`;
    } else {
      donut.style.background = "var(--gray-soft)";
    }

    const center = create("div", "donut-center");
    center.append(document.createTextNode(fmt(total)));
    center.append(create("small", null, centerLabel));
    donut.append(center);

    const legend = create("div", "legend");
    entries.forEach(([label, count], i) => {
      const item = create("div", "legend-item");
      const dot = create("span", "dot");
      dot.style.background = COLORS[label] || FALLBACK[i % FALLBACK.length];
      item.append(
        dot,
        create("span", "name", label),
        create("span", "val", `${fmt(count)} · ${pct(count, total)}%`)
      );
      legend.append(item);
    });

    wrap.append(donut, legend);
    container.append(wrap);
  }

  function badge(value) {
    const span = create("span", "badge");
    if (value === "Iya" || value === "Sudah") span.classList.add("badge-yes");
    else if (value === "Tidak" || value === "Belum") span.classList.add("badge-no");
    else span.classList.add("badge-neutral");
    span.textContent = value;
    return span;
  }

  function renderTable(list) {
    const tbody = $("table-body");
    tbody.replaceChildren();
    const frag = document.createDocumentFragment();

    for (const r of list) {
      const tr = document.createElement("tr");
      const name = create("td", "name", r.nama || "—");
      const prodi = create("td", null, r.prodi || "—");
      const jenjang = create("td", null, r.jenjang || "—");
      const daerah = create("td", "daerah", r.daerah || "—");
      const cert = create("td");
      cert.append(badge(r.sertifikat || "Tidak diisi"));
      const submit = create("td");
      submit.append(badge(r.submit || "Tidak diisi"));
      tr.append(name, prodi, jenjang, daerah, cert, submit);
      frag.append(tr);
    }
    tbody.append(frag);

    $("empty").hidden = list.length !== 0;
    const suffix = isFiltered() ? " · filter aktif" : "";
    $("table-sub").textContent = `${fmt(list.length)} saingan ditampilkan${suffix}`;
  }

  /* ---------- Main render ---------- */
  function render() {
    const base =
      state.formasi === "all"
        ? records
        : records.filter((r) => r.formasi === state.formasi);
    const list = currentList();
    const total = list.length;
    const scopeLabel = state.formasi === "all" ? "semua formasi" : "formasi ini";

    $("hero-formasi").textContent =
      state.formasi === "all" ? "Semua formasi" : state.formasi || "—";
    $("hero-total").textContent = fmt(total);
    if (isFiltered()) {
      $("hero-sub").textContent = `Difilter dari ${fmt(base.length)} peminat ${scopeLabel}.`;
    } else if (state.formasi === "all") {
      $("hero-sub").textContent = `Seluruh ${fmt(base.length)} responden dari semua formasi.`;
    } else {
      $("hero-sub").textContent = `Seluruh peminat formasi ini (${fmt(base.length)} orang).`;
    }

    const sudah = list.filter((r) => r.submit === "Sudah").length;
    const cert = list.filter((r) => r.sertifikat === "Iya").length;
    $("kpi-submit").textContent = fmt(sudah);
    $("kpi-submit-note").textContent = `${pct(sudah, total)}% dari ${fmt(total)} saingan`;
    $("kpi-cert").textContent = fmt(cert);
    $("kpi-cert-note").textContent = `${pct(cert, total)}% dari ${fmt(total)} saingan`;

    const jenjangEntries = sortedEntries(countBy(list, (r) => r.jenjang), "count");
    const provEntries = sortedEntries(countBy(list, (r) => r.prov), "count");
    const topJenjang = jenjangEntries[0];
    const topProv = provEntries[0];
    $("kpi-jenjang").textContent = topJenjang ? topJenjang[0] : "—";
    $("kpi-jenjang-note").textContent = topJenjang
      ? `${fmt(topJenjang[1])} orang (${pct(topJenjang[1], total)}%)`
      : "Belum ada data";
    $("kpi-prov").textContent = topProv ? topProv[0] : "—";
    $("kpi-prov-note").textContent = topProv
      ? `${fmt(topProv[1])} orang (${pct(topProv[1], total)}%)`
      : "Belum ada data";

    renderBars($("chart-jenjang"), jenjangEntries, total);
    renderBars($("chart-prov"), provEntries.slice(0, 12), total);

    const submitEntries = sortedEntries(countBy(list, (r) => r.submit), "count");
    const certEntries = sortedEntries(countBy(list, (r) => r.sertifikat), "count");
    renderDonut($("chart-submit"), submitEntries, total, "orang");
    renderDonut($("chart-cert"), certEntries, total, "orang");

    renderTable(list);
  }

  /* ---------- CSV ---------- */
  function csvCell(value) {
    const text = value == null ? "" : String(value);
    return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
  }

  function exportCSV() {
    const list = currentList();
    const header = [
      "Nama",
      "Prodi/Jurusan",
      "Jenjang pendidikan",
      "Formasi",
      "Daerah penempatan",
      "Provinsi (perkiraan)",
      "Sertifikat",
      "Submit",
      "Timestamp",
    ];
    const rows = [header];
    for (const r of list) {
      rows.push([r.nama, r.prodi, r.jenjang, r.formasi, r.daerah, r.prov, r.sertifikat, r.submit, r.t]);
    }
    const csv = rows.map((row) => row.map(csvCell).join(",")).join("\r\n");
    const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const slug =
      state.formasi === "all"
        ? "semua-formasi"
        : (state.formasi || "formasi")
            .toLowerCase()
            .replace(/[^a-z0-9]+/g, "-")
            .replace(/(^-|-$)/g, "");
    const link = document.createElement("a");
    link.href = url;
    link.download = `saingan-${slug}.csv`;
    document.body.append(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  /* ---------- Meta ---------- */
  function initMeta() {
    $("meta-count").textContent = `${fmt(records.length)} responden`;
    const when = DATA.generatedAt ? new Date(DATA.generatedAt) : null;
    $("meta-updated").textContent =
      when && !Number.isNaN(when.getTime())
        ? `Diperbarui ${when.toLocaleDateString("id-ID", {
            day: "numeric",
            month: "long",
            year: "numeric",
          })}`
        : "";
  }

  initMeta();
  initControls();
  render();
})();
