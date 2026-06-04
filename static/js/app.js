// ---- Main application entry ----
const PAGES = [
  { id: "dashboard", label: "Dashboard", icon: "📊", fn: renderDashboard },
  { id: "inventory", label: "Bohari (Inventory)", icon: "📦", fn: renderInventory, section: "BIASHARA" },
  { id: "purchases", label: "Manunuzi", icon: "🛒", fn: renderPurchases },
  { id: "sales", label: "Mauzo", icon: "💰", fn: renderSales },
  { id: "suppliers", label: "Wasambazaji", icon: "🏭", fn: renderSuppliers, section: "WADAU" },
  { id: "customers", label: "Wateja", icon: "👥", fn: renderCustomers },
  { id: "expenses", label: "Matumizi", icon: "📝", fn: renderExpenses, section: "FEDHA" },
  { id: "reports", label: "Ripoti & Kodi", icon: "📈", fn: renderReports },
  { id: "intelligence", label: "Akili ya Fedha", icon: "🧠", fn: renderIntelligence },
  { id: "users", label: "Watumiaji", icon: "🔐", fn: renderUsers, section: "MFUMO", roles: ["admin"] },
  { id: "settings", label: "Mipangilio", icon: "⚙️", fn: renderSettings, roles: ["admin"] },
  { id: "audit", label: "Audit Log", icon: "📋", fn: renderAudit, roles: ["admin", "accountant"] },
];

let currentPage = "dashboard";

function renderLogin() {
  document.getElementById("app").innerHTML = `
    <div class="login-wrap">
      <div class="login-card">
        <div class="logo">📊</div>
        <h1>BizManager</h1>
        <p class="sub">Inventory & Accounting Management System</p>
        <div id="loginErr" style="color:var(--red);font-size:13px;margin-bottom:8px"></div>
        <label>Username</label>
        <input id="loginUser" value="" />
        <label>Password</label>
        <input id="loginPass" type="password" />
        <div style="margin-top:18px">
          <button class="btn" id="loginBtn" style="width:100%">Ingia</button>
        </div>
        <p style="margin-top:22px;color:var(--muted);font-size:11px;text-align:center">
          Default: admin / admin123</p>
      </div>
    </div>`;
  const doLogin = async () => {
    const username = document.getElementById("loginUser").value.trim();
    const password = document.getElementById("loginPass").value;
    try {
      const res = await api("/auth/login", { method: "POST", body: { username, password } });
      Auth.set(res.token, res.user);
      renderApp();
    } catch (e) {
      document.getElementById("loginErr").textContent = e.message;
    }
  };
  document.getElementById("loginBtn").onclick = doLogin;
  document.getElementById("loginPass").onkeydown = (e) => { if (e.key === "Enter") doLogin(); };
  document.getElementById("loginUser").focus();
}

function renderApp() {
  const pages = PAGES.filter(p => {
    if (!p.roles) return true;
    return p.roles.includes(Auth.role);
  });

  let navHTML = "";
  for (const p of pages) {
    if (p.section) navHTML += `<div class="nav-sep">${p.section}</div>`;
    navHTML += `<div class="nav-item ${p.id === currentPage ? "active" : ""}" data-page="${p.id}">
      <span class="ic">${p.icon}</span>${p.label}</div>`;
  }

  document.getElementById("app").innerHTML = `
    <div class="layout">
      <aside class="sidebar">
        <div class="brand">📊 <div>BizManager<small>Accounting System</small></div></div>
        ${navHTML}
        <div class="nav-item" id="logoutBtn"><span class="ic">🚪</span>Toka</div>
      </aside>
      <div class="main">
        <div class="topbar">
          <h2 id="pageTitle"></h2>
          <div class="user">
            <span>${esc(Auth.user?.name)}</span>
            <span class="badge-role">${esc(Auth.role)}</span>
          </div>
        </div>
        <div class="content" id="app-content"></div>
      </div>
    </div>`;

  document.querySelectorAll("[data-page]").forEach(el => {
    el.onclick = () => navigate(el.dataset.page);
  });
  document.getElementById("logoutBtn").onclick = () => { Auth.clear(); renderLogin(); };
  navigate(currentPage);
}

function navigate(pageId) {
  currentPage = pageId;
  const page = PAGES.find(p => p.id === pageId);
  if (!page) return;
  document.querySelectorAll(".nav-item").forEach(n => n.classList.toggle("active", n.dataset.page === pageId));
  document.getElementById("pageTitle").textContent = page.label;
  page.fn();
}

// ---- Boot ----
(function boot() {
  if (Auth.token && Auth.user) renderApp();
  else renderLogin();
})();
