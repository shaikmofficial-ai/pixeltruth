import { Route, Routes } from "react-router-dom";
import Header from "./components/Header.jsx";
import Home from "./pages/Home.jsx";
import About from "./pages/About.jsx";

export default function App() {
  return (
    <div className="relative min-h-screen">
      <div className="scanline-overlay" />
      <div className="relative z-10">
        <Header />
        <main>
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/about" element={<About />} />
          </Routes>
        </main>
        <footer className="mx-auto max-w-6xl px-4 py-8 text-center text-xs text-forensic-muted sm:px-6">
          PixelTruth — forensic-style AI image detection demo. Results are
          probabilistic, not definitive.
        </footer>
      </div>
    </div>
  );
}
