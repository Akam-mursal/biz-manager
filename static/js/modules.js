// ---- Module render functions ----
// Each renders into #app-content. Nav highlighting handled by app.js.

// =============== DASHBOARD ===============
async function renderDashboard() {
  const el = document.getElementById("app-content");
  el.innerHTML = '<div class="muted center">Inapakia...</div>';
  try {
    const d = await api("/dashboard");
    const settings = await api("/settings");
    CURRENCY = settings.currency || "TSh";
    el.innerHTML = `
      <div class="kpi-grid">
        ${kpi("Mauzo Leo", money(d.sales_today))}
        ${kpi("Mauzo Wiki", money(d.sales_week), "blue")}
        ${kpi("Mauzo Mwezi", money(d.sales_month), "blue")}
        ${kpi("Jumla Mauzo", money(d.total_sales), "green")}
        ${kpi("Jumla Manunuzi", money(d.total_purchases), "red")}
        ${kpi("Faida (Mwezi)", money(d.net_profit), d.net_profit >= 0 ? "green" : "red")}
        ${kpi("Faida Ghafi", money(d.gross_profit), "green")}
        ${kpi("Fedha Zinazopatikana", money(d.cash_available))}
        ${kpi("Madeni (Unadai)", money(d.debts_receivable), "amber")}
        ${kpi("Madeni (Unadaiwa)", money(d.debts_payable), "red")}
        ${kpi("Kodi (VAT)", money(d.tax_payable), "purple")}
        ${kpi("Thamani ya Bohari", money(d.inventory_value))}
      </div>
      <div class="grid-2">
        <div class="card"><h3>Mwenendo wa Mauzo (Miezi 6)</h3>
          <div class="chart-box"><canvas id="salesChart"></canvas></div></div>
        <div class="card"><h3>Mwenendo wa Manunuzi (Miezi 6)</h3>
          <div class="chart-box"><canvas id="purchaseChart"></canvas></div></div>
      </div>
      ${d.low_stock_count > 0 ? `<div class="card"><h3>Bidhaa Zilizopungua (${d.low_stock_count})</h3>${table(
        ["Bidhaa","Hisa","Kiwango cha Agizo"],
        d.low_stock.map(p => `<tr><td>${esc(p.name)}</td><td class="neg">${num(p.quantity)}</td>
          <td>${num(p.reorder_level)}</td></tr>`)
      )}</div>` : ""}`;

    _chart("salesChart", d.sales_trend.labels, d.sales_trend.values, "Mauzo", "#0d9488");
    _chart("purchaseChart", d.purchase_trend.labels, d.purchase_trend.values, "Manunuzi", "#dc2626");
  } catch (e) { el.innerHTML = `<div class="empty neg">${esc(e.message)}</div>`; }
}

const _charts = {};
function _chart(id, labels, data, label, color) {
  if (_charts[id]) _charts[id].destroy();
  const ctx = document.getElementById(id);
  if (!ctx) return;
  _charts[id] = new Chart(ctx, {
    type: "bar",
    data: { labels, datasets: [{ label, data, backgroundColor: color + "cc",
      borderColor: color, borderWidth: 1, borderRadius: 5 }] },
    options: { responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } },
  });
}

// =============== INVENTORY ===============
async function renderInventory() {
  const el = document.getElementById("app-content");
  el.innerHTML = '<div class="muted center">Inapakia...</div>';
  try {
    const [products, categories, suppliers] = await Promise.all([
      api("/products"), api("/categories"), api("/suppliers"),
    ]);
    el.innerHTML = `
      <div class="toolbar">
        <input class="search" placeholder="Tafuta bidhaa..." id="prodSearch" />
        <div class="btn-row">
          ${Auth.can("storekeeper","accountant") ? '<button class="btn" id="addCat">+ Kategoria</button>' : ""}
          ${Auth.can("storekeeper","accountant") ? '<button class="btn" id="addProd">+ Bidhaa</button>' : ""}
        </div>
      </div>
      <div class="card" id="prodTable"></div>`;
    _renderProdTable(products);

    document.getElementById("prodSearch").addEventListener("input", async (e) => {
      const s = e.target.value.trim();
      const list = s ? await api("/products?search=" + encodeURIComponent(s)) : await api("/products");
      _renderProdTable(list);
    });

    const addProd = document.getElementById("addProd");
    if (addProd) addProd.onclick = () => _prodForm(null, categories, suppliers);
    const addCat = document.getElementById("addCat");
    if (addCat) addCat.onclick = () => _catForm();
  } catch (e) { el.innerHTML = `<div class="empty neg">${esc(e.message)}</div>`; }
}

