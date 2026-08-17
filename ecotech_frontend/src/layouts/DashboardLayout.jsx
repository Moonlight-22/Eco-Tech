import { Navigate } from "react-router-dom";
import AppSidebar from "../components/AppSidebar.jsx";
import PageTransition from "../components/PageTransition.jsx";
import { getStoredUser } from "../services/api.jsx";

const userNavItems = [
  { to: "/dashboard", label: "Dashboard", icon: "dashboard" },
  { to: "/upload", label: "Upload", icon: "upload" },
  { to: "/analytics", label: "Daily Report", icon: "report" },
  { to: "/inventory", label: "Inventory", icon: "inventory" },
  { to: "/profile", label: "Profile", icon: "profile" },
];

export default function DashboardLayout() {
  const user = getStoredUser();

  if (user?.role === "admin") {
    return <Navigate to="/admin" replace />;
  }

  return (
    <div className="app-shell">
      <AppSidebar items={userNavItems} portalLabel="User Portal" />
      <main className="app-main">
        <PageTransition />
      </main>
    </div>
  );
}
