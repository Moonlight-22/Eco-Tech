import { useEffect, useMemo, useState } from "react";
import { Navigate } from "react-router-dom";
import {
  createAdminItem,
  createAdminUser,
  deleteAdminItem,
  deleteAdminUser,
  getAdminItems,
  getAdminSummary,
  getAdminUsers,
  getStoredUser,
  updateAdminItem,
  updateAdminUser,
} from "../services/api.jsx";

const emptyUserForm = {
  id: null,
  name: "",
  email: "",
  password: "",
  role: "user",
  age: "",
  gender: "",
  weight_kg: "",
  height_cm: "",
  activity_level: "",
  daily_calorie_goal: "",
};

const emptyItemForm = {
  id: null,
  user_id: "",
  food_name: "",
  category: "",
  quantity: 1,
  unit: "g",
  expiry_date: "",
  consumed_date: "",
  status: "active",
  source: "manual",
};

const tabs = [
  { id: "overview", label: "Overview" },
  { id: "users", label: "Users" },
  { id: "items", label: "Items" },
];

const asFormValue = (value) => value ?? "";

function normalizeDate(value) {
  return value ? String(value).slice(0, 10) : "";
}

function roleBadge(role) {
  return role === "admin" ? "bg-green-500/15 text-green-300" : "bg-slate-800 text-slate-300";
}

function statusBadge(status) {
  return status === "banned"
    ? "bg-red-500/15 text-red-300"
    : "bg-green-500/15 text-green-300";
}

