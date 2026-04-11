let currentProjectId = null;

function statusBadge(status) {
  const s = (status || "active").toLowerCase();
  if (s === "completed") return '<span class="badge">Completed</span>';
  if (s === "submitted") return '<span class="badge warn">Submitted</span>';
  if (s === "correction_requested")
    return '<span class="badge danger">Correction</span>';
  return '<span class="badge">Active</span>';
}

async function loadProjectsList() {
  const q = document.getElementById("project-search")?.value?.trim() || "";
  const grid = document.getElementById("projects-grid");
  if (!grid) return;
  grid.innerHTML = '<p class="empty-state">Loading…</p>';
  try {
    const path = q
      ? `/api/projects?q=${encodeURIComponent(q)}`
      : "/api/projects";
    const data = await api(path);
    if (!data.projects?.length) {
      grid.innerHTML = '<p class="empty-state">No projects yet.</p>';
      return;
    }
    grid.innerHTML = data.projects
      .map(
        (p) => `
      <div class="glass glass-card project-card glow-ring" data-id="${p.id}" style="cursor:pointer;">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:0.5rem;">
          <h3 style="margin:0;font-size:1.05rem;">${escapeHtml(p.title)}</h3>
          ${statusBadge(p.status)}
        </div>
        <p style="margin:0.5rem 0 0;font-size:0.88rem;max-height:3.2em;overflow:hidden;">${escapeHtml(p.description || "")}</p>
        <p style="margin:0.6rem 0 0;font-size:0.8rem;color:var(--muted);">Due: ${escapeHtml(p.deadline || "—")}</p>
      </div>`
      )
      .join("");
    grid.querySelectorAll(".project-card").forEach((el) => {
      el.addEventListener("click", () => {
        openWorkspace(Number(el.getAttribute("data-id")));
      });
    });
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

async function openWorkspace(pid) {
  currentProjectId = pid;
  const panel = document.getElementById("workspace-panel");
  const overlay = document.getElementById("workspace-overlay");
  if (!panel || !overlay) return;
  overlay.classList.add("show");
  panel.innerHTML = '<p class="empty-state">Loading workspace…</p>';
  try {
    const data = await api(`/api/projects/${pid}`);
    const p = data.project;
    const subs = data.submissions || [];
    const canFinish = data.can_finish && p.status !== "completed";
    panel.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:1rem;flex-wrap:wrap;">
        <div>
          <h2 style="margin:0;">${escapeHtml(p.title)}</h2>
          <p style="margin:0.35rem 0 0;">${escapeHtml(p.description || "")}</p>
        </div>
        <button type="button" class="btn secondary" id="ws-close">Close</button>
      </div>
      <p style="margin:1rem 0;">${statusBadge(p.status)} · All members submitted: <strong>${data.all_submitted ? "Yes" : "No"}</strong></p>
      <div class="split-panels" style="margin-top:1rem;">
        <div class="glass glass-card">
          <h3>Submit work</h3>
          <form id="sub-form" class="form-grid" style="margin-top:0.75rem;">
            <div>
              <label>Type</label>
              <select name="submission_type" required>
                <option value="backend">Backend repo</option>
                <option value="frontend">Frontend files</option>
                <option value="pitch">Presentation</option>
                <option value="planning">Documentation</option>
                <option value="research">Research notes</option>
              </select>
            </div>
            <div>
              <label>Link (URL)</label>
              <input name="link_url" type="url" placeholder="https://…">
            </div>
            <div>
              <label>Or upload file</label>
              <input name="file" type="file">
            </div>
            <div>
              <label>Note</label>
              <textarea name="note" rows="2" placeholder="Optional"></textarea>
            </div>
            <button type="submit" class="btn">Save submission</button>
          </form>
        </div>
        <div class="glass glass-card">
          <h3>Submissions</h3>
          <div id="subs-list" style="margin-top:0.75rem;"></div>
        </div>
      </div>
      <div class="glass glass-card" style="margin-top:1rem;">
        <h3>Final delivery</h3>
        <div style="display:flex;flex-wrap:wrap;gap:0.75rem;margin-top:0.75rem;">
          <button type="button" class="btn secondary" id="btn-final-submit">Submit project</button>
          <button type="button" class="btn" id="btn-finish" ${canFinish ? "" : "disabled"}>Finish project</button>
        </div>
        <p style="font-size:0.85rem;color:var(--muted);margin:0.5rem 0 0;">Finish unlocks when every project member has at least one submission.</p>
      </div>
    `;
    function renderSubs() {
      const list = document.getElementById("subs-list");
      if (!list) return;
      if (!subs.length) {
        list.innerHTML = '<p class="empty-state" style="padding:0;">None yet.</p>';
        return;
      }
      list.innerHTML = subs
        .map(
          (s) => `
        <div style="border-bottom:1px solid rgba(255,255,255,0.06);padding:0.5rem 0;">
          <strong>${escapeHtml(s.submission_type)}</strong>
          ${s.link_url ? `<div><a href="${escapeHtml(s.link_url)}" target="_blank" rel="noopener">Link</a></div>` : ""}
          ${s.file_path ? `<div><a href="${escapeHtml(s.file_path)}" target="_blank" rel="noopener">File</a></div>` : ""}
          <button type="button" class="btn danger" style="margin-top:0.35rem;padding:0.35rem 0.65rem;font-size:0.8rem;" data-del="${s.id}">Delete</button>
        </div>`
        )
        .join("");
      list.querySelectorAll("[data-del]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const sid = Number(btn.getAttribute("data-del"));
          await api(`/api/projects/${pid}/submissions/${sid}`, {
            method: "DELETE",
          });
          toast("Deleted");
          openWorkspace(pid);
        });
      });
    }
    renderSubs();
    document.getElementById("ws-close").onclick = () => {
      overlay.classList.remove("show");
      loadProjectsList();
    };
    document.getElementById("sub-form").onsubmit = async (ev) => {
      ev.preventDefault();
      const fd = new FormData(ev.target);
      const link = (fd.get("link_url") || "").toString().trim();
      const file = fd.get("file");
      if (!link && (!file || !file.size)) {
        toast("Add a link or file", true);
        return;
      }
      await fetch(`/api/projects/${pid}/submissions`, {
        method: "POST",
        credentials: "include",
        body: fd,
      }).then(async (res) => {
        const t = await res.text();
        let j = {};
        try {
          j = JSON.parse(t);
        } catch {
          /* ignore */
        }
        if (!res.ok) throw new Error(j.error || res.statusText);
        return j;
      });
      toast("Submission saved");
      openWorkspace(pid);
    };
    document.getElementById("btn-final-submit").onclick = () => {
      document.getElementById("final-modal").classList.add("show");
    };
    document.getElementById("btn-finish").onclick = async () => {
      try {
        await api(`/api/projects/${pid}/finish`, { method: "POST" });
        toast("Project completed — points awarded");
        openWorkspace(pid);
      } catch (e) {
        toast(e.message, true);
      }
    };
  } catch (e) {
    panel.innerHTML = `<p class="empty-state">${escapeHtml(e.message)}</p>`;
  }
}

async function submitFinal(ev) {
  ev.preventDefault();
  const pid = currentProjectId;
  if (!pid) return;
  const dep = document.getElementById("final-deploy").value.trim();
  const gh = document.getElementById("final-github").value.trim();
  try {
    await api(`/api/projects/${pid}/final-submit`, {
      method: "POST",
      body: { deployment_link: dep, github_repo: gh },
    });
    document.getElementById("final-modal").classList.remove("show");
    toast("Final submission recorded");
    openWorkspace(pid);
  } catch (e) {
    toast(e.message, true);
  }
}

window.loadProjectsList = loadProjectsList;
window.openWorkspace = openWorkspace;
window.submitFinal = submitFinal;
