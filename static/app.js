const text = {
  en: {
    subtitle: "Biomedical equipment maintenance", logout: "Sign out", welcome: "Hospital Biomedical CMMS",
    login_hint: "Sign in with your hospital account.", username: "Username", password: "Password", sign_in: "Sign in",
    dashboard: "Maintenance dashboard", advisory_notice: "Maintenance suggestions are advisory only—not clinical decisions.",
    assets: "Equipment", work_orders: "Work orders", inventory: "Spare parts", qr_labels: "QR labels & print station", reports: "Reports",
    footer: "Biomedical maintenance support only. Not a clinical record or decision-support system.",
    asset_tag: "Asset tag", equipment_name: "Equipment name", category: "Category", department: "Department",
    risk: "Risk level", pm_days: "PM interval (days)", add_equipment: "Register equipment", save: "Save",
    tag: "Tag", equipment: "Equipment", location: "Location", next_pm: "Recommendations", due: "PM due",
    kind: "Type", priority: "Priority", description: "Description", create_order: "Create work order",
    asset: "Equipment", status: "Status", open: "Open", in_progress: "In progress", completed: "Completed",
    downtime: "Downtime (minutes)", update: "Update", sku: "SKU", part_name: "Part name",
    quantity: "Quantity on hand", minimum: "Minimum quantity", add_part: "Add spare part",
    low_stock: "Low stock", total_orders: "Total work orders", done_orders: "Completed orders",
    downtime_total: "Recorded downtime (minutes)", login_failed: "Sign in failed. Check your credentials.",
    forbidden: "This account cannot access that section.", empty: "No records yet.", language: "العربية",
    previous_page: "Previous", next_page: "Next", showing_records: "Showing",
    preventive: "Preventive", corrective: "Corrective", low: "Low", medium: "Medium", high: "High", urgent: "Urgent", cancelled: "Cancelled",
    manufacturer: "Manufacturer", model: "Model", serial: "Serial number", location: "Location",
    adjust: "Adjust", delta: "Quantity change (+/-)", parts_used: "Parts used",
    users: "Users & audit", new_user: "Create staff account", role: "Role", create_user: "Create account", audit_log: "Audit log",
    downtime_by_asset: "Downtime by equipment",
    action: "Action", entity: "Entity", id: "ID", utc: "UTC",
    add_part_row: "Add another part", remove_part: "Remove",
    invalid_part_quantity: "Choose a positive whole-number quantity for each selected part.",
    administrator: "Administrator", biomedical_engineer: "Biomedical engineer", technician: "Technician", department_head: "Department head",
    last_maintenance: "Last maintenance", founder: "System administrator", portfolio: "Administration overview", total_assets: "Registered equipment", active_assets: "Active equipment", open_orders: "Open work orders", overdue_pm: "Overdue maintenance", staff_accounts: "Staff accounts", low_stock_items: "Low-stock items", recent_activity: "Recent activity", role_distribution: "Accounts by role", account_count: "Accounts", system_scope: "Operational and administrative overview of this installation", quick_access: "Quick access", data_notice: "Live data from this installation. MediCore stores biomedical maintenance records only; do not enter patient or clinical data.", no_activity: "No recent activity.", system_boundary: "MediCore CMMS manages biomedical equipment maintenance only. It is not an HIS or clinical system.", activity_user: "User", activity_action: "Action", activity_target: "Record", activity_time: "Time", view_equipment: "View equipment", view_orders: "View work orders", view_reports: "View reports", view_staff: "Manage staff accounts", status_ok: "Live data loaded", risk_analysis: "Equipment risk indicators", assess_risk: "Assess maintenance risk", risk_score: "Indicator score", risk_band: "Risk band", risk_limited: "Limited data", risk_method: "Rule-based indicator—not a failure probability.", scan_asset: "Scan QR / barcode", start_camera_scan: "Start camera scanner", stop_camera_scan: "Stop scanner", asset_code: "Asset tag or QR URL", find_asset: "Find equipment", scanner_hint: "Camera scanning needs HTTPS (or localhost) and browser support. Manual lookup is always available.", scanner_unsupported: "Camera scanning is unavailable here. Use manual lookup below.", scanner_waiting: "Point the camera at an equipment QR code or barcode.", scanner_not_found: "No matching equipment is available to this account. Check the code or department access.", scanner_found: "Equipment found", scanner_error: "Could not start the camera. Check browser permission and connection security.", scanner_searching: "Searching for equipment..."
  },
  ar: {
    subtitle: "صيانة الأجهزة الطبية الحيوية", logout: "تسجيل الخروج", welcome: "نظام إدارة صيانة الأجهزة الطبية",
    login_hint: "سجّل الدخول باستخدام حساب المستشفى.", username: "اسم المستخدم", password: "كلمة المرور", sign_in: "تسجيل الدخول",
    dashboard: "لوحة الصيانة", advisory_notice: "توصيات الصيانة إرشادية فقط وليست قرارات سريرية.",
    assets: "الأجهزة", work_orders: "أوامر العمل", inventory: "قطع الغيار", qr_labels: "ملصقات QR ومحطة الطباعة", reports: "التقارير",
    footer: "دعم صيانة الأجهزة الطبية فقط. ليس سجلاً طبياً أو نظاماً لاتخاذ القرارات السريرية.",
    asset_tag: "رقم الأصل", equipment_name: "اسم الجهاز", category: "الفئة", department: "القسم",
    risk: "مستوى الخطورة", pm_days: "فترة الصيانة الوقائية (أيام)", add_equipment: "تسجيل جهاز", save: "حفظ",
    tag: "الرقم", equipment: "الجهاز", location: "الموقع", next_pm: "التوصيات", due: "الصيانة مستحقة",
    kind: "النوع", priority: "الأولوية", description: "الوصف", create_order: "إنشاء أمر عمل",
    asset: "الجهاز", status: "الحالة", open: "مفتوح", in_progress: "قيد التنفيذ", completed: "مكتمل",
    downtime: "التوقف (دقائق)", update: "تحديث", sku: "رمز القطعة", part_name: "اسم القطعة",
    quantity: "الكمية المتوفرة", minimum: "الحد الأدنى", add_part: "إضافة قطعة غيار",
    low_stock: "مخزون منخفض", total_orders: "إجمالي أوامر العمل", done_orders: "الأوامر المكتملة",
    downtime_total: "إجمالي التوقف المسجل (دقائق)", login_failed: "تعذر تسجيل الدخول. تحقق من بيانات الاعتماد.",
    forbidden: "هذا الحساب غير مخوّل للوصول إلى هذا القسم.", empty: "لا توجد سجلات بعد.", language: "English",
    previous_page: "السابق", next_page: "التالي", showing_records: "عرض",
    preventive: "وقائية", corrective: "تصحيحية", low: "منخفضة", medium: "متوسطة", high: "عالية", urgent: "عاجلة", cancelled: "ملغى",
    manufacturer: "الشركة المصنعة", model: "الطراز", serial: "الرقم التسلسلي", location: "الموقع",
    adjust: "تعديل", delta: "تغيير الكمية (+/-)", parts_used: "قطع مستخدمة",
    users: "المستخدمون والتدقيق", new_user: "إنشاء حساب موظف", role: "الدور", create_user: "إنشاء حساب", audit_log: "سجل التدقيق",
    downtime_by_asset: "التوقف حسب الجهاز",
    action: "الإجراء", entity: "الكيان", id: "المعرّف", utc: "التوقيت العالمي",
    add_part_row: "إضافة قطعة أخرى", remove_part: "إزالة",
    invalid_part_quantity: "أدخل كمية صحيحة موجبة لكل قطعة محددة.",
    administrator: "مسؤول النظام", biomedical_engineer: "مهندس أجهزة طبية", technician: "فني", department_head: "رئيس القسم",
    last_maintenance: "آخر صيانة", founder: "مسؤول النظام", portfolio: "لوحة إدارة النظام", total_assets: "إجمالي الأجهزة المسجلة", active_assets: "الأجهزة النشطة", open_orders: "أوامر العمل المفتوحة", overdue_pm: "الصيانة المتأخرة", staff_accounts: "حسابات الموظفين", low_stock_items: "الأصناف منخفضة المخزون", recent_activity: "النشاط الأخير", role_distribution: "الحسابات حسب الصلاحية", account_count: "عدد الحسابات", system_scope: "متابعة تشغيل وإدارة هذه النسخة من النظام", quick_access: "الوصول السريع", data_notice: "بيانات مباشرة من هذه النسخة. يخزن MediCore سجلات صيانة الأجهزة الطبية فقط؛ لا تدخل بيانات المرضى أو البيانات السريرية.", no_activity: "لا يوجد نشاط حديث.", system_boundary: "يدير MediCore CMMS صيانة الأجهزة الطبية فقط، وليس نظام معلومات مستشفى أو نظاماً سريرياً.", activity_user: "المستخدم", activity_action: "الإجراء", activity_target: "السجل", activity_time: "الوقت", view_equipment: "عرض الأجهزة", view_orders: "عرض أوامر العمل", view_reports: "عرض التقارير", view_staff: "إدارة حسابات الموظفين", status_ok: "تم تحميل البيانات مباشرة", risk_analysis: "مؤشرات مخاطر الأجهزة", assess_risk: "تحليل مخاطر الصيانة", risk_score: "درجة المؤشر", risk_band: "مستوى الخطورة", risk_limited: "بيانات محدودة", risk_method: "مؤشر قائم على قواعد وليس احتمالاً للعطل.", scan_asset: "مسح QR أو الباركود", start_camera_scan: "تشغيل ماسح الكاميرا", stop_camera_scan: "إيقاف المسح", asset_code: "رقم الأصل أو رابط QR", find_asset: "البحث عن الجهاز", scanner_hint: "يتطلب المسح بالكاميرا اتصال HTTPS (أو localhost) ومتصفحاً يدعم الميزة. يتوفر الإدخال اليدوي دائماً.", scanner_unsupported: "المسح بالكاميرا غير متاح في هذا المتصفح أو الاتصال. استخدم الإدخال اليدوي أدناه.", scanner_waiting: "وجّه الكاميرا نحو ملصق QR أو الباركود الخاص بالجهاز.", scanner_not_found: "لم يُعثر على جهاز متاح لهذا الحساب. تحقق من الرمز أو صلاحية القسم.", scanner_found: "تم العثور على الجهاز", scanner_error: "تعذر تشغيل الكاميرا. تحقق من الإذن وأمان الاتصال.", scanner_searching: "جارٍ البحث عن الجهاز..."
  }
};

