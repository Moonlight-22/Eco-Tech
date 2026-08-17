import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:5000/api";

export const api = axios.create({
  baseURL: API_BASE_URL,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("ecotech_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const setSession = ({ token, user }) => {
  localStorage.setItem("ecotech_token", token);
  localStorage.setItem("ecotech_user", JSON.stringify(user));
  window.dispatchEvent(new Event("ecotech:user-updated"));
};

export const clearSession = () => {
  localStorage.removeItem("ecotech_token");
  localStorage.removeItem("ecotech_user");
};

export const getStoredUser = () => {
  const raw = localStorage.getItem("ecotech_user");
  return raw ? JSON.parse(raw) : null;
};

export const fetchProfile = () => api.get("/profile");
export const updateProfile = (payload) => api.put("/profile", payload);
export const updateProfileAccount = (payload) => api.put("/profile/account", payload);
export const uploadProfileAvatar = (file) => {
  const formData = new FormData();
  formData.append("image", file);
  return api.post("/profile/avatar", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
};
export const deleteProfileAvatar = () => api.delete("/profile/avatar");

export const apiOrigin = () => {
  const base = import.meta.env.VITE_API_URL || "http://localhost:5000/api";
  return String(base).replace(/\/api\/?$/, "");
};

export const resolveAvatarUrl = (userOrUrl) => {
  if (!userOrUrl) return null;
  if (typeof userOrUrl === "string") {
    if (userOrUrl.startsWith("http") || userOrUrl.startsWith("blob:")) return userOrUrl;
    return `${apiOrigin()}${userOrUrl.startsWith("/") ? userOrUrl : `/${userOrUrl}`}`;
  }
  if (userOrUrl.avatar_url) return resolveAvatarUrl(userOrUrl.avatar_url);
  if (userOrUrl.avatar_filename) {
    return `${apiOrigin()}/api/uploads/avatars/${userOrUrl.avatar_filename}`;
  }
  return null;
};

export const calculateBmr = (payload) => api.post("/calculate-bmr", payload);
export const processFood = (payload) => api.post("/process-food", payload);
export const scanReceipt = (formData) =>
  api.post("/inventory/from-receipt", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
export const confirmReceiptItems = (payload) =>
  api.post("/inventory/from-receipt/confirm", payload);
export const getAiRecipes = (force = false) =>
  api.get("/ai/recipes", { params: force ? { force: 1 } : {} });
export const getAiRecommendations = (force = false) =>
  api.get("/ai/recommendations", { params: force ? { force: 1 } : {} });
export const getExpirationAlerts = () => api.get("/expiration-alerts");
export const getAnalytics = () => api.get("/analytics");
export const getWeeklyAnalytics = () => api.get("/analytics/weekly");
export const getMonthlyAnalytics = () => api.get("/analytics/monthly");
export const getWasteCategories = () => api.get("/analytics/waste-categories");
export const getAnalyticsInsights = () => api.get("/analytics/insights");
export const updateInventoryStatus = (id, payload) => api.patch(`/inventory/${id}`, payload);
export const getAdminSummary = () => api.get("/admin/summary");
export const getAdminUsers = () => api.get("/admin/users");
export const createAdminUser = (payload) => api.post("/admin/users", payload);
export const updateAdminUser = (id, payload) => api.put(`/admin/users/${id}`, payload);
export const deleteAdminUser = (id) => api.delete(`/admin/users/${id}`);
export const getAdminItems = () => api.get("/admin/items");
export const createAdminItem = (payload) => api.post("/admin/items", payload);
export const updateAdminItem = (id, payload) => api.put(`/admin/items/${id}`, payload);
export const deleteAdminItem = (id) => api.delete(`/admin/items/${id}`);
