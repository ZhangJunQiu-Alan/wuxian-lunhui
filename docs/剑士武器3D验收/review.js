const items = [
  {
    id: "muramasa", name: "村正",
    description: "千子村正打刀。刃长 70 cm，反り比太刀浅一点（1.7 cm）。刃文做成互目乱：刃口上一排圆头的起伏。\n· 刀装：铁黑刀镡、黑卷绳下露暗红鲛皮、黑漆鞘，鞘口下有一道红色下绪和一个栗形。\n· 挂法：刀拿右手，空鞘插左腰（和太刀一样）。",
    media: [
      { title: "村正 · 侧视（刃口朝下）", image: "media/muramasa_侧视.webp", wide: true },
      { title: "村正 · 剑士身上（左正面、右背面，待机姿势）", image: "media/muramasa_身上.webp", wide: true },
    ],
  },
  {
    id: "monohoshizao", name: "物干竿",
    description: "三尺长刀（刃长 91 cm），柄也比太刀长（30 cm）。刃文近乎直刃。\n· 刀装：靛蓝卷绳、白鲛皮、暗铁刀镡，鞘是深褐木色，有两道背负用的绳结。\n· 挂法：刀拿右手，空鞘斜背在背上，鞘口在右肩上方（旧像素版也是背在背上）。",
    media: [
      { title: "物干竿 · 侧视（刃口朝下）", image: "media/monohoshizao_侧视.webp", wide: true },
      { title: "物干竿 · 剑士身上（左正面、右背面，待机姿势）", image: "media/monohoshizao_身上.webp", wide: true },
    ],
  },
  {
    id: "duanshui", name: "断水",
    description: "照越王勾践剑的形制：青铜色剑身，两侧刃先收腰再在近剑尖处放宽，剑身满布黑色菱格暗纹；剑格是蓝绿相间（绿松石和青金石色），剑柄缠深色丝、两道箍，剑首是一圈套一圈的同心圆。\n· 剑鞘：黑漆，中间一道绿松石色箍。\n· 挂法：剑拿右手，空鞘插左腰。",
    media: [
      { title: "断水 · 侧视（刃口朝下）", image: "media/duanshui_侧视.webp", wide: true },
      { title: "断水 · 剑士身上（左正面、右背面，待机姿势）", image: "media/duanshui_身上.webp", wide: true },
    ],
  },
  {
    id: "higekiri", name: "髭切",
    description: "平安时代的太刀：刃长 80 cm，弯得深而且弯在靠近刀根处（腰反），刀身从根部往刀尖收窄得厉害，小乱刃文。\n· 刀装：毛拔形太刀的柄和刀身一体打出，银色金属，两侧镂空出细长孔；金色四瓣（葵形）小刀镡；柄头是兜金加一个吊环。\n· 鞘：黑漆太刀鞘，两个金色足金物（带吊环）、金色鞘尾。挂法：刀拿右手，空鞘插左腰。",
    media: [
      { title: "髭切 · 侧视（刃口朝下）", image: "media/higekiri_侧视.webp", wide: true },
      { title: "髭切 · 剑士身上（左正面、右背面，待机姿势）", image: "media/higekiri_身上.webp", wide: true },
    ],
  },
  {
    id: "ganjiang_moye", name: "干将莫邪",
    description: "《吴越春秋》「阳作龟文，阴作漫理」：\n· 干将（雄剑，右手）：暗钢剑身，两种深浅交错成斜格，当作龟甲纹；金色如意形剑格、深色柄、金色剑首。\n· 莫邪（雌剑，左手）：亮钢剑身，水波一样的斜纹；银色椭圆剑格、白柄、银剑首、白色剑穗。\n· 双持，不带鞘。游戏里莫邪掷出去以后，左手上的莫邪会隐藏，召回后再出现。\n· 左手挂点是把右手挂点按身体中线镜像算出来的。",
    media: [
      { title: "干将莫邪 · 侧视（刃口朝下）", image: "media/ganjiang_moye_侧视.webp", wide: true },
      { title: "干将莫邪 · 剑士身上（左正面、右背面，待机姿势）", image: "media/ganjiang_moye_身上.webp", wide: true },
    ],
  },
  {
    id: "zhuxian", name: "诛仙四剑",
    description: "四把剑颜色和像素图标一致：诛（金色、阔身重剑）、戮（血红）、陷（紫色，剑身根部缠一道黄符）、绝（银白、更细更长）。\n· 手里拿当前轮到的那把，另外三把剑尖朝上浮在背后、轻轻起伏；每出一剑，手里的剑和背后的三把一起轮换。\n· 请特别看背后三把的位置和张开的角度：现在左右两把离身体较远，姿势转动时会显得不对称。",
    media: [
      { title: "诛仙四剑 · 侧视（刃口朝下）", image: "media/zhuxian_侧视.webp", wide: true },
      { title: "诛仙四剑 · 剑士身上（左正面、右背面，待机姿势）", image: "media/zhuxian_身上.webp", wide: true },
    ],
  },
  {
    id: "qinglong", name: "青龙偃月刀",
    description: "全长约 2.3 m：长杆暗红漆，三道金箍，杆尾是铜鐏。刀头是新月形阔刃，刀背有一个倒钩；刃根被一个青绿色龙头吞口咬住（金眼、金角、背后有鬃），龙头下挂红缨。\n· 挂法：右手握在杆中段，杆尾垂到脚边。旧像素版平时也是拿在手里，没有背负。",
    media: [
      { title: "青龙偃月刀 · 侧视（刃口朝下）", image: "media/qinglong_侧视.webp", wide: true },
      { title: "青龙偃月刀 · 剑士身上（左正面、右背面，待机姿势）", image: "media/qinglong_身上.webp", wide: true },
    ],
  },
  {
    id: "excalibur", name: "湖中剑",
    description: "欧洲十字护手长剑：刃长 80 cm，前七成有血槽，金色十字护手两端有圆球，护手中间有一块凸起；蓝皮缠金丝的柄，圆盘剑首两面嵌蓝宝石。\n· 剑鞘（传说里比剑更珍贵）：蓝皮面，金色鞘口、中箍、鞘尾，镶蓝宝石和一颗红宝石。\n· 挂法：剑拿右手，空鞘插左腰。",
    media: [
      { title: "湖中剑 · 侧视（刃口朝下）", image: "media/excalibur_侧视.webp", wide: true },
      { title: "湖中剑 · 剑士身上（左正面、右背面，待机姿势）", image: "media/excalibur_身上.webp", wide: true },
    ],
  },
  {
    id: "riyue", name: "日月双刀",
    description: "扈三娘的双刀，用日轮和月牙区分：\n· 日刀（右手）：刀身越往前越宽，刀尖上翘；金色日轮形护手（十六道光芒），红柄、金环、红穗。\n· 月刀（左手）：更窄、更弯；银色月牙形护手，深蓝柄、银环、白穗。\n· 双持，不带鞘。",
    media: [
      { title: "日月双刀 · 侧视（刃口朝下）", image: "media/riyue_侧视.webp", wide: true },
      { title: "日月双刀 · 剑士身上（左正面、右背面，待机姿势）", image: "media/riyue_身上.webp", wide: true },
    ],
  },
  {
    id: "chunyang", name: "纯阳剑",
    description: "吕洞宾的道家长剑：刃长 72 cm，剑身两面各嵌七颗金星，排成北斗七星；剑格是一个太极圆盘，柄是木色加铜箍，剑首挂黄穗。\n· 剑鞘：深红褐木色加铜饰，背在背上（旧像素版也是背在背上）。\n· 腰间挂一个酒葫芦（左腰），饮酒的动作以后可以用它。",
    media: [
      { title: "纯阳剑 · 侧视（刃口朝下）", image: "media/chunyang_侧视.webp", wide: true },
      { title: "纯阳剑 · 剑士身上（左正面、右背面，待机姿势）", image: "media/chunyang_身上.webp", wide: true },
    ],
  },
  {
    id: "in_game", name: "庭院里逐把出刀",
    description: "庭院里的游戏镜头，拉近一些。11 把（含太刀）依次换上：站一下、往右走两步、挥两刀、往回走。\n· 这里只换了外观，出招的范围和特效还是太刀的（庭院固定用太刀）。\n· 请看：游戏视角下每把能不能认出来，粗细和长短合不合适。",
    media: [{ title: "11 把武器在庭院里", video: "media/出刀.mp4", poster: "media/出刀.webp" }],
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