let locale = localStorage.getItem("cmms-locale") === "ar" ? "ar" : "en";
let csrfToken = "";
let user = null;
let currentTab = "assets";
const PAGE_SIZE = 50;
const pageOffsets = {};
let assetScanStream = null;
let assetScanTimer = null;
let assetScanActive = false;
let assetScanDetector = null;
const $ = (selector) => document.querySelector(selector);
const t = (key) => text[locale][key] || key;

function applyLocale() {
  document.documentElement.lang = locale;
  document.documentElement.dir = locale === "ar" ? "rtl" : "ltr";
  document.querySelectorAll("[data-i18n]").forEach((node) => { node.textContent = t(node.dataset.i18n); });
  $("#language").textContent = t("language");
}

async function request(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (options.method && options.method !== "GET") headers["X-CSRF-Token"] = csrfToken;
  const response = await fetch(path, { ...options, headers });
  const body = await response.json();
  if (!response.ok) throw Object.assign(new Error(body.error || "Request failed"), { status: response.status });
  return body;
}

async function requestAllPages(path, key) {
  const items = [];
  let offset = 0;
  while (true) {
    const page = await request(`${path}?limit=${PAGE_SIZE}&offset=${offset}`);
    items.push(...page[key]);
    if (!page.pagination.has_more) return items;
    offset += page.pagination.limit;
  }
}

