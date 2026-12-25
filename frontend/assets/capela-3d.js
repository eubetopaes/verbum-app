// Capela da Palavra — experiência Three.js do Verbum.
// Cena 3D navegável ligada à Lectio Divina: Bíblia aberta no ambão,
// terço interativo conta a conta, velas com intenção, vitral e dia/noite.
// Carrega preguiçosamente só quando o cartão entra na tela; se WebGL ou a
// CDN falharem, o cartão mostra o fallback estático sem quebrar o app.
(function () {
  'use strict';
  var root = document.getElementById('capela3d');
  if (!root) return;
  var stage = root.querySelector('.capela-stage');
  var statusEl = root.querySelector('.capela-status');
  var stepCard = root.querySelector('.capela-step-card');
  var beadLabel = root.querySelector('.capela-bead-label');
  var intentionInput = root.querySelector('.capela-intention');
  var intentionLabel = root.querySelector('.capela-intention-label');
  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var saveData = !!(navigator.connection && navigator.connection.saveData);
  var started = false;

  function setStatus(msg) { if (statusEl) statusEl.textContent = msg; }

  var STEPS = [
    { name: 'Lectio', text: 'Leia o Evangelho devagar, em voz alta se puder. Deixe a Palavra entrar pelos ouvidos e pelo coração.', cam: [0, 2.2, 4.6], look: [0, 1.15, 0] },
    { name: 'Meditatio', text: 'Volte à frase que tocou você. O que Deus está dizendo a você hoje, nesta palavra?', cam: [-3.4, 2.6, 3.4], look: [0, 1.6, -1.2] },
    { name: 'Oratio', text: 'Responda a Deus com suas próprias palavras: agradeça, peça, entregue. Acenda uma vela pela sua intenção.', cam: [3.2, 1.7, 3.6], look: [1.9, 0.9, 0.4] },
    { name: 'Contemplatio', text: 'Silencie. Não é hora de falar nem de pensar: apenas permaneça na presença de Deus.', cam: [0, 3.6, 7.6], look: [0, 1.2, -0.6] }
  ];

  function init(THREE) {
    var renderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch (e) { throw new Error('webgl'); }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    stage.appendChild(renderer.domElement);
    renderer.domElement.setAttribute('aria-label', 'Capela 3D interativa. Arraste para girar, pinçe para aproximar.');

    var scene = new THREE.Scene();
    scene.background = new THREE.Color(0x101d3a);
    scene.fog = new THREE.Fog(0x101d3a, 12, 26);
    var camera = new THREE.PerspectiveCamera(42, 1, 0.1, 60);
    camera.position.set(0, 3.4, 8.4);

    var MAT = {
      cream: new THREE.MeshStandardMaterial({ color: 0xf3ead6, roughness: 0.9 }),
      wall: new THREE.MeshStandardMaterial({ color: 0xe9dfc9, roughness: 0.95 }),
      navy: new THREE.MeshStandardMaterial({ color: 0x16264d, roughness: 0.85 }),
      gold: new THREE.MeshStandardMaterial({ color: 0xc9a45c, roughness: 0.35, metalness: 0.75 }),
      wood: new THREE.MeshStandardMaterial({ color: 0x6b4a2f, roughness: 0.8 }),
      woodDark: new THREE.MeshStandardMaterial({ color: 0x4a3120, roughness: 0.85 }),
      page: new THREE.MeshStandardMaterial({ color: 0xfbf4e2, roughness: 0.95, side: THREE.DoubleSide }),
      cover: new THREE.MeshStandardMaterial({ color: 0x5a1f24, roughness: 0.6 }),
      wax: new THREE.MeshStandardMaterial({ color: 0xf6ecd8, roughness: 0.55 }),
      leaf: new THREE.MeshStandardMaterial({ color: 0x3d6b45, roughness: 0.9 })
    };
    function box(w, h, d, mat, x, y, z, parent) {
      var m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
      m.position.set(x, y, z); m.castShadow = true; m.receiveShadow = true;
      (parent || scene).add(m); return m;
    }
    function cyl(rt, rb, h, mat, x, y, z, parent, seg) {
      var m = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg || 20), mat);
      m.position.set(x, y, z); m.castShadow = true; m.receiveShadow = true;
      (parent || scene).add(m); return m;
    }

    // Luzes
    var ambient = new THREE.AmbientLight(0xffe9c4, 0.55); scene.add(ambient);
    var sun = new THREE.DirectionalLight(0xffd9a0, 1.5);
    sun.position.set(-4, 7, 3); sun.castShadow = true;
    sun.shadow.mapSize.set(1024, 1024); scene.add(sun);
    var altarGlow = new THREE.PointLight(0xffc978, 1.1, 7); altarGlow.position.set(0, 2.1, 0.6); scene.add(altarGlow);
    var candleGlow = new THREE.PointLight(0xff9d4d, 0.0, 5); candleGlow.position.set(2.1, 1.2, 0.6); scene.add(candleGlow);

    // Chão e paredes (maquete aberta)
    var floor = box(9, 0.25, 7, MAT.woodDark, 0, -0.13, 0); floor.receiveShadow = true;
    box(8.4, 0.06, 6.4, new THREE.MeshStandardMaterial({ color: 0x7d2a33, roughness: 1 }), 0, 0.03, 0.2);
    box(9, 5.6, 0.3, MAT.wall, 0, 2.8, -3.4);
    box(0.3, 5.6, 7, MAT.wall, -4.5, 2.8, 0);
    box(9, 0.35, 0.45, MAT.gold, 0, 5.45, -3.35);
    // Colunas
    [-3.9, 3.9].forEach(function (x) {
      cyl(0.22, 0.26, 5.2, MAT.cream, x, 2.6, -3.0);
      box(0.62, 0.25, 0.62, MAT.gold, x, 5.15, -3.0);
      box(0.62, 0.25, 0.62, MAT.gold, x, 0.14, -3.0);
    });

    // Vitral (textura desenhada em canvas)
    function stainedGlassTexture() {
      var c = document.createElement('canvas'); c.width = 256; c.height = 512;
      var g = c.getContext('2d');
      var cols = ['#274690', '#7d2a33', '#c9a45c', '#3d6b8f', '#8f3d5a', '#e2c58a'];
      g.fillStyle = '#16264d'; g.fillRect(0, 0, 256, 512);
      for (var r = 0; r < 8; r++) for (var col = 0; col < 4; col++) {
        g.fillStyle = cols[(r * 4 + col * 3) % cols.length];
        g.beginPath();
        g.moveTo(32 + col * 64, 16 + r * 64);
        g.lineTo(64 + col * 64, 48 + r * 64);
        g.lineTo(32 + col * 64, 80 + r * 64);
        g.lineTo(col * 64, 48 + r * 64);
        g.closePath(); g.fill();
        g.strokeStyle = 'rgba(20,16,8,0.85)'; g.lineWidth = 4; g.stroke();
      }
      g.fillStyle = '#f3ead6';
      g.beginPath(); g.arc(128, 150, 52, 0, Math.PI * 2); g.fill();
      g.fillStyle = '#c9a45c';
      g.fillRect(120, 92, 16, 116); g.fillRect(88, 126, 80, 16);
      var t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
    }
    var glassMat = new THREE.MeshBasicMaterial({ map: stainedGlassTexture(), transparent: true, opacity: 0.96 });
    var glass = new THREE.Mesh(new THREE.PlaneGeometry(2.3, 4.2), glassMat);
    glass.position.set(0, 2.9, -3.22); scene.add(glass);
    box(2.55, 4.45, 0.1, MAT.woodDark, 0, 2.9, -3.3);
    glass.position.z = -3.23;
    // Feixe de luz do vitral
    var beam = new THREE.Mesh(
      new THREE.ConeGeometry(1.9, 5.4, 24, 1, true),
      new THREE.MeshBasicMaterial({ color: 0xffd9a0, transparent: true, opacity: 0.10, depthWrite: false, side: THREE.DoubleSide })
    );
    beam.position.set(0, 2.2, -1.1); beam.rotation.x = 1.05; scene.add(beam);

    // Ambão com Bíblia aberta
    var ambo = new THREE.Group(); ambo.position.set(0, 0, 0.1); scene.add(ambo);
    cyl(0.16, 0.3, 1.05, MAT.wood, 0, 0.53, 0, ambo);
    box(0.85, 0.1, 0.85, MAT.woodDark, 0, 0.05, 0, ambo);
    var desk = box(1.5, 0.09, 1.05, MAT.wood, 0, 1.12, 0, ambo); desk.rotation.x = -0.32;
    var book = new THREE.Group(); book.position.set(0, 1.24, 0.02); book.rotation.x = -0.32; ambo.add(book);
    var coverL = box(0.66, 0.045, 0.92, MAT.cover, -0.33, 0, 0, book); coverL.rotation.z = 0.10;
    var coverR = box(0.66, 0.045, 0.92, MAT.cover, 0.33, 0, 0, book); coverR.rotation.z = -0.10;
    function pageTexture() {
      var c = document.createElement('canvas'); c.width = 128; c.height = 176;
      var g = c.getContext('2d');
      g.fillStyle = '#fbf4e2'; g.fillRect(0, 0, 128, 176);
      g.fillStyle = '#8a6d3b'; g.fillRect(14, 14, 100, 5);
      g.fillStyle = 'rgba(60,48,32,0.75)';
      for (var i = 0; i < 15; i++) g.fillRect(14, 34 + i * 9, 84 + ((i * 37) % 18), 3);
      var t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
    }
    var pageMat = new THREE.MeshStandardMaterial({ map: pageTexture(), roughness: 0.95, side: THREE.DoubleSide });
    var pageL = new THREE.Mesh(new THREE.PlaneGeometry(0.6, 0.86, 8, 1), pageMat);
    pageL.rotation.x = -Math.PI / 2; pageL.rotation.z = 0.10; pageL.position.set(-0.31, 0.045, 0); book.add(pageL);
    var pageR = pageL.clone(); pageR.rotation.z = -0.10; pageR.position.x = 0.31; book.add(pageR);
    // Cruz dourada atrás do ambão
    var cross = new THREE.Group(); cross.position.set(0, 2.0, -2.55); scene.add(cross);
    box(0.09, 1.15, 0.09, MAT.gold, 0, 0, 0, cross);
    box(0.62, 0.09, 0.09, MAT.gold, 0, 0.24, 0, cross);

    // Terço 3D interativo (50 contas + cruz), sobre suporte à esquerda
    var rosary = new THREE.Group(); rosary.position.set(-2.15, 1.55, 0.55); rosary.rotation.x = 0.18; scene.add(rosary);
    cyl(0.05, 0.09, 1.5, MAT.woodDark, 0, -0.85, -0.15, rosary);
    var beads = [];
    var beadGeo = new THREE.SphereGeometry(0.075, 14, 12);
    for (var i = 0; i < 50; i++) {
      var a = (i / 50) * Math.PI * 2;
      var big = (i % 10 === 0);
      var bm = new THREE.MeshStandardMaterial({ color: big ? 0x7d2a33 : 0x2a3d6e, roughness: 0.4, metalness: 0.25, emissive: 0x000000 });
      var bead = new THREE.Mesh(beadGeo, bm);
      bead.position.set(Math.sin(a) * 0.78, Math.cos(a) * 0.95, 0);
      if (big) bead.scale.setScalar(1.35);
      bead.castShadow = true;
      rosary.add(bead); beads.push(bead);
    }
    var rCross = new THREE.Group(); rCross.position.set(0, -1.28, 0); rosary.add(rCross);
    box(0.07, 0.42, 0.07, MAT.gold, 0, 0, 0, rCross);
    box(0.28, 0.07, 0.07, MAT.gold, 0, 0.08, 0, rCross);
    var beadIndex = -1;
    function highlightBead() {
      beads.forEach(function (b, idx) {
        var on = idx === beadIndex;
        b.material.emissive.setHex(on ? 0xffb84d : 0x000000);
        var base = (idx % 10 === 0) ? 1.35 : 1;
        b.scale.setScalar(on ? base * 1.7 : base);
      });
      if (beadLabel) {
        beadLabel.textContent = beadIndex < 0
          ? 'Terço: toque em “Próxima conta” para começar a dezena.'
          : 'Conta ' + (beadIndex + 1) + ' de 50 · ' + (Math.floor(beadIndex / 10) + 1) + 'ª dezena' + ((beadIndex % 10 === 0) ? ' · Pai-Nosso' : ' · Ave-Maria');
      }
    }

    // Velas com intenção (à direita)
    var candles = [];
    var stand = new THREE.Group(); stand.position.set(2.15, 0, 0.55); scene.add(stand);
    box(1.15, 0.09, 0.7, MAT.woodDark, 0, 0.72, 0, stand);
    [[-0.48, -0.26], [0.48, -0.26], [-0.48, 0.26], [0.48, 0.26]].forEach(function (p) {
      cyl(0.035, 0.035, 0.72, MAT.woodDark, p[0], 0.36, p[1], stand);
    });
    var flameMat = new THREE.MeshBasicMaterial({ color: 0xffc978, transparent: true, opacity: 0.95 });
    for (var ci = 0; ci < 6; ci++) {
      var cx = -0.38 + (ci % 3) * 0.38, cz = ci < 3 ? -0.16 : 0.16;
      var h = 0.32 + (ci % 3) * 0.09;
      cyl(0.075, 0.085, h, MAT.wax, cx, 0.77 + h / 2, cz, stand);
      cyl(0.1, 0.12, 0.04, MAT.gold, cx, 0.79, cz, stand);
      var flame = new THREE.Mesh(new THREE.ConeGeometry(0.045, 0.17, 10), flameMat.clone());
      flame.position.set(cx, 0.85 + h, cz); flame.visible = false; stand.add(flame);
      candles.push(flame);
    }
    var litCount = 0;
    function updateCandles() {
      candles.forEach(function (f, idx) { f.visible = idx < litCount; });
      candleGlow.intensity = litCount * 0.35;
    }

    // Bancos, plantas, poeira de luz
    [-1.9, 1.9].forEach(function (x) {
      [1.9, 2.75].forEach(function (z) {
        box(1.7, 0.12, 0.45, MAT.wood, x, 0.48, z);
        box(1.7, 0.5, 0.1, MAT.wood, x, 0.85, z + 0.24);
        box(0.12, 0.48, 0.42, MAT.woodDark, x - 0.72, 0.24, z);
        box(0.12, 0.48, 0.42, MAT.woodDark, x + 0.72, 0.24, z);
      });
    });
    [[-3.7, 1.6], [3.7, 1.6], [-3.7, -2.2], [3.7, -2.2]].forEach(function (p) {
      cyl(0.24, 0.18, 0.42, MAT.cover, p[0], 0.21, p[1]);
      var bush = new THREE.Mesh(new THREE.IcosahedronGeometry(0.42, 1), MAT.leaf);
      bush.position.set(p[0], 0.78, p[1]); bush.castShadow = true; scene.add(bush);
    });
    var dustGeo = new THREE.BufferGeometry();
    var dustPos = new Float32Array(240 * 3);
    for (var di = 0; di < 240; di++) {
      dustPos[di * 3] = (Math.random() - 0.5) * 7;
      dustPos[di * 3 + 1] = Math.random() * 4.4 + 0.3;
      dustPos[di * 3 + 2] = (Math.random() - 0.5) * 5.4;
    }
    dustGeo.setAttribute('position', new THREE.BufferAttribute(dustPos, 3));
    var dust = new THREE.Points(dustGeo, new THREE.PointsMaterial({ color: 0xffe2ae, size: 0.035, transparent: true, opacity: 0.75, depthWrite: false }));
    scene.add(dust);

    // Câmera: órbita própria (arrastar/pinçar/roda) + voos entre passos
    var target = new THREE.Vector3(0, 1.35, -0.4);
    var spherical = new THREE.Spherical(8.6, 1.12, 0);
    var camGoal = null, lookGoal = null;
    function applyCamera() {
      var pos = new THREE.Vector3().setFromSpherical(spherical).add(target);
      camera.position.copy(pos); camera.lookAt(target);
    }
    function flyTo(step) {
      camGoal = new THREE.Vector3(step.cam[0], step.cam[1], step.cam[2]);
      lookGoal = new THREE.Vector3(step.look[0], step.look[1], step.look[2]);
      if (reduced) { camera.position.copy(camGoal); target.copy(lookGoal); syncSpherical(); camGoal = null; }
    }
    function syncSpherical() {
      var off = camera.position.clone().sub(target);
      spherical.setFromVector3(off);
      spherical.radius = Math.min(11, Math.max(3.2, spherical.radius));
      spherical.phi = Math.min(1.45, Math.max(0.55, spherical.phi));
    }
    var pointers = new Map(), pinchDist = 0;
    var el = renderer.domElement;
    el.style.touchAction = 'none';
    el.addEventListener('pointerdown', function (e) { pointers.set(e.pointerId, [e.clientX, e.clientY]); el.setPointerCapture(e.pointerId); camGoal = null; });
    el.addEventListener('pointermove', function (e) {
      if (!pointers.has(e.pointerId)) return;
      var prev = pointers.get(e.pointerId);
      pointers.set(e.pointerId, [e.clientX, e.clientY]);
      if (pointers.size === 1) {
        spherical.theta -= (e.clientX - prev[0]) * 0.005;
        spherical.phi -= (e.clientY - prev[1]) * 0.004;
        spherical.phi = Math.min(1.45, Math.max(0.55, spherical.phi));
        applyCamera();
      } else if (pointers.size === 2) {
        var pts = Array.from(pointers.values());
        var d = Math.hypot(pts[0][0] - pts[1][0], pts[0][1] - pts[1][1]);
        if (pinchDist > 0) {
          spherical.radius = Math.min(11, Math.max(3.2, spherical.radius * (pinchDist / d)));
          applyCamera();
        }
        pinchDist = d;
      }
    });
    function endPointer(e) { pointers.delete(e.pointerId); pinchDist = 0; }
    el.addEventListener('pointerup', endPointer);
    el.addEventListener('pointercancel', endPointer);
    el.addEventListener('wheel', function (e) {
      e.preventDefault(); camGoal = null;
      spherical.radius = Math.min(11, Math.max(3.2, spherical.radius + e.deltaY * 0.01));
      applyCamera();
    }, { passive: false });

    // Controles da interface
    var stepBtns = root.querySelectorAll('[data-capela-step]');
    function selectStep(idx) {
      stepBtns.forEach(function (b, i) { b.classList.toggle('active', i === idx); b.setAttribute('aria-pressed', i === idx ? 'true' : 'false'); });
      if (stepCard) stepCard.innerHTML = '<strong>' + STEPS[idx].name + '</strong><span>' + STEPS[idx].text + '</span>';
      flyTo(STEPS[idx]);
    }
    stepBtns.forEach(function (b, i) { b.addEventListener('click', function () { selectStep(i); }); });
    var nextBeadBtn = root.querySelector('.capela-next-bead');
    if (nextBeadBtn) nextBeadBtn.addEventListener('click', function () {
      beadIndex = (beadIndex + 1) % 50; highlightBead();
    });
    var resetBeadBtn = root.querySelector('.capela-reset-bead');
    if (resetBeadBtn) resetBeadBtn.addEventListener('click', function () { beadIndex = -1; highlightBead(); });
    var candleBtn = root.querySelector('.capela-light-candle');
    if (candleBtn) candleBtn.addEventListener('click', function () {
      litCount = litCount >= candles.length ? 0 : litCount + 1;
      updateCandles();
      var intention = intentionInput && intentionInput.value.trim();
      if (intentionLabel) {
        intentionLabel.textContent = litCount === 0
          ? 'Velas apagadas. Escreva uma intenção e acenda a primeira.'
          : (intention ? 'Vela acesa por: ' + intention : 'Vela acesa. Deus conhece a sua intenção.') + ' (' + litCount + ' de ' + candles.length + ')';
      }
    });
    var night = false;
    var dayNightBtn = root.querySelector('.capela-daynight');
    if (dayNightBtn) dayNightBtn.addEventListener('click', function () {
      night = !night;
      scene.background.setHex(night ? 0x070f24 : 0x101d3a);
      scene.fog.color.setHex(night ? 0x070f24 : 0x101d3a);
      sun.intensity = night ? 0.25 : 1.5;
      ambient.intensity = night ? 0.28 : 0.55;
      glassMat.opacity = night ? 0.55 : 0.96;
      beam.material.opacity = night ? 0.04 : 0.10;
      altarGlow.intensity = night ? 1.6 : 1.1;
      dayNightBtn.textContent = night ? '☀️ Dia' : '🌙 Noite';
    });

    function resize() {
      var w = stage.clientWidth || 320, h = stage.clientHeight || 380;
      renderer.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix();
    }
    resize();
    if (window.ResizeObserver) new ResizeObserver(resize).observe(stage);
    window.addEventListener('resize', resize);

    var visible = true, clock = new THREE.Clock();
    if (window.IntersectionObserver) {
      new IntersectionObserver(function (en) { visible = en[0].isIntersecting; }).observe(stage);
    }
    function animate() {
      requestAnimationFrame(animate);
      if (!visible || document.hidden) return;
      var t = clock.getElapsedTime();
      if (!reduced) {
        dust.rotation.y = t * 0.02;
        candles.forEach(function (f, i) {
          if (f.visible) { f.scale.y = 1 + Math.sin(t * 9 + i * 1.7) * 0.18; f.rotation.z = Math.sin(t * 7 + i) * 0.08; }
        });
        altarGlow.intensity = (night ? 1.6 : 1.1) + Math.sin(t * 2.2) * 0.12;
        rosary.rotation.y = Math.sin(t * 0.35) * 0.08;
      }
      if (camGoal) {
        camera.position.lerp(camGoal, 0.045);
        target.lerp(lookGoal, 0.045);
        camera.lookAt(target);
        if (camera.position.distanceTo(camGoal) < 0.03) { syncSpherical(); camGoal = null; }
      }
      renderer.render(scene, camera);
    }
    applyCamera();
    selectStep(3);
    highlightBead();
    updateCandles();
    animate();
    root.classList.add('capela-ready');
    setStatus('Arraste para girar · pinçe para aproximar · toque nos passos da Lectio');
  }

  function load() {
    if (started) return; started = true;
    if (saveData) { setStatus('Economia de dados ativa: a capela 3D não foi carregada.'); root.classList.add('capela-fallback'); return; }
    setStatus('Preparando a capela…');
    import('https://unpkg.com/three@0.160.0/build/three.module.js')
      .then(init)
      .catch(function () {
        root.classList.add('capela-fallback');
        setStatus('Não foi possível carregar a capela 3D neste aparelho. O restante do Verbum segue normal.');
      });
  }
  if (window.IntersectionObserver) {
    var io = new IntersectionObserver(function (en) {
      if (en[0].isIntersecting) { io.disconnect(); load(); }
    }, { rootMargin: '240px' });
    io.observe(root);
  } else { load(); }
})();
