/**
 * Hospital Data Analytics Dashboard - Frontend Engine
 * Handles interactive filtering, clickable Chart.js visuals, KPI updates,
 * detailed breakdown summaries, and searchable/sortable/paginated patient tables.
 */

const CHART_PALETTE = [
  "#0284c7",
  "#0d9488",
  "#0f3d5e",
  "#14b8a6",
  "#38bdf8",
  "#2563eb",
  "#059669",
  "#0891b2",
  "#6366f1",
  "#f59e0b",
];

const FILTER_KEYS = [
  "start_date",
  "end_date",
  "gender",
  "department",
  "doctor",
  "disease",
  "age_group",
  "month",
];

const chartRegistry = {};
let latestDashboardData = null;

const bdState = {
  page: 1,
  per_page: 15,
  sort_by: "admission_date",
  sort_dir: "desc",
  search: "",
  view_mode: "patients",
};

function formatNumber(val) {
  return Number(val || 0).toLocaleString("en-IN");
}

function formatCurrency(val, symbol = "₹") {
  const num = Number(val || 0);
  return `${symbol}${num.toLocaleString("en-IN", {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  })}`;
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text == null ? "" : String(text);
  return div.innerHTML;
}

function showToast(message, type = "info") {
  const container = document.getElementById("toastContainer");
  if (!container) return;
  const bgMap = {
    success: "bg-success",
    danger: "bg-danger",
    warning: "bg-warning text-dark",
    info: "bg-primary",
  };
  const el = document.createElement("div");
  el.className = `toast align-items-center text-white ${bgMap[type] || "bg-primary"} border-0 show mb-2`;
  el.setAttribute("role", "alert");
  el.innerHTML = `
    <div class="d-flex">
      <div class="toast-body small fw-semibold">${escapeHtml(message)}</div>
      <button type="button" class="btn-close btn-close-white me-2 m-auto" onclick="this.closest('.toast').remove()"></button>
    </div>`;
  container.appendChild(el);
  setTimeout(() => el.remove(), 5000);
}

function destroyChart(id) {
  if (chartRegistry[id]) {
    chartRegistry[id].destroy();
    delete chartRegistry[id];
  }
}

function renderChart(canvasId, config) {
  const canvas = document.getElementById(canvasId);
  if (!canvas) return null;
  destroyChart(canvasId);
  chartRegistry[canvasId] = new Chart(canvas.getContext("2d"), config);
  return chartRegistry[canvasId];
}

function attachChartClick(options, labels, filterKey) {
  options.onClick = (_evt, elements) => {
    if (!elements || !elements.length) return;
    const idx = elements[0].index;
    const chosen = labels && labels[idx];
    if (chosen) {
      selectInteractiveFilter(filterKey, chosen, true);
    }
  };
  return options;
}

/* ==================== FILTER STATE MANAGEMENT ==================== */

function getFilterState() {
  const params = {};
  FILTER_KEYS.forEach((k) => {
    const el = document.getElementById(`filter_${k}`);
    if (el) {
      params[k] = el.value || (k.includes("date") ? "" : "all");
    } else {
      const saved = sessionStorage.getItem(`hosp_filter_${k}`);
      if (saved) params[k] = saved;
    }
  });
  return params;
}

function saveFilterState(params) {
  Object.entries(params).forEach(([k, v]) => {
    sessionStorage.setItem(`hosp_filter_${k}`, v || "");
  });
}

function buildFilterQueryString(params) {
  const usp = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v && v !== "all") usp.set(k, v);
  });
  return usp.toString();
}

function populateFilterOptions(options) {
  const mappings = [
    { id: "filter_gender", items: options.genders || [], label: "All Genders" },
    { id: "filter_department", items: options.departments || [], label: "All Departments" },
    { id: "filter_doctor", items: options.doctors || [], label: "All Doctors" },
    { id: "filter_disease", items: options.diseases || [], label: "All Diseases" },
    { id: "filter_age_group", items: options.age_groups || [], label: "All Age Groups" },
  ];

  mappings.forEach(({ id, items, label }) => {
    const sel = document.getElementById(id);
    if (!sel) return;
    const key = id.replace("filter_", "");
    const savedVal = sessionStorage.getItem(`hosp_filter_${key}`) || sel.value || "all";

    sel.innerHTML = `<option value="all">${label}</option>`;
    items.forEach((val) => {
      const opt = document.createElement("option");
      opt.value = val;
      opt.textContent = val;
      sel.appendChild(opt);
    });

    if ([...sel.options].some((o) => o.value === savedVal)) {
      sel.value = savedVal;
    } else {
      sel.value = "all";
    }
  });

  const startEl = document.getElementById("filter_start_date");
  const endEl = document.getElementById("filter_end_date");
  if (startEl) {
    startEl.min = options.min_date || "";
    startEl.max = options.max_date || "";
    const savedStart = sessionStorage.getItem("hosp_filter_start_date");
    if (savedStart && !startEl.value) startEl.value = savedStart;
  }
  if (endEl) {
    endEl.min = options.min_date || "";
    endEl.max = options.max_date || "";
    const savedEnd = sessionStorage.getItem("hosp_filter_end_date");
    if (savedEnd && !endEl.value) endEl.value = savedEnd;
  }

  const monthEl = document.getElementById("filter_month");
  if (monthEl) {
    const savedMonth = sessionStorage.getItem("hosp_filter_month");
    if (savedMonth) monthEl.value = savedMonth;
  }

  const deptList = document.getElementById("departmentSuggestions");
  if (deptList) {
    deptList.innerHTML = (options.departments || [])
      .map((d) => `<option value="${escapeHtml(d)}"></option>`)
      .join("");
  }
  const docList = document.getElementById("doctorSuggestions");
  if (docList) {
    docList.innerHTML = (options.doctors || [])
      .map((d) => `<option value="${escapeHtml(d)}"></option>`)
      .join("");
  }
}