function paginationControls(listKey, pagination) {
  if (!pagination || (pagination.total <= pagination.limit && pagination.offset === 0)) return "";
  const first = pagination.total === 0 ? 0 : pagination.offset + 1;
  const last = Math.min(pagination.offset + pagination.limit, pagination.total);
  return `<nav class="pagination" aria-label="${t("showing_records")}">
    <span>${t("showing_records")} ${first}–${last} / ${pagination.total}</span>
    <button type="button" class="secondary" data-page-list="${listKey}" data-page-action="previous" ${pagination.offset === 0 ? "disabled" : ""}>${t("previous_page")}</button>
    <button type="button" class="secondary" data-page-list="${listKey}" data-page-action="next" ${pagination.has_more ? "" : "disabled"}>${t("next_page")}</button>
  </nav>`;
}

function bindPagination(view) {
  view.querySelectorAll("[data-page-list]").forEach((button) => {
    button.addEventListener("click", async () => {
      const listKey = button.dataset.pageList;
      const offset = pageOffsets[listKey] || 0;
      pageOffsets[listKey] = Math.max(0, offset + (button.dataset.pageAction === "next" ? PAGE_SIZE : -PAGE_SIZE));
      await loadTab(currentTab);
    });
  });
}

function showMessage(message, error = false) {
  $("#message").textContent = message;
  $("#message").className = error ? "error" : "";
}

function field(name, label, type = "text", required = true) {
  return `<label>${label}<input name="${name}" type="${type}" ${required ? "required" : ""}></label>`;
}

function selectField(name, label, options) {
  return `<label>${label}<select name="${escapeHtml(name)}">${options.map(([value, title]) => `<option value="${escapeHtml(String(value))}">${escapeHtml(String(title))}</option>`).join("")}</select></label>`;
}

function extractAssetTag(rawValue) {
  const value = String(rawValue || "").trim();
  if (!value) return "";
  try {
    const parsed = new URL(value, window.location.href);
    const tag = parsed.searchParams.get("asset_tag");
    if (tag) return tag.trim();
    if (/^https?:\/\//i.test(value)) return "";
  } catch (_) {
    // Non-URL barcode values are treated as raw asset tags.
  }
  if (value.startsWith("?")) {
    const tag = new URLSearchParams(value.slice(1)).get("asset_tag");
    if (tag) return tag.trim();
  }
  return value;
}

function setAssetScanStatus(message, isError = false) {
  const status = $("#asset-scan-status");
  if (!status) return;
  status.textContent = message;
  status.className = isError ? "hint error" : "hint";
}

async function lookupAssetCode(rawValue) {
  const tag = extractAssetTag(rawValue);
  const output = $("#asset-scan-result");
  if (!output) return;
  output.className = "scan-result";
  output.textContent = tag ? t("scanner_searching") : t("scanner_not_found");
  if (!tag) return;
  try {
    const assets = await requestAllPages("/api/assets", "assets");
    const asset = assets.find((item) => String(item.asset_tag || "").toLowerCase() === tag.toLowerCase());
    if (!asset) {
      output.className = "notice";
      output.textContent = t("scanner_not_found");
      return;
    }
    output.innerHTML = `<strong>${escapeHtml(t("scanner_found"))}</strong><p>${escapeHtml(asset.asset_tag)} — ${escapeHtml(asset.name)}</p><span>${escapeHtml(asset.department || "—")} · ${escapeHtml(asset.location || "—")}</span>`;
  } catch (error) {
    output.className = "notice";
    output.textContent = error.message || t("scanner_error");
  }
}

function stopAssetScanner(statusMessage = "") {
  assetScanActive = false;
  if (assetScanTimer !== null) window.clearTimeout(assetScanTimer);
  assetScanTimer = null;
  if (assetScanStream) assetScanStream.getTracks().forEach((track) => track.stop());
  assetScanStream = null;
  assetScanDetector = null;
  const video = $("#asset-scan-video");
  if (video) {
    video.pause();
    video.srcObject = null;
    video.hidden = true;
  }
  const startButton = $("[data-start-asset-scanner]");
  const stopButton = $("[data-stop-asset-scanner]");
  if (startButton) startButton.disabled = false;
  if (stopButton) stopButton.hidden = true;
  if (statusMessage) setAssetScanStatus(statusMessage);
}

async function startAssetScanner() {
  const video = $("#asset-scan-video");
  const startButton = $("[data-start-asset-scanner]");
  const stopButton = $("[data-stop-asset-scanner]");
  if (!video || !startButton) return;
  if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia || typeof window.BarcodeDetector !== "function") {
    setAssetScanStatus(t("scanner_unsupported"), true);
    return;
  }
  startButton.disabled = true;
  try {
    let formats = ["qr_code"];
    if (typeof window.BarcodeDetector.getSupportedFormats === "function") {
      const supported = await window.BarcodeDetector.getSupportedFormats();
      formats = ["qr_code", "code_128", "code_39", "code_93", "ean_13", "ean_8", "upc_a", "upc_e", "itf", "codabar"]
        .filter((format) => supported.includes(format));
    }
    if (!formats.length) {
      setAssetScanStatus(t("scanner_unsupported"), true);
      return;
    }
    assetScanDetector = new window.BarcodeDetector({ formats });
    assetScanStream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: { ideal: "environment" } },
      audio: false
    });
    video.srcObject = assetScanStream;
    video.hidden = false;
    await video.play();
    assetScanActive = true;
    stopButton.hidden = false;
    setAssetScanStatus(t("scanner_waiting"));

    const detectFrame = async () => {
      if (!assetScanActive) return;
      try {
        const detected = await assetScanDetector.detect(video);
        const match = detected.find((item) => item.rawValue);
        if (match) {
          const rawValue = match.rawValue;
          const input = $("#asset-lookup-form input[name='asset_code']");
          if (input) input.value = rawValue;
          stopAssetScanner(t("scanner_found"));
          await lookupAssetCode(rawValue);
          return;
        }
      } catch (_) {
        stopAssetScanner(t("scanner_error"));
        return;
      }
      assetScanTimer = window.setTimeout(detectFrame, 250);
    };
    detectFrame();
  } catch (_) {
    stopAssetScanner(t("scanner_error"));
  } finally {
    if (!assetScanActive) startButton.disabled = false;
  }
}


