import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';

async function start() {
  const bytes = Uint8Array.from(atob(document.querySelector('#data').textContent.trim()), c => c.charCodeAt(0));
  const loader = new GLTFLoader();
  // 离线包仅接受嵌在 GLB 里的几何和贴图。
  loader.manager = new T.LoadingManager();
  loader.manager.setURLModifier(url => {
    if (/^(blob:|data:)/.test(url)) return url;
    throw Error('请把外部资源打进 GLB：' + url);
  });
  const gltf = await loader.parseAsync(bytes.buffer, '');
  if (gltf.animations.length !== 1) throw Error('请导出一条涵盖全部装配步骤的动画轨道');
  const bar = document.querySelector('#seek'), clip = gltf.animations[0];
  const duration = Number(bar.max);
  if (Math.abs(clip.duration - duration) > 0.06) throw Error('GLB 动画时长与指定片长不符');
  const canvas = document.querySelector('canvas'), ctx = canvas.getContext('2d');
  canvas.width = 1440; canvas.height = 850;
  const renderer = new T.WebGLRenderer({antialias:true, preserveDrawingBuffer:true});
  renderer.setSize(1440, 756);
  renderer.setClearColor(0xf1f3ed);
  const scene = new T.Scene();
  scene.add(gltf.scene, new T.HemisphereLight(0xffffff, 0xc6cbbb, 2));
  const key = new T.DirectionalLight(0xffffff, 2);
  key.position.set(2, 4, 3); scene.add(key);
  const mixer = new T.AnimationMixer(gltf.scene);
  const action = mixer.clipAction(clip);
  action.setLoop(T.LoopOnce, 1); action.clampWhenFinished = true; action.play();
  function pose(t) {
    // 从绝对时刻采样，倒拖时也能从结束姿态退回任一装配步骤。
    action.reset().play(); mixer.setTime(Math.min(t, clip.duration));
    gltf.scene.updateMatrixWorld(true);
  }
  const bounds = new T.Box3();
  for (let i = 0; i <= 60; i++) {
    pose(duration * i / 60);
    bounds.union(new T.Box3().setFromObject(gltf.scene, true));
  }
  const sphere = bounds.getBoundingSphere(new T.Sphere());
  if (!(sphere.radius > 0)) throw Error('模型缺少可显示的实体');
  const camera = new T.PerspectiveCamera(35, 1440/756, sphere.radius/1000, sphere.radius*100);
  const controls = new OrbitControls(camera, canvas);
  controls.target.copy(sphere.center);
  camera.position.copy(sphere.center).addScaledVector(new T.Vector3(1,.85,1.3).normalize(), sphere.radius*3.8);
  controls.update(); controls.saveState();
  let time = 0, playing = false, prev;
  const play = document.querySelector('#play');
  const chapters = [...document.querySelectorAll('[data-t]')];
  function draw() {
    renderer.render(scene, camera);
    ctx.fillStyle = '#fafbf7'; ctx.fillRect(0,0,1440,850);
    ctx.drawImage(renderer.domElement,0,0);
    const chapter = chapters.filter(b => +b.dataset.t <= time).at(-1);
    ctx.font = '600 30px system-ui'; ctx.fillStyle = '#254b38';
    ctx.fillText(chapter?.textContent || document.title,36,816,1120);
    ctx.font = '23px system-ui'; ctx.fillText(time.toFixed(1)+' / '+duration+' 秒',1190,815);
  }
  window.seek = t => { time = Math.min(duration, Math.max(0,t)); pose(time); bar.value = time; draw(); };
  function setPlay(value) { playing = value; prev = undefined; play.textContent = value ? '暂停' : '播放'; }
  play.onclick = () => { if (time >= duration) window.seek(0); setPlay(!playing); };
  bar.oninput = () => { setPlay(false); window.seek(+bar.value); };
  chapters.forEach(b => b.onclick = () => { setPlay(false); window.seek(+b.dataset.t); });
  controls.addEventListener('change',draw);
  document.querySelector('#reset').onclick = () => controls.reset();
  function frame(now) {
    if (playing) {
      window.seek(time + (prev === undefined ? 0 : (now-prev)/1000));
      prev = now; if (time >= duration) setPlay(false);
    }
    requestAnimationFrame(frame);
  }
  window.seek(0); window.ready = true; requestAnimationFrame(frame);
}
start().catch(error => { window.failed = String(error); document.querySelector('#msg').textContent = window.failed; });