function renderActiveFilterIndicators(params) {
  const pillsContainer = document.getElementById("activeFilterPills");
  const clearBtn = document.getElementById("btnClearSelection");
  const labels = {
    start_date: "From",
    end_date: "To",
    gender: "Gender",
    department: "Department",
    doctor: "Doctor",
    disease: "Disease",
    age_group: "Age Group",
    month: "Month",
  };

  const activeEntries = Object.entries(params).filter(([, v]) => v && v !== "all");
  if (clearBtn) {
    clearBtn.classList.toggle("d-none", activeEntries.length === 0);
  }
  if (!pillsContainer) return;

  if (!activeEntries.length) {
    pillsContainer.innerHTML = `<span class="text-muted small">No active filters (Full Dataset)</span>`;
    return;
  }

  pillsContainer.innerHTML = activeEntries
    .map(
      ([k, v]) => `
      <span class="badge rounded-pill bg-primary-subtle text-primary-emphasis border border-primary-subtle d-inline-flex align-items-center gap-1 px-2 py-1">
        <span>${labels[k] || k}: <strong>${escapeHtml(v)}</strong></span>
        <button type="button" class="btn-close" style="font-size:0.55rem;" aria-label="Remove filter" onclick="clearSingleFilter('${k}')"></button>
      </span>`
    )
    .join("");
}

function clearSingleFilter(key) {
  sessionStorage.removeItem(`hosp_filter_${key}`);
  const el = document.getElementById(`filter_${key}`);
  if (el) el.value = key.includes("date") ? "" : "all";
  bdState.page = 1;
  loadAnalyticsData();
}

