/**
 * Smart Resume Screener Frontend Application Logic
 */

const API_BASE = '/api';

// Application State
const state = {
  jobs: [],
  resumes: [],
  selectedJobId: null,
  leaderboardData: null,
  activeFilter: 'all',
  searchQuery: '',
  screeningInProgress: false
};

// ============================================================================
// Initialization & Lifecycle
// ============================================================================

document.addEventListener('DOMContentLoaded', async () => {
  setupDragAndDrop();
  await checkHealthAndStatus();
  await refreshAll();
});

async function refreshAll() {
  await Promise.all([
    fetchJobs(),
    fetchResumes()
  ]);
}

async function checkHealthAndStatus() {
  try {
    const res = await fetch(`${API_BASE}/health`);
    const data = await res.json();
    
    const badgeText = document.getElementById('llmStatusText');
    const badge = document.getElementById('llmStatusBadge');
    
    if (data.llm_configured) {
      badgeText.textContent = `Gemini AI (${data.model})`;
      badge.classList.remove('border-slate-700');
      badge.classList.add('border-emerald-500/30', 'bg-emerald-500/10');
    } else {
      badgeText.textContent = `NLP Heuristics (Local)`;
      badge.classList.remove('border-slate-700');
      badge.classList.add('border-indigo-500/30', 'bg-indigo-500/10');
    }
  } catch (err) {
    console.warn('Could not check backend health:', err);
  }
}


// ============================================================================
// Navigation Tabs
// ============================================================================

function switchTab(tabName) {
  const tabs = ['screening', 'resumes', 'jobs'];
  tabs.forEach(t => {
    const el = document.getElementById(`tab-${t}`);
    const btn = document.getElementById(`tabBtn-${t}`);
    if (t === tabName) {
      el.classList.remove('hidden');
      btn.classList.add('active', 'border-brand-500', 'text-brand-400');
      btn.classList.remove('border-transparent', 'text-slate-400');
    } else {
      el.classList.add('hidden');
      btn.classList.remove('active', 'border-brand-500', 'text-brand-400');
      btn.classList.add('border-transparent', 'text-slate-400');
    }
  });

  if (tabName === 'resumes') fetchResumes();
  if (tabName === 'jobs') fetchJobs();
}


// ============================================================================
// Jobs Management
// ============================================================================

async function fetchJobs() {
  try {
    const res = await fetch(`${API_BASE}/jobs`);
    state.jobs = await res.json();
    
    // Update navigation counters
    document.getElementById('navJobCount').textContent = state.jobs.length;
    document.getElementById('jobsCount').textContent = state.jobs.length;

    renderJobSelect();
    renderJobsList();
  } catch (err) {
    showToast('Failed to fetch job postings', 'error');
  }
}

function renderJobSelect() {
  const select = document.getElementById('selectJob');
  const prevVal = select.value;
  select.innerHTML = '<option value="">-- Choose a Job Posting --</option>';

  state.jobs.forEach(job => {
    const opt = document.createElement('option');
    opt.value = job.id;
    opt.textContent = `${job.title} (${job.company || 'Internal'}) - ${job.total_candidates_screened || 0} candidates`;
    select.appendChild(opt);
  });

  if (prevVal && state.jobs.some(j => j.id == prevVal)) {
    select.value = prevVal;
  } else if (state.jobs.length > 0 && !state.selectedJobId) {
    select.value = state.jobs[0].id;
    onJobChanged();
  }
}

