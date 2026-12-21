import { API_ORIGIN } from "../config";
import React, { useEffect, useState } from "react";
import { PencilIcon, TrashIcon } from "@heroicons/react/24/solid";
import { api, Profile, ProfileFields } from "../services/api";
import { accessToken, storeAccess } from "../services/session";

type Field = keyof ProfileFields;
const fields: Field[] = ["username", "first_name", "last_name", "email"];
const fieldLabels: { [key: string]: string } = {
  username: "Логин",
  first_name: "Имя",
  last_name: "Фамилия",
  email: "Email",
};

const UserProfile: React.FC = () => {
  const [user, setUser] = useState<Profile | null>(null);
  const [isEditingField, setIsEditingField] = useState<Field | null>(null);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    api.profile(controller.signal).then(result => {
      if (!controller.signal.aborted) setUser(result);
    }).catch(() => {
      if (!controller.signal.aborted) setError("Не удалось загрузить профиль.");
    });
    return () => controller.abort();
  }, []);

  const handleSubmit = async () => {
    if (!isEditingField || busy) return;
    setError("");
    setBusy(true);
    const previous = accessToken();
    try {
      const updated = await api.updateProfile({ [isEditingField]: draft.trim() });
      setUser(updated);
      setIsEditingField(null);
      if (previous && previous === accessToken()) storeAccess(previous, updated.username);
    } catch {
      setError("Не удалось сохранить изменения. Проверьте данные.");
    } finally {
      setBusy(false);
    }
  };

  const updateAvatar = async (file?: File) => {
    if (busy) return;
    if (file && file.size > 5 * 1024 * 1024) return setError("Выберите изображение до 5 МБ.");
    setError("");
    setBusy(true);
    try {
      const { avatar } = await api.avatar(file);
      setUser(current => current && { ...current, avatar });
    } catch {
      setError("Не удалось обновить аватар.");
    } finally {
      setBusy(false);
    }
  };

  const handleAvatarChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (file) updateAvatar(file);
  };

  if (!user) return <div role="status" className="text-center text-xl text-white">{error || "Загрузка..."}</div>;

  return (
    <div className="w-full p-6 bg-gray-800 rounded-xl shadow-md">
      <h1 className="text-3xl font-bold text-center text-white mb-8 bg-gradient-to-r from-red-500 to-orange-500 bg-clip-text text-transparent">
        Данные пользователя
      </h1>
      {error && <p className="text-red-400 text-center mb-4">{error}</p>}

      <div className="flex flex-col items-center mb-8">
        <img
          src={user.avatar ? `${API_ORIGIN}${user.avatar}` : `${API_ORIGIN}/media/avatars/default.png`}
          alt="Аватарка"
          className="rounded-full w-32 h-32 object-cover border-4 border-red-500 shadow-lg"
        />
        <input
          type="file"
          disabled={busy} accept="image/png,image/jpeg,image/gif,image/webp"
          onChange={handleAvatarChange}
          className="hidden"
          id="avatar-upload"
        />
        <div className="flex space-x-4 mt-4">
          <label htmlFor="avatar-upload" className="cursor-pointer">
            <PencilIcon aria-label="Загрузить аватар" className="w-8 h-8 text-white hover:text-red-500 transition-transform transform hover:scale-110" />
          </label>
          <button type="button" aria-label="Удалить аватар" disabled={busy} onClick={() => updateAvatar()}>
            <TrashIcon
            className="w-8 h-8 text-white hover:text-red-500 cursor-pointer transition-transform transform hover:scale-110"
            />
          </button>
        </div>
      </div>

      <div className="space-y-6">
        {fields.map((field) => (
          <div key={field} className="flex justify-between items-center">
            <p className="text-lg text-white font-semibold">
              {fieldLabels[field]}:
              {isEditingField === field ? (
                <input
                  type="text"
                  name={field}
                  value={draft} disabled={busy} aria-label={fieldLabels[field]}
                  onChange={event => setDraft(event.target.value)}
                  className="mt-1 p-3 w-72 border border-gray-600 rounded-xl bg-gray-700 text-white focus:outline-none focus:ring-2 focus:ring-red-500 shadow-md"
                />
              ) : (
                <span className="ml-2 text-gray-300">{user[field]}</span>
              )}
            </p>
            {isEditingField === field ? (
              <button
                onClick={handleSubmit} disabled={busy}
                className="px-4 py-2 bg-gradient-to-r from-red-500 to-orange-500 text-white font-semibold rounded-xl shadow-lg hover:from-red-600 hover:to-orange-600 transition duration-300"
              >
                Сохранить
              </button>
            ) : (
              <button type="button" disabled={busy} aria-label={`Изменить: ${fieldLabels[field]}`}
                onClick={() => { if (!busy) { setDraft(user[field]); setIsEditingField(field); } }}
              >
                <PencilIcon className="w-6 h-6 text-white cursor-pointer hover:text-red-500 transition-transform transform hover:scale-110" />
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};

export default UserProfile;