function selectInteractiveFilter(key, value, shouldScroll = true) {
  const el = document.getElementById(`filter_${key}`);
  const normalized = value || "all";
  sessionStorage.setItem(`hosp_filter_${key}`, normalized);

  if (el) {
    // Ensure option exists if select wasn't populated yet
    if (el.tagName === "SELECT" && ![...el.options].some((o) => o.value === normalized)) {
      const opt = document.createElement("option");
      opt.value = normalized;
      opt.textContent = normalized;
      el.appendChild(opt);
    }
    el.value = normalized;
  }

  bdState.page = 1;
  loadAnalyticsData().then(() => {
    if (shouldScroll) {
      const target = document.getElementById("patientBreakdownSection");
      if (target) {
        target.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    }
  });
}

function resetFilters() {
  FILTER_KEYS.forEach((k) => {
    sessionStorage.removeItem(`hosp_filter_${k}`);
    const el = document.getElementById(`filter_${k}`);
    if (el) el.value = k.includes("date") ? "" : "all";
  });
  bdState.page = 1;
  bdState.search = "";
  const searchInput = document.getElementById("bdTableSearch");
  if (searchInput) searchInput.value = "";
  loadAnalyticsData();
}

function clearSelectionOnly() {
  resetFilters();
}

/* ==================== MAIN DATA LOADER ==================== */

async function loadAnalyticsData() {
  const params = getFilterState();
  if (params.start_date && params.end_date && params.start_date > params.end_date) {
    showToast("From Date cannot be later than To Date.", "warning");
  }
  saveFilterState(params);
  renderActiveFilterIndicators(params);

  const qs = buildFilterQueryString(params);
  const url = qs ? `/api/analytics?${qs}` : "/api/analytics";

  try {
    const res = await fetch(url);
    const data = await res.json();
    if (!res.ok || data.status !== "ok") {
      showToast(data.message || "Error loading analytics data.", "danger");
      return;
    }

    latestDashboardData = data;
    populateFilterOptions(data.filter_options);
    renderActiveFilterIndicators(getFilterState());

    const page = document.body.dataset.page;
    const analytics = data.analytics;
    const sym = (data.settings && data.settings.currency_symbol) || "₹";

    const emptyAlert = document.getElementById("emptyFilterAlert");
    if (emptyAlert) {
      emptyAlert.classList.toggle("d-none", !analytics.empty);
    }

    const matchBadge = document.getElementById("filterMatchCountBadge");
    if (matchBadge) {
      matchBadge.textContent = `${formatNumber(analytics.kpis.total_patients)} Patients • ${formatNumber(analytics.kpis.total_admissions)} Admissions`;
    }

    if (page === "dashboard") renderMainDashboard(analytics, sym);
    else if (page === "patients") renderPatientsPage(analytics, data.gender_baseline);
    else if (page === "departments") renderDepartmentsPage(analytics, sym, data.filter_options);
    else if (page === "doctors") renderDoctorsPage(analytics, sym, data.filter_options);
    else if (page === "revenue") renderRevenuePage(analytics, sym);
    else if (page === "admissions") renderAdmissionsPage(analytics, sym);
    else if (page === "diseases") renderDiseasesPage(analytics, sym, data.filter_options);
    else if (page === "bed_occupancy") renderBedOccupancyPage(analytics);
    else if (page === "reports") renderReportsPreview(analytics, sym);

    updateExportLinks(qs);

    if (document.getElementById("patientBreakdownSection")) {
      await loadPatientBreakdown();
    }
  } catch (err) {
    console.error(err);
    showToast("Unable to connect to analytics server.", "danger");
  }
}

function updateExportLinks(qs) {
  const suffix = qs ? `?${qs}` : "";
  const pdfBtn = document.getElementById("btnExportPdf");
  const xlsxBtn = document.getElementById("btnExportExcel");
  const csvBtn = document.getElementById("btnExportCsv");
  if (pdfBtn) pdfBtn.href = `/api/reports/pdf${suffix}`;
  if (xlsxBtn) xlsxBtn.href = `/api/reports/excel${suffix}`;
  if (csvBtn) csvBtn.href = `/api/reports/csv${suffix}`;
}

function setText(id, text) {
  const el = document.getElementById(id);
  if (el) el.textContent = text;
}

function renderInsightsGrid(insights, containerId = "aiInsightsContainer") {
  const container = document.getElementById(containerId);
  if (!container) return;
  if (!insights || !insights.length) {
    container.innerHTML = `<p class="text-muted small mb-0">No insights available.</p>`;
    return;
  }
  container.innerHTML = insights
    .map(
      (ins) => `
      <div class="col-md-6">
        <div class="insight-card h-100">
          <div class="d-flex align-items-center gap-2 mb-1">
            <span class="badge bg-info-subtle text-primary-emphasis"><i class="fa-solid ${ins.icon} me-1"></i>${escapeHtml(ins.category)}</span>
          </div>
          <h6 class="fw-bold text-dark mb-1">${escapeHtml(ins.title)}</h6>
          <p class="text-muted small mb-0">${escapeHtml(ins.detail)}</p>
        </div>
      </div>`
    )
    .join("");
}

/* ==================== REUSABLE BREAKDOWN & PATIENT TABLE ==================== */

async function loadPatientBreakdown() {
  const section = document.getElementById("patientBreakdownSection");
  if (!section) return;

  const params = getFilterState();
  const usp = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v && v !== "all") usp.set(k, v);
  });
  if (bdState.search) usp.set("search", bdState.search);
  usp.set("sort_by", bdState.sort_by);
  usp.set("sort_dir", bdState.sort_dir);
  usp.set("page", String(bdState.page));
  usp.set("per_page", String(bdState.per_page));
  usp.set("view_mode", bdState.view_mode);

  // Update Export Filtered CSV button URL
  const exportBtn = document.getElementById("bdExportCsvBtn");
  if (exportBtn) {
    exportBtn.href = `/api/reports/csv?${usp.toString()}`;
  }

  try {
    const res = await fetch(`/api/patient-breakdown?${usp.toString()}`);
    const data = await res.json();
    if (!res.ok || data.status !== "ok") return;

    const s = data.summary;
    const sym = data.currency_symbol || "₹";

    // Subtitle reflecting active filters
    const activeLabels = [];
    if (params.gender && params.gender !== "all") activeLabels.push(`Gender: ${params.gender}`);
    if (params.department && params.department !== "all") activeLabels.push(`Department: ${params.department}`);
    if (params.doctor && params.doctor !== "all") activeLabels.push(`Doctor: ${params.doctor}`);
    if (params.disease && params.disease !== "all") activeLabels.push(`Disease: ${params.disease}`);
    if (params.age_group && params.age_group !== "all") activeLabels.push(`Age Group: ${params.age_group}`);
    if (params.month && params.month !== "all") activeLabels.push(`Month: ${params.month}`);
    if (params.start_date || params.end_date) {
      activeLabels.push(`Dates: ${params.start_date || "Start"} to ${params.end_date || "End"}`);
    }

    setText(
      "bdPanelTitle",
      activeLabels.length ? `Filtered Patient Breakdown (${activeLabels.join(" | ")})` : "Detailed Patient Breakdown (All Records)"
    );
    const subtitleEl = document.getElementById("bdSelectionSubtitle");
    if (subtitleEl) {
      subtitleEl.textContent = activeLabels.length
        ? `Showing ${formatNumber(s.unique_patients)} unique patients (${s.patient_percentage}% of ${formatNumber(s.total_base_patients)} total hospital patients)`
        : "Click any chart slice, bar, or category chip above to filter patients dynamically.";
    }

    setText("bdUniquePatients", formatNumber(s.unique_patients));
    setText("bdPatientPct", `${s.patient_percentage}% of ${formatNumber(s.total_base_patients)}`);
    setText("bdTotalAdmissions", formatNumber(s.total_admissions));
    setText("bdAdmPct", `${s.admission_percentage}% of ${formatNumber(s.total_base_admissions)} visits`);
    setText("bdGenderSplit", `${formatNumber(s.male_patients)} M / ${formatNumber(s.female_patients)} F`);
    setText("bdTotalRevenue", formatCurrency(s.total_revenue, sym));
    setText("bdAvgBilling", `Avg: ${formatCurrency(s.avg_billing, sym)}`);
    setText("bdAvgAgeLos", `${s.avg_age} yrs / ${s.avg_los} d`);

    const ageEl = document.getElementById("bdAgeMiniSummary");
    if (ageEl) {
      ageEl.innerHTML = (s.age_distribution || [])
        .map((a) => `<span class="me-2">${a.age_group}: <strong>${a.patients}</strong></span>`)
        .join("");
    }

    // Mini clickable distribution chips
    renderSubChips("bdDeptChips", s.department_distribution, "department", "department", "patients", params.department);
    renderSubChips("bdDiseaseChips", s.disease_distribution, "diagnosis", "disease", "patients", params.disease);
    renderSubChips("bdDoctorChips", s.doctor_distribution, "doctor", "doctor", "patients", params.doctor);

    // Table body
    const tbody = document.getElementById("bdTableBody");
    const pag = data.pagination;
    setText("bdTotalRecordsBadge", `${formatNumber(pag.total_records)} record${pag.total_records === 1 ? "" : "s"}`);

    if (tbody) {
      if (!data.records.length) {
        tbody.innerHTML = `<tr><td colspan="10" class="text-center text-muted py-4"><i class="fa-solid fa-circle-info me-1"></i>No patients match the selected filters or search query.</td></tr>`;
      } else {
        tbody.innerHTML = data.records
          .map(
            (r) => `
          <tr>
            <td><code>${escapeHtml(r.patient_id)}</code></td>
            <td class="fw-semibold">${escapeHtml(r.patient_name)} ${
              r.visit_count > 1 && bdState.view_mode === "patients"
                ? `<span class="badge bg-info-subtle text-primary-emphasis ms-1" title="Matching admissions">${r.visit_count} visits</span>`
                : ""
            }</td>
            <td>${r.age}</td>
            <td><span class="badge ${r.gender === "Male" ? "bg-primary-subtle text-primary-emphasis" : "bg-success-subtle text-success-emphasis"}">${escapeHtml(r.gender)}</span></td>
            <td>${escapeHtml(r.department)}</td>
            <td>${escapeHtml(r.doctor)}</td>
            <td><span class="badge bg-light text-dark border">${escapeHtml(r.diagnosis)}</span></td>
            <td>${escapeHtml(r.admission_date)}</td>
            <td>${escapeHtml(r.discharge_date)}</td>
            <td class="fw-semibold">${formatCurrency(r.billing_amount, sym)}</td>
          </tr>`
          )
          .join("");
      }
    }

    renderPagination(pag);
  } catch (err) {
    console.error(err);
  }
}