function onJobChanged() {
  const select = document.getElementById('selectJob');
  const jobId = parseInt(select.value);
  state.selectedJobId = jobId || null;

  const jobCard = document.getElementById('jobDetailsCard');
  if (!jobId) {
    jobCard.classList.add('hidden');
    renderLeaderboard([]);
    return;
  }

  const job = state.jobs.find(j => j.id === jobId);
  if (job) {
    jobCard.classList.remove('hidden');
    document.getElementById('jobCardTitle').textContent = job.title;
    document.getElementById('jobCardCompany').textContent = job.company || 'Company';
    document.getElementById('jobCardExp').textContent = `Min Exp: ${job.min_years_experience || 0} yrs`;
    document.getElementById('jobCardDesc').textContent = job.description;

    const skillsContainer = document.getElementById('jobCardSkills');
    skillsContainer.innerHTML = '';
    (job.key_skills || []).forEach(skill => {
      const badge = document.createElement('span');
      badge.className = 'px-2 py-0.5 rounded-md text-[11px] font-medium bg-slate-800 text-slate-300 border border-slate-700';
      badge.textContent = skill;
      skillsContainer.appendChild(badge);
    });

    fetchJobLeaderboard(jobId);
  }
}

function renderJobsList() {
  const container = document.getElementById('jobsListContainer');
  container.innerHTML = '';

  if (state.jobs.length === 0) {
    container.innerHTML = `
      <div class="bg-dark-900/60 border border-slate-800 rounded-xl p-8 text-center text-slate-500 text-xs">
        No job descriptions published yet. Fill out the form on the left to create your first role.
      </div>
    `;
    return;
  }

  state.jobs.forEach(job => {
    const card = document.createElement('div');
    card.className = 'bg-dark-900 border border-slate-800 rounded-2xl p-5 hover:border-slate-700 transition-all flex flex-col md:flex-row md:items-center justify-between gap-4';
    card.innerHTML = `
      <div>
        <div class="flex items-center gap-2 flex-wrap">
          <h4 class="text-sm font-bold text-white">${job.title}</h4>
          <span class="text-[11px] px-2 py-0.5 rounded bg-slate-800 text-slate-300">${job.department || 'General'}</span>
          <span class="text-[11px] px-2 py-0.5 rounded bg-brand-500/10 text-brand-300 border border-brand-500/20">${job.min_years_experience || 0}y+ Exp</span>
        </div>
        <p class="text-xs text-slate-400 mt-1.5 line-clamp-2 max-w-xl">${job.description}</p>
        <div class="flex flex-wrap gap-1 mt-2">
          ${(job.key_skills || []).slice(0, 6).map(s => `<span class="px-1.5 py-0.5 rounded text-[10px] bg-slate-950 text-slate-400 border border-slate-800">${s}</span>`).join('')}
        </div>
      </div>
      <div class="flex items-center gap-2 self-end md:self-center">
        <button onclick="selectJobAndScreen(${job.id})" class="px-3 py-1.5 bg-brand-600/20 hover:bg-brand-600/30 text-brand-300 border border-brand-500/30 rounded-xl text-xs font-semibold transition-colors flex items-center gap-1">
          <i class="ph-bold ph-chart-bar"></i>
          <span>View Candidates (${job.total_candidates_screened || 0})</span>
        </button>
        <button onclick="deleteJob(${job.id})" class="p-2 rounded-xl text-slate-500 hover:text-rose-400 hover:bg-rose-500/10 transition-colors" title="Delete Job">
          <i class="ph-bold ph-trash text-base"></i>
        </button>
      </div>
    `;
    container.appendChild(card);
  });
}

function selectJobAndScreen(jobId) {
  state.selectedJobId = jobId;
  switchTab('screening');
  const select = document.getElementById('selectJob');
  select.value = jobId;
  onJobChanged();
}