function _renderProdTable(products) {
  document.getElementById("prodTable").innerHTML = table(
    ["Bidhaa","SKU","Kategoria","Bei Kununua","Bei Kuuza","Hisa","Reorder","Hali",""],
    products.map(p => `<tr>
      <td><strong>${esc(p.name)}</strong></td><td>${esc(p.sku || "-")}</td>
      <td>${esc(p.category || "-")}</td><td>${money(p.buying_price)}</td>
      <td>${money(p.selling_price)}</td><td>${num(p.quantity)}</td>
      <td>${num(p.reorder_level)}</td>
      <td>${p.low_stock ? '<span class="tag low">LOW</span>' : '<span class="tag paid">OK</span>'}</td>
      <td>${Auth.can("storekeeper","accountant") ? `<button class="btn sm gray" data-edit="${p.id}">Edit</button>
        <button class="btn sm outline" data-stock="${p.id}">Stock</button>` : ""}</td></tr>`)
  );
  document.querySelectorAll("[data-edit]").forEach(b => b.onclick = async () => {
    const p = await api("/products/" + b.dataset.edit);
    const cats = await api("/categories");
    const supps = await api("/suppliers");
    _prodForm(p, cats, supps);
  });
  document.querySelectorAll("[data-stock]").forEach(b => b.onclick = () => _stockForm(b.dataset.stock));
}

function _prodForm(product, categories, suppliers) {
  const isNew = !product;
  const html = `<div class="form-grid three">
    <div><label>Jina *</label><input name="name" value="${esc(product?.name || "")}" /></div>
    <div><label>SKU</label><input name="sku" value="${esc(product?.sku || "")}" /></div>
    <div><label>Barcode</label><input name="barcode" value="${esc(product?.barcode || "")}" /></div>
    <div><label>Bei Kununua</label><input name="buying_price" type="number" value="${product?.buying_price ?? ""}" /></div>
    <div><label>Bei Kuuza</label><input name="selling_price" type="number" value="${product?.selling_price ?? ""}" /></div>
    <div><label>Idadi (hisa)</label><input name="quantity" type="number" value="${product?.quantity ?? 0}" ${!isNew ? "disabled" : ""} /></div>
    <div><label>Reorder Level</label><input name="reorder_level" type="number" value="${product?.reorder_level ?? ""}" /></div>
    <div><label>Kategoria</label><select name="category_id"><option value="">-- Chagua --</option>
      ${categories.map(c => `<option value="${c.id}" ${product?.category_id === c.id ? "selected" : ""}>${esc(c.name)}</option>`).join("")}</select></div>
    <div><label>Msambazaji</label><select name="supplier_id"><option value="">-- Chagua --</option>
      ${suppliers.map(s => `<option value="${s.id}" ${product?.supplier_id === s.id ? "selected" : ""}>${esc(s.name)}</option>`).join("")}</select></div>
    <div><label>Expiry Date</label><input name="expiry_date" type="date" value="${product?.expiry_date || ""}" /></div>
  </div>
  <div style="margin-top:18px">
    <button class="btn" id="saveProd">${isNew ? "Hifadhi" : "Sasisha"}</button>
  </div>`;
  modal(isNew ? "Bidhaa Mpya" : "Hariri Bidhaa", html, { wide: true, onMount: (el) => {
    el.querySelector("#saveProd").onclick = async () => {
      const vals = formValues(el);
      try {
        if (isNew) await api("/products", { method: "POST", body: vals });
        else await api("/products/" + product.id, { method: "PUT", body: vals });
        closeModal(); toast(isNew ? "Bidhaa imeongezwa" : "Bidhaa imesasishwa"); renderInventory();
      } catch (e) { toast(e.message, "err"); }
    };
  }});
}

function _catForm() {
  modal("Kategoria Mpya", `<label>Jina</label><input name="name" />
    <div style="margin-top:14px"><button class="btn" id="saveCat">Hifadhi</button></div>`, {
    onMount: (el) => {
      el.querySelector("#saveCat").onclick = async () => {
        try {
          await api("/categories", { method: "POST", body: formValues(el) });
          closeModal(); toast("Kategoria imeongezwa");
        } catch (e) { toast(e.message, "err"); }
      };
    }
  });
}

function _stockForm(productId) {
  modal("Ongeza / Punguza Hisa", `
    <div class="form-grid">
      <div><label>Aina</label><select name="movement_type">
        <option value="in">Stock In</option><option value="out">Stock Out</option></select></div>
      <div><label>Kiasi</label><input name="quantity" type="number" /></div>
      <div><label>Rejea (reference)</label><input name="reference" /></div>
      <div><label>Maelezo</label><input name="note" /></div>
    </div>
    <div style="margin-top:14px"><button class="btn" id="saveStock">Hifadhi</button></div>`, {
    onMount: (el) => {
      el.querySelector("#saveStock").onclick = async () => {
        try {
          await api("/products/" + productId + "/stock", { method: "POST", body: formValues(el) });
          closeModal(); toast("Hisa imesasishwa"); renderInventory();
        } catch (e) { toast(e.message, "err"); }
      };
    }
  });
}