function renderSubChips(containerId, items, labelField, filterKey, countField, activeVal) {
  const el = document.getElementById(containerId);
  if (!el) return;
  if (!items || !items.length) {
    el.innerHTML = `<span class="text-muted small">None</span>`;
    return;
  }
  el.innerHTML = items
    .slice(0, 10)
    .map((item) => {
      const val = item[labelField];
      const isActive = activeVal && activeVal === val;
      return `<button type="button" class="filter-chip ${isActive ? "active" : ""}" onclick="selectInteractiveFilter('${filterKey}', '${escapeHtml(val).replace(/'/g, "\\'")}', false)">
        <span>${escapeHtml(val)}</span>
        <span class="badge ${isActive ? "bg-light text-dark" : "bg-secondary-subtle text-dark"} rounded-pill">${item[countField]}</span>
      </button>`;
    })
    .join("");
}

function renderPagination(pag) {
  const infoEl = document.getElementById("bdPaginationInfo");
  const ctrlEl = document.getElementById("bdPaginationControls");
  if (infoEl) {
    const start = pag.total_records === 0 ? 0 : (pag.page - 1) * pag.per_page + 1;
    const end = Math.min(pag.total_records, pag.page * pag.per_page);
    infoEl.textContent = `Showing ${start}-${end} of ${formatNumber(pag.total_records)} records (Page ${pag.page} of ${pag.total_pages})`;
  }
  if (!ctrlEl) return;

  const buttons = [];
  buttons.push(`
    <li class="page-item ${pag.page <= 1 ? "disabled" : ""}">
      <button class="page-link" type="button" onclick="goToBreakdownPage(${pag.page - 1})">&laquo;</button>
    </li>`);

  const startP = Math.max(1, pag.page - 2);
  const endP = Math.min(pag.total_pages, pag.page + 2);
  for (let p = startP; p <= endP; p++) {
    buttons.push(`
      <li class="page-item ${p === pag.page ? "active" : ""}">
        <button class="page-link" type="button" onclick="goToBreakdownPage(${p})">${p}</button>
      </li>`);
  }

  buttons.push(`
    <li class="page-item ${pag.page >= pag.total_pages ? "disabled" : ""}">
      <button class="page-link" type="button" onclick="goToBreakdownPage(${pag.page + 1})">&raquo;</button>
    </li>`);

  ctrlEl.innerHTML = buttons.join("");
}

function goToBreakdownPage(page) {
  if (page < 1) return;
  bdState.page = page;
  loadPatientBreakdown();
}

function renderQuickSelectorPills(containerId, items, filterKey, allLabel) {
  const el = document.getElementById(containerId);
  if (!el) return;
  const activeVal = (getFilterState()[filterKey] || "all");
  const chips = [
    `<button type="button" class="filter-chip ${activeVal === "all" ? "active" : ""}" onclick="selectInteractiveFilter('${filterKey}', 'all', true)">${allLabel}</button>`,
    ...(items || []).map((val) => {
      const isAct = activeVal === val;
      return `<button type="button" class="filter-chip ${isAct ? "active" : ""}" onclick="selectInteractiveFilter('${filterKey}', '${escapeHtml(val).replace(/'/g, "\\'")}', true)">${escapeHtml(val)}</button>`;
    }),
  ];
  el.innerHTML = chips.join("");
}

/* ==================== PAGE RENDERERS ==================== */

