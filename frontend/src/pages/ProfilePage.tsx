import React from "react";
import Footer from "../components/Footer";
import Navbar from "../components/Navbar";
import UserProfile from "../components/UserProfile";
import UserReviews from "../components/UserReviews";
import { useViewerId } from "../services/session";

const ProfilePage: React.FC = () => {
  const id = useViewerId();
  return (
    <div className="profile min-h-screen">
      <Navbar />
      <main className="wrap profile-content">
        <h1 className="text-4xl font-extrabold text-center text-white mb-10">
          Профиль пользователя
        </h1>
        {id === null ? <p className="text-center text-white">Войдите, чтобы открыть профиль.</p> : (
        <div key={id} className="profile-grid">
          <div className="min-w-0">
            <UserProfile />
          </div>
          <div className="min-w-0">
            <UserReviews userId={id} />
          </div>
        </div>
        )}
      </main>
      <Footer />
    </div>
  );
};

export default ProfilePage;