async function loadTab(tab = currentTab) {
  stopAssetScanner();
  currentTab = tab;
  document.querySelectorAll(".tabs button").forEach((button) => button.classList.toggle("active", button.dataset.tab === tab));
  const view = $("#view");
  try {
    if (tab === "founder") {
      if (!user || user.role !== "administrator") { showMessage(t("forbidden"), true); view.textContent = t("forbidden"); return; }
      const [assets, orders, parts, reportResponse, users, auditResponse] = await Promise.all([
        requestAllPages("/api/assets", "assets"), requestAllPages("/api/work-orders", "work_orders"),
        requestAllPages("/api/parts", "parts"), request("/api/reports"), requestAllPages("/api/users", "users"),
        request("/api/audit?limit=8&offset=0")
      ]);
      const events = auditResponse.events || [];
      const recommendations = await request("/api/recommendations").catch(() => ({ recommendations: [] }));
      const overdue = (recommendations.recommendations || []).filter((item) => item.status === "overdue").length;
      const openOrders = orders.filter((item) => ["open", "in_progress"].includes(item.status)).length;
      const lowStock = parts.filter((item) => Number(item.quantity_on_hand) <= Number(item.minimum_quantity)).length;
      const activeAssets = assets.filter((item) => Number(item.active) === 1).length;
      const metrics = [[t("total_assets"), assets.length, "assets"], [t("active_assets"), activeAssets, "assets"], [t("open_orders"), openOrders, "work-orders"], [t("overdue_pm"), overdue, "assets"], [t("low_stock_items"), lowStock, "parts"], [t("staff_accounts"), users.length, "users"], [t("total_orders"), reportResponse.summary?.work_orders ?? orders.length, "reports"]];
      const roleRows = ["administrator", "biomedical_engineer", "technician", "department_head"].map((role) => [t(role), users.filter((item) => item.role === role).length]);
      const activityRows = events.slice(0, 8).map((event) => [event.actor || "—", event.action, event.entity, event.created_at]);
      view.innerHTML = `<div class="founder-heading"><div><p class="eyebrow">MEDICORE · ${t("founder")}</p><h2>${t("portfolio")}</h2><p>${t("system_scope")}</p></div><span class="live-indicator">${t("status_ok")}</span></div><p class="founder-notice">${t("data_notice")}</p><div class="founder-metrics">${metrics.map(([label, value, target]) => `<button type="button" class="founder-metric" data-open-tab="${target}"><span>${escapeHtml(label)}</span><strong>${Number(value) || 0}</strong><small>${t("quick_access")} →</small></button>`).join("")}</div><div class="founder-columns"><section class="founder-section"><h3>${t("recent_activity")}</h3>${activityRows.length ? table([t("activity_user"), t("activity_action"), t("activity_target"), t("activity_time")], activityRows) : `<p>${t("no_activity")}</p>`}</section><section class="founder-section"><h3>${t("quick_access")}</h3><div class="founder-links"><button type="button" data-open-tab="assets">${t("view_equipment")}</button><button type="button" data-open-tab="work-orders">${t("view_orders")}</button><button type="button" data-open-tab="reports">${t("view_reports")}</button><button type="button" data-open-tab="users">${t("view_staff")}</button></div><p class="founder-boundary">${t("system_boundary")}</p></section></div>`;
      view.insertAdjacentHTML("beforeend", '<section class="founder-section admin-role-section"><h3>' + t("role_distribution") + '</h3>' + table([t("role"), t("account_count")], roleRows) + '</section>');
      view.querySelectorAll("[data-open-tab]").forEach((button) => button.addEventListener("click", () => loadTab(button.dataset.openTab)));
    } else if (tab === "assets") {
      const [assetResponse, recommendationResponse] = await Promise.all([
        request(`/api/assets?limit=${PAGE_SIZE}&offset=${pageOffsets.assets || 0}`),
        user.role === "department_head" ? Promise.resolve({ recommendations: [] }) : request("/api/recommendations")
      ]);
      const { assets } = assetResponse;
      const { recommendations } = recommendationResponse;
      const scannedTag = new URLSearchParams(window.location.search).get("asset_tag");
      const scannedAsset = scannedTag ? assets.find((asset) => asset.asset_tag === scannedTag) : null;
      const scanNotice = !scannedTag ? "" : scannedAsset
        ? '<div class="scan-result"><strong">' + (locale === "ar" ? "تم العثور على الجهاز" : "Scanned equipment found") + '</strong><p>' +
          escapeHtml(scannedAsset.asset_tag + " — " + scannedAsset.name) + '</p><span>' +
          escapeHtml(scannedAsset.department + " · " + scannedAsset.location) + '</span></div>'
        : "";
      const assetForm = canWrite("assets") ? `<form id="asset-form" class="grid">${field("asset_tag", t("asset_tag"))}${field("name", t("equipment_name"))}${field("category", t("category"))}${field("department", t("department"))}
        ${field("manufacturer", t("manufacturer"), "text", false)}${field("model", t("model"), "text", false)}${field("serial_number", t("serial"), "text", false)}${field("location", t("location"), "text", false)}
        ${field("last_maintenance_date", t("last_maintenance"), "date", false)}${selectField("risk_level", t("risk"), [["low", t("low")], ["medium", t("medium")], ["high", t("high")]])}${field("pm_interval_days", t("pm_days"), "number")}
        <button type="submit">${t("add_equipment")}</button></form>` : "";
      view.innerHTML = `<div class="section-heading"><h2>${t("assets")}</h2></div>
        ${scanNotice}
        <section class="asset-scanner" aria-labelledby="asset-scanner-title">
          <h3 id="asset-scanner-title">${t("scan_asset")}</h3>
          <div class="scanner-controls">
            <button type="button" data-start-asset-scanner>${t("start_camera_scan")}</button>
            <button type="button" class="secondary" data-stop-asset-scanner hidden>${t("stop_camera_scan")}</button>
          </div>
          <video id="asset-scan-video" playsinline muted hidden></video>
          <p id="asset-scan-status" class="hint" role="status"></p>
          <form id="asset-lookup-form" class="grid">${field("asset_code", t("asset_code"))}<button type="submit">${t("find_asset")}</button></form>
          <div id="asset-scan-result" aria-live="polite"></div>
          <p class="hint">${t("scanner_hint")}</p>
        </section>
        ${assetForm}
        <h3>${t("equipment")}</h3>${table([t("tag"), t("equipment"), t("category"), t("department"), t("location"), t("risk")], assets.map((a) => [a.asset_tag, a.name, a.category, a.department, a.location, a.risk_level]))}
        ${paginationControls("assets", assetResponse.pagination)}
        ${user.role === "department_head" ? "" : `<h3>${t("next_pm")}</h3>${table([t("tag"), t("equipment"), t("due")], recommendations.map((r) => [r.asset_tag, r.name, `${r.due_date} (${r.status})`]))}`}
        ${user.role === "department_head" ? "" : `<h3>${t("risk_analysis")}</h3><div id="risk-assessments">${assets.filter((a) => a.active).map((a) => `<div class="risk-row"><span>${escapeHtml(a.asset_tag)} — ${escapeHtml(a.name)}</span><button type="button" class="secondary" data-risk-asset="${a.id}">${t("assess_risk")}</button><div id="risk-result-${a.id}" aria-live="polite"></div></div>`).join("")}</div>`}`;
      $("#asset-lookup-form")?.addEventListener("submit", async (event) => {
        event.preventDefault();
        stopAssetScanner();
        const code = new FormData(event.currentTarget).get("asset_code");
        await lookupAssetCode(code);
      });
      $("[data-start-asset-scanner]")?.addEventListener("click", startAssetScanner);
      $("[data-stop-asset-scanner]")?.addEventListener("click", () => stopAssetScanner());
      if (scannedTag) lookupAssetCode(scannedTag);
      $("#risk-assessments")?.addEventListener("click", async (event) => {
        const button = event.target.closest("[data-risk-asset]");
        if (!button) return;
        const assetId = button.dataset.riskAsset;
        const target = document.getElementById("risk-result-" + assetId);
        button.disabled = true;
        try {
          const result = await request("/api/ai/risk?asset_id=" + encodeURIComponent(assetId));
          const assessment = result.assessment;
          target.innerHTML = "<p><strong>" + t("risk_band") + ": " + escapeHtml(assessment.risk_band) + " · " + t("risk_score") + ": " + assessment.indicator_score + "/100</strong></p>" +
            "<p>" + t("risk_method") + " " + (assessment.data_sufficiency === "limited" ? t("risk_limited") : "") + "</p>" +
            "<ul>" + assessment.factors.map((factor) => "<li>" + escapeHtml(factor.detail) + "</li>").join("") + "</ul>" +
            "<small>" + assessment.limitations.map(escapeHtml).join(" ") + "</small>";
        } catch (error) {
          target.textContent = error.message;
        } finally {
          button.disabled = false;
        }
      });
      $("#asset-form")?.addEventListener("submit", async (event) => {
        event.preventDefault();
        const data = Object.fromEntries(new FormData(event.currentTarget));
        data.pm_interval_days = Number(data.pm_interval_days);
        try { await request("/api/assets", { method: "POST", body: JSON.stringify(data) }); pageOffsets.assets = 0; showMessage(t("save")); await loadTab("assets"); }
        catch (error) { showMessage(error.message, true); }
      });
    } else if (tab === "work-orders") {
      const [orderResponse, assets, parts] = await Promise.all([
        request(`/api/work-orders?limit=${PAGE_SIZE}&offset=${pageOffsets["work-orders"] || 0}`),
        requestAllPages("/api/assets", "assets"),
        canWrite("work_orders") ? requestAllPages("/api/parts", "parts") : Promise.resolve([])
      ]);
      const { work_orders: orders } = orderResponse;
      const orderForm = canWrite("work_orders") ? `<form id="order-form" class="grid">
        ${selectField("asset_id", t("asset"), assets.map((a) => [a.id, `${a.asset_tag} — ${a.name}`]))}
        ${selectField("kind", t("kind"), [["preventive", t("preventive")], ["corrective", t("corrective")]])}
        ${selectField("priority", t("priority"), [["low", t("low")], ["medium", t("medium")], ["high", t("high")], ["urgent", t("urgent")]])}
        ${field("description", t("description"))}<h3>${t("parts_used")}</h3><div id="parts-rows">${partsUsageRow(parts)}</div>
        <button id="add-part-row" type="button" class="secondary">${t("add_part_row")}</button><button type="submit">${t("create_order")}</button></form>` : "";
      view.innerHTML = `<h2>${t("work_orders")}</h2>${orderForm}
        ${workOrdersTable(orders)}${paginationControls("work-orders", orderResponse.pagination)}`;
      $("#order-form")?.addEventListener("submit", async (event) => {
        event.preventDefault();
        const data = Object.fromEntries(new FormData(event.currentTarget));
        data.asset_id = Number(data.asset_id);
        const selectedParts = new Map();
        for (const row of event.currentTarget.querySelectorAll(".part-row")) {
          const partId = row.querySelector('[name="part_id"]').value;
          if (!partId) continue;
          const rawQuantity = row.querySelector('[name="quantity"]').value;
          const quantity = Number(rawQuantity);
          if (!Number.isInteger(quantity) || quantity < 1) {
            showMessage(t("invalid_part_quantity"), true);
            return;
          }
          selectedParts.set(Number(partId), (selectedParts.get(Number(partId)) || 0) + quantity);
        }
        data.parts_used = [...selectedParts].map(([part_id, quantity]) => ({ part_id, quantity }));
        try { await request("/api/work-orders", { method: "POST", body: JSON.stringify(data) }); pageOffsets["work-orders"] = 0; showMessage(t("save")); await loadTab("work-orders"); }
        catch (error) { showMessage(error.message, true); }
      });
      $("#add-part-row")?.addEventListener("click", () => $("#parts-rows").insertAdjacentHTML("beforeend", partsUsageRow(parts)));
      $("#parts-rows")?.addEventListener("click", (event) => {
        if (event.target.closest(".remove-part")) event.target.closest(".part-row").remove();
      });
      view.querySelectorAll("[data-order]").forEach((select) => {
        select.addEventListener("change", async (event) => {
        try {
          const row = event.currentTarget.closest("tr");
          const downtime = Number(row.querySelector("[data-downtime]").value || 0);
          await request(`/api/work-orders/${event.currentTarget.dataset.order}`, { method: "PATCH", body: JSON.stringify({ status: event.currentTarget.value, downtime_minutes: downtime }) });
          await loadTab("work-orders");
        } catch (error) { showMessage(error.message, true); }
        });
      });
    } else if (tab === "parts") {
      const partResponse = await request(`/api/parts?limit=${PAGE_SIZE}&offset=${pageOffsets.parts || 0}`);
      const { parts } = partResponse;
      const partForm = canWrite("parts") ? `<form id="part-form" class="grid">
        ${field("sku", t("sku"))}${field("name", t("part_name"))}${field("quantity_on_hand", t("quantity"), "number")}${field("minimum_quantity", t("minimum"), "number")}${field("department", t("department"))}
        <button type="submit">${t("add_part")}</button></form>` : "";
      view.innerHTML = `<h2>${t("inventory")}</h2>${partForm}${partsTable(parts)}${paginationControls("parts", partResponse.pagination)}`;
      $("#part-form")?.addEventListener("submit", async (event) => {
        event.preventDefault();
        const data = Object.fromEntries(new FormData(event.currentTarget));
        data.quantity_on_hand = Number(data.quantity_on_hand);
        data.minimum_quantity = Number(data.minimum_quantity);
        try { await request("/api/parts", { method: "POST", body: JSON.stringify(data) }); pageOffsets.parts = 0; showMessage(t("save")); await loadTab("parts"); }
        catch (error) { showMessage(error.message, true); }
      });
      view.querySelectorAll("[data-part]").forEach((form) => form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const quantityDelta = Number(new FormData(event.currentTarget).get("quantity_delta"));
        try {
          await request(`/api/parts/${event.currentTarget.dataset.part}`, { method: "PATCH", body: JSON.stringify({ quantity_delta: quantityDelta }) });
          showMessage(t("save"));
          await loadTab("parts");
        } catch (error) { showMessage(error.message, true); }
      }));
    } else if (tab === "qr") {
      const results = await Promise.all([request("/api/assets"), request("/api/qr-requests")]);
      const assets = results[0].assets;
      const printRequests = results[1].requests;
      const opts = assets.map((a) => [a.id, a.asset_tag + " — " + a.name + " (" + a.department + ")"]);
      const form = opts.length && ["administrator", "biomedical_engineer", "technician"].includes(user.role)
        ? '<form id="qr-request-form" class="grid">' + selectField("asset_id", locale === "ar" ? "الجهاز" : "Equipment", opts) + field("quantity", locale === "ar" ? "عدد الملصقات" : "Label quantity", "number") + selectField("priority", locale === "ar" ? "الأولوية" : "Priority", [["normal", locale === "ar" ? "عادي" : "Normal"], ["urgent", locale === "ar" ? "عاجل" : "Urgent"]]) + '<p class="hint">' + (locale === "ar" ? "سيُسجل اسم مقدم الطلب تلقائياً من حساب الدخول." : "Requester is recorded automatically from the signed-in account.") + '</p><button type="submit">' + (locale === "ar" ? "إرسال طلب الطباعة" : "Submit print request") + "</button></form>" : "";
      view.innerHTML = '<div class="section-heading"><h2>' + t("qr_labels") + '</h2><span class="status approved">' + (locale === "ar" ? "محطة طباعة المستشفى" : "Hospital print station") + "</span></div>" +
        '<div class="notice">' + (locale === "ar" ? "ملصق مستهدف: PET صناعي + لاصق أكريليك دائم + طباعة Resin Thermal Transfer. اختبر التوافق مع مطهرات المستشفى قبل الشراء." : "Target: industrial PET + permanent acrylic adhesive + resin thermal transfer. Validate disinfectant compatibility before procurement.") + "</div>" +
        "<h3>" + (locale === "ar" ? "طلب ملصقات جديدة" : "Request new labels") + "</h3>" + form + "<h3>" + (locale === "ar" ? "قائمة محطة الطباعة" : "Print station queue") + "</h3>" + qrRequestsTable(printRequests);
      $("#qr-request-form")?.addEventListener("submit", async (event) => {
        event.preventDefault(); const data = Object.fromEntries(new FormData(event.currentTarget)); data.asset_id = Number(data.asset_id); data.quantity = Number(data.quantity);
        try { await request("/api/qr-requests", { method: "POST", body: JSON.stringify(data) }); showMessage(locale === "ar" ? "تم إرسال الطلب." : "Print request submitted."); await loadTab("qr"); } catch (error) { showMessage(error.message, true); }
      });
      view.querySelectorAll("[data-qr-action]").forEach((button) => button.addEventListener("click", async () => {
        try { await request("/api/qr-requests/" + button.dataset.id, { method: "PATCH", body: JSON.stringify({ action: button.dataset.qrAction }) }); await loadTab("qr"); } catch (error) { showMessage(error.message, true); }
      }));
      view.querySelectorAll("[data-qr-print]").forEach((button) => button.addEventListener("click", () => window.open("/api/qr-requests/" + button.dataset.qrPrint + "/svg", "_blank", "noopener")));
    } else if (tab === "users") {
      const [usersResponse, auditResponse] = await Promise.all([
        request(`/api/users?limit=${PAGE_SIZE}&offset=${pageOffsets.users || 0}`),
        request(`/api/audit?limit=${PAGE_SIZE}&offset=${pageOffsets.audit || 0}`)
      ]);
      const { users } = usersResponse;
      const { events } = auditResponse;
      view.innerHTML = `<h2>${t("users")}</h2><form id="user-form" class="grid">
        ${field("username", t("username"))}${field("password", t("password"), "password")}
        ${selectField("role", t("role"), [["biomedical_engineer", t("biomedical_engineer")], ["technician", t("technician")], ["department_head", t("department_head")], ["administrator", t("administrator")]])}${field("department", t("department"))}
        <button type="submit">${t("create_user")}</button></form>
        <h3>${t("users")}</h3>${table([t("username"), t("role"), t("department")], users.map((person) => [person.username, t(person.role), person.department || "—"]))}
        ${paginationControls("users", usersResponse.pagination)}
        <h3>${t("audit_log")}</h3>${table(["#", t("username"), t("action"), t("entity"), t("id"), t("utc")], events.map((event) => [event.id, event.actor || "—", event.action, event.entity, event.entity_id || "—", event.created_at]))}
        ${paginationControls("audit", auditResponse.pagination)}`;
      $("#user-form").addEventListener("submit", async (event) => {
        event.preventDefault();
        const data = Object.fromEntries(new FormData(event.currentTarget));
        try { await request("/api/users", { method: "POST", body: JSON.stringify(data) }); pageOffsets.users = 0; showMessage(t("save")); await loadTab("users"); }
        catch (error) { showMessage(error.message, true); }
      });
    } else {
      const { summary, by_kind, by_asset } = await request("/api/reports");
      view.innerHTML = `<h2>${t("reports")}</h2><div class="grid">
        <div class="metric">${t("total_orders")}<strong>${summary.work_orders}</strong></div>
        <div class="metric">${t("done_orders")}<strong>${summary.completed}</strong></div>
        <div class="metric">${t("downtime_total")}<strong>${summary.downtime_minutes}</strong></div>
        <div class="metric">${t("preventive")}: ${by_kind.preventive || 0}</div>
        <div class="metric">${t("corrective")}: ${by_kind.corrective || 0}</div></div>
        <h3>${t("downtime_by_asset")}</h3>${table([t("tag"), t("equipment"), t("total_orders"), t("downtime_total")], by_asset.map((item) => [item.asset_tag, item.name, item.work_orders, item.downtime_minutes]))}`;
    }
    bindPagination(view);
    showMessage("");
  } catch (error) {
    view.innerHTML = `<p class="error">${escapeHtml(error.status === 403 ? t("forbidden") : error.message)}</p>`;
  }
}

