(function () {
  let token = "";
  let currentRole = "";
  let customerPage = 1;
  let customerTotalPages = 1;
  let encounterPage = 1;
  let encounterTotalPages = 1;
  let groomingServicePage = 1;
  let groomingServiceTotalPages = 1;
  let groomingOrderPage = 1;
  let groomingOrderTotalPages = 1;
  let billPage = 1;
  let billTotalPages = 1;
  let invBatchPage = 1;
  let invBatchTotalPages = 1;
  let invTxnPage = 1;
  let invTxnTotalPages = 1;

  const el = {
    username: document.getElementById("v2-username"),
    password: document.getElementById("v2-password"),
    login: document.getElementById("v2-login"),
    qName: document.getElementById("v2-q-name"),
    qPhone: document.getElementById("v2-q-phone"),
    search: document.getElementById("v2-search"),
    status: document.getElementById("v2-status"),
    roleBadge: document.getElementById("v2-role-badge"),
    body: document.getElementById("v2-customers-body"),
    meta: document.getElementById("v2-meta"),
    back: document.getElementById("v2-back"),
    next: document.getElementById("v2-next"),
    customerId: document.getElementById("v2-customer-id"),
    customerBranch: document.getElementById("v2-customer-branch"),
    customerName: document.getElementById("v2-customer-name"),
    customerPhone: document.getElementById("v2-customer-phone"),
    customerEmail: document.getElementById("v2-customer-email"),
    customerAddress: document.getElementById("v2-customer-address"),
    customerCreate: document.getElementById("v2-customer-create"),
    customerUpdate: document.getElementById("v2-customer-update"),
    customerDelete: document.getElementById("v2-customer-delete"),
    encId: document.getElementById("v2-enc-id"),
    encBranch: document.getElementById("v2-enc-branch"),
    encPetId: document.getElementById("v2-enc-pet-id"),
    encVisitType: document.getElementById("v2-enc-visit-type"),
    encUpdateStatus: document.getElementById("v2-enc-update-status"),
    encCreate: document.getElementById("v2-enc-create"),
    encUpdate: document.getElementById("v2-enc-update"),
    encDelete: document.getElementById("v2-enc-delete"),
    qEncPet: document.getElementById("v2-q-enc-pet"),
    qEncStatus: document.getElementById("v2-q-enc-status"),
    encSearch: document.getElementById("v2-enc-search"),
    encBody: document.getElementById("v2-encounters-body"),
    encMeta: document.getElementById("v2-enc-meta"),
    encBack: document.getElementById("v2-enc-back"),
    encNext: document.getElementById("v2-enc-next"),
    gsId: document.getElementById("v2-gs-id"),
    gsBranch: document.getElementById("v2-gs-branch"),
    gsCode: document.getElementById("v2-gs-code"),
    gsName: document.getElementById("v2-gs-name"),
    gsPrice: document.getElementById("v2-gs-price"),
    gsCreate: document.getElementById("v2-gs-create"),
    gsUpdate: document.getElementById("v2-gs-update"),
    gsDelete: document.getElementById("v2-gs-delete"),
    gsLoad: document.getElementById("v2-gs-load"),
    gsBody: document.getElementById("v2-gs-body"),
    gsMeta: document.getElementById("v2-gs-meta"),
    gsBack: document.getElementById("v2-gs-back"),
    gsNext: document.getElementById("v2-gs-next"),
    goId: document.getElementById("v2-go-id"),
    goBranch: document.getElementById("v2-go-branch"),
    goCustomer: document.getElementById("v2-go-customer"),
    goPet: document.getElementById("v2-go-pet"),
    goService: document.getElementById("v2-go-service"),
    goStatus: document.getElementById("v2-go-status"),
    goCreate: document.getElementById("v2-go-create"),
    goAddItem: document.getElementById("v2-go-add-item"),
    goUpdateStatus: document.getElementById("v2-go-update-status"),
    goLoad: document.getElementById("v2-go-load"),
    goBody: document.getElementById("v2-go-body"),
    goMeta: document.getElementById("v2-go-meta"),
    goBack: document.getElementById("v2-go-back"),
    goNext: document.getElementById("v2-go-next"),
    billId: document.getElementById("v2-bill-id"),
    billBranch: document.getElementById("v2-bill-branch"),
    billCustomer: document.getElementById("v2-bill-customer"),
    billPet: document.getElementById("v2-bill-pet"),
    billDesc: document.getElementById("v2-bill-desc"),
    billUnitPrice: document.getElementById("v2-bill-unit-price"),
    billCreateManual: document.getElementById("v2-bill-create-manual"),
    billEncounter: document.getElementById("v2-bill-encounter"),
    billCreateEncounter: document.getElementById("v2-bill-create-encounter"),
    billGroomingOrder: document.getElementById("v2-bill-grooming-order"),
    billCreateGrooming: document.getElementById("v2-bill-create-grooming"),
    billAmount: document.getElementById("v2-bill-amount"),
    billNote: document.getElementById("v2-bill-note"),
    billLoad: document.getElementById("v2-bill-load"),
    billPay: document.getElementById("v2-bill-pay"),
    billCancel: document.getElementById("v2-bill-cancel"),
    billBody: document.getElementById("v2-bill-body"),
    billMeta: document.getElementById("v2-bill-meta"),
    billBack: document.getElementById("v2-bill-back"),
    billNext: document.getElementById("v2-bill-next"),
    txEncounter: document.getElementById("v2-tx-encounter"),
    txItem: document.getElementById("v2-tx-item"),
    txQty: document.getElementById("v2-tx-qty"),
    txDosage: document.getElementById("v2-tx-dosage"),
    txRxAdd: document.getElementById("v2-tx-rx-add"),
    txRxLoad: document.getElementById("v2-tx-rx-load"),
    txRxBody: document.getElementById("v2-tx-rx-body"),
    txInjId: document.getElementById("v2-tx-inj-id"),
    txInjItem: document.getElementById("v2-tx-inj-item"),
    txInjNote: document.getElementById("v2-tx-inj-note"),
    txInjCreate: document.getElementById("v2-tx-inj-create"),
    txInjPerform: document.getElementById("v2-tx-inj-perform"),
    txInjCancel: document.getElementById("v2-tx-inj-cancel"),
    txInjLoad: document.getElementById("v2-tx-inj-load"),
    txInjBody: document.getElementById("v2-tx-inj-body"),
    txAttId: document.getElementById("v2-tx-att-id"),
    txAttNote: document.getElementById("v2-tx-att-note"),
    txAttFile: document.getElementById("v2-tx-att-file"),
    txAttUpload: document.getElementById("v2-tx-att-upload"),
    txAttDelete: document.getElementById("v2-tx-att-delete"),
    txAttLoad: document.getElementById("v2-tx-att-load"),
    txAttBody: document.getElementById("v2-tx-att-body"),
    invItemId: document.getElementById("v2-inv-item-id"),
    invBatchCode: document.getElementById("v2-inv-batch-code"),
    invExpiry: document.getElementById("v2-inv-expiry"),
    invQtyIn: document.getElementById("v2-inv-qty-in"),
    invCost: document.getElementById("v2-inv-cost"),
    invReceive: document.getElementById("v2-inv-receive"),
    invLoadBatches: document.getElementById("v2-inv-load-batches"),
    invBatchesBody: document.getElementById("v2-inv-batches-body"),
    invBatchesMeta: document.getElementById("v2-inv-batches-meta"),
    invBatchesBack: document.getElementById("v2-inv-batches-back"),
    invBatchesNext: document.getElementById("v2-inv-batches-next"),
    invIssueBatchId: document.getElementById("v2-inv-issue-batch-id"),
    invQtyOut: document.getElementById("v2-inv-qty-out"),
    invNote: document.getElementById("v2-inv-note"),
    invIssue: document.getElementById("v2-inv-issue"),
    invLoadTxns: document.getElementById("v2-inv-load-txns"),
    invTxnsBody: document.getElementById("v2-inv-txns-body"),
    invTxnsMeta: document.getElementById("v2-inv-txns-meta"),
    invTxnsBack: document.getElementById("v2-inv-txns-back"),
    invTxnsNext: document.getElementById("v2-inv-txns-next"),
  };

  function setStatus(text) {
    el.status.textContent = text;
  }

  function setRoleBadge(role) {
    currentRole = role || "";
    el.roleBadge.textContent = currentRole || "Chưa đăng nhập API";
  }

  function disableElements(elements, disabled) {
    elements.forEach((node) => {
      if (node) {
        node.disabled = disabled;
      }
    });
  }

  function applyRoleGuards() {
    const isAdmin = currentRole === "ADMIN";
    const isDoctor = currentRole === "DOCTOR";
    const isInventory = currentRole === "INVENTORY_MANAGER";

    disableElements(
      [el.encCreate, el.encUpdate, el.encDelete, el.txRxAdd, el.txInjCreate, el.txInjPerform, el.txInjCancel, el.txAttUpload, el.txAttDelete],
      !(isAdmin || isDoctor),
    );

    disableElements([el.goCreate, el.goAddItem, el.goUpdateStatus], !(isAdmin || isDoctor));

    disableElements([el.gsCreate, el.gsUpdate, el.gsDelete, el.invReceive, el.invIssue], !(isAdmin || isInventory));

    disableElements([el.billCreateManual, el.billPay, el.billCancel], !(isAdmin || isInventory));

    disableElements([el.billCreateEncounter, el.billCreateGrooming], !(isAdmin || isDoctor || isInventory));
  }

  async function apiFetch(url, options = {}) {
    if (!token) {
      setStatus("Bạn cần đăng nhập API trước");
      return null;
    }
    const merged = {
      ...options,
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
        ...(options.headers || {}),
      },
    };
    const res = await fetch(url, merged);
    if (!res.ok) {
      let detail = "Lỗi API";
      try {
        const body = await res.json();
        detail = body.detail || detail;
      } catch (_) {
        detail = `${detail} (${res.status})`;
      }
      setStatus(detail);
      return null;
    }
    if (res.status === 204) {
      return {};
    }
    return res.json();
  }

  async function apiUpload(url, formData) {
    if (!token) {
      setStatus("Bạn cần đăng nhập API trước");
      return null;
    }
    const res = await fetch(url, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: formData,
    });
    if (!res.ok) {
      let detail = "Lỗi API";
      try {
        const body = await res.json();
        detail = body.detail || detail;
      } catch (_) {
        detail = `${detail} (${res.status})`;
      }
      setStatus(detail);
      return null;
    }
    return res.json();
  }

  async function apiLogin() {
    setStatus("Đang đăng nhập API...");
    const res = await fetch("/api/v1/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: el.username.value, password: el.password.value }),
    });
    if (!res.ok) {
      setStatus("Đăng nhập API thất bại");
      return;
    }
    const data = await res.json();
    token = data.access_token;
    const me = await apiFetch("/api/v1/auth/me", { headers: { "Content-Type": "application/json" } });
    setRoleBadge(me ? me.role : "");
    applyRoleGuards();
    setStatus("Đăng nhập API thành công");
    await hydrateDefaultBranch();
    customerPage = 1;
    encounterPage = 1;
    groomingServicePage = 1;
    groomingOrderPage = 1;
    billPage = 1;
    invBatchPage = 1;
    invTxnPage = 1;
    await loadCustomers();
    await loadEncounters();
    await loadGroomingServices();
    await loadGroomingOrders();
    await loadInvoices();
    await loadInventoryBatches();
    await loadInventoryTxns();
  }

  async function hydrateDefaultBranch() {
    const data = await apiFetch("/api/v1/branches?page=1&page_size=1", { headers: { "Content-Type": "application/json" } });
    if (!data || !data.items || !data.items.length) {
      return;
    }
    const branchId = String(data.items[0].id);
    [el.customerBranch, el.encBranch, el.gsBranch, el.goBranch, el.billBranch].forEach((input) => {
      if (input && !String(input.value || "").trim()) {
        input.value = branchId;
      }
      if (input) {
        input.value = branchId;
      }
    });
  }

  function renderRows(items) {
    if (!items.length) {
      el.body.innerHTML = '<tr><td colspan="6" class="muted">Không có dữ liệu</td></tr>';
      return;
    }
    el.body.innerHTML = items
      .map(
        (it) =>
          `<tr data-id="${it.id}" data-branch="${it.branch_id}" data-name="${it.full_name || ""}" data-phone="${it.phone || ""}" data-email="${it.email || ""}" data-address="${it.address || ""}"><td>${it.id}</td><td>${it.branch_id}</td><td>${it.full_name}</td><td>${it.phone}</td><td>${it.email || ""}</td><td>${it.address || ""}</td></tr>`,
      )
      .join("");
    el.body.querySelectorAll("tr[data-id]").forEach((row) => {
      row.addEventListener("click", () => {
        el.customerId.value = row.dataset.id || "";
        el.customerBranch.value = row.dataset.branch || "";
        el.customerName.value = row.dataset.name || "";
        el.customerPhone.value = row.dataset.phone || "";
        el.customerEmail.value = row.dataset.email || "";
        el.customerAddress.value = row.dataset.address || "";
        el.billCustomer.value = row.dataset.id || "";
      });
    });
  }

  async function loadCustomers() {
    if (!token) {
      setStatus("Bạn cần đăng nhập API trước");
      return;
    }
    const params = new URLSearchParams({
      page: String(customerPage),
      page_size: "20",
      q_name: el.qName.value,
      q_phone: el.qPhone.value,
    });
    const data = await apiFetch(`/api/v1/customers?${params.toString()}`, { headers: { "Content-Type": "application/json" } });
    if (!data) {
      return;
    }
    customerTotalPages = data.total_pages || 1;
    renderRows(data.items || []);
    el.meta.textContent = `Trang ${data.page} / ${data.total_pages} - Tổng ${data.total} dòng`;
    el.back.disabled = data.page <= 1;
    el.next.disabled = data.page >= data.total_pages;
    setStatus("Đã tải dữ liệu khách hàng từ API v1");
  }

  async function createCustomer() {
    const payload = {
      branch_id: Number(el.customerBranch.value || 0),
      full_name: el.customerName.value,
      phone: el.customerPhone.value,
      email: el.customerEmail.value,
      address: el.customerAddress.value,
      notes: "",
    };
    const data = await apiFetch("/api/v1/customers", { method: "POST", body: JSON.stringify(payload) });
    if (!data) {
      return;
    }
    el.customerId.value = String(data.id);
    setStatus("Đã tạo khách hàng mới");
    await loadCustomers();
  }

  async function updateCustomer() {
    const id = Number(el.customerId.value || 0);
    if (!id) {
      setStatus("Cần nhập ID khách hàng để cập nhật");
      return;
    }
    const payload = {
      branch_id: Number(el.customerBranch.value || 0),
      full_name: el.customerName.value,
      phone: el.customerPhone.value,
      email: el.customerEmail.value,
      address: el.customerAddress.value,
      notes: "",
    };
    const data = await apiFetch(`/api/v1/customers/${id}`, { method: "PUT", body: JSON.stringify(payload) });
    if (!data) {
      return;
    }
    setStatus("Đã cập nhật khách hàng");
    await loadCustomers();
  }

  async function deleteCustomer() {
    const id = Number(el.customerId.value || 0);
    if (!id) {
      setStatus("Cần nhập ID khách hàng để xóa");
      return;
    }
    const data = await apiFetch(`/api/v1/customers/${id}`, { method: "DELETE", headers: { "Content-Type": "application/json" } });
    if (!data) {
      return;
    }
    setStatus("Đã xóa khách hàng");
    await loadCustomers();
  }

  function renderEncounterRows(items) {
    if (!items.length) {
      el.encBody.innerHTML = '<tr><td colspan="5" class="muted">Không có dữ liệu</td></tr>';
      return;
    }
    el.encBody.innerHTML = items
      .map(
        (it) =>
          `<tr data-id="${it.id}" data-branch="${it.branch_id}" data-pet-id="${it.pet_id}" data-visit-type="${it.visit_type || "Khám bệnh"}" data-status="${it.status}"><td>${it.id}</td><td>${it.pet_id}</td><td>${it.doctor_id || ""}</td><td>${it.visit_type || ""}</td><td>${it.status}</td></tr>`,
      )
      .join("");
    el.encBody.querySelectorAll("tr[data-id]").forEach((row) => {
      row.addEventListener("click", () => {
        el.encId.value = row.dataset.id || "";
        el.encBranch.value = row.dataset.branch || "";
        el.encPetId.value = row.dataset.petId || "";
        el.encVisitType.value = row.dataset.visitType || "Khám bệnh";
        el.encUpdateStatus.value = row.dataset.status || "OPEN";
        el.billEncounter.value = row.dataset.id || "";
        el.billPet.value = row.dataset.petId || "";
        el.txEncounter.value = row.dataset.id || "";
      });
    });
  }

  async function loadEncounters() {
    if (!token) {
      return;
    }
    const params = new URLSearchParams({
      page: String(encounterPage),
      page_size: "20",
      q_pet_name: el.qEncPet.value,
      q_status: el.qEncStatus.value,
    });
    const data = await apiFetch(`/api/v1/encounters?${params.toString()}`, { headers: { "Content-Type": "application/json" } });
    if (!data) {
      return;
    }
    encounterTotalPages = data.total_pages || 1;
    renderEncounterRows(data.items || []);
    el.encMeta.textContent = `Trang ${data.page} / ${data.total_pages} - Tổng ${data.total} dòng`;
    el.encBack.disabled = data.page <= 1;
    el.encNext.disabled = data.page >= data.total_pages;
  }

  async function createEncounter() {
    const payload = {
      branch_id: Number(el.encBranch.value || 0),
      pet_id: Number(el.encPetId.value || 0),
      doctor_id: null,
      visit_type: el.encVisitType.value || "Khám bệnh",
      chief_complaint: "",
      subjective: "",
      objective: "",
      assessment: "",
      plan: "",
    };
    const data = await apiFetch("/api/v1/encounters", { method: "POST", body: JSON.stringify(payload) });
    if (!data) {
      return;
    }
    el.encId.value = String(data.id);
    setStatus("Đã tạo hồ sơ khám");
    await loadEncounters();
  }

  async function updateEncounter() {
    const id = Number(el.encId.value || 0);
    if (!id) {
      setStatus("Cần nhập ID hồ sơ khám để cập nhật");
      return;
    }
    const payload = {
      doctor_id: null,
      visit_type: el.encVisitType.value || "Khám bệnh",
      status: el.encUpdateStatus.value || "OPEN",
      chief_complaint: "",
      subjective: "",
      objective: "",
      assessment: "",
      plan: "",
    };
    const data = await apiFetch(`/api/v1/encounters/${id}`, { method: "PUT", body: JSON.stringify(payload) });
    if (!data) {
      return;
    }
    setStatus("Đã cập nhật hồ sơ khám");
    await loadEncounters();
  }

  async function deleteEncounter() {
    const id = Number(el.encId.value || 0);
    if (!id) {
      setStatus("Cần nhập ID hồ sơ khám để xóa");
      return;
    }
    const data = await apiFetch(`/api/v1/encounters/${id}`, { method: "DELETE", headers: { "Content-Type": "application/json" } });
    if (!data) {
      return;
    }
    setStatus("Đã xóa hồ sơ khám");
    await loadEncounters();
  }

  function renderGroomingServiceRows(items) {
    if (!items.length) {
      el.gsBody.innerHTML = '<tr><td colspan="6" class="muted">Không có dữ liệu</td></tr>';
      return;
    }
    el.gsBody.innerHTML = items
      .map(
        (it) =>
          `<tr data-id="${it.id}" data-branch="${it.branch_id}" data-code="${it.code || ""}" data-name="${it.name || ""}" data-price="${it.price || 0}"><td>${it.id}</td><td>${it.branch_id}</td><td>${it.code}</td><td>${it.name}</td><td>${it.price}</td><td>${it.is_active ? "Có" : "Không"}</td></tr>`,
      )
      .join("");
    el.gsBody.querySelectorAll("tr[data-id]").forEach((row) => {
      row.addEventListener("click", () => {
        el.gsId.value = row.dataset.id || "";
        el.gsBranch.value = row.dataset.branch || "";
        el.gsCode.value = row.dataset.code || "";
        el.gsName.value = row.dataset.name || "";
        el.gsPrice.value = row.dataset.price || "0";
      });
    });
  }

  async function loadGroomingServices() {
    const params = new URLSearchParams({ page: String(groomingServicePage), page_size: "20" });
    const data = await apiFetch(`/api/v1/grooming/services?${params.toString()}`, { headers: { "Content-Type": "application/json" } });
    if (!data) {
      return;
    }
    groomingServiceTotalPages = data.total_pages || 1;
    renderGroomingServiceRows(data.items || []);
    el.gsMeta.textContent = `Trang ${data.page} / ${data.total_pages} - Tổng ${data.total} dòng`;
    el.gsBack.disabled = data.page <= 1;
    el.gsNext.disabled = data.page >= data.total_pages;
  }

  async function createGroomingService() {
    const payload = {
      branch_id: Number(el.gsBranch.value || 0),
      code: el.gsCode.value,
      name: el.gsName.value,
      category: "GROOMING",
      duration_minutes: 30,
      price: Number(el.gsPrice.value || 0),
    };
    const data = await apiFetch("/api/v1/grooming/services", { method: "POST", body: JSON.stringify(payload) });
    if (!data) {
      return;
    }
    el.gsId.value = String(data.id);
    el.goService.value = String(data.id);
    setStatus("Đã tạo dịch vụ grooming");
    await loadGroomingServices();
  }

  async function updateGroomingService() {
    const id = Number(el.gsId.value || 0);
    if (!id) {
      setStatus("Cần nhập Service ID để cập nhật");
      return;
    }
    const payload = {
      branch_id: Number(el.gsBranch.value || 0),
      code: el.gsCode.value,
      name: el.gsName.value,
      category: "GROOMING",
      duration_minutes: 30,
      price: Number(el.gsPrice.value || 0),
      is_active: true,
    };
    const data = await apiFetch(`/api/v1/grooming/services/${id}`, { method: "PUT", body: JSON.stringify(payload) });
    if (!data) {
      return;
    }
    setStatus("Đã cập nhật dịch vụ grooming");
    await loadGroomingServices();
  }

  async function deleteGroomingService() {
    const id = Number(el.gsId.value || 0);
    if (!id) {
      setStatus("Cần nhập Service ID để xóa");
      return;
    }
    const data = await apiFetch(`/api/v1/grooming/services/${id}`, { method: "DELETE", headers: { "Content-Type": "application/json" } });
    if (!data) {
      return;
    }
    setStatus("Đã xử lý xóa dịch vụ grooming");
    await loadGroomingServices();
  }

  function renderGroomingOrderRows(items) {
    if (!items.length) {
      el.goBody.innerHTML = '<tr><td colspan="5" class="muted">Không có dữ liệu</td></tr>';
      return;
    }
    el.goBody.innerHTML = items
      .map(
        (it) =>
          `<tr data-id="${it.id}" data-branch="${it.branch_id}" data-customer="${it.customer_id}" data-pet="${it.pet_id}" data-status="${it.status}"><td>${it.id}</td><td>${it.branch_id}</td><td>${it.customer_id}</td><td>${it.pet_id}</td><td>${it.status}</td></tr>`,
      )
      .join("");
    el.goBody.querySelectorAll("tr[data-id]").forEach((row) => {
      row.addEventListener("click", () => {
        el.goId.value = row.dataset.id || "";
        el.goBranch.value = row.dataset.branch || "";
        el.goCustomer.value = row.dataset.customer || "";
        el.goPet.value = row.dataset.pet || "";
        el.goStatus.value = row.dataset.status || "NEW";
        el.billGroomingOrder.value = row.dataset.id || "";
        el.billCustomer.value = row.dataset.customer || "";
        el.billPet.value = row.dataset.pet || "";
      });
    });
  }

  async function loadGroomingOrders() {
    const params = new URLSearchParams({ page: String(groomingOrderPage), page_size: "20" });
    const data = await apiFetch(`/api/v1/grooming/orders?${params.toString()}`, { headers: { "Content-Type": "application/json" } });
    if (!data) {
      return;
    }
    groomingOrderTotalPages = data.total_pages || 1;
    renderGroomingOrderRows(data.items || []);
    el.goMeta.textContent = `Trang ${data.page} / ${data.total_pages} - Tổng ${data.total} dòng`;
    el.goBack.disabled = data.page <= 1;
    el.goNext.disabled = data.page >= data.total_pages;
  }

  async function createGroomingOrder() {
    const payload = {
      branch_id: Number(el.goBranch.value || 0),
      customer_id: Number(el.goCustomer.value || 0),
      pet_id: Number(el.goPet.value || 0),
      assigned_doctor_id: null,
      scheduled_at: null,
      note: "",
    };
    const data = await apiFetch("/api/v1/grooming/orders", { method: "POST", body: JSON.stringify(payload) });
    if (!data) {
      return;
    }
    el.goId.value = String(data.id);
    setStatus("Đã tạo phiếu grooming");
    await loadGroomingOrders();
  }

  async function addGroomingOrderItem() {
    const orderId = Number(el.goId.value || 0);
    const serviceId = Number(el.goService.value || 0);
    if (!orderId || !serviceId) {
      setStatus("Cần nhập Order ID và Service ID");
      return;
    }
    const payload = { service_id: serviceId, quantity: 1, unit_price: 0, note: "" };
    const data = await apiFetch(`/api/v1/grooming/orders/${orderId}/items`, { method: "POST", body: JSON.stringify(payload) });
    if (!data) {
      return;
    }
    setStatus("Đã thêm dịch vụ vào phiếu grooming");
  }

  async function updateGroomingOrderStatus() {
    const orderId = Number(el.goId.value || 0);
    if (!orderId) {
      setStatus("Cần nhập Order ID để cập nhật trạng thái");
      return;
    }
    const payload = { status: el.goStatus.value };
    const data = await apiFetch(`/api/v1/grooming/orders/${orderId}/status`, { method: "PUT", body: JSON.stringify(payload) });
    if (!data) {
      return;
    }
    setStatus("Đã cập nhật trạng thái phiếu grooming");
    await loadGroomingOrders();
  }

  function renderInvoiceRows(items) {
    if (!items.length) {
      el.billBody.innerHTML = '<tr><td colspan="7" class="muted">Không có dữ liệu</td></tr>';
      return;
    }
    el.billBody.innerHTML = items
      .map(
        (it) =>
          `<tr data-id="${it.id}" data-total="${it.total_amount}" data-paid="${it.paid_amount}"><td>${it.id}</td><td>${it.branch_id}</td><td>${it.customer_id}</td><td>${it.pet_id || ""}</td><td>${it.total_amount}</td><td>${it.paid_amount}</td><td>${it.status}</td></tr>`,
      )
      .join("");
    el.billBody.querySelectorAll("tr[data-id]").forEach((row) => {
      row.addEventListener("click", () => {
        el.billId.value = row.dataset.id || "";
      });
    });
  }

  async function loadInvoices() {
    const params = new URLSearchParams({ page: String(billPage), page_size: "20" });
    const data = await apiFetch(`/api/v1/billing/invoices?${params.toString()}`, { headers: { "Content-Type": "application/json" } });
    if (!data) {
      return;
    }
    billTotalPages = data.total_pages || 1;
    renderInvoiceRows(data.items || []);
    el.billMeta.textContent = `Trang ${data.page} / ${data.total_pages} - Tổng ${data.total} dòng`;
    el.billBack.disabled = data.page <= 1;
    el.billNext.disabled = data.page >= data.total_pages;
  }

  async function createManualInvoice() {
    const payload = {
      branch_id: Number(el.billBranch.value || 0),
      customer_id: Number(el.billCustomer.value || 0),
      pet_id: el.billPet.value ? Number(el.billPet.value) : null,
      description: el.billDesc.value || "Dịch vụ phát sinh",
      quantity: 1,
      unit_price: Number(el.billUnitPrice.value || 0),
      discount_amount: 0,
      note: el.billNote.value || "",
    };
    const data = await apiFetch("/api/v1/billing/invoices/manual", { method: "POST", body: JSON.stringify(payload) });
    if (!data) {
      return;
    }
    el.billId.value = String(data.id);
    setStatus("Đã tạo hóa đơn manual");
    await loadInvoices();
  }

  async function createInvoiceFromEncounter() {
    const encounterId = Number(el.billEncounter.value || 0);
    if (!encounterId) {
      setStatus("Cần nhập Encounter ID để tạo hóa đơn");
      return;
    }
    const payload = { encounter_id: encounterId, discount_amount: 0, note: el.billNote.value || "" };
    const data = await apiFetch("/api/v1/billing/invoices/from-encounter", { method: "POST", body: JSON.stringify(payload) });
    if (!data) {
      return;
    }
    el.billId.value = String(data.id);
    setStatus("Đã tạo hóa đơn từ hồ sơ khám");
    await loadInvoices();
  }

  async function createInvoiceFromGrooming() {
    const orderId = Number(el.billGroomingOrder.value || 0);
    if (!orderId) {
      setStatus("Cần nhập Grooming Order ID để tạo hóa đơn");
      return;
    }
    const payload = { grooming_order_id: orderId, discount_amount: 0, note: el.billNote.value || "" };
    const data = await apiFetch("/api/v1/billing/invoices/from-grooming", { method: "POST", body: JSON.stringify(payload) });
    if (!data) {
      return;
    }
    el.billId.value = String(data.id);
    setStatus("Đã tạo hóa đơn từ grooming");
    await loadInvoices();
  }

  async function payInvoice() {
    const id = Number(el.billId.value || 0);
    if (!id) {
      setStatus("Cần nhập Invoice ID để thu tiền");
      return;
    }
    const payload = {
      amount: Number(el.billAmount.value || 0),
      note: el.billNote.value || "",
    };
    const data = await apiFetch(`/api/v1/billing/invoices/${id}/payments`, { method: "POST", body: JSON.stringify(payload) });
    if (!data) {
      return;
    }
    setStatus("Đã thu tiền hóa đơn");
    await loadInvoices();
  }

  async function cancelInvoice() {
    const id = Number(el.billId.value || 0);
    if (!id) {
      setStatus("Cần nhập Invoice ID để hủy");
      return;
    }
    const data = await apiFetch(`/api/v1/billing/invoices/${id}/cancel`, { method: "POST", headers: { "Content-Type": "application/json" } });
    if (!data) {
      return;
    }
    setStatus("Đã hủy hóa đơn");
    await loadInvoices();
  }

  function currentEncounterId() {
    return Number(el.txEncounter.value || 0);
  }

  function renderRxRows(items) {
    if (!items.length) {
      el.txRxBody.innerHTML = '<tr><td colspan="5" class="muted">Không có dữ liệu</td></tr>';
      return;
    }
    el.txRxBody.innerHTML = items
      .map(
        (it) =>
          `<tr data-item-id="${it.inventory_item_id}"><td>${it.id}</td><td>${it.encounter_id}</td><td>${it.inventory_item_id}</td><td>${it.quantity}</td><td>${it.dosage || ""}</td></tr>`,
      )
      .join("");
    el.txRxBody.querySelectorAll("tr[data-item-id]").forEach((row) => {
      row.addEventListener("click", () => {
        el.invItemId.value = row.dataset.itemId || "";
      });
    });
  }

  async function loadPrescriptionItems() {
    const encounterId = currentEncounterId();
    if (!encounterId) {
      setStatus("Cần nhập Encounter ID để tải đơn thuốc");
      return;
    }
    const data = await apiFetch(`/api/v1/encounters/${encounterId}/prescriptions/items`, { headers: { "Content-Type": "application/json" } });
    if (!data) {
      return;
    }
    renderRxRows(data.items || []);
  }

  async function addPrescriptionItem() {
    const encounterId = currentEncounterId();
    const itemId = Number(el.txItem.value || 0);
    if (!encounterId || !itemId) {
      setStatus("Cần nhập Encounter ID và Item ID");
      return;
    }
    const payload = {
      inventory_item_id: itemId,
      dosage: el.txDosage.value || "",
      frequency: "2 lần/ngày",
      duration_days: 3,
      quantity: Number(el.txQty.value || 1),
      note: "",
    };
    const data = await apiFetch(`/api/v1/encounters/${encounterId}/prescriptions/items`, { method: "POST", body: JSON.stringify(payload) });
    if (!data) {
      return;
    }
    setStatus("Đã thêm mục đơn thuốc");
    await loadPrescriptionItems();
  }

  function renderInjectionRows(items) {
    if (!items.length) {
      el.txInjBody.innerHTML = '<tr><td colspan="5" class="muted">Không có dữ liệu</td></tr>';
      return;
    }
    el.txInjBody.innerHTML = items
      .map(
        (it) =>
          `<tr data-id="${it.id}" data-item="${it.inventory_item_id}"><td>${it.id}</td><td>${it.encounter_id}</td><td>${it.inventory_item_id}</td><td>${it.status}</td><td>${it.note || ""}</td></tr>`,
      )
      .join("");
    el.txInjBody.querySelectorAll("tr[data-id]").forEach((row) => {
      row.addEventListener("click", () => {
        el.txInjId.value = row.dataset.id || "";
        el.txInjItem.value = row.dataset.item || "";
      });
    });
  }

  async function loadInjections() {
    const encounterId = currentEncounterId();
    if (!encounterId) {
      setStatus("Cần nhập Encounter ID để tải y lệnh");
      return;
    }
    const data = await apiFetch(`/api/v1/encounters/${encounterId}/injections`, { headers: { "Content-Type": "application/json" } });
    if (!data) {
      return;
    }
    renderInjectionRows(data.items || []);
  }

  async function createInjection() {
    const encounterId = currentEncounterId();
    const itemId = Number(el.txInjItem.value || 0);
    if (!encounterId || !itemId) {
      setStatus("Cần nhập Encounter ID và Item ID chích");
      return;
    }
    const payload = { inventory_item_id: itemId, scheduled_at: null, note: el.txInjNote.value || "" };
    const data = await apiFetch(`/api/v1/encounters/${encounterId}/injections`, { method: "POST", body: JSON.stringify(payload) });
    if (!data) {
      return;
    }
    el.txInjId.value = String(data.id);
    setStatus("Đã tạo y lệnh chích");
    await loadInjections();
  }

  async function performInjection() {
    const injId = Number(el.txInjId.value || 0);
    if (!injId) {
      setStatus("Cần nhập Injection ID để xác nhận");
      return;
    }
    const payload = { performed_quantity: 0, note: el.txInjNote.value || "" };
    const data = await apiFetch(`/api/v1/injections/${injId}/perform`, { method: "POST", body: JSON.stringify(payload) });
    if (!data) {
      return;
    }
    setStatus("Đã xác nhận y lệnh chích");
    await loadInjections();
  }

  async function cancelInjection() {
    const injId = Number(el.txInjId.value || 0);
    if (!injId) {
      setStatus("Cần nhập Injection ID để hủy");
      return;
    }
    const payload = { note: el.txInjNote.value || "" };
    const data = await apiFetch(`/api/v1/injections/${injId}/cancel`, { method: "POST", body: JSON.stringify(payload) });
    if (!data) {
      return;
    }
    setStatus("Đã hủy y lệnh chích");
    await loadInjections();
  }

  function renderAttachmentRows(items) {
    if (!items.length) {
      el.txAttBody.innerHTML = '<tr><td colspan="5" class="muted">Không có dữ liệu</td></tr>';
      return;
    }
    el.txAttBody.innerHTML = items
      .map(
        (it) =>
          `<tr data-id="${it.id}"><td>${it.id}</td><td>${it.file_name}</td><td>${it.file_size}</td><td>${it.note || ""}</td><td><a href="${it.file_url}" target="_blank" rel="noopener">Mở</a></td></tr>`,
      )
      .join("");
    el.txAttBody.querySelectorAll("tr[data-id]").forEach((row) => {
      row.addEventListener("click", () => {
        el.txAttId.value = row.dataset.id || "";
      });
    });
  }

  async function loadAttachments() {
    const encounterId = currentEncounterId();
    if (!encounterId) {
      setStatus("Cần nhập Encounter ID để tải tệp");
      return;
    }
    const data = await apiFetch(`/api/v1/encounters/${encounterId}/attachments`, { headers: { "Content-Type": "application/json" } });
    if (!data) {
      return;
    }
    renderAttachmentRows(data.items || []);
  }

  async function uploadAttachment() {
    const encounterId = currentEncounterId();
    if (!encounterId) {
      setStatus("Cần nhập Encounter ID để tải tệp");
      return;
    }
    if (!el.txAttFile.files || !el.txAttFile.files.length) {
      setStatus("Bạn chưa chọn tệp tải lên");
      return;
    }
    const fd = new FormData();
    fd.append("note", el.txAttNote.value || "");
    fd.append("file", el.txAttFile.files[0]);
    const data = await apiUpload(`/api/v1/encounters/${encounterId}/attachments`, fd);
    if (!data) {
      return;
    }
    el.txAttId.value = String(data.id);
    setStatus("Đã tải tệp đính kèm");
    await loadAttachments();
  }

  async function deleteAttachment() {
    const attachmentId = Number(el.txAttId.value || 0);
    if (!attachmentId) {
      setStatus("Cần nhập Attachment ID để xóa");
      return;
    }
    const data = await apiFetch(`/api/v1/attachments/${attachmentId}`, { method: "DELETE", headers: { "Content-Type": "application/json" } });
    if (!data) {
      return;
    }
    setStatus("Đã xóa tệp đính kèm");
    await loadAttachments();
  }

  function renderInventoryBatchRows(items) {
    if (!items.length) {
      el.invBatchesBody.innerHTML = '<tr><td colspan="5" class="muted">Không có dữ liệu</td></tr>';
      return;
    }
    el.invBatchesBody.innerHTML = items
      .map(
        (it) =>
          `<tr data-id="${it.id}" data-item-id="${it.item_id}"><td>${it.id}</td><td>${it.item_id}</td><td>${it.batch_code}</td><td>${it.expiry_date || ""}</td><td>${it.quantity_on_hand}</td></tr>`,
      )
      .join("");
    el.invBatchesBody.querySelectorAll("tr[data-id]").forEach((row) => {
      row.addEventListener("click", () => {
        el.invIssueBatchId.value = row.dataset.id || "";
        el.invItemId.value = row.dataset.itemId || "";
      });
    });
  }

  async function loadInventoryBatches() {
    const params = new URLSearchParams({ page: String(invBatchPage), page_size: "20" });
    const data = await apiFetch(`/api/v1/inventory/batches?${params.toString()}`, { headers: { "Content-Type": "application/json" } });
    if (!data) {
      return;
    }
    invBatchTotalPages = data.total_pages || 1;
    renderInventoryBatchRows(data.items || []);
    el.invBatchesMeta.textContent = `Trang ${data.page} / ${data.total_pages} - Tổng ${data.total} dòng`;
    el.invBatchesBack.disabled = data.page <= 1;
    el.invBatchesNext.disabled = data.page >= data.total_pages;
  }

  async function receiveInventoryBatch() {
    const payload = {
      item_id: Number(el.invItemId.value || 0),
      batch_code: el.invBatchCode.value || "BATCH-V2",
      expiry_date: el.invExpiry.value || null,
      quantity_on_hand: Number(el.invQtyIn.value || 0),
      cost_price: Number(el.invCost.value || 0),
      note: el.invNote.value || "",
    };
    const data = await apiFetch("/api/v1/inventory/batches", { method: "POST", body: JSON.stringify(payload) });
    if (!data) {
      return;
    }
    el.invIssueBatchId.value = String(data.id);
    setStatus("Đã nhập lô hàng");
    await loadInventoryBatches();
    await loadInventoryTxns();
  }

  function renderInventoryTxnRows(items) {
    if (!items.length) {
      el.invTxnsBody.innerHTML = '<tr><td colspan="6" class="muted">Không có dữ liệu</td></tr>';
      return;
    }
    el.invTxnsBody.innerHTML = items
      .map(
        (it) =>
          `<tr><td>${it.id}</td><td>${it.item_id}</td><td>${it.batch_id || ""}</td><td>${it.txn_type}</td><td>${it.quantity}</td><td>${it.note || ""}</td></tr>`,
      )
      .join("");
  }

  async function loadInventoryTxns() {
    const params = new URLSearchParams({ page: String(invTxnPage), page_size: "20" });
    const data = await apiFetch(`/api/v1/inventory/txns?${params.toString()}`, { headers: { "Content-Type": "application/json" } });
    if (!data) {
      return;
    }
    invTxnTotalPages = data.total_pages || 1;
    renderInventoryTxnRows(data.items || []);
    el.invTxnsMeta.textContent = `Trang ${data.page} / ${data.total_pages} - Tổng ${data.total} dòng`;
    el.invTxnsBack.disabled = data.page <= 1;
    el.invTxnsNext.disabled = data.page >= data.total_pages;
  }

  async function issueInventory() {
    const payload = {
      batch_id: Number(el.invIssueBatchId.value || 0),
      quantity: Number(el.invQtyOut.value || 0),
      note: el.invNote.value || "",
    };
    const data = await apiFetch("/api/v1/inventory/txns/issue", { method: "POST", body: JSON.stringify(payload) });
    if (!data) {
      return;
    }
    setStatus("Đã xuất kho theo lô");
    await loadInventoryBatches();
    await loadInventoryTxns();
  }

  el.login.addEventListener("click", apiLogin);
  el.search.addEventListener("click", () => {
    customerPage = 1;
    loadCustomers();
  });
  el.back.addEventListener("click", () => {
    if (customerPage > 1) {
      customerPage -= 1;
      loadCustomers();
    }
  });
  el.next.addEventListener("click", () => {
    if (customerPage < customerTotalPages) {
      customerPage += 1;
      loadCustomers();
    }
  });
  el.customerCreate.addEventListener("click", createCustomer);
  el.customerUpdate.addEventListener("click", updateCustomer);
  el.customerDelete.addEventListener("click", deleteCustomer);

  el.encSearch.addEventListener("click", () => {
    encounterPage = 1;
    loadEncounters();
  });
  el.encBack.addEventListener("click", () => {
    if (encounterPage > 1) {
      encounterPage -= 1;
      loadEncounters();
    }
  });
  el.encNext.addEventListener("click", () => {
    if (encounterPage < encounterTotalPages) {
      encounterPage += 1;
      loadEncounters();
    }
  });
  el.encCreate.addEventListener("click", createEncounter);
  el.encUpdate.addEventListener("click", updateEncounter);
  el.encDelete.addEventListener("click", deleteEncounter);

  el.gsLoad.addEventListener("click", () => {
    groomingServicePage = 1;
    loadGroomingServices();
  });
  el.gsBack.addEventListener("click", () => {
    if (groomingServicePage > 1) {
      groomingServicePage -= 1;
      loadGroomingServices();
    }
  });
  el.gsNext.addEventListener("click", () => {
    if (groomingServicePage < groomingServiceTotalPages) {
      groomingServicePage += 1;
      loadGroomingServices();
    }
  });
  el.gsCreate.addEventListener("click", createGroomingService);
  el.gsUpdate.addEventListener("click", updateGroomingService);
  el.gsDelete.addEventListener("click", deleteGroomingService);

  el.goLoad.addEventListener("click", () => {
    groomingOrderPage = 1;
    loadGroomingOrders();
  });
  el.goBack.addEventListener("click", () => {
    if (groomingOrderPage > 1) {
      groomingOrderPage -= 1;
      loadGroomingOrders();
    }
  });
  el.goNext.addEventListener("click", () => {
    if (groomingOrderPage < groomingOrderTotalPages) {
      groomingOrderPage += 1;
      loadGroomingOrders();
    }
  });
  el.goCreate.addEventListener("click", createGroomingOrder);
  el.goAddItem.addEventListener("click", addGroomingOrderItem);
  el.goUpdateStatus.addEventListener("click", updateGroomingOrderStatus);

  el.billLoad.addEventListener("click", () => {
    billPage = 1;
    loadInvoices();
  });
  el.billBack.addEventListener("click", () => {
    if (billPage > 1) {
      billPage -= 1;
      loadInvoices();
    }
  });
  el.billNext.addEventListener("click", () => {
    if (billPage < billTotalPages) {
      billPage += 1;
      loadInvoices();
    }
  });
  el.billCreateManual.addEventListener("click", createManualInvoice);
  el.billCreateEncounter.addEventListener("click", createInvoiceFromEncounter);
  el.billCreateGrooming.addEventListener("click", createInvoiceFromGrooming);
  el.billPay.addEventListener("click", payInvoice);
  el.billCancel.addEventListener("click", cancelInvoice);

  el.txRxAdd.addEventListener("click", addPrescriptionItem);
  el.txRxLoad.addEventListener("click", loadPrescriptionItems);
  el.txInjCreate.addEventListener("click", createInjection);
  el.txInjPerform.addEventListener("click", performInjection);
  el.txInjCancel.addEventListener("click", cancelInjection);
  el.txInjLoad.addEventListener("click", loadInjections);
  el.txAttUpload.addEventListener("click", uploadAttachment);
  el.txAttDelete.addEventListener("click", deleteAttachment);
  el.txAttLoad.addEventListener("click", loadAttachments);

  el.invReceive.addEventListener("click", receiveInventoryBatch);
  el.invLoadBatches.addEventListener("click", () => {
    invBatchPage = 1;
    loadInventoryBatches();
  });
  el.invBatchesBack.addEventListener("click", () => {
    if (invBatchPage > 1) {
      invBatchPage -= 1;
      loadInventoryBatches();
    }
  });
  el.invBatchesNext.addEventListener("click", () => {
    if (invBatchPage < invBatchTotalPages) {
      invBatchPage += 1;
      loadInventoryBatches();
    }
  });
  el.invIssue.addEventListener("click", issueInventory);
  el.invLoadTxns.addEventListener("click", () => {
    invTxnPage = 1;
    loadInventoryTxns();
  });
  el.invTxnsBack.addEventListener("click", () => {
    if (invTxnPage > 1) {
      invTxnPage -= 1;
      loadInventoryTxns();
    }
  });
  el.invTxnsNext.addEventListener("click", () => {
    if (invTxnPage < invTxnTotalPages) {
      invTxnPage += 1;
      loadInventoryTxns();
    }
  });
})();