export default function AdminPage() {
  const user = getStoredUser();
  const [activeTab, setActiveTab] = useState("overview");
  const [summary, setSummary] = useState(null);
  const [users, setUsers] = useState([]);
  const [items, setItems] = useState([]);
  const [userForm, setUserForm] = useState(emptyUserForm);
  const [itemForm, setItemForm] = useState(emptyItemForm);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  const userOptions = useMemo(() => users.map((entry) => ({ id: entry.id, label: `${entry.name} (${entry.role})` })), [users]);

  const loadAdminData = async () => {
    const [summaryRes, usersRes, itemsRes] = await Promise.all([getAdminSummary(), getAdminUsers(), getAdminItems()]);
    setSummary(summaryRes.data);
    setUsers(usersRes.data);
    setItems(itemsRes.data);
    setItemForm((current) => (current.user_id || !usersRes.data.length ? current : { ...current, user_id: usersRes.data[0].id }));
  };

  useEffect(() => {
    if (user?.role === "admin") {
      loadAdminData().catch((error) => setMessage(error.response?.data?.error || error.message));
    }
  }, [user?.role]);

  if (user?.role !== "admin") {
    return <Navigate to="/dashboard" replace />;
  }

  const saveUser = async (event) => {
    event.preventDefault();
    setLoading(true);
    setMessage("");
    try {
      const payload = { ...userForm };
      if (!payload.password) {
        delete payload.password;
      }
      if (userForm.id) {
        await updateAdminUser(userForm.id, payload);
        setMessage("User updated.");
      } else {
        await createAdminUser(payload);
        setMessage("User created.");
      }
      setUserForm(emptyUserForm);
      await loadAdminData();
    } catch (error) {
      setMessage(error.response?.data?.error || error.message);
    } finally {
      setLoading(false);
    }
  };

  const editUser = (entry) => {
    setActiveTab("users");
    setUserForm({
      id: entry.id,
      name: asFormValue(entry.name),
      email: asFormValue(entry.email),
      password: "",
      role: entry.role || "user",
      age: asFormValue(entry.age),
      gender: asFormValue(entry.gender),
      weight_kg: asFormValue(entry.weight_kg),
      height_cm: asFormValue(entry.height_cm),
      activity_level: asFormValue(entry.activity_level),
      daily_calorie_goal: asFormValue(entry.daily_calorie_goal),
    });
  };

  const removeUser = async (id) => {
    if (!window.confirm("Remove this user and all related inventory?")) {
      return;
    }
    setMessage("");
    try {
      await deleteAdminUser(id);
      setMessage("User removed.");
      await loadAdminData();
    } catch (error) {
      setMessage(error.response?.data?.error || error.message);
    }
  };

  const setUserStatus = async (id, account_status) => {
    setMessage("");
    try {
      await updateAdminUser(id, { account_status });
      setMessage(account_status === "banned" ? "User banned." : "User activated.");
      await loadAdminData();
    } catch (error) {
      setMessage(error.response?.data?.error || error.message);
    }
  };

  const saveItem = async (event) => {
    event.preventDefault();
    setLoading(true);
    setMessage("");
    try {
      if (itemForm.id) {
        await updateAdminItem(itemForm.id, itemForm);
        setMessage("Item updated.");
      } else {
        await createAdminItem(itemForm);
        setMessage("Item created.");
      }
      setItemForm({ ...emptyItemForm, user_id: users[0]?.id || "" });
      await loadAdminData();
    } catch (error) {
      setMessage(error.response?.data?.error || error.message);
    } finally {
      setLoading(false);
    }
  };

  const editItem = (entry) => {
    setActiveTab("items");
    setItemForm({
      id: entry.id,
      user_id: entry.user_id,
      food_name: asFormValue(entry.food_name),
      category: asFormValue(entry.category),
      quantity: asFormValue(entry.quantity),
      unit: asFormValue(entry.unit) || "g",
      expiry_date: normalizeDate(entry.expiry_date),
      consumed_date: normalizeDate(entry.consumed_date),
      status: entry.status || "active",
      source: entry.source || "manual",
    });
  };

  const removeItem = async (id) => {
    if (!window.confirm("Delete this inventory item?")) {
      return;
    }
    setMessage("");
    try {
      await deleteAdminItem(id);
      setMessage("Item deleted.");
      await loadAdminData();
    } catch (error) {
      setMessage(error.response?.data?.error || error.message);
    }
  };

  return (
    <div className="space-y-6">
      <section className="glass p-6">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <p className="page-header">Administration</p>
            <h1 className="mt-2 text-3xl font-bold">Admin Dashboard</h1>
          </div>
          <div className="flex flex-wrap gap-2">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                type="button"
                className={`text-sm ${activeTab === tab.id ? "primary-button" : "secondary-button"}`}
                onClick={() => setActiveTab(tab.id)}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>
        {message && <p className="mt-4 text-sm text-green-300">{message}</p>}
      </section>

      {activeTab === "overview" && (
        <>
          <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
            {[
              ["Users", summary?.users ?? 0],
              ["Admins", summary?.admin_users ?? 0],
              ["Inventory", summary?.inventory_items ?? 0],
              ["Uploads", summary?.uploads ?? 0],
              ["Active", summary?.active_items ?? 0],
              ["Consumed", summary?.consumed_items ?? 0],
              ["Expired", summary?.expired_items ?? 0],
              ["Carbon saved", `${summary?.total_carbon_saved ?? 0} kg`],
            ].map(([label, value]) => (
              <article key={label} className="kpi-card">
                <span className="text-sm text-slate-400">{label}</span>
                <strong className="text-3xl">{value}</strong>
              </article>
            ))}
          </section>
          <section className="glass p-6">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-2xl font-bold">Recent Inventory</h2>
              <span className="text-sm text-slate-400">{items.length} items</span>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full text-left text-sm">
                <thead className="text-slate-400">
                  <tr>
                    <th className="py-2 pr-4">Owner</th>
                    <th className="py-2 pr-4">Item</th>
                    <th className="py-2 pr-4">Status</th>
                    <th className="py-2 pr-4">Carbon</th>
                  </tr>
                </thead>
                <tbody>
                  {items.slice(0, 8).map((entry) => (
                    <tr key={entry.id} className="border-t border-white/10">
                      <td className="py-3 pr-4">{entry.user_name}</td>
                      <td className="py-3 pr-4">
                        <strong>{entry.food_name}</strong>
                        <div className="text-xs text-slate-400">{entry.category}</div>
                      </td>
                      <td className="py-3 pr-4">{entry.status}</td>
                      <td className="py-3 pr-4">{entry.carbon_total ?? entry.carbon_kg} kg</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}

      {activeTab === "users" && (
        <section className="grid gap-6 xl:grid-cols-[minmax(280px,0.8fr)_minmax(520px,1.2fr)]">
          <form className="glass space-y-4 p-6" onSubmit={saveUser}>
            <div className="flex items-center justify-between gap-3">
              <h2 className="text-2xl font-bold">{userForm.id ? "Edit User" : "Create User"}</h2>
              {userForm.id && (
                <button type="button" className="text-sm text-slate-300 hover:text-white" onClick={() => setUserForm(emptyUserForm)}>
                  Clear
                </button>
              )}
            </div>
            <label className="block space-y-1 text-sm">
              <span>Name</span>
              <input className="glass-input" value={userForm.name} onChange={(event) => setUserForm({ ...userForm, name: event.target.value })} />
            </label>
            <label className="block space-y-1 text-sm">
              <span>Email</span>
              <input type="email" className="glass-input" value={userForm.email} onChange={(event) => setUserForm({ ...userForm, email: event.target.value })} />
            </label>
            <label className="block space-y-1 text-sm">
              <span>Password</span>
              <input type="password" className="glass-input" value={userForm.password} onChange={(event) => setUserForm({ ...userForm, password: event.target.value })} />
            </label>
            <label className="block space-y-1 text-sm">
              <span>Role</span>
              <select className="glass-input" value={userForm.role} onChange={(event) => setUserForm({ ...userForm, role: event.target.value })}>
                <option value="user">User</option>
                <option value="admin">Admin</option>
              </select>
            </label>
            <div className="grid gap-3 md:grid-cols-2">
              <label className="block space-y-1 text-sm">
                <span>Age</span>
                <input type="number" className="glass-input" value={userForm.age} onChange={(event) => setUserForm({ ...userForm, age: event.target.value })} />
              </label>
              <label className="block space-y-1 text-sm">
                <span>Gender</span>
                <input className="glass-input" value={userForm.gender} onChange={(event) => setUserForm({ ...userForm, gender: event.target.value })} />
              </label>
              <label className="block space-y-1 text-sm">
                <span>Weight kg</span>
                <input type="number" step="0.1" className="glass-input" value={userForm.weight_kg} onChange={(event) => setUserForm({ ...userForm, weight_kg: event.target.value })} />
              </label>
              <label className="block space-y-1 text-sm">
                <span>Height cm</span>
                <input type="number" step="0.1" className="glass-input" value={userForm.height_cm} onChange={(event) => setUserForm({ ...userForm, height_cm: event.target.value })} />
              </label>
            </div>
            <label className="block space-y-1 text-sm">
              <span>Activity</span>
              <input className="glass-input" value={userForm.activity_level} onChange={(event) => setUserForm({ ...userForm, activity_level: event.target.value })} />
            </label>
            <label className="block space-y-1 text-sm">
              <span>Daily calorie goal</span>
              <input type="number" className="glass-input" value={userForm.daily_calorie_goal} onChange={(event) => setUserForm({ ...userForm, daily_calorie_goal: event.target.value })} />
            </label>
            <button type="submit" className="glass-button w-full" disabled={loading}>
              {userForm.id ? "Update User" : "Create User"}
            </button>
          </form>

          <section className="glass p-6">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-2xl font-bold">Users</h2>
              <span className="text-sm text-slate-400">{users.length} total</span>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full text-left text-sm">
                <thead className="text-slate-400">
                  <tr>
                    <th className="py-2 pr-4">User</th>
                    <th className="py-2 pr-4">Role</th>
                    <th className="py-2 pr-4">Status</th>
                    <th className="py-2 pr-4">Items</th>
                    <th className="py-2">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((entry) => (
                    <tr key={entry.id} className="border-t border-white/10">
                      <td className="py-3 pr-4">
                        <strong>{entry.name}</strong>
                        <div className="text-xs text-slate-400">{entry.email}</div>
                      </td>
                      <td className="py-3 pr-4">
                        <span className={`status-badge-ready px-2 py-1 text-xs uppercase ${roleBadge(entry.role)}`}>{entry.role}</span>
                      </td>
                      <td className="py-3 pr-4">
                        <span className={`status-badge-ready px-2 py-1 text-xs uppercase ${statusBadge(entry.account_status || "active")}`}>
                          {entry.account_status || "active"}
                        </span>
                      </td>
                      <td className="py-3 pr-4">{entry.inventory_count ?? 0}</td>
                      <td className="py-3">
                        <div className="flex flex-wrap gap-3">
                          <button type="button" className="admin-action-active" onClick={() => setUserStatus(entry.id, "active")}>Active</button>
                          <button type="button" className="admin-action-ban" onClick={() => setUserStatus(entry.id, "banned")}>Ban</button>
                          <button type="button" className="text-green-400 hover:underline" onClick={() => editUser(entry)}>Edit</button>
                          <button type="button" className="admin-action-remove" onClick={() => removeUser(entry.id)}>Remove</button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </section>
      )}

      {activeTab === "items" && (
        <section className="grid gap-6 xl:grid-cols-[minmax(280px,0.8fr)_minmax(620px,1.2fr)]">
          <form className="glass space-y-4 p-6" onSubmit={saveItem}>
            <div className="flex items-center justify-between gap-3">
              <h2 className="text-2xl font-bold">{itemForm.id ? "Edit Item" : "Create Item"}</h2>
              {itemForm.id && (
                <button type="button" className="text-sm text-slate-300 hover:text-white" onClick={() => setItemForm({ ...emptyItemForm, user_id: users[0]?.id || "" })}>
                  Clear
                </button>
              )}
            </div>
            <label className="block space-y-1 text-sm">
              <span>Owner</span>
              <select className="glass-input" value={itemForm.user_id} onChange={(event) => setItemForm({ ...itemForm, user_id: event.target.value })}>
                <option value="">Select owner</option>
                {userOptions.map((option) => (
                  <option key={option.id} value={option.id}>{option.label}</option>
                ))}
              </select>
            </label>
            <label className="block space-y-1 text-sm">
              <span>Food item</span>
              <input className="glass-input" value={itemForm.food_name} onChange={(event) => setItemForm({ ...itemForm, food_name: event.target.value })} />
            </label>
            <label className="block space-y-1 text-sm">
              <span>Category</span>
              <input className="glass-input" value={itemForm.category} onChange={(event) => setItemForm({ ...itemForm, category: event.target.value })} />
            </label>
            <div className="grid gap-3 md:grid-cols-2">
              <label className="block space-y-1 text-sm">
                <span>Quantity</span>
                <input type="number" min="0.1" step="0.1" className="glass-input" value={itemForm.quantity} onChange={(event) => setItemForm({ ...itemForm, quantity: event.target.value })} />
              </label>
              <label className="block space-y-1 text-sm">
                <span>Unit</span>
                <input className="glass-input" value={itemForm.unit} onChange={(event) => setItemForm({ ...itemForm, unit: event.target.value })} />
              </label>
              <label className="block space-y-1 text-sm">
                <span>Expiry date</span>
                <input type="date" className="glass-input" value={itemForm.expiry_date} onChange={(event) => setItemForm({ ...itemForm, expiry_date: event.target.value })} />
              </label>
              <label className="block space-y-1 text-sm">
                <span>Consumed date</span>
                <input type="date" className="glass-input" value={itemForm.consumed_date} onChange={(event) => setItemForm({ ...itemForm, consumed_date: event.target.value })} />
              </label>
            </div>
            <label className="block space-y-1 text-sm">
              <span>Status</span>
              <select className="glass-input" value={itemForm.status} onChange={(event) => setItemForm({ ...itemForm, status: event.target.value })}>
                <option value="active">Active</option>
                <option value="consumed">Consumed</option>
                <option value="expired">Expired</option>
              </select>
            </label>
            <button type="submit" className="glass-button w-full" disabled={loading}>
              {itemForm.id ? "Update Item" : "Create Item"}
            </button>
          </form>

          <section className="glass p-6">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-2xl font-bold">Inventory Items</h2>
              <span className="text-sm text-slate-400">{items.length} total</span>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full text-left text-sm">
                <thead className="text-slate-400">
                  <tr>
                    <th className="py-2 pr-4">Owner</th>
                    <th className="py-2 pr-4">Item</th>
                    <th className="py-2 pr-4">Qty</th>
                    <th className="py-2 pr-4">Status</th>
                    <th className="py-2">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((entry) => (
                    <tr key={entry.id} className="border-t border-white/10">
                      <td className="py-3 pr-4">
                        <strong>{entry.user_name}</strong>
                        <div className="text-xs text-slate-400">{entry.user_email}</div>
                      </td>
                      <td className="py-3 pr-4">
                        <strong>{entry.food_name}</strong>
                        <div className="text-xs text-slate-400">{entry.category}</div>
                      </td>
                      <td className="py-3 pr-4">{entry.quantity} {entry.unit}</td>
                      <td className="py-3 pr-4">{entry.status}</td>
                      <td className="py-3">
                        <div className="flex flex-wrap gap-3">
                          <button type="button" className="text-green-400 hover:underline" onClick={() => editItem(entry)}>Edit</button>
                          <button type="button" className="text-red-300 hover:underline" onClick={() => removeItem(entry.id)}>Delete</button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </section>
      )}
    </div>
  );
}
