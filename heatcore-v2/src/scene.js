import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const CENTER=[121.2094,31.2865];
const SCALE_X=111320*Math.cos(CENTER[1]*Math.PI/180), SCALE_Z=111320;
const xyz=([lon,lat],y=0)=>new THREE.Vector3((lon-CENTER[0])*SCALE_X,y,-(lat-CENTER[1])*SCALE_Z);
const colors={cyan:0x58cfd6,blue:0x388cb6,heat:0xe79863,green:0x7bd9aa,magenta:0xd681b4};

export async function createCampusScene(container,labelContainer,sites,callbacks={}){
  const [response,metaResponse]=await Promise.all([fetch('/data/campus.geojson'),fetch('/data/sources.json')]);
  if(!response.ok)throw new Error('校园地理数据暂不可用，请检查本地数据文件');
  const geo=await response.json();
  let meta={};try{meta=await metaResponse.json();}catch{}
  const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
  const renderer=new THREE.WebGLRenderer({antialias:true,alpha:true,powerPreference:'high-performance'});
  renderer.setPixelRatio(Math.min(devicePixelRatio,1.7));renderer.setClearColor(0x071018,0);
  renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.25;
  container.appendChild(renderer.domElement);
  renderer.domElement.setAttribute('aria-label','可旋转的同济大学嘉定校区三维建筑地图');
  renderer.domElement.setAttribute('role','img');
  const scene=new THREE.Scene();scene.fog=new THREE.FogExp2(0x071017,.00012);
  const camera=new THREE.PerspectiveCamera(42,1,1,14000);
  camera.position.set(1350,1800,1850);
  const controls=new OrbitControls(camera,renderer.domElement);
  controls.enableDamping=!reduced;controls.dampingFactor=.07;controls.maxPolarAngle=Math.PI*.47;controls.minDistance=120;controls.maxDistance=6500;controls.target.set(0,0,20);controls.enablePan=true;
  const hemisphere=new THREE.HemisphereLight(0x9adfeb,0x102531,2.2);scene.add(hemisphere);
  const sun=new THREE.DirectionalLight(0xc9edff,2.4);sun.position.set(-800,1600,900);scene.add(sun);
  const blueFill=new THREE.DirectionalLight(0x4baabd,1);blueFill.position.set(800,200,-600);scene.add(blueFill);
  const buildings=new THREE.Group(),roads=new THREE.Group(),water=new THREE.Group(),ground=new THREE.Group(),nodes=new THREE.Group();scene.add(ground,water,roads,buildings,nodes);
  const pickables=[],labels=[],flows=[],rings=[];
  const nodeRoot=new THREE.Group();nodes.add(nodeRoot);
  const plane=new THREE.Mesh(new THREE.BoxGeometry(2300,20,2250),new THREE.MeshStandardMaterial({color:0x09171d,metalness:.35,roughness:.7}));plane.position.y=-16;ground.add(plane);
  const grid=new THREE.GridHelper(2250,75,0x1a4f5b,0x163741);grid.material.transparent=true;grid.material.opacity=.25;grid.position.y=-4;ground.add(grid);
  const boundaryEdge=new THREE.LineSegments(new THREE.EdgesGeometry(plane.geometry),new THREE.LineBasicMaterial({color:0x255b6b,transparent:true,opacity:.5}));boundaryEdge.position.copy(plane.position);ground.add(boundaryEdge);
  // Metric coordinate marks along the presentation plinth.
  for(let x=-1000;x<=1000;x+=250){const g=new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(x,-4,1127),new THREE.Vector3(x,-4,1140)]);ground.add(new THREE.Line(g,new THREE.LineBasicMaterial({color:0x417383,transparent:true,opacity:.6})));}
  function makeShape(poly){
    const shape=new THREE.Shape();poly[0].forEach((c,i)=>{const p=xyz(c);if(i===0)shape.moveTo(p.x,-p.z);else shape.lineTo(p.x,-p.z);});
    for(const ring of poly.slice(1)){const path=new THREE.Path();ring.forEach((c,i)=>{const p=xyz(c);if(i===0)path.moveTo(p.x,-p.z);else path.lineTo(p.x,-p.z);});shape.holes.push(path);}
    return shape;
  }
  function flatPolygon(poly,color,y,opacity=1){const geometry=new THREE.ShapeGeometry(makeShape(poly));geometry.rotateX(-Math.PI/2);const mesh=new THREE.Mesh(geometry,new THREE.MeshBasicMaterial({color,transparent:opacity<1,opacity,side:THREE.DoubleSide,depthWrite:opacity===1}));mesh.position.y=y;return mesh;}
  let buildingCount=0, estimatedCount=0;
  const boundaryFeatures=geo.features.filter(f=>(f.properties.kind||f.properties.type)==='campus');
  for(const f of geo.features){
    const p=f.properties||{},kind=p.kind||p.type;const polys=f.geometry.type==='Polygon'?[f.geometry.coordinates]:f.geometry.type==='MultiPolygon'?f.geometry.coordinates:null;
    if(kind==='building'&&polys){
      const height=Number(p.height)||18;buildingCount++;if(p.estimated)estimatedCount++;
      for(const poly of polys){try{
        const geometry=new THREE.ExtrudeGeometry(makeShape(poly),{depth:height,bevelEnabled:false});geometry.rotateX(-Math.PI/2);
        const material=new THREE.MeshStandardMaterial({color:height>35?0x397789:0x294d5e,emissive:0x0b2330,emissiveIntensity:.4,roughness:.65,metalness:.3,transparent:true,opacity:.88});
        const mesh=new THREE.Mesh(geometry,material);mesh.userData={...p,height};mesh.position.y=.6;buildings.add(mesh);pickables.push(mesh);
        const edges=new THREE.LineSegments(new THREE.EdgesGeometry(geometry,25),new THREE.LineBasicMaterial({color:0x68b2be,transparent:true,opacity:.38}));edges.position.y=.6;buildings.add(edges);
        // Subtle roof plane catches the scan light without invented facade detail.
        const roof=flatPolygon(poly,0x497584,height+1,.17);buildings.add(roof);
      }catch(err){console.warn('Skip invalid footprint',p.id);}}
    }else if(kind==='sport'&&polys){for(const poly of polys){ground.add(flatPolygon(poly,0x183b43,.1,.6));ground.add(new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(poly[0].map(c=>xyz(c,.3))),new THREE.LineBasicMaterial({color:0x33727c,transparent:true,opacity:.4})));}}
    else if(kind==='water'&&polys){for(const poly of polys){water.add(flatPolygon(poly,0x16415a,.2,.85));
      const pts=poly[0].map(c=>xyz(c,.5));water.add(new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(pts),new THREE.LineBasicMaterial({color:0x3386a3,transparent:true,opacity:.5})));}}
    else if(kind==='campus'&&polys){for(const poly of polys){ground.add(flatPolygon(poly,0x0c2029,-2,.8));const pts=poly[0].map(c=>xyz(c,1));const line=new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(pts),new THREE.LineBasicMaterial({color:0x3c8c9d,transparent:true,opacity:.55}));ground.add(line);}}
    else if((kind==='road'||kind==='path'||kind==='waterway')&&['LineString','MultiLineString'].includes(f.geometry.type)){
      const lines=f.geometry.type==='LineString'?[f.geometry.coordinates]:f.geometry.coordinates;
      for(const line of lines){const pts=line.map(c=>xyz(c,.4));const major=['primary','secondary','tertiary','residential','unclassified','service'].includes(p.highway);roads.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts),new THREE.LineBasicMaterial({color:kind==='waterway'?0x2a7091:major?0x326779:0x21434b,transparent:true,opacity:major?.65:.4})));}
    }
  }
  // Crosshair ticks reinforce metre-scale positioning.
  for(let x=-900;x<=900;x+=300)for(let z=-900;z<=900;z+=300){const a=[new THREE.Vector3(x-5,.1,z),new THREE.Vector3(x+5,.1,z),new THREE.Vector3(x,.1,z-5),new THREE.Vector3(x,.1,z+5)];ground.add(new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(a),new THREE.LineBasicMaterial({color:0x397586,transparent:true,opacity:.3})));}
  const glowCanvas=document.createElement('canvas');glowCanvas.width=64;glowCanvas.height=64;const ctx=glowCanvas.getContext('2d');const grad=ctx.createRadialGradient(32,32,0,32,32,32);grad.addColorStop(0,'rgba(255,255,255,1)');grad.addColorStop(.2,'rgba(255,255,255,.8)');grad.addColorStop(1,'rgba(255,255,255,0)');ctx.fillStyle=grad;ctx.fillRect(0,0,64,64);const glowTexture=new THREE.CanvasTexture(glowCanvas);
  function makeLabel(position,html,className=''){
    const el=document.createElement('div');el.className='map-label '+className;el.innerHTML=html;labelContainer.appendChild(el);const label={position,el};labels.push(label);return label;
  }
  function ring(position,radius,color,group=nodeRoot){
    const geo=new THREE.RingGeometry(radius-.9,radius,64);geo.rotateX(-Math.PI/2);const mesh=new THREE.Mesh(geo,new THREE.MeshBasicMaterial({color,transparent:true,opacity:.75,side:THREE.DoubleSide,depthWrite:false}));mesh.position.copy(position);mesh.position.y=1.5;group.add(mesh);rings.push(mesh);return mesh;
  }
  // Only named landmarks from the actual geographic dataset get passive labels.
  const important=geo.features.filter(f=>(f.properties.kind||f.properties.type)==='building'&&f.properties.name&&/图书馆|食堂|春禾|秋谷|同心|智信|开物|体育|宁远/.test(f.properties.name));
  for(const f of important.slice(0,12)){const b=new THREE.Box3();const poly=f.geometry.type==='Polygon'?f.geometry.coordinates[0]:f.geometry.coordinates[0][0];poly.forEach(c=>b.expandByPoint(xyz(c)));const c=b.getCenter(new THREE.Vector3());c.y=(+f.properties.height||18)+10;makeLabel(c,`<span>${f.properties.name}</span>`,'muted');}
  const siteAnchors=[];
  for(const s of sites){
    const pos=xyz([s.lon,s.lat]);const group=new THREE.Group();group.position.copy(pos);nodes.add(group);
    const pedestal=new THREE.Mesh(new THREE.CylinderGeometry(14,14,2,4),new THREE.MeshBasicMaterial({color:colors.cyan,transparent:true,opacity:.25}));pedestal.rotation.y=Math.PI/4;pedestal.position.y=1;group.add(pedestal);
    const pin=new THREE.Mesh(new THREE.OctahedronGeometry(7),new THREE.MeshStandardMaterial({color:colors.cyan,emissive:colors.cyan,emissiveIntensity:.3,metalness:.5,roughness:.4}));pin.position.y=14;group.add(pin);pin.userData={site:s.id};pickables.push(pin);
    const label=makeLabel(pos.clone().add(new THREE.Vector3(0,40,0)),`<div class="label-box"><span class="anchor-letter">${s.id}</span><span><strong>${s.name}</strong><small>候选部署点</small></span></div><div class="label-pin"></div>`,'active');label.el.addEventListener('click',()=>callbacks.onSite?.(s.id));siteAnchors.push({s,group,pin,label});
  }
  let currentSite=null,currentConfiguration=null,heatLabel,greenLabel,waterLabel,electricLabel,rejectLabel,spaceLabel,spaceBox,greenhouseGroup,coreGroup,greenhouseHalo,hotWaterHalo,spaceHalo,activeData=null,activeParams=null;
  function flow(start,end,color,key){
    const diff=end.clone().sub(start);const mid=start.clone().lerp(end,.5);mid.y=Math.min(100,diff.length()*.18+15);
    const curve=new THREE.CatmullRomCurve3([start.clone().add(new THREE.Vector3(0,9,0)),mid,end.clone().add(new THREE.Vector3(0,7,0))]);
    const path=new THREE.Line(new THREE.BufferGeometry().setFromPoints(curve.getPoints(60)),new THREE.LineBasicMaterial({color,transparent:true,opacity:.4}));path.userData.key=key;nodeRoot.add(path);
    const count=24,buffer=new Float32Array(count*3);const geometry=new THREE.BufferGeometry();geometry.setAttribute('position',new THREE.BufferAttribute(buffer,3));
    const material=new THREE.PointsMaterial({color,size:11,map:glowTexture,transparent:true,opacity:.9,blending:THREE.AdditiveBlending,depthWrite:false,sizeAttenuation:true});const particles=new THREE.Points(geometry,material);nodeRoot.add(particles);flows.push({curve,path,particles,key,buffer,count});
  }
  function makeBox(position,w,h,d,color){
    const g=new THREE.BoxGeometry(w,h,d),m=new THREE.MeshStandardMaterial({color:0x152e38,emissive:color,emissiveIntensity:.1,transparent:true,opacity:.9,metalness:.5,roughness:.35});const box=new THREE.Mesh(g,m);box.position.copy(position);box.position.y=h/2+2;nodeRoot.add(box);
    const edge=new THREE.LineSegments(new THREE.EdgesGeometry(g),new THREE.LineBasicMaterial({color,transparent:true,opacity:.9}));edge.position.copy(box.position);nodeRoot.add(edge);return box;
  }
  function rebuild(s,params){
    currentSite=s.id;currentConfiguration=`${s.id}|${params.moduleCount}|${params.gpuCount}|${params.gpuType}`;flows.length=0;rings.length=0;
    for(let i=pickables.length-1;i>=0;i--)if(pickables[i].parent===nodeRoot)pickables.splice(i,1);
    nodeRoot.traverse(o=>{o.geometry?.dispose();if(o.material)o.material.dispose();});nodeRoot.clear();
    [heatLabel,greenLabel,waterLabel,electricLabel,rejectLabel,spaceLabel].forEach(l=>{if(l){l.el.remove();labels.splice(labels.indexOf(l),1);}});
    const pos=xyz([s.lon,s.lat]);
    const gh=s.greenhouseCoordinates?xyz(s.greenhouseCoordinates):pos.clone().add(new THREE.Vector3(-s.greenhouseDistance,0,15));
    const wh=s.hotWaterCoordinates?xyz(s.hotWaterCoordinates):pos.clone().add(new THREE.Vector3(10,0,-s.hotWaterDistance));
    const eh=pos.clone().add(new THREE.Vector3(s.electricDistance,0,45));
    const sh=s.spaceCoordinates?xyz(s.spaceCoordinates):pos.clone().add(new THREE.Vector3(-75,0,-35));
    ring(pos,31,colors.cyan);ring(pos,42,colors.cyan);greenhouseHalo=ring(gh,21,colors.green);hotWaterHalo=ring(wh,20,colors.heat);
    coreGroup=[];const count=params.moduleCount||1,columns=Math.min(4,count),rows=Math.ceil(count/columns);
    for(let i=0;i<count;i++){
      const mp=pos.clone().add(new THREE.Vector3((i%columns-(columns-1)/2)*17,0,(Math.floor(i/columns)-(rows-1)/2)*17));
      const core=makeBox(mp,12,22,10,colors.cyan);core.userData={site:s.id};pickables.push(core);coreGroup.push(core,nodeRoot.children[nodeRoot.children.length-1]);
      for(let card=0;card<(params.gpuCount||1);card++){
        const gpuSlot=new THREE.Mesh(new THREE.BoxGeometry(8.5,1,1),new THREE.MeshBasicMaterial({color:colors.cyan,transparent:true,opacity:.7}));
        gpuSlot.position.copy(mp).add(new THREE.Vector3(0,4+card*18/(params.gpuCount||1),5.5));nodeRoot.add(gpuSlot);
      }
    }
    // Greenhouse has a real 6 × 12 m footprint; surrounding halo is a legibility aid.
    greenhouseGroup=new THREE.Group();greenhouseGroup.position.copy(gh);nodeRoot.add(greenhouseGroup);
    const greenhouseBody=makeBox(gh,6,4,12,colors.green);const greenhouseEdge=nodeRoot.children[nodeRoot.children.length-1];
    for(const obj of [greenhouseBody,greenhouseEdge]){obj.position.sub(gh);greenhouseGroup.add(obj);}
    const ghRidge=new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(-3,6,6),new THREE.Vector3(0,9,6),new THREE.Vector3(3,6,6),new THREE.Vector3(3,6,-6),new THREE.Vector3(0,9,-6),new THREE.Vector3(-3,6,-6)]);greenhouseGroup.add(new THREE.LineLoop(ghRidge,new THREE.LineBasicMaterial({color:colors.green})));
    makeBox(wh,10,13,10,colors.heat);makeBox(eh,7,10,7,colors.blue);
    spaceBox=makeBox(sh,24,10,18,colors.blue);spaceHalo=ring(sh,30,colors.blue);
    flow(eh,pos,colors.cyan,'power');flow(pos,gh,colors.heat,'greenhouse');flow(pos,wh,colors.heat,'water');flow(pos,sh,colors.heat,'space');
    const rh=pos.clone().add(new THREE.Vector3(-20,0,-35));flow(pos,rh,colors.magenta,'reject');
    makeBox(rh,5,7,5,colors.magenta);
    heatLabel=makeLabel(pos.clone().add(new THREE.Vector3(0,70,0)),`<div class="label-box"><span><strong>工博热芯 · ${s.id}</strong><small class="dynamic">12 kW IT</small></span></div><div class="label-pin"></div>`,'active');
    greenLabel=makeLabel(gh.clone().add(new THREE.Vector3(-8,32,0)),`<div class="label-box"><span><strong>教学温室</strong><small class="dynamic">72 m²</small></span></div><div class="label-pin"></div>`,'sink green');
    waterLabel=makeLabel(wh.clone().add(new THREE.Vector3(0,40,0)),`<div class="label-box"><span><strong>生活热水预热</strong><small class="dynamic">0 kW</small></span></div><div class="label-pin"></div>`,'sink heat');
    electricLabel=makeLabel(eh.clone().add(new THREE.Vector3(20,28,0)),`<div class="label-box"><span><strong>校园电力</strong><small class="dynamic">0 kW</small></span></div></div>`,'sink');
    rejectLabel=makeLabel(rh.clone().add(new THREE.Vector3(0,30,0)),`<div class="label-box"><span><strong>主动散热</strong><small class="dynamic">0 kW</small></span></div><div class="label-pin"></div>`,'sink reject');
    spaceLabel=makeLabel(sh.clone().add(new THREE.Vector3(0,34,0)),`<div class="label-box"><span><strong>${s.spaceName||'公共空间'} · 拟采暖</strong><small class="dynamic">待启用</small></span></div><div class="label-pin"></div>`,'sink heat');
    for(const anchor of siteAnchors){anchor.group.visible=anchor.s.id!==s.id;anchor.label.el.classList.toggle('selected',anchor.s.id===s.id);anchor.label.skip=anchor.s.id===s.id;}
  }
  function update(data,params){
    activeData=data;activeParams=params;
    const s=sites.find(x=>x.id===params.site)||sites[0];if(currentConfiguration!==`${s.id}|${params.moduleCount}|${params.gpuCount}|${params.gpuType}`)rebuild(s,params);
    greenhouseGroup.scale.z=params.area/72;
    heatLabel.el.querySelector('.dynamic').innerHTML=`${params.moduleCount} 模块 × ${params.gpuCount} GPU · ${data.hardware?.gpu.shortName||''}<br>${(params.metric==='bf16'?data.computeBf16Tflops:data.computeTflops).toFixed(0)} TFLOPS（折算） · ${data.heatRecovered.toFixed(1)} kW 热`;
    greenLabel.el.querySelector('.dynamic').textContent=`${params.area} m² · 供 ${data.greenhouseUsed.toFixed(1)} / 需 ${data.greenhouseDemand.toFixed(1)} kW`;
    greenhouseHalo.material.color.setHex(data.greenhouseDeficit>.5?colors.heat:colors.green);
    greenLabel.el.classList.toggle('shortage',data.greenhouseDeficit>.5);
    waterLabel.el.querySelector('.dynamic').textContent=`${data.hotWaterUsed.toFixed(1)} kW / ${data.hotWaterDemand.toFixed(1)} kW`;
    electricLabel.el.querySelector('.dynamic').textContent=`${data.grid.toFixed(1)} kW`;
    rejectLabel.el.querySelector('.dynamic').textContent=`${data.rejected.toFixed(1)} kW 未利用`;
    rejectLabel.skip=data.rejected<.1;
    greenLabel.skip=!params.greenhouseEnabled;waterLabel.skip=!params.hotWaterEnabled;
    spaceLabel.skip=!params.spaceEnabled;spaceBox.visible=spaceHalo.visible=params.spaceEnabled;
    spaceLabel.el.querySelector('.dynamic').textContent=`${params.spaceArea} m² · 供 ${data.spaceUsed.toFixed(1)} / 需 ${data.spaceDemand.toFixed(1)} kW`;
    const daylight=data.daylight;sun.intensity=.9+daylight*1.4;hemisphere.intensity=1.5+daylight*.7;sun.position.set(Math.cos(params.hour/24*Math.PI*2)*1600,800+daylight*1000,800);
    for(const f of flows){const val=f.key==='power'?data.grid:f.key==='greenhouse'?data.greenhouseInput:f.key==='water'?data.hotWaterInput:f.key==='space'?data.spaceInput:data.rejected;f.value=val;f.path.material.opacity=val>.05?.2+Math.min(.6,val/20):0;f.particles.material.opacity=val>.05?.9:0;f.particles.material.size=6+Math.sqrt(val)*2;}
    applyLayers();
  }
  let cameraTween=null;
  function tween(position,target){if(reduced){camera.position.copy(position);controls.target.copy(target);return;}cameraTween={from:camera.position.clone(),targetFrom:controls.target.clone(),to:position,target,start:performance.now()};}
  function setView(type){if(type==='top')tween(new THREE.Vector3(0,2950,1),new THREE.Vector3(0,0,0));else tween(new THREE.Vector3(1350,1800,1850),new THREE.Vector3(0,0,20));}
  function focusSite(id){const s=sites.find(s=>s.id===id)||sites[0];const p=xyz([s.lon,s.lat]);const reach=Math.max(400,s.hotWaterDistance*2);tween(p.clone().add(new THREE.Vector3(reach*.55,reach*.9,reach)),p.clone().add(new THREE.Vector3(0,0,-30)));}
  const layerState={power:true,heat:true,labels:true,buildings:true};
  function applyLayers(){buildings.visible=layerState.buildings;for(const f of flows){const on=f.key==='power'?layerState.power:layerState.heat;f.path.visible=on;f.particles.visible=on;}}
  function setLayer(k,v){layerState[k]=v;applyLayers();}
  const raycaster=new THREE.Raycaster(),pointer=new THREE.Vector2();let down=null;
  renderer.domElement.addEventListener('pointerdown',e=>{down=[e.clientX,e.clientY];cameraTween=null;});
  renderer.domElement.addEventListener('pointerup',e=>{if(!down||Math.hypot(e.clientX-down[0],e.clientY-down[1])>5)return;const rect=renderer.domElement.getBoundingClientRect();pointer.set((e.clientX-rect.left)/rect.width*2-1,-(e.clientY-rect.top)/rect.height*2+1);raycaster.setFromCamera(pointer,camera);const hit=raycaster.intersectObjects(pickables.filter(p=>p.parent&&p.parent.visible),false)[0];if(hit){if(hit.object.userData.site)callbacks.onSite?.(hit.object.userData.site);else callbacks.onBuilding?.(hit.object.userData);}});
  function resize(){const w=container.clientWidth,h=container.clientHeight;if(!w||!h)return;renderer.setSize(w,h);camera.aspect=w/h;camera.updateProjectionMatrix();}
  new ResizeObserver(resize).observe(container);resize();
  const vector=new THREE.Vector3();let frame=0;
  function animate(now){requestAnimationFrame(animate);if(document.hidden)return;frame++;
    if(cameraTween){const t=Math.min(1,(now-cameraTween.start)/1000),e=1-Math.pow(1-t,4);camera.position.lerpVectors(cameraTween.from,cameraTween.to,e);controls.target.lerpVectors(cameraTween.targetFrom,cameraTween.target,e);if(t===1)cameraTween=null;}
    controls.update();
    const north=document.querySelector('.north-indicator svg');if(north){const c=new THREE.Vector3(0,0,0).project(camera),np=new THREE.Vector3(0,0,-100).project(camera);north.style.transform=`rotate(${Math.atan2((np.x-c.x)*camera.aspect,np.y-c.y)*180/Math.PI}deg)`;}
    for(const f of flows){if(!f.particles.visible||!f.value)continue;for(let i=0;i<f.count;i++){const t=((i/f.count)+(reduced?0:now*.00006*(.6+f.value*.08)))%1;const p=f.curve.getPointAt(t);f.buffer[i*3]=p.x;f.buffer[i*3+1]=p.y;f.buffer[i*3+2]=p.z;}f.particles.geometry.attributes.position.needsUpdate=true;}
    if(!reduced){for(let i=0;i<rings.length;i++){const r=rings[i],scale=1+Math.sin(now*.0016-i)*.045;r.scale.set(scale,1,scale);r.material.opacity=.35+Math.sin(now*.0016-i)*.15;}for(const s of siteAnchors){s.pin.rotation.y=now*.0003;s.pin.position.y=14+Math.sin(now*.0013)*3;}}
    if(frame%2===0){
      const distance=camera.position.distanceTo(controls.target),cw=container.clientWidth,ch=container.clientHeight;
      const occupied=[{l:0,r:Math.min(390,cw*.65),t:0,b:activeParams?.tab==='energy'?70:185}];
      const priority=l=>l===heatLabel?-6:l===rejectLabel?-5:l===greenLabel?-4:l===waterLabel?-3:l.el.classList.contains('sink')?-2:l.el.classList.contains('active')?-1:0;
      const ordered=[...labels].sort((a,b)=>priority(a)-priority(b));
      for(const label of ordered){vector.copy(label.position).project(camera);const sink=label.el.classList.contains('sink');const on=layerState.labels&&!label.skip&&vector.z<1&&Math.abs(vector.x)<1.05&&Math.abs(vector.y)<1.05&&(!sink||distance<1500);label.el.style.display=on?'':'none';if(on){
        const w=label.el.offsetWidth,h=label.el.offsetHeight;let x=Math.min(cw-w/2-12,Math.max(w/2+12,(vector.x*.5+.5)*cw)),y=(-vector.y*.5+.5)*ch;
        let rect={l:x-w/2,r:x+w/2,t:y-h,b:y};let collision=occupied.some(r=>rect.l<r.r+5&&rect.r>r.l-5&&rect.t<r.b+5&&rect.b>r.t-5);
        if(collision&&label.el.classList.contains('muted')){label.el.style.display='none';continue;}
        const offsets=[[w+12,0],[-w-12,0],[0,-h-12],[0,h+12],[w+12,-h-12],[-w-12,-h-12],[0,-2*h-24],[0,2*h+24]];
        const baseX=x,baseY=y;
        for(const [dx,dy]of offsets){if(!collision)break;const nx=baseX+dx,ny=baseY+dy;const r={l:nx-w/2,r:nx+w/2,t:ny-h,b:ny};if(r.l<12||r.r>cw-12||r.t<20||r.b>ch-100)continue;const bad=occupied.some(o=>r.l<o.r+5&&r.r>o.l-5&&r.t<o.b+5&&r.b>o.t-5);if(!bad){x=nx;y=ny;rect=r;collision=false;}}
        if(y<h+12||y>ch-100||collision){label.el.style.display='none';continue;}
        occupied.push(rect);label.el.style.transform=`translate(${x}px,${y}px) translate(-50%,-100%)`;
      }}
    }
    renderer.render(scene,camera);
  }
  requestAnimationFrame(animate);
  return{update,resize,focusSite,setView,setLayer,zoom(factor){const delta=camera.position.clone().sub(controls.target);delta.multiplyScalar(factor);tween(controls.target.clone().add(delta),controls.target.clone());},sourceText:`OpenStreetMap 嘉定校区地理底稿：${buildingCount} 个建筑要素；${estimatedCount} 个建筑高度采用估算。建筑、道路、水系保持开放数据位置，模块与连接路径为方案建议。`,get metadata(){return meta;}};
}
