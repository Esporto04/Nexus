async function api(path, options = {}) {
  const opts = {
    credentials: "include",
    ...options,
  };
  if (
    opts.body &&
    typeof opts.body === "object" &&
    !(opts.body instanceof FormData)
  ) {
    opts.headers = {
      "Content-Type": "application/json",
      ...(opts.headers || {}),
    };
    opts.body = JSON.stringify(opts.body);
  }
  const res = await fetch(path, opts);
  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { raw: text };
  }
  if (!res.ok) {
    const err = new Error(data?.error || res.statusText || "Request failed");
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

function toast(msg, isError) {
  let el = document.getElementById("toast");
  if (!el) {
    el = document.createElement("div");
    el.id = "toast";
    el.className = "toast";
    document.body.appendChild(el);
  }
  el.textContent = msg;
  el.style.borderColor = isError
    ? "rgba(248,113,113,0.4)"
    : "rgba(45,212,191,0.35)";
  el.classList.add("show");
  clearTimeout(el._t);
  el._t = setTimeout(() => el.classList.remove("show"), 4200);
}

async function fetchMe() {
  try {
    const d = await api("/api/auth/me");
    return d.user;
  } catch {
    return null;
  }
}

function requireAuthPage() {
  fetchMe().then((u) => {
    if (!u) window.location.href = "/";
  });
}
