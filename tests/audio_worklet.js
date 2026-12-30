const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const code=fs.readFileSync(require('node:path').join(__dirname,'../ui/pcm.js'),'utf8');
function test(rate){let Klass;const sent=[];const sandbox={Float32Array,sampleRate:rate,AudioWorkletProcessor:class{constructor(){this.port={postMessage:x=>sent.push(x)}}},registerProcessor:(_,k)=>Klass=k};vm.runInNewContext(code,sandbox);let proc=new Klass();for(let i=0;i<rate;i+=128)proc.process([[new Float32Array(Math.min(128,rate-i)).fill(.2)]]);proc.port.onmessage();const end=sent.pop();assert(end.end);assert.equal(end.seq,sent.length);assert.equal(end.gap,false);let count=0;sent.forEach((p,i)=>{assert.equal(p.seq,i);count+=p.pcm.length;assert(p.pcm.every(x=>Number.isFinite(x)&&Math.abs(x-.2)<1e-5))});assert(Math.abs(count-16000)<=2);return count}
for(const rate of [16000,44100,48000,96000,8000])console.log(rate,test(rate));
let Klass;const sent=[];vm.runInNewContext(code,{Float32Array,sampleRate:16000,AudioWorkletProcessor:class{constructor(){this.port={postMessage:x=>sent.push(x)}}},registerProcessor:(_,k)=>Klass=k});let p=new Klass();p.process([[new Float32Array(128)]]);p.process([[]]);p.port.onmessage();assert.equal(sent.at(-1).gap,true);console.log('5 resampling cases + gap passed.');
// A 12 kHz input aliases into 4 kHz at 16 kHz without anti-alias filtering.
// Measure after the startup transient; neither a DC-only test nor a sample count proves rejection.
function tone(rate,hz){
 let Klass;const sent=[];vm.runInNewContext(code,{Float32Array,sampleRate:rate,AudioWorkletProcessor:class{constructor(){this.port={postMessage:x=>sent.push(x)}}},registerProcessor:(_,k)=>Klass=k});
 const p=new Klass();for(let i=0;i<rate;i+=128){const a=Float32Array.from({length:Math.min(128,rate-i)},(_,j)=>Math.sin(2*Math.PI*hz*(i+j)/rate));p.process([[a]])}
 p.port.onmessage();const samples=sent.filter(x=>x.pcm).flatMap(x=>Array.from(x.pcm)).slice(1000);
 return Math.sqrt(samples.reduce((s,x)=>s+x*x,0)/samples.length);
}
for(const rate of [44100,48000,96000]){
 const pass=tone(rate,1000),stop=tone(rate,12000),db=20*Math.log10(stop/pass);
 assert(pass>.65&&pass<.75,'speech-band distortion');assert(db < -30,'alias rejection failed');console.log(rate,'12 kHz rejection dB',db.toFixed(1));
}
