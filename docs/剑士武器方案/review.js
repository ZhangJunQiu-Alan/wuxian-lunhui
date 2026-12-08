const items = [
  {
    id: "ref_monohoshizao", name: "设定图 · 物干竿",
    description: "三尺长刀：靛蓝卷柄，刀镡是梅花加水波的透雕，深褐木鞘配两组靛蓝绳结和流苏。Codex 自查：鞘上的绳结比我写的多了流苏，绳结也不在背负位置。\n\n你确认后我照这张图在 Blender 里重做模型。如果哪里要改（形状、配色、装饰），写在下面。",
    media: [{ title: "物干竿 设定图", image: "media/monohoshizao.webp", wide: true }],
  },
  {
    id: "ref_duanshui", name: "设定图 · 断水",
    description: "勾践剑：刀身收腰再放宽，满布菱形暗纹；剑格两面是绿松石和蓝琉璃嵌的兽面；剑首是同心圆；黑漆鞘，鞘口和鞘尾也嵌绿松石。\n\n你确认后我照这张图在 Blender 里重做模型。如果哪里要改（形状、配色、装饰），写在下面。",
    media: [{ title: "断水 设定图", image: "media/duanshui.webp", wide: true }],
  },
  {
    id: "ref_ganjiang_moye", name: "设定图 · 干将莫邪",
    description: "上面干将：暗色剑身满布六角龟甲纹，金色卷云剑格，黑柄红菱。下面莫邪：亮钢剑身带水波纹，银色卷浪剑格，白柄白穗。Codex 自查：柄卷偏日式，剑格和纹饰有装饰化发挥。\n\n你确认后我照这张图在 Blender 里重做模型。如果哪里要改（形状、配色、装饰），写在下面。",
    media: [{ title: "干将莫邪 设定图", image: "media/ganjiang_moye.webp", wide: true }],
  },
  {
    id: "ref_qinglong", name: "设定图 · 青龙偃月刀",
    description: "长杆暗红漆，龙头吞口很精细，刃面有青龙纹，下挂红缨，杆尾是雕花铜饰。Codex 自查：刀背的倒钩不够独立，杆尾不像尖形的鐏，金箍的数量看不清。\n\n你确认后我照这张图在 Blender 里重做模型。如果哪里要改（形状、配色、装饰），写在下面。",
    media: [{ title: "青龙偃月刀 设定图", image: "media/qinglong.webp", wide: true }],
  },
  {
    id: "ref_excalibur", name: "设定图 · 湖中剑",
    description: "十字护手长剑，有血槽，护手和剑首有金色雕花，剑首嵌蓝宝石；蓝皮剑鞘配金色卷草纹、蓝宝石和一颗红宝石。Codex 自查：护手附近的铭文画成了装饰纹，认不出字。\n\n你确认后我照这张图在 Blender 里重做模型。如果哪里要改（形状、配色、装饰），写在下面。",
    media: [{ title: "湖中剑 设定图", image: "media/excalibur.webp", wide: true }],
  },
  {
    id: "ref_chunyang", name: "设定图 · 纯阳剑",
    description: "剑身嵌金色七星；太极剑格外围一圈祥云；深红木柄带铜箍，黄穗；红木鞘配铜饰；黄色酒葫芦系红绳。Codex 自查：七颗星的连线偏平，不是准确的北斗形状。\n\n你确认后我照这张图在 Blender 里重做模型。如果哪里要改（形状、配色、装饰），写在下面。",
    media: [{ title: "纯阳剑 设定图", image: "media/chunyang.webp", wide: true }],
  },
  {
    id: "ref_higekiri", name: "设定图 · 髭切（12 月 8 日重画）",
    description: "平安太刀，弯得深。毛拔形一体柄：银色金属柄两侧镂空出蕨叶卷纹，柄头兜金带吊环；金色四瓣葵形刀镡；黑漆鞘上金色蔓草纹，两个带吊环的足金物、金色鞘尾。Codex 自查：腰反（弯在刀根）还不够明显，刃文要建模时再对。\n\n你确认后我照这张图在 Blender 里做模型。如果哪里要改（形状、配色、装饰），写在下面。",
    media: [{ title: "髭切 设定图", image: "media/higekiri.webp", wide: true }],
  },
  {
    id: "ref_zhuxian", name: "设定图 · 诛仙四剑（12 月 8 日重画）",
    description: "从上到下：诛（金色宽身）、戮（血红）、陷（紫色，剑根缠黄符）、绝（银白最细）。四把都是如意云头剑格、黑柄金箍、同色剑穗。Codex 自查：黄符画成了好几层宽布条；绝剑没有明显比其他三把长。\n\n你确认后我照这张图在 Blender 里做模型。如果哪里要改，写在下面。",
    media: [{ title: "诛仙四剑 设定图", image: "media/zhuxian.webp", wide: true }],
  },
  {
    id: "ref_riyue", name: "设定图 · 日月双刀（12 月 8 日重画）",
    description: "上面日刀：刀身往前变宽、刀尖上翘，金色日轮护手，红柄金环红穗。下面月刀：银色月牙护手，深蓝柄银环白穗，刀身水波纹。Codex 自查：两把刀的弯度差别不明显；柄的缠法偏日式。我补一条：日刀刀身画成了暗色六角龟甲纹，和干将的纹路撞了，不太像「日」。\n\n你确认后我照这张图在 Blender 里做模型。如果哪里要改，写在下面。",
    media: [{ title: "日月双刀 设定图", image: "media/riyue.webp", wide: true }],
  },
  {
    id: "ref_muramasa", name: "设定图 · 村正（12 月 8 日重新设计）",
    description: "按你说的重新设计成原创妖刀，和太刀、物干竿、髭切拉开差别：不用铜金色、不用梅花、不用圆刀镡和菱形卷柄。\n· 刀身：发黑的钢，刃口一道血红色的獠牙状刃文，刀背下一道暗红血槽，刀尖长而锋利。配合玩法里「渴」的时候刀身泛红光。\n· 刀镡：一条百足（蜈蚣）盘成一圈咬住自己，一圈细足朝外伸，轮廓带刺。\n· 柄：黑皮条斜着螺旋缠，缝里露暗红鲛皮；柄头是百足头节，挂一段暗红短绳。\n· 鞘：暗血红漆，满布竖向刻纹，鞘口黑绳交叉缠，鞘尾是百足尾节加两根尾须。\n· 没有照搬泰拉瑞亚（它的村正是蓝光刀）或别的游戏的造型。Codex 自查：弯度偏浅，血槽偏宽偏亮。\n\n你确认后我照这张图建模。如果哪里要改，写在下面。",
    media: [{ title: "村正 设定图", image: "media/muramasa.webp", wide: true }],
  },
  {
    id: "move_zhuxian", name: "招式 · 诛仙四剑：剑阵",
    description: "2D 里的玩法：诛、戮、陷、绝四剑依次出手，分别是重斩、流血、定身、斩杀。\n\n3D 方案：身体直立不挥剑。四把剑剑尖朝上悬在背后成扇形，慢慢起伏。待机时右手在胸前掐剑指（食指、中指并拢），左手背在身后。\n· 普攻：剑指往瞄准方向一点，轮到的那把剑从背后飞出去出招，再飞回原位。\n  · 诛：从高处重劈下去，地面一圈震波。\n  · 戮：快速直刺，敌人身上拖出一道血线。\n  · 陷：飞出时缠着的黄符展开，把敌人钉在原地。\n  · 绝：一道细长的贯穿，对残血敌人斩杀。\n· 跑动：剑阵跟着身体，剑尖稍微往后倒。\n· 动作来源：Mixamo 的单手施法、指向类动作，剑指手型我在 Blender 里调。",
    choices: [
      ["A", "手里不拿剑，四把都悬在背后，只用手势指挥（推荐）：和其它武器的差别最大"],
      ["B", "手里拿着当前那把，直立刺出；另外三把悬在背后，出手后轮换"],
    ],
  },
  {
    id: "move_qinglong", name: "招式 · 青龙偃月刀：长柄双手",
    description: "2D 里的玩法：普攻是大横扫，出刀慢。按住 K 转刀，松开后重劈，转满 2 秒青龙附体 5 秒，附体期间普攻变成 360° 横扫。\n\n3D 方案：\n· 站姿：双手持杆，右手在杆中段，左手在杆尾，刀头斜指前上方。左手也握拳，解决这次看到的手掌穿模。\n· 普攻：拦腰大横扫，刀头画出一道宽弧；附体后变成转身一周的扫。\n· 按住 K：双手在身前把刀抡成一个圆，越转越快，地上出现旋风圈。\n· 松开：跃起下劈，落点地面裂开。\n· 青龙附体：身后浮出半透明的青龙虚影，绕着身体游动 5 秒。\n· 动作来源：Mixamo 的长棍、长枪类动作（让 Codex 去搜），找不到合适的就用双手大剑的动作，再修正成双手握杆。",
  },
  {
    id: "move_ganjiang", name: "招式 · 干将莫邪：双剑、掷剑、召回",
    description: "2D 里的玩法：普攻雌雄两剑交替。按 K 把莫邪掷出去插在地上，两剑之间连一道线扫敌人，再按 K 召回。\n\n3D 方案：\n· 站姿：双手各持一剑，两剑交叉在身前。\n· 普攻：右手干将、左手莫邪轮流斩。左手的动作用右手动作镜像，不用另外找。\n· 按 K：左手把莫邪甩出去，莫邪旋转着飞出约 2.5 米，插进地里，剑身发光。干将和莫邪之间连一道光线，线扫过的敌人受伤。这期间只用干将出招，左手空着。\n· 再按 K：莫邪拔地而起飞回左手，有一个接剑的动作。\n· 动作来源：Mixamo 的双持、投掷动作。",
  },
  {
    id: "move_muramasa", name: "招式 · 村正：越杀越快",
    description: "2D 里的玩法：连杀会让出刀加快，连杀中断后进入「渴」，出刀变慢。\n\n3D 方案：\n· 站姿：单手持刀，刀尖斜指地面，上身前倾。\n· 普攻：单手袈裟斩、逆袈裟交替。连杀越多动作播得越快，最快约快一半。刀光拖着暗红残影，连杀层数越高越红。\n· 渴：刀身泛着暗红的光，待机换成垂刀、肩膀起伏喘气，出刀播放变慢。\n· 动作来源：Mixamo 单手刀剑的斩击，加一个疲惫的待机动作。",
  },
  {
    id: "move_monohoshizao", name: "招式 · 物干竿：长刀远斩",
    description: "2D 里的玩法：扇形窄、距离长，外侧三分之一的刀尖伤害更高，出刀慢。\n\n3D 方案：\n· 站姿：八相，双手持刀，刀竖在右肩旁。空鞘斜背在背上（已经做了）。\n· 普攻：大幅度的双手横斩和回身斩交替，刀光弧又长又窄。外侧那三分之一更亮，让玩家看出刀尖区在哪。\n· 动作来源：Mixamo 双手大剑的横斩系列。",
  },
  {
    id: "move_duanshui", name: "招式 · 断水：剑留水痕",
    description: "2D 里的玩法：斩击会留下水痕，经过这道弧线的敌人受伤。\n\n3D 方案：\n· 站姿：中国剑的架势，右手持剑平举，左手掐剑诀。\n· 普攻：劈和撩交替。剑划过的弧线在地上立起一道半透明的蓝绿水墙，水面有波纹，持续时间按 2D，碰到的敌人受伤。\n· 动作来源：Mixamo 单手剑动作，左手剑诀的手型在 Blender 里调。",
  },
  {
    id: "move_higekiri", name: "招式 · 髭切：鬼化",
    description: "2D 里的玩法：命中攒鬼气，攒满后按 K 鬼化连斩，再按 K 结束，结束后进入脱力。\n\n3D 方案：\n· 平时：双手太刀，比太刀的动作开合更大。\n· 鬼化：身体压低前倾，刀身和手臂缠着赤红鬼气，眼睛发红光，出刀加快，斩击变成又大又红的弧。\n· 脱力（2 秒）：垂刀喘气，出刀变慢。\n· 动作来源：Mixamo 大剑或刀的斩击，加一个低伏的待机和一个喘气的待机。",
  },
  {
    id: "move_riyue", name: "招式 · 日月双刀：日扫月刺",
    description: "2D 里的玩法：日刀、月刀的普攻交替。按 K 换手：换到日刀就放日轮，换到月刀就放月牙突刺。\n\n3D 方案：\n· 站姿：右手日刀、左手月刀。\n· 普攻：日刀横扫和月刀前刺交替。\n· 按 K 换到日刀：原地转一圈，身边炸开一圈金色日轮。\n· 按 K 换到月刀：向前突进约 1.2 米刺出，身后拖着一道银色月牙。\n· 动作来源：Mixamo 的双持、旋转斩、刺击。",
  },
  {
    id: "move_excalibur", name: "招式 · 湖中剑：收剑居合",
    description: "2D 里的玩法：没有普攻。按 K 拔剑挥一刀，随后收剑入鞘蓄力，蓄满后再按 K 发动居合：冲刺一段，整条刀痕爆开。\n\n3D 方案：\n· 平时剑在鞘里，剑和鞘都挂在左腰，直立，右手按在剑柄上。模型要改成剑能插回鞘里。\n· 按 K：拔剑挥一刀，然后收剑入鞘，有一个收剑动作。\n· 居合蓄力：沉腰，手按剑柄，剑鞘越来越亮，泛出金光。\n· 蓄满后按 K：拔剑往前冲约 3 米，身后留一道金线，0.3 秒后整条线爆开。\n· 动作来源：Mixamo 的拔剑、收剑动作，加一个冲刺斩。",
  },
  {
    id: "move_chunyang", name: "招式 · 纯阳剑：醉剑",
    description: "2D 里的玩法：按 K 饮酒叠醉意。一醉出剑带剑气，二醉出刀加快，三醉可以醉步闪避。\n\n3D 方案：\n· 站姿：右手持剑，左手掐剑诀。剑鞘背在背上，酒葫芦挂在左腰（已经做了）。\n· 普攻：点刺和上撩。\n· 按 K 饮酒：左手从腰间取下葫芦举到嘴边喝一口，再挂回去，头顶冒一缕酒气。\n· 一醉：每次出剑多飞出一道剑气。\n· 二醉：出刀加快。\n· 三醉：待机和走路换成摇晃的醉步；受击时有一定几率侧身晃开，算作闪避。\n· 动作来源：Mixamo 的喝东西、醉酒待机、醉步，剑招用单手剑。",
  },
  {
    id: "move_katana", name: "招式 · 太刀：第四刀二刀流",
    description: "太刀的动作你已经验收过，保持不变（双手刀，两个斩击动作轮换）。\n\n2D 里每第 4 刀是二刀流双斩，3D 里现在看不出来。原来的设定图 `武器.png` 下排画了一把白柄红穗的短刀。",
    choices: [
      ["A", "加短刀（推荐）：短刀平时插在左腰太刀鞘旁边；第 4 刀左手拔出短刀，两刀一起斩，斩完插回"],
      ["B", "保持现在，3D 里不表现二刀流"],
    ],
  },
  {
    id: "plan_order", name: "做法 · 先做哪几把",
    description: "每把要 3 到 6 个新动作，全部做完约 40 个，动作要请 Codex 在 Mixamo 上找。2D 的特效是像素序列帧，这次都改成 3D 的：水墙、鬼气、日轮、剑气、青龙虚影等等。\n\n其它约定：\n· 庭院改成用你在主神空间选的那把武器，不再固定太刀；我会加一个调试键，在庭院里直接切换武器。\n· 数值（伤害、范围、冷却）先沿用 2D，之后和「距离按身位换算」那项待办一起调。\n· 模型按这页确认的设定图精细重做，和动作同步进行。",
    choices: [
      ["A", "先做三把代表（推荐）：诛仙（浮剑剑阵）、青龙偃月刀（长柄双手）、干将莫邪（双持和掷剑），三种做法都跑通、你验收以后，再做剩下 7 把"],
      ["B", "10 把一起做完再验收"],
    ],
  },
];

