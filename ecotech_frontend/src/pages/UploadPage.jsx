import { useEffect, useMemo, useRef, useState } from "react";
import CameraCapture from "../components/CameraCapture.jsx";
import { api, confirmReceiptItems, processFood, scanReceipt } from "../services/api.jsx";
import { defaultUnit, isLiquid, quantityLabel } from "../utils/units.js";

const detectionLabels = {
  text: "Text input",
  ocr: "OCR text detection",
  ocr_recipe: "OCR recipe (combined)",
  image_classification: "Image classification (CNN)",
  receipt_ocr: "Receipt scan (CV OCR)",
  hybrid: "Hybrid OCR + vision",
};

function ReceiptIcon() {
  return (
    <svg className="h-8 w-8 text-green-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M6 2h12v20l-2-1.5L14 22l-2-1.5L10 22l-2-1.5L6 22V2z" />
      <path d="M9 7h6M9 11h6M9 15h4" />
    </svg>
  );
}

function UploadCloudIcon() {
  return (
    <svg className="h-10 w-10 text-slate-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M12 16V8m0 0l-3 3m3-3l3 3" />
      <path d="M4 14a4 4 0 0 1 .5-7.9A5.5 5.5 0 0 1 12 5.5a4.5 4.5 0 0 1 4.4 5.4A3.5 3.5 0 0 1 16 17H6a2 2 0 0 1-2-2z" />
    </svg>
  );
}

function ScanIcon() {
  return (
    <svg className="h-8 w-8 text-sky-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M4 7V5a1 1 0 0 1 1-1h2M4 17v2a1 1 0 0 0 1 1h2M20 7V5a1 1 0 0 0-1-1h-2M20 17v2a1 1 0 0 1-1 1h-2" />
      <path d="M3 12h18" />
    </svg>
  );
}

function CameraIcon() {
  return (
    <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6">
      <path d="M4 8h4l2-2h4l2 2h4v12H4V8z" />
      <circle cx="12" cy="14" r="3.5" />
    </svg>
  );
}

