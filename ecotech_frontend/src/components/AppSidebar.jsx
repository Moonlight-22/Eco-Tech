import { useCallback, useEffect, useRef, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { SidebarIcon } from "./SidebarIcons.jsx";
import { clearSession, fetchProfile, getExpirationAlerts, getStoredUser, resolveAvatarUrl } from "../services/api.jsx";

function getInitial(name) {
  const trimmed = (name || "").trim();
  return trimmed ? trimmed.charAt(0).toUpperCase() : "?";
}

function getStatusText(alerts) {
  if (!alerts.length) return "No new alerts";
  if (alerts.length === 1) return "1 item expiring soon";
  return `${alerts.length} items expiring soon`;
}

function MenuIcon({ open }) {
  return (
    <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
      {open ? (
        <path d="M6 6l12 12M18 6L6 18" strokeLinecap="round" />
      ) : (
        <>
          <path d="M4 7h16" strokeLinecap="round" />
          <path d="M4 12h16" strokeLinecap="round" />
          <path d="M4 17h16" strokeLinecap="round" />
        </>
      )}
    </svg>
  );
}

export default function AppSidebar({ items, portalLabel = "User Portal" }) {
  const navigate = useNavigate();
  const location = useLocation();
  const navRef = useRef(null);
  const [displayName, setDisplayName] = useState(() => getStoredUser()?.name || getStoredUser()?.email || "User");
  const [userEmail, setUserEmail] = useState(() => getStoredUser()?.email || "");
  const [avatarSrc, setAvatarSrc] = useState(() => resolveAvatarUrl(getStoredUser()));
  const [alerts, setAlerts] = useState([]);
  const [notifOpen, setNotifOpen] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [navPulse, setNavPulse] = useState(0);

  const closeMobile = useCallback(() => setMobileOpen(false), []);

  const loadSidebarData = useCallback(async () => {
    const storedUser = getStoredUser();
    if (!storedUser) return;

    setDisplayName(storedUser.name || storedUser.email || "User");
    setUserEmail(storedUser.email || "");
    setAvatarSrc(resolveAvatarUrl(storedUser));

    try {
      const [profileRes, alertsRes] = await Promise.all([
        fetchProfile(),
        getExpirationAlerts(),
      ]);
      setDisplayName(profileRes.data?.name || storedUser.name || storedUser.email || "User");
      setUserEmail(profileRes.data?.email || storedUser.email || "");
      setAvatarSrc(resolveAvatarUrl(profileRes.data) || resolveAvatarUrl(storedUser));
      setAlerts(Array.isArray(alertsRes.data) ? alertsRes.data : []);
    } catch {
      setAlerts([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSidebarData();
  }, [loadSidebarData, location.pathname]);

  useEffect(() => {
    setNotifOpen(false);
    setMobileOpen(false);
    setNavPulse((n) => n + 1);
  }, [location.pathname]);

  useEffect(() => {
    const refresh = () => loadSidebarData();
    window.addEventListener("focus", refresh);
    window.addEventListener("ecotech:user-updated", refresh);
    const interval = window.setInterval(refresh, 60000);
    return () => {
      window.removeEventListener("focus", refresh);
      window.removeEventListener("ecotech:user-updated", refresh);
      window.clearInterval(interval);
    };
  }, [loadSidebarData]);

  useEffect(() => {
    if (!mobileOpen) return undefined;
    const onKey = (event) => {
      if (event.key === "Escape") closeMobile();
    };
    document.body.classList.add("sidebar-mobile-open");
    window.addEventListener("keydown", onKey);
    return () => {
      document.body.classList.remove("sidebar-mobile-open");
      window.removeEventListener("keydown", onKey);
    };
  }, [mobileOpen, closeMobile]);
  const logout = () => {
    clearSession();
    navigate("/");
  };

  const onNavKeyDown = (event) => {
    if (!["ArrowDown", "ArrowUp", "Home", "End"].includes(event.key)) return;
    const links = Array.from(navRef.current?.querySelectorAll("a.sidebar-link") || []);
    if (!links.length) return;
    const index = links.indexOf(document.activeElement);
    if (index < 0) return;

    event.preventDefault();
    let next = index;
    if (event.key === "ArrowDown") next = (index + 1) % links.length;
    if (event.key === "ArrowUp") next = (index - 1 + links.length) % links.length;
    if (event.key === "Home") next = 0;
    if (event.key === "End") next = links.length - 1;
    links[next]?.focus();
  };

  const inventoryPath = items.some((item) => item.to === "/inventory") ? "/inventory" : "/dashboard";
  const statusText = loading ? "Loading..." : getStatusText(alerts);

  return (
    <div className="sidebar-root">
      <header className="mobile-topbar">
        <button
          type="button"
          className="mobile-menu-btn"
          aria-label={mobileOpen ? "Close navigation menu" : "Open navigation menu"}
          aria-expanded={mobileOpen}
          aria-controls="app-sidebar"
          onClick={() => setMobileOpen((open) => !open)}
        >
          <MenuIcon open={mobileOpen} />
        </button>

        <div className="mobile-topbar-brand">
          <span className="sidebar-title-eco">Eco</span>
          <span className="sidebar-title-tech">Tech</span>
        </div>

        <button
          type="button"
          className={`mobile-topbar-avatar ${alerts.length ? "has-pulse" : ""}`}
          onClick={() => setMobileOpen(true)}
          aria-label="Open account menu"
        >
          {avatarSrc ? (
            <img src={avatarSrc} alt="" className="sidebar-user-avatar-img" />
          ) : (
            getInitial(displayName)
          )}
          {alerts.length > 0 && (
            <span className="mobile-topbar-badge">{alerts.length > 9 ? "9+" : alerts.length}</span>
          )}
        </button>
      </header>

      <div
        className={`sidebar-backdrop ${mobileOpen ? "is-open" : ""}`}
        onClick={closeMobile}
        aria-hidden="true"
      />

      <aside
        id="app-sidebar"
        className={`sidebar-shell ${mobileOpen ? "is-mobile-open" : ""}`}
        aria-label="Main navigation"
      >
        <div className="sidebar-ambient" aria-hidden="true" />

        <div className="sidebar-inner">
          <div className="sidebar-brand">
            <div className="sidebar-brand-text">
              <p className="sidebar-title">
                <span className="sidebar-title-eco">Eco</span>
                <span className="sidebar-title-tech">Tech</span>
              </p>
              <p className="sidebar-subtitle-label">{portalLabel}</p>
            </div>
            <button
              type="button"
              className="sidebar-close-btn"
              aria-label="Close navigation menu"
              onClick={closeMobile}
            >
              <MenuIcon open />
            </button>
          </div>

          <div className="sidebar-user-block">
            <div className="sidebar-user-card">
              <span className={`sidebar-user-avatar ${alerts.length ? "has-pulse" : ""}`} aria-hidden="true">
                {avatarSrc ? (
                  <img src={avatarSrc} alt="" className="sidebar-user-avatar-img" />
                ) : (
                  getInitial(displayName)
                )}
              </span>
              <div className="sidebar-user-meta">
                <p className="sidebar-user-name" title={displayName}>
                  {displayName}
                </p>
                <p className={`sidebar-user-status ${alerts.length ? "has-alerts" : ""}`}>
                  {statusText}
                </p>
              </div>
              <button
                type="button"
                className={`sidebar-notif-btn ${notifOpen ? "is-active" : ""}`}
                onClick={() => setNotifOpen((open) => !open)}
                aria-label={`Notifications${alerts.length ? `, ${alerts.length} unread` : ""}`}
                aria-expanded={notifOpen}
                title="Notifications"
              >
                <SidebarIcon name="bell" />
                {alerts.length > 0 && (
                  <span className="sidebar-notif-badge">{alerts.length > 9 ? "9+" : alerts.length}</span>
                )}
              </button>
            </div>

            <div className={`sidebar-notif-drawer ${notifOpen ? "is-open" : ""}`}>
              <div className="sidebar-notif-drawer-inner">
                <div className="sidebar-notif-panel">
                  {alerts.length === 0 ? (
                    <p className="sidebar-notif-empty">You&apos;re all caught up. No expiring pantry items.</p>
                  ) : (
                    <>
                      <ul className="sidebar-notif-list">
                        {alerts.slice(0, 5).map((item) => (
                          <li key={item.id}>
                            <span className="sidebar-notif-item-name">{item.food_name}</span>
                            <span className={`sidebar-notif-item-meta ${item.expiry_alert === "expired" ? "is-expired" : ""}`}>
                              {item.expiry_alert === "expired" ? "Expired" : "Expiring soon"}
                            </span>
                          </li>
                        ))}
                      </ul>
                      <Link to={inventoryPath} className="sidebar-notif-link" onClick={() => { setNotifOpen(false); closeMobile(); }}>
                        View all in inventory
                      </Link>
                    </>
                  )}
                </div>
              </div>
            </div>
          </div>

          <nav
            className="sidebar-nav"
            ref={navRef}
            aria-label="Primary"
            onKeyDown={onNavKeyDown}
          >
            {items.map((item, index) => (
              <NavLink
                key={`${item.to}-${navPulse}`}
                to={item.to}
                end={item.to === "/admin"}
                title={item.label}
                onClick={closeMobile}
                className={({ isActive }) =>
                  `sidebar-link ${isActive ? "sidebar-link-active" : ""}`
                }
                style={{ "--nav-delay": `${index * 0.05}s` }}
              >
                <span className="sidebar-link-indicator" aria-hidden="true" />
                <span className="sidebar-link-icon">
                  <SidebarIcon name={item.icon} />
                </span>
                <span className="sidebar-label">{item.label}</span>
              </NavLink>
            ))}
          </nav>

          <div className="sidebar-footer">
            {userEmail && (
              <p className="sidebar-user-email" title={userEmail}>
                {userEmail}
              </p>
            )}
            <button
              type="button"
              className="sidebar-link w-full"
              onClick={logout}
              title="Log Out"
            >
              <span className="sidebar-link-icon">
                <SidebarIcon name="logout" />
              </span>
              <span className="sidebar-label">Log Out</span>
            </button>
          </div>
        </div>
      </aside>
    </div>
  );
}
