import { lazy, Suspense } from "react";
import { Route, Routes } from "react-router-dom";
import Header from "./components/Header.jsx";
import Home from "./pages/Home.jsx";
import About from "./pages/About.jsx";
const Video = lazy(() => import("./pages/Video.jsx"));
import ModelInfo from "./pages/ModelInfo.jsx";
import DetectorStatus from "./components/DetectorStatus.jsx";

export default function App() {
  return (
    <div className="relative min-h-screen">
      <div className="scanline-overlay" />
      <div className="relative z-10">
        <Header />
        <DetectorStatus />
        <main>
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/about" element={<About />} />
            <Route path="/video" element={<Suspense fallback={<p className="p-8 text-forensic-muted">Loading video analyzer…</p>}><Video /></Suspense>} />
            <Route path="/model-info" element={<ModelInfo />} />
          </Routes>
        </main>
        <footer className="mx-auto max-w-6xl px-4 py-8 text-center text-xs text-forensic-muted sm:px-6">
          PixelTruth — pretrained image and video detection. Results are
          probabilistic, not definitive.
        </footer>
      </div>
    </div>
  );
}