function renderMainDashboard(a, sym) {
  const k = a.kpis;
  setText("kpiTotalPatients", formatNumber(k.total_patients));
  setText("kpiTotalDoctors", formatNumber(k.total_doctors));
  setText("kpiTotalDepartments", formatNumber(k.total_departments));
  setText("kpiTotalAdmissions", formatNumber(k.total_admissions));
  setText("kpiTotalDischarges", formatNumber(k.total_discharges));
  setText("kpiTotalRevenue", formatCurrency(k.total_revenue, sym));
  setText("kpiAvgAge", `${k.avg_age} yrs`);
  setText("kpiAvgLos", `${k.avg_los} days`);

  renderInsightsGrid(a.insights);

  renderChart("dashMonthlyRevenueChart", {
    type: "line",
    data: {
      labels: a.revenue.monthly_labels,
      datasets: [
        {
          label: `Revenue (${sym})`,
          data: a.revenue.monthly_values,
          borderColor: "#0d9488",
          backgroundColor: "rgba(13, 148, 136, 0.14)",
          fill: true,
          tension: 0.32,
          pointRadius: 5,
          pointHoverRadius: 7,
        },
      ],
    },
    options: attachChartClick(
      {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: { y: { beginAtZero: true } },
      },
      a.revenue.monthly_labels,
      "month"
    ),
  });

  renderChart("dashDeptPatientsChart", {
    type: "bar",
    data: {
      labels: a.departments.labels,
      datasets: [
        {
          label: "Admissions",
          data: a.departments.patient_counts,
          backgroundColor: CHART_PALETTE,
          borderRadius: 7,
        },
      ],
    },
    options: attachChartClick(
      {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: { y: { beginAtZero: true } },
      },
      a.departments.labels,
      "department"
    ),
  });

  renderChart("dashDiseaseChart", {
    type: "pie",
    data: {
      labels: a.diseases.labels,
      datasets: [
        {
          data: a.diseases.patient_counts,
          backgroundColor: CHART_PALETTE,
        },
      ],
    },
    options: attachChartClick(
      {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { position: "right" } },
      },
      a.diseases.labels,
      "disease"
    ),
  });

  const bed = a.bed_occupancy;
  setText("dashBedOccRate", `${bed.occupancy_rate}%`);
  setText("dashBedOccupied", `${bed.occupied_beds} / ${bed.total_beds}`);
  renderChart("dashBedChart", {
    type: "doughnut",
    data: {
      labels: ["Occupied Beds", "Available Beds"],
      datasets: [
        {
          data: [bed.occupied_beds, bed.available_beds],
          backgroundColor: ["#0284c7", "#cbd5e1"],
          borderWidth: 0,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "70%",
      plugins: { legend: { position: "bottom" } },
    },
  });
}

function renderPatientsPage(a, genderBaseline) {
  const k = a.kpis;
  const p = a.patients;
  const baseLabels = (genderBaseline && genderBaseline.labels) || p.gender_labels;
  const baseCounts = (genderBaseline && genderBaseline.counts) || p.gender_counts;
  const baseTotal = Math.max(1, (genderBaseline && genderBaseline.total_patients) || k.total_patients);

  const maleIdx = baseLabels.indexOf("Male");
  const femaleIdx = baseLabels.indexOf("Female");
  const maleCnt = maleIdx >= 0 ? baseCounts[maleIdx] : 0;
  const femaleCnt = femaleIdx >= 0 ? baseCounts[femaleIdx] : 0;

  setText("patTotal", formatNumber(genderBaseline ? genderBaseline.total_patients : k.total_patients));
  setText("patMale", formatNumber(maleCnt));
  setText("patFemale", formatNumber(femaleCnt));
  setText("patMalePct", `${((maleCnt / baseTotal) * 100).toFixed(1)}% of total patients`);
  setText("patFemalePct", `${((femaleCnt / baseTotal) * 100).toFixed(1)}% of total patients`);
  setText("patAvgAge", `${k.avg_age} yrs`);
  setText("patTopAgeGroup", p.most_common_age_group);

  const activeGender = getFilterState().gender || "all";
  const cAll = document.getElementById("genderCardAll");
  const cMale = document.getElementById("genderCardMale");
  const cFemale = document.getElementById("genderCardFemale");
  if (cAll) cAll.classList.toggle("selected-card", activeGender === "all");
  if (cMale) cMale.classList.toggle("selected-card", activeGender === "Male");
  if (cFemale) cFemale.classList.toggle("selected-card", activeGender === "Female");

  renderChart("patGenderPieChart", {
    type: "pie",
    data: {
      labels: baseLabels,
      datasets: [{ data: baseCounts, backgroundColor: ["#0284c7", "#14b8a6", "#94a3b8"] }],
    },
    options: attachChartClick(
      { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
      baseLabels,
      "gender"
    ),
  });

  renderChart("patAgeGroupBarChart", {
    type: "bar",
    data: {
      labels: p.age_group_labels,
      datasets: [
        {
          label: "Unique Patients",
          data: p.age_group_counts,
          backgroundColor: "#0d9488",
          borderRadius: 7,
        },
      ],
    },
    options: attachChartClick(
      { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } },
      p.age_group_labels,
      "age_group"
    ),
  });

  renderChart("patMonthlyTrendChart", {
    type: "line",
    data: {
      labels: p.monthly_labels,
      datasets: [
        {
          label: "Unique Patients",
          data: p.monthly_unique_patients,
          borderColor: "#0284c7",
          backgroundColor: "rgba(2, 132, 199, 0.12)",
          fill: true,
          tension: 0.3,
          pointRadius: 5,
        },
        {
          label: "Admissions",
          data: p.monthly_admissions,
          borderColor: "#0d9488",
          backgroundColor: "rgba(13, 148, 136, 0.08)",
          fill: false,
          tension: 0.3,
          pointRadius: 5,
        },
      ],
    },
    options: attachChartClick(
      { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true } } },
      p.monthly_labels,
      "month"
    ),
  });

  const tbody = document.getElementById("ageGenderTableBody");
  if (tbody) {
    tbody.innerHTML = p.age_gender_matrix
      .map(
        (r) => `
      <tr class="clickable-row" onclick="selectInteractiveFilter('age_group', '${escapeHtml(r.age_group)}', true)">
        <td class="fw-semibold">${r.age_group}</td>
        <td>${formatNumber(r.Male)}</td>
        <td>${formatNumber(r.Female)}</td>
        <td>${formatNumber(r.Other)}</td>
        <td class="fw-bold text-primary">${formatNumber(r.Total)}</td>
      </tr>`
      )
      .join("");
  }
}

