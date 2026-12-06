'use strict';

/* Motion Lab home controller.
 * Event Horizon (Paul Bakaus, MIT) is ray-traced into a bounded 192px buffer.
 * CrazyParametricFun (mandubian / GL Transitions, MIT) warps a single snapshot
 * of this page's trusted home DOM. Originals and complete notices remain in
 * home-transition.json; home-transition.glsl documents the application changes.
 * No imported JavaScript, external image, browser capture API or per-frame
 * readPixels/data-URL mask is used. Navigation owns and releases every resource.
 */
(() => {
  const home = document.getElementById('home-view');
  const libraryView = document.getElementById('library-view');
  if (!home || !libraryView) return;
  const $ = (id) => document.getElementById(id);
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const library = window.MotionLabLibrary;
  const state = { lang: document.documentElement.lang === 'en' ? 'en' : 'ko', paused: reduced.matches, entering: false, frame: 0, deadline: 0, midpoint: 0, curtain: null, pipeline: null, source: null, styles: null, fragment: null, stats: null, statsStatus: 'loading', statsFromCatalog: false, framesRendered: 0, generation: 0 };
  const lowPerformance = () => window.MotionPerformance?.mode === 'low';
  const motionIsPaused = () => reduced.matches || (window.MotionControls?.pausedByChoice ?? state.paused);
  const featuredSlots = new Map([...home.querySelectorAll('[data-featured-asset]')].map(card =>
    [card.dataset.featuredAsset, card.querySelector('.home-feature-live')]));
  const canPlayFeatured = () => !home.hidden && !libraryRoute() && !state.entering && !document.hidden
    && !lowPerformance() && !motionIsPaused();
  const FEATURED_BYTES = 16 * 1024;
  let featuredSource;
  const copy = {
    ko: {
      title: 'Motion Lab', subtitle: '모션 코드와 디자인 에셋을 찾아보세요.',
      useCase: '화면 전환과 로딩 효과를 미리보기로 비교하고, 코드와 라이선스를 확인해 프로젝트에 적용하세요.',
      searchLabel: '모션 에셋 검색', searchExample: '예: 마스크, 페이드, 텍스트', searchSubmit: '검색',
      topics: '대표 주제', topicMask: '마스크 전환', topicLoader: '로더', topicGradient: '그라디언트', topicReference: '레퍼런스',
      features: '대표 에셋', featureMaterial: '재질',
      motion: '모션', design: '디자인', references: '레퍼런스', total: '전체 자료', composition: '자료 구성',
      chart: '모션, 디자인, 레퍼런스 비율', statsLoading: '자료 구성을 불러오는 중입니다.', statsError: '자료 구성을 확인하지 못했습니다.',
      enter: '라이브러리 열기', reduced: '모션 줄이기 사용 중',
      repository: '저장소',
      entering: '라이브러리로 이동합니다.', fallback: '전환 효과를 생략하고 라이브러리로 이동합니다.'
    },
    en: {
      title: 'Motion Lab', subtitle: 'Find motion code and design assets.',
      useCase: 'Preview transitions and loaders, then check the code and licenses for your project.',
      searchLabel: 'Search motion assets', searchExample: 'Try mask, fade, or text', searchSubmit: 'Search',
      topics: 'Browse topics', topicMask: 'Mask transitions', topicLoader: 'Loaders', topicGradient: 'Gradients', topicReference: 'References',
      features: 'Featured assets', featureMaterial: 'Material',
      motion: 'Motion', design: 'Design', references: 'References', total: 'Total entries', composition: 'Collection composition',
      chart: 'Motion, Design and References proportions', statsLoading: 'Loading collection composition.', statsError: 'Collection composition is unavailable.',
      enter: 'Open library', reduced: 'Reduced motion is on.',
      repository: 'Repository',
      entering: 'Opening the library.', fallback: 'Opening the library without the transition effect.'
    }
  };
  const t = (key) => copy[state.lang][key];
  const collections = ['motion', 'design', 'references'];
  function composition(stats) {
    if (!stats || typeof stats !== 'object') return null;
    const counts = [stats.domains?.motion, stats.domains?.design, stats.kinds?.reference];
    if (![...counts, stats.total, stats.storedAssets].every((value) => Number.isSafeInteger(value) && value >= 0 && value <= 1000000000)
      || counts.reduce((sum, value) => sum + value, 0) !== stats.total
      || counts[0] + counts[1] !== stats.storedAssets) return null;
    return { counts, total: stats.total };
  }
  function renderComposition() {
    const data = composition(state.stats);
    const format = new Intl.NumberFormat(state.lang === 'ko' ? 'ko-KR' : 'en-US');
    const percent = new Intl.NumberFormat(state.lang === 'ko' ? 'ko-KR' : 'en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
    const section = $('home-composition');
    section.setAttribute('aria-label', t('composition'));
    section.setAttribute('aria-busy', String(!data && state.statsStatus === 'loading'));
    section.dataset.ready = String(!!data);
    $('home-chart-title').textContent = t('chart');
    $('home-total-label').textContent = t('total');
    $('home-total').textContent = data ? format.format(data.total) : '...';
    const descriptions = [];
    let start = 0;
    collections.forEach((key, index) => {
      const count = data?.counts[index];
      const share = data && data.total ? count * 100 / data.total : 0;
      $('home-' + key + '-label').textContent = t(key);
      $('home-' + key + '-count').textContent = data ? format.format(count) : '...';
      $('home-' + key + '-share').textContent = data ? percent.format(share) + '%' : '';
      const segment = $('home-' + key + '-segment');
      segment.setAttribute('stroke-dasharray', share.toFixed(8) + ' 100');
      segment.setAttribute('stroke-dashoffset', (-start).toFixed(8));
      start += share;
      if (data) descriptions.push(t(key) + ': ' + format.format(count) + ' (' + percent.format(share) + '%)');
    });
    const status = state.statsStatus === 'loading' ? t('statsLoading') : t('statsError');
    $('home-chart-description').textContent = data ? descriptions.join('; ') : status;
    $('home-stats-status').textContent = data ? '' : status;
    $('home-stats-status').hidden = !!data;
  }
  function renderHome() {
    const paused = motionIsPaused();
    home.dataset.paused = String(paused);
    $('home-subtitle').textContent = t('subtitle');
    $('home-use-case').textContent = t('useCase');
    const search = $('home-search-input');
    search.setAttribute('aria-label', t('searchLabel'));
    search.placeholder = t('searchExample');
    $('home-search-submit').textContent = t('searchSubmit');
    $('home-topics').setAttribute('aria-label', t('topics'));
    $('home-features-title').textContent = t('features');
    for (const [name, key] of [['mask', 'topicMask'], ['loader', 'topicLoader'], ['gradient', 'topicGradient']]) {
      $('home-topic-' + name).textContent = t(key);
      $('home-feature-' + name).textContent = t(key);
    }
    $('home-topic-reference').textContent = t('topicReference');
    $('home-feature-material').textContent = t('featureMaterial');
    for (const link of home.querySelectorAll('.home-topics a, .home-feature-caption')) {
      const destination = new URL(link.href);
      destination.searchParams.set('lang', state.lang);
      link.href = destination.href;
    }
    renderComposition();
    $('home-enter-label').textContent = t('enter');
    if ($('home-repository')) $('home-repository').textContent = t('repository');
    window.MotionControls?.syncPause($('home-pause'), state.lang, paused, reduced.matches);
    $('home-language').textContent = state.lang === 'ko' ? 'KO / EN' : 'EN / KO';
    $('home-language').setAttribute('aria-label', state.lang === 'ko' ? 'Switch to English' : '한국어로 변경');
    window.MotionPerformance?.syncControls?.(state.lang);
    $('home-note').textContent = reduced.matches ? t('reduced') : paused ? (state.lang === 'ko' ? '모션이 일시 정지되었습니다.' : 'Motion is paused.') : '';
    if (!home.hidden) {
      document.documentElement.lang = state.lang;
      document.title = t('title');
    }
    void syncFeatured();
  }
  const DURATION_MS = 5000;
  const EVENT_ID = 'motion-exp12-radiant-event-horizon';
  const WARP_ID = 'gl-transitions-crazyparametricfun';
  const chart = home.querySelector('.home-chart-svg');
  let origin = null;
  function geometry() {
    const rect = chart.getBoundingClientRect();
    return { x: (rect.left + rect.width / 2) / innerWidth,
      y: 1 - (rect.top + rect.height / 2) / innerHeight,
      radius: rect.width * 128 / 320 / innerHeight };
  }
  function releasePipeline(p) {
    if (!p) return;
    try {
      for (const texture of [p.homeTexture, p.horizonTexture]) p.gl.deleteTexture(texture);
      p.gl.deleteFramebuffer(p.framebuffer);
      p.gl.deleteBuffer(p.buffer);
      for (const program of [p.horizonProgram, p.program]) p.gl.deleteProgram(program);
      p.gl.getExtension('WEBGL_lose_context')?.loseContext();
    } catch (_) { /* Context loss cannot block navigation. */ }
    p.canvas.remove();
    p.canvas.width = p.canvas.height = 1;
  }
  function stopTransition() {
    cancelAnimationFrame(state.frame);
    clearTimeout(state.deadline);
    clearTimeout(state.midpoint);
    state.frame = state.deadline = state.midpoint = 0;
    state.generation++;
    state.entering = false;
    home.inert = false;
    home.removeAttribute('aria-busy');
    home.removeAttribute('data-entering');
    home.style.transform = '';
    home.style.transformOrigin = '';
    home.style.opacity = '';
    chart.style.opacity = '';
    $('home-enter').removeAttribute('aria-disabled');
    document.querySelector('.home-singularity')?.remove();
    state.curtain?.remove();
    state.curtain = null;
    releasePipeline(state.pipeline);
    state.pipeline = null;
  }
  function libraryRoute() { return location.hash === '#library' || location.hash === '#library-main'; }
  function libraryFocus() {
    const control = $('search-input') || libraryView.querySelector('button:not(:disabled)');
    if (control) control.focus({ preventScroll: true });
  }
  function activateLibrary(pushHistory) {
    stopFeatured();
    home.hidden = true;
    libraryView.hidden = false;
    libraryView.inert = false;
    document.body.dataset.view = 'library';
    if (library && typeof library.setActive === 'function') library.setActive(true);
    if (pushHistory && !libraryRoute()) history.pushState({ motionLabView: 'library' }, '', '#library');
    window.scrollTo(0, 0);
  }
  function showLibrary(pushHistory) {
    stopTransition();
    activateLibrary(pushHistory);
    libraryFocus();
  }
  function showHome(pushHistory) {
    const returningFromLibrary = home.hidden;
    stopTransition();
    libraryView.querySelectorAll('dialog[open]').forEach((dialog) => dialog.close());
    if (library && typeof library.setActive === 'function') library.setActive(false);
    libraryView.hidden = true;
    libraryView.inert = true;
    home.hidden = false;
    document.body.dataset.view = 'home';
    $('home-status').textContent = '';
    if (pushHistory && location.hash) history.pushState({ motionLabView: 'home' }, '', location.pathname + location.search);
    window.scrollTo(0, 0);
    renderHome();
    if (returningFromLibrary) $('home-enter').focus({ preventScroll: true });
  }
  function compile(gl, type, source) {
    const shader = gl.createShader(type);
    if (!shader) throw new Error('Shader unavailable');
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
      gl.deleteShader(shader);
      throw new Error('Shader compilation failed');
    }
    return shader;
  }
  function link(gl, fragment) {
    let vertex = null, shader = null, program = null;
    try {
      vertex = compile(gl, gl.VERTEX_SHADER, 'attribute vec2 position;varying vec2 uv;void main(){uv=(position+1.0)*0.5;gl_Position=vec4(position,0.0,1.0);}');
      shader = compile(gl, gl.FRAGMENT_SHADER, fragment);
      program = gl.createProgram();
      if (!program) throw new Error('Program unavailable');
      gl.attachShader(program, vertex);
      gl.attachShader(program, shader);
      gl.bindAttribLocation(program, 0, 'position');
      gl.linkProgram(program);
      if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error('Shader linking failed');
      return program;
    } catch (error) {
      if (program) gl.deleteProgram(program);
      throw error;
    } finally {
      if (vertex) gl.deleteShader(vertex);
      if (shader) gl.deleteShader(shader);
    }
  }
  async function snapshot(width, height, generation) {
    const svgNS = 'http://www.w3.org/2000/svg', htmlNS = 'http://www.w3.org/1999/xhtml';
    const svg = document.createElementNS(svgNS, 'svg');
    svg.setAttribute('width', String(innerWidth));
    svg.setAttribute('height', String(innerHeight));
    const foreign = document.createElementNS(svgNS, 'foreignObject');
    foreign.setAttribute('width', '100%');
    foreign.setAttribute('height', '100%');
    const wrapper = document.createElementNS(htmlNS, 'div');
    wrapper.style.width = innerWidth + 'px';
    wrapper.style.height = innerHeight + 'px';
    const bodyStyle = getComputedStyle(document.body);
    wrapper.style.fontFamily = bodyStyle.fontFamily;
    wrapper.style.fontSize = bodyStyle.fontSize;
    // Preserve a relative line height: a computed font shorthand would freeze
    // body pixels and change the spacing of larger collection counts.
    const lineHeight = parseFloat(bodyStyle.lineHeight) / parseFloat(bodyStyle.fontSize);
    wrapper.style.lineHeight = Number.isFinite(lineHeight) ? String(lineHeight) : 'normal';
    const style = document.createElementNS(htmlNS, 'style');
    style.textContent = state.styles + '\n*,*::before,*::after{animation:none!important;transition:none!important}';
    const clone = home.cloneNode(true);
    clone.removeAttribute('inert');
    clone.removeAttribute('aria-busy');
    clone.style.cssText = 'position:relative;inset:0;overflow:hidden;width:' + innerWidth + 'px;height:' + innerHeight + 'px;min-height:' + innerHeight + 'px;';
    // SVG image decoding does not retain an element's scrollTop. Recreate the
    // visible viewport while preserving the children's absolute positioning.
    const scrollStage = document.createElementNS(htmlNS, 'div');
    scrollStage.style.cssText = 'position:relative;width:100%;height:100%;transform:translateY(' + (-home.scrollTop) + 'px)';
    scrollStage.append(...clone.childNodes);
    clone.append(scrollStage);
    clone.querySelector('.home-chart-svg').style.visibility = 'hidden';
    // The snapshot is confined to our own static home UI. Serialize text safely;
    // remove executable/embedded/resource elements and event attributes anyway.
    clone.querySelectorAll('script,iframe,object,embed,img,image,foreignObject').forEach(node => node.remove());
    for (const node of [clone, ...clone.querySelectorAll('*')]) {
      for (const attribute of [...node.attributes]) {
        if (/^on/i.test(attribute.name) || ['href','src','srcset','srcdoc'].includes(attribute.name)) node.removeAttribute(attribute.name);
      }
    }
    for (const selector of ['.home-field','.home-border','.home-title','.home-chart-orbit']) {
      const current = home.querySelector(selector), frozen = clone.querySelector(selector);
      const computed = getComputedStyle(current);
      for (const property of ['background-size','background-position','transform']) frozen.style.setProperty(property, computed.getPropertyValue(property));
    }
    wrapper.append(style, clone);foreign.append(wrapper);svg.append(foreign);
    const serialized = new XMLSerializer().serializeToString(svg);
    if (serialized.length > 2000000) throw new Error('Home snapshot too large');
    const image = new Image();
    await new Promise((resolve,reject) => {
      const timeout = setTimeout(() => {image.onload=image.onerror=null;image.src='';reject(new Error('Snapshot timed out'));},1200);
      image.onload = () => {clearTimeout(timeout);resolve();};
      image.onerror = () => {clearTimeout(timeout);reject(new Error('Snapshot unavailable'));};
      image.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(serialized);
    });
    if (generation !== state.generation || !state.entering) throw new Error('Transition cancelled');
    const canvas = document.createElement('canvas');canvas.width=width;canvas.height=height;
    const context = canvas.getContext('2d');
    if (!context) throw new Error('Snapshot unavailable');
    context.drawImage(image,0,0,width,height);
    image.src='';
    return canvas;
  }
  async function makePipeline(generation) {
    const {event,warp} = state.source;
    const canvas = document.createElement('canvas');
    const scale = Math.min(1,1536/innerWidth,1536/innerHeight,Math.sqrt(1500000/(innerWidth*innerHeight)));
    canvas.width=Math.max(1,Math.round(innerWidth*scale));canvas.height=Math.max(1,Math.round(innerHeight*scale));
    const captured = await snapshot(canvas.width,canvas.height,generation);
    const gl = canvas.getContext('webgl',{alpha:true,antialias:false,depth:false,stencil:false,premultipliedAlpha:false});
    if (!gl) return null;
    const p={gl,canvas,width:canvas.width,height:canvas.height,buffer:null,program:null,horizonProgram:null,homeTexture:null,horizonTexture:null,framebuffer:null,horizonFrame:-1};
    try {
      // Keep original records immutable. The application host only substitutes
      // these exact Radiant macros for real resolution, center, scale and time.
      let horizon=event.code;
      const macros={u_time:'(ml_elapsed * 1.5)',u_res:'(ml_horizonResolution)',u_bhCenter:'(vec2(0.5))',u_bhScale:'(0.52)'};
      for (const [name,value] of Object.entries(macros)) {
        const pattern=new RegExp('^#define '+name+'[^\\n]*$','m');
        if (!pattern.test(horizon)) throw new Error('Unexpected Event Horizon host');
        horizon=horizon.replace(pattern,'#define '+name+' '+value);
      }
      p.horizonProgram=link(gl,'precision highp float;uniform float ml_elapsed;uniform vec2 ml_horizonResolution;\n'+horizon+'\nvoid main(){gl_FragColor=transition(vec2(0.0));}');
      const centered=warp.code.replace('p - vec2(.5)','p - ml_center');
      if (centered===warp.code) throw new Error('Unexpected parametric source');
      p.program=link(gl,state.fragment+'\n'+centered);
      p.buffer=gl.createBuffer();if (!p.buffer) throw new Error('Buffer unavailable');
      gl.bindBuffer(gl.ARRAY_BUFFER,p.buffer);
      gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,-1,1,1,-1,1,1]),gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);
      function texture(unit) {
        const result=gl.createTexture();if (!result) throw new Error('Texture unavailable');
        gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,result);
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
        return result;
      }
      p.homeTexture=texture(0);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
      gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,captured);
      captured.width=captured.height=1;
      p.horizonTexture=texture(1);
      p.horizonSize=innerWidth<=650?128:192;
      gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,p.horizonSize,p.horizonSize,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
      p.framebuffer=gl.createFramebuffer();if (!p.framebuffer) throw new Error('Framebuffer unavailable');
      gl.bindFramebuffer(gl.FRAMEBUFFER,p.framebuffer);
      gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,p.horizonTexture,0);
      if (gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE) throw new Error('Horizon buffer unavailable');
      gl.bindFramebuffer(gl.FRAMEBUFFER,null);
      p.uniforms=Object.fromEntries(['ml_home','ml_horizon','ml_resolution','ml_center','ml_radius','ml_elapsed','progress','a','b','amplitude','smoothness'].map(name=>[name,gl.getUniformLocation(p.program,name)]));
      p.horizonTime=gl.getUniformLocation(p.horizonProgram,'ml_elapsed');
      p.horizonResolution=gl.getUniformLocation(p.horizonProgram,'ml_horizonResolution');
      canvas.className='home-transition-canvas';canvas.setAttribute('aria-hidden','true');
      canvas.addEventListener('webglcontextlost',event=>{event.preventDefault();if(state.pipeline===p&&state.entering)showLibrary(true);});
      if (generation!==state.generation || !state.entering) {releasePipeline(p);return null;}
      document.body.append(canvas);
      return p;
    } catch (_) {releasePipeline(p);return null;}
  }
  function drawTransition(elapsed) {
    const p=state.pipeline,gl=p.gl;
    const frame=Math.floor(elapsed*15);
    if (elapsed>=0.65 && elapsed<4.85 && frame!==p.horizonFrame) {
      gl.bindFramebuffer(gl.FRAMEBUFFER,p.framebuffer);gl.viewport(0,0,p.horizonSize,p.horizonSize);
      gl.useProgram(p.horizonProgram);gl.uniform1f(p.horizonTime,elapsed);gl.uniform2f(p.horizonResolution,p.horizonSize,p.horizonSize);
      gl.drawArrays(gl.TRIANGLES,0,6);p.horizonFrame=frame;
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,p.width,p.height);gl.useProgram(p.program);
    gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,p.homeTexture);
    gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,p.horizonTexture);
    const u=p.uniforms,progress=Math.max(0,Math.min(1,(elapsed-2.05)/2.55));
    gl.uniform1i(u.ml_home,0);gl.uniform1i(u.ml_horizon,1);
    gl.uniform2f(u.ml_resolution,innerWidth,innerHeight);gl.uniform2f(u.ml_center,origin.x,origin.y);
    gl.uniform1f(u.ml_radius,origin.radius);gl.uniform1f(u.ml_elapsed,elapsed);gl.uniform1f(u.progress,progress);
    gl.uniform1f(u.a,4);gl.uniform1f(u.b,1);gl.uniform1f(u.amplitude,16);gl.uniform1f(u.smoothness,4);
    gl.drawArrays(gl.TRIANGLES,0,6);
    if (gl.getError()!==gl.NO_ERROR) throw new Error('Transition render failed');
    home.dataset.transitionFrames=String(++state.framesRendered);
  }
  const ready = library && library.ready && typeof library.ready.then === 'function' ? library.ready : Promise.resolve(null);
  function acceptCatalog(data) {
    if (composition(data?.stats)) {
      state.stats = data.stats;
      state.statsStatus = 'ready';
      state.statsFromCatalog = true;
    }
    renderHome();
  }
  ready.then(acceptCatalog).catch(() => {});
  document.addEventListener('motionlab:catalog-ready',(event)=>acceptCatalog(event.detail));
  async function readHomeText(path, maximum, signal) {
    const response = await fetch(path, { signal });
    if (!response.ok) throw new Error('Home asset unavailable');
    const reader = response.body?.getReader();
    if (!reader) {
      const body = await response.text();
      if (body.length > maximum) throw new Error('Home asset too large');
      return body;
    }
    const decoder = new TextDecoder();
    let bytes = 0, body = '';
    for (;;) {
      const { done, value } = await reader.read();
      if (done) return body + decoder.decode();
      bytes += value.byteLength;
      if (bytes > maximum) {
        await reader.cancel();
        throw new Error('Home asset too large');
      }
      body += decoder.decode(value, { stream: true });
    }
  }
  async function loadFeatured() {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 5000);
    try {
      const payload = JSON.parse(await readHomeText('./home-featured.json', FEATURED_BYTES, controller.signal));
      if (payload?.version !== 1 || !Array.isArray(payload.items) || payload.items.length > featuredSlots.size) return null;
      const items = new Map();
      for (const item of payload.items) {
        if (!featuredSlots.has(item?.id) || items.has(item.id) || item.kind !== 'code' || item.language !== 'css'
            || item.license !== 'MIT' || item.preview?.type !== 'css' || item.analysis?.domain !== 'motion'
            || typeof item.code !== 'string' || !item.code) return null;
        items.set(item.id, item);
      }
      return items;
    } catch {
      return null;
    } finally {
      clearTimeout(timeout);
    }
  }
  function stopFeatured() {
    for (const slot of featuredSlots.values()) {
      if (!slot?.firstElementChild) continue;
      slot.firstElementChild.destroy?.();
      slot.replaceChildren();
    }
  }
  async function syncFeatured() {
    if (!canPlayFeatured()) {
      stopFeatured();
      return;
    }
    const engine = window.MotionPreview;
    if (!engine || !featuredSlots.size) return;
    const request = featuredSource ??= loadFeatured();
    const items = await request;
    if (!items) {
      if (featuredSource === request) featuredSource = null;
      return;
    }
    if (!canPlayFeatured()) return;
    for (const [id, item] of items) {
      const slot = featuredSlots.get(id);
      if (slot && !slot.firstElementChild) {
        slot.append(engine.create(item, { compact: true, lazy: true, paused: false, lang: state.lang }));
      }
    }
  }
  async function loadComposition() {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 15000);
    try {
      const payload = JSON.parse(await readHomeText('./catalog-stats.json', 65536, controller.signal));
      const stats = payload?.stats;
      if (!composition(stats)) throw new Error('Invalid composition');
      if (!state.statsFromCatalog) { state.stats = stats; state.statsStatus = 'ready'; }
    } catch (_) {
      if (!state.stats) state.statsStatus = 'error';
    } finally {
      clearTimeout(timeout);
      renderComposition();
    }
  }
  loadComposition();
  async function loadTransition() {
    const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),10000);
    const read = (path, maximum) => readHomeText(path, maximum, controller.signal);
    try {
      const [json,fragment,mainStyle,homeStyle]=await Promise.all([
        read('./home-transition.json',65536),read('./home-transition.glsl',20000),read('./styles.css',160000),read('./home.css',40000)]);
      const payload=JSON.parse(json);
      if(payload?.version!==2 || payload.durationMs!==DURATION_MS || !Array.isArray(payload.items) || payload.items.length!==2)throw new Error('Invalid transition');
      const items=new Map(payload.items.map(item=>[item?.id,item]));
      for(const id of [EVENT_ID,WARP_ID]){
        const item=items.get(id);
        if(!item || item.kind!=='code' || item.language!=='glsl' || item.license!=='MIT' || typeof item.licenseText!=='string' || !item.licenseText.includes('Permission is hereby granted') || typeof item.code!=='string' || item.code.length>20000)throw new Error('Invalid transition source');
      }
      state.source={event:items.get(EVENT_ID),warp:items.get(WARP_ID)};
      state.fragment=fragment;state.styles=mainStyle+'\n'+homeStyle;
      home.dataset.transitionSource=EVENT_ID+' '+WARP_ID;
    } catch (_) {state.source=null;home.dataset.transitionSource='unavailable';}
    finally {clearTimeout(timeout);}
  }
  let sourceReady = null;
  function transitionReady() {
    if (!sourceReady) sourceReady = loadTransition();
    return sourceReady;
  }
  function enterWithFade() {
    const duration = 300, midpoint = 140;
    state.entering = true;
    stopFeatured();
    state.framesRendered = 0;
    const generation = ++state.generation, started = performance.now();
    home.dataset.entering = 'true';
    home.dataset.transition = 'fade';
    home.dataset.transitionSource = 'css-fade';
    home.dataset.transitionDuration = String(duration);
    home.dataset.transitionStarted = String(started);
    home.dataset.transitionFrames = '0';
    home.dataset.transitionPhase = 'fade-out';
    home.inert = true;
    home.setAttribute('aria-busy', 'true');
    $('home-enter').setAttribute('aria-disabled', 'true');
    $('home-status').textContent = t('entering');
    const curtain = document.createElement('div');
    curtain.className = 'home-fade-curtain';
    curtain.setAttribute('aria-hidden', 'true');
    document.body.append(curtain);
    state.curtain = curtain;
    state.midpoint = setTimeout(() => {
      if (generation !== state.generation || !state.entering) return;
      activateLibrary(true);
      libraryView.inert = true;
      home.dataset.transitionPhase = 'fade-in';
      curtain.dataset.phase = 'in';
    }, midpoint);
    state.deadline = setTimeout(() => {
      if (generation !== state.generation || !state.entering) return;
      home.dataset.transitionElapsed = String(performance.now() - started);
      showLibrary(true);
    }, duration);
  }
  function enterLibrary(event) {
    event.preventDefault();
    if(state.entering)return;
    if(!library || typeof library.setActive!=='function'){location.assign('./library.html');return;}
    if(motionIsPaused()){home.dataset.transition='skipped';showLibrary(true);return;}
    if(lowPerformance()){enterWithFade();return;}
    state.entering=true;state.framesRendered=0;stopFeatured();
    const generation=++state.generation,started=performance.now();
    origin=geometry();
    home.dataset.entering='true';home.dataset.transition='event-horizon-parametric';home.dataset.transitionDuration=String(DURATION_MS);
    home.dataset.transitionSource=EVENT_ID+' '+WARP_ID;
    home.dataset.transitionStarted=String(started);home.dataset.transitionFrames='0';
    home.inert=true;home.setAttribute('aria-busy','true');
    $('home-enter').setAttribute('aria-disabled','true');$('home-status').textContent=t('entering');
    library.setActive(true);libraryView.hidden=false;libraryView.inert=true;
    const core=document.createElement('span');core.className='home-singularity';core.setAttribute('aria-hidden','true');document.body.append(core);
    let frame=-1;
    function finish(){if(generation===state.generation&&state.entering){home.dataset.transitionElapsed=String(performance.now()-started);showLibrary(true);}}
    state.deadline=setTimeout(finish,DURATION_MS);
    transitionReady().then(()=>{
      if(generation!==state.generation||!state.entering)return null;
      if(!state.source)throw new Error('Transition unavailable');
      return makePipeline(generation);
    }).then(p=>{
      if(generation!==state.generation||!state.entering){releasePipeline(p);return;}
      state.pipeline=p;
      if(p){home.style.transform='';home.style.transformOrigin='';}
      else home.dataset.transition='dom-fallback';
    }).catch(()=>{if(generation===state.generation&&state.entering)home.dataset.transition='dom-fallback';});
    function tick(time){
      if(generation!==state.generation||!state.entering)return;
      const elapsed=Math.min(5,(time-started)/1000),fill=Math.min(1,elapsed/0.85);
      home.dataset.transitionPhase=elapsed<0.85?'chart-collapse':elapsed<2.05?'event-horizon':elapsed<4.55?'absorption':'reveal';
      chart.style.opacity=String(1-fill);
      core.style.left=(origin.x*innerWidth)+'px';core.style.top=((1-origin.y)*innerHeight)+'px';
      core.style.width=core.style.height=(origin.radius*innerHeight*2)+'px';core.style.transform='translate(-50%,-50%) scale('+fill+')';
      const next=Math.floor(elapsed*30);
      if(state.pipeline){
        core.hidden=true;
        if(next!==frame){try{drawTransition(elapsed);frame=next;}catch(_){finish();return;}}
        if(elapsed>=2.05){home.style.opacity='0';}
      }else if(elapsed>=2.05){
        // Keep the same five-second deadline even without GPU/snapshot support.
        const progress=Math.min(1,(elapsed-2.05)/2.55);
        home.style.transformOrigin=(origin.x*100)+'% '+((1-origin.y)*100)+'%';
        home.style.transform='rotate('+(progress*progress*200)+'deg) scale('+Math.max(0.002,Math.pow(1-progress,2.6))+')';
        home.style.opacity=String(1-progress);
      }
      if(elapsed>=5){finish();return;}
      state.frame=requestAnimationFrame(tick);
    }
    state.frame=requestAnimationFrame(tick);
  }
  $('home-enter').addEventListener('click',enterLibrary);
  $('home-search').addEventListener('submit', (event) => {
    event.preventDefault();
    const destination = new URL('./library.html', location.href);
    destination.searchParams.set('lang', state.lang);
    const query = $('home-search-input').value.trim().slice(0, 200);
    if (query) destination.searchParams.set('q', query);
    location.assign(destination.href);
  });
  for(const name of ['wheel','touchmove'])home.addEventListener(name,event=>{if(state.entering)event.preventDefault();},{passive:false});
  window.addEventListener('resize',()=>{if(state.entering)origin=geometry();});
  $('home-pause').addEventListener('click',() => {
    if (reduced.matches) return;
    state.paused = !motionIsPaused();
    window.MotionControls?.rememberPause(state.paused);
    renderHome();
    if (state.entering) showLibrary(true);
  });
  $('home-language').addEventListener('click',() => {
    state.lang=state.lang==='ko'?'en':'ko';
    if (library && typeof library.setLanguage==='function') library.setLanguage(state.lang);
    renderHome();
  });
  function syncLanguage(event) {
    const lang=event.detail && event.detail.lang;
    if (!['ko','en'].includes(lang) || lang===state.lang) return;
    state.lang=lang;
    renderHome();
  }
  window.addEventListener('motionlab:language',syncLanguage);
  document.addEventListener('motionlab:language',syncLanguage);
  reduced.addEventListener('change',()=> {
    if (reduced.matches) {
      state.paused=true;
      if (state.entering) showLibrary(true);
    }
    renderHome();
  });
  document.addEventListener('motionlab:pause-preference', () => {
    if (state.entering && motionIsPaused()) showLibrary(true);
    if (!home.hidden) renderHome();
  });
  document.addEventListener('keydown',(event)=> {
    if (home.hidden || state.entering || event.defaultPrevented || event.isComposing || event.ctrlKey || event.metaKey || event.altKey) return;
    const target = event.target;
    if (target.isContentEditable || target.closest?.('input, textarea, select')) return;
    if (event.key === '/') {
      const search = $('home-search-input');
      if (!search) return;
      event.preventDefault();
      home.querySelector('[data-keyboard-help][open]')?.removeAttribute('open');
      search.focus();
    } else if (event.key === 'Enter' && [document.body, document.documentElement, home].includes(target)) {
      event.preventDefault();
      $('home-enter').focus();
      $('home-enter').click();
    }
  },true);
  libraryView.querySelector('.brand')?.addEventListener('click',(event)=> { event.preventDefault();showHome(true); });
  function applyRoute() {
    if (libraryRoute()) {
      if (!home.hidden) showLibrary(false);
    } else if (!location.hash || location.hash==='#home') showHome(false);
  }
  window.addEventListener('popstate',applyRoute);
  window.addEventListener('hashchange',applyRoute);
  window.addEventListener('pagehide',()=>{stopFeatured();stopTransition();});
  document.addEventListener('visibilitychange', () => { void syncFeatured(); });
  document.addEventListener('motionlab:performance-change',() => {
    if (state.entering) showLibrary(true);
    renderHome();
  });
  window.addEventListener('pageshow',(event)=> { if (event.persisted) applyRoute(); });
  renderHome();
  if (libraryRoute()) showLibrary(false);
  else showHome(false);
})();

