export default function FrequencyPanel({ spectrumSrc }) {
  return (
    <div className="glass-panel rounded-2xl p-5">
      <h3 className="mb-4 text-sm font-semibold uppercase tracking-wider text-forensic-cyan">
        Frequency Domain (FFT)
      </h3>
      <div className="overflow-hidden rounded-xl border border-forensic-border bg-black/40">
        <img src={spectrumSrc} alt="FFT spectrum" className="w-full object-contain" />
      </div>
      <p className="mt-3 text-xs leading-relaxed text-forensic-muted">
        This spectrum plots the image's frequency components. Sharp, regular
        peaks away from the center often indicate periodic upsampling
        artifacts common in GAN/diffusion decoders; a smooth falloff is more
        typical of natural camera sensor noise.
      </p>
    </div>
  );
}