// =============== PURCHASES ===============
async function renderPurchases() {
  const el = document.getElementById("app-content");
  el.innerHTML = '<div class="muted center">Inapakia...</div>';
  try {
    const purchases = await api("/purchases");
    el.innerHTML = `
      <div class="toolbar">
        <div></div>
        ${Auth.can("storekeeper","accountant") ? '<button class="btn" id="newPurchase">+ Manunuzi Mapya</button>' : ""}
      </div>
      <div class="card">${table(
        ["Invoice","Msambazaji","Tarehe","Jumla","Imelipwa","Salio","Hali"],
        purchases.map(p => `<tr><td>${esc(p.invoice_number)}</td><td>${esc(p.supplier || "-")}</td>
          <td>${p.date}</td><td>${money(p.total_amount)}</td><td>${money(p.paid_amount)}</td>
          <td>${money(p.balance)}</td><td>${statusTag(p.status)}</td></tr>`)
      )}</div>`;
    const nb = document.getElementById("newPurchase");
    if (nb) nb.onclick = () => _purchaseForm();
  } catch (e) { el.innerHTML = `<div class="empty neg">${esc(e.message)}</div>`; }
}

async function _purchaseForm() {
  const [products, suppliers] = await Promise.all([api("/products"), api("/suppliers")]);
  let items = [];
  const html = `
    <div class="form-grid">
      <div><label>Invoice #</label><input name="invoice_number" /></div>
      <div><label>Msambazaji</label><select name="supplier_id"><option value="">-- Chagua --</option>
        ${suppliers.map(s => `<option value="${s.id}">${esc(s.name)}</option>`).join("")}</select></div>
      <div><label>Tarehe</label><input name="date" type="date" value="${today()}" /></div>
      <div><label>Imelipwa</label><input name="paid_amount" type="number" value="0" /></div>
      <div><label>Njia</label><select name="method"><option value="cash">Cash</option>
        <option value="bank">Bank</option></select></div>
      <div><label>Kodi (VAT)</label><label style="display:inline"><input type="checkbox" name="apply_tax" /> Weka VAT</label></div>
    </div>
    <h4 style="margin:14px 0 6px">Bidhaa</h4>
    <div id="poItems"></div>
    <button class="btn sm outline" id="poAdd" style="margin:8px 0">+ Bidhaa</button>
    <div style="margin-top:14px"><button class="btn" id="savePO">Hifadhi Manunuzi</button></div>`;
  modal("Manunuzi Mapya", html, { wide: true, onMount: (el) => {
    const renderItems = () => {
      el.querySelector("#poItems").innerHTML = `<table class="line-items"><thead>
        <tr><th>Bidhaa</th><th>Kiasi</th><th>Bei</th><th>Jumla</th><th></th></tr></thead>
        <tbody>${items.map((it, i) => `<tr>
          <td><select data-i="${i}" data-f="product_id">${products.map(p =>
            `<option value="${p.id}" ${p.id === it.product_id ? "selected" : ""}>${esc(p.name)}</option>`).join("")}</select></td>
          <td><input data-i="${i}" data-f="quantity" type="number" inputmode="decimal" value="${it.quantity}" /></td>
          <td><input data-i="${i}" data-f="unit_cost" type="number" inputmode="decimal" value="${it.unit_cost}" /></td>
          <td data-total="${i}">${money(it.quantity * it.unit_cost)}</td>
          <td><button class="btn sm danger" data-rm="${i}">&times;</button></td></tr>`).join("")}</tbody></table>`;
      el.querySelectorAll("[data-f]").forEach(inp => inp.oninput = () => {
        const idx = Number(inp.dataset.i);
        items[idx][inp.dataset.f] = Number(inp.value);
        const cell = el.querySelector(`[data-total="${idx}"]`);
        if (cell) cell.textContent = money(items[idx].quantity * items[idx].unit_cost);
      });
      el.querySelectorAll("[data-rm]").forEach(b => b.onclick = () => { items.splice(Number(b.dataset.rm), 1); renderItems(); });
    };
    el.querySelector("#poAdd").onclick = () => {
      items.push({ product_id: products[0]?.id, quantity: 1, unit_cost: products[0]?.buying_price || 0 });
      renderItems();
    };
    el.querySelector("#savePO").onclick = async () => {
      const vals = formValues(el);
      vals.items = items;
      try {
        await api("/purchases", { method: "POST", body: vals });
        closeModal(); toast("Manunuzi yamehifadhiwa"); renderPurchases();
      } catch (e) { toast(e.message, "err"); }
    };
    renderItems();
  }});
}

