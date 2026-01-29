import React, { useState, useEffect } from 'react';
import {
  Check,
  X,
  FileAudio,
  BarChart3,
  ArrowRight,
  ShieldCheck,
  Activity,
  User,
  Clock,
  HardDrive,
  Waves,
  AlertCircle,
  FileText,
  Download,
  Sun,
  Moon
} from 'lucide-react';
import MaterialUpload from './components/MaterialUpload';

// --- STYLING TOKENS (aXtrLabs Creative Bible V1 - Brutalist Minimal) ---
const COLORS = {
  bgBlack: '#000000',
  bgDark: '#0F0F0F',
  cardWhite: '#FFFFFF',
  cardLight: '#F8F8F8',
  textWhite: '#FFFFFF',
  textBlack: '#000000',
  textMuted: '#4D4D4D',
  textLight: '#B3B3B3',
  accentDark: '#151515',
  border: '#E0E0E0',
};

// --- API CONFIGURATION ---
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

// --- API FUNCTIONS ---
const transcribeAudio = async (file) => {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch(`${API_BASE_URL}/transcribe-audio`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    throw new Error(`Transcription failed: ${response.statusText}`);
  }

  return await response.json();
};

const scoreTranscript = async (transcriptData) => {
  const response = await fetch(`${API_BASE_URL}/score-transcript`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      ...transcriptData,
      version: 'v2',
    }),
  });

  if (!response.ok) {
    throw new Error(`Scoring failed: ${response.statusText}`);
  }

  return await response.json();
};

const generateReport = async (transcriptData, scoreData) => {
  const response = await fetch(`${API_BASE_URL}/generate-report`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      transcript_data: transcriptData,
      score_data: scoreData,
    }),
  });

  if (!response.ok) {
    throw new Error(`Report generation failed: ${response.statusText}`);
  }

  return await response.json();
};

// --- SUB-COMPONENTS ---

const StepButton = ({ step, active, completed, onClick, disabled }) => (
  <button
    onClick={onClick}
    disabled={disabled}
    className={`group relative flex items-center gap-3 px-5 py-3 transition-all duration-300 border-2
      ${disabled ? 'opacity-20 cursor-not-allowed' : 'cursor-pointer'}
      ${active
        ? 'bg-black text-white border-black dark:bg-white dark:text-black dark:border-white'
        : 'bg-transparent text-black border-black/20 hover:border-black/40 dark:text-white dark:border-white/20 dark:hover:border-white/40'}
    `}
  >
    <div className={`w-6 h-6 flex items-center justify-center text-[10px] font-black border
      ${active
        ? 'bg-white text-black border-white dark:bg-black dark:text-white dark:border-black'
        : completed
          ? 'bg-black text-white border-black dark:bg-white dark:text-black dark:border-white'
          : 'bg-transparent border-black/20 text-black/40 dark:border-white/20 dark:text-white/40'}
    `}>
      {completed ? <Check size={12} strokeWidth={3} /> : step.id}
    </div>
    <div className="text-left">
      <span className={`block text-[10px] font-black leading-none uppercase tracking-[0.15em] ${active ? 'text-white dark:text-black' : 'text-black/60 dark:text-white/60'}`}>
        {step.label}
      </span>
    </div>
  </button>
);

const Card = ({ children, title, className = '', delay = 0, badge, icon: Icon }) => {
  const [isVisible, setIsVisible] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setIsVisible(true), delay);
    return () => clearTimeout(timer);
  }, [delay]);

  return (
    <div
      className={`bg-white dark:bg-black p-8 border-2 border-black dark:border-white transition-all duration-700 transform 
      ${isVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'} ${className}`}
    >
      {(title || badge) && (
        <div className="flex justify-between items-start mb-6 pb-4 border-b-2 border-black dark:border-white transition-colors">
          <div>
            {title && <h3 className="text-black dark:text-white text-sm font-black uppercase tracking-[0.15em] flex items-center gap-2 transition-colors">
              {Icon && <Icon size={18} className="text-black dark:text-white transition-colors" strokeWidth={2.5} />} {title}
            </h3>}
          </div>
          {badge && <span className="bg-black text-white dark:bg-white dark:text-black px-3 py-1.5 text-[8px] font-black uppercase tracking-[0.2em] transition-colors">{badge}</span>}
        </div>
      )}
      {children}
    </div>
  );
};

const Modal = ({ isOpen, onClose, children }) => {
  if (!isOpen) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-6 animate-fadeIn">
      <div className="absolute inset-0 bg-white/90 dark:bg-black/98" onClick={onClose} />
      <div className="relative bg-white dark:bg-black w-full max-w-6xl h-[90vh] overflow-hidden border-4 border-black dark:border-white flex flex-col animate-scaleIn transition-colors">
        <div className="flex justify-between items-center p-8 border-b-4 border-black dark:border-white bg-white dark:bg-black transition-colors">
          <div>
            <h2 className="text-2xl font-black text-black dark:text-white uppercase tracking-[0.1em] transition-colors">Technical Analysis</h2>
            <p className="text-[#4D4D4D] dark:text-[#888] text-xs font-bold uppercase tracking-wider mt-1 transition-colors">Deep-dive into AI compliance parameters</p>
          </div>
          <button onClick={onClose} className="w-12 h-12 flex items-center justify-center hover:bg-black hover:text-white dark:hover:bg-white dark:hover:text-black transition-all text-black dark:text-white border-2 border-black dark:border-white">
            <X size={20} strokeWidth={3} />
          </button>
        </div>
        <div className="overflow-y-auto flex-1 p-8 bg-white dark:bg-black transition-colors">
          {children}
        </div>
      </div>
    </div>
  );
};

