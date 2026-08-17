export default function UploadView({ loading, uploadItems, extractedText, onAnalyze, onConfirm }) {
  return (
    <section className="wide-panel">
      <div className="panel-title">
        <h1>Image upload OCR</h1>
        <span>No camera input</span>
      </div>
      <div className="upload-box">
        <input type="file" accept="image/*" onChange={onAnalyze} />
        <p>Upload an existing receipt or food image. The Python backend uses OCR and local item matching.</p>
      </div>
      {extractedText && <pre className="ocr-text">{extractedText}</pre>}
      {uploadItems.length > 0 && (
        <div className="detected-list">
          {uploadItems.map((item, index) => (
            <div className="detected-item" key={`${item.food_name}-${index}`}>
              <strong>{item.food_name}</strong>
              <span>{item.category}</span>
              <span>{item.carbon_kg} kg CO2e</span>
            </div>
          ))}
          <button className="green-button" onClick={onConfirm} disabled={loading}>Add detected items</button>
        </div>
      )}
    </section>
  );
}