const labels = { pending: "待看", approved: "通过", revise: "需修改", rejected: "不要", A: "选 A", B: "选 B", C: "选 C", D: "选 D" };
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
  const counts = { pending: 0, approved: 0, revise: 0, rejected: 0, A: 0, B: 0, C: 0, D: 0 };
  for (const item of items) {
    const state = saved[item.id]?.status || "pending";
    counts[state] += 1;
    for (const indicator of views.get(item.id)) {
      indicator.textContent = labels[state];
      indicator.dataset.state = state;
    }
  }
  document.querySelector("#progress").textContent = `已定 ${counts.approved + counts.A + counts.B + counts.C + counts.D} · 需修改 ${counts.revise} · 待看 ${counts.pending}`;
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
  part.querySelector(".evidence").append(...(item.media || []).map(makeMedia));
  const link = document.createElement("a");
  link.href = `#${item.id}`;
  const state = document.createElement("span");
  state.className = "nav-state";
  link.append(item.name, state);
  document.querySelector("#sections").append(link);
  views.set(item.id, [part.querySelector(".item-status"), state]);

  const form = part.querySelector("form");
  if (item.choices) {
    const decisions = form.querySelector(".decisions");
    decisions.classList.add("choices");
    decisions.innerHTML = item.choices.map(([v, text]) =>
      `<label><input type="radio" name="status" value="${v}"><span><b>${v}</b> ${text}</span></label>`).join("") +
      `<label><input type="radio" name="status" value="revise"><span><b>另说</b> 都不合适，写在下面</span></label>` +
      `<input type="radio" name="status" value="pending" checked hidden>`;
    form.querySelector("legend").textContent = "选一个";
    form.querySelector("textarea").placeholder = "补充意见（可不填）";
  } else if (item.options) {
    form.querySelector(".decisions").innerHTML = ["pending", "A", "B", "revise"].map((v) =>
      `<label><input type="radio" name="status" value="${v}"${v === "pending" ? " checked" : ""}><span>${labels[v]}</span></label>`).join("");
  }
  form.setAttribute("aria-label", `${item.name}选择`);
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