function canWrite(domain) {
  return ["administrator", "biomedical_engineer"].includes(user?.role) ||
    (domain === "work_orders" && user?.role === "technician");
}

function partsUsageRow(parts) {
  const options = [["", "—"], ...parts.filter((part) => part.quantity_on_hand > 0).map((part) => [
    part.id, `${part.sku} — ${part.name} (${part.quantity_on_hand})`
  ])];
  return `<div class="part-row">${selectField("part_id", t("parts_used"), options)}
    <label>${t("quantity")}<input name="quantity" type="number" min="1" value="1"></label>
    <button class="secondary remove-part" type="button">${t("remove_part")}</button></div>`;
}

function qrRequestsTable(requests) {
  if (!requests.length) return "<p>" + t("empty") + "</p>";
  const labels = { pending: locale === "ar" ? "بانتظار الموافقة" : "Pending", approved: locale === "ar" ? "معتمد" : "Approved", printing: locale === "ar" ? "جارٍ الطباعة" : "Printing", printed: locale === "ar" ? "تمت الطباعة" : "Printed", rejected: locale === "ar" ? "مرفوض" : "Rejected" };
  const rows = requests.map((item) => {
    let actions = "";
    if (user.role === "administrator" && item.status === "pending") actions += '<button data-qr-action="approve" data-id="' + item.id + '">' + (locale === "ar" ? "اعتماد" : "Approve") + '</button> <button class="secondary" data-qr-action="reject" data-id="' + item.id + '">' + (locale === "ar" ? "رفض" : "Reject") + "</button>";
    if (["approved", "printing", "printed"].includes(item.status)) actions += '<button class="secondary" data-qr-print="' + item.id + '">' + (locale === "ar" ? "فتح QR للطباعة" : "Open QR for printing") + "</button>";
    if (user.role === "administrator" && item.status === "approved") actions += ' <button data-qr-action="start" data-id="' + item.id + '">' + (locale === "ar" ? "بدء الطباعة" : "Start printing") + "</button>";
    if (user.role === "administrator" && ["approved", "printing", "printed"].includes(item.status)) actions += ' <button data-qr-action="printed" data-id="' + item.id + '">' + (locale === "ar" ? "تأكيد الطباعة" : "Confirm printed") + "</button>";
    return "<tr><td>#" + item.id + "</td><td>" + escapeHtml(item.requester) + "</td><td>" + escapeHtml(item.department || "—") + "</td><td>" + escapeHtml(item.created_at || "—") + "</td><td>" + escapeHtml(item.asset_tag + " — " + item.asset_name) + "</td><td>" + item.quantity + "</td><td>" + escapeHtml(labels[item.status] || item.status) + "</td><td>" + item.reprint_count + "</td><td>" + (actions || "—") + "</td></tr>";
  }).join("");
  return '<div class="table-wrap"><table><thead><tr><th>#</th><th>' + (locale === "ar" ? "مقدم الطلب" : "Requested by") + "</th><th>" + t("department") + "</th><th>" + (locale === "ar" ? "وقت الطلب (UTC)" : "Requested at (UTC)") + "</th><th>" + t("equipment") + "</th><th>" + (locale === "ar" ? "العدد" : "Qty") + "</th><th>" + t("status") + "</th><th>" + (locale === "ar" ? "إعادات الطباعة" : "Reprints") + '</th><th>' + (locale === "ar" ? "الإجراءات" : "Actions") + "</th></tr></thead><tbody>" + rows + "</tbody></table></div>";
}
function workOrdersTable(orders) {
  if (!orders.length) return `<p>${t("empty")}</p>`;
  const rows = orders.map((order) => {
    const used = order.parts_used.map((part) => `${part.sku} × ${part.quantity}`).join(", ");
    const description = used ? `${order.description} — ${t("parts_used")}: ${used}` : order.description;
    const status = canWrite("work_orders")
      ? `<select data-order="${order.id}" ${order.status === "completed" ? "disabled" : ""}>${["open", "in_progress", "completed", "cancelled"].map((item) => `<option value="${item}" ${item === order.status ? "selected" : ""}>${t(item)}</option>`).join("")}</select><input data-downtime type="number" min="0" aria-label="${t("downtime")}" value="${order.downtime_minutes}" ${order.status === "completed" ? "disabled" : ""}>`
      : escapeHtml(t(order.status));
    return `<tr><td>${order.id}</td><td>${escapeHtml(`${order.asset_tag} — ${order.asset_name}`)}</td><td>${escapeHtml(t(order.kind))}</td><td>${escapeHtml(t(order.priority))}</td><td>${status}</td><td>${escapeHtml(description)}</td></tr>`;
  }).join("");
  return `<div class="table-wrap"><table><thead><tr>${["#", t("equipment"), t("kind"), t("priority"), t("status"), t("description")].map((heading) => `<th>${heading}</th>`).join("")}</tr></thead><tbody>${rows}</tbody></table></div>`;
}