// =============== SALES ===============
async function renderSales() {
  const el = document.getElementById("app-content");
  el.innerHTML = '<div class="muted center">Inapakia...</div>';
  try {
    const sales = await api("/sales");
    el.innerHTML = `
      <div class="toolbar">
        <div></div>
        ${Auth.can("cashier","accountant") ? '<button class="btn" id="newSale">+ Mauzo Mapya</button>' : ""}
      </div>
      <div class="card">${table(
        ["Invoice","Mteja","Tarehe","Jumla","Imelipwa","Salio","Hali"],
        sales.map(s => `<tr><td>${esc(s.invoice_number)}</td><td>${esc(s.customer || "-")}</td>
          <td>${s.date}</td><td>${money(s.total)}</td><td>${money(s.paid_amount)}</td>
          <td>${money(s.balance)}</td><td>${statusTag(s.payment_status)}</td></tr>`)
      )}</div>`;
    const nb = document.getElementById("newSale");
    if (nb) nb.onclick = () => _saleForm();
  } catch (e) { el.innerHTML = `<div class="empty neg">${esc(e.message)}</div>`; }
}

async function _saleForm() {
  const [products, customers] = await Promise.all([api("/products"), api("/customers")]);
  let items = [];
  const html = `
    <div class="form-grid">
      <div><label>Invoice #</label><input name="invoice_number" /></div>
      <div><label>Mteja</label><select name="customer_id"><option value="">-- Walk-in --</option>
        ${customers.map(c => `<option value="${c.id}">${esc(c.name)}</option>`).join("")}</select></div>
      <div><label>Tarehe</label><input name="date" type="date" value="${today()}" /></div>
      <div><label>Punguzo (Discount)</label><input name="discount" type="number" value="0" /></div>
      <div><label>Imelipwa</label><input name="paid_amount" type="number" value="0" /></div>
      <div><label>Njia</label><select name="method"><option value="cash">Cash</option>
        <option value="bank">Bank</option></select></div>
      <div><label>Kodi (VAT)</label><label style="display:inline"><input type="checkbox" name="apply_tax" /> Weka VAT</label></div>
    </div>
    <h4 style="margin:14px 0 6px">Bidhaa</h4>
    <div id="soItems"></div>
    <button class="btn sm outline" id="soAdd" style="margin:8px 0">+ Bidhaa</button>
    <div style="margin-top:14px"><button class="btn" id="saveSO">Hifadhi Mauzo</button></div>`;
  modal("Mauzo Mapya", html, { wide: true, onMount: (el) => {
    const renderItems = () => {
      el.querySelector("#soItems").innerHTML = `<table class="line-items"><thead>
        <tr><th>Bidhaa</th><th>Kiasi</th><th>Bei</th><th>Jumla</th><th></th></tr></thead>
        <tbody>${items.map((it, i) => `<tr>
          <td><select data-i="${i}" data-f="product_id">${products.map(p =>
            `<option value="${p.id}" ${p.id === it.product_id ? "selected" : ""}>${esc(p.name)}</option>`).join("")}</select></td>
          <td><input data-i="${i}" data-f="quantity" type="number" inputmode="decimal" value="${it.quantity}" /></td>
          <td><input data-i="${i}" data-f="unit_price" type="number" inputmode="decimal" value="${it.unit_price}" /></td>
          <td data-total="${i}">${money(it.quantity * it.unit_price)}</td>
          <td><button class="btn sm danger" data-rm="${i}">&times;</button></td></tr>`).join("")}</tbody></table>`;
      const updateTotal = (idx) => {
        const cell = el.querySelector(`[data-total="${idx}"]`);
        if (cell) cell.textContent = money(items[idx].quantity * items[idx].unit_price);
      };
      // Typed inputs (quantity/price): update model + total cell only, keep focus.
      el.querySelectorAll('input[data-f]').forEach(inp => inp.oninput = () => {
        const idx = Number(inp.dataset.i);
        items[idx][inp.dataset.f] = Number(inp.value);
        updateTotal(idx);
      });
      // Product select: auto-fill price, update price input + total without full re-render.
      el.querySelectorAll('select[data-f="product_id"]').forEach(sel => sel.onchange = () => {
        const idx = Number(sel.dataset.i);
        items[idx].product_id = Number(sel.value);
        const prod = products.find(p => p.id === items[idx].product_id);
        if (prod) items[idx].unit_price = prod.selling_price || 0;
        const priceInp = el.querySelector(`input[data-i="${idx}"][data-f="unit_price"]`);
        if (priceInp) priceInp.value = items[idx].unit_price;
        updateTotal(idx);
      });
      el.querySelectorAll("[data-rm]").forEach(b => b.onclick = () => { items.splice(Number(b.dataset.rm), 1); renderItems(); });
    };
    el.querySelector("#soAdd").onclick = () => {
      items.push({ product_id: products[0]?.id, quantity: 1, unit_price: products[0]?.selling_price || 0 });
      renderItems();
    };
    el.querySelector("#saveSO").onclick = async () => {
      const vals = formValues(el);
      vals.items = items;
      try {
        await api("/sales", { method: "POST", body: vals });
        closeModal(); toast("Mauzo yamehifadhiwa"); renderSales();
      } catch (e) { toast(e.message, "err"); }
    };
    renderItems();
  }});
}