export default function App() {
  const [activeStep, setActiveStep] = useState(1); // Default to Material Upload
  const [completedSteps, setCompletedSteps] = useState([]);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [modalTab, setModalTab] = useState('scores');
  const [isProcessing, setIsProcessing] = useState(false);
  const [darkMode, setDarkMode] = useState(true);

  // Apply dark mode class
  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [darkMode]);

  // Data state
  const [audioFile, setAudioFile] = useState(null);
  const [transcriptData, setTranscriptData] = useState(null);
  const [scoringData, setScoringData] = useState(null);
  const [engagementCurve, setEngagementCurve] = useState(null);
  const [reportData, setReportData] = useState(null);
  const [error, setError] = useState(null);
  const [materialsUploaded, setMaterialsUploaded] = useState(false);

  const steps = [
    { id: 1, label: 'Upload Materials' },
    { id: 2, label: 'Choose Audio' },
    { id: 3, label: 'Transcription' },
    { id: 4, label: 'AI Scoring' },
    { id: 5, label: 'Report' },
  ];

  const handleStepClick = (id) => {
    if (id <= Math.max(...completedSteps, 0) + 1) {
      if (id > activeStep) setCompletedSteps(prev => [...new Set([...prev, activeStep])]);
      setActiveStep(id);
    }
  };

  const handleFileUpload = async (file) => {
    if (!file) return;

    setAudioFile(file);
    setIsProcessing(true);
    setError(null);

    try {
      // Step 1: Transcribe
      const transcriptionResult = await transcribeAudio(file);
      setTranscriptData(transcriptionResult);
      setCompletedSteps([1, 2]);
      setActiveStep(3);
    } catch (err) {
      setError(err.message || 'Failed to transcribe audio');
      console.error('Transcription error:', err);
    } finally {
      setIsProcessing(false);
    }
  };

  const handleRunScoring = async () => {
    if (!transcriptData) return;

    setIsProcessing(true);
    setError(null);

    try {
      // Step 2: Score transcript
      const scoreResult = await scoreTranscript({
        transcription: transcriptData.transcription || '',
        speaker_segments: transcriptData.speaker_segments || [],
      });

      setScoringData(scoreResult);

      // Extract engagement curve if available
      if (scoreResult.engagement_curve) {
        setEngagementCurve(scoreResult.engagement_curve);
      }

      // Generate report
      try {
        const reportResult = await generateReport(
          {
            transcription: transcriptData.transcription || '',
            speaker_segments: transcriptData.speaker_segments || [],
          },
          scoreResult
        );
        console.log('Report generation successful:', reportResult);
        setReportData(reportResult);
      } catch (reportErr) {
        console.warn('Report generation failed:', reportErr);
        // Continue even if report generation fails
      }

      setCompletedSteps([1, 2, 3]);
      setActiveStep(4);
    } catch (err) {
      setError(err.message || 'Failed to score transcript');
      console.error('Scoring error:', err);
      // Still move to scoring page to show error
      setCompletedSteps([1, 2, 3]);
      setActiveStep(4);
    } finally {
      setIsProcessing(false);
    }
  };

  const nextStep = () => {
    if (activeStep === 2 && audioFile) {
      // Already have file, move to transcription
      setActiveStep(3);
    } else if (activeStep === 3 && transcriptData) {
      // Already have transcript, move to scoring
      setActiveStep(4);
    } else if (activeStep === 4 && scoringData) {
      // Already have scoring, move to report
      setActiveStep(5);
    } else {
      // Default behavior
      setIsProcessing(true);
      setTimeout(() => {
        setIsProcessing(false);
        setCompletedSteps(prev => [...new Set([...prev, activeStep])]);
        setActiveStep(prev => Math.min(prev + 1, 5));
      }, 1200);
    }
  };

  return (
    <div className="min-h-screen bg-[#F0F0F0] dark:bg-black text-black dark:text-white font-sans selection:bg-black/20 dark:selection:bg-white/20 overflow-x-hidden transition-colors duration-500">
      {/* HEADER & PIPELINE TRACKER */}
      <header className="sticky top-0 z-40 bg-white dark:bg-black border-b-4 border-black dark:border-white py-6 px-8 transition-colors duration-500">
        <div className="max-w-[1600px] mx-auto flex items-center justify-between">
          <div className="flex flex-col items-start">
            <div className="flex items-center gap-3 mb-2">
              <img
                src="/logo192.png"
                alt="aXtrLabs Logo"
                className="h-12 w-auto object-contain dark:brightness-0 dark:invert transition-all"
              />

            </div>
            <div className="pl-1">
              <span className="block text-[10px] font-black text-black dark:text-white tracking-[0.25em] uppercase opacity-90 transition-colors">
                APEX AUDIT SYSTEM
              </span>
            </div>
          </div>

          <nav className="flex items-center gap-3 bg-white dark:bg-black p-2 border-2 border-black/10 dark:border-white/20 transition-colors">
            {steps.map((step) => (
              <StepButton
                key={step.id}
                step={step}
                active={activeStep === step.id}
                completed={completedSteps.includes(step.id)}
                disabled={step.id > Math.max(...completedSteps, 0) + 1}
                onClick={() => handleStepClick(step.id)}
              />
            ))}
          </nav>

          <div className="flex items-center gap-6">
            <div className="text-right hidden 2xl:block">
              <p className="text-[8px] font-black text-black/40 dark:text-white/40 uppercase tracking-[0.2em] mb-2 transition-colors">Session Time</p>
              <div className="flex items-center gap-1">
                <Clock size={14} className="text-black dark:text-white transition-colors" />
                <span className="text-black dark:text-white font-black text-sm transition-colors">3:00</span>
              </div>
            </div>
            <div className="h-12 w-[2px] bg-black/10 dark:bg-white/20 hidden 2xl:block transition-colors" />

            <button
              onClick={() => setDarkMode(!darkMode)}
              className="w-12 h-12 bg-transparent border-2 border-black/20 dark:border-white/20 flex items-center justify-center hover:bg-black hover:text-white dark:hover:bg-white dark:hover:text-black transition-all"
            >
              {darkMode ? <Sun size={20} strokeWidth={2.5} /> : <Moon size={20} strokeWidth={2.5} />}
            </button>

            <div className="flex items-center gap-3">
              <div className="w-12 h-12 bg-black/5 dark:bg-white/10 border-2 border-black/20 dark:border-white/20 flex items-center justify-center transition-colors">
                <User size={20} className="text-black dark:text-white transition-colors" strokeWidth={2.5} />
              </div>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-[1600px] mx-auto p-8 relative">

        {/* PROCESSING OVERLAY */}
        {isProcessing && (
          <div className="absolute inset-0 z-30 bg-white/90 dark:bg-black/90 flex items-center justify-center animate-fadeIn">
            <div className="flex flex-col items-center border-4 border-black dark:border-white p-12 bg-white dark:bg-black">
              <div className="w-16 h-16 border-4 border-black/20 dark:border-white/20 border-t-black dark:border-t-white animate-spin mb-6" />
              <p className="text-xs font-black uppercase tracking-[0.3em] text-black dark:text-white">ANALYZING ENGINE DATA</p>
              <div className="w-32 h-1 bg-black/20 dark:bg-white/20 mt-4">
                <div className="h-full bg-black dark:bg-white animate-pulse" style={{ width: '60%' }} />
              </div>
            </div>
          </div>
        )}

        {/* SECTION 1: TRANSCRIPTION */}
        {activeStep === 3 && (
          <div className="grid grid-cols-12 gap-8">
            <div className="col-span-4 space-y-6">
              <Card title="Source Assets" badge="LIVE" icon={HardDrive}>
                <div className="space-y-6">
                  <div className="group p-6 bg-[#F8F8F8] dark:bg-[#111] border-2 border-black dark:border-white transition-all hover:bg-white dark:hover:bg-black">
                    <div className="flex items-center gap-4 mb-5 pb-5 border-b-2 border-black/10 dark:border-white/10">
                      <div className="w-12 h-12 bg-black dark:bg-white text-white dark:text-black flex items-center justify-center transition-colors">
                        <FileAudio size={24} strokeWidth={2.5} />
                      </div>
                      <div className="overflow-hidden flex-1">
                        <p className="text-black dark:text-white font-black text-sm truncate transition-colors">call_log_X992.wav</p>
                        <p className="text-[#4D4D4D] dark:text-[#888] text-[8px] font-black uppercase tracking-[0.2em] transition-colors">Master Archive</p>
                      </div>
                    </div>
                    {audioFile && (
                      <div className="grid grid-cols-2 gap-3">
                        <div className="p-3 bg-white dark:bg-black border border-black/20 dark:border-white/20 transition-colors">
                          <p className="text-[#4D4D4D] dark:text-[#888] text-[8px] font-black uppercase mb-1 tracking-wider transition-colors">File Size</p>
                          <p className="text-black dark:text-white font-black text-sm transition-colors">
                            {audioFile.size ? `${(audioFile.size / 1024 / 1024).toFixed(2)} MB` : 'N/A'}
                          </p>
                        </div>
                        <div className="p-3 bg-white dark:bg-black border border-black/20 dark:border-white/20 transition-colors">
                          <p className="text-[#4D4D4D] dark:text-[#888] text-[8px] font-black uppercase mb-1 tracking-wider transition-colors">Format</p>
                          <p className="text-black dark:text-white font-black text-sm transition-colors">{audioFile.type || audioFile.name?.split('.').pop()?.toUpperCase() || 'N/A'}</p>
                        </div>
                      </div>
                    )}
                  </div>

                  {transcriptData && (
                    <div className="space-y-2">
                      <h4 className="text-black dark:text-white text-[10px] font-black uppercase tracking-[0.15em] flex items-center gap-2 mb-3 pb-2 border-b-2 border-black dark:border-white transition-colors">
                        <Activity size={14} className="text-black dark:text-white" strokeWidth={3} /> Pipeline Status
                      </h4>
                      <div className="flex items-center gap-3 text-black dark:text-white text-[10px] font-bold p-3 bg-[#F8F8F8] dark:bg-[#111] border border-black/20 dark:border-white/20 transition-colors">
                        <Check size={14} className="text-black dark:text-white" strokeWidth={3} /> Transcription Complete
                      </div>
                      {transcriptData.speaker_segments && transcriptData.speaker_segments.length > 0 && (
                        <div className="flex items-center gap-3 text-black dark:text-white text-[10px] font-bold p-3 bg-[#F8F8F8] dark:bg-[#111] border border-black/20 dark:border-white/20 transition-colors">
                          <Check size={14} className="text-black dark:text-white" strokeWidth={3} /> Speaker Diarization ({transcriptData.speaker_segments.length} segments)
                        </div>
                      )}
                      {transcriptData.language_code && (
                        <div className="flex items-center gap-3 text-black dark:text-white text-[10px] font-bold p-3 bg-[#F8F8F8] dark:bg-[#111] border border-black/20 dark:border-white/20 transition-colors">
                          <Check size={14} className="text-black dark:text-white" strokeWidth={3} /> Language: {transcriptData.language_code.toUpperCase()}
                        </div>
                      )}
                    </div>
                  )}

                  <button
                    onClick={handleRunScoring}
                    disabled={!transcriptData || isProcessing}
                    className="w-full bg-black dark:bg-white text-white dark:text-black py-5 font-black text-xs tracking-[0.2em] uppercase hover:bg-white hover:text-black dark:hover:bg-black dark:hover:text-white border-2 border-black dark:border-white transition-all flex items-center justify-center gap-3 disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    Run AI Scoring <ArrowRight size={18} strokeWidth={3} />
                  </button>
                </div>
              </Card>
            </div>
            <div className="col-span-8">
              <Card title="Interactive Transcript" badge="SYNCED" icon={Waves}>
                <div className="h-[600px] overflow-y-auto pr-4 custom-scrollbar">
                  {transcriptData && transcriptData.speaker_segments && transcriptData.speaker_segments.length > 0 ? (
                    transcriptData.speaker_segments.map((segment, i) => {
                      const timeStr = segment.start_time
                        ? `${Math.floor(segment.start_time / 60)}:${String(Math.floor(segment.start_time % 60)).padStart(2, '0')}`
                        : '00:00';
                      const speaker = segment.speaker || 'Unknown';

                      return (
                        <div key={i} className="mb-8 last:mb-0 group animate-slideUp" style={{ animationDelay: `${i * 80}ms` }}>
                          <div className="flex items-center justify-between mb-3">
                            <div className="flex items-center gap-3">
                              <div className={`w-8 h-8 flex items-center justify-center font-black text-xs border-2 ${speaker.toLowerCase().includes('agent')
                                ? 'bg-black text-white border-black dark:bg-white dark:text-black dark:border-white'
                                : 'bg-white text-black border-black dark:bg-black dark:text-white dark:border-white'
                                }`}>
                                {speaker[0]?.toUpperCase() || 'U'}
                              </div>
                              <div>
                                <span className={`block text-[9px] font-black uppercase tracking-[0.15em] ${speaker.toLowerCase().includes('agent')
                                  ? 'text-black dark:text-white'
                                  : 'text-[#4D4D4D] dark:text-[#888]'
                                  }`}>
                                  {speaker}
                                </span>
                                <span className="text-[#B3B3B3] text-[8px] font-bold uppercase tracking-wider">ID: {segment.speaker_id || 'N/A'}</span>
                              </div>
                            </div>
                            <span className="text-[#4D4D4D] dark:text-[#888] text-[9px] font-mono bg-[#F8F8F8] dark:bg-[#111] border border-black/10 dark:border-white/10 px-2 py-1">[{timeStr}]</span>
                          </div>
                          <p className="text-black dark:text-white text-sm leading-[1.7] font-medium pl-11 border-l-2 border-black/10">
                            {segment.text || segment.transcript || ''}
                          </p>
                        </div>
                      );
                    })
                  ) : transcriptData && transcriptData.transcription ? (
                    <div className="p-6">
                      <p className="text-black dark:text-white text-sm leading-[1.7] font-medium whitespace-pre-wrap">
                        {transcriptData.transcription}
                      </p>
                    </div>
                  ) : (
                    <div className="flex flex-col items-center justify-center h-full text-[#4D4D4D] dark:text-[#888]">
                      <p className="text-sm uppercase tracking-wide">No transcript available</p>
                      <p className="text-xs mt-2">Upload an audio file to begin transcription</p>
                    </div>
                  )}
                </div>
              </Card>
            </div>
          </div>
        )}

        {/* SECTION 2: SCORING */}
        {activeStep === 4 && (
          <div className="grid grid-cols-12 gap-8">
            <div className="col-span-7">
              <Card title="Compliance Index" badge="v4.2" icon={ShieldCheck}>
                <div className="flex flex-col items-center justify-center py-12">
                  <div className="relative flex items-center justify-center mb-10 border-8 border-black dark:border-white p-16 bg-white dark:bg-black transition-colors">
                    <div className="flex flex-col items-center justify-center">
                      <span className="text-[140px] font-black text-black dark:text-white tracking-tighter leading-none transition-colors">
                        {scoringData ? Math.round(scoringData.percentage || 0) : 76}
                      </span>
                      <div className="flex items-center gap-2 bg-black dark:bg-white px-4 py-2 mt-4 transition-colors">
                        <Activity size={12} className="text-white dark:text-black" strokeWidth={3} />
                        <span className="text-white dark:text-black font-black text-[8px] uppercase tracking-[0.2em] transition-colors">
                          Score: {scoringData ? `${scoringData.total_score || 0}/${scoringData.total_points || 100}` : 'N/A'}
                        </span>
                      </div>
                    </div>
                  </div>
                  <div className="w-full bg-black dark:bg-white text-white dark:text-black px-8 py-5 flex items-center gap-4 border-4 border-black dark:border-white transition-colors">
                    <div className="w-8 h-8 bg-white dark:bg-black flex items-center justify-center text-black dark:text-white">
                      <Check size={18} strokeWidth={4} />
                    </div>
                    <div>
                      <p className="font-black text-xs uppercase leading-none mb-1">AUDIT PROTOCOL MET</p>
                      <p className="text-[9px] font-bold opacity-70 uppercase tracking-wider">
                        {scoringData?.rubric_title || 'High-grade resolution accuracy'}
                      </p>
                    </div>
                  </div>
                </div>
              </Card>
            </div>
            <div className="col-span-5">
              <Card title="Metric Distribution" icon={Activity} className="h-full">
                <div className="flex flex-col justify-between h-[450px]">
                  <div className="space-y-6">
                    <p className="text-[#4D4D4D] dark:text-[#888] text-xs leading-[1.8] font-medium bg-[#F8F8F8] dark:bg-[#111] p-5 border-l-4 border-black dark:border-white transition-colors">
                      "Neural analysis indicates a consistent tone-modulation profile with minor lapses in proactive upselling opportunities."
                    </p>
                    <div className="space-y-4">
                      <div className="group cursor-default">
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-[9px] font-black uppercase text-black dark:text-white tracking-[0.15em] transition-colors">POLICY SYNC</span>
                          <span className="text-xs font-black text-black dark:text-white transition-colors">100%</span>
                        </div>
                        <div className="w-full h-2 bg-[#E0E0E0] dark:bg-[#333] overflow-hidden">
                          <div className="h-full bg-black dark:bg-white transition-all duration-1000" style={{ width: '100%' }} />
                        </div>
                      </div>
                      <div className="group cursor-default">
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-[9px] font-black uppercase text-black dark:text-white tracking-[0.15em] transition-colors">EMOTION CONTROL</span>
                          <span className="text-xs font-black text-black dark:text-white transition-colors">88%</span>
                        </div>
                        <div className="w-full h-2 bg-[#E0E0E0] dark:bg-[#333] overflow-hidden">
                          <div className="h-full bg-black dark:bg-white transition-all duration-1000" style={{ width: '88%' }} />
                        </div>
                      </div>
                      <div className="group cursor-default">
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-[9px] font-black uppercase text-black dark:text-white tracking-[0.15em] transition-colors">QUERY RESOLUTION</span>
                          <span className="text-xs font-black text-black dark:text-white transition-colors">72%</span>
                        </div>
                        <div className="w-full h-2 bg-[#E0E0E0] dark:bg-[#333] overflow-hidden">
                          <div className="h-full bg-black dark:bg-white transition-all duration-1000" style={{ width: '72%' }} />
                        </div>
                      </div>
                    </div>
                  </div>

                  <div className="space-y-3">
                    <button
                      onClick={() => setIsModalOpen(true)}
                      className="w-full border-2 border-black dark:border-white text-black dark:text-white py-4 font-black text-[10px] uppercase tracking-[0.2em] hover:bg-black hover:text-white dark:hover:bg-white dark:hover:text-black transition-all flex items-center justify-center gap-3"
                    >
                      <BarChart3 size={18} strokeWidth={2.5} /> INSPECT METRICS
                    </button>
                    <button onClick={nextStep} className="w-full bg-black dark:bg-white text-white dark:text-black py-5 font-black text-[10px] tracking-[0.2em] uppercase hover:bg-white hover:text-black dark:hover:bg-black dark:hover:text-white border-2 border-black dark:border-white transition-all flex items-center justify-center gap-3">
                      FINALIZE REPORT <FileText size={18} strokeWidth={2.5} />
                    </button>
                  </div>
                </div>
              </Card>
            </div>
          </div>
        )}

        {/* SECTION 3: REPORT */}
        {activeStep === 5 && (
          <div className="grid grid-cols-3 gap-6">
            <Card title="Engagement Curve" delay={100} badge="AI-GENERATED" icon={Activity}>
              <div className="space-y-6">
                <p className="text-black dark:text-white font-medium leading-[1.7] text-sm transition-colors">
                  {reportData?.engagement_curve?.summary || "Upload audio and materials to generate engagement analysis. The AI will analyze conversation flow, sentiment patterns, and interaction quality."}
                </p>
                <div className="p-6 bg-black dark:bg-white border-2 border-black dark:border-white transition-colors">
                  <div className="flex items-center justify-between mb-5">
                    <span className="text-white/60 dark:text-black/60 text-[8px] font-black uppercase tracking-[0.2em] transition-colors">Sentiment Trace</span>
                    <div className="flex gap-1">
                      <span className="w-2 h-2 bg-white dark:bg-black animate-pulse" />
                      <span className="w-2 h-2 bg-white/30 dark:bg-black/30" />
                    </div>
                  </div>
                  <div className="flex items-end gap-1 h-16">
                    {(reportData?.engagement_curve?.graph || [30, 45, 60, 50, 85, 95, 80, 70, 90, 100]).map((h, i) => (
                      <div key={i} className="flex-1 bg-white dark:bg-black transition-all hover:opacity-100 opacity-80" style={{ height: `${h}%` }} />
                    ))}
                  </div>
                  <div className="flex justify-between mt-4 text-[7px] font-black text-white/40 dark:text-black/40 uppercase tracking-[0.2em] transition-colors">
                    {['Start', 'Mid', 'Close'].map((label, i) => (
                      <span key={i}>{label}</span>
                    ))}
                  </div>
                </div>
                <div className="flex items-center justify-between pt-4 border-t-2 border-black/10 dark:border-white/10">
                  <span className="text-[#4D4D4D] dark:text-[#888] text-[8px] font-black uppercase tracking-[0.15em] transition-colors">Core Sentiment</span>
                  <span className="bg-black dark:bg-white text-white dark:text-black px-4 py-1.5 text-[8px] font-black border border-black dark:border-white uppercase tracking-wider transition-colors">
                    {reportData?.engagement_curve?.sentiment || 'AWAITING DATA'}
                  </span>
                </div>
              </div>
            </Card>

            <Card title="Agent Scorecard" delay={200} badge="AUDIT" icon={User}>
              <div className="space-y-8">
                <div>
                  <h4 className="text-black dark:text-white text-[9px] font-black uppercase tracking-[0.15em] mb-4 flex items-center gap-2 border-b-2 border-black dark:border-white pb-2 transition-colors">
                    <Check size={14} strokeWidth={3} /> Core Competencies
                  </h4>
                  <ul className="space-y-2">
                    {(reportData?.agent_scorecard?.core_competencies || ["Upload audio to generate competency analysis."]).map((item, i) => (
                      <li key={i} className="flex items-center gap-3 text-black dark:text-white text-[10px] font-bold p-3 bg-[#F8F8F8] dark:bg-[#111] border border-black/20 dark:border-white/20 transition-colors">
                        <div className="w-1.5 h-1.5 bg-black dark:bg-white" /> {item}
                      </li>
                    ))}
                  </ul>
                </div>
                <div>
                  <h4 className="text-black dark:text-white text-[9px] font-black uppercase tracking-[0.15em] mb-4 flex items-center gap-2 border-b-2 border-black dark:border-white pb-2 transition-colors">
                    <X size={14} strokeWidth={3} /> Improvements
                  </h4>
                  <ul className="space-y-2">
                    {(reportData?.agent_scorecard?.improvements || ["Upload audio to generate improvement areas."]).map((item, i) => (
                      <li key={i} className="flex items-center gap-3 text-black dark:text-white text-[10px] font-bold p-3 bg-white dark:bg-black border-2 border-black/30 dark:border-white/30 transition-colors">
                        <div className="w-1.5 h-1.5 bg-black dark:bg-white" /> {item}
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </Card>

            <Card title="Client Outcome" delay={300} badge="RETENTION" icon={Waves}>
              <div className="space-y-6">
                <div className="relative p-5 bg-[#F8F8F8] dark:bg-[#111] border-l-4 border-black dark:border-white transition-colors">
                  <p className="text-black dark:text-white text-xs leading-[1.7] font-medium relative z-10 transition-colors">
                    {reportData?.client_outcome?.summary || "Client outcome analysis pending. Upload materials to generate insights."}
                  </p>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div className="p-4 bg-white dark:bg-black border-2 border-black/20 dark:border-white/20 text-center transition-colors">
                    <p className="text-[#4D4D4D] dark:text-[#888] text-[8px] font-black uppercase tracking-wider mb-2 transition-colors">Intent</p>
                    <p className="text-black dark:text-white font-black text-xs transition-colors">{reportData?.client_outcome?.intent || "PENDING"}</p>
                  </div>
                  <div className="p-4 bg-white dark:bg-black border-2 border-black/20 dark:border-white/20 text-center transition-colors">
                    <p className="text-[#4D4D4D] dark:text-[#888] text-[8px] font-black uppercase tracking-wider mb-2 transition-colors">Risk</p>
                    <p className="text-black dark:text-white font-black text-xs transition-colors">{reportData?.client_outcome?.risk || "PENDING"}</p>
                  </div>
                </div>
                <button
                  onClick={() => {
                    // Export functionality - can be enhanced later
                    const data = {
                      transcript: transcriptData,
                      scoring: scoringData,
                      report: reportData,
                      engagement: engagementCurve || scoringData?.engagement_curve
                    };
                    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
                    const url = URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    a.href = url;
                    a.download = `audit-report-${Date.now()}.json`;
                    a.click();
                    URL.revokeObjectURL(url);
                  }}
                  className="w-full bg-black dark:bg-white text-white dark:text-black py-4 font-black text-[9px] uppercase tracking-[0.2em] hover:bg-white hover:text-black dark:hover:bg-black dark:hover:text-white border-2 border-black dark:border-white transition-all flex items-center justify-center gap-3"
                >
                  <Download size={16} strokeWidth={2.5} /> Export Analysis Pack
                </button>
              </div>
            </Card>
          </div>
        )}

        {/* STEP 1: MATERIAL UPLOAD */}
        {activeStep === 1 && (
          <div className="flex flex-col items-center justify-center py-16 animate-fadeIn">
            <div className="w-full max-w-6xl">
              <MaterialUpload onComplete={() => {
                setMaterialsUploaded(true);
                setCompletedSteps([1]);
                setActiveStep(2);
              }} />
            </div>
          </div>
        )}

        {/* STEP 2: CHOOSE AUDIO */}
        {activeStep === 2 && (
          <div className="flex flex-col items-center justify-center py-32 animate-fadeIn">
            <div className="relative mb-12 border-8 border-black dark:border-white p-12 bg-white dark:bg-black transition-colors">
              <div className="w-32 h-32 bg-black dark:bg-white flex items-center justify-center text-white dark:text-black transition-colors">
                <FileAudio size={72} strokeWidth={2} />
              </div>
            </div>
            <h1 className="text-[80px] font-black mb-8 tracking-tighter text-center leading-none uppercase text-black dark:text-white transition-colors">
              Upload Audio File
            </h1>
            <p className="text-black/60 dark:text-white/60 mb-16 text-center max-w-2xl text-sm font-bold leading-relaxed uppercase tracking-wide transition-colors">
              Select the sales call audio file for transcription and AI-powered compliance analysis.
            </p>
            <div className="flex flex-col items-center gap-4">
              <label className="bg-black dark:bg-white text-white dark:text-black px-16 py-6 font-black text-xs tracking-[0.2em] uppercase hover:bg-white hover:text-black dark:hover:bg-black dark:hover:text-white border-4 border-black dark:border-white transition-all flex items-center gap-4 cursor-pointer">
                <FileAudio size={20} strokeWidth={3} /> Choose Audio File
                <input
                  type="file"
                  accept="audio/*,.wav,.mp3,.m4a"
                  onChange={(e) => {
                    const file = e.target.files[0];
                    if (file) handleFileUpload(file);
                  }}
                  className="hidden"
                />
              </label>
              {audioFile && (
                <p className="text-black/60 dark:text-white/60 text-xs uppercase tracking-wide">
                  Selected: {audioFile.name}
                </p>
              )}
              {error && (
                <p className="text-white bg-red-600 border-2 border-red-600 px-4 py-2 text-xs uppercase tracking-wide">
                  Error: {error}
                </p>
              )}
            </div>
          </div>
        )}

      </main>

      {/* MODAL: TECHNICAL FINDINGS */}
      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)}>
        <div className="flex gap-8 mb-8 border-b-2 border-black dark:border-white transition-colors">
          {[
            { id: 'scores', label: 'Neural Markers', icon: <BarChart3 size={16} strokeWidth={2.5} /> },
            { id: 'summaries', label: 'Logic Trace', icon: <Waves size={16} strokeWidth={2.5} /> }
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setModalTab(tab.id)}
              className={`pb-4 font-black text-[10px] tracking-[0.2em] uppercase transition-all flex items-center gap-2 ${modalTab === tab.id ? 'text-black dark:text-white border-b-4 border-black dark:border-white' : 'text-[#B3B3B3] hover:text-[#4D4D4D] dark:hover:text-white/60'}`}
            >
              {tab.icon} {tab.label}
            </button>
          ))}
        </div>

        {modalTab === 'scores' ? (
          <div className="space-y-8 animate-fadeIn">
            {scoringData?.metadata && (
              <div className="grid grid-cols-3 gap-6">
                <div className="p-6 bg-white dark:bg-black border-2 border-black/20 dark:border-white/20 flex flex-col justify-between transition-colors">
                  <p className="text-black dark:text-white text-[8px] font-black uppercase tracking-[0.15em] mb-4 flex items-center gap-2 transition-colors">
                    <ShieldCheck size={16} strokeWidth={2.5} /> Scoring System
                  </p>
                  <p className="text-black dark:text-white text-lg font-black tracking-tight transition-colors">{scoringData.metadata.scoring_system || 'N/A'}</p>
                </div>
                <div className="p-6 bg-white dark:bg-black border-2 border-black/20 dark:border-white/20 flex flex-col justify-between transition-colors">
                  <p className="text-black dark:text-white text-[8px] font-black uppercase tracking-[0.15em] mb-4 flex items-center gap-2 transition-colors">
                    <FileAudio size={16} strokeWidth={2.5} /> Model
                  </p>
                  <p className="text-black dark:text-white text-lg font-black tracking-tight transition-colors">{scoringData.metadata.model_used || 'N/A'}</p>
                </div>
                <div className="p-6 bg-white dark:bg-black border-2 border-black/20 dark:border-white/20 flex flex-col justify-between transition-colors">
                  <p className="text-black dark:text-white text-[8px] font-black uppercase tracking-[0.15em] mb-4 flex items-center gap-2 transition-colors">
                    <Activity size={16} strokeWidth={2.5} /> Version
                  </p>
                  <p className="text-black dark:text-white text-lg font-black tracking-tight transition-colors">{scoringData.metadata.version || 'N/A'}</p>
                </div>
              </div>
            )}

            {scoringData && scoringData.criteria_scores ? (
              // Group by category if available, otherwise show all parameters
              (() => {
                // Try to group by category
                const categories = {};
                scoringData.criteria_scores.forEach(param => {
                  // Try to extract category from parameter name or use default
                  const categoryName = param.category || 'Parameters';
                  if (!categories[categoryName]) {
                    categories[categoryName] = [];
                  }
                  categories[categoryName].push(param);
                });

                return Object.entries(categories).map(([categoryName, params], i) => (
                  <div key={i} className="space-y-6">
                    <div className="flex items-center gap-3 border-b-2 border-black dark:border-white pb-3 transition-colors">
                      <div className="w-1 h-6 bg-black dark:bg-white transition-colors" />
                      <h4 className="font-black text-black dark:text-white uppercase tracking-[0.2em] text-[10px] transition-colors">{categoryName}</h4>
                    </div>
                    <div className="grid grid-cols-2 gap-6">
                      {params.map((param, j) => (
                        <div key={j} className="p-6 bg-white dark:bg-black border-2 border-black/20 dark:border-white/20 hover:border-black dark:hover:border-white transition-all group">
                          <div className="flex items-center justify-between mb-4">
                            <span className="text-black dark:text-white font-black text-sm transition-colors">{param.name}</span>
                            <div className="text-right">
                              <span className="font-black text-black dark:text-white text-xl leading-none transition-colors">{param.points_awarded || param.score || 0}</span>
                              <span className="text-xs text-[#B3B3B3] font-bold ml-1">/{param.max_points || 0}</span>
                            </div>
                          </div>
                          <div className="w-full h-2 bg-[#E0E0E0] dark:bg-[#333] overflow-hidden transition-colors">
                            <div
                              className="bg-black dark:bg-white h-full transition-all duration-1000 delay-500"
                              style={{ width: `${param.max_points ? ((param.points_awarded || param.score || 0) / param.max_points * 100) : 0}%` }}
                            />
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ));
              })()
            ) : (
              <div className="text-center py-8 text-[#4D4D4D] dark:text-[#888] text-sm uppercase tracking-wide transition-colors">
                No scoring data available. Run AI Scoring first.
              </div>
            )}
          </div>
        ) : (
          <div className="grid grid-cols-2 gap-8 animate-fadeIn">
            {reportData?.summaries ? (
              <>
                {reportData.summaries.overall_summary && (
                  <div className="p-8 bg-white dark:bg-black border-2 border-black/20 dark:border-white/20 transition-colors">
                    <h4 className="text-[9px] font-black uppercase tracking-[0.2em] text-black dark:text-white mb-4 flex items-center gap-2 border-b-2 border-black dark:border-white pb-2 transition-colors">
                      <Activity size={14} strokeWidth={3} /> Overall Summary
                    </h4>
                    <p className="text-black dark:text-white font-medium leading-[1.8] text-xs transition-colors">{reportData.summaries.overall_summary}</p>
                  </div>
                )}
                {reportData.summaries.client_summary && (
                  <div className="p-8 bg-white dark:bg-black border-2 border-black/20 dark:border-white/20 transition-colors">
                    <h4 className="text-[9px] font-black uppercase tracking-[0.2em] text-black dark:text-white mb-4 flex items-center gap-2 border-b-2 border-black dark:border-white pb-2 transition-colors">
                      <Activity size={14} strokeWidth={3} /> Client Summary
                    </h4>
                    <p className="text-black dark:text-white font-medium leading-[1.8] text-xs transition-colors">{reportData.summaries.client_summary}</p>
                  </div>
                )}
                {engagementCurve?.core_sentiment || scoringData?.engagement_curve?.core_sentiment ? (
                  <div className="p-8 bg-white dark:bg-black border-2 border-black/20 dark:border-white/20 transition-colors">
                    <h4 className="text-[9px] font-black uppercase tracking-[0.2em] text-black dark:text-white mb-4 flex items-center gap-2 border-b-2 border-black dark:border-white pb-2 transition-colors">
                      <Activity size={14} strokeWidth={3} /> Sentiment Analysis
                    </h4>
                    <p className="text-black dark:text-white font-medium leading-[1.8] text-xs transition-colors">
                      Core Sentiment: {engagementCurve?.core_sentiment || scoringData?.engagement_curve?.core_sentiment || 'N/A'}
                    </p>
                  </div>
                ) : null}
                {scoringData?.fatal_error_reason ? (
                  <div className="p-8 bg-white dark:bg-black border-2 border-black/20 dark:border-white/20 transition-colors">
                    <h4 className="text-[9px] font-black uppercase tracking-[0.2em] text-black dark:text-white mb-4 flex items-center gap-2 border-b-2 border-black dark:border-white pb-2 transition-colors">
                      <Activity size={14} strokeWidth={3} /> Fatal Error
                    </h4>
                    <p className="text-black dark:text-white font-medium leading-[1.8] text-xs transition-colors">{scoringData.fatal_error_reason}</p>
                  </div>
                ) : null}
              </>
            ) : (
              <div className="col-span-2 text-center py-8 text-[#4D4D4D] dark:text-[#888] text-sm uppercase tracking-wide transition-colors">
                No report summaries available. Generate report first.
              </div>
            )}
          </div>
        )}
      </Modal>

      {/* STYLES */}
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');
        
        @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
        @keyframes scaleIn { from { opacity: 0; transform: scale(0.98); } to { opacity: 1; transform: scale(1); } }
        @keyframes slideUp { from { opacity: 0; transform: translateY(30px); } to { opacity: 1; transform: translateY(0); } }
        @keyframes pulse-slow { 0%, 100% { opacity: 1; } 50% { opacity: 0.85; } }
        
        .animate-fadeIn { animation: fadeIn 0.3s ease-out forwards; }
        .animate-scaleIn { animation: scaleIn 0.5s cubic-bezier(0.16, 1, 0.3, 1) forwards; }
        .animate-slideUp { animation: slideUp 0.8s cubic-bezier(0.16, 1, 0.3, 1) forwards; }
        .animate-pulse-slow { animation: pulse-slow 2s ease-in-out infinite; }
        
        .custom-scrollbar::-webkit-scrollbar { width: 6px; }
        .custom-scrollbar::-webkit-scrollbar-track { background: #F8F8F8; border-left: 1px solid #E0E0E0; }
        .custom-scrollbar::-webkit-scrollbar-thumb { background: #000000; border: 1px solid #000000; }
        .custom-scrollbar::-webkit-scrollbar-thumb:hover { background: #4D4D4D; }
        
        /* Dark mode scrollbar */
        .dark .custom-scrollbar::-webkit-scrollbar-track { background: #151515; border-left: 1px solid #333; }
        .dark .custom-scrollbar::-webkit-scrollbar-thumb { background: #ffffff; border: 1px solid #ffffff; }
        .dark .custom-scrollbar::-webkit-scrollbar-thumb:hover { background: #cccccc; }

        body { 
          font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
          -webkit-font-smoothing: antialiased;
          -moz-osx-font-smoothing: grayscale;
        }
      `}</style>
    </div>
  );
}