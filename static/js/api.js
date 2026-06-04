// ---- Auth state + API helper ----
const Auth = {
  token: localStorage.getItem("token") || null,
  user: JSON.parse(localStorage.getItem("user") || "null"),
  set(token, user) {
    this.token = token; this.user = user;
    localStorage.setItem("token", token);
    localStorage.setItem("user", JSON.stringify(user));
  },
  clear() {
    this.token = null; this.user = null;
    localStorage.removeItem("token"); localStorage.removeItem("user");
  },
  get role() { return this.user ? this.user.role : null; },
  // admin can do anything
  can(...roles) { return this.role === "admin" || roles.includes(this.role); },
};

async function api(path, { method = "GET", body = null } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (Auth.token) headers["Authorization"] = "Bearer " + Auth.token;
  const res = await fetch("/api" + path, {
    method, headers, body: body ? JSON.stringify(body) : null,
  });
  if (res.status === 401) {
    Auth.clear();
    location.reload();
    throw new Error("Session imekwisha");
  }
  const ct = res.headers.get("content-type") || "";
  let data = null;
  if (ct.includes("application/json")) data = await res.json();
  if (!res.ok) {
    const msg = (data && data.error) || ("Hitilafu (" + res.status + ")");
    throw new Error(msg);
  }
  return data;
}

// download a file (PDF/Excel) honoring auth header
async function download(path, filename) {
  const headers = {};
  if (Auth.token) headers["Authorization"] = "Bearer " + Auth.token;
  const res = await fetch("/api" + path, { headers });
  if (!res.ok) { toast("Imeshindwa kupakua ripoti", "err"); return; }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url; a.download = filename; a.click();
  URL.revokeObjectURL(url);
}