async function createJobSubmit(event) {
  event.preventDefault();
  const rawSkills = document.getElementById('jobSkills').value;
  const skillsArray = rawSkills.split(',').map(s => s.trim()).filter(Boolean);

  const payload = {
    title: document.getElementById('jobTitle').value.trim(),
    department: document.getElementById('jobDepartment').value.trim() || 'Engineering',
    min_years_experience: parseFloat(document.getElementById('jobMinExp').value) || 0.0,
    key_skills: skillsArray,
    description: document.getElementById('jobDescription').value.trim(),
    requirements: document.getElementById('jobRequirements').value.trim(),
  };

  try {
    const res = await fetch(`${API_BASE}/jobs`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    if (!res.ok) throw new Error('Failed to create job');
    const newJob = await res.json();
    showToast(`Job "${newJob.title}" published successfully!`, 'success');
    document.getElementById('formCreateJob').reset();
    await fetchJobs();
    selectJobAndScreen(newJob.id);
  } catch (err) {
    showToast(err.message, 'error');
  }
}

async function deleteJob(jobId) {
  if (!confirm('Are you sure you want to delete this job and all screening rankings?')) return;
  try {
    const res = await fetch(`${API_BASE}/jobs/${jobId}`, { method: 'DELETE' });
    if (!res.ok) throw new Error('Failed to delete');
    showToast('Job posting deleted', 'info');
    await fetchJobs();
    if (state.selectedJobId === jobId) {
      state.selectedJobId = null;
      document.getElementById('selectJob').value = '';
      onJobChanged();
    }
  } catch (err) {
    showToast(err.message, 'error');
  }
}


// ============================================================================
// Resumes Management & Ingestion
// ============================================================================

async function fetchResumes() {
  try {
    const res = await fetch(`${API_BASE}/resumes`);
    state.resumes = await res.json();
    
    document.getElementById('navResumeCount').textContent = state.resumes.length;
    document.getElementById('parsedResumeCount').textContent = state.resumes.length;
    renderResumesList();
  } catch (err) {
    showToast('Failed to fetch resumes', 'error');
  }
}

function renderResumesList() {
  const container = document.getElementById('resumesContainer');
  container.innerHTML = '';

  if (state.resumes.length === 0) {
    container.innerHTML = `
      <div class="bg-dark-900/60 border border-slate-800 rounded-xl p-8 text-center text-slate-500 text-xs">
        No resumes ingested yet. Upload PDF files or paste text on the left.
      </div>
    `;
    return;
  }

  state.resumes.forEach(r => {
    const card = document.createElement('div');
    card.className = 'bg-dark-900 border border-slate-800 rounded-2xl p-4 hover:border-slate-700 transition-all';
    card.innerHTML = `
      <div class="flex items-start justify-between gap-4">
        <div class="flex items-center gap-3">
          <div class="w-10 h-10 rounded-xl bg-brand-500/10 text-brand-400 flex items-center justify-center font-bold text-sm">
            ${(r.candidate_name || 'C').charAt(0)}
          </div>
          <div>
            <h4 class="text-sm font-bold text-white">${r.candidate_name || 'Candidate'}</h4>
            <div class="flex items-center gap-2 text-[11px] text-slate-400 mt-0.5">
              <span>${r.email || 'No email'}</span>
              <span>•</span>
              <span class="text-brand-400 font-semibold">${r.total_experience_years || 0} yrs exp</span>
              <span>•</span>
              <span class="uppercase">${r.file_type}</span>
            </div>
          </div>
        </div>
        <button onclick="deleteResume(${r.id})" class="p-1.5 text-slate-500 hover:text-rose-400 rounded-lg hover:bg-rose-500/10 transition-colors" title="Delete Resume">
          <i class="ph-bold ph-trash text-sm"></i>
        </button>
      </div>

      <p class="text-xs text-slate-300 mt-2.5 line-clamp-2">${r.summary || 'Summary not available.'}</p>

      <div class="flex flex-wrap gap-1 mt-3">
        ${(r.technical_skills || []).slice(0, 8).map(s => `<span class="px-2 py-0.5 rounded text-[10px] font-medium bg-slate-950 text-slate-300 border border-slate-800">${s}</span>`).join('')}
        ${(r.technical_skills || []).length > 8 ? `<span class="text-[10px] text-slate-500 px-1 py-0.5">+${(r.technical_skills || []).length - 8} more</span>` : ''}
      </div>
    `;
    container.appendChild(card);
  });
}

function setupDragAndDrop() {
  const dropZone = document.getElementById('dropZone');
  if (!dropZone) return;

  ['dragenter', 'dragover'].forEach(eventName => {
    dropZone.addEventListener(eventName, (e) => {
      e.preventDefault();
      e.stopPropagation();
      dropZone.classList.add('border-brand-500', 'bg-brand-500/5');
    }, false);
  });

  ['dragleave', 'drop'].forEach(eventName => {
    dropZone.addEventListener(eventName, (e) => {
      e.preventDefault();
      e.stopPropagation();
      dropZone.classList.remove('border-brand-500', 'bg-brand-500/5');
    }, false);
  });

  dropZone.addEventListener('drop', (e) => {
    const dt = e.dataTransfer;
    const files = dt.files;
    uploadFiles(files);
  });

  dropZone.addEventListener('click', () => {
    document.getElementById('fileInput').click();
  });
}

function handleFileSelect(event) {
  const files = event.target.files;
  if (files.length > 0) {
    uploadFiles(files);
  }
}

async function uploadFiles(files) {
  if (!files || files.length === 0) return;

  const formData = new FormData();
  for (let i = 0; i < files.length; i++) {
    formData.append('files', files[i]);
  }

  showToast(`Parsing & extracting ${files.length} resume(s)...`, 'info');

  try {
    const res = await fetch(`${API_BASE}/resumes/upload`, {
      method: 'POST',
      body: formData
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Upload failed');
    }

    const data = await res.json();
    showToast(data.message, 'success');
    await fetchResumes();
    if (state.selectedJobId) {
      await runScreening();
    }
  } catch (err) {
    showToast(`Upload Error: ${err.message}`, 'error');
  }
}

async function submitRawResume() {
  const name = document.getElementById('pasteCandidateName').value.trim() || 'Candidate';
  const rawText = document.getElementById('pasteRawText').value.trim();

  if (!rawText) {
    showToast('Please paste some resume text first', 'warning');
    return;
  }

  showToast('Extracting structured candidate data...', 'info');

  const formData = new FormData();
  formData.append('candidate_name', name);
  formData.append('filename', `${name.toLowerCase().replace(/\s+/g, '_')}_resume.txt`);
  formData.append('raw_text', rawText);

  try {
    const res = await fetch(`${API_BASE}/resumes/raw-text`, {
      method: 'POST',
      body: formData
    });

    if (!res.ok) throw new Error('Failed to ingest text resume');
    const data = await res.json();
    showToast(`Successfully extracted profile for ${data.candidate_name}`, 'success');
    document.getElementById('pasteCandidateName').value = '';
    document.getElementById('pasteRawText').value = '';
    await fetchResumes();
    if (state.selectedJobId) {
      await runScreening();
    }
  } catch (err) {
    showToast(err.message, 'error');
  }
}

async function deleteResume(resumeId) {
  if (!confirm('Are you sure you want to delete this resume?')) return;
  try {
    const res = await fetch(`${API_BASE}/resumes/${resumeId}`, { method: 'DELETE' });
    if (!res.ok) throw new Error('Failed to delete resume');
    showToast('Resume removed', 'info');
    await fetchResumes();
    if (state.selectedJobId) {
      await fetchJobLeaderboard(state.selectedJobId);
    }
  } catch (err) {
    showToast(err.message, 'error');
  }
}


// ============================================================================
// Candidate Screening & Leaderboard
// ============================================================================

async function runScreening() {
  if (!state.selectedJobId) {
    showToast('Please select a target job posting first', 'warning');
    return;
  }
  if (state.resumes.length === 0) {
    showToast('Please upload at least one resume or load sample data', 'warning');
    return;
  }

  const btn = document.getElementById('btnRunScreening');
  btn.disabled = true;
  btn.innerHTML = `<i class="ph-bold ph-spinner animate-spin text-lg"></i> <span>Evaluating Profiles...</span>`;

  showToast('Running AI semantic matching & fit scoring...', 'info');

  try {
    const res = await fetch(`${API_BASE}/screen`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ job_id: state.selectedJobId })
    });

    if (!res.ok) throw new Error('Screening evaluation failed');
    const results = await res.json();
    showToast(`Screened ${results.length} candidate(s) successfully!`, 'success');
    await fetchJobLeaderboard(state.selectedJobId);
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.innerHTML = `<i class="ph-bold ph-sparkle text-lg"></i> <span>Screen Candidates</span>`;
  }
}

