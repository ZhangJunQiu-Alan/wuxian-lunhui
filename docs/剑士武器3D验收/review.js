const items = [
  {
    id: "muramasa", name: "村正",
    description: "新设计「蜈蚣」：\n· 刀镡是一条盘成圈的蜈蚣，腿之间镂空（用设定图左下的正面特写）；柄头是蜈蚣头，挂铁环和红绳；黑皮缠柄，缝里露红鲛皮。\n· 刀身暗色，刃口一排红色刃文。\n· 鞘：暗红木纹，铁鞘口，交叉缠黑绳；鞘尾是一节节的蜈蚣尾，带两根尾须。\n· 挂法：刀拿右手，空鞘插左腰。",
    media: [
      { title: "村正 · 设定图（已通过）", image: "media/muramasa_设定图.webp", wide: true },
      { title: "村正 · 3D 模型（上：侧视；下：整体和近景）", image: "media/muramasa_模型.webp", wide: true },
      { title: "村正 · 游戏里（左正面、中背面、右握刀的手）", image: "media/muramasa_身上.webp", wide: true },
    ],
  },
  {
    id: "monohoshizao", name: "物干竿",
    description: "三尺长刀（刃长 91 cm）。\n· 靛蓝卷柄，白鲛皮；铁镡上刻水波和梅枝（用正面特写）。\n· 深褐木鞘，两道蓝色绳结和穗子；柄头、鞘尾刻梅花。\n· 挂法：刀拿右手，空鞘斜背在背上。",
    media: [
      { title: "物干竿 · 设定图（已通过）", image: "media/monohoshizao_设定图.webp", wide: true },
      { title: "物干竿 · 3D 模型（上：侧视；下：整体和近景）", image: "media/monohoshizao_模型.webp", wide: true },
      { title: "物干竿 · 游戏里（左正面、中背面、右握刀的手）", image: "media/monohoshizao_身上.webp", wide: true },
    ],
  },
  {
    id: "duanshui", name: "断水",
    description: "越王勾践剑的形制：青铜剑身满布黑色菱格纹，两侧刃先收腰再放宽。\n· 剑格嵌绿松石和青金石（用特写）；剑首一圈套一圈的同心圆，正对剑首看也是同心圆。\n· 黑漆鞘，裂纹质感，中间一道绿松石箍，鞘口、鞘尾青铜饰。\n· 挂法：剑拿右手，空鞘插左腰。",
    media: [
      { title: "断水 · 设定图（已通过）", image: "media/duanshui_设定图.webp", wide: true },
      { title: "断水 · 3D 模型（上：侧视；下：整体和近景）", image: "media/duanshui_模型.webp", wide: true },
      { title: "断水 · 游戏里（左正面、中背面、右握刀的手）", image: "media/duanshui_身上.webp", wide: true },
    ],
  },
  {
    id: "higekiri", name: "髭切",
    description: "平安太刀，腰反，刀身往刀尖收窄。\n· 毛拔形镂空银柄（镂空窗是黑的，用柄部特写），金兜金带吊环；金色葵形镡（用正面特写）。\n· 黑漆金莳绘太刀鞘，两个金足金物带吊环，金鞘口和鞘尾。\n· 挂法：刀拿右手，空鞘插左腰。",
    media: [
      { title: "髭切 · 设定图（已通过）", image: "media/higekiri_设定图.webp", wide: true },
      { title: "髭切 · 3D 模型（上：侧视；下：整体和近景）", image: "media/higekiri_模型.webp", wide: true },
      { title: "髭切 · 游戏里（左正面、中背面、右握刀的手）", image: "media/higekiri_身上.webp", wide: true },
    ],
  },
  {
    id: "ganjiang_moye", name: "干将莫邪",
    description: "「阳作龟文，阴作漫理」：\n· 干将（右手）：暗钢剑身龟甲纹，金色如意剑格，黑柄红菱，金剑首。\n· 莫邪（左手）：亮钢剑身水波纹，银色椭圆剑格，白柄，银剑首挂环和白穗。\n· 双持，不带鞘。",
    media: [
      { title: "干将莫邪 · 设定图（已通过）", image: "media/ganjiang_moye_设定图.webp", wide: true },
      { title: "干将莫邪 · 3D 模型（上：侧视；下：整体和近景）", image: "media/ganjiang_moye_模型.webp", wide: true },
      { title: "干将莫邪 · 游戏里（左正面、中背面、右握刀的手）", image: "media/ganjiang_moye_身上.webp", wide: true },
    ],
  },
  {
    id: "zhuxian", name: "诛仙四剑",
    description: "四把剑：诛（金，阔身）、戮（红）、陷（紫，剑根缠黄符纸）、绝（银，最细）。\n· 剑格都是如意云纹（用各自的侧视，陷的符纸用右下特写），柄头挂同色穗子。\n· 手里拿当前那把，另外三把剑尖朝上浮在背后。",
    media: [
      { title: "诛仙四剑 · 设定图（已通过）", image: "media/zhuxian_设定图.webp", wide: true },
      { title: "诛仙四剑 · 3D 模型（上：侧视；下：整体和近景）", image: "media/zhuxian_模型.webp", wide: true },
      { title: "诛仙四剑 · 游戏里（左正面、中背面、右握刀的手）", image: "media/zhuxian_身上.webp", wide: true },
    ],
  },
  {
    id: "qinglong", name: "青龙偃月刀",
    description: "全长约 2.3 m。\n· 偃月刀头锯齿刀背，刃面蓝色云龙纹；铜龙头吞口咬住刃根（用龙头特写），龙头下挂红缨。\n· 红漆长杆，三道金箍，铜镦（用杆尾特写）。\n· 挂法：右手握杆中段。",
    media: [
      { title: "青龙偃月刀 · 设定图（已通过）", image: "media/qinglong_设定图.webp", wide: true },
      { title: "青龙偃月刀 · 3D 模型（上：侧视；下：整体和近景）", image: "media/qinglong_模型.webp", wide: true },
      { title: "青龙偃月刀 · 游戏里（左正面、中背面、右握刀的手）", image: "media/qinglong_身上.webp", wide: true },
    ],
  },
  {
    id: "excalibur", name: "湖中剑",
    description: "十字护手长剑，带血槽。\n· 金色十字护手（用特写），蓝皮缠金丝柄，轮形剑首两面嵌蓝宝石。\n· 蓝皮剑鞘，金鞘口、金鞘尾，镶一颗红宝石。\n· 挂法：剑拿右手，空鞘插左腰。",
    media: [
      { title: "湖中剑 · 设定图（已通过）", image: "media/excalibur_设定图.webp", wide: true },
      { title: "湖中剑 · 3D 模型（上：侧视；下：整体和近景）", image: "media/excalibur_模型.webp", wide: true },
      { title: "湖中剑 · 游戏里（左正面、中背面、右握刀的手）", image: "media/excalibur_身上.webp", wide: true },
    ],
  },
  {
    id: "riyue", name: "日月双刀",
    description: "扈三娘的双刀：\n· 日刀（右手）：金色日轮护手（用左下特写），红柄金环红穗，刀身暗色蜂巢纹。\n· 月刀（左手）：银色新月护手（用中间特写），蓝柄银环白穗，刀身水波纹。\n· 日轮、月牙和刀身在同一个平面（照设定图的画法），从刀背方向看只是一条线。\n· 双持，不带鞘。",
    media: [
      { title: "日月双刀 · 设定图（已通过）", image: "media/riyue_设定图.webp", wide: true },
      { title: "日月双刀 · 3D 模型（上：侧视；下：整体和近景）", image: "media/riyue_模型.webp", wide: true },
      { title: "日月双刀 · 游戏里（左正面、中背面、右握刀的手）", image: "media/riyue_身上.webp", wide: true },
    ],
  },
  {
    id: "chunyang", name: "纯阳剑",
    description: "吕洞宾的剑：\n· 太极剑格（用正面特写），红木柄三道铜箍，剑首挂黄穗和珠子；剑身嵌北斗七星。\n· 太极图中间一大块会被柄和剑格前的金箍挡住，所以把整幅太极（连两个鱼眼）压进露在外面的那一圈；剑格前的金箍也比设定图细一点。\n· 红木剑鞘，铜鞘口、鞘尾。\n· 酒葫芦：黄褐色，腰上缠红绳，挂两束红穗。\n· 挂法：剑拿右手，鞘斜背在背上，葫芦挂左腰。",
    media: [
      { title: "纯阳剑 · 设定图（已通过）", image: "media/chunyang_设定图.webp", wide: true },
      { title: "纯阳剑 · 3D 模型（上：侧视；下：整体和近景）", image: "media/chunyang_模型.webp", wide: true },
      { title: "纯阳剑 · 游戏里（左正面、中背面、右握刀的手）", image: "media/chunyang_身上.webp", wide: true },
    ],
  },
];