function renderDepartmentsPage(a, sym, filterOpts) {
  const d = a.departments;
  setText("deptTotal", formatNumber(a.kpis.total_departments));
  setText("deptMostVisited", d.most_visited);
  setText("deptLeastVisited", d.least_visited);
  setText("deptTopRevenue", d.highest_revenue);

  renderQuickSelectorPills("deptQuickPills", filterOpts ? filterOpts.departments : d.labels, "department", "All Departments");

  renderChart("deptPatientsBarChart", {
    type: "bar",
    data: {
      labels: d.labels,
      datasets: [{ label: "Admissions", data: d.patient_counts, backgroundColor: "#0284c7", borderRadius: 7 }],
    },
    options: attachChartClick(
      { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } },
      d.labels,
      "department"
    ),
  });

  renderChart("deptRevenueDoughnutChart", {
    type: "doughnut",
    data: {
      labels: d.labels,
      datasets: [{ data: d.revenues, backgroundColor: CHART_PALETTE }],
    },
    options: attachChartClick(
      { responsive: true, maintainAspectRatio: false, cutout: "62%", plugins: { legend: { position: "right" } } },
      d.labels,
      "department"
    ),
  });

  renderChart("deptPerformanceHorizontalChart", {
    type: "bar",
    data: {
      labels: d.labels,
      datasets: [
        { label: "Unique Patients", data: d.unique_patients, backgroundColor: "#0d9488", borderRadius: 5 },
        { label: "Total Admissions", data: d.patient_counts, backgroundColor: "#0284c7", borderRadius: 5 },
      ],
    },
    options: attachChartClick(
      {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        scales: { x: { beginAtZero: true } },
      },
      d.labels,
      "department"
    ),
  });

  const activeDept = getFilterState().department;
  const tbody = document.getElementById("deptTableBody");
  if (tbody) {
    tbody.innerHTML = d.summary.length
      ? d.summary
          .map(
            (r) => `
      <tr class="clickable-row ${activeDept === r.department ? "table-active-row" : ""}" onclick="selectInteractiveFilter('department', '${escapeHtml(r.department).replace(/'/g, "\\'")}', true)">
        <td class="fw-semibold">${escapeHtml(r.department)}</td>
        <td>${formatNumber(r.doctors)}</td>
        <td>${formatNumber(r.patients)}</td>
        <td>${formatNumber(r.admissions)}</td>
        <td class="fw-semibold text-teal">${formatCurrency(r.revenue, sym)}</td>
        <td>${formatCurrency(r.avg_billing, sym)}</td>
        <td>${r.avg_los} days</td>
      </tr>`
          )
          .join("")
      : `<tr><td colspan="7" class="text-center text-muted py-4">No department records match the active filters.</td></tr>`;
  }
}

function renderDoctorsPage(a, sym, filterOpts) {
  const doc = a.doctors;
  setText("docTotal", formatNumber(a.kpis.total_doctors));
  setText("docMostVisited", doc.most_visited);
  setText("docTopRevenue", doc.top_revenue);
  const avgPerDoc = a.kpis.total_doctors ? Math.round(a.kpis.total_admissions / a.kpis.total_doctors) : 0;
  setText("docAvgPatients", formatNumber(avgPerDoc));

  renderQuickSelectorPills("doctorQuickPills", filterOpts ? filterOpts.doctors : doc.labels, "doctor", "All Doctors");

  renderChart("docPatientsBarChart", {
    type: "bar",
    data: {
      labels: doc.labels,
      datasets: [{ label: "Patient Admissions", data: doc.patient_counts, backgroundColor: "#0284c7", borderRadius: 6 }],
    },
    options: attachChartClick(
      {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: { x: { beginAtZero: true } },
      },
      doc.labels,
      "doctor"
    ),
  });

  renderChart("docRevenueBarChart", {
    type: "bar",
    data: {
      labels: doc.labels,
      datasets: [{ label: `Revenue (${sym})`, data: doc.revenues, backgroundColor: "#0d9488", borderRadius: 6 }],
    },
    options: attachChartClick(
      {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: { x: { beginAtZero: true } },
      },
      doc.labels,
      "doctor"
    ),
  });

  renderChart("docDeptDistChart", {
    type: "doughnut",
    data: {
      labels: doc.dept_doctor_labels,
      datasets: [{ data: doc.dept_doctor_counts, backgroundColor: CHART_PALETTE }],
    },
    options: attachChartClick(
      { responsive: true, maintainAspectRatio: false, cutout: "58%", plugins: { legend: { position: "right" } } },
      doc.dept_doctor_labels,
      "department"
    ),
  });

  const activeDoc = getFilterState().doctor;
  const tbody = document.getElementById("docTableBody");
  if (tbody) {
    tbody.innerHTML = doc.summary.length
      ? doc.summary
          .map(
            (r) => `
      <tr class="clickable-row ${activeDoc === r.doctor ? "table-active-row" : ""}" onclick="selectInteractiveFilter('doctor', '${escapeHtml(r.doctor).replace(/'/g, "\\'")}', true)">
        <td class="fw-semibold">${escapeHtml(r.doctor)}</td>
        <td><span class="badge bg-primary-subtle text-primary-emphasis">${escapeHtml(r.department)}</span></td>
        <td class="text-muted small">${escapeHtml(r.specialization)}</td>
        <td>${formatNumber(r.patients)}</td>
        <td>${formatNumber(r.admissions)}</td>
        <td class="fw-semibold">${formatCurrency(r.revenue, sym)}</td>
        <td>${r.avg_los} days</td>
      </tr>`
          )
          .join("")
      : `<tr><td colspan="7" class="text-center text-muted py-4">No doctor records match the active filters.</td></tr>`;
  }
}

function renderRevenuePage(a, sym) {
  const r = a.revenue;
  const k = a.kpis;
  setText("revTotal", formatCurrency(k.total_revenue, sym));
  setText("revAvgBilling", formatCurrency(k.avg_billing, sym));
  setText("revHighMonth", `${r.highest_month} (${formatCurrency(r.highest_month_val, sym)})`);
  setText("revLowMonth", `${r.lowest_month} (${formatCurrency(r.lowest_month_val, sym)})`);

  renderChart("revMonthlyLineChart", {
    type: "line",
    data: {
      labels: r.monthly_labels,
      datasets: [
        {
          label: `Monthly Revenue (${sym})`,
          data: r.monthly_values,
          borderColor: "#0284c7",
          backgroundColor: "rgba(2, 132, 199, 0.14)",
          fill: true,
          tension: 0.3,
          pointRadius: 5,
          pointHoverRadius: 7,
        },
      ],
    },
    options: attachChartClick(
      { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true } } },
      r.monthly_labels,
      "month"
    ),
  });

  renderChart("revDeptBarChart", {
    type: "bar",
    data: {
      labels: r.dept_labels,
      datasets: [{ label: `Revenue (${sym})`, data: r.dept_values, backgroundColor: "#0d9488", borderRadius: 7 }],
    },
    options: attachChartClick(
      { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } },
      r.dept_labels,
      "department"
    ),
  });

  renderChart("revDistPieChart", {
    type: "pie",
    data: {
      labels: r.dept_labels,
      datasets: [{ data: r.dept_values, backgroundColor: CHART_PALETTE }],
    },
    options: attachChartClick(
      { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "right" } } },
      r.dept_labels,
      "department"
    ),
  });
}