async function fetchJobLeaderboard(jobId) {
  try {
    const res = await fetch(`${API_BASE}/screen/job/${jobId}`);
    if (!res.ok) throw new Error('Failed to fetch leaderboard');
    state.leaderboardData = await res.json();
    
    // Update counter chips
    const all = state.leaderboardData.results || [];
    document.getElementById('countAll').textContent = all.length;
    document.getElementById('countShortlisted').textContent = state.leaderboardData.shortlisted_count || 0;

    applyFiltersAndRender();
  } catch (err) {
    showToast('Failed to load candidate rankings', 'error');
  }
}

function filterLeaderboard(filter) {
  state.activeFilter = filter;
  ['all', 'shortlisted', 'strong', 'moderate', 'low'].forEach(f => {
    const btn = document.getElementById(`filterBtn-${f}`);
    if (btn) {
      if (f === filter) {
        btn.classList.add('active', 'bg-brand-600', 'text-white');
        btn.classList.remove('text-slate-400');
      } else {
        btn.classList.remove('active', 'bg-brand-600', 'text-white');
        btn.classList.add('text-slate-400');
      }
    }
  });
  applyFiltersAndRender();
}

function searchCandidates() {
  state.searchQuery = document.getElementById('inputSearchCandidate').value.toLowerCase().trim();
  applyFiltersAndRender();
}

