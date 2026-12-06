async function startViewer() {
  const container = document.getElementById("rose-viewer");
  const canvas = document.getElementById("rose-canvas");
  const status = document.getElementById("viewer-status");
  const rotateButton = document.getElementById("rotate-toggle");
  const resetButton = document.getElementById("reset-view");

  try {
    const [THREE, { OrbitControls }, { GLTFLoader }] = await Promise.all([
      import("three"),
      import("three/addons/controls/OrbitControls.js"),
      import("three/addons/loaders/GLTFLoader.js"),
    ]);

    const scene = new THREE.Scene();
    scene.background = null;

    const camera = new THREE.PerspectiveCamera(36, 1, 0.01, 1000);
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
    renderer.setClearColor(0x000000, 0);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.15;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    scene.add(new THREE.HemisphereLight(0xffeadb, 0x415340, 2.2));
    const keyLight = new THREE.DirectionalLight(0xffd0b4, 3.2);
    keyLight.position.set(-2, 9, 2);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.set(2048, 2048);
    keyLight.shadow.camera.left = -3;
    keyLight.shadow.camera.right = 3;
    keyLight.shadow.camera.top = 4;
    keyLight.shadow.camera.bottom = -3;
    keyLight.shadow.bias = -0.0002;
    keyLight.shadow.normalBias = 0.025;
    keyLight.shadow.radius = 4;
    keyLight.shadow.camera.updateProjectionMatrix();
    scene.add(keyLight);
    const fillLight = new THREE.DirectionalLight(0xffd7ca, 1.8);
    fillLight.position.set(5, 3, -4);
    scene.add(fillLight);

    const controls = new OrbitControls(camera, canvas);
    controls.enableDamping = true;
    controls.dampingFactor = 0.06;
    controls.minPolarAngle = 0.12;
    controls.maxPolarAngle = Math.PI * 0.88;
    controls.autoRotate = true;
    controls.autoRotateSpeed = 1.2;
    rotateButton.setAttribute("aria-pressed", "true");
    rotateButton.textContent = "Ⅱ";
    rotateButton.setAttribute("aria-label", "Pause rose rotation");
    rotateButton.title = "Pause rotation";

    let initialPosition;
    let initialTarget;
    let modelScale = 1;
    const loader = new GLTFLoader();
    loader.load("/rose.glb", (gltf) => {
      const model = gltf.scene;
      scene.add(model);
      const bounds = new THREE.Box3().setFromObject(model);
      const center = bounds.getCenter(new THREE.Vector3());
      const size = bounds.getSize(new THREE.Vector3());
      modelScale = Math.max(size.x, size.y, size.z);
      model.position.sub(center);
      model.traverse((object) => {
        if (object.isMesh) {
          object.castShadow = true;
          object.receiveShadow = true;
        }
      });

      const shadowFloor = new THREE.Mesh(
        new THREE.PlaneGeometry(modelScale * 5, modelScale * 5),
        new THREE.ShadowMaterial({ color: 0x000000, opacity: 0.26 }),
      );
      shadowFloor.rotation.x = -Math.PI / 2;
      shadowFloor.position.y = bounds.min.y - center.y - modelScale * 0.002;
      shadowFloor.receiveShadow = true;
      scene.add(shadowFloor);

      const shadowCanvas = document.createElement("canvas");
      shadowCanvas.width = 256;
      shadowCanvas.height = 256;
      const shadowContext = shadowCanvas.getContext("2d");
      const shadowGradient = shadowContext.createRadialGradient(128, 128, 8, 128, 128, 124);
      shadowGradient.addColorStop(0, "rgba(0, 0, 0, 0.34)");
      shadowGradient.addColorStop(0.38, "rgba(0, 0, 0, 0.2)");
      shadowGradient.addColorStop(1, "rgba(0, 0, 0, 0)");
      shadowContext.fillStyle = shadowGradient;
      shadowContext.fillRect(0, 0, 256, 256);
      const contactShadow = new THREE.Mesh(
        new THREE.PlaneGeometry(modelScale * 1.45, modelScale * 0.7),
        new THREE.MeshBasicMaterial({
          map: new THREE.CanvasTexture(shadowCanvas),
          transparent: true,
          depthWrite: false,
          toneMapped: false,
        }),
      );
      contactShadow.rotation.x = -Math.PI / 2;
      contactShadow.position.set(
        (bounds.min.x + bounds.max.x) * 0.5 - center.x + modelScale * 0.12,
        shadowFloor.position.y + modelScale * 0.002,
        (bounds.min.z + bounds.max.z) * 0.5 - center.z - modelScale * 0.12,
      );
      scene.add(contactShadow);

      const distance = modelScale * 2.2;
      const target = new THREE.Vector3(0, -modelScale * 0.18, 0);
      camera.position.set(distance * 0.42, distance * 0.38 - modelScale * 0.18, distance);
      camera.near = modelScale * 0.005;
      camera.far = modelScale * 20;
      camera.updateProjectionMatrix();
      initialPosition = camera.position.clone();
      initialTarget = target.clone();
      controls.target.copy(target);
      controls.minDistance = modelScale * 0.5;
      controls.maxDistance = modelScale * 4;
      controls.update();

      container.classList.add("is-ready");
    }, undefined, (error) => {
      console.error("Could not load the 3D rose model", error);
      container.classList.add("has-error");
      status.textContent = "3D preview unavailable; showing portrait";
    });

    rotateButton.addEventListener("click", () => {
      controls.autoRotate = !controls.autoRotate;
      rotateButton.setAttribute("aria-pressed", String(controls.autoRotate));
      rotateButton.textContent = controls.autoRotate ? "Ⅱ" : "▶";
      rotateButton.setAttribute("aria-label", controls.autoRotate ? "Pause rose rotation" : "Start rose rotation");
      rotateButton.title = controls.autoRotate ? "Pause rotation" : "Start rotation";
    });

    resetButton.addEventListener("click", () => {
      if (!initialPosition) return;
      camera.position.copy(initialPosition);
      controls.target.copy(initialTarget);
      controls.update();
    });

    const resize = () => {
      const width = container.clientWidth;
      const height = container.clientHeight;
      if (!width || !height) return;
      renderer.setSize(width, height, false);
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
    };

    new ResizeObserver(resize).observe(container);
    resize();

    const animate = () => {
      controls.update();
      renderer.render(scene, camera);
      requestAnimationFrame(animate);
    };
    animate();
  } catch (error) {
    console.error("Could not initialize the 3D rose viewer", error);
    container.classList.add("has-error");
    status.textContent = "3D preview unavailable; showing portrait";
  }
}

startViewer();