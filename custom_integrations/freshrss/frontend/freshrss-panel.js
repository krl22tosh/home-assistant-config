class FreshRSSPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._narrow = false;
    this._searchQuery = "";
    this._feedFilter = "all";
    this._busyAction = false;
    this._statusMessage = "";
    this._rendered = false;
  }

  set hass(hass) {
    const firstLoad = !this._hass;
    this._hass = hass;
    if (!this._rendered) {
      this._renderShell();
      this._rendered = true;
    }
    if (firstLoad || this._shouldUpdate(hass)) {
      this._lastSnapshot = this._getSnapshot(hass);
      this._renderContent();
    }
  }

  set narrow(narrow) {
    this._narrow = narrow;
    if (this._rendered) {
      this._renderHeader();
    }
  }

  set panel(_panel) {
    // Required by Home Assistant custom panel contract
  }

  _findEntity(domainPrefix, suffix) {
    if (!this._hass) return null;
    const states = this._hass.states;
    const exact = `${domainPrefix}.freshrss_${suffix}`;
    if (states[exact]) return states[exact];
    for (const [entityId, stateObj] of Object.entries(states)) {
      if (
        entityId.startsWith(`${domainPrefix}.`) &&
        entityId.includes("freshrss") &&
        entityId.endsWith(`_${suffix}`)
      ) {
        return stateObj;
      }
    }
    return null;
  }

  _getSnapshot(hass) {
    const unread = this._findEntity("sensor", "unread_stories");
    const latest = this._findEntity("sensor", "latest_story");
    const autoNotify = this._findEntity("switch", "auto_notifications");
    const includeImg = this._findEntity("switch", "include_story_images");
    const markRead = this._findEntity("switch", "mark_read_on_notify");
    return JSON.stringify({
      u: unread?.state,
      l: latest?.state,
      lu: latest?.last_updated,
      an: autoNotify?.state,
      ii: includeImg?.state,
      mr: markRead?.state,
    });
  }

  _shouldUpdate(hass) {
    return this._getSnapshot(hass) !== this._lastSnapshot;
  }

  _escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  _formatDate(isoStr) {
    if (!isoStr) return "";
    try {
      const dt = new Date(isoStr);
      return dt.toLocaleString(undefined, {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
    } catch {
      return isoStr;
    }
  }

  async _callService(domain, service, data = {}) {
    if (!this._hass) return;
    this._busyAction = true;
    this._renderContent();
    try {
      await this._hass.callService(domain, service, data);
      this._statusMessage = `Ran ${domain}.${service}`;
    } catch (err) {
      this._statusMessage = `Error: ${err?.message || err}`;
    } finally {
      this._busyAction = false;
      this._renderContent();
      setTimeout(() => {
        this._statusMessage = "";
        this._renderContent();
      }, 3000);
    }
  }

  async _toggleSwitch(entityObj) {
    if (!entityObj || !this._hass) return;
    const service = entityObj.state === "on" ? "turn_off" : "turn_on";
    await this._callService("switch", service, { entity_id: entityObj.entity_id });
  }

  _renderShell() {
    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          min-height: 100vh;
          background: var(--primary-background-color, #111);
          color: var(--primary-text-color, #fff);
          font-family: var(--paper-font-body1_-_font-family, Roboto, sans-serif);
          box-sizing: border-box;
        }
        .topbar {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 12px;
          padding: 12px 20px;
          background: var(--app-header-background-color, var(--primary-color, #03a9f4));
          color: var(--app-header-text-color, #fff);
          position: sticky;
          top: 0;
          z-index: 10;
          box-shadow: 0 2px 6px rgba(0, 0, 0, 0.2);
        }
        .topbar-left {
          display: flex;
          align-items: center;
          gap: 12px;
        }
        .topbar h1 {
          margin: 0;
          font-size: 20px;
          font-weight: 500;
        }
        .badge {
          background: rgba(255, 255, 255, 0.22);
          padding: 3px 10px;
          border-radius: 999px;
          font-size: 13px;
          font-weight: 500;
        }
        .container {
          max-width: 1400px;
          margin: 0 auto;
          padding: 16px 20px 36px;
        }
        .controls-card {
          background: var(--card-background-color, #1c1c1c);
          border: 1px solid var(--divider-color, rgba(255, 255, 255, 0.12));
          border-radius: var(--ha-card-border-radius, 12px);
          padding: 16px;
          margin-bottom: 20px;
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          justify-content: space-between;
          gap: 14px;
        }
        .btn-group, .switch-group, .filter-group {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          gap: 8px;
        }
        button {
          cursor: pointer;
          border: 1px solid var(--divider-color, rgba(255, 255, 255, 0.16));
          background: var(--secondary-background-color, rgba(255, 255, 255, 0.06));
          color: var(--primary-text-color, #fff);
          padding: 8px 14px;
          border-radius: 8px;
          font-size: 13px;
          font-weight: 500;
          transition: background 0.15s ease, border-color 0.15s ease;
        }
        button:hover:not(:disabled) {
          background: var(--primary-color, #03a9f4);
          color: #fff;
          border-color: var(--primary-color, #03a9f4);
        }
        button:disabled {
          opacity: 0.55;
          cursor: default;
        }
        .chip-toggle {
          display: inline-flex;
          align-items: center;
          gap: 6px;
          padding: 7px 12px;
          border-radius: 999px;
          font-size: 13px;
        }
        .chip-toggle.on {
          background: rgba(3, 169, 244, 0.18);
          border-color: var(--primary-color, #03a9f4);
          color: var(--primary-text-color, #fff);
        }
        .dot {
          width: 8px;
          height: 8px;
          border-radius: 50%;
          background: var(--disabled-text-color, #777);
        }
        .chip-toggle.on .dot {
          background: var(--primary-color, #03a9f4);
        }
        input[type="search"], select {
          background: var(--secondary-background-color, rgba(255, 255, 255, 0.06));
          color: var(--primary-text-color, #fff);
          border: 1px solid var(--divider-color, rgba(255, 255, 255, 0.16));
          border-radius: 8px;
          padding: 8px 12px;
          font-size: 13px;
          outline: none;
        }
        input[type="search"] {
          min-width: 210px;
        }
        .status-toast {
          font-size: 12px;
          color: var(--primary-color, #03a9f4);
          margin-left: 8px;
        }
        .grid {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(330px, 1fr));
          gap: 16px;
        }
        .story-card {
          background: var(--card-background-color, #1c1c1c);
          border: 1px solid var(--divider-color, rgba(255, 255, 255, 0.12));
          border-radius: var(--ha-card-border-radius, 12px);
          overflow: hidden;
          display: flex;
          flex-direction: column;
        }
        .story-img {
          width: 100%;
          height: 185px;
          object-fit: cover;
          background: var(--secondary-background-color, #222);
          display: block;
        }
        .story-body {
          padding: 14px 16px 16px;
          display: flex;
          flex-direction: column;
          flex: 1;
          gap: 8px;
        }
        .story-meta {
          font-size: 12px;
          color: var(--secondary-text-color, #aaa);
          display: flex;
          justify-content: space-between;
          gap: 8px;
        }
        .feed-name {
          font-weight: 600;
          color: var(--primary-color, #03a9f4);
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }
        .story-title {
          margin: 0;
          font-size: 16px;
          font-weight: 600;
          line-height: 1.35;
        }
        .story-summary {
          margin: 0;
          font-size: 13.5px;
          line-height: 1.48;
          color: var(--secondary-text-color, #ccc);
          flex: 1;
        }
        .story-actions {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 8px;
          margin-top: 8px;
          padding-top: 10px;
          border-top: 1px solid var(--divider-color, rgba(255, 255, 255, 0.08));
        }
        .story-actions a {
          color: var(--primary-color, #03a9f4);
          text-decoration: none;
          font-size: 13px;
          font-weight: 600;
        }
        .story-actions a:hover {
          text-decoration: underline;
        }
        .empty {
          padding: 40px 20px;
          text-align: center;
          color: var(--secondary-text-color, #aaa);
          background: var(--card-background-color, #1c1c1c);
          border-radius: 12px;
          border: 1px solid var(--divider-color, rgba(255, 255, 255, 0.12));
        }
      </style>
      <div class="topbar">
        <div class="topbar-left" id="topbar-left"></div>
        <div id="topbar-right"></div>
      </div>
      <div class="container">
        <div class="controls-card" id="controls"></div>
        <div id="stories-area"></div>
      </div>
    `;
    this._renderHeader();
  }

  _renderHeader() {
    const left = this.shadowRoot?.getElementById("topbar-left");
    const right = this.shadowRoot?.getElementById("topbar-right");
    if (!left || !right) return;

    const unread = this._findEntity("sensor", "unread_stories");
    const unreadVal = unread ? unread.state : "—";

    left.innerHTML = `
      ${this._narrow ? '<ha-menu-button></ha-menu-button>' : ""}
      <h1>FreshRSS</h1>
      <span class="badge">${this._escapeHtml(unreadVal)} unread</span>
    `;
    if (this._narrow) {
      const menuBtn = left.querySelector("ha-menu-button");
      if (menuBtn) {
        menuBtn.hass = this._hass;
        menuBtn.narrow = this._narrow;
      }
    }
    right.innerHTML = this._statusMessage
      ? `<span class="badge">${this._escapeHtml(this._statusMessage)}</span>`
      : "";
  }

  _renderContent() {
    if (!this._hass || !this._rendered) return;
    this._renderHeader();

    const controlsEl = this.shadowRoot.getElementById("controls");
    const storiesEl = this.shadowRoot.getElementById("stories-area");
    if (!controlsEl || !storiesEl) return;

    const latest = this._findEntity("sensor", "latest_story");
    const autoNotify = this._findEntity("switch", "auto_notifications");
    const includeImg = this._findEntity("switch", "include_story_images");
    const markRead = this._findEntity("switch", "mark_read_on_notify");

    const allStories = latest?.attributes?.recent_stories || [];
    const feeds = Array.from(
      new Set(allStories.map((s) => s.feed_title).filter(Boolean))
    ).sort();

    controlsEl.innerHTML = `
      <div class="btn-group">
        <button id="btn-refresh" ${this._busyAction ? "disabled" : ""}>Refresh</button>
        <button id="btn-latest" ${this._busyAction ? "disabled" : ""}>Test Latest</button>
        <button id="btn-digest" ${this._busyAction ? "disabled" : ""}>Send Digest</button>
      </div>
      <div class="switch-group">
        ${this._switchButtonHtml("sw-auto", "Auto Notify", autoNotify)}
        ${this._switchButtonHtml("sw-img", "Images", includeImg)}
        ${this._switchButtonHtml("sw-read", "Mark Read on Notify", markRead)}
      </div>
      <div class="filter-group">
        <input id="search-input" type="search" placeholder="Search stories..." value="${this._escapeHtml(this._searchQuery)}" />
        <select id="feed-select">
          <option value="all">All feeds (${allStories.length})</option>
          ${feeds
            .map(
              (f) =>
                `<option value="${this._escapeHtml(f)}" ${this._feedFilter === f ? "selected" : ""}>${this._escapeHtml(f)}</option>`
            )
            .join("")}
        </select>
      </div>
    `;

    controlsEl
      .querySelector("#btn-refresh")
      ?.addEventListener("click", () => this._callService("freshrss", "refresh"));
    controlsEl
      .querySelector("#btn-latest")
      ?.addEventListener("click", () =>
        this._callService("freshrss", "send_latest_story")
      );
    controlsEl
      .querySelector("#btn-digest")
      ?.addEventListener("click", () =>
        this._callService("freshrss", "send_digest", { limit: 10, unread_only: true })
      );

    controlsEl
      .querySelector("#sw-auto")
      ?.addEventListener("click", () => this._toggleSwitch(autoNotify));
    controlsEl
      .querySelector("#sw-img")
      ?.addEventListener("click", () => this._toggleSwitch(includeImg));
    controlsEl
      .querySelector("#sw-read")
      ?.addEventListener("click", () => this._toggleSwitch(markRead));

    const searchInput = controlsEl.querySelector("#search-input");
    searchInput?.addEventListener("input", (e) => {
      this._searchQuery = e.target.value;
      this._renderStoriesOnly();
    });
    controlsEl.querySelector("#feed-select")?.addEventListener("change", (e) => {
      this._feedFilter = e.target.value;
      this._renderStoriesOnly();
    });

    this._renderStoriesOnly();
  }

  _switchButtonHtml(id, label, entityObj) {
    const isOn = entityObj?.state === "on";
    const disabled = !entityObj || this._busyAction ? "disabled" : "";
    return `
      <button id="${id}" class="chip-toggle ${isOn ? "on" : ""}" ${disabled}>
        <span class="dot"></span>
        <span>${this._escapeHtml(label)}</span>
      </button>
    `;
  }

  _renderStoriesOnly() {
    const storiesEl = this.shadowRoot?.getElementById("stories-area");
    if (!storiesEl) return;

    const latest = this._findEntity("sensor", "latest_story");
    const allStories = latest?.attributes?.recent_stories || [];
    const q = this._searchQuery.trim().toLowerCase();

    const filtered = allStories.filter((story) => {
      if (this._feedFilter !== "all" && story.feed_title !== this._feedFilter) {
        return false;
      }
      if (!q) return true;
      return (
        (story.title || "").toLowerCase().includes(q) ||
        (story.summary || "").toLowerCase().includes(q) ||
        (story.feed_title || "").toLowerCase().includes(q)
      );
    });

    if (filtered.length === 0) {
      storiesEl.innerHTML = `
        <div class="empty">
          ${allStories.length === 0 ? "No stories loaded yet. Click <b>Refresh</b> to poll FreshRSS." : "No stories match your current filter."}
        </div>
      `;
      return;
    }

    storiesEl.innerHTML = `
      <div class="grid">
        ${filtered
          .map(
            (story, idx) => `
          <article class="story-card">
            ${
              story.image_url
                ? `<img class="story-img" src="${this._escapeHtml(story.image_url)}" alt="${this._escapeHtml(story.title)}" loading="lazy" onerror="this.style.display='none'" />`
                : ""
            }
            <div class="story-body">
              <div class="story-meta">
                <span class="feed-name">${this._escapeHtml(story.feed_title || "FreshRSS")}</span>
                <span>${this._escapeHtml(this._formatDate(story.published))}</span>
              </div>
              <h2 class="story-title">${this._escapeHtml(story.title)}</h2>
              <p class="story-summary">${this._escapeHtml(story.summary)}</p>
              <div class="story-actions">
                ${
                  story.url
                    ? `<a href="${this._escapeHtml(story.url)}" target="_blank" rel="noopener noreferrer">Read Article →</a>`
                    : `<span></span>`
                }
                <div class="btn-group">
                  <button data-action="mark_read" data-idx="${idx}">Mark Read</button>
                  <button data-action="star" data-idx="${idx}">Star</button>
                </div>
              </div>
            </div>
          </article>
        `
          )
          .join("")}
      </div>
    `;

    storiesEl.querySelectorAll("button[data-action]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-idx"));
        const action = btn.getAttribute("data-action");
        const story = filtered[idx];
        if (!story?.item_id) return;
        if (action === "mark_read") {
          this._callService("freshrss", "mark_read", { item_id: story.item_id });
        } else if (action === "star") {
          this._callService("freshrss", "star_story", { item_id: story.item_id });
        }
      });
    });
  }
}

customElements.define("freshrss-panel", FreshRSSPanel);