export default function UploadPage() {
  const fileInputRef = useRef(null);
  const processingRef = useRef(false);
  const [form, setForm] = useState({ food_name: "", quantity: 250, expiry_date: "" });
  const [detectionMode, setDetectionMode] = useState("ocr");
  const [inputSource, setInputSource] = useState("upload"); // upload | camera
  const [result, setResult] = useState(null);
  const [receiptDraft, setReceiptDraft] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [fileName, setFileName] = useState("");
  const [dragActive, setDragActive] = useState(false);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [ocrReady, setOcrReady] = useState(null);
  const [classifierReady, setClassifierReady] = useState(null);
  const [receiptReady, setReceiptReady] = useState(null);
  const [backendDown, setBackendDown] = useState(false);

  const unit = useMemo(() => defaultUnit("", form.food_name), [form.food_name]);
  const qtyLabel = useMemo(() => quantityLabel("", form.food_name), [form.food_name]);

  useEffect(() => {
    api.get("/health").then((res) => {
      setBackendDown(false);
      setOcrReady(res.data.ocr_available);
      setClassifierReady(res.data.image_classifier_available);
      setReceiptReady(res.data.receipt_scan_available ?? res.data.ocr_available);
    }).catch(() => {
      setBackendDown(true);
      setOcrReady(false);
      setClassifierReady(false);
      setReceiptReady(false);
      setMessage("Cannot reach backend server. Start it with: python app.py in ecotech_backend");
    });
  }, []);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const submitText = async (event) => {
    event.preventDefault();
    setLoading(true);
    setMessage("");
    setReceiptDraft(null);
    try {
      const response = await processFood({
        food_name: form.food_name,
        quantity: form.quantity,
        unit,
        expiry_date: form.expiry_date || undefined,
      });
      setResult(response.data);
      setMessage("Food processed successfully");
    } catch (error) {
      const isNetwork = !error.response;
      setMessage(
        isNetwork
          ? "Network error — backend is not running. Open a terminal and run: cd ecotech_backend && python app.py"
          : error.response?.data?.error || error.message,
      );
      if (isNetwork) setBackendDown(true);
    } finally {
      setLoading(false);
    }
  };

  const processImageFile = async (file) => {
    if (!file || processingRef.current) return;
    processingRef.current = true;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(URL.createObjectURL(file));
    setFileName(file.name);
    setLoading(true);
    setMessage("");
    setResult(null);
    setReceiptDraft(null);

    const formData = new FormData();
    formData.append("image", file);
    formData.append("quantity", form.quantity);
    if (form.expiry_date) formData.append("expiry_date", form.expiry_date);

    try {
      if (detectionMode === "receipt") {
        const response = await scanReceipt(formData);
        setReceiptDraft({
          ...response.data,
          items: (response.data.items || []).map((item) => ({ ...item, selected: item.selected !== false })),
        });
        setMessage(`Found ${response.data.item_count || response.data.items?.length || 0} foods on receipt — confirm to add`);
      } else {
        formData.append("unit", unit);
        formData.append("detection_mode", detectionMode);
        const response = await api.post("/process-food", formData, {
          headers: { "Content-Type": "multipart/form-data" },
        });
        setResult(response.data);
        const method = detectionLabels[response.data.detection_method] || response.data.detection_method;
        setMessage(`Detected via ${method}`);
      }
    } catch (error) {
      const isNetwork = !error.response;
      setMessage(
        isNetwork
          ? "Network error — backend is not running. Open a terminal and run: cd ecotech_backend && python app.py"
          : error.response?.data?.error || error.message,
      );
      if (error.response?.data?.extracted_text) {
        setReceiptDraft({
          extracted_text: error.response.data.extracted_text,
          items: error.response.data.items || [],
          item_count: 0,
        });
      }
      if (isNetwork) setBackendDown(true);
    } finally {
      setLoading(false);
      processingRef.current = false;
    }
  };

  const analyzeImage = async (event) => {
    const file = event.target.files?.[0];
    await processImageFile(file);
    event.target.value = "";
  };

  const onDrop = async (event) => {
    event.preventDefault();
    setDragActive(false);
    const file = event.dataTransfer.files?.[0];
    if (file?.type.startsWith("image/")) {
      await processImageFile(file);
    }
  };

  const toggleReceiptItem = (index) => {
    setReceiptDraft((prev) => {
      if (!prev) return prev;
      const items = prev.items.map((item, i) =>
        i === index ? { ...item, selected: !item.selected } : item,
      );
      return { ...prev, items };
    });
  };

  const confirmReceipt = async () => {
    if (!receiptDraft?.items?.length) return;
    setLoading(true);
    setMessage("");
    try {
      const response = await confirmReceiptItems({
        items: receiptDraft.items,
        expiry_date: form.expiry_date || undefined,
      });
      setMessage(`Added ${response.data.saved_count} items from receipt to inventory`);
      setResult({
        detection_method: "receipt_ocr",
        food_data: { food_name: `${response.data.saved_count} receipt items` },
        inventory_item: response.data.inventory_items?.[0],
        inventory_items: response.data.inventory_items,
      });
      setReceiptDraft(null);
    } catch (error) {
      setMessage(error.response?.data?.error || error.message);
    } finally {
      setLoading(false);
    }
  };

  const uploadHint =
    detectionMode === "ocr"
      ? "Best for product labels. Reads text from the image."
      : detectionMode === "receipt"
        ? "Best for grocery receipts. Extracts multiple foods for inventory."
        : "Best for plain food photos. Detects the food visually with the image classifier.";

  const loadingHint =
    detectionMode === "ocr"
      ? "Running OCR, then looking up nutrition."
      : detectionMode === "receipt"
        ? "Scanning receipt with OCR and matching known foods."
        : "Running image classifier, then looking up nutrition.";

  return (
    <div className="space-y-6">
      <section className="glass p-6">
        <p className="page-header">Food Image Processing</p>
        <h1 className="mt-2 text-3xl font-bold">Process Food</h1>
        <div className="mt-4 flex flex-wrap gap-2">
          <span className={backendDown ? "status-badge-warn" : ocrReady ? "status-badge-ready" : "status-badge-warn"}>
            {backendDown ? "Backend: Offline" : `OCR: ${ocrReady ? "Ready" : "Unavailable"}`}
          </span>
          <span className={backendDown ? "status-badge-warn" : classifierReady ? "status-badge-ready" : "status-badge-warn"}>
            {backendDown ? "Classifier: Offline" : `Classifier: ${classifierReady ? "Ready" : "Unavailable"}`}
          </span>
          <span className={backendDown ? "status-badge-warn" : receiptReady ? "status-badge-ready" : "status-badge-warn"}>
            {backendDown ? "Receipt: Offline" : `Receipt scan: ${receiptReady ? "Ready" : "Unavailable"}`}
          </span>
        </div>
      </section>

      <section className="grid gap-6 xl:grid-cols-2">
        <form className="glass space-y-4 p-6" onSubmit={submitText}>
          <h2 className="text-xl font-bold">Text Input</h2>
          <p className="text-sm text-slate-400">Enter a food name manually and run the smart nutrition pipeline.</p>
          <label className="block space-y-1 text-sm">
            <span>Food name</span>
            <input className="glass-input" value={form.food_name} onChange={(e) => setForm({ ...form, food_name: e.target.value })} />
          </label>
          <label className="block space-y-1 text-sm">
            <span>{qtyLabel}</span>
            <input type="number" step="0.1" className="glass-input" value={form.quantity} onChange={(e) => setForm({ ...form, quantity: e.target.value })} />
          </label>
          {isLiquid("", form.food_name) && <p className="text-xs text-sky-300">Liquid detected — quantity will be stored in liters (L).</p>}
          <label className="block space-y-1 text-sm">
            <span>Expiry date</span>
            <input type="date" className="glass-input" value={form.expiry_date} onChange={(e) => setForm({ ...form, expiry_date: e.target.value })} />
          </label>
          <button type="submit" className="glass-button" disabled={loading}>Process Food</button>
        </form>

        <div className="glass space-y-5 p-6">
          <div>
            <h2 className="text-xl font-bold">Image input</h2>
            <p className="mt-1 text-sm text-slate-400">
              Choose OCR, receipt, or classifier — then use the camera or upload a photo.
            </p>
          </div>

          <div className="grid gap-3 sm:grid-cols-3" role="radiogroup" aria-label="Detection method">
            <button
              type="button"
              className={`pipeline-step text-left ${detectionMode === "ocr" ? "pipeline-step-active" : ""}`}
              onClick={() => setDetectionMode("ocr")}
              aria-pressed={detectionMode === "ocr"}
              disabled={loading}
            >
              <ReceiptIcon />
              <div>
                <p className="font-medium">OCR</p>
                <p className="text-xs opacity-80">Labels / single product</p>
              </div>
            </button>

            <button
              type="button"
              className={`pipeline-step text-left ${detectionMode === "receipt" ? "pipeline-step-active" : ""}`}
              onClick={() => setDetectionMode("receipt")}
              aria-pressed={detectionMode === "receipt"}
              disabled={loading}
            >
              <ScanIcon />
              <div>
                <p className="font-medium">Receipt</p>
                <p className="text-xs opacity-80">Multi-item inventory</p>
              </div>
            </button>

            <button
              type="button"
              className={`pipeline-step text-left ${detectionMode === "classifier" ? "pipeline-step-active" : ""}`}
              onClick={() => setDetectionMode("classifier")}
              aria-pressed={detectionMode === "classifier"}
              disabled={loading}
            >
              <UploadCloudIcon />
              <div>
                <p className="font-medium">Classifier</p>
                <p className="text-xs opacity-80">Food photo CNN</p>
              </div>
            </button>
          </div>

          <div className="image-source-toggle" role="radiogroup" aria-label="Image source">
            <button
              type="button"
              className={`image-source-btn ${inputSource === "camera" ? "is-active" : ""}`}
              onClick={() => setInputSource("camera")}
              aria-pressed={inputSource === "camera"}
              disabled={loading}
            >
              <CameraIcon />
              <span>Camera</span>
            </button>
            <button
              type="button"
              className={`image-source-btn ${inputSource === "upload" ? "is-active" : ""}`}
              onClick={() => setInputSource("upload")}
              aria-pressed={inputSource === "upload"}
              disabled={loading}
            >
              <UploadCloudIcon />
              <span>Upload</span>
            </button>
          </div>

          <label className="block space-y-1 text-sm">
            <span>Expiry date (optional)</span>
            <input type="date" className="glass-input" value={form.expiry_date} onChange={(e) => setForm({ ...form, expiry_date: e.target.value })} />
          </label>

          {inputSource === "camera" ? (
            <CameraCapture
              enabled={inputSource === "camera"}
              disabled={loading}
              onCapture={processImageFile}
            />
          ) : (
            <>
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                onChange={analyzeImage}
                className="hidden"
              />

              <div
                className={`upload-dropzone ${dragActive ? "upload-dropzone-active" : ""}`}
                onClick={() => fileInputRef.current?.click()}
                onDragOver={(e) => { e.preventDefault(); setDragActive(true); }}
                onDragLeave={() => setDragActive(false)}
                onDrop={onDrop}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => e.key === "Enter" && fileInputRef.current?.click()}
              >
                {previewUrl ? (
                  <div className="flex w-full flex-col items-center gap-3">
                    <img src={previewUrl} alt="Upload preview" className="max-h-40 rounded-lg border border-slate-700 object-contain" />
                    <p className="text-sm font-medium text-slate-200">{fileName}</p>
                    <p className="text-xs text-slate-500">Click or drop another image to replace</p>
                  </div>
                ) : (
                  <>
                    <UploadCloudIcon />
                    <p className="mt-3 font-medium text-slate-200">Drop image here or click to browse</p>
                    <p className="mt-3 max-w-md text-sm leading-relaxed text-slate-400">{uploadHint}</p>
                  </>
                )}
              </div>
            </>
          )}

          {loading && (
            <div className="pipeline-card space-y-2 text-center text-sm text-slate-300">
              <p className="font-medium text-slate-100">Processing image…</p>
              <p className="text-xs text-slate-400">{loadingHint}</p>
              <div className="mx-auto mt-2 h-1.5 w-40 overflow-hidden rounded-full bg-slate-800">
                <div className="h-full w-1/2 animate-pulse rounded-full bg-[var(--green-500)]" />
              </div>
            </div>
          )}

          {inputSource === "camera" && previewUrl && !loading && (
            <div className="flex items-center gap-3 rounded-lg border border-slate-700/80 bg-slate-900/40 p-3">
              <img src={previewUrl} alt="Last capture" className="h-16 w-16 rounded object-cover" />
              <div className="min-w-0">
                <p className="text-sm font-medium text-slate-200">Last capture</p>
                <p className="truncate text-xs text-slate-500">{fileName}</p>
              </div>
            </div>
          )}
        </div>
      </section>

      {message && (
        <p className={`text-sm ${message.toLowerCase().includes("error") || message.toLowerCase().includes("network") || message.toLowerCase().includes("backend") || message.toLowerCase().includes("no known") || message.toLowerCase().includes("failed") ? "text-amber-300" : "text-green-300"}`}>
          {message}
        </p>
      )}

      {receiptDraft && (
        <section className="glass space-y-4 p-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-xl font-bold">Confirm receipt items</h2>
              <p className="mt-1 text-sm text-slate-400">
                Check foods to add to inventory. Uncheck anything that was misread.
              </p>
            </div>
            <button
              type="button"
              className="glass-button"
              disabled={loading || !receiptDraft.items?.some((item) => item.selected)}
              onClick={confirmReceipt}
            >
              Add selected to inventory
            </button>
          </div>

          {receiptDraft.items?.length ? (
            <ul className="space-y-2">
              {receiptDraft.items.map((item, index) => (
                <li key={`${item.food_name}-${index}`} className="glass-card-inner flex items-start gap-3">
                  <input
                    type="checkbox"
                    className="mt-1"
                    checked={!!item.selected}
                    onChange={() => toggleReceiptItem(index)}
                  />
                  <div className="min-w-0 flex-1">
                    <p className="font-medium text-slate-100">{item.food_name}</p>
                    <p className="text-xs text-slate-400">
                      {item.quantity} {item.unit}
                      {item.calories_total != null ? ` · ${item.calories_total} kcal` : ""}
                      {item.carbon_total != null || item.carbon_kg != null
                        ? ` · ${item.carbon_total ?? item.carbon_kg} kg CO₂e`
                        : ""}
                    </p>
                    {item.matched_from && (
                      <p className="text-xs text-slate-500">Matched from: {item.matched_from}</p>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-slate-400">No catalog foods matched. Try a clearer receipt photo.</p>
          )}

          {receiptDraft.extracted_text && (
            <details className="text-sm text-slate-400">
              <summary className="cursor-pointer text-slate-300">OCR text</summary>
              <pre className="mt-2 max-h-40 overflow-auto whitespace-pre-wrap rounded-lg bg-slate-900/60 p-3 text-xs">
                {receiptDraft.extracted_text}
              </pre>
            </details>
          )}
        </section>
      )}

      {result && (
        <section className="glass p-6">
          <h2 className="text-xl font-bold">Result</h2>
          <div className="mt-4 grid gap-3 md:grid-cols-2">
            <div className="result-tile">
              <p className="text-sm text-slate-400">Detection method</p>
              <strong className="text-slate-100">{detectionLabels[result.detection_method] || result.detection_method || "Text"}</strong>
            </div>
            <div className="result-tile">
              <p className="text-sm text-slate-400">Food name</p>
              <strong className="text-slate-100">{result.food_data?.food_name}</strong>
            </div>
            {result.image_analysis?.vision?.confidence != null && (
              <div className="result-tile">
                <p className="text-sm text-slate-400">Vision confidence</p>
                <strong className="text-slate-100">{Math.round(result.image_analysis.vision.confidence * 100)}%</strong>
              </div>
            )}
            {result.inventory_item && (
              <>
                <div className="result-tile">
                  <p className="text-sm text-slate-400">Calories total</p>
                  <strong className="text-slate-100">{result.inventory_item.calories_total} kcal</strong>
                </div>
                <div className="result-tile">
                  <p className="text-sm text-slate-400">Carbon total</p>
                  <strong className="text-slate-100">{result.inventory_item.carbon_total} kg CO₂e</strong>
                </div>
                <div className="result-tile">
                  <p className="text-sm text-slate-400">Quantity</p>
                  <strong className="text-slate-100">{result.inventory_item.quantity} {result.inventory_item.unit}</strong>
                </div>
                <div className="result-tile">
                  <p className="text-sm text-slate-400">Category</p>
                  <strong className="text-slate-100">{result.inventory_item.category}</strong>
                </div>
              </>
            )}
          </div>
          {result.inventory_items?.length > 1 && (
            <div className="result-tile mt-4">
              <p className="text-sm text-slate-400">Items added</p>
              <div className="mt-2 space-y-1 text-sm text-slate-300">
                {result.inventory_items.map((row) => (
                  <div key={row.id} className="flex justify-between gap-4 border-b border-slate-800 py-1">
                    <span>{row.food_name}</span>
                    <span>{row.calories_total} kcal · {row.carbon_total} kg CO₂e</span>
                  </div>
                ))}
              </div>
            </div>
          )}
          {result.food_data?.ingredients_breakdown?.length > 0 && (
            <div className="result-tile mt-4">
              <p className="text-sm text-slate-400">Ingredients combined (totals)</p>
              <div className="mt-2 space-y-1 text-sm text-slate-300">
                {result.food_data.ingredients_breakdown.map((row) => (
                  <div key={row.name} className="flex justify-between gap-4 border-b border-slate-800 py-1">
                    <span>{row.name} ({row.grams}g)</span>
                    <span>{row.calories} kcal · {row.carbon} kg CO₂e</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
