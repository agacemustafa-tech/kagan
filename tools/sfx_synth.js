// SFX synthesis: physically-inspired sample generation (no audio files needed).
// Copied verbatim into index.html between the SFXGEN markers; also runnable in Node for previews.
// SFXGEN-BEGIN
const SFXGEN=(()=>{
  const TAU2=Math.PI*2;
  function rng(seed){let s=seed>>>0||1;return()=>{s^=s<<13;s>>>=0;s^=s>>>17;s^=s<<5;s>>>=0;return s/4294967296*2-1;};}
  // state-variable filter, cutoff may change per sample
  function svf(){let lp=0,bp=0;return(x,fc,q,sr)=>{const f=2*Math.sin(Math.PI*Math.min(fc,sr*.15)/sr);const hp=x-lp-q*bp;bp+=f*hp;lp+=f*bp;return{lp,bp,hp};};}
  function lp1(){let y=0;return(x,fc,sr)=>{y+=(1-Math.exp(-TAU2*fc/sr))*(x-y);return y;};}
  function norm(a,peak){for(let i=0;i<a.length;i++)if(!isFinite(a[i]))a[i]=0;let m=0;for(let i=0;i<a.length;i++)m=Math.max(m,Math.abs(a[i]));if(m>0){const k=peak/m;for(let i=0;i<a.length;i++)a[i]*=k;}return a;}
  function fade(a,sr,ms){const n=Math.min(a.length,Math.round(sr*ms/1000));for(let i=0;i<n;i++)a[a.length-1-i]*=i/n;return a;}
  const sat=(x,d)=>Math.tanh(x*d)/Math.tanh(d);

  // one cannon round: sharp muzzle crack + chest thump + short mechanical tail
  function cannon(sr,seed,o){o=o||{};const hi=o.hi||1,dur=o.dur||.16,n=Math.round(sr*dur),a=new Float32Array(n),r=rng(seed),f1=svf(),f2=lp1(),f4=lp1();
    for(let i=0;i<n;i++){const t=i/sr,w=r();
      const click=f4(w,3500,sr)*Math.exp(-t/.0009);
      const crack=f1(w,(1700*hi)*Math.exp(-t*9)+700*hi,.9,sr).bp*Math.exp(-t/.016)*1.1;
      const fr=(150*hi)*Math.exp(-t*25)+55*hi,ph=TAU2*(55*hi*t+(150*hi)*(1-Math.exp(-t*25))/25);
      const thump=Math.sin(ph)*Math.exp(-t/.032)*(fr>0?1:0);
      const tail=f2(w,900*hi,sr)*Math.exp(-t/.05)*.6;
      a[i]=sat(click*.9+crack+thump*.95+tail,1.8);}
    return fade(norm(a,.95),sr,8);}

  // rocket motor: ignition pop, roaring flutter that recedes (falling band = doppler/distance)
  function missile(sr,seed,o){o=o||{};const far=o.far?1:0,dur=far?1.9:.75,n=Math.round(sr*dur),a=new Float32Array(n),r=rng(seed),f1=svf(),f2=lp1(),f3=lp1(),fl=lp1(),dist=lp1(),soft=lp1();
    for(let i=0;i<n;i++){const t=i/sr,w=r();
      const ign=f2(w,far?3200:1600,sr)*Math.exp(-t/(far?.035:.02))*(far?.35:.6)+Math.sin(TAU2*(45*t+45*(1-Math.exp(-t*12))/12))*Math.exp(-t/.08)*(far?.3:.8);
      const flut=1+.28*Math.sin(TAU2*23*t+3*Math.sin(TAU2*1.7*t))+.6*fl(r(),35,sr);
      const fc=far?650+1500*Math.exp(-t*1.6):380+700*Math.exp(-t*4);
      const motor=(f1(w,fc,.7,sr).bp*(far?1.1:.8)+f3(w,far?280:220,sr)*1.4)*flut;
      const env=Math.min(1,t/.03)*Math.exp(-t/(far?.7:.18));
      let v=ign+motor*env;v=far?dist(v,1300,sr):soft(v,1800,sr);a[i]=sat(v,1.5);}
    return fade(norm(a,far?.6:.9),sr,far?40:60);}

  // alternative launch sounds (style 1: launcher pop, 2: passing whoosh)
  function launch(sr,seed,style){const dur=style===1?.4:.6,n=Math.round(sr*dur),a=new Float32Array(n),r=rng(seed),f1=svf(),f2=lp1(),f3=lp1();
    for(let i=0;i<n;i++){const t=i/sr,w=r();let v;
      if(style===1){v=Math.sin(TAU2*(70*t+90*(1-Math.exp(-t*30))/30))*Math.exp(-t/.045)*1.0+f2(w,1200,sr)*Math.exp(-t/.03)*.5+f1(w,900,.8,sr).bp*Math.min(1,t/.02)*Math.exp(-t/.09)*.5;}
      else{const fc=500+2200*Math.sin(Math.PI*Math.min(1,t/dur))**2;const env=Math.sin(Math.PI*Math.min(1,t/dur))**1.5;v=f1(w,fc,1.4,sr).bp*env*.9+f3(w,300,sr)*env*.6;}
      a[i]=sat(v,1.3);}
    return fade(norm(a,.85),sr,30);}

  // explosion: blast crack + sweeping fireball + low rumble + sub thump + falling debris
  function explosion(sr,seed,s){const dur=.9+1.9*s,n=Math.round(sr*dur),r=rng(seed),f1=svf(),br=lp1(),f2=lp1(),f3=svf();
    const C=[0,1,2,3,4].map(()=>new Float32Array(n)),ck=lp1();let brown=0,gEnv=0;
    const tb=.07+.16*s,td=.14+.4*s,tr=.3+1.0*s,sub=60-18*s;
    for(let i=0;i<n;i++){const t=i/sr,w=r();
      brown=brown*.997+w*.06;
      C[0][i]=ck(w,2200+1500*s,sr)*Math.exp(-t/.006);                                                   // blast crack
      C[1][i]=f1(w,260+(1500+900*s)*Math.exp(-t/tb),1.3,sr).lp*Math.min(1,t/.003)*Math.exp(-t/td); // fireball
      C[2][i]=f2(br(brown,140-50*s,sr),70+30*(1-s),sr)*Math.min(1,t/.012)*Math.exp(-t/tr); // rumble
      C[3][i]=Math.sin(TAU2*(sub*t+(sub*1.4)*(1-Math.exp(-t*7))/7))*Math.exp(-t/(.12+.18*s)); // sub thump
      if(Math.random()<(70*Math.exp(-t/(.35+.4*s)))/sr)gEnv=.3+Math.random()*.7;     // debris grains
      gEnv*=Math.exp(-1/(sr*.004));C[4][i]=f3(w,1500+1200*Math.random(),1.2,sr).bp*gEnv;}
    // phone speakers barely reproduce < 200 Hz: the fireball body carries the sound, saturation adds audible harmonics to the low end
    const g=[.3-.1*s,1.2,.16+.1*s,.35+.1*s,.08];C.forEach(c=>norm(c,1));
    const a=new Float32Array(n);for(let i=0;i<n;i++)a[i]=sat(C[0][i]*g[0]+C[1][i]*g[1]+C[2][i]*g[2]+C[3][i]*g[3]+C[4][i]*g[4],2.6);
    return fade(norm(a,.97),sr,60);}

  function mix(sr,parts,dur){const n=Math.round(sr*dur),a=new Float32Array(n);parts.forEach(([b,at,g])=>{const o=Math.round(at*sr);for(let i=0;i<b.length&&i+o<n;i++)a[i+o]+=b[i]*g;});return a;}
  function bomb(sr,seed){const main=explosion(sr,seed,1.3),second=explosion(sr,seed+7,.7),third=explosion(sr,seed+11,.5);
    const a=mix(sr,[[main,0,1],[second,.18,.55],[third,.42,.4]],3.6);for(let i=0;i<a.length;i++)a[i]=sat(a[i],1.4);return fade(norm(a,.97),sr,120);}

  // our jet takes a hit: hard impact + ringing airframe metal + crunch
  function hit(sr,seed){const dur=.75,n=Math.round(sr*dur),a=new Float32Array(n),r=rng(seed),f1=lp1(),f2=svf();
    const modes=[[410,.26],[1130,.19],[1870,.13],[2650,.09],[3420,.07]].map(([f,tau])=>[f*(1+r()*.03),tau,Math.random()*6]);
    for(let i=0;i<n;i++){const t=i/sr,w=r();
      const imp=f1(w,4200,sr)*Math.exp(-t/.012)*1.4+Math.sin(TAU2*(50*t+70*(1-Math.exp(-t*18))/18))*Math.exp(-t/.06);
      let ring=0;modes.forEach(([f,tau,p])=>ring+=Math.sin(TAU2*f*t+p)*Math.exp(-t/tau));
      const crunch=f2(w,1500,.8,sr).bp*Math.exp(-t/.08)*(0.6+0.4*Math.sin(TAU2*37*t));
      a[i]=sat(imp+crunch*.8,1.6);} // no ringing modes: they sounded like a doorbell
    return fade(norm(a,.92),sr,30);}

  // flare dispenser: four pyrotechnic pops then burning hiss
  function flare(sr,seed){const dur=1.3,n=Math.round(sr*dur),a=new Float32Array(n),r=rng(seed),f1=svf(),hpS=lp1(),f3=svf();
    const pops=[0,.07,.145,.22];
    for(let i=0;i<n;i++){const t=i/sr,w=r();let v=0;
      pops.forEach(p0=>{const u=t-p0;if(u>=0&&u<.12)v+=Math.sin(TAU2*(90*u+120*(1-Math.exp(-u*40))/40))*Math.exp(-u/.02)*.8+f1(w,2400,.8,sr).bp*Math.exp(-u/.014)*1.2;});
      const hiss=(w-hpS(w,1800,sr))*Math.min(1,Math.max(0,t-.05)/.08)*Math.exp(-Math.max(0,t-.1)/.45)*.35;
      const crackle=f3(w,5000,1,sr).bp*(Math.random()<.02?1:.1)*Math.exp(-t/.6)*.3;
      a[i]=sat(v+hiss+crackle,1.5);}
    return fade(norm(a,.85),sr,60);}

  // seamless jet engine loop: deep roar + exhaust hiss + faint turbine whine
  function engine(sr,seed){const L=Math.round(sr*2.4),X=Math.round(sr*.3),n=L+X,b=new Float32Array(n),r=rng(seed),f1=lp1(),f2=svf(),f3=lp1();let brown=0;
    for(let i=0;i<n;i++){const t=i/sr,w=r();brown=brown*.996+w*.07;
      const roar=f1(brown,380,sr)*6;
      const hiss=f2(w,2300,.5,sr).bp*.35;
      const mod=1+.08*f3(r(),3,sr)*20;
      const whine=(Math.sin(TAU2*3150*t+.4*Math.sin(TAU2*.7*t))*.022+Math.sin(TAU2*6300*t)*.007);
      b[i]=(roar*mod+hiss+whine);}
    const a=new Float32Array(L);for(let i=0;i<L;i++)a[i]=b[i];for(let i=0;i<X;i++){const k=i/X;a[i]=b[i]*k+b[L+i]*(1-k);}
    return norm(a,.9);}

  // outdoor reverb impulse (stereo): early slap + darkening diffuse tail
  function impulse(sr,seed){const n=Math.round(sr*1.5),L=new Float32Array(n),R=new Float32Array(n),r=rng(seed),fa=lp1(),fb=lp1();
    for(let i=0;i<n;i++){const t=i/sr,fc=6000*Math.exp(-t*2.2)+300,e=Math.exp(-t/.38)*(t<.012?t/.012:1);
      L[i]=fa(r(),fc,sr)*e;R[i]=fb(r(),fc,sr)*e;}
    const slap=Math.round(sr*.09);L[slap]+=.5;R[slap+Math.round(sr*.011)]+=.45;return[L,R];}

  return{cannon,missile,launch,explosion,bomb,hit,flare,engine,impulse};
})();
// SFXGEN-END
if(typeof module!=='undefined')module.exports=SFXGEN;
