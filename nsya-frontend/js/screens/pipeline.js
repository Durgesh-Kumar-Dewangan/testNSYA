import { renderShell, backButton } from "../shell.js";
import { Icon } from "../icons.js";
import { el, clear } from "../utils.js";
import { getState, subscribe, findSubject, findUnit } from "../store.js";
import { useJobSync } from "../job-sync.js";
import { navigate } from "../router.js";

export function renderPipeline(root, { subjectId, unitId }) {
  document.title = "Topic pipeline — NSYA.AI";

  if (getState().subjects.length === 0) {
    navigate("/");
    return;
  }
  const subject0 = findSubject(getState().subjects, subjectId);
  const unit0 = findUnit(subject0, unitId);
  if (!subject0 || !unit0) {
    navigate("/graph");
    return;
  }

  const page = renderShell(root, {
    subjectId,
    unitId,
    active: "topics",
    width: "md",
    title: `Unit ${unit0.number} · ${unit0.name}`,
    subtitle: subtitleFor(unit0.topics),
    back: backButton("Units", () => navigate(`/arc/${subjectId}`)),
  });

  const listWrap = el("div", { class: "pipeline" }, [
    el("span", { class: "pipeline__spine" }),
    el("ul", { class: "pipeline__list" }),
  ]);
  page.appendChild(listWrap);
  const list = listWrap.querySelector(".pipeline__list");

  function subtitleFor(topics) {
    const doneCount = topics.filter((t) => t.completed).length;
    const generating = topics.filter((t) => t.status && t.status !== "ready").length;
    return generating
      ? `${doneCount} of ${topics.length} completed · ${generating} still generating`
      : `${doneCount} of ${topics.length} topics completed`;
  }

  function draw() {
    const subject = findSubject(getState().subjects, subjectId);
    const unit = findUnit(subject, unitId);
    if (!subject || !unit) return;

    page.querySelector(".page__title").textContent = `Unit ${unit.number} · ${unit.name}`;
    page.querySelector(".page__subtitle").textContent = subtitleFor(unit.topics);

    clear(list);
    unit.topics.forEach((t, i) => {
      const pending = t.status !== undefined && t.status !== "ready";
      const item = el("li", { class: "nsya-rise", style: `animation-delay:${i * 70}ms` }, [
        el(
          "button",
          {
            type: "button",
            class: "pipeline__item",
            onclick: () => navigate(`/learn/${subject.id}/${unit.id}/${t.id}`),
          },
          [
            el("span", { class: `pipeline__node ${t.completed ? "is-complete" : ""}` }, [
              t.completed
                ? el("span", { html: Icon.check("", 16) })
                : pending
                  ? el("span", { html: Icon.loader2("", 16) })
                  : el("span", { class: "tabular-nums" }, String(i + 1)),
            ]),
            el("span", { class: `pipeline__label ${t.completed ? "is-complete" : ""}` }, [
              el("span", { class: "truncate" }, t.name),
              t.accuracy !== null
                ? el("span", { class: "pipeline__accuracy tabular-nums" }, `${t.accuracy}%`)
                : pending
                  ? el("span", { class: "pipeline__status" }, t.status)
                  : null,
            ]),
          ],
        ),
      ]);
      list.appendChild(item);
    });

    if (unit.topics.length === 0) {
      list.appendChild(el("p", { class: "pipeline__empty" }, "This unit has no topics yet."));
    }
  }

  draw();
  const unsub = subscribe(draw);
  const stopSync = useJobSync();

  return () => {
    unsub();
    stopSync();
  };
}