// =============== SUPPLIERS ===============
async function renderSuppliers() {
  const el = document.getElementById("app-content");
  el.innerHTML = '<div class="muted center">Inapakia...</div>';
  try {
    const suppliers = await api("/suppliers");
    el.innerHTML = `
      <div class="toolbar"><div></div>
        ${Auth.can("storekeeper","accountant") ? '<button class="btn" id="addSupp">+ Msambazaji</button>' : ""}</div>
      <div class="card">${table(
        ["Jina","Simu","Email","Deni"],
        suppliers.map(s => `<tr><td><a href="#" data-stmt="${s.id}">${esc(s.name)}</a></td>
          <td>${esc(s.phone || "-")}</td><td>${esc(s.email || "-")}</td>
          <td class="${s.total_debt > 0 ? "neg" : ""}">${money(s.total_debt)}</td></tr>`)
      )}</div>`;
    const ab = document.getElementById("addSupp");
    if (ab) ab.onclick = () => _contactForm("supplier");
    el.querySelectorAll("[data-stmt]").forEach(a => a.onclick = async (e) => {
      e.preventDefault();
      const data = await api("/suppliers/" + a.dataset.stmt + "/statement");
      _showStatement("Msambazaji: " + data.supplier.name, data, "purchases");
    });
  } catch (e) { el.innerHTML = `<div class="empty neg">${esc(e.message)}</div>`; }
}

// =============== CUSTOMERS ===============
async function renderCustomers() {
  const el = document.getElementById("app-content");
  el.innerHTML = '<div class="muted center">Inapakia...</div>';
  try {
    const customers = await api("/customers");
    el.innerHTML = `
      <div class="toolbar"><div></div>
        ${Auth.can("cashier","accountant") ? '<button class="btn" id="addCust">+ Mteja</button>' : ""}</div>
      <div class="card">${table(
        ["Jina","Simu","Email","Deni"],
        customers.map(c => `<tr><td><a href="#" data-cstmt="${c.id}">${esc(c.name)}</a></td>
          <td>${esc(c.phone || "-")}</td><td>${esc(c.email || "-")}</td>
          <td class="${c.total_debt > 0 ? "neg" : ""}">${money(c.total_debt)}</td></tr>`)
      )}</div>`;
    const ab = document.getElementById("addCust");
    if (ab) ab.onclick = () => _contactForm("customer");
    el.querySelectorAll("[data-cstmt]").forEach(a => a.onclick = async (e) => {
      e.preventDefault();
      const data = await api("/customers/" + a.dataset.cstmt + "/statement");
      _showStatement("Mteja: " + data.customer.name, data, "sales");
    });
  } catch (e) { el.innerHTML = `<div class="empty neg">${esc(e.message)}</div>`; }
}

function _contactForm(type) {
  const isSupp = type === "supplier";
  modal(isSupp ? "Msambazaji Mpya" : "Mteja Mpya", `
    <div class="form-grid">
      <div><label>Jina *</label><input name="name" /></div>
      <div><label>Simu</label><input name="phone" /></div>
      <div><label>Email</label><input name="email" /></div>
      <div><label>Anwani</label><input name="address" /></div>
    </div>
    <div style="margin-top:14px"><button class="btn" id="saveContact">Hifadhi</button></div>`, {
    onMount: (el) => {
      el.querySelector("#saveContact").onclick = async () => {
        try {
          await api("/" + (isSupp ? "suppliers" : "customers"), { method: "POST", body: formValues(el) });
          closeModal(); toast("Imehifadhiwa");
          isSupp ? renderSuppliers() : renderCustomers();
        } catch (e) { toast(e.message, "err"); }
      };
    }
  });
}

function _showStatement(title, data, txType) {
  const rows = (txType === "purchases" ? data.purchases : data.sales).map(t => `<tr>
    <td>${t.invoice_number || "-"}</td><td>${t.date}</td><td>${money(t.total_amount || t.total)}</td>
    <td>${money(t.paid_amount)}</td><td>${money(t.balance)}</td><td>${statusTag(t.status || t.payment_status)}</td></tr>`);
  const payRows = data.payments.map(p => `<tr><td>${p.date}</td><td>${money(p.amount)}</td>
    <td>${esc(p.method)}</td><td>${esc(p.note || "-")}</td></tr>`);
  modal(title, `
    <div class="kpi-grid" style="margin-bottom:14px">
      ${kpi("Jumla", money(data.total_purchases || data.total_sales))}
      ${kpi("Imelipwa", money(data.total_paid), "green")}
      ${kpi("Salio", money(data.balance), "red")}
    </div>
    <h4>Manunuzi / Mauzo</h4>
    ${table(["Invoice","Tarehe","Jumla","Imelipwa","Salio","Hali"], rows)}
    <h4 style="margin-top:16px">Malipo</h4>
    ${table(["Tarehe","Kiasi","Njia","Maelezo"], payRows)}
  `, { wide: true });
}