function partsTable(parts) {
  if (!parts.length) return `<p>${t("empty")}</p>`;
  return `<div class="table-wrap"><table><thead><tr>${[t("sku"), t("part_name"), t("quantity"), t("minimum"), t("low_stock"), t("adjust")].map((h) => `<th>${h}</th>`).join("")}</tr></thead>
    <tbody>${parts.map((part) => `<tr><td>${escapeHtml(part.sku)}</td><td>${escapeHtml(part.name)}</td><td>${part.quantity_on_hand}</td><td>${part.minimum_quantity}</td>
    <td>${part.quantity_on_hand <= part.minimum_quantity ? "!" : "—"}</td><td>${canWrite("parts") ? `<form data-part="${part.id}" class="stock-adjust"><input aria-label="${t("delta")}" name="quantity_delta" type="number" required><button>${t("adjust")}</button></form>` : "—"}</td></tr>`).join("")}</tbody></table></div>`;
}

function table(headers, rows) {
  if (!rows.length) return `<p>${t("empty")}</p>`;
  return `<div class="table-wrap"><table><thead><tr>${headers.map((h) => `<th>${h}</th>`).join("")}</tr></thead><tbody>${rows.map((row) => `<tr>${row.map((cell) => `<td>${escapeHtml(String(cell ?? ""))}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
}

function escapeHtml(value) {
  return value.replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
}

async function enterApp(session) {
  user = session;
  csrfToken = session.csrf_token;
  $("#login-panel").hidden = true;
  $("#app-panel").hidden = false;
  $("#logout").hidden = false;
  $("#identity").textContent = `${session.username} · ${t(session.role)}`;
  document.querySelectorAll(".tabs button").forEach((button) => {
    const restrictedTo = {
      parts: ["administrator", "biomedical_engineer", "technician"],
      reports: ["administrator", "biomedical_engineer", "department_head"],
      qr: ["administrator", "biomedical_engineer", "technician", "department_head"]
    };
    if (button.dataset.tab === "users" || button.dataset.tab === "founder") {
      button.hidden = session.role !== "administrator";
    } else {
      button.hidden = Boolean(restrictedTo[button.dataset.tab] && !restrictedTo[button.dataset.tab].includes(session.role));
    }
  });
  await loadTab(session.role === "administrator" ? "founder" : "assets");
}

$("#language").addEventListener("click", () => {
  locale = locale === "en" ? "ar" : "en";
  localStorage.setItem("cmms-locale", locale);
  applyLocale();
  if (user) loadTab();
});

$("#login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  $("#login-error").textContent = "";
  try {
    const challenge = await request("/api/csrf");
    const data = Object.fromEntries(new FormData(event.currentTarget));
    const session = await request("/api/login", { method: "POST", headers: { "X-CSRF-Token": challenge.csrf_token }, body: JSON.stringify(data) });
    await enterApp(session);
  } catch (_) {
    $("#login-error").textContent = t("login_failed");
  }
});

$("#logout").addEventListener("click", async () => {
  try { await request("/api/logout", { method: "POST", body: "{}" }); } finally { location.reload(); }
});

document.querySelectorAll(".tabs button").forEach((button) => button.addEventListener("click", () => loadTab(button.dataset.tab)));
document.addEventListener("visibilitychange", () => {
  if (document.hidden && assetScanActive) stopAssetScanner();
});
applyLocale();
request("/api/session").then(enterApp).catch(() => {});
