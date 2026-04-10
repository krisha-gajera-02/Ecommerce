import { useNavigate } from "react-router-dom";

const Home = () => {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-gradient-to-b from-indigo-200 via-purple-200 to-pink-200 text-gray-800">
      <header className="flex flex-col items-center justify-center pt-16 pb-10">
        <h1 className="text-center text-5xl md:text-7xl font-extrabold tracking-tight text-purple-800">
          Welcome to Ecommerce App
        </h1>
        <p className="mt-4 text-center text-lg max-w-2xl mx-auto opacity-90">
          Browse products, manage your account, and shop with confidence.
        </p>
      </header>

      <main className="flex flex-1 items-center justify-center px-4">
        <div className="w-full max-w-md bg-white rounded-3xl shadow-2xl p-10">
          <h2 className="text-gray-800 text-2xl font-semibold text-center mb-8">
            Get started
          </h2>
          <div className="flex flex-col gap-4">
            <button
              onClick={() => navigate("/login")}
              className="w-full py-3 rounded-lg bg-white text-indigo-700 font-semibold hover:bg-white/90 transition"
            >
              Login
            </button>
            <button
              onClick={() => navigate("/register")}
              className="w-full py-3 rounded-lg bg-white text-indigo-700 font-semibold hover:bg-white/90 transition"
            >
              Register
            </button>
          </div>
        </div>
      </main>
    </div>
  );
};

export default Home;
