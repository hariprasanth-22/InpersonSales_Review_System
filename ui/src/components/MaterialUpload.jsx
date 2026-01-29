import React, { useState } from 'react';
import { Check, Upload, FileText, AlertCircle } from 'lucide-react';

const MaterialUpload = ({ onComplete }) => {
  const [uploaded, setUploaded] = useState({
    call_script: false,
    reckoner: false,
    rubric: false,
  });

  const [uploading, setUploading] = useState({
    call_script: false,
    reckoner: false,
    rubric: false,
  });

  const [errors, setErrors] = useState({
    call_script: null,
    reckoner: null,
    rubric: null,
  });

  const materials = [
    { key: 'call_script', label: 'Call Script', type: 'call_script' },
    { key: 'reckoner', label: 'Ready Reckoner', type: 'reckoner' },
    { key: 'rubric', label: 'Scoring Rubric', type: 'rubric' },
  ];

  const handleUpload = async (key, file) => {
    setUploading(prev => ({ ...prev, [key]: true }));
    setErrors(prev => ({ ...prev, [key]: null }));

    const formData = new FormData();
    formData.append('project', 'Empire');
    formData.append('material_type', materials.find(m => m.key === key).type);
    formData.append('file', file);

    try {
      const response = await fetch('http://localhost:8000/upload-materials', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({ detail: response.statusText }));
        throw new Error(errorData.detail || `Upload failed: ${response.statusText}`);
      }

      setUploaded(prev => ({ ...prev, [key]: true }));
    } catch (error) {
      setErrors(prev => ({ ...prev, [key]: error.message }));
      console.error('Upload error:', error);
    } finally {
      setUploading(prev => ({ ...prev, [key]: false }));
    }
  };

  const allUploaded = Object.values(uploaded).every(Boolean);

  const handleConfirm = () => {
    if (allUploaded) {
      onComplete();
    }
  };

  return (
    <div className="mb-8 p-6 bg-white dark:bg-black border-2 border-black dark:border-white transition-colors duration-500">
      <div className="text-center mb-8">
        <h2 className="text-2xl md:text-3xl font-black mb-4 tracking-tighter uppercase text-black dark:text-white transition-colors">
          Upload Audit Materials
        </h2>
        <p className="text-black/60 dark:text-white/60 text-xs font-bold leading-relaxed uppercase tracking-wide max-w-2xl mx-auto transition-colors">
          Upload the required audit materials to proceed with the analysis pipeline.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        {materials.map(material => (
          <div key={material.key} className="bg-black/5 dark:bg-white/5 border border-black/10 dark:border-white/10 rounded-lg p-6 transition-colors">
            <div className="text-center mb-4">
              <FileText size={48} className="mx-auto mb-2 text-black/60 dark:text-white/60 transition-colors" />
              <h3 className="text-lg font-bold text-black dark:text-white uppercase tracking-wide transition-colors">
                {material.label}
              </h3>
            </div>

            <label className="block">
              <input
                type="file"
                className="hidden"
                accept=".pdf,.docx,.doc,.xlsx,.xls,.txt,.yaml,.yml"
                onChange={(e) => {
                  const file = e.target.files[0];
                  if (file) {
                    handleUpload(material.key, file);
                  }
                }}
                disabled={uploading[material.key] || uploaded[material.key]}
              />
              <div className={`px-6 py-4 font-black text-xs tracking-[0.2em] uppercase border-2 transition-all cursor-pointer flex items-center justify-center gap-3 ${uploaded[material.key]
                  ? 'bg-green-600 text-white border-green-600'
                  : uploading[material.key]
                    ? 'bg-black/10 text-black/60 border-black/20 dark:bg-white/10 dark:text-white/60 dark:border-white/20 cursor-not-allowed'
                    : 'bg-black text-white border-black hover:bg-white hover:text-black dark:bg-white dark:text-black dark:border-white dark:hover:bg-black dark:hover:text-white'
                }`}>
                {uploaded[material.key] ? (
                  <>
                    <Check size={18} strokeWidth={3} />
                    Uploaded
                  </>
                ) : uploading[material.key] ? (
                  <>
                    <div className="w-4 h-4 border-2 border-black/60 dark:border-white/60 border-t-black dark:border-t-white animate-spin" />
                    Uploading...
                  </>
                ) : (
                  <>
                    <Upload size={18} strokeWidth={3} />
                    Choose File
                  </>
                )}
              </div>
            </label>

            {errors[material.key] && (
              <div className="mt-3 flex items-center gap-2 text-red-500 text-xs font-bold uppercase tracking-wide">
                <AlertCircle size={14} strokeWidth={3} />
                {errors[material.key]}
              </div>
            )}
          </div>
        ))}
      </div>

      <div className="text-center">
        <button
          onClick={handleConfirm}
          disabled={!allUploaded}
          className={`px-16 py-6 font-black text-xs tracking-[0.2em] uppercase border-4 transition-all flex items-center justify-center gap-4 mx-auto ${allUploaded
              ? 'bg-black text-white border-black hover:bg-white hover:text-black dark:bg-white dark:text-black dark:border-white dark:hover:bg-black dark:hover:text-white cursor-pointer'
              : 'bg-transparent text-black/40 border-black/20 dark:text-white/40 dark:border-white/20 cursor-not-allowed'
            }`}
        >
          <Check size={20} strokeWidth={3} />
          Confirm & Continue
        </button>
        {!allUploaded && (
          <p className="mt-4 text-black/60 dark:text-white/60 text-xs font-bold uppercase tracking-wide transition-colors">
            Upload all materials to enable confirmation
          </p>
        )}
      </div>
    </div>
  );
};

export default MaterialUpload;