// =============== EXPENSES ===============
async function renderExpenses() {
  const el = document.getElementById("app-content");
  el.innerHTML = '<div class="muted center">Inapakia...</div>';
  try {
    const expenses = await api("/expenses");
    const total = expenses.reduce((s, e) => s + e.amount, 0);
    el.innerHTML = `
      <div class="toolbar"><div><strong>Jumla: ${money(total)}</strong></div>
        ${Auth.can("accountant") ? '<button class="btn" id="addExp">+ Matumizi</button>' : ""}</div>
      <div class="card">${table(
        ["Tarehe","Kategoria","Maelezo","Kiasi","Njia"],
        expenses.map(e => `<tr><td>${e.date}</td><td>${esc(e.category)}</td>
          <td>${esc(e.description || "-")}</td><td>${money(e.amount)}</td>
          <td>${esc(e.method)}</td></tr>`)
      )}</div>`;
    const ab = document.getElementById("addExp");
    if (ab) ab.onclick = () => _expenseForm();
  } catch (e) { el.innerHTML = `<div class="empty neg">${esc(e.message)}</div>`; }
}

function _expenseForm() {
  modal("Matumizi Mapya", `
    <div class="form-grid">
      <div><label>Kategoria</label><input name="category" placeholder="Kodi, Kodi, Mshahara..." /></div>
      <div><label>Maelezo</label><input name="description" /></div>
      <div><label>Kiasi *</label><input name="amount" type="number" /></div>
      <div><label>Tarehe</label><input name="date" type="date" value="${today()}" /></div>
      <div><label>Njia</label><select name="method"><option value="cash">Cash</option>
        <option value="bank">Bank</option></select></div>
    </div>
    <div style="margin-top:14px"><button class="btn" id="saveExp">Hifadhi</button></div>`, {
    onMount: (el) => {
      el.querySelector("#saveExp").onclick = async () => {
        try {
          await api("/expenses", { method: "POST", body: formValues(el) });
          closeModal(); toast("Matumizi yamehifadhiwa"); renderExpenses();
        } catch (e) { toast(e.message, "err"); }
      };
    }
  });
}

