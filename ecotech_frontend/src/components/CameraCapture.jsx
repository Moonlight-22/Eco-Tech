import { useCallback, useEffect, useRef, useState } from "react";

/**
 * Live camera preview + snapshot capture for OCR / Receipt / Classifier.
 * Captures a JPEG File and passes it to onCapture.
 */
export default function CameraCapture({ enabled = true, disabled = false, onCapture }) {
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");
  const [secureOk, setSecureOk] = useState(true);

  const stopCamera = useCallback(() => {
    const stream = streamRef.current;
    streamRef.current = null;
    if (stream) {
      stream.getTracks().forEach((track) => track.stop());
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setRunning(false);
  }, []);

  const startCamera = useCallback(async () => {
    setError("");
    if (typeof window !== "undefined" && !window.isSecureContext) {
      setError("Camera needs HTTPS or localhost.");
      return;
    }
    if (!navigator?.mediaDevices?.getUserMedia) {
      setError("This browser does not support camera access.");
      return;
    }

    stopCamera();

    const attempts = [
      { facingMode: { ideal: "environment" }, width: { ideal: 1920 }, height: { ideal: 1080 } },
      { facingMode: "environment" },
      { facingMode: "user" },
      true,
    ];

    let lastError = null;
    for (const constraints of attempts) {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          audio: false,
          video: constraints,
        });
        streamRef.current = stream;
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          await videoRef.current.play().catch(() => {});
        }
        setRunning(true);
        setError("");
        return;
      } catch (err) {
        lastError = err;
      }
    }

    const message = lastError?.message || String(lastError || "");
    if (/Permission|NotAllowed|denied/i.test(message)) {
      setError("Camera permission denied. Allow camera access and try again.");
    } else if (/NotFound|DevicesNotFound/i.test(message)) {
      setError("No camera found on this device.");
    } else {
      setError(message || "Could not start camera.");
    }
    setRunning(false);
  }, [stopCamera]);

  const capturePhoto = useCallback(async () => {
    const video = videoRef.current;
    if (!video || !running || disabled) return;

    const width = video.videoWidth || 1280;
    const height = video.videoHeight || 720;
    if (!width || !height) {
      setError("Camera is not ready yet. Wait a moment and try again.");
      return;
    }

    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    // Match CSS un-mirror so capture matches what the user framed
    ctx.translate(width, 0);
    ctx.scale(-1, 1);
    ctx.drawImage(video, 0, 0, width, height);

    const blob = await new Promise((resolve) => {
      canvas.toBlob(resolve, "image/jpeg", 0.92);
    });
    if (!blob) {
      setError("Could not capture photo.");
      return;
    }

    const file = new File([blob], `camera-capture-${Date.now()}.jpg`, {
      type: "image/jpeg",
      lastModified: Date.now(),
    });
    onCapture?.(file);
  }, [disabled, onCapture, running]);

  useEffect(() => {
    setSecureOk(typeof window !== "undefined" ? window.isSecureContext : true);
  }, []);

  useEffect(() => {
    if (!enabled) {
      stopCamera();
      return undefined;
    }
    const timer = window.setTimeout(() => {
      startCamera();
    }, 200);
    return () => {
      window.clearTimeout(timer);
      stopCamera();
    };
  }, [enabled, startCamera, stopCamera]);

  if (!enabled) return null;

  return (
    <div className="camera-capture">
      <div className="camera-capture-frame">
        <video
          ref={videoRef}
          className="camera-capture-video is-unmirrored"
          playsInline
          muted
          autoPlay
        />
        {running && (
          <div className="camera-focus-point" aria-hidden="true">
            <span className="camera-focus-ring" />
            <span className="camera-focus-cross-h" />
            <span className="camera-focus-cross-v" />
          </div>
        )}
        {!running && (
          <div className="camera-capture-placeholder">
            <p>Camera preview</p>
          </div>
        )}
      </div>

      <div className="camera-capture-actions">
        {!running ? (
          <button type="button" className="glass-button" onClick={startCamera} disabled={disabled}>
            Start camera
          </button>
        ) : (
          <>
            <button
              type="button"
              className="glass-button"
              onClick={capturePhoto}
              disabled={disabled}
            >
              Capture photo
            </button>
            <button type="button" className="glass-button" onClick={stopCamera} disabled={disabled}>
              Stop camera
            </button>
          </>
        )}
      </div>

      <div className="camera-capture-status">
        {!secureOk && (
          <p className="text-sm text-amber-300">Open the app via localhost or HTTPS for camera access.</p>
        )}
        {error ? (
          <p className="text-sm text-amber-300">{error}</p>
        ) : (
          <p className="text-sm text-slate-400">
            {running
              ? "Center the subject on the focus point, then tap Capture photo."
              : "Start the camera to take a photo for processing."}
          </p>
        )}
      </div>
    </div>
  );
}
