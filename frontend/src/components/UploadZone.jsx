import { useCallback, useRef, useState } from "react";

const ACCEPTED_TYPES = ["image/jpeg", "image/png", "image/webp", "image/jpg"];

export default function UploadZone({ onFilesSelected, multiple, disabled }) {
  const [isDragOver, setIsDragOver] = useState(false);
  const inputRef = useRef(null);

  const filterValid = useCallback(
    (fileList) =>
      Array.from(fileList).filter((f) => ACCEPTED_TYPES.includes(f.type)),
    []
  );

  const handleFiles = useCallback(
    (fileList) => {
      const valid = filterValid(fileList);
      if (valid.length === 0) return;
      onFilesSelected(multiple ? valid : [valid[0]]);
    },
    [filterValid, multiple, onFilesSelected]
  );

  const handleDrop = useCallback(
    (e) => {
      e.preventDefault();
      setIsDragOver(false);
      if (disabled) return;
      handleFiles(e.dataTransfer.files);
    },
    [disabled, handleFiles]
  );

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        if (!disabled) setIsDragOver(true);
      }}
      onDragLeave={() => setIsDragOver(false)}
      onDrop={handleDrop}
      onClick={() => !disabled && inputRef.current?.click()}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if ((e.key === "Enter" || e.key === " ") && !disabled) {
          inputRef.current?.click();
        }
      }}
      className={`group relative flex cursor-pointer flex-col items-center justify-center gap-3 rounded-2xl border-2 border-dashed px-6 py-14 text-center transition-all duration-200 ${
        isDragOver
          ? "border-forensic-cyan bg-forensic-cyan/5 shadow-glow scale-[1.01]"
          : "border-forensic-border bg-forensic-panel/60 hover:border-forensic-cyan/60 hover:bg-forensic-panel"
      } ${disabled ? "pointer-events-none opacity-50" : ""}`}
    >
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPTED_TYPES.join(",")}
        multiple={multiple}
        className="hidden"
        onChange={(e) => e.target.files && handleFiles(e.target.files)}
      />

      <div
        className={`flex h-16 w-16 items-center justify-center rounded-full border transition-colors ${
          isDragOver
            ? "border-forensic-cyan bg-forensic-cyan/10"
            : "border-forensic-border bg-forensic-panel2 group-hover:border-forensic-cyan/50"
        }`}
      >
        <svg
          xmlns="http://www.w3.org/2000/svg"
          className={`h-7 w-7 transition-colors ${
            isDragOver ? "text-forensic-cyan" : "text-forensic-muted group-hover:text-forensic-cyan"
          }`}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={1.5}
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5M16.5 7.5L12 3m0 0L7.5 7.5M12 3v13.5"
          />
        </svg>
      </div>

      <div>
        <p className="text-sm font-semibold text-forensic-text">
          {isDragOver
            ? "Drop to analyze"
            : `Drag & drop ${multiple ? "images" : "an image"} here`}
        </p>
        <p className="mt-1 text-xs text-forensic-muted">
          or click to browse &middot; JPG, PNG, WEBP
        </p>
      </div>
    </div>
  );
}
