// 验收项在 items.js（STEP、items）

const labels = { pending: "待验收", approved: "通过", revise: "需修改", rejected: "不要" };
const views = new Map();
let saved = {};

function makeMedia(asset) {
  const figure = document.createElement("figure");
  if (asset.wide || asset.video) figure.classList.add("wide");
  if (asset.material) figure.classList.add("material");
  if (asset.video) {
    const video = document.createElement("video");
    video.src = asset.video;
    video.poster = asset.poster;
    video.controls = true;
    video.playsInline = true;
    video.preload = "metadata";
    video.setAttribute("aria-label", asset.title);
    figure.append(video);
  } else if (asset.model) {
    figure.classList.add("wide");
    const viewer = document.createElement("model-viewer");
    viewer.src = asset.model;
    viewer.setAttribute("camera-controls", "");
    viewer.setAttribute("auto-rotate", "");
    viewer.setAttribute("shadow-intensity", "0.6");
    viewer.setAttribute("exposure", "1.1");
    viewer.setAttribute("alt", asset.title);
    viewer.style.width = "100%";
    viewer.style.height = "560px";
    viewer.style.background = "#eef0f3";
    figure.append(viewer);
  } else if (asset.page) {
    const link = document.createElement("a");
    link.href = asset.page;
    link.target = "_blank";
    link.rel = "noopener";
    link.className = "primary";
    link.textContent = "打开：" + asset.title;
    figure.append(link);
    return figure;
  } else {
    const link = document.createElement("a");
    link.href = asset.image;
    link.target = "_blank";
    link.rel = "noopener";
    const image = document.createElement("img");
    image.src = asset.image;
    image.alt = asset.title;
    image.loading = "lazy";
    link.append(image);
    figure.append(link);
  }
  const caption = document.createElement("figcaption");
  caption.textContent = asset.title;
  figure.append(caption);
  return figure;
}

function refreshProgress() {
  const counts = { pending: 0, approved: 0, revise: 0, rejected: 0 };
  for (const item of items) {
    const state = saved[item.id]?.status || "pending";
    counts[state] += 1;
    for (const indicator of views.get(item.id)) {
      indicator.textContent = labels[state];
      indicator.dataset.state = state;
    }
  }
  document.querySelector("#progress").textContent = `通过 ${counts.approved} · 需修改 ${counts.revise} · 待验收 ${counts.pending}`;
}

function addItem(item) {
  const part = document.querySelector("#review-item").content.cloneNode(true);
  const section = part.querySelector("section");
  section.id = item.id;
  section.setAttribute("aria-labelledby", `${item.id}-title`);
  const title = part.querySelector("h2");
  title.id = `${item.id}-title`;
  title.textContent = item.name;
  part.querySelector(".description").textContent = item.description;
  part.querySelector(".evidence").append(...item.media.map(makeMedia));
  const link = document.createElement("a");
  link.href = `#${item.id}`;
  const state = document.createElement("span");
  state.className = "nav-state";
  link.append(item.name, state);
  document.querySelector("#sections").append(link);
  views.set(item.id, [part.querySelector(".item-status"), state]);

  const form = part.querySelector("form");
  const choiceBox = part.querySelector(".choices");
  for (const choice of item.choices || []) {
    const fieldset = document.createElement("fieldset");
    fieldset.className = "choice";
    const legend = document.createElement("legend");
    legend.textContent = choice.question;
    fieldset.append(legend);
    const row = document.createElement("div");
    row.className = "decisions";
    for (const option of choice.options) {
      const label = document.createElement("label");
      const input = document.createElement("input");
      input.type = "radio";
      input.name = `choice-${choice.key}`;
      input.value = option;
      input.dataset.key = choice.key;
      const span = document.createElement("span");
      span.textContent = option;
      label.append(input, span);
      row.append(label);
    }
    fieldset.append(row);
    choiceBox.append(fieldset);
  }
  form.setAttribute("aria-label", `${item.name}验收`);
  const entry = saved[item.id];
  if (entry) {
    form.elements.status.value = entry.status;
    form.elements.note.value = entry.note;
    for (const [key, value] of Object.entries(entry.choices || {})) {
      const input = [...form.querySelectorAll(`input[data-key="${key}"]`)].find((el) => el.value === value);
      if (input) input.checked = true;
    }
  }
  const footer = form.querySelector(".save-result");
  form.addEventListener("input", () => { footer.textContent = "有修改待保存"; });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      const choices = {};
      for (const input of form.querySelectorAll("input[data-key]:checked")) choices[input.dataset.key] = input.value;
      const payload = { id: item.id, status: form.elements.status.value, note: form.elements.note.value, choices };
      const request = await fetch("api/review", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
      });
      if (!request.ok) throw new Error("save");
      saved[item.id] = await request.json();
      refreshProgress();
      footer.textContent = "已保存到本机";
    } catch {
      footer.textContent = "保存失败。请确认本地验收服务正在运行后重试。";
    } finally {
      button.disabled = false;
    }
  });
  document.querySelector("#work").append(part);
}

(async () => {
  let connected = false;
  try {
    const response = await fetch("api/review", { cache: "no-store" });
    if (response.ok) {
      const data = await response.json();
      saved = data.items || {};
      connected = true;
    }
  } catch {
    // Evidence remains viewable when opened directly from disk.
  }
  document.querySelector("[data-step-title]").textContent = STEP.title;
  document.querySelector("[data-step-summary]").textContent = STEP.summary;
  items.forEach(addItem);
  refreshProgress();
  if (!connected) {
    const hint = document.createElement("p");
    hint.textContent = "从「启动验收.command」打开网站后即可保存反馈。";
    document.querySelector("#progress").after(hint);
  }
})();
