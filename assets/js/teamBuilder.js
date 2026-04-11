function renderTeamBuilder(container, team, onInvite) {
  if (!container) return;
  const slots = [
    "Planning Lead",
    "Pitch Lead",
    "Backend Developer",
    "Frontend Developer",
    "Research Lead",
  ];
  const byRole = {};
  (team.members || []).forEach((m) => {
    byRole[m.role] = byRole[m.role] || [];
    byRole[m.role].push(m);
  });
  container.innerHTML = `
    <h3 style="margin-top:0;">Role layout</h3>
    <div class="grid-cards" style="margin-bottom:1rem;">
      ${slots
        .map((role) => {
          const ms = byRole[role] || [];
          const names = ms
            .map(
              (m) =>
                `<span class="badge" style="margin:0.2rem;display:inline-block;">${escapeHtml(m.user?.name || "Member")}</span>`
            )
            .join(" ");
          return `
          <div class="glass glass-card">
            <div class="badge" style="margin-bottom:0.5rem;">${escapeHtml(role)}</div>
            <div style="min-height:2rem;">${names || '<span style="color:var(--muted);font-size:0.85rem;">Open</span>'}</div>
            <button type="button" class="btn secondary invite-role-btn" data-role="${escapeHtml(role)}" style="margin-top:0.75rem;width:100%;">Invite</button>
          </div>`;
        })
        .join("")}
    </div>
  `;
  container.querySelectorAll(".invite-role-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const role = btn.getAttribute("data-role");
      onInvite?.(role);
    });
  });
}

window.renderTeamBuilder = renderTeamBuilder;

function escapeHtml(s) {
  if (!s) return "";
  const d = document.createElement("div");
  d.textContent = s;
  return d.innerHTML;
}