function applyFiltersAndRender() {
  if (!state.leaderboardData) {
    renderLeaderboard([]);
    return;
  }

  let list = state.leaderboardData.results || [];

  // Apply fit filter
  if (state.activeFilter === 'shortlisted') {
    list = list.filter(r => r.is_shortlisted);
  } else if (state.activeFilter === 'strong') {
    list = list.filter(r => r.overall_score >= 8.0);
  } else if (state.activeFilter === 'moderate') {
    list = list.filter(r => r.overall_score >= 5.0 && r.overall_score < 8.0);
  } else if (state.activeFilter === 'low') {
    list = list.filter(r => r.overall_score < 5.0);
  }

  // Apply search query
  if (state.searchQuery) {
    list = list.filter(r => {
      const name = (r.candidate_name || '').toLowerCase();
      const just = (r.justification || '').toLowerCase();
      const skills = (r.matched_skills || []).join(' ').toLowerCase();
      return name.includes(state.searchQuery) || just.includes(state.searchQuery) || skills.includes(state.searchQuery);
    });
  }

  renderLeaderboard(list);
}

function renderLeaderboard(candidates) {
  const container = document.getElementById('leaderboardList');
  container.innerHTML = '';

  if (!state.selectedJobId) {
    container.innerHTML = `
      <div class="bg-dark-900/60 border border-slate-800 rounded-2xl p-12 text-center">
        <i class="ph-bold ph-briefcase text-3xl text-slate-500 mb-3"></i>
        <h3 class="text-base font-semibold text-slate-300">Select a Job Posting</h3>
        <p class="text-xs text-slate-500 mt-1">Choose a target job from the dropdown above to view ranked candidates.</p>
      </div>
    `;
    return;
  }

  if (candidates.length === 0) {
    container.innerHTML = `
      <div class="bg-dark-900/60 border border-slate-800 rounded-2xl p-12 text-center">
        <i class="ph-bold ph-user-focus text-3xl text-slate-500 mb-3"></i>
        <h3 class="text-base font-semibold text-slate-300">No Candidates Found</h3>
        <p class="text-xs text-slate-500 mt-1 mb-4">No candidate profiles match the current filter criteria or have been screened for this role.</p>
        <button onclick="runScreening()" class="px-4 py-2 rounded-xl bg-brand-600 hover:bg-brand-500 text-white text-xs font-semibold">
          Screen All Candidates Now
        </button>
      </div>
    `;
    return;
  }

  candidates.forEach((cand, idx) => {
    const score = cand.overall_score.toFixed(1);
    let scoreClass = 'score-low';
    let badgeClass = 'badge-low';
    let tierText = cand.fit_tier;

    if (cand.overall_score >= 8.0) {
      scoreClass = 'score-strong';
      badgeClass = 'badge-strong';
    } else if (cand.overall_score >= 5.0) {
      scoreClass = 'score-moderate';
      badgeClass = 'badge-moderate';
    }

    const card = document.createElement('div');
    card.className = 'bg-dark-900 border border-slate-800 rounded-2xl p-5 hover:border-slate-700 transition-all shadow-md flex flex-col lg:flex-row lg:items-center justify-between gap-5';
    
    card.innerHTML = `
      <div class="flex items-start sm:items-center gap-4 flex-1">
        <!-- Score Circle -->
        <div class="w-16 h-16 rounded-2xl flex flex-col items-center justify-center font-black text-xl border flex-shrink-0 ${scoreClass}">
          <span>${score}</span>
          <span class="text-[9px] font-bold uppercase opacity-75">/ 10</span>
        </div>

        <!-- Candidate Info -->
        <div class="space-y-1.5 flex-1 min-w-0">
          <div class="flex items-center gap-2.5 flex-wrap">
            <span class="text-xs font-bold text-slate-500">#${idx + 1}</span>
            <h4 class="text-base font-bold text-white truncate">${cand.candidate_name || 'Candidate'}</h4>
            <span class="text-xs px-2.5 py-0.5 rounded-full font-bold uppercase tracking-wider ${badgeClass}">${tierText}</span>
            ${cand.is_shortlisted ? '<span class="text-[10px] px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 font-bold uppercase flex items-center gap-1"><i class="ph-bold ph-check"></i> Shortlisted</span>' : ''}
          </div>

          <div class="flex items-center gap-3 text-xs text-slate-400 flex-wrap">
            ${cand.email ? `<span class="flex items-center gap-1"><i class="ph-bold ph-envelope"></i> ${cand.email}</span>` : ''}
            <span>•</span>
            <span>Total Exp: <strong class="text-brand-300 font-semibold">${cand.resume ? cand.resume.total_experience_years : '—'} yrs</strong></span>
            <span>•</span>
            <span>Skill Match: <strong class="text-slate-200">${cand.skill_match_score.toFixed(1)}/10</strong></span>
            <span>•</span>
            <span>Exp Match: <strong class="text-slate-200">${cand.experience_match_score.toFixed(1)}/10</strong></span>
          </div>

          <!-- Executive Justification Snippet -->
          <p class="text-xs text-slate-300 line-clamp-2 mt-1 leading-relaxed">${cand.justification}</p>

          <!-- Matched & Missing Skills Pills -->
          <div class="flex flex-wrap gap-1 pt-1.5">
            ${(cand.matched_skills || []).slice(0, 5).map(s => `<span class="px-2 py-0.5 rounded text-[10px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">${s}</span>`).join('')}
            ${(cand.missing_skills || []).slice(0, 3).map(s => `<span class="px-2 py-0.5 rounded text-[10px] font-semibold bg-rose-500/10 text-rose-400 border border-rose-500/20">Missing: ${s}</span>`).join('')}
          </div>
        </div>
      </div>

      <!-- Action Button -->
      <div class="flex items-center gap-2 self-end lg:self-center">
        <button onclick="openDeepDiveModal(${JSON.stringify(cand).replace(/"/g, '&quot;')})" class="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 text-xs font-bold transition-all flex items-center gap-1.5 whitespace-nowrap shadow-sm hover:text-white">
          <i class="ph-bold ph-chart-polar text-sm text-brand-400"></i>
          <span>Deep Dive Analysis</span>
        </button>
      </div>
    `;

    container.appendChild(card);
  });
}


