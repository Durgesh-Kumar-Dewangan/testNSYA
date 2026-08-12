import { getJob } from "./api.js";
import { mergeSubjects, setJobDone, getState } from "./store.js";

/**
 * Keeps the local store in sync with the backend job while it is still
 * running, so subject/unit/topic names and generation status update live on
 * whatever screen the learner happens to be on. Call this once per screen
 * and invoke the returned function on cleanup.
 */
export function useJobSync(intervalMs = 2000) {
  let alive = true;
  let timer = null;

  const tick = async () => {
    const { jobId, jobDone } = getState();
    if (!jobId || jobDone) return;
    try {
      const job = await getJob(jobId);
      if (!alive) return;
      if (job.subjects?.length) mergeSubjects(job.subjects);
      if (job.status === "done" || job.status === "error") {
        setJobDone(true);
        return;
      }
    } catch {
      /* transient — keep polling */
    }
    if (alive) timer = setTimeout(tick, intervalMs);
  };

  tick();

  return () => {
    alive = false;
    clearTimeout(timer);
  };
}