const labels = { pending: "待验收", approved: "通过", revise: "需修改", rejected: "不要", A: "选左 A", B: "选右 B" };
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
    video.loop = true;
    video.setAttribute("aria-label", asset.title);
    figure.append(video);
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
  const counts = { pending: 0, approved: 0, revise: 0, rejected: 0, A: 0, B: 0 };
  for (const item of items) {
    const state = saved[item.id]?.status || "pending";
    counts[state] += 1;
    for (const indicator of views.get(item.id)) {
      indicator.textContent = labels[state];
      indicator.dataset.state = state;
    }
  }
  document.querySelector("#progress").textContent = `已定 ${counts.approved + counts.A + counts.B} · 需修改 ${counts.revise} · 待验收 ${counts.pending}`;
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
  if (item.options) {
    form.querySelector(".decisions").innerHTML = ["pending", "A", "B", "revise"].map((v) =>
      `<label><input type="radio" name="status" value="${v}"${v === "pending" ? " checked" : ""}><span>${labels[v]}</span></label>`).join("");
  }
  form.setAttribute("aria-label", `${item.name}验收`);
  const entry = saved[item.id];
  if (entry) {
    form.elements.status.value = entry.status;
    form.elements.note.value = entry.note;
  }
  const footer = form.querySelector(".save-result");
  form.addEventListener("input", () => { footer.textContent = "有修改待保存"; });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      const payload = { id: item.id, status: form.elements.status.value, note: form.elements.note.value };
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
  items.forEach(addItem);
  refreshProgress();
  if (!connected) {
    const hint = document.createElement("p");
    hint.textContent = "从「启动验收.command」打开网站后即可保存反馈。";
    document.querySelector("#progress").after(hint);
  }
})();