// ============================================================================
// Deep Dive Candidate Modal
// ============================================================================

function openDeepDiveModal(cand) {
  const modal = document.getElementById('deepDiveModal');
  modal.classList.remove('hidden');

  // Candidate Name & Contact
  document.getElementById('modalCandidateName').textContent = cand.candidate_name || 'Candidate';
  const expYears = cand.resume ? `${cand.resume.total_experience_years} yrs exp` : '';
  document.getElementById('modalCandidateContact').textContent = `${cand.email || 'Email unlisted'} • ${expYears} • Screened on ${new Date(cand.screened_at).toLocaleDateString()}`;

  // Score Circle & Badge
  const scoreVal = cand.overall_score.toFixed(1);
  document.getElementById('modalScoreValue').textContent = scoreVal;
  
  const scoreCircle = document.getElementById('modalScoreCircle');
  const fitBadge = document.getElementById('modalFitBadge');
  
  scoreCircle.className = 'w-16 h-16 rounded-2xl flex flex-col items-center justify-center font-black text-2xl border';
  if (cand.overall_score >= 8.0) {
    scoreCircle.classList.add('score-strong');
    fitBadge.className = 'px-2.5 py-0.5 rounded-full text-xs font-bold uppercase tracking-wider badge-strong';
    fitBadge.textContent = 'Strong Fit / Shortlisted';
  } else if (cand.overall_score >= 5.0) {
    scoreCircle.classList.add('score-moderate');
    fitBadge.className = 'px-2.5 py-0.5 rounded-full text-xs font-bold uppercase tracking-wider badge-moderate';
    fitBadge.textContent = 'Moderate Contender';
  } else {
    scoreCircle.classList.add('score-low');
    fitBadge.className = 'px-2.5 py-0.5 rounded-full text-xs font-bold uppercase tracking-wider badge-low';
    fitBadge.textContent = 'Low Fit / Gaps Identified';
  }

  // Dimension Bars
  document.getElementById('modalSkillScore').textContent = `${cand.skill_match_score.toFixed(1)} / 10`;
  document.getElementById('modalSkillBar').style.width = `${(cand.skill_match_score / 10) * 100}%`;

  document.getElementById('modalExpScore').textContent = `${cand.experience_match_score.toFixed(1)} / 10`;
  document.getElementById('modalExpBar').style.width = `${(cand.experience_match_score / 10) * 100}%`;

  // Justification
  document.getElementById('modalJustification').textContent = cand.justification;

  // Strengths
  const strengthsList = document.getElementById('modalStrengthsList');
  strengthsList.innerHTML = '';
  (cand.strengths || []).forEach(s => {
    const li = document.createElement('li');
    li.className = 'flex items-start gap-2';
    li.innerHTML = `<i class="ph-bold ph-check text-emerald-400 mt-0.5"></i> <span>${s}</span>`;
    strengthsList.appendChild(li);
  });

  // Gaps
  const gapsList = document.getElementById('modalGapsList');
  gapsList.innerHTML = '';
  (cand.gaps || []).forEach(g => {
    const li = document.createElement('li');
    li.className = 'flex items-start gap-2';
    li.innerHTML = `<i class="ph-bold ph-warning text-rose-400 mt-0.5"></i> <span>${g}</span>`;
    gapsList.appendChild(li);
  });

  // Interview Questions
  const qList = document.getElementById('modalQuestionsList');
  qList.innerHTML = '';
  (cand.suggested_interview_questions || []).forEach((q, idx) => {
    const card = document.createElement('div');
    card.className = 'p-3 bg-dark-900 border border-slate-800 rounded-xl text-xs text-slate-300 flex items-start gap-2.5';
    card.innerHTML = `
      <span class="w-5 h-5 rounded-full bg-indigo-500/20 text-indigo-300 font-bold flex items-center justify-center flex-shrink-0 text-[10px]">Q${idx + 1}</span>
      <span class="leading-relaxed">${q}</span>
    `;
    qList.appendChild(card);
  });

  // Skills Pills
  const matchedContainer = document.getElementById('modalMatchedSkillsPills');
  matchedContainer.innerHTML = '';
  (cand.matched_skills || []).forEach(s => {
    const pill = document.createElement('span');
    pill.className = 'px-2 py-0.5 rounded text-xs font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20';
    pill.textContent = s;
    matchedContainer.appendChild(pill);
  });

  const missingContainer = document.getElementById('modalMissingSkillsPills');
  missingContainer.innerHTML = '';
  (cand.missing_skills || []).forEach(s => {
    const pill = document.createElement('span');
    pill.className = 'px-2 py-0.5 rounded text-xs font-semibold bg-rose-500/10 text-rose-400 border border-rose-500/20';
    pill.textContent = s;
    missingContainer.appendChild(pill);
  });
}

