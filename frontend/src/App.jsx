import React, { useState, useEffect } from 'react';
import { 
  LayoutDashboard, 
  FileText, 
  Sparkles, 
  History, 
  LogOut, 
  UploadCloud, 
  CheckCircle2, 
  AlertCircle, 
  Loader2, 
  Search, 
  FileUp, 
  Award, 
  User, 
  ArrowRight, 
  Lock, 
  Mail, 
  ChevronRight, 
  Info,
  Calendar,
  X
} from 'lucide-react';

const API_BASE = "http://localhost:8000/api";

export default function App() {
  // Authentication State
  const [token, setToken] = useState(localStorage.getItem('token') || '');
  const [user, setUser] = useState(JSON.parse(localStorage.getItem('user')) || null);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loginError, setLoginError] = useState('');
  const [isLoggingIn, setIsLoggingIn] = useState(false);

  // App Navigation
  const [activeTab, setActiveTab] = useState('dashboard');

  // Resume Processing State
  const [resumes, setResumes] = useState([]);
  const [uploadQueue, setUploadQueue] = useState([]);
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState('');

  // Job Matching State
  const [jobTitle, setJobTitle] = useState('');
  const [jobDescription, setJobDescription] = useState('');
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisStep, setAnalysisStep] = useState('');
  const [analysisResult, setAnalysisResult] = useState(null);
  const [analysisHistory, setAnalysisHistory] = useState(
    JSON.parse(localStorage.getItem('analysisHistory')) || []
  );

  // Explanation Modal State
  const [selectedCandidate, setSelectedCandidate] = useState(null);
  const [explanation, setExplanation] = useState('');
  const [isLoadingExplanation, setIsLoadingExplanation] = useState(false);
  const [explanationError, setExplanationError] = useState('');
  const [modalTab, setModalTab] = useState('report'); // 'report' or 'chat'
  const [chatQuestion, setChatQuestion] = useState('');
  const [chatHistory, setChatHistory] = useState([]);
  const [isChatting, setIsChatting] = useState(false);

  // Global Chatbot Page State
  const [selectedChatResume, setSelectedChatResume] = useState('');
  const [globalChatQuestion, setGlobalChatQuestion] = useState('');
  const [globalChatHistory, setGlobalChatHistory] = useState([]);
  const [isGlobalChatting, setIsGlobalChatting] = useState(false);

  // Fetch resumes list on mount and when token changes
  useEffect(() => {
    if (token) {
      fetchResumes();
    }
  }, [token]);

  // Sync history to local storage
  useEffect(() => {
    localStorage.setItem('analysisHistory', JSON.stringify(analysisHistory));
  }, [analysisHistory]);

  const fetchResumes = async () => {
    try {
      const response = await fetch(`${API_BASE}/resumes`, {
        headers: { 'Authorization': token }
      });
      if (response.ok) {
        const data = await response.json();
        setResumes(data);
      } else if (response.status === 401) {
        handleLogout();
      }
    } catch (err) {
      console.error("Failed to fetch resumes:", err);
    }
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    if (!email || !password) {
      setLoginError("Please enter both email and password.");
      return;
    }
    setLoginError('');
    setIsLoggingIn(true);

    try {
      const response = await fetch(`${API_BASE}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password })
      });

      const data = await response.json();
      if (response.ok) {
        localStorage.setItem('token', data.token);
        localStorage.setItem('user', JSON.stringify(data.user));
        setToken(data.token);
        setUser(data.user);
        setActiveTab('dashboard');
      } else {
        setLoginError(data.detail || "Invalid login credentials.");
      }
    } catch (err) {
      setLoginError("Cannot connect to backend server. Make sure it is running.");
    } finally {
      setIsLoggingIn(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setToken('');
    setUser(null);
    setActiveTab('login');
  };

  // Drag and drop handlers
  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    const files = Array.from(e.dataTransfer.files);
    addFilesToQueue(files);
  };

  const handleFileBrowse = (e) => {
    const files = Array.from(e.target.files);
    addFilesToQueue(files);
  };

  const addFilesToQueue = (files) => {
    const validFiles = files.filter(f => 
      f.name.lowerCase?.endsWith('.pdf') || 
      f.name.toLowerCase().endsWith('.pdf') || 
      f.name.toLowerCase().endsWith('.docx')
    );
    
    if (validFiles.length < files.length) {
      alert("Some files were skipped. Only PDF and DOCX formats are supported.");
    }

    const updatedQueue = validFiles.map(f => ({
      file: f,
      name: f.name,
      size: f.size,
      status: 'pending', // pending, uploading, indexing, success, error
      progress: 0
    }));

    setUploadQueue(prev => [...prev, ...updatedQueue]);
  };

  const clearQueue = () => {
    setUploadQueue([]);
  };

  const uploadFiles = async () => {
    if (uploadQueue.length === 0) return;
    setIsUploading(true);
    setUploadMessage("Starting uploads...");

    const formData = new FormData();
    // Mark files in queue as uploading
    setUploadQueue(prev => prev.map(item => ({ ...item, status: 'uploading' })));

    uploadQueue.forEach(item => {
      formData.append("files", item.file);
    });

    try {
      setUploadMessage("Sending files to backend and extracting text...");
      setUploadQueue(prev => prev.map(item => ({ ...item, status: 'indexing' })));
      
      const response = await fetch(`${API_BASE}/resumes/upload`, {
        method: 'POST',
        headers: { 'Authorization': token },
        body: formData
      });

      const data = await response.json();
      if (response.ok) {
        setUploadQueue(prev => prev.map(item => ({ ...item, status: 'success' })));
        setUploadMessage("All resumes successfully parsed and indexed in FAISS!");
        fetchResumes();
      } else {
        setUploadQueue(prev => prev.map(item => ({ ...item, status: 'error' })));
        setUploadMessage(data.detail || "Upload failed during document chunking/embeddings.");
      }
    } catch (err) {
      setUploadQueue(prev => prev.map(item => ({ ...item, status: 'error' })));
      setUploadMessage("Network connection lost during file transmission.");
    } finally {
      setIsUploading(false);
    }
  };

  const runAnalysis = async (e) => {
    e.preventDefault();
    if (!jobTitle || !jobDescription) {
      alert("Please enter both a Job Title and Job Description.");
      return;
    }

    setIsAnalyzing(true);
    setAnalysisStep("Validating job requirements...");
    setAnalysisResult(null);

    // Sequence custom progress messages to keep UI organic & alive
    const steps = [
      "Extracting key job skills...",
      "Performing query expansion via semantic maps...",
      "Searching local FAISS index...",
      "Grouping and scoring candidates..."
    ];

    let currentStep = 0;
    const interval = setInterval(() => {
      if (currentStep < steps.length) {
        setAnalysisStep(steps[currentStep]);
        currentStep++;
      }
    }, 800);

    try {
      const response = await fetch(`${API_BASE}/analyze`, {
        method: 'POST',
        headers: { 
          'Content-Type': 'application/json',
          'Authorization': token
        },
        body: JSON.stringify({ 
          job_title: jobTitle, 
          job_description: jobDescription 
        })
      });

      clearInterval(interval);

      if (response.ok) {
        const data = await response.json();
        setAnalysisResult(data);
        
        // Save to local history
        const newRun = {
          id: Date.now().toString(),
          timestamp: new Date().toLocaleDateString() + ' ' + new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'}),
          job_title: jobTitle,
          job_description: jobDescription,
          candidate_count: data.candidates.length,
          top_match: data.candidates.length > 0 ? `${data.candidates[0].match_score}%` : 'N/A',
          data: data
        };
        setAnalysisHistory(prev => [newRun, ...prev]);
      } else {
        const data = await response.json();
        alert(data.detail || "FAISS analysis failed. Make sure you uploaded resumes first.");
      }
    } catch (err) {
      clearInterval(interval);
      alert("Failed to connect to backend api. Please make sure the backend server is running.");
    } finally {
      setIsAnalyzing(false);
    }
  };

  const fetchAIExplanation = async (candidate) => {
    setSelectedCandidate(candidate);
    setModalTab('report');
    setChatQuestion('');
    setChatHistory([]);
    setExplanation('');
    setIsLoadingExplanation(true);
    setExplanationError('');

    try {
      const response = await fetch(`${API_BASE}/explain`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': token
        },
        body: JSON.stringify({
          query: analysisResult ? analysisResult.expanded_query : jobDescription,
          filename: candidate.filename
        })
      });

      if (response.ok) {
        const data = await response.json();
        setExplanation(data.explanation);
      } else {
        const data = await response.json();
        setExplanationError(data.detail || "Could not retrieve AI explanation.");
      }
    } catch (err) {
      setExplanationError("Network error. Failed to load explanation from server.");
    } finally {
      setIsLoadingExplanation(false);
    }
  };

  const handleSendChatMessage = async (e) => {
    e.preventDefault();
    if (!chatQuestion.trim() || isChatting) return;

    const userMessage = { role: 'user', text: chatQuestion };
    setChatHistory(prev => [...prev, userMessage]);
    const currentQuestion = chatQuestion;
    setChatQuestion('');
    setIsChatting(true);

    try {
      const response = await fetch(`${API_BASE}/resumes/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': token
        },
        body: JSON.stringify({
          filename: selectedCandidate.filename,
          question: currentQuestion,
          history: chatHistory.map(m => ({ role: m.role, text: m.text }))
        })
      });

      if (response.ok) {
        const data = await response.json();
        setChatHistory(prev => [...prev, { role: 'assistant', text: data.answer, sources: data.sources || [] }]);
      } else {
        const data = await response.json();
        setChatHistory(prev => [...prev, { role: 'assistant', text: `Error: ${data.detail || "Failed to get response."}` }]);
      }
    } catch (err) {
      setChatHistory(prev => [...prev, { role: 'assistant', text: "Error: Failed to connect to server." }]);
    } finally {
      setIsChatting(false);
    }
  };

  const handleSendGlobalChatMessage = async (e) => {
    e.preventDefault();
    if (!globalChatQuestion.trim() || isGlobalChatting || !selectedChatResume) return;

    const userMessage = { role: 'user', text: globalChatQuestion };
    setGlobalChatHistory(prev => [...prev, userMessage]);
    const currentQuestion = globalChatQuestion;
    setGlobalChatQuestion('');
    setIsGlobalChatting(true);

    try {
      const response = await fetch(`${API_BASE}/resumes/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': token
        },
        body: JSON.stringify({
          filename: selectedChatResume,
          question: currentQuestion,
          history: globalChatHistory.map(m => ({ role: m.role, text: m.text }))
        })
      });

      if (response.ok) {
        const data = await response.json();
        setGlobalChatHistory(prev => [...prev, { role: 'assistant', text: data.answer, sources: data.sources || [] }]);
      } else {
        const data = await response.json();
        setGlobalChatHistory(prev => [...prev, { role: 'assistant', text: `Error: ${data.detail || "Failed to get response."}` }]);
      }
    } catch (err) {
      setGlobalChatHistory(prev => [...prev, { role: 'assistant', text: "Error: Failed to connect to server." }]);
    } finally {
      setIsGlobalChatting(false);
    }
  };

  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  // If not logged in, render login page
  if (!token) {
    return (
      <div className="flex items-center justify-center min-h-screen px-4">
        <div className="w-full max-w-md glass-panel p-8 rounded-2xl shadow-2xl relative overflow-hidden">
          {/* Decorative glowing backdrops */}
          <div className="absolute -top-10 -right-10 w-40 h-40 bg-indigo-600/20 rounded-full blur-3xl"></div>
          <div className="absolute -bottom-10 -left-10 w-40 h-40 bg-purple-600/20 rounded-full blur-3xl"></div>

          <div className="text-center mb-8 relative">
            <div className="inline-flex p-3 rounded-2xl bg-indigo-500/10 text-indigo-400 mb-3 border border-indigo-500/20 shadow-inner">
              <Sparkles className="h-8 w-8 animate-pulse" />
            </div>
            <h2 className="text-3xl font-extrabold text-white tracking-tight">RESUME MATCH AI</h2>
            <p className="text-slate-400 mt-2 text-sm">
              Screen and rank candidates intelligently using offline FAISS and RAG technology.
            </p>
          </div>

          <form onSubmit={handleLogin} className="space-y-5 relative">
            {loginError && (
              <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs flex items-center gap-2">
                <AlertCircle className="h-4 w-4 shrink-0" />
                <span>{loginError}</span>
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
                Email Address
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-500">
                  <Mail className="h-4 w-4" />
                </div>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="admin@resumematch.ai"
                  className="w-full pl-10 pr-4 py-3 bg-slate-900/50 border border-slate-700/50 rounded-xl text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 text-sm transition-all"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
                Password
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-500">
                  <Lock className="h-4 w-4" />
                </div>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full pl-10 pr-4 py-3 bg-slate-900/50 border border-slate-700/50 rounded-xl text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 text-sm transition-all"
                />
              </div>
            </div>

            <div className="flex items-center justify-between text-xs text-slate-400">
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" defaultChecked className="accent-indigo-500 rounded bg-slate-900" />
                <span>Remember this workstation</span>
              </label>
            </div>

            <button
              type="submit"
              disabled={isLoggingIn}
              className="w-full py-3 px-4 bg-gradient-to-r from-indigo-500 to-purple-600 hover:from-indigo-600 hover:to-purple-700 text-white font-semibold rounded-xl text-sm shadow-lg shadow-indigo-500/20 hover:shadow-indigo-600/35 transition-all flex items-center justify-center gap-2 border border-indigo-400/20"
            >
              {isLoggingIn ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Authenticating...
                </>
              ) : (
                <>
                  Enter Application
                  <ArrowRight className="h-4 w-4" />
                </>
              )}
            </button>
          </form>
        </div>
      </div>
    );
  }

  // Dashboard Sidebar Shell layout
  return (
    <div className="min-h-screen flex flex-col md:flex-row bg-[#080b13]">
      {/* Sidebar navigation */}
      <aside className="w-full md:w-64 bg-slate-950/80 border-b md:border-r border-slate-800/60 p-6 flex flex-col justify-between shrink-0">
        <div className="space-y-8">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
              <Sparkles className="h-6 w-6" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-white tracking-wider m-0 leading-none">MATCH AI</h1>
              <span className="text-[10px] text-indigo-400 font-semibold tracking-widest uppercase">RAG Platform</span>
            </div>
          </div>

          <nav className="space-y-1">
            <button
              onClick={() => setActiveTab('dashboard')}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium transition-all ${
                activeTab === 'dashboard'
                  ? 'bg-indigo-600/10 text-indigo-400 border-l-2 border-indigo-500 font-semibold'
                  : 'text-slate-400 hover:bg-slate-900/50 hover:text-slate-200'
              }`}
            >
              <LayoutDashboard className="h-4 w-4" />
              Dashboard
            </button>

            <button
              onClick={() => setActiveTab('resumes')}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium transition-all ${
                activeTab === 'resumes'
                  ? 'bg-indigo-600/10 text-indigo-400 border-l-2 border-indigo-500 font-semibold'
                  : 'text-slate-400 hover:bg-slate-900/50 hover:text-slate-200'
              }`}
            >
              <FileUp className="h-4 w-4" />
              Upload Resumes
            </button>

            <button
              onClick={() => setActiveTab('matching')}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium transition-all ${
                activeTab === 'matching'
                  ? 'bg-indigo-600/10 text-indigo-400 border-l-2 border-indigo-500 font-semibold'
                  : 'text-slate-400 hover:bg-slate-900/50 hover:text-slate-200'
              }`}
            >
              <Search className="h-4 w-4" />
              Job Matching
            </button>

            <button
              onClick={() => setActiveTab('chatbot')}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium transition-all ${
                activeTab === 'chatbot'
                  ? 'bg-indigo-600/10 text-indigo-400 border-l-2 border-indigo-500 font-semibold'
                  : 'text-slate-400 hover:bg-slate-900/50 hover:text-slate-200'
              }`}
            >
              <Sparkles className="h-4 w-4 text-indigo-400" />
              Resume Chatbot
            </button>

            <button
              onClick={() => setActiveTab('history')}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium transition-all ${
                activeTab === 'history'
                  ? 'bg-indigo-600/10 text-indigo-400 border-l-2 border-indigo-500 font-semibold'
                  : 'text-slate-400 hover:bg-slate-900/50 hover:text-slate-200'
              }`}
            >
              <History className="h-4 w-4" />
              Analysis History
            </button>
          </nav>
        </div>

        <div className="pt-6 border-t border-slate-800/80 space-y-4">
          <div className="flex items-center gap-3 px-2">
            <div className="h-9 w-9 rounded-full bg-indigo-500/10 text-indigo-400 flex items-center justify-center font-semibold border border-indigo-500/20">
              <User className="h-4 w-4" />
            </div>
            <div className="truncate">
              <p className="text-xs font-semibold text-slate-200 leading-tight">Recruiter Admin</p>
              <p className="text-[10px] text-slate-500 truncate leading-none mt-0.5">{user?.email}</p>
            </div>
          </div>

          <button
            onClick={handleLogout}
            className="w-full flex items-center gap-3 px-4 py-2.5 rounded-xl text-xs font-semibold text-rose-400 hover:bg-rose-500/10 transition-all"
          >
            <LogOut className="h-4 w-4" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Workspace content */}
      <main className="flex-1 p-6 md:p-10 overflow-y-auto max-w-full">
        
        {/* Tab Content 1: Dashboard */}
        {activeTab === 'dashboard' && (
          <div className="space-y-8">
            <div>
              <h2 className="text-3xl font-extrabold text-white tracking-tight">Recruiter Dashboard</h2>
              <p className="text-slate-400 mt-1">Overall statistics of resumes parsed and matches analysed.</p>
            </div>

            {/* Metrics cards grid */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
              <div className="glass-card p-6 rounded-2xl relative overflow-hidden">
                <div className="absolute top-0 right-0 w-24 h-24 bg-indigo-500/5 rounded-full blur-2xl"></div>
                <div className="text-slate-400 text-xs uppercase tracking-wider font-semibold">Indexed Resumes</div>
                <div className="text-4xl font-extrabold text-white mt-2">{resumes.length}</div>
                <p className="text-[11px] text-slate-500 mt-1.5">Processed & embedded in local FAISS</p>
              </div>

              <div className="glass-card p-6 rounded-2xl relative overflow-hidden">
                <div className="absolute top-0 right-0 w-24 h-24 bg-purple-500/5 rounded-full blur-2xl"></div>
                <div className="text-slate-400 text-xs uppercase tracking-wider font-semibold">Total Job Analyses</div>
                <div className="text-4xl font-extrabold text-white mt-2">{analysisHistory.length}</div>
                <p className="text-[11px] text-slate-500 mt-1.5">Stored in local session memory</p>
              </div>

              <div className="glass-card p-6 rounded-2xl relative overflow-hidden">
                <div className="absolute top-0 right-0 w-24 h-24 bg-emerald-500/5 rounded-full blur-2xl"></div>
                <div className="text-slate-400 text-xs uppercase tracking-wider font-semibold">Highest Match Score</div>
                <div className="text-4xl font-extrabold text-white mt-2">
                  {analysisHistory.length > 0 ? analysisHistory[0].top_match : 'N/A'}
                </div>
                <p className="text-[11px] text-slate-500 mt-1.5">Best profile compatibility found</p>
              </div>
            </div>

            {/* Recent Analyses list */}
            <div className="glass-panel p-6 rounded-2xl">
              <h3 className="text-lg font-bold text-white mb-4">Recent Job Analyses</h3>
              
              {analysisHistory.length === 0 ? (
                <div className="text-center py-10 border border-dashed border-slate-800 rounded-xl">
                  <Search className="h-8 w-8 text-slate-600 mx-auto mb-2" />
                  <p className="text-sm text-slate-500">No recent analyses run. Go to the "Job Matching" tab to start.</p>
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm text-slate-400">
                    <thead>
                      <tr className="border-b border-slate-800/80 text-slate-300 text-xs uppercase tracking-wider font-semibold">
                        <th className="pb-3">Job Title</th>
                        <th className="pb-3">Candidates Found</th>
                        <th className="pb-3">Top Match</th>
                        <th className="pb-3">Run Date</th>
                        <th className="pb-3 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/50">
                      {analysisHistory.slice(0, 5).map((historyItem) => (
                        <tr key={historyItem.id} className="hover:bg-slate-900/20 group">
                          <td className="py-4 font-medium text-slate-200 group-hover:text-indigo-400 transition-colors">
                            {historyItem.job_title}
                          </td>
                          <td className="py-4">{historyItem.candidate_count} resumes</td>
                          <td className="py-4">
                            <span className="px-2.5 py-0.5 rounded-full text-xs bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-semibold">
                              {historyItem.top_match}
                            </span>
                          </td>
                          <td className="py-4 text-xs text-slate-500">{historyItem.timestamp}</td>
                          <td className="py-4 text-right">
                            <button
                              onClick={() => {
                                setAnalysisResult(historyItem.data);
                                setJobTitle(historyItem.job_title);
                                setJobDescription(historyItem.job_description);
                                setActiveTab('matching');
                              }}
                              className="text-xs text-indigo-400 font-semibold hover:text-indigo-300 flex items-center gap-1 ml-auto"
                            >
                              Open results
                              <ChevronRight className="h-3 w-3" />
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Tab Content 2: Resumes Upload */}
        {activeTab === 'resumes' && (
          <div className="space-y-8">
            <div>
              <h2 className="text-3xl font-extrabold text-white tracking-tight">Upload Candidate Resumes</h2>
              <p className="text-slate-400 mt-1">Upload multiple PDF and DOCX files. They will be immediately chunked and indexed into the local FAISS database.</p>
            </div>

            {/* Drag and Drop Zone */}
            <div
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              onDrop={handleDrop}
              className={`p-10 border-2 border-dashed rounded-2xl transition-all text-center cursor-pointer ${
                isDragging 
                  ? 'border-indigo-500 bg-indigo-500/5' 
                  : 'border-slate-800 bg-slate-900/20 hover:border-slate-700/80'
              }`}
            >
              <input
                type="file"
                multiple
                id="file-browse"
                className="hidden"
                accept=".pdf,.docx"
                onChange={handleFileBrowse}
              />
              <label htmlFor="file-browse" className="cursor-pointer block">
                <div className="inline-flex p-4 rounded-full bg-slate-800/50 text-indigo-400 mb-4 border border-slate-700/60">
                  <UploadCloud className="h-8 w-8" />
                </div>
                <h3 className="text-lg font-bold text-white mb-1">Drag and drop resumes here</h3>
                <p className="text-slate-500 text-xs max-w-xs mx-auto mb-3">
                  Only PDF or Microsoft Word (.docx) profiles are accepted.
                </p>
                <span className="px-4 py-2 bg-slate-800 hover:bg-slate-700/80 rounded-xl text-xs font-semibold text-slate-200 transition-all border border-slate-700/50">
                  Browse Files
                </span>
              </label>
            </div>

            {/* Upload Queue list */}
            {uploadQueue.length > 0 && (
              <div className="glass-panel p-6 rounded-2xl space-y-4">
                <div className="flex justify-between items-center">
                  <h3 className="text-sm font-bold text-white">Files Queue ({uploadQueue.length})</h3>
                  <button
                    onClick={clearQueue}
                    disabled={isUploading}
                    className="text-xs font-semibold text-slate-400 hover:text-slate-300 disabled:opacity-50"
                  >
                    Clear All
                  </button>
                </div>

                <div className="space-y-2 max-h-60 overflow-y-auto pr-2">
                  {uploadQueue.map((item, idx) => (
                    <div key={idx} className="flex justify-between items-center p-3 bg-slate-950/60 border border-slate-800 rounded-xl text-xs">
                      <div className="truncate pr-4">
                        <p className="font-semibold text-slate-200 truncate">{item.name}</p>
                        <p className="text-[10px] text-slate-500 mt-0.5">{formatFileSize(item.size)}</p>
                      </div>
                      <div className="shrink-0">
                        {item.status === 'pending' && <span className="px-2 py-0.5 rounded-full bg-slate-800 text-slate-400 font-semibold uppercase text-[9px]">Ready</span>}
                        {item.status === 'uploading' && <span className="text-indigo-400 flex items-center gap-1 font-semibold uppercase text-[9px]"><Loader2 className="h-3 w-3 animate-spin" /> Uploading...</span>}
                        {item.status === 'indexing' && <span className="text-purple-400 flex items-center gap-1 font-semibold uppercase text-[9px]"><Loader2 className="h-3 w-3 animate-spin" /> Indexing...</span>}
                        {item.status === 'success' && <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-semibold uppercase text-[9px]">Success</span>}
                        {item.status === 'error' && <span className="px-2.5 py-0.5 rounded-full bg-rose-500/10 text-rose-400 border border-rose-500/20 font-semibold uppercase text-[9px]">Failed</span>}
                      </div>
                    </div>
                  ))}
                </div>

                {uploadMessage && (
                  <p className="text-xs font-medium text-slate-300 bg-slate-900/60 border border-slate-800/80 p-3 rounded-xl flex items-center gap-2">
                    <Info className="h-4 w-4 text-indigo-400 shrink-0" />
                    <span>{uploadMessage}</span>
                  </p>
                )}

                <button
                  onClick={uploadFiles}
                  disabled={isUploading}
                  className="w-full py-2.5 bg-gradient-to-r from-indigo-500 to-purple-600 hover:from-indigo-600 hover:to-purple-700 text-white font-semibold rounded-xl text-xs shadow-md transition-all flex items-center justify-center gap-2"
                >
                  {isUploading ? (
                    <>
                      <Loader2 className="h-3 w-3 animate-spin" />
                      Parsing Resumes & Generating FAISS Embeddings...
                    </>
                  ) : (
                    "Upload and Index in Database"
                  )}
                </button>
              </div>
            )}

            {/* Currently Indexed list */}
            <div className="glass-panel p-6 rounded-2xl">
              <h3 className="text-base font-bold text-white mb-4">Currently Indexed Resumes ({resumes.length})</h3>
              
              {resumes.length === 0 ? (
                <div className="text-center py-10 border border-dashed border-slate-800 rounded-xl">
                  <FileText className="h-8 w-8 text-slate-600 mx-auto mb-2" />
                  <p className="text-sm text-slate-500">No resumes stored. Upload PDF/DOCX files above to populate.</p>
                </div>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4">
                  {resumes.map((resume, idx) => (
                    <div key={idx} className="p-4 bg-slate-950/40 border border-slate-800 rounded-xl relative overflow-hidden flex flex-col justify-between">
                      <div className="absolute top-0 left-0 w-1 bg-indigo-500 h-full"></div>
                      <div className="pl-2">
                        <h4 className="text-xs font-bold text-slate-200 truncate">{resume.filename}</h4>
                        <span className="text-[10px] text-slate-500 mt-0.5 block">{formatFileSize(resume.size)}</span>
                      </div>
                      <div className="flex justify-between items-center mt-3 pl-2 pt-2 border-t border-slate-900">
                        <span className="text-[9px] font-semibold text-slate-400 uppercase">Status</span>
                        <span className="px-2 py-0.5 rounded-full text-[9px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                          {resume.status}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {/* Tab Content 3: Job Matching Form & Results */}
        {activeTab === 'matching' && (
          <div className="space-y-8">
            <div>
              <h2 className="text-3xl font-extrabold text-white tracking-tight">Job Analysis & Matching</h2>
              <p className="text-slate-400 mt-1">Input job description details. The system uses dense vector similarity models to rank candidate resumes.</p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
              {/* Form Input panel */}
              <div className="lg:col-span-1 glass-panel p-6 rounded-2xl h-fit">
                <h3 className="text-base font-bold text-white mb-4">Requirement Details</h3>
                
                <form onSubmit={runAnalysis} className="space-y-4">
                  <div>
                    <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                      Target Job Title
                    </label>
                    <input
                      type="text"
                      value={jobTitle}
                      onChange={(e) => setJobTitle(e.target.value)}
                      placeholder="e.g. Machine Learning Engineer"
                      className="w-full px-3 py-2.5 bg-slate-950/60 border border-slate-800 rounded-xl text-slate-200 placeholder-slate-600 focus:outline-none focus:border-indigo-500 text-xs transition-all"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                      Full Job Description
                    </label>
                    <textarea
                      value={jobDescription}
                      onChange={(e) => setJobDescription(e.target.value)}
                      placeholder="Paste required skills, languages, responsibilities, and experience details here..."
                      rows={12}
                      className="w-full px-3 py-2.5 bg-slate-950/60 border border-slate-800 rounded-xl text-slate-200 placeholder-slate-600 focus:outline-none focus:border-indigo-500 text-xs transition-all resize-none"
                    />
                  </div>

                  <button
                    type="submit"
                    disabled={isAnalyzing || resumes.length === 0}
                    className="w-full py-2.5 bg-gradient-to-r from-indigo-500 to-purple-600 hover:from-indigo-600 hover:to-purple-700 text-white font-semibold rounded-xl text-xs shadow-md transition-all flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    {isAnalyzing ? (
                      <>
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        Analyzing...
                      </>
                    ) : (
                      <>
                        <Search className="h-3.5 w-3.5" />
                        Analyze Resumes
                      </>
                    )}
                  </button>
                  
                  {resumes.length === 0 && (
                    <p className="text-[10px] text-rose-400 text-center mt-2">
                      * You must upload resumes before triggering analysis.
                    </p>
                  )}
                </form>
              </div>

              {/* Matching Results list */}
              <div className="lg:col-span-2 space-y-6">
                {isAnalyzing ? (
                  <div className="glass-panel p-10 rounded-2xl text-center space-y-4 py-20 flex flex-col items-center justify-center">
                    <Loader2 className="h-8 w-8 text-indigo-500 animate-spin" />
                    <h3 className="text-lg font-bold text-white mt-4">Running RAG Evaluation Pipeline</h3>
                    <p className="text-xs text-indigo-400 font-semibold bg-indigo-500/10 px-4 py-1.5 rounded-full border border-indigo-500/20 max-w-xs animate-pulse">
                      {analysisStep}
                    </p>
                    <p className="text-xs text-slate-500 max-w-sm">
                      Comparing job description semantics against local candidate index chunks.
                    </p>
                  </div>
                ) : !analysisResult ? (
                  <div className="glass-panel p-10 rounded-2xl text-center py-24 border-dashed border border-slate-800">
                    <Search className="h-10 w-10 text-slate-700 mx-auto mb-3" />
                    <h3 className="text-lg font-bold text-slate-400">Ready for Match Evaluation</h3>
                    <p className="text-slate-500 text-xs max-w-md mx-auto mt-2">
                      Fill out the target Job Title and complete requirements details in the left panel to execute candidate ranking.
                    </p>
                  </div>
                ) : (
                  <div className="space-y-6">
                    <div className="flex justify-between items-center bg-slate-950/40 p-4 rounded-xl border border-slate-800">
                      <div>
                        <span className="text-[10px] text-slate-500 uppercase tracking-widest block">Job Analysis For</span>
                        <h4 className="text-base font-extrabold text-white">{analysisResult.job_title || "Custom Query"}</h4>
                      </div>
                      <div className="text-right">
                        <span className="text-[10px] bg-indigo-500/10 text-indigo-400 px-2.5 py-0.5 rounded-full border border-indigo-500/25 text-[10px] font-semibold">
                          Expansion: {analysisResult.expansion_type}
                        </span>
                      </div>
                    </div>

                    <div className="space-y-4">
                      <h3 className="text-sm font-bold text-slate-300">Ranked Matching Profiles</h3>
                      
                      {analysisResult.candidates.length === 0 ? (
                        <p className="text-sm text-slate-500 bg-slate-900/20 p-6 text-center rounded-xl border border-slate-800">
                          No profiles met the threshold query parameters. Try uploading additional resumes or adjusting keywords.
                        </p>
                      ) : (
                        analysisResult.candidates.map((candidate) => (
                          <div key={candidate.rank} className="glass-card p-5 rounded-2xl relative overflow-hidden flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
                            <div className="flex items-start gap-4">
                              {/* Rank badge */}
                              <div className="h-10 w-10 rounded-xl bg-slate-800/80 text-white flex items-center justify-center font-extrabold text-sm border border-slate-700/60 shrink-0">
                                #{candidate.rank}
                              </div>
                              <div className="space-y-2">
                                <h4 className="text-base font-bold text-slate-200 truncate">{candidate.filename}</h4>
                                <div className="flex flex-wrap gap-1.5">
                                  {/* Render small summary keywords from top chunks */}
                                  {candidate.chunks.slice(0, 2).map((ch, idx) => {
                                    const match = ch.text.match(/Skills:\s*([^\n]+)/i);
                                    const skillsStr = match ? match[1].slice(0, 60) + '...' : '';
                                    return skillsStr ? (
                                      <span key={idx} className="text-[9px] bg-slate-800 text-slate-400 px-2 py-0.5 rounded font-mono">
                                        {skillsStr}
                                      </span>
                                    ) : null;
                                  })}
                                </div>
                              </div>
                            </div>

                            {/* Score & Action */}
                            <div className="flex items-center gap-4 w-full md:w-auto justify-between md:justify-end border-t md:border-t-0 border-slate-900 pt-3 md:pt-0">
                              <div className="text-left md:text-right">
                                <span className="text-[10px] text-slate-500 uppercase font-semibold">Match Score</span>
                                <div className="flex items-center gap-1.5 mt-0.5">
                                  <span className={`text-xl font-extrabold ${
                                    candidate.match_score >= 80 
                                      ? 'text-emerald-400' 
                                      : candidate.match_score >= 60 
                                        ? 'text-yellow-400' 
                                        : 'text-rose-400'
                                  }`}>
                                    {candidate.match_score}%
                                  </span>
                                  <span className="text-[9px] text-slate-500">fit</span>
                                </div>
                              </div>

                              <button
                                onClick={() => fetchAIExplanation(candidate)}
                                className="px-3.5 py-2 bg-indigo-600 hover:bg-indigo-500 text-white font-semibold rounded-xl text-xs transition-all shadow-md flex items-center gap-1 border border-indigo-400/25"
                              >
                                View Analysis
                                <ChevronRight className="h-3 w-3" />
                              </button>
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* Tab Content 4: Analysis History */}
        {activeTab === 'history' && (
          <div className="space-y-8">
            <div>
              <h2 className="text-3xl font-extrabold text-white tracking-tight">Job Analysis History</h2>
              <p className="text-slate-400 mt-1">Review past evaluations and candidates without re-running matching parameters.</p>
            </div>

            {analysisHistory.length === 0 ? (
              <div className="glass-panel p-10 rounded-2xl text-center py-20 border-dashed border border-slate-800">
                <History className="h-10 w-10 text-slate-700 mx-auto mb-2" />
                <h3 className="text-lg font-bold text-slate-400">No Job Run Records</h3>
                <p className="text-slate-500 text-xs">When you perform matching analyses, they will automatically accumulate in local log storage.</p>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {analysisHistory.map((historyItem) => (
                  <div key={historyItem.id} className="glass-panel p-6 rounded-2xl space-y-4 relative flex flex-col justify-between">
                    <div className="space-y-2">
                      <div className="flex justify-between items-start">
                        <span className="text-[9px] font-semibold text-slate-500 uppercase flex items-center gap-1">
                          <Calendar className="h-3 w-3" />
                          {historyItem.timestamp}
                        </span>
                        <span className="px-2 py-0.5 rounded-full text-[9px] bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 font-bold">
                          {historyItem.top_match} Top Fit
                        </span>
                      </div>
                      <h3 className="text-lg font-bold text-slate-100">{historyItem.job_title}</h3>
                      <p className="text-xs text-slate-400 line-clamp-3 bg-slate-950/40 p-3 rounded-lg border border-slate-800/80">
                        {historyItem.job_description}
                      </p>
                    </div>

                    <div className="flex justify-between items-center pt-4 border-t border-slate-800/80 mt-4">
                      <span className="text-[10px] text-slate-500 font-semibold">{historyItem.candidate_count} candidates evaluated</span>
                      <button
                        onClick={() => {
                          setAnalysisResult(historyItem.data);
                          setJobTitle(historyItem.job_title);
                          setJobDescription(historyItem.job_description);
                          setActiveTab('matching');
                        }}
                        className="px-3.5 py-1.5 bg-slate-800 hover:bg-slate-700 rounded-xl text-xs font-semibold text-slate-200 transition-all border border-slate-700/60"
                      >
                        Restore Results
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Tab Content 5: AI Resume Chatbot */}
        {activeTab === 'chatbot' && (
          <div className="space-y-6">
            <div>
              <h2 className="text-3xl font-extrabold text-white tracking-tight">AI Resume Chatbot</h2>
              <p className="text-slate-400 mt-1">Select an indexed candidate profile and ask questions about their background directly.</p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-4 gap-6 items-start">
              {/* Left Selector Panel */}
              <div className="lg:col-span-1 glass-panel p-5 rounded-2xl space-y-4">
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                    Select Candidate Profile
                  </label>
                  {resumes.length === 0 ? (
                    <p className="text-xs text-slate-500 italic">No resumes uploaded yet.</p>
                  ) : (
                    <select
                      value={selectedChatResume}
                      onChange={(e) => {
                        setSelectedChatResume(e.target.value);
                        setGlobalChatHistory([]);
                      }}
                      className="w-full bg-slate-900 border border-slate-700/50 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-indigo-500"
                    >
                      <option value="">-- Choose Candidate --</option>
                      {resumes.map((r, idx) => (
                        <option key={idx} value={r.filename}>
                          {r.filename.replace("resume_", "").replace(".pdf", "").replace(".docx", "").replace("_", " ")}
                        </option>
                      ))}
                    </select>
                  )}
                </div>

                {selectedChatResume && (
                  <div className="p-3.5 bg-indigo-500/5 border border-indigo-500/10 rounded-xl text-xs space-y-2">
                    <h5 className="font-bold text-indigo-400">RAG Chat Active</h5>
                    <p className="text-[10px] text-slate-400 leading-relaxed">
                      Questions will be answered by scanning only the context of **{selectedChatResume}**.
                    </p>
                  </div>
                )}
              </div>

              {/* Right Chat Terminal Panel */}
              <div className="lg:col-span-3 flex flex-col h-[550px] border border-slate-800 rounded-2xl overflow-hidden bg-slate-950/40 backdrop-blur-sm relative">
                {/* Chat header */}
                <div className="px-6 py-4 bg-slate-900/60 border-b border-slate-800/80 flex items-center gap-2">
                  <div className="p-1.5 rounded-lg bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                    <Sparkles className="h-4 w-4" />
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-white">
                      {selectedChatResume 
                        ? `Chatting with: ${selectedChatResume}` 
                        : "Select a candidate to start chat"}
                    </h3>
                    <p className="text-[10px] text-slate-500 font-semibold uppercase tracking-wider">Interactive Assistant</p>
                  </div>
                </div>

                {/* Message display container */}
                <div className="flex-1 p-6 overflow-y-auto space-y-4 font-sans text-xs">
                  {!selectedChatResume ? (
                    <div className="h-full flex flex-col items-center justify-center text-center p-6 space-y-3">
                      <Sparkles className="h-10 w-10 text-indigo-500/40 animate-pulse" />
                      <h5 className="font-bold text-white text-base">Select a Resume to Query</h5>
                      <p className="text-xs text-slate-400 max-w-sm leading-relaxed">
                        Pick a candidate from the dropdown panel on the left to start asking questions about their experiences, skills, and background.
                      </p>
                    </div>
                  ) : globalChatHistory.length === 0 ? (
                    <div className="h-full flex flex-col items-center justify-center text-center p-6 space-y-3">
                      <Sparkles className="h-10 w-10 text-indigo-400 opacity-60 animate-pulse" />
                      <h5 className="font-bold text-white text-sm">Interactive Resume Assistant Ready</h5>
                      <p className="text-[11px] text-slate-400 max-w-xs leading-relaxed">
                        Ask questions like "What are this candidate's main skills?" or "Does this candidate have experience with CI/CD?"
                      </p>
                    </div>
                  ) : (
                    globalChatHistory.map((msg, idx) => (
                      <div
                        key={idx}
                        className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                      >
                        <div className="max-w-[85%]">
                          <div
                            className={`p-3.5 rounded-2xl leading-relaxed ${
                              msg.role === 'user'
                                ? 'bg-indigo-600 text-white rounded-br-none'
                                : 'bg-slate-900 border border-slate-800 text-slate-200 rounded-bl-none whitespace-pre-wrap'
                            }`}
                          >
                            {msg.text}
                          </div>
                          {msg.role === 'assistant' && msg.sources && msg.sources.length > 0 && (
                            <div className="mt-1.5 flex flex-wrap gap-1.5">
                              {msg.sources.map((src, sIdx) => (
                                <span
                                  key={sIdx}
                                  className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-indigo-500/10 border border-indigo-500/20 text-[9px] text-indigo-300 font-medium"
                                  title={src.snippet || ''}
                                >
                                  <FileText className="h-2.5 w-2.5" />
                                  Page {src.page} · {Math.round(src.score * 100)}%
                                </span>
                              ))}
                            </div>
                          )}
                        </div>
                      </div>
                    ))
                  )}
                  {isGlobalChatting && (
                    <div className="flex justify-start">
                      <div className="p-3 rounded-2xl bg-slate-900 border border-slate-800 text-slate-400 rounded-bl-none flex items-center gap-2">
                        <Loader2 className="h-3.5 w-3.5 animate-spin text-indigo-500" />
                        <span>Scanning resume document & generating answer...</span>
                      </div>
                    </div>
                  )}
                </div>

                {/* Form input */}
                <form 
                  onSubmit={handleSendGlobalChatMessage} 
                  className="p-4 bg-slate-900/60 border-t border-slate-800/80 flex gap-3 shrink-0"
                >
                  <input
                    type="text"
                    value={globalChatQuestion}
                    onChange={(e) => setGlobalChatQuestion(e.target.value)}
                    placeholder={selectedChatResume ? "Ask anything about this candidate's resume..." : "Select a resume first..."}
                    className="flex-1 bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500/60"
                    disabled={!selectedChatResume || isGlobalChatting}
                  />
                  <button
                    type="submit"
                    disabled={!selectedChatResume || isGlobalChatting || !globalChatQuestion.trim()}
                    className="px-6 py-3 bg-indigo-600 hover:bg-indigo-550 disabled:bg-slate-800 disabled:text-slate-500 text-white font-semibold rounded-xl text-xs transition-all flex items-center gap-1.5"
                  >
                    Send Question
                  </button>
                </form>
              </div>
            </div>
          </div>
        )}
      </main>

      {/* Candidate Detailed Explanation Modal (Dialog) */}
      {selectedCandidate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm">
          <div className="w-full max-w-3xl glass-panel rounded-2xl overflow-hidden shadow-2xl flex flex-col max-h-[85vh]">
            
            {/* Modal Header */}
            <div className="p-6 bg-slate-900/60 border-b border-slate-800/80 flex justify-between items-center shrink-0">
              <div>
                <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider block">Candidate Analysis Report</span>
                <h3 className="text-lg font-bold text-white">{selectedCandidate.filename}</h3>
              </div>
              <div className="flex items-center gap-4">
                <div className="text-right">
                  <span className="text-[10px] text-slate-500 block uppercase font-semibold">Match score</span>
                  <span className="text-lg font-extrabold text-emerald-400">{selectedCandidate.match_score}%</span>
                </div>
                <button
                  onClick={() => setSelectedCandidate(null)}
                  className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-slate-200 transition-all"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>
            </div>

            {/* Modal Tabs */}
            <div className="flex bg-slate-900/40 border-b border-slate-800/80 px-6 shrink-0">
              <button
                onClick={() => setModalTab('report')}
                className={`py-3 px-4 text-xs font-bold uppercase tracking-wider border-b-2 transition-all cursor-pointer ${
                  modalTab === 'report'
                    ? 'border-indigo-500 text-indigo-400 font-bold'
                    : 'border-transparent text-slate-400 hover:text-slate-200 font-medium'
                }`}
              >
                Analysis Report
              </button>
              <button
                onClick={() => setModalTab('chat')}
                className={`py-3 px-4 text-xs font-bold uppercase tracking-wider border-b-2 transition-all cursor-pointer flex items-center gap-1.5 ${
                  modalTab === 'chat'
                    ? 'border-indigo-500 text-indigo-400 font-bold'
                    : 'border-transparent text-slate-400 hover:text-slate-200 font-medium'
                }`}
              >
                <Sparkles className="h-3.5 w-3.5 text-indigo-400" />
                Resume RAG Chat
              </button>
            </div>

            {/* Modal Body */}
            <div className="p-6 overflow-y-auto space-y-6 flex-1">
              {modalTab === 'report' ? (
                <>
                  {/* Highlight matching chunks from vector DB */}
                  <div className="space-y-2">
                    <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wide">Extracted Semantic Matches</h4>
                    <div className="space-y-2">
                      {selectedCandidate.chunks.slice(0, 2).map((chunk, idx) => (
                        <div key={idx} className="p-3.5 bg-slate-950/50 border border-slate-800 rounded-xl text-xs space-y-1.5 relative overflow-hidden">
                          <div className="flex justify-between items-center text-[9px] text-indigo-400 font-semibold uppercase tracking-wider">
                            <span>Chunk Section {idx + 1} (Page {chunk.page})</span>
                            <span className="px-1.5 py-0.5 rounded bg-indigo-500/10 border border-indigo-500/25">Similarity: {parseInt(chunk.score * 100)}%</span>
                          </div>
                          <p className="text-slate-300 italic font-mono leading-relaxed line-clamp-3">
                            "{chunk.text}"
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* AI Explanation / Gemini details */}
                  <div className="space-y-3 pt-2 border-t border-slate-900">
                    <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wide flex items-center gap-1.5">
                      <Sparkles className="h-4 w-4 text-indigo-400 shrink-0" />
                      Gemini Match Analysis
                    </h4>

                    {isLoadingExplanation ? (
                      <div className="py-12 text-center bg-slate-950/20 rounded-xl border border-slate-800/80 flex flex-col items-center justify-center gap-3">
                        <Loader2 className="h-6 w-6 text-indigo-500 animate-spin" />
                        <p className="text-xs text-slate-400">Consulting Google Gemini AI for candidate strengths and potential gaps...</p>
                      </div>
                    ) : explanationError ? (
                      <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs flex items-center gap-2">
                        <AlertCircle className="h-4 w-4 shrink-0" />
                        <span>{explanationError}</span>
                      </div>
                    ) : (
                      <div className="p-5 bg-slate-950/30 border border-slate-800 rounded-xl text-sm leading-relaxed text-slate-300 whitespace-pre-wrap font-sans prose prose-invert max-w-none">
                        {explanation || (
                          <p className="text-slate-500 italic text-xs">
                            Configure GOOGLE_API_KEY in `.env` to enable real-time Gemini matching evaluations.
                          </p>
                        )}
                      </div>
                    )}
                  </div>
                </>
              ) : (
                /* RAG Chat Mode */
                <div className="flex flex-col h-[400px] border border-slate-800 rounded-xl overflow-hidden bg-slate-950/40 relative">
                  {/* Chat message list */}
                  <div className="flex-1 p-4 overflow-y-auto space-y-4 font-sans text-xs">
                    {chatHistory.length === 0 ? (
                      <div className="h-full flex flex-col items-center justify-center text-center p-6 space-y-2">
                        <Sparkles className="h-8 w-8 text-indigo-400 opacity-60 animate-pulse" />
                        <h5 className="font-bold text-white text-sm">Interactive Resume Assistant</h5>
                        <p className="text-[11px] text-slate-400 max-w-xs leading-relaxed">
                          Ask specific questions about this candidate's resume (e.g. "What databases have they used?" or "Does this candidate know Docker?").
                        </p>
                      </div>
                    ) : (
                      chatHistory.map((msg, idx) => (
                        <div
                          key={idx}
                          className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                        >
                          <div className="max-w-[85%]">
                            <div
                              className={`p-3 rounded-2xl leading-relaxed ${
                                msg.role === 'user'
                                  ? 'bg-indigo-600 text-white rounded-br-none'
                                  : 'bg-slate-900 border border-slate-800 text-slate-200 rounded-bl-none whitespace-pre-wrap'
                              }`}
                            >
                              {msg.text}
                            </div>
                            {msg.role === 'assistant' && msg.sources && msg.sources.length > 0 && (
                              <div className="mt-1 flex flex-wrap gap-1">
                                {msg.sources.map((src, sIdx) => (
                                  <span
                                    key={sIdx}
                                    className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded-md bg-indigo-500/10 border border-indigo-500/20 text-[8px] text-indigo-300 font-medium"
                                    title={src.snippet || ''}
                                  >
                                    <FileText className="h-2 w-2" />
                                    Pg {src.page} · {Math.round(src.score * 100)}%
                                  </span>
                                ))}
                              </div>
                            )}
                          </div>
                        </div>
                      ))
                    )}
                    {isChatting && (
                      <div className="flex justify-start">
                        <div className="p-3 rounded-2xl bg-slate-900 border border-slate-800 text-slate-400 rounded-bl-none flex items-center gap-2">
                          <Loader2 className="h-3.5 w-3.5 animate-spin text-indigo-500" />
                          <span>Searching resume & generating answer...</span>
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Chat input box */}
                  <form onSubmit={handleSendChatMessage} className="p-3 bg-slate-900/60 border-t border-slate-800/80 flex gap-2">
                    <input
                      type="text"
                      value={chatQuestion}
                      onChange={(e) => setChatQuestion(e.target.value)}
                      placeholder="Ask a question about this resume..."
                      className="flex-1 bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500/60"
                      disabled={isChatting}
                    />
                    <button
                      type="submit"
                      disabled={isChatting || !chatQuestion.trim()}
                      className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:bg-slate-800 disabled:text-slate-500 text-white font-semibold rounded-xl text-xs transition-all flex items-center gap-1.5"
                    >
                      Send
                    </button>
                  </form>
                </div>
              )}
            </div>

            {/* Modal Footer */}
            <div className="p-4 bg-slate-950/60 border-t border-slate-800/80 text-right shrink-0">
              <button
                onClick={() => setSelectedCandidate(null)}
                className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 font-semibold rounded-xl text-xs transition-all border border-slate-700/60"
              >
                Close Report
              </button>
            </div>

          </div>
        </div>
      )}

    </div>
  );
}
