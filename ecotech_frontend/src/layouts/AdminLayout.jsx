import { Navigate } from "react-router-dom";
import AppSidebar from "../components/AppSidebar.jsx";
import PageTransition from "../components/PageTransition.jsx";
import { getStoredUser } from "../services/api.jsx";

const adminNavItems = [{ to: "/admin", label: "Admin Panel", icon: "admin" }];

export default function AdminLayout() {
  const user = getStoredUser();

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (user.role !== "admin") {
    return <Navigate to="/dashboard" replace />;
  }

  return (
    <div className="app-shell">
      <AppSidebar items={adminNavItems} portalLabel="Admin Portal" />
      <main className="app-main">
        <PageTransition />
      </main>
    </div>
  );
}
