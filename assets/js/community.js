async function loadCommunity() {
  const q = document.getElementById("community-search")?.value?.trim() || "";
  const grid = document.getElementById("community-grid");
  if (!grid) return;
  grid.innerHTML = '<p class="empty-state">Loading…</p>';
  try {
    const path = q ? `/api/users?q=${encodeURIComponent(q)}` : "/api/users";
    const data = await api(path);
    if (!data.users?.length) {
      grid.innerHTML = '<p class="empty-state">No members found.</p>';
      return;
    }
    grid.innerHTML = data.users
      .map((u) => {
        const photo = u.profile_photo
          ? `<img class="member-avatar" src="${u.profile_photo}" alt="">`
          : `<div class="member-avatar placeholder">${(u.name || "?")[0]}</div>`;
        return `
        <a href="/profile?uid=${encodeURIComponent(u.public_uid)}" class="glass glass-card glow-ring" style="text-decoration:none;color:inherit;display:block;">
          <div style="display:flex;gap:1rem;align-items:center;">
            ${photo}
            <div>
              <h3 style="margin:0;font-size:1rem;">${escapeHtml(u.name)}</h3>
              <p style="margin:0.25rem 0 0;font-size:0.85rem;">${escapeHtml(u.preferred_role || "Member")}</p>
              <span class="badge" style="margin-top:0.5rem;display:inline-block;">${u.points ?? 0} pts</span>
            </div>
          </div>
        </a>`;
      })
      .join("");
  } catch (e) {
    grid.innerHTML = `<p class="empty-state">${escapeHtml(e.message)}</p>`;
  }
}

function escapeHtml(s) {
  if (!s) return "";
  const d = document.createElement("div");
  d.textContent = s;
  return d.innerHTML;
}