// =============== REPORTS (Tax, Profit, Cashflow, Allocation) ===============
async function renderReports() {
  const el = document.getElementById("app-content");
  el.innerHTML = '<div class="muted center">Inapakia...</div>';
  try {
    const [tax, profit, cashflow, alloc] = await Promise.all([
      api("/reports/tax"), api("/reports/profit"), api("/reports/cashflow"), api("/reports/allocation"),
    ]);
    el.innerHTML = `
      <div class="kpi-grid">
        ${kpi("Mauzo Halisi", money(profit.net_sales), "green")}
        ${kpi("COGS", money(profit.cogs), "red")}
        ${kpi("Faida Ghafi", money(profit.gross_profit), "green")}
        ${kpi("Matumizi", money(profit.expenses), "red")}
        ${kpi("Kodi (Net Tax)", money(profit.net_tax), "purple")}
        ${kpi("Faida Halisi", money(profit.net_profit), profit.net_profit >= 0 ? "green" : "red")}
        ${kpi("Profit Margin", profit.profit_margin + "%")}
      </div>
      <div class="grid-2">
        <div class="card"><h3>Kodi (Tax) <span class="muted" style="font-size:12px">VAT ${tax.vat_percent}%</span></h3>
          ${table(null, [
            `<tr><td>Output Tax (Mauzo)</td><td class="right">${money(tax.output_tax)}</td></tr>`,
            `<tr><td>Input Tax (Manunuzi)</td><td class="right">${money(tax.input_tax)}</td></tr>`,
            `<tr><td><strong>Net Tax Payable</strong></td><td class="right"><strong>${money(tax.net_tax_payable)}</strong></td></tr>`,
          ])}</div>
        <div class="card"><h3>Cashflow</h3>
          ${table(null, [
            `<tr><td>Cash Inflow</td><td class="right pos">${money(cashflow.inflow)}</td></tr>`,
            `<tr><td>Cash Outflow</td><td class="right neg">${money(cashflow.outflow)}</td></tr>`,
            `<tr><td><strong>Net Cashflow</strong></td><td class="right"><strong>${money(cashflow.net_cashflow)}</strong></td></tr>`,
            `<tr><td>Cash Balance</td><td class="right">${money(cashflow.cash_balance)}</td></tr>`,
            `<tr><td>Bank Balance</td><td class="right">${money(cashflow.bank_balance)}</td></tr>`,
          ])}</div>
      </div>
      <div class="card">
        <h3>Ugawaji wa Faida (Smart Allocation)</h3>
        <p class="muted" style="margin-bottom:10px">Faida halisi: <strong>${money(alloc.net_profit)}</strong></p>
        <div class="alloc-bar">
          <div style="width:${alloc.percentages.reinvestment}%;background:#0d9488" title="Reinvestment"></div>
          <div style="width:${alloc.percentages.emergency}%;background:#f59e0b" title="Emergency"></div>
          <div style="width:${alloc.percentages.operations}%;background:#2563eb" title="Operations"></div>
          <div style="width:${alloc.percentages.personal}%;background:#7c3aed" title="Personal"></div>
        </div>
        ${table(["Mgawanyo","Asilimia","Kiasi"], [
          `<tr><td>🔄 Reinvestment</td><td>${alloc.percentages.reinvestment}%</td><td>${money(alloc.allocation.reinvestment)}</td></tr>`,
          `<tr><td>🛡️ Emergency Reserve</td><td>${alloc.percentages.emergency}%</td><td>${money(alloc.allocation.emergency)}</td></tr>`,
          `<tr><td>⚙️ Operations</td><td>${alloc.percentages.operations}%</td><td>${money(alloc.allocation.operations)}</td></tr>`,
          `<tr><td>👤 Personal Use</td><td>${alloc.percentages.personal}%</td><td>${money(alloc.allocation.personal)}</td></tr>`,
        ])}
      </div>
      <div class="card">
        <h3>Pakua Ripoti</h3>
        <div class="btn-row">
          <button class="btn" onclick="download('/reports/profit-loss.pdf','profit-loss.pdf')">Faida & Hasara (PDF)</button>
          <button class="btn outline" onclick="download('/reports/profit-loss.xlsx','profit-loss.xlsx')">Faida & Hasara (Excel)</button>
          <button class="btn" onclick="download('/reports/inventory.pdf','inventory.pdf')">Bohari (PDF)</button>
          <button class="btn outline" onclick="download('/reports/inventory.xlsx','inventory.xlsx')">Bohari (Excel)</button>
          <button class="btn" onclick="download('/reports/cashflow.pdf','cashflow.pdf')">Cashflow (PDF)</button>
          <button class="btn outline" onclick="download('/reports/sales.xlsx','sales.xlsx')">Mauzo (Excel)</button>
        </div>
      </div>`;
  } catch (e) { el.innerHTML = `<div class="empty neg">${esc(e.message)}</div>`; }
}

// =============== INTELLIGENCE ===============
async function renderIntelligence() {
  const el = document.getElementById("app-content");
  el.innerHTML = '<div class="muted center">Inapakia...</div>';
  try {
    const d = await api("/reports/intelligence");
    el.innerHTML = `
      <div class="card">
        <h3>Hali ya Biashara (Business Health)</h3>
        <div class="health-ring">
          <div class="health-num ${d.health_score >= 60 ? "pos" : "neg"}">${d.health_score}/100</div>
          <div>
            ${d.suggestions.map(s => `<p style="margin:4px 0">• ${esc(s)}</p>`).join("")}
          </div>
        </div>
      </div>
      <div class="grid-2">
        <div class="card"><h3>Bidhaa Zenye Faida Zaidi</h3>
          ${table(["Bidhaa","Faida","Zilizouzwa"], d.most_profitable.map(p =>
            `<tr><td>${esc(p.product)}</td><td class="pos">${money(p.profit)}</td>
              <td>${num(p.qty_sold)}</td></tr>`)
          )}</div>
        <div class="card"><h3>Dead Stock (Hazijuzwa)</h3>
          ${table(["Bidhaa","Hisa","Thamani"], d.dead_stock.map(p =>
            `<tr><td>${esc(p.product)}</td><td>${num(p.quantity)}</td>
              <td>${money(p.value)}</td></tr>`)
          )}</div>
      </div>`;
  } catch (e) { el.innerHTML = `<div class="empty neg">${esc(e.message)}</div>`; }
}

