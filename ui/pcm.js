/* Sequence, gap and bounded rate conversion; no inference in audio callback. */
class Frames extends AudioWorkletProcessor {
 constructor(){super();this.samples=new Float32Array(1024);this.i=0;this.seq=0;this.acc=0;this.prev=0;this.started=false;this.done=false;this.gap=false;
 this.port.onmessage=()=>{if(this.i)this.emit();this.port.postMessage({end:true,seq:this.seq,gap:this.gap});this.done=true};
 if(sampleRate>16000){
  // Causal Blackman-windowed low pass, scaled for high device sample rates.
  const taps=Math.min(255,Math.max(63,2*Math.ceil(sampleRate/1250)+1)),m=(taps-1)/2,fc=6500/sampleRate;
  this.coeff=new Float32Array(taps);this.ring=new Float32Array(taps);this.pos=0;let sum=0;
  for(let i=0;i<taps;i++){const x=i-m,w=.42-.5*Math.cos(2*Math.PI*i/(taps-1))+.08*Math.cos(4*Math.PI*i/(taps-1));const v=(x===0?2*fc:Math.sin(2*Math.PI*fc*x)/(Math.PI*x))*w;this.coeff[i]=v;sum+=v}
  for(let i=0;i<taps;i++)this.coeff[i]/=sum;
 }
 }
 emit(){this.port.postMessage({seq:this.seq++,pcm:this.samples.slice(0,this.i)});this.i=0}
 push(x){this.samples[this.i++]=x;if(this.i===this.samples.length)this.emit()}
 filter(x){const r=this.ring,c=this.coeff;if(!r)return x;
  if(!this.started)r.fill(x);
  r[this.pos]=x;let sum=0,j=this.pos;
  for(let i=0;i<c.length;i++){sum+=r[j]*c[i];if(--j<0)j=r.length-1}
  if(++this.pos===r.length)this.pos=0;return sum
 }
 process(inputs){
  if(this.done)return false;
  const plane=inputs[0]?.[0];
  if(!plane||!plane.length){if(this.started)this.gap=true;return true}
  if(sampleRate===16000){this.started=true;for(const x of plane)this.push(x);return true}
  for(const raw of plane){
   const x=this.filter(raw);
   if(!this.started){this.prev=x;this.started=true;continue}
   const old=this.acc;this.acc+=16000;let crossed=sampleRate-old;
   while(this.acc>=sampleRate){this.push(this.prev+(x-this.prev)*crossed/16000);this.acc-=sampleRate;crossed+=sampleRate}
   this.prev=x;
  }
  return true
 }
}
registerProcessor('capture',Frames)
