'use strict';
// Verify the GPU lifecycle without executing collected shader source. Actual
// compilation and endpoint pixels are covered by the browser preview check.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const metrics={contexts:0,compiles:0,draws:0,losses:0,deletedPrograms:0,deletedTextures:0,deletedBuffers:0,deletedShaders:0};
const shaderSources=[],lossEvents=[],frames=new Map();let frameSerial=0;
class Element{
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.dataset={};this.attributes={};this.events=new Map();this.style={};this.classList={add(){}};this._text='';this.isConnected=true;}
  set textContent(value){this._text=String(value);this.children=[];}get textContent(){return this._text+this.children.map(child=>child.textContent).join('');}
  append(...children){for(const child of children){child.parentElement=this;this.children.push(child);}}
  replaceChildren(...children){this.children=[];this._text='';this.append(...children);}
  setAttribute(name,value){this.attributes[name]=String(value);}
  addEventListener(name,handler){if(!this.events.has(name))this.events.set(name,[]);this.events.get(name).push(handler);}
  dispatch(name){for(const handler of this.events.get(name)||[])handler({preventDefault(){},stopPropagation(){}});}
  remove(){this.isConnected=false;}
  querySelector(selector){for(const child of this.children){if(selector==='canvas'&&child.tagName==='CANVAS'||selector==='button'&&child.tagName==='BUTTON')return child;const result=child.querySelector(selector);if(result)return result;}return null;}
  getContext(kind){
    if(kind==='2d')return{fillRect(){},beginPath(){},arc(){},fill(){},fillText(){},createImageData:(w,h)=>({data:new Uint8ClampedArray(w*h*4)}),putImageData(){},drawImage(){}};
    assert.equal(kind,'webgl');metrics.contexts++;
    const canvas=this,gl={};
    for(const [index,name] of ['VERTEX_SHADER','FRAGMENT_SHADER','COMPILE_STATUS','ARRAY_BUFFER','STATIC_DRAW','TEXTURE_2D','UNPACK_FLIP_Y_WEBGL','RGBA','UNSIGNED_BYTE','TEXTURE_MIN_FILTER','TEXTURE_MAG_FILTER','LINEAR','TEXTURE_WRAP_S','TEXTURE_WRAP_T','CLAMP_TO_EDGE','LINK_STATUS','ACTIVE_UNIFORMS','FLOAT','TRIANGLE_STRIP','TEXTURE0'].entries())gl[name]=index+1;
    Object.assign(gl,{createShader:()=>({}),shaderSource(_shader,source){shaderSources.push(source);},compileShader(){metrics.compiles++;},getShaderParameter:()=>true,deleteShader(){metrics.deletedShaders++;},createBuffer:()=>({}),createTexture:()=>({}),createProgram:()=>({}),getProgramParameter:(_program,key)=>key===gl.ACTIVE_UNIFORMS?0:true,getAttribLocation:()=>0,drawArrays(){metrics.draws++;},deleteProgram(){metrics.deletedPrograms++;},deleteTexture(){metrics.deletedTextures++;},deleteBuffer(){metrics.deletedBuffers++;},getExtension:name=>name==='WEBGL_lose_context'?{loseContext(){metrics.losses++;lossEvents.push(()=>canvas.dispatch('webglcontextlost'));}}:null});
    for(const name of ['bindBuffer','bufferData','bindTexture','pixelStorei','texImage2D','texParameteri','attachShader','linkProgram','useProgram','enableVertexAttribArray','vertexAttribPointer','activeTexture','viewport'])gl[name]=()=>{};
    return gl;
  }
}
const document=new Element('document');document.documentElement=new Element('html');document.createElement=tag=>new Element(tag);
const performanceMode={mode:'low',get low(){return this.mode==='low';}};
const context={document,window:{MotionPerformance:performanceMode},matchMedia:()=>({matches:false,addEventListener(){}}),requestAnimationFrame:handler=>{const id=++frameSerial;frames.set(id,handler);return id;},cancelAnimationFrame:id=>frames.delete(id),IntersectionObserver:class{observe(){}unobserve(){}},MutationObserver:class{observe(){}},performance:{now:()=>0},Float32Array,Map,Set,WeakMap,Number,String,Math};
vm.runInNewContext(fs.readFileSync(path.resolve(__dirname,'../dist/preview.js'),'utf8'),context,{filename:'preview.js',timeout:1000});
const api=context.window.MotionPreview;
const original='// preserved source\r\nvec4 transition(vec2 p){return mix(getFromColor(p),getToColor(p),progress);}';
const items=Array.from({length:100},(_,i)=>({id:'shader-'+i,title:'Original shader '+i,language:'glsl',kind:'code',code:original}));
const before=JSON.stringify(items);
const darkInk={id:'dark-ink-svg',kind:'code',language:'svg',code:'<svg viewBox="0 0 24 24"><path stroke="#1e293b" d="M1 2L3 4"/></svg>',preview:{surface:'light'}};
const originalSvg=darkInk.code;
const lightSurface=api.create(darkInk,{lazy:true,paused:true});
assert.equal(lightSurface.dataset.surface,'light');assert.equal(darkInk.code,originalSvg);
const untrustedSurface=api.create({...darkInk,preview:{surface:'url(https://example.invalid/)'}},{lazy:true,paused:true});
assert.equal(untrustedSurface.dataset.surface,undefined);
lightSurface.destroy();untrustedSurface.destroy();
const previews=items.map(item=>api.create(item,{paused:true,compact:true,lang:'en'}));
assert.equal(metrics.contexts,0);assert.equal(metrics.compiles,0);assert.equal(metrics.draws,0);
assert.equal(api.diagnostics().deferredShaders,100);
assert.ok(previews.every(preview=>preview.dataset.state==='gpu-deferred'&&preview.querySelector('button')));
// Global playback and progress changes cannot silently opt deferred shaders in.
api.setPaused(false);for(const preview of previews)preview.setProgress(.5);
assert.equal(metrics.contexts,0);api.setPaused(true);
previews[0].querySelector('button').dispatch('click');
assert.equal(metrics.contexts,1);assert.equal(metrics.compiles,2);assert.equal(metrics.draws,1);
assert.equal(previews[0].dataset.state,'ready');assert.equal(api.diagnostics().activeShaders,1);
assert.equal(api.diagnostics().gpuScheduled,false);assert.ok(shaderSources.some(source=>source.includes(original)));
previews[0].setProgress(1);assert.equal(previews[0].querySelector('canvas').dataset.progress,'1.000');
previews[1].querySelector('button').dispatch('click');
assert.equal(metrics.contexts,1,'Explicit previews share one context');assert.equal(api.diagnostics().activeShaders,1);
assert.equal(api.diagnostics().shaderPrograms,1);assert.equal(previews[0].dataset.state,'gpu-deferred');
assert.equal(api.diagnostics().deferredShaders,99);
previews[1].setPaused(false);
const draws=metrics.draws;
for(const time of [130,140,150,260]){const [id,handler]=frames.entries().next().value;frames.delete(id);handler(time);}
assert.equal(metrics.draws-draws,2,'Low mode draws at most one opted-in shader every 125 ms');
previews[1].setPaused(true);assert.equal(api.diagnostics().gpuScheduled,false);
performanceMode.mode='high';document.dispatch('motionlab:performance-change');
const drawsHigh=metrics.draws;const [restoreId,restore]=frames.entries().next().value;frames.delete(restoreId);restore(300);
assert.equal(metrics.draws-drawsHigh,1,'High mode restores one visible shader per frame');
performanceMode.mode='low';document.dispatch('motionlab:performance-change');
assert.equal(api.diagnostics().gpuContexts,0);assert.equal(api.diagnostics().shaderPrograms,0);assert.equal(api.diagnostics().activeShaders,0);
assert.equal(api.diagnostics().deferredShaders,100);assert.equal(api.diagnostics().gpuScheduled,false);
assert.equal(metrics.losses,1);assert.equal(metrics.deletedTextures,3);assert.equal(metrics.deletedBuffers,1);assert.ok(metrics.deletedPrograms>=1);
previews[2].querySelector('button').dispatch('click');assert.equal(api.diagnostics().gpuContexts,1);
for(const emit of lossEvents.splice(0))emit();
assert.equal(api.diagnostics().gpuContexts,1,'Retired canvas loss events cannot invalidate the replacement context');
const blocked=api.create({...items[0],id:'source-review',sourceReview:{version:1},analysis:{preview:{renderer:'glsl'}}},{paused:true});
assert.equal(blocked.dataset.renderer,'none');assert.equal(blocked.querySelector('canvas'),null);assert.equal(blocked.querySelector('button'),null);blocked.destroy();
for(const preview of previews)preview.destroy();
assert.equal(api.diagnostics().instances,0);assert.equal(api.diagnostics().gpuContexts,0);
assert.equal(metrics.losses,2);assert.equal(JSON.stringify(items),before,'Performance mode never changes original records or shader text');
// Existing callers that do not load the mode module retain high-mode behavior.
delete context.window.MotionPerformance;
const fallback=api.create(items[0],{paused:true});assert.equal(fallback.dataset.state,'ready');assert.equal(api.diagnostics().performanceMode,'high');fallback.destroy();
console.log('Preview performance lifecycle passed: 100 deferred shaders, bounded opt-in GPU, mode restoration and resource cleanup.');
