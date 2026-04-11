function nexusIsAdmin(user) {
  return !!(user && (user.is_admin === true || user.is_admin === 1));
}

function nexusShowAdminChrome() {
  ["admin-mode-wrap", "profile-admin-wrap"].forEach((id) => {
    const el = document.getElementById(id);
    if (el) el.style.display = "block";
  });
}

function nexusNav(active) {
  const links = [
    { href: "/dashboard", label: "Overview", key: "dashboard" },
    { href: "/community", label: "Community", key: "community" },
    { href: "/roles", label: "Roles", key: "roles" },
    { href: "/hackathons", label: "Hackathons", key: "hackathons" },
    { href: "/projects", label: "Projects", key: "projects" },
    { href: "/profile", label: "My Profile", key: "profile" },
  ];
  const nav = document.getElementById("nexus-sidebar");
  if (!nav) return;
  nav.innerHTML = `
    <div class="brand">NEXUS</div>
    ${links
      .map(
        (l) =>
          `<a class="nav-link ${l.key === active ? "active" : ""}" href="${l.href}">${l.label}</a>`
      )
      .join("")}
    <div class="nav-spacer"></div>
    <a class="nav-link nav-admin-panel" href="/admin" id="nav-admin" style="display:none;border:1px solid rgba(45,212,191,0.35);box-shadow:0 0 18px rgba(45,212,191,0.12);">Admin panel</a>
    <a class="nav-link" href="#" id="nav-settings">Settings</a>
    <a class="nav-link" href="/" id="nav-logout">Logout</a>
  `;
  document.getElementById("nav-logout").addEventListener("click", (e) => {
    e.preventDefault();
    api("/api/auth/logout", { method: "POST" }).then(() => {
      window.location.href = "/";
    });
  });
  const st = document.getElementById("nav-settings");
  st.addEventListener("click", (e) => {
    e.preventDefault();
    const m = document.getElementById("settings-modal");
    if (m) {
      m.classList.add("show");
    } else {
      window.location.href = "/profile";
    }
  });
  api("/api/auth/me")
    .then((me) => {
      if (nexusIsAdmin(me.user)) {
        const a = document.getElementById("nav-admin");
        if (a) a.style.display = "flex";
        nexusShowAdminChrome();
      }
    })
    .catch(() => {});
}
