/**
 * Local app state — a plain pub/sub store (vanilla port of lib/nsya.ts's
 * useSyncExternalStore-based store). Persists to localStorage so a refresh
 * doesn't lose progress.
 */

const KEY = "nsya.state.v1";

const initial = {
  fileName: null,
  fileSize: 0,
  jobId: null,
  jobDone: false,
  subjects: [],
};

let state = { ...initial };
let pendingFile = null;
const listeners = new Set();

function emit() {
  listeners.forEach((l) => l(state));
}

function persist() {
  try {
    localStorage.setItem(KEY, JSON.stringify(state));
  } catch {
    /* ignore */
  }
}

function hydrate() {
  try {
    const raw = localStorage.getItem(KEY);
    if (raw) state = { ...initial, ...JSON.parse(raw) };
  } catch {
    /* ignore */
  }
}
hydrate();

export function getState() {
  return state;
}

/** Subscribe to store changes. Returns an unsubscribe function. */
export function subscribe(cb) {
  listeners.add(cb);
  return () => listeners.delete(cb);
}

/** The raw File chosen on the ingest screen, held in memory until uploaded. */
export function setPendingFile(file) {
  pendingFile = file;
  state = { ...state, fileName: file.name, fileSize: file.size, jobId: null, jobDone: false };
  persist();
  emit();
}
export function getPendingFile() {
  return pendingFile;
}

export function setJobId(jobId) {
  state = { ...state, jobId, jobDone: false };
  persist();
  emit();
}

export function setJobDone(done) {
  state = { ...state, jobDone: done };
  persist();
  emit();
}

export function setSubjects(subjects) {
  state = { ...state, subjects };
  persist();
  emit();
}

/**
 * Merge a fresh snapshot from the backend into the store. Names always take
 * the backend value so titles update live as the extractor refines them,
 * while local learner progress (completed, accuracy) and already-fetched
 * blocks are preserved.
 */
export function mergeSubjects(incoming) {
  const prev = state.subjects;
  const merged = incoming.map((s) => {
    const oldS = prev.find((p) => p.id === s.id);
    return {
      ...s,
      units: s.units.map((u) => {
        const oldU = oldS?.units.find((p) => p.id === u.id);
        return {
          ...u,
          topics: u.topics.map((t) => {
            const oldT = oldU?.topics.find((p) => p.id === t.id);
            return {
              ...t,
              blocks: t.blocks?.length ? t.blocks : oldT?.blocks ?? [],
              completed: oldT?.completed || t.completed,
              accuracy: oldT?.accuracy ?? t.accuracy ?? null,
            };
          }),
        };
      }),
    };
  });
  state = { ...state, subjects: merged };
  persist();
  emit();
}

export function setTopicBlocks(topicId, blocks) {
  state = {
    ...state,
    subjects: state.subjects.map((s) => ({
      ...s,
      units: s.units.map((u) => ({
        ...u,
        topics: u.topics.map((t) => (t.id === topicId ? { ...t, blocks, status: "ready" } : t)),
      })),
    })),
  };
  persist();
  emit();
}

export function completeTopic(topicId, accuracy) {
  state = {
    ...state,
    subjects: state.subjects.map((s) => ({
      ...s,
      units: s.units.map((u) => ({
        ...u,
        topics: u.topics.map((t) => (t.id === topicId ? { ...t, completed: true, accuracy } : t)),
      })),
    })),
  };
  persist();
  emit();
}

export function reset() {
  state = { ...initial };
  pendingFile = null;
  persist();
  emit();
}

export function findSubject(subjects, id) {
  return subjects.find((s) => s.id === id) ?? null;
}
export function findUnit(subject, id) {
  return subject?.units.find((u) => u.id === id) ?? null;
}
export function findTopic(unit, id) {
  return unit?.topics.find((t) => t.id === id) ?? null;
}
