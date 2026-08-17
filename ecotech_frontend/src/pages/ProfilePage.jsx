import { useEffect, useRef, useState } from "react";
import Modal from "../components/Modal.jsx";
import ProfileCard from "../components/ProfileCard.jsx";
import {
  deleteProfileAvatar,
  fetchProfile,
  getStoredUser,
  resolveAvatarUrl,
  setSession,
  updateProfileAccount,
  uploadProfileAvatar,
} from "../services/api.jsx";

function getInitial(name) {
  const trimmed = (name || "").trim();
  return trimmed ? trimmed.charAt(0).toUpperCase() : "?";
}

export default function ProfilePage() {
  const storedUser = getStoredUser();
  const fileInputRef = useRef(null);
  const cameraInputRef = useRef(null);
  const [profile, setProfile] = useState(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);
  const [avatarBusy, setAvatarBusy] = useState(false);
  const [previewUrl, setPreviewUrl] = useState("");
  const [nameModalOpen, setNameModalOpen] = useState(false);
  const [passwordModalOpen, setPasswordModalOpen] = useState(false);
  const [nameForm, setNameForm] = useState({ name: storedUser?.name || "" });
  const [passwordForm, setPasswordForm] = useState({
    old_password: "",
    new_password: "",
    confirm_password: "",
  });

  const load = async () => {
    const response = await fetchProfile();
    setProfile(response.data);
    setNameForm({ name: response.data.name || "" });
    const token = localStorage.getItem("ecotech_token");
    if (token) {
      setSession({ token, user: { ...getStoredUser(), ...response.data } });
    }
  };

  useEffect(() => {
    load().catch((err) => setError(err.response?.data?.error || err.message));
  }, []);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const syncUser = (user) => {
    setProfile(user);
    const token = localStorage.getItem("ecotech_token");
    if (token) setSession({ token, user: { ...getStoredUser(), ...user } });
  };

  const saveName = async (event) => {
    event.preventDefault();
    setSaving(true);
    setError("");
    setMessage("");
    try {
      const response = await updateProfileAccount({ name: nameForm.name.trim() });
      syncUser(response.data);
      setNameModalOpen(false);
      setMessage("Name updated successfully.");
    } catch (err) {
      setError(err.response?.data?.error || err.message);
    } finally {
      setSaving(false);
    }
  };

  const savePassword = async (event) => {
    event.preventDefault();
    setSaving(true);
    setError("");
    setMessage("");
    try {
      if (passwordForm.new_password !== passwordForm.confirm_password) {
        setError("New passwords do not match.");
        return;
      }
      if (!passwordForm.old_password) {
        setError("Enter your current password.");
        return;
      }
      const response = await updateProfileAccount({
        old_password: passwordForm.old_password,
        new_password: passwordForm.new_password,
      });
      syncUser(response.data);
      setPasswordForm({ old_password: "", new_password: "", confirm_password: "" });
      setPasswordModalOpen(false);
      setMessage("Password updated successfully.");
    } catch (err) {
      setError(err.response?.data?.error || err.message);
    } finally {
      setSaving(false);
    }
  };

  const uploadAvatarFile = async (file) => {
    if (!file) return;
    if (!file.type.startsWith("image/")) {
      setError("Please choose an image file (JPG, PNG, WEBP, or GIF).");
      return;
    }
    if (file.size > 8 * 1024 * 1024) {
      setError("Image must be under 8 MB.");
      return;
    }

    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(URL.createObjectURL(file));
    setAvatarBusy(true);
    setError("");
    setMessage("");
    try {
      const response = await uploadProfileAvatar(file);
      syncUser(response.data);
      setMessage("Profile photo updated.");
    } catch (err) {
      setError(err.response?.data?.error || err.message);
    } finally {
      setAvatarBusy(false);
    }
  };

  const onAvatarChange = async (event) => {
    const file = event.target.files?.[0];
    await uploadAvatarFile(file);
    event.target.value = "";
  };

  const removeAvatar = async () => {
    setAvatarBusy(true);
    setError("");
    setMessage("");
    try {
      const response = await deleteProfileAvatar();
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      setPreviewUrl("");
      syncUser(response.data);
      setMessage("Profile photo removed.");
    } catch (err) {
      setError(err.response?.data?.error || err.message);
    } finally {
      setAvatarBusy(false);
    }
  };

  const displayName = profile?.name || storedUser?.name || "-";
  const avatarSrc = previewUrl || resolveAvatarUrl(profile) || resolveAvatarUrl(storedUser);

  return (
    <div className="profile-page space-y-4">
      <section className="panel profile-hero">
        <div className="profile-hero-copy">
          <p className="page-header">Account</p>
          <h1 className="mt-1 text-xl font-bold text-white sm:text-2xl">Profile & Calorie Management</h1>
          <p className="mt-1 text-sm text-slate-400">
            Update your photo, account details, and daily calorie target.
          </p>
        </div>
      </section>

      <div className="profile-layout">
        <section className="panel profile-account-card">
          <div className="profile-avatar-block">
            <div className={`profile-avatar ${avatarBusy ? "is-busy" : ""}`} aria-hidden={!avatarSrc}>
              {avatarSrc ? (
                <img src={avatarSrc} alt="" className="profile-avatar-img" />
              ) : (
                <span className="profile-avatar-initial">{getInitial(displayName)}</span>
              )}
            </div>

            <div className="profile-avatar-meta">
              <h2 className="text-base font-semibold text-white sm:text-lg">{displayName}</h2>
              <p className="text-xs text-slate-400 sm:text-sm">{profile?.email || storedUser?.email || ""}</p>
              <div className="profile-avatar-actions">
                <button
                  type="button"
                  className="secondary-button text-xs"
                  disabled={avatarBusy}
                  onClick={() => fileInputRef.current?.click()}
                >
                  {avatarBusy ? "Uploading…" : "Upload photo"}
                </button>
                <button
                  type="button"
                  className="secondary-button text-xs"
                  disabled={avatarBusy}
                  onClick={() => cameraInputRef.current?.click()}
                >
                  Camera
                </button>
                {(avatarSrc || profile?.avatar_filename) && (
                  <button
                    type="button"
                    className="secondary-button text-xs"
                    disabled={avatarBusy}
                    onClick={removeAvatar}
                  >
                    Remove
                  </button>
                )}
              </div>
              <p className="profile-avatar-hint">JPG, PNG, WEBP, or GIF · max 8 MB</p>
            </div>

            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              className="hidden"
              onChange={onAvatarChange}
            />
            <input
              ref={cameraInputRef}
              type="file"
              accept="image/*"
              capture="user"
              className="hidden"
              onChange={onAvatarChange}
            />
          </div>

          <div className="profile-account-header">
            <div>
              <h2 className="text-base font-semibold text-white">Account Details</h2>
              <p className="mt-0.5 text-xs text-slate-400">Your login and role information</p>
            </div>
            <div className="profile-account-actions">
              <button type="button" className="secondary-button text-xs" onClick={() => setNameModalOpen(true)}>
                Change Name
              </button>
              <button type="button" className="secondary-button text-xs" onClick={() => setPasswordModalOpen(true)}>
                Change Password
              </button>
            </div>
          </div>

          <div className="profile-fields-grid">
            <label className="profile-field">
              <span>Name</span>
              <div className="profile-readonly">{displayName}</div>
            </label>
            <label className="profile-field">
              <span>Email</span>
              <div className="profile-readonly">{profile?.email || storedUser?.email || "-"}</div>
            </label>
            <label className="profile-field">
              <span>Role</span>
              <div className="profile-readonly capitalize">{profile?.role || storedUser?.role}</div>
            </label>
            <label className="profile-field">
              <span>Account Status</span>
              <div className="profile-readonly capitalize">{profile?.account_status || "active"}</div>
            </label>
          </div>
        </section>

        <ProfileCard profile={profile} onUpdated={load} />
      </div>

      <Modal open={nameModalOpen} onClose={() => setNameModalOpen(false)} title="Change Name">
        <form className="space-y-4" onSubmit={saveName}>
          <label className="profile-field">
            <span>Name</span>
            <input
              className="dark-input"
              value={nameForm.name}
              onChange={(event) => setNameForm({ name: event.target.value })}
              required
            />
          </label>
          <div className="flex flex-wrap gap-3">
            <button type="submit" className="primary-button" disabled={saving}>
              {saving ? "Saving..." : "Save Changes"}
            </button>
            <button type="button" className="secondary-button" onClick={() => setNameModalOpen(false)}>
              Cancel
            </button>
          </div>
        </form>
      </Modal>

      <Modal open={passwordModalOpen} onClose={() => setPasswordModalOpen(false)} title="Change Password">
        <form className="space-y-4" onSubmit={savePassword}>
          <label className="profile-field">
            <span>Current password</span>
            <input
              type="password"
              className="dark-input"
              value={passwordForm.old_password}
              onChange={(event) => setPasswordForm({ ...passwordForm, old_password: event.target.value })}
              required
            />
          </label>
          <label className="profile-field">
            <span>New password</span>
            <input
              type="password"
              className="dark-input"
              value={passwordForm.new_password}
              onChange={(event) => setPasswordForm({ ...passwordForm, new_password: event.target.value })}
              required
            />
          </label>
          <label className="profile-field">
            <span>Confirm new password</span>
            <input
              type="password"
              className="dark-input"
              value={passwordForm.confirm_password}
              onChange={(event) => setPasswordForm({ ...passwordForm, confirm_password: event.target.value })}
              required
            />
          </label>
          <div className="flex flex-wrap gap-3">
            <button type="submit" className="primary-button" disabled={saving}>
              {saving ? "Saving..." : "Save Changes"}
            </button>
            <button
              type="button"
              className="secondary-button"
              onClick={() => {
                setPasswordModalOpen(false);
                setPasswordForm({ old_password: "", new_password: "", confirm_password: "" });
              }}
            >
              Cancel
            </button>
          </div>
        </form>
      </Modal>

      {message && <p className="text-sm text-[#52c957]">{message}</p>}
      {error && <p className="text-sm text-red-300">{error}</p>}
    </div>
  );
}