function closeModal() {
  document.getElementById('deepDiveModal').classList.add('hidden');
}


// ============================================================================
// Exports & Sample Data
// ============================================================================

function exportData(format) {
  if (!state.selectedJobId) {
    showToast('Please select a job description to export', 'warning');
    return;
  }
  window.open(`${API_BASE}/export/${state.selectedJobId}/${format}`, '_blank');
}

async function seedSampleData() {
  const btn = document.getElementById('btnSeedSample');
  btn.disabled = true;
  btn.innerHTML = `<i class="ph-bold ph-spinner animate-spin"></i> Loading...`;
  
  showToast('Populating sample jobs, resumes, and screening results...', 'info');

  try {
    const res = await fetch(`${API_BASE}/seed-samples`, { method: 'POST' });
    if (!res.ok) throw new Error('Failed to seed sample data');
    const data = await res.json();
    showToast(data.message || 'Sample data loaded successfully!', 'success');
    await refreshAll();
    if (state.jobs.length > 0) {
      document.getElementById('selectJob').value = state.jobs[0].id;
      onJobChanged();
    }
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.innerHTML = `<i class="ph-bold ph-magic-wand text-sm"></i> <span>Load Sample Data</span>`;
  }
}


// ============================================================================
// API Key Settings Modal
// ============================================================================