function renderAdmissionsPage(a, sym) {
  const k = a.kpis;
  const adm = a.admissions;
  setText("admTotal", formatNumber(k.total_admissions));
  setText("admDischarges", formatNumber(k.total_discharges));
  setText("admActive", formatNumber(k.active_inpatients));
  setText("admAvgLos", `${k.avg_los} days`);

  renderChart("admVsDiscLineChart", {
    type: "line",
    data: {
      labels: adm.monthly_labels,
      datasets: [
        {
          label: "Monthly Admissions",
          data: adm.monthly_admissions,
          borderColor: "#0284c7",
          backgroundColor: "rgba(2, 132, 199, 0.12)",
          fill: false,
          tension: 0.28,
        },
        {
          label: "Monthly Discharges",
          data: adm.monthly_discharges,
          borderColor: "#0d9488",
          backgroundColor: "rgba(13, 148, 136, 0.12)",
          fill: false,
          tension: 0.28,
        },
      ],
    },
    options: attachChartClick(
      { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true } } },
      adm.monthly_labels,
      "month"
    ),
  });

  renderChart("admTrendsBarChart", {
    type: "bar",
    data: {
      labels: adm.monthly_labels,
      datasets: [{ label: "Admissions", data: adm.monthly_admissions, backgroundColor: "#0f3d5e", borderRadius: 6 }],
    },
    options: attachChartClick(
      { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } },
      adm.monthly_labels,
      "month"
    ),
  });

  renderChart("admLosDistChart", {
    type: "doughnut",
    data: {
      labels: adm.los_labels,
      datasets: [{ data: adm.los_counts, backgroundColor: ["#14b8a6", "#0284c7", "#0f3d5e", "#f59e0b"] }],
    },
    options: { responsive: true, maintainAspectRatio: false, cutout: "58%", plugins: { legend: { position: "bottom" } } },
  });

  const tbody = document.getElementById("recentAdmissionsBody");
  if (tbody) {
    tbody.innerHTML = adm.recent_records.length
      ? adm.recent_records
          .map(
            (r) => `
      <tr>
        <td><code>${escapeHtml(r.patient_id)}</code></td>
        <td class="fw-semibold">${escapeHtml(r.patient_name)}</td>
        <td>${escapeHtml(r.department)}</td>
        <td>${escapeHtml(r.doctor)}</td>
        <td>${escapeHtml(r.diagnosis)}</td>
        <td>${escapeHtml(r.admission_date)}</td>
        <td>${escapeHtml(r.discharge_date)}</td>
        <td>${r.los} d</td>
        <td>${formatCurrency(r.billing_amount, sym)}</td>
        <td><span class="badge ${r.status === "Admitted" ? "bg-warning-subtle text-warning-emphasis" : "bg-success-subtle text-success-emphasis"}">${r.status}</span></td>
      </tr>`
          )
          .join("")
      : `<tr><td colspan="10" class="text-center text-muted py-4">No admission records match the active filters.</td></tr>`;
  }
}

function renderDiseasesPage(a, sym, filterOpts) {
  const dis = a.diseases;
  setText("disDistinct", formatNumber(dis.labels.length));
  setText("disMostCommon", dis.most_common);
  setText("disHighestRev", dis.highest_revenue);
  const topAvg = dis.summary.length ? dis.summary[0].avg_billing : 0;
  setText("disTopAvgBill", formatCurrency(topAvg, sym));

  renderQuickSelectorPills("diseaseQuickPills", filterOpts ? filterOpts.diseases : dis.labels, "disease", "All Diseases");

  renderChart("disCommonBarChart", {
    type: "bar",
    data: {
      labels: dis.labels,
      datasets: [{ label: "Cases", data: dis.patient_counts, backgroundColor: "#0284c7", borderRadius: 7 }],
    },
    options: attachChartClick(
      { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } },
      dis.labels,
      "disease"
    ),
  });

  renderChart("disDistPieChart", {
    type: "pie",
    data: {
      labels: dis.labels,
      datasets: [{ data: dis.patient_counts, backgroundColor: CHART_PALETTE }],
    },
    options: attachChartClick(
      { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "right" } } },
      dis.labels,
      "disease"
    ),
  });

  const activeDis = getFilterState().disease;
  const tbody = document.getElementById("diseaseTableBody");
  if (tbody) {
    tbody.innerHTML = dis.summary.length
      ? dis.summary
          .map(
            (r) => `
      <tr class="clickable-row ${activeDis === r.diagnosis ? "table-active-row" : ""}" onclick="selectInteractiveFilter('disease', '${escapeHtml(r.diagnosis).replace(/'/g, "\\'")}', true)">
        <td class="fw-semibold">${escapeHtml(r.diagnosis)}</td>
        <td><span class="badge bg-info-subtle text-primary-emphasis">${escapeHtml(r.top_department)}</span></td>
        <td>${formatNumber(r.patients)}</td>
        <td>${formatNumber(r.admissions)}</td>
        <td class="fw-semibold">${formatCurrency(r.revenue, sym)}</td>
        <td>${formatCurrency(r.avg_billing, sym)}</td>
        <td>${r.avg_los} days</td>
      </tr>`
          )
          .join("")
      : `<tr><td colspan="7" class="text-center text-muted py-4">No disease records match the active filters.</td></tr>`;
  }
}

