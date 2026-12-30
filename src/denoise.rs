//! Bounded offline spectral noise reduction for 16 kHz mono PCM.
//! A conservative stationary-noise estimator, not diarization, echo cancellation,
//! neural voice separation or evidence that a transcript is correct.
use std::f32::consts::PI;
const N:usize=512;
const H:usize=N/2;
#[derive(Clone,Copy,Default)]
struct Complex { re:f32, im:f32 }
impl Complex {
    fn mul(self, b:Self)->Self{Self{re:self.re*b.re-self.im*b.im,im:self.re*b.im+self.im*b.re}}
    fn power(self)->f32{self.re*self.re+self.im*self.im}
}
fn fft(a:&mut [Complex;N], inverse:bool){
    let mut j=0;
    for i in 1..N{
        let mut bit=N>>1;
        while j&bit!=0{j^=bit;bit>>=1;}
        j^=bit;
        if i<j{a.swap(i,j);}
    }
    let mut len=2;
    while len<=N{
        let ang=if inverse{2.0*PI/len as f32}else{-2.0*PI/len as f32};
        let step=Complex{re:ang.cos(),im:ang.sin()};
        for start in (0..N).step_by(len){
            let mut w=Complex{re:1.,im:0.};
            for k in 0..len/2{
                let u=a[start+k];let v=a[start+k+len/2].mul(w);
                a[start+k]=Complex{re:u.re+v.re,im:u.im+v.im};
                a[start+k+len/2]=Complex{re:u.re-v.re,im:u.im-v.im};
                w=w.mul(step);
            }
        }
        len*=2;
    }
    if inverse{for x in a{x.re/=N as f32;x.im/=N as f32;}}
}
fn frame(samples:&[f32],start:isize,window:&[f32;N])->[Complex;N]{
    let mut a=[Complex::default();N];
    for i in 0..N{let j=start+i as isize;if j>=0&&(j as usize)<samples.len(){a[i].re=samples[j as usize]*window[i];}}
    fft(&mut a,false);a
}
fn process(samples:&[f32])->Vec<f32>{
    if samples.len()<4096{return samples.to_vec();}
    // Square-root Hann, analysis + synthesis product gives the Hann COLA window.
    let window:[f32;N]=std::array::from_fn(|i|(0.5-0.5*(2.*PI*i as f32/N as f32).cos()).max(0.).sqrt());
    let starts:Vec<isize>=(0..=(samples.len()+H-1)/H).map(|i|i as isize*H as isize-H as isize).collect();
    let mut powers=Vec::with_capacity(starts.len());
    for &start in &starts{
        let a=frame(samples,start,&window);
        let p:[f32;H+1]=std::array::from_fn(|k|a[k].power());
        // Don't estimate the noise floor from artificial edge padding.
        let interior=start>=0 && (start as usize+N)<=samples.len();
        powers.push((p,p.iter().sum::<f32>(),interior));
    }
    let mut quiet:Vec<usize>=(0..powers.len()).filter(|&i|powers[i].2).collect();
    quiet.sort_unstable_by(|&a,&b|powers[a].1.total_cmp(&powers[b].1));
    let count=(quiet.len()/5).max(1);
    let mut noise=[0.;H+1];
    for &i in quiet.iter().take(count){
        for (k,v) in noise.iter_mut().enumerate(){*v+=powers[i].0[k]/count as f32;}
    }
    let mut output=vec![0.;samples.len()];
    let mut norm=vec![0.;samples.len()];
    let mut smooth=[1.;H+1];
    for (index,&start) in starts.iter().enumerate(){
        let mut a=frame(samples,start,&window);
        for k in 0..=H{
            // Bounded spectral subtraction. Never zero a bin; preserve speech
            // harmonics and avoid abrupt musical-noise fluctuations.
            let power=powers[index].0[k];
            let desired=(1.-1.20*noise[k]/power.max(1e-12)).max(0.12).sqrt();
            let alpha=if desired<smooth[k]{0.25}else{0.65};
            smooth[k]=alpha*smooth[k]+(1.-alpha)*desired;
            a[k].re*=smooth[k];a[k].im*=smooth[k];
            if k>0&&k<H{a[N-k].re*=smooth[k];a[N-k].im*=smooth[k];}
        }
        fft(&mut a,true);
        for i in 0..N{let j=start+i as isize;if j>=0&&(j as usize)<samples.len(){
            output[j as usize]+=a[i].re*window[i];norm[j as usize]+=window[i]*window[i];
        }}
    }
    output.iter_mut().zip(norm).for_each(|(x,w)|*x/=w.max(1e-6));output
}
/// Preserve the entire canonical WAV header and frame count. If malformed or
/// too short, do not alter input. Caller already validates and gates speech.
pub fn reduce(wav:&[u8])->Vec<u8>{
    if !crate::audio::valid_wav(wav){return wav.to_vec()}
    let samples:Vec<f32>=wav[44..].chunks_exact(2).map(|p|i16::from_le_bytes([p[0],p[1]])as f32/32768.).collect();
    if samples.len()<4096{return wav.to_vec()}
    let output=process(&samples);
    let mut b=wav[..44].to_vec();
    b.reserve(wav.len()-44);
    for x in output{b.extend_from_slice(&((x*32768.).round().clamp(-32768.,32767.)as i16).to_le_bytes());}
    b
}
#[cfg(test)]
mod tests{
    use super::*;
    #[test] fn fft_roundtrip(){let mut a:[Complex;N]=std::array::from_fn(|i|Complex{re:(i as f32*0.12).sin(),im:0.});let b=a;fft(&mut a,false);fft(&mut a,true);for i in 0..N{assert!((a[i].re-b[i].re).abs()<0.0001);assert!(a[i].im.abs()<0.0001);}}
    #[test]fn bounded_and_silence(){for n in [0,1,4096,16000,32001,400000]{let p=process(&vec![0.;n]);assert_eq!(p.len(),n);assert!(p.iter().all(|x|x.is_finite()&&x.abs()<1e-7));}}
    #[test]fn stationary_noise_reduction(){let mut seed=17u32;let (clean,noisy):(Vec<f32>,Vec<f32>)=(0..32000).map(|i|{
        seed=seed.wrapping_mul(1664525).wrapping_add(1013904223);
        let noise=(seed as f32/u32::MAX as f32-0.5)*0.12;
        let s=if (i/4000)%2==0{0.}else{0.25*(i as f32*2.*PI*440./16000.).sin()};(s,s+noise)
    }).unzip();let out=process(&noisy);let err=|a:&[f32]|a.iter().zip(&clean).map(|(x,y)|(x-y).powi(2)).sum::<f32>();assert!(err(&out)<0.8*err(&noisy),"noise error not reduced");}
}