function openApiKeyModal() {
  document.getElementById('apiKeyModal').classList.remove('hidden');
}

function closeApiKeyModal() {
  document.getElementById('apiKeyModal').classList.add('hidden');
}

async function saveApiKey() {
  const keyInput = document.getElementById('inputApiKey');
  const apiKey = keyInput.value.trim();

  try {
    const res = await fetch(`${API_BASE}/settings/api-key`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ api_key: apiKey })
    });

    const data = await res.json();
    showToast(data.message, data.llm_configured ? 'success' : 'info');
    closeApiKeyModal();
    await checkHealthAndStatus();
  } catch (err) {
    showToast('Failed to save API key', 'error');
  }
}


// ============================================================================
// Toast Notification Utility
// ============================================================================

function showToast(message, type = 'info') {
  const hub = document.getElementById('toastHub');
  const toast = document.createElement('div');
  
  let bg = 'bg-slate-800 border-slate-700 text-slate-200';
  let icon = 'ph-info';
  
  if (type === 'success') {
    bg = 'bg-emerald-950/90 border-emerald-500/30 text-emerald-200';
    icon = 'ph-check-circle';
  } else if (type === 'error') {
    bg = 'bg-rose-950/90 border-rose-500/30 text-rose-200';
    icon = 'ph-x-circle';
  } else if (type === 'warning') {
    bg = 'bg-amber-950/90 border-amber-500/30 text-amber-200';
    icon = 'ph-warning';
  }

  toast.className = `flex items-center gap-2.5 px-4 py-3 rounded-2xl border text-xs font-semibold shadow-2xl backdrop-blur-md animate-fade-in pointer-events-auto ${bg}`;
  toast.innerHTML = `
    <i class="ph-bold ${icon} text-base flex-shrink-0"></i>
    <span>${message}</span>
  `;

  hub.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateY(10px)';
    toast.style.transition = 'all 0.3s ease';
    setTimeout(() => toast.remove(), 300);
  }, 4000);
}