function renderBedOccupancyPage(a) {
  const bed = a.bed_occupancy;
  setText("bedTotal", formatNumber(bed.total_beds));
  setText("bedOccupied", formatNumber(bed.occupied_beds));
  setText("bedAvailable", formatNumber(bed.available_beds));
  setText("bedRate", `${bed.occupancy_rate}%`);

  renderChart("bedOccupancyDoughnutChart", {
    type: "doughnut",
    data: {
      labels: ["Occupied Beds", "Available Beds"],
      datasets: [
        {
          data: [bed.occupied_beds, bed.available_beds],
          backgroundColor: ["#0284c7", "#14b8a6"],
          borderWidth: 0,
        },
      ],
    },
    options: { responsive: true, maintainAspectRatio: false, cutout: "68%", plugins: { legend: { position: "bottom" } } },
  });

  renderChart("bedDeptBarChart", {
    type: "bar",
    data: {
      labels: bed.dept_labels,
      datasets: [{ label: "Occupied Beds", data: bed.dept_occupied, backgroundColor: "#0f3d5e", borderRadius: 6 }],
    },
    options: attachChartClick(
      { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } },
      bed.dept_labels,
      "department"
    ),
  });

  const tbody = document.getElementById("activeBedsTableBody");
  if (tbody) {
    if (!bed.active_beds.length) {
      tbody.innerHTML = `<tr><td colspan="7" class="text-center text-muted py-4">No currently occupied beds match the active filters.</td></tr>`;
    } else {
      tbody.innerHTML = bed.active_beds
        .map(
          (r) => `
        <tr>
          <td><span class="badge bg-primary">${escapeHtml(r.bed_number)}</span></td>
          <td><code>${escapeHtml(r.patient_id)}</code></td>
          <td class="fw-semibold">${escapeHtml(r.patient_name)}</td>
          <td>${escapeHtml(r.department)}</td>
          <td>${escapeHtml(r.doctor)}</td>
          <td>${escapeHtml(r.diagnosis)}</td>
          <td>${escapeHtml(r.admission_date)} &rarr; ${escapeHtml(r.expected_discharge)}</td>
        </tr>`
        )
        .join("");
    }
  }
}

function renderReportsPreview(a, sym) {
  const k = a.kpis;
  setText("repTotalPatients", formatNumber(k.total_patients));
  setText("repTotalAdmissions", formatNumber(k.total_admissions));
  setText("repTotalRevenue", formatCurrency(k.total_revenue, sym));
  setText("repAvgLos", `${k.avg_los} days`);
  renderInsightsGrid(a.insights, "repInsightsContainer");
}

/* ==================== INITIALIZATION ==================== */
document.addEventListener("DOMContentLoaded", () => {
  const sidebarToggle = document.getElementById("sidebarToggleBtn");
  const sidebar = document.getElementById("appSidebar");
  if (sidebarToggle && sidebar) {
    sidebarToggle.addEventListener("click", () => sidebar.classList.toggle("show"));
  }

  const applyBtn = document.getElementById("btnApplyFilters");
  const resetBtn = document.getElementById("btnResetFilters");
  const clearSelBtn = document.getElementById("btnClearSelection");
  const bdClearBtn = document.getElementById("btnBdClearSelection");
  const bdResetBtn = document.getElementById("btnBdResetFilters");

  if (applyBtn) applyBtn.addEventListener("click", () => { bdState.page = 1; loadAnalyticsData(); });
  if (resetBtn) resetBtn.addEventListener("click", resetFilters);
  if (clearSelBtn) clearSelBtn.addEventListener("click", clearSelectionOnly);
  if (bdClearBtn) bdClearBtn.addEventListener("click", clearSelectionOnly);
  if (bdResetBtn) bdResetBtn.addEventListener("click", resetFilters);

  // Instant update when any filter dropdown or date changes
  ["start_date", "end_date", "gender", "department", "doctor", "disease", "age_group"].forEach((k) => {
    const el = document.getElementById(`filter_${k}`);
    if (el) {
      el.addEventListener("change", () => {
        bdState.page = 1;
        loadAnalyticsData();
      });
    }
  });

  // Reusable breakdown table controls
  const bdSearch = document.getElementById("bdTableSearch");
  let bdSearchTimer = null;
  if (bdSearch) {
    bdSearch.addEventListener("input", (e) => {
      clearTimeout(bdSearchTimer);
      bdSearchTimer = setTimeout(() => {
        bdState.search = e.target.value.trim();
        bdState.page = 1;
        loadPatientBreakdown();
      }, 250);
    });
  }

  const bdViewMode = document.getElementById("bdViewModeSelect");
  if (bdViewMode) {
    bdViewMode.addEventListener("change", (e) => {
      bdState.view_mode = e.target.value;
      bdState.page = 1;
      loadPatientBreakdown();
    });
  }

  const bdPerPage = document.getElementById("bdPerPageSelect");
  if (bdPerPage) {
    bdPerPage.addEventListener("change", (e) => {
      bdState.per_page = Number(e.target.value) || 15;
      bdState.page = 1;
      loadPatientBreakdown();
    });
  }

  document.querySelectorAll("#bdPatientTable th.sortable-col").forEach((th) => {
    th.addEventListener("click", () => {
      const col = th.dataset.sort;
      if (!col) return;
      if (bdState.sort_by === col) {
        bdState.sort_dir = bdState.sort_dir === "asc" ? "desc" : "asc";
      } else {
        bdState.sort_by = col;
        bdState.sort_dir = "asc";
      }
      bdState.page = 1;
      loadPatientBreakdown();
    });
  });

  const page = document.body.dataset.page;
  const analyticsPages = [
    "dashboard",
    "patients",
    "departments",
    "doctors",
    "revenue",
    "admissions",
    "diseases",
    "bed_occupancy",
    "reports",
  ];
  if (analyticsPages.includes(page)) {
    loadAnalyticsData();
  }

  ["btnExportPdf", "btnExportExcel", "btnExportCsv", "bdExportCsvBtn"].forEach((id) => {
    const btn = document.getElementById(id);
    if (btn) {
      btn.addEventListener("click", (e) => {
        if (latestDashboardData && latestDashboardData.analytics && latestDashboardData.analytics.empty) {
          e.preventDefault();
          showToast("Cannot export report: 0 records match the current filters.", "warning");
        }
      });
    }
  });
});
