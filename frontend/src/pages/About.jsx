const SIGNALS = [
  {
    title: "Deep Learning Model",
    weight: "55%",
    body:
      "A pretrained HuggingFace image-classification model analyzes the full image and outputs a probability that it was produced by a generative model (GAN, diffusion, etc.) versus captured by a camera. This is the most information-dense signal since it has learned subtle statistical fingerprints from millions of real and synthetic images.",
  },
  {
    title: "Frequency Domain (FFT) Analysis",
    weight: "25%",
    body:
      "We compute a 2D Fast Fourier Transform of the grayscale image and inspect the frequency spectrum for unusually sharp, regularly-spaced peaks away from the center. Many GAN and diffusion decoders use transposed convolutions or repeated upsampling steps that leave behind periodic grid-like artifacts invisible to the eye but visible in frequency space. Camera photographs tend to show a smoother, more natural falloff.",
  },
  {
    title: "Metadata / EXIF Inspection",
    weight: "20%",
    body:
      "Real cameras almost always embed EXIF metadata: camera make/model, exposure settings, sometimes GPS coordinates and timestamps. AI-generated images and screenshots typically lack this data entirely, or have it stripped during export. We treat the presence of rich camera metadata as a real-photo signal, and its absence as mildly suspicious (though not conclusive on its own, since real photos are often stripped of metadata when shared online).",
  },
];

export default function About() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
      <div className="animate-fadeIn">
        <p className="text-xs font-semibold uppercase tracking-widest text-forensic-cyan">
          How it works
        </p>
        <h1 className="mt-2 text-3xl font-extrabold text-forensic-text sm:text-4xl">
          Multi-Signal Forensic Detection
        </h1>
        <p className="mt-4 text-sm leading-relaxed text-forensic-muted">
          PixelTruth doesn't rely on a single black-box percentage. Instead it
          combines three independent forensic signals into one weighted final
          verdict, and shows you exactly how each signal contributed — so you
          can judge the evidence yourself instead of trusting a single number.
        </p>
      </div>

      <div className="mt-8 space-y-5">
        {SIGNALS.map((signal, i) => (
          <div
            key={signal.title}
            className="glass-panel animate-fadeIn rounded-2xl p-5"
            style={{ animationDelay: `${i * 80}ms` }}
          >
            <div className="mb-2 flex items-center justify-between">
              <h2 className="text-base font-semibold text-forensic-text">{signal.title}</h2>
              <span className="rounded-full border border-forensic-cyan/30 bg-forensic-cyan/10 px-2.5 py-0.5 text-xs font-medium text-forensic-cyan">
                Weight: {signal.weight}
              </span>
            </div>
            <p className="text-sm leading-relaxed text-forensic-muted">{signal.body}</p>
          </div>
        ))}
      </div>

      <div className="glass-panel mt-8 animate-fadeIn rounded-2xl p-5">
        <h2 className="mb-2 text-base font-semibold text-forensic-text">
          Explainability Heatmap
        </h2>
        <p className="text-sm leading-relaxed text-forensic-muted">
          Alongside the numeric signals, PixelTruth renders a Grad-CAM-style
          heatmap overlay highlighting which regions of the image most
          influenced the detection decision — warmer colors indicate regions
          with unusual texture smoothness, edge irregularities, or repeating
          patterns that the analysis flagged as noteworthy.
        </p>
      </div>

      <div className="glass-panel mt-8 animate-fadeIn rounded-2xl border border-forensic-amber/30 p-5">
        <h2 className="mb-2 text-base font-semibold text-forensic-amber">A note on accuracy</h2>
        <p className="text-sm leading-relaxed text-forensic-muted">
          No detector is perfect. Generative models improve constantly, and
          heavily-edited or re-compressed real photos can sometimes trigger
          false positives. Treat PixelTruth's verdict as investigative
          guidance, not definitive proof — especially for high-stakes
          decisions.
        </p>
      </div>
    </div>
  );
}
