// 主题 / 双语 / 代码高亮 / 复制 / 导航高亮 / 试听播放
(() => {
  const root = document.documentElement;
  const THEME_KEY = "ep-tts-theme";
  const LANG_KEY = "ep-tts-lang";

  // ==================== 双语 ====================
  const I18N = {
    zh: {
      title: "ErisPulse-TTS · 让机器人开口说话",
      nav_providers: "选提供方", nav_speak: "让机器人说话", nav_backend: "写一个后端", nav_services: "服务一览",
      hero_h1: "让机器人<br>开口说话",
      hero_p: "一段文字变成一条语音，发到群里，或者交给别的模块使用。TTS 自带两家语音服务，其他服务装上对应的后端就能接入。",
      copy: "复制", copied: "已复制", copy_fail: "复制失败",
      hero_start: "开始配置",
      callout_when_t: "什么时候需要这页",
      callout_when: "：想让机器人在群里发语音、给角色配音，或者想把自己的语音服务接进 ErisPulse 的时候。",
      providers_h2: "选提供方",
      providers_lead: '两家提供方都是填好 API Key 就能用，区别只在 <code>provider</code> 的取值。配置写在框架配置的 <code>[TTS]</code> 段。',
      badge_default: "默认", badge_dash: "音调 · 风格指令",
      sf_p: "OpenAI 兼容接口，CosyVoice2 模型，8 种预置音色，可以上传参考音频克隆音色。OpenAI 和任意 OpenAI 兼容端点也是这一套配置。",
      dash_p: "qwen 系列语音模型，支持复刻音色、调节音调，以及用一句自然语言描述怎么读。任务式接口，慢网络下不会因为一次长请求超时而失败。",
      param_h3: "每家支持哪些参数",
      th_param: "参数", th_openai: "OpenAI 兼容", th_dashscope: "阿里云百炼",
      r_voice_o: '预设音色带模型前缀，或克隆音色的 <code>uri</code>', r_voice_d: "音色 ID",
      ignored: "忽略",
      r_emo_o: "CosyVoice 带内前缀", r_emo_d: '转成 <code>instruction</code>',
      r_ins_o: "CosyVoice 带内前缀",
      r_mgmt_p: "音色列表 / 克隆 / 删除", r_mgmt_d: "不支持，直接填音色 ID",
      callout_cache_t: "对某一段音频不满意",
      callout_cache: "（开头喘气、跑音、吞字）时，改一个字再合成。模块缓存和部分服务端的缓存都以文本加参数为键，原样重试只会拿到同一段音频。",
      reuse_h3: "缓存与复用",
      reuse_1: '同一段文本（同一音色、语速、音调、风格指令、格式）只合成一次：群里反复点同一条、多个模块要同一段语音，都直接复用，不重复计费。',
      reuse_2: '合成产物是普通音频文件，<code>tts_synthesize</code> 返回的 <code>path</code> 可以交给任何能发文件的模块复用。',
      reuse_3: '缓存双上限：<code>cache_max_files</code>（默认 500 条）与 <code>cache_max_mb</code>（默认 200MB），超出按修改时间淘汰最旧。',
      speak_h2: "让机器人说话",
      speak_lead: "两种用法：让 AI 自己决定什么时候说话，或者在自己的模块里调用。",
      qvq_h3: "配合 QvQChat，不用写代码",
      qvq_p: '装了 QvQChat 之后，AI 判断适合发语音时，会在回复里写 <code>[语音:要说的话]</code>。投递层合成好再按当前会话发出，合成失败自动改发文字。',
      chat_me: "晚上好",
      chat_raw: '模型写的是 <code>[语音:我的工具还不少，发消息、跑代码、记东西、定时任务。生态模块是插件，装了才会有哦]</code>',
      listen_aria: "点击试听",
      own_h3: "在自己的模块里调用",
      own_note: 'TTS 不是必需依赖。在自己模块的类上写 <code>optional_modules = ["TTS"]</code>，没装 TTS 时模块照常加载。',
      backend_h2: "写一个后端",
      backend_lead: "后端是一个独立的包，只依赖 ErisPulse-TTS。分三步。",
      b1_h3: "写一个类",
      b1_p: '继承 <code>TTS.provider.BaseSpeechClient</code>（ErisPulse-TTS 安装后的导入包名是 <code>TTS</code>）。基类提供带鉴权、地址前缀和超时的 <code>_request</code> 等收发方法；<code>self.config</code> 是宿主的 <code>[TTS]</code> 配置，后端私有的设置读 <code>provider_options</code>。',
      b2_h3: "声明入口点",
      b2_p: '在包的 <code>pyproject.toml</code> 里登记，入口点组是 <code>erispulse.tts_provider</code>。',
      b3_h3: "用户填 provider",
      b3_p: '装上后端包，把 <code>provider</code> 填成入口点的名字。',
      rules_h3: "几点约定",
      rule_1: '<code>supports</code> 里的参数才会进入请求，其余参数被忽略，并列在 <code>tts_synthesize</code> 的 <code>ignored</code> 里。',
      rule_2: '需要音色管理时把 <code>manages_voices</code> 设为 <code>True</code>，并实现 <code>list_voices()</code>、<code>clone_voice()</code>、<code>delete_voice()</code>。',
      rule_3: '合成失败抛 <code>SpeechError</code>，模块把它转成服务的错误返回。',
      rule_4: '内置提供方优先于同名入口点；进程内也可以用 <code>TTS.provider.register_provider(name, factory)</code> 注册。',
      rule_5: '后端包加载失败时模块保持加载，<code>tts_status</code> 的 <code>error</code> 给出原因。',
      services_h2: "服务一览",
      services_lead: "装上 TTS 后，这些服务经 QvQChat 的生态桥变成 AI 工具，也可以被其他模块调用。",
      th_service: "服务", th_desc: "说明", th_level: "级别",
      s_speak: "合成并直接发送语音到指定会话",
      s_synth: '只合成，返回本地音频路径；<code>ignored</code> 列出当前提供方不支持的参数',
      s_voices: "系统预设与已上传的克隆音色",
      s_clone: "上传参考音频创建音色（OpenAI 兼容提供方）",
      s_delete: "删除克隆音色",
      s_status: "提供方、可用提供方、支持的参数与缓存统计",
    },
    en: {
      title: "ErisPulse-TTS · Make your bot speak",
      nav_providers: "Providers", nav_speak: "Make it speak", nav_backend: "Write a backend", nav_services: "Services",
      hero_h1: "Make your<br>bot speak",
      hero_p: "Turn a line of text into a voice message, send it to a group, or hand it to other modules. TTS ships with two speech services; more plug in via backend packages.",
      copy: "Copy", copied: "Copied", copy_fail: "Copy failed",
      hero_start: "Get started",
      callout_when_t: "When to read this",
      callout_when: ": you want the bot to send voice in a group, dub a character, or plug your own speech service into ErisPulse.",
      providers_h2: "Pick a provider",
      providers_lead: 'Both providers work with just an API key; the difference is the <code>provider</code> value. Configuration lives in the <code>[TTS]</code> section of the framework config.',
      badge_default: "default", badge_dash: "pitch · style prompt",
      sf_p: "OpenAI-compatible API with the CosyVoice2 model, 8 preset voices, and reference-audio voice cloning. OpenAI and any OpenAI-compatible endpoint use this same configuration.",
      dash_p: "qwen speech models with cloned voices, pitch control, and a natural-language style instruction. The task-based API survives slow networks without a single long request timing out.",
      param_h3: "Which parameters each provider supports",
      th_param: "Parameter", th_openai: "OpenAI-compatible", th_dashscope: "DashScope",
      r_voice_o: 'Preset voices with the model prefix, or a cloned voice <code>uri</code>', r_voice_d: "Voice ID",
      ignored: "ignored",
      r_emo_o: "CosyVoice in-band prefix", r_emo_d: 'Converted to <code>instruction</code>',
      r_ins_o: "CosyVoice in-band prefix",
      r_mgmt_p: "Voice list / clone / delete", r_mgmt_d: "Not supported — set the voice ID directly",
      callout_cache_t: "Unhappy with one clip",
      callout_cache: " (a breath at the start, a slipped note, a swallowed word)? Change one character and synthesize again. The module cache and some server caches key on text plus parameters — retrying verbatim returns the same audio.",
      reuse_h3: "Cache and reuse",
      reuse_1: "The same text (same voice, speed, pitch, style, format) is synthesized once: repeated requests in a group, or several modules wanting the same clip, all reuse it — billed once.",
      reuse_2: 'Synthesized audio is a plain file; the <code>path</code> returned by <code>tts_synthesize</code> can be handed to any module that sends files.',
      reuse_3: 'Two cache limits: <code>cache_max_files</code> (default 500) and <code>cache_max_mb</code> (default 200MB); oldest files are evicted first.',
      speak_h2: "Make the bot speak",
      speak_lead: "Two ways: let the AI decide when to speak, or call it from your own module.",
      qvq_h3: "With QvQChat, no code",
      qvq_p: 'Once QvQChat is installed, the AI writes <code>[voice:what to say]</code> in its reply when voice fits. The delivery layer synthesizes and sends it in the current conversation, falling back to text on failure.',
      chat_me: "Good evening",
      chat_raw: 'The model wrote <code>[voice:I have quite a few tools: messaging, running code, memory, scheduled tasks. Ecosystem modules are plugins — install more and I can do more]</code>',
      listen_aria: "Click to play",
      own_h3: "Call it from your module",
      own_note: 'TTS is not a hard dependency: add <code>optional_modules = ["TTS"]</code> to your module class and everything loads fine without it.',
      backend_h2: "Write a backend",
      backend_lead: "A backend is a separate package depending only on ErisPulse-TTS. Three steps.",
      b1_h3: "Write a class",
      b1_p: 'Inherit <code>TTS.provider.BaseSpeechClient</code> (the import package of the installed ErisPulse-TTS is <code>TTS</code>). The base class provides authenticated, prefix-resolving helpers such as <code>_request</code>; <code>self.config</code> is the host <code>[TTS]</code> config, and backend-private settings go in <code>provider_options</code>.',
      b2_h3: "Declare the entry point",
      b2_p: 'Register it in the package\'s <code>pyproject.toml</code>; the entry-point group is <code>erispulse.tts_provider</code>.',
      b3_h3: "Users set provider",
      b3_p: 'After installing the backend package, set <code>provider</code> to the entry-point name.',
      rules_h3: "Conventions",
      rule_1: 'Only parameters in <code>supports</code> reach the request; the rest are ignored and listed in <code>ignored</code> by <code>tts_synthesize</code>.',
      rule_2: 'For voice management set <code>manages_voices</code> to <code>True</code> and implement <code>list_voices()</code>, <code>clone_voice()</code> and <code>delete_voice()</code>.',
      rule_3: 'Raise <code>SpeechError</code> on failure; the module turns it into the service\'s error return.',
      rule_4: 'Built-in providers win over same-name entry points; in-process you can also call <code>TTS.provider.register_provider(name, factory)</code>.',
      rule_5: 'If a backend package fails to load, the module keeps running and <code>tts_status</code>\'s <code>error</code> explains why.',
      services_h2: "Services",
      services_lead: "Once TTS is installed, these services become AI tools through QvQChat's ecosystem bridge, and can be called by other modules.",
      th_service: "Service", th_desc: "Description", th_level: "Level",
      s_speak: "Synthesize and send a voice message to a conversation",
      s_synth: 'Synthesize only, returns a local audio path; <code>ignored</code> lists parameters the current provider skips',
      s_voices: "System presets and uploaded cloned voices",
      s_clone: "Create a voice from reference audio (OpenAI-compatible provider)",
      s_delete: "Delete a cloned voice",
      s_status: "Provider, available providers, supported parameters, cache stats",
    },
  };

  let lang = "zh";
  try {
    const saved = localStorage.getItem(LANG_KEY);
    if (saved === "zh" || saved === "en") lang = saved;
    else if ((navigator.language || "").toLowerCase().startsWith("en")) lang = "en";
  } catch (_) { /* 无 localStorage 时用默认 */ }
  const queriedLang = new URLSearchParams(location.search).get("lang");
  if (queriedLang === "zh" || queriedLang === "en") lang = queriedLang;

  const t = (key) => (I18N[lang] && I18N[lang][key]) ?? I18N.zh[key] ?? key;

  function applyLang() {
    const dict = I18N[lang];
    document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
    document.title = dict.title;
    document.querySelector('meta[name="description"]').setAttribute(
      "content",
      lang === "zh"
        ? "ErisPulse 生态的语音合成模块：内置 SiliconFlow CosyVoice2 与阿里云百炼 DashScope 两个提供方，其他语音服务装上对应的后端就能用。"
        : "Speech synthesis module for the ErisPulse ecosystem: SiliconFlow CosyVoice2 and DashScope built in, more services via backend packages."
    );
    document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
    document.querySelectorAll("[data-i18n-html]").forEach((el) => { el.innerHTML = t(el.dataset.i18nHtml); });
    const toggle = document.getElementById("lang-toggle");
    if (toggle) {
      toggle.textContent = lang === "zh" ? "EN" : "中文";
      toggle.title = lang === "zh" ? "Switch to English" : "切换到中文";
    }
    const bubble = document.getElementById("voice-bubble");
    if (bubble) bubble.setAttribute("aria-label", t("listen_aria"));
  }

  const langToggle = document.getElementById("lang-toggle");
  if (langToggle) {
    langToggle.addEventListener("click", () => {
      lang = lang === "zh" ? "en" : "zh";
      try {
        localStorage.setItem(LANG_KEY, lang);
      } catch (_) { /* 当前会话生效 */ }
      applyLang();
    });
  }

  // ==================== 主题 ====================
  try {
    const savedTheme = localStorage.getItem(THEME_KEY);
    if (savedTheme === "light" || savedTheme === "dark") root.setAttribute("data-theme", savedTheme);
  } catch (_) { /* 同上 */ }
  const queriedTheme = new URLSearchParams(location.search).get("theme");
  if (queriedTheme === "light" || queriedTheme === "dark") root.setAttribute("data-theme", queriedTheme);

  document.getElementById("theme-toggle").addEventListener("click", () => {
    const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    try {
      localStorage.setItem(THEME_KEY, next);
    } catch (_) { /* 当前会话生效 */ }
  });

  // ==================== 代码高亮 ====================
  const esc = (text) => text.replace(/[&<>]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[ch]));
  const PY_RE = /(#.*)|("(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')|(\b\d+(?:\.\d+)?\b)|(\b[A-Za-z_]\w*\b)/g;
  const TOML_RE = /(#.*)|("(?:\\.|[^"\\])*")|(\[\[?[^\]\n]*\]\]?|^[ \t]*[A-Za-z0-9_.-]+(?=[ \t]*=))|(\b(?:true|false)\b)|(\b\d+(?:\.\d+)?\b)/gm;
  const PY_WORDS = new Set([
    "from", "import", "class", "def", "async", "await", "return", "if", "not", "or", "and", "in", "is",
    "None", "True", "False", "raise", "for", "while", "else", "elif", "try", "except", "with", "as",
  ]);

  function highlight(src, langMode) {
    let out = "";
    let last = 0;
    const paint = (cls, text) => { out += `<span class="${cls}">${esc(text)}</span>`; };
    for (const m of src.matchAll(langMode === "toml" ? TOML_RE : PY_RE)) {
      out += esc(src.slice(last, m.index));
      const [text, com, str, third, fourth] = m;
      if (com) paint("c-com", text);
      else if (str) paint("c-str", text);
      else if (langMode === "toml") paint(third ? "c-key" : fourth ? "c-kw" : "c-num", text);
      else if (third) paint("c-num", text);
      else if (PY_WORDS.has(text)) paint("c-kw", text);
      else out += esc(text);
      last = m.index + text.length;
    }
    return out + esc(src.slice(last));
  }

  document.querySelectorAll(".code[data-lang]").forEach((figure) => {
    const code = figure.querySelector("code");
    code.innerHTML = highlight(code.textContent, figure.dataset.lang);
  });

  // ==================== 复制 ====================
  const label = (button, text) => {
    button.textContent = text;
    button.classList.toggle("done", text === t("copied"));
  };
  document.querySelectorAll(".copy").forEach((button) => {
    button.addEventListener("click", async () => {
      const figure = button.closest(".code");
      const text = button.dataset.copy || (figure ? figure.querySelector("code").textContent : "");
      try {
        await navigator.clipboard.writeText(text);
        label(button, t("copied"));
      } catch (_) {
        label(button, t("copy_fail"));
      }
      setTimeout(() => label(button, t("copy")), 1600);
    });
  });

  // ==================== 导航高亮 ====================
  const links = new Map([...document.querySelectorAll(".topnav a")].map((a) => [a.hash.slice(1), a]));
  const setActive = (id) => links.forEach((a, name) => a.classList.toggle("on", name === id));
  const observer = new IntersectionObserver(
    (entries) => entries.forEach((entry) => entry.isIntersecting && setActive(entry.target.id)),
    { rootMargin: "-45% 0px -50% 0px" }
  );
  document.querySelectorAll(".section[id]").forEach((section) => observer.observe(section));
  setActive("");

  // ==================== 试听 ====================
  const bubble = document.getElementById("voice-bubble");
  const audio = bubble ? bubble.querySelector("audio") : null;
  if (bubble && audio) {
    // 声浪条按序错峰摆动
    bubble.querySelectorAll(".wave i").forEach((bar, index) => bar.style.setProperty("--i", index));
    const dur = document.getElementById("voice-dur");
    audio.addEventListener("loadedmetadata", () => {
      if (dur && Number.isFinite(audio.duration)) dur.textContent = `${Math.round(audio.duration)}″`;
    });
    const play = () => {
      bubble.classList.add("playing");
      audio.play().catch(() => bubble.classList.remove("playing"));
    };
    const stop = () => {
      bubble.classList.remove("playing");
      audio.pause();
      audio.currentTime = 0;
    };
    const toggle = () => (audio.paused ? play() : stop());
    bubble.addEventListener("click", toggle);
    bubble.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        toggle();
      }
    });
    audio.addEventListener("ended", () => bubble.classList.remove("playing"));
  }

  applyLang();
})();