// =============== USERS ===============
async function renderUsers() {
  const el = document.getElementById("app-content");
  if (!Auth.can()) { el.innerHTML = '<div class="empty neg">Admin pekee anayeweza kuona hapa.</div>'; return; }
  el.innerHTML = '<div class="muted center">Inapakia...</div>';
  try {
    const users = await api("/auth/users");
    el.innerHTML = `
      <div class="toolbar"><div></div><button class="btn" id="addUser">+ Mtumiaji</button></div>
      <div class="card">${table(
        ["Jina","Username","Role","Hali",""],
        users.map(u => `<tr><td>${esc(u.name)}</td><td>${esc(u.username)}</td>
          <td><span class="badge-role">${esc(u.role)}</span></td>
          <td>${u.active ? "Active" : "Disabled"}</td>
          <td><button class="btn sm gray" data-ued="${u.id}">Edit</button></td></tr>`)
      )}</div>`;
    document.getElementById("addUser").onclick = () => _userForm();
    el.querySelectorAll("[data-ued]").forEach(b => b.onclick = async () => {
      const u = users.find(u => u.id === Number(b.dataset.ued));
      _userForm(u);
    });
  } catch (e) { el.innerHTML = `<div class="empty neg">${esc(e.message)}</div>`; }
}

function _userForm(user) {
  const isNew = !user;
  modal(isNew ? "Mtumiaji Mpya" : "Hariri Mtumiaji", `
    <div class="form-grid">
      <div><label>Jina</label><input name="name" value="${esc(user?.name || "")}" /></div>
      <div><label>Username</label><input name="username" value="${esc(user?.username || "")}" ${!isNew ? "disabled" : ""} /></div>
      <div><label>Password ${isNew ? "*" : "(acha tupu usibadilishe)"}</label><input name="password" type="password" /></div>
      <div><label>Role</label><select name="role">
        ${["admin","accountant","cashier","storekeeper"].map(r => `<option value="${r}" ${user?.role === r ? "selected" : ""}>${r}</option>`).join("")}</select></div>
      <div><label><input type="checkbox" name="active" ${user?.active !== false ? "checked" : ""} /> Active</label></div>
    </div>
    <div style="margin-top:14px"><button class="btn" id="saveUser">Hifadhi</button></div>`, {
    onMount: (el) => {
      el.querySelector("#saveUser").onclick = async () => {
        const vals = formValues(el);
        try {
          if (isNew) await api("/auth/users", { method: "POST", body: vals });
          else await api("/auth/users/" + user.id, { method: "PUT", body: vals });
          closeModal(); toast(isNew ? "Mtumiaji ameongezwa" : "Imesasishwa"); renderUsers();
        } catch (e) { toast(e.message, "err"); }
      };
    }
  });
}

// =============== SETTINGS ===============
async function renderSettings() {
  const el = document.getElementById("app-content");
  if (!Auth.can()) { el.innerHTML = '<div class="empty neg">Admin pekee.</div>'; return; }
  el.innerHTML = '<div class="muted center">Inapakia...</div>';
  try {
    const s = await api("/settings");
    el.innerHTML = `<div class="card" style="max-width:540px">
      <h3>Mipangilio ya Biashara</h3>
      <div class="form-grid">
        <div><label>Jina la Biashara</label><input name="business_name" value="${esc(s.business_name)}" /></div>
        <div><label>Currency</label><input name="currency" value="${esc(s.currency)}" /></div>
        <div><label>VAT %</label><input name="vat_percent" type="number" value="${s.vat_percent}" /></div>
        <div></div>
        <div><label>Reinvestment %</label><input name="alloc_reinvestment" type="number" value="${s.alloc_reinvestment}" /></div>
        <div><label>Emergency %</label><input name="alloc_emergency" type="number" value="${s.alloc_emergency}" /></div>
        <div><label>Operations %</label><input name="alloc_operations" type="number" value="${s.alloc_operations}" /></div>
        <div><label>Personal %</label><input name="alloc_personal" type="number" value="${s.alloc_personal}" /></div>
      </div>
      <div style="margin-top:18px"><button class="btn" id="saveSett">Hifadhi Mipangilio</button></div>
    </div>`;
    document.getElementById("saveSett").onclick = async () => {
      try {
        await api("/settings", { method: "PUT", body: formValues(el.querySelector(".card")) });
        toast("Mipangilio imehifadhiwa"); renderSettings();
      } catch (e) { toast(e.message, "err"); }
    };
  } catch (e) { el.innerHTML = `<div class="empty neg">${esc(e.message)}</div>`; }
}

// =============== AUDIT ===============
async function renderAudit() {
  const el = document.getElementById("app-content");
  el.innerHTML = '<div class="muted center">Inapakia...</div>';
  try {
    const logs = await api("/audit-logs");
    el.innerHTML = `<div class="card">${table(
      ["Tarehe","Mtumiaji","Kitendo","Kitu","Maelezo"],
      logs.map(l => `<tr><td>${l.created_at.replace("T"," ").slice(0,16)}</td>
        <td>${esc(l.username || "-")}</td><td>${esc(l.action)}</td>
        <td>${esc(l.entity)} #${l.entity_id || ""}</td><td>${esc(l.detail || "")}</td></tr>`)
    )}</div>`;
  } catch (e) { el.innerHTML = `<div class="empty neg">${esc(e.message)}</div>`; }
}
