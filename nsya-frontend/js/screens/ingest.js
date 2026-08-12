import { renderShell } from "../shell.js";
import { Icon } from "../icons.js";
import { el } from "../utils.js";
import { setPendingFile } from "../store.js";
import { navigate } from "../router.js";

export function renderIngest(root) {
  document.title = "NSYA.AI — Turn any syllabus into a learning path";

  const page = renderShell(root, { active: "upload", center: true, width: "md" });

  function accept(file) {
    if (!file) return;
    setPendingFile(file);
    navigate("/uploading");
  }

  const input = el("input", {
    type: "file",
    accept: ".pdf,.doc,.docx,.txt,.png,.jpg",
    class: "hidden",
    onchange: (e) => accept(e.target.files?.[0]),
  });

  const dropzone = el(
    "div",
    {
      class: "ingest__dropzone",
      ondragover: (e) => {
        e.preventDefault();
        dropzone.classList.add("is-over");
      },
      ondragleave: () => dropzone.classList.remove("is-over"),
      ondrop: (e) => {
        e.preventDefault();
        dropzone.classList.remove("is-over");
        accept(e.dataTransfer.files?.[0]);
      },
    },
    [
      el("div", { class: "ingest__ring-outer nsya-ring-outer" }),
      el("div", { class: "ingest__ring-inner nsya-ring-inner" }),
      el("div", { class: "ingest__ring-pulse nsya-pulse-ring" }),
      el(
        "button",
        { type: "button", class: "ingest__button", onclick: () => input.click() },
        [
          el("span", { html: Icon.uploadCloud("", 44) }),
          el("span", {}, "Drop or choose your syllabus"),
        ],
      ),
      input,
    ],
  );

  const copy = el("div", { class: "ingest__copy nsya-rise" }, [
    el("h1", {}, "Ingest your syllabus"),
    el(
      "p",
      {},
      "PDF, DOCX, TXT or a photo of the page. Your file is sent to your own processing backend, which returns the subjects, units and topics.",
    ),
    el("p", { class: "ingest__badge" }, [
      el("span", { html: Icon.fileText("", 14) }),
      "Nothing is sent until you confirm the upload",
    ]),
  ]);

  const wrap = el("div", { class: "ingest" }, [dropzone, copy]);
  page.appendChild(wrap);
}
