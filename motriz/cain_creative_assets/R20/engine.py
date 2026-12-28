"""R20 local candidate primitives. Pure bounded values; no I/O, network, audio fetch or protected reconstruction."""
import math,cmath,statistics as st,re,json,hashlib,csv,io,unicodedata,collections,itertools
ops={}
def op(name,fn):ops[name]=fn
def req(ok,msg='precondition'):
 if not ok:raise ValueError(msg)
def seq(x):req(isinstance(x,list) and len(x)<=4096);return x
def same(a,b):req(len(a)==len(b) and len(a)>0,'aligned equal lengths');return zip(a,b)
def pos(x):req(isinstance(x,(int,float)) and not isinstance(x,bool) and x>0);return x
def nonneg(x):req(isinstance(x,(int,float)) and not isinstance(x,bool) and x>=0);return x
def ni(x):req(type(x)is int and 0<=x<=1000000);return x
def lg(x):return math.log10(pos(x))
def qrank(values,p):x=sorted(seq(values));req(x and 0<=p<=1);return x[max(0,math.ceil(p*len(x))-1)]
def std(x):req(len(x)>0);return st.pstdev(x)
def dif(x):return [b-a for a,b in zip(x,x[1:])]
def mad(x):m=st.median(x);return st.median(abs(a-m) for a in x)
def clip(x,a,b):return min(max(x,a),b)
def intervals(xs):
 res=[]
 for a,b in sorted(seq(xs)):
  req(a<=b)
  if res and a<=res[-1][1]:res[-1][1]=max(res[-1][1],b)
  else:res.append([a,b])
 return res
def gaps(cues,duration):
 req(duration>=0);v=0;out=[]
 for a,b in intervals(cues):
  req(0<=a<=b<=duration)
  if a>v:out.append([v,a])
  v=b
 if v<duration:out.append([v,duration])
 return out
def overlap_count(xs):
 return sum(max(a,c)<min(b,d) for (a,b),(c,d) in itertools.combinations(xs,2))
def runlong(flags):
 best=cur=0
 for b in flags:cur=cur+1 if b else 0;best=max(best,cur)
 return best
def fir_mag(taps,freq):
 req(taps and freq and all(0<=f<=.5 for f in freq))
 return [abs(sum(t*cmath.exp(-2j*math.pi*f*i) for i,t in enumerate(taps))) for f in freq]
def roots(a,b,c):
 req(a!=0);d=cmath.sqrt(b*b-4*a*c);return [(-b+d)/(2*a),(-b-d)/(2*a)]
def stable_log_ratio(a,b):return lg(a)-lg(b)
def combine(levels):
 req(levels);m=max(levels);return m+10*lg(math.fsum(10**((v-m)/10) for v in levels))
def fade(x,reverse=False):
 req(len(x)>=2);n=len(x)-1;return [v*((n-i if reverse else i)/n) for i,v in enumerate(x)]
def window_cola(window,hop):
 req(type(hop)is int and 0<hop<=len(window));v=[sum(window[i::hop]) for i in range(hop)];return {'sums':v,'constant':max(v)-min(v)<=1e-12}
def rational(sr_in,sr_out):
 req(type(sr_in)is int and type(sr_out)is int and sr_in>0 and sr_out>0);g=math.gcd(sr_in,sr_out);return [sr_out//g,sr_in//g]
def groupdelay(taps):req(taps and max(abs(x-y) for x,y in zip(taps,taps[::-1]))<=1e-12);return (len(taps)-1)/2
def fractional(x,delay):
 req(0<=delay<=len(x));out=[]
 for i in range(len(x)):
  k=math.floor(i-delay);f=i-delay-k
  a=x[k] if 0<=k<len(x) else 0;b=x[k+1] if 0<=k+1<len(x) else 0
  out.append(a*(1-f)+b*f)
 return out
def release(envelope,threshold):
 req(envelope);i=max(range(len(envelope)),key=lambda k:envelope[k]);return next((k for k in range(i+1,len(envelope)) if envelope[k]<=threshold),None)
def winsor(x,k):
 a=sorted(x);req(type(k)is int and 0<=2*k<len(a));return st.mean(clip(v,a[k],a[-k-1]) for v in a)
def endian(bytes,expected):
 req(len(bytes)%2==0 and all(type(v)is int and 0<=v<=255 for v in bytes))
 raw=__builtins__['bytes'](bytes) if isinstance(__builtins__,dict) else __builtins__.bytes(bytes)
 return {'le':[int.from_bytes(raw[i:i+2],'little',signed=True) for i in range(0,len(raw),2)]==expected,'be':[int.from_bytes(raw[i:i+2],'big',signed=True) for i in range(0,len(raw),2)]==expected}
def extend24(bytes):
 req(len(bytes)%3==0 and all(type(v)is int and 0<=v<=255 for v in bytes))
 out=[]
 for i in range(0,len(bytes),3):
  n=bytes[i]|bytes[i+1]<<8|bytes[i+2]<<16;out.append(n-(1<<24) if n&(1<<23) else n)
 return out
def backlog(arrivals,consumption):
 v=best=0
 for a,b in same(arrivals,consumption):req(a>=0 and b>=0);v=max(0,v+a-b);best=max(best,v)
 return best
def overshoot(taps):
 final=sum(taps);req(final!=0);v=0;peak=0
 for t in taps:v+=t;peak=max(peak,v/final-1)
 return max(0,peak)
def unwrap(phases):
 if not phases:return []
 out=[phases[0]]
 for p,q in zip(phases,phases[1:]):out.append(out[-1]+(q-p+math.pi)%(2*math.pi)-math.pi)
 return out
def covlag(x,lag):
 req(type(lag)is int and 0<=lag<len(x));m=st.mean(x);return math.fsum((x[i]-m)*(x[i+lag]-m) for i in range(len(x)-lag))/(len(x)-lag)
def tolerance_count(a,b,tolerance):
 req(tolerance>=0);a=sorted(a);b=sorted(b);i=j=n=0
 while i<len(a) and j<len(b):
  if abs(a[i]-b[j])<=tolerance:n+=1;i+=1;j+=1
  elif a[i]<b[j]:i+=1
  else:j+=1
 return n
def plateau(envelope,threshold,tolerance):
 req(tolerance>=0);best=cur=0;prev=None
 for x in envelope:
  if x>=threshold:cur=cur+1 if prev is not None and abs(x-prev)<=tolerance else 1;best=max(best,cur);prev=x
  else:cur=0;prev=None
 return best
def width(x,threshold):
 req(x);i=max(range(len(x)),key=lambda k:abs(x[k]));req(threshold>=0)
 if abs(x[i])<threshold:return 0
 a=b=i
 while a>0 and abs(x[a-1])>=threshold:a-=1
 while b+1<len(x) and abs(x[b+1])>=threshold:b+=1
 return b-a+1
def event_cv(timestamps):
 d=dif(timestamps);req(d and min(d)>0);return std(d)/st.mean(d)
def coverage(xs,total):
 req(total>0);v=intervals(xs);req(all(0<=a<=b<=total for a,b in v));return sum(b-a for a,b in v)/total
def provenance(edges,nodes):
 req(len(set(nodes))==len(nodes));ix={n:i for i,n in enumerate(nodes)}
 if any(a not in ix or b not in ix for a,b in edges):return False
 return layers(len(nodes),[[ix[a],ix[b]] for a,b in edges],False) is not None
# Audio utility / local PCM editing / calibrated analysis only.
op('sample_to_ms',lambda sample,sr:1000*ni(sample)/pos(sr))
op('ms_to_sample',lambda ms,sr:round(nonneg(ms)*pos(sr)/1000))
op('frame_count',lambda n,frame,hop:max(0,1+math.floor((ni(n)-pos(frame))/pos(hop))))
op('tail_pad',lambda n,frame,hop:max(0,frame-ni(n))+(-(max(n,frame)-frame))%int(pos(hop)))
op('rational_resample',rational)
op('nyquist_guard',lambda freq,sr:0<=freq<pos(sr)/2)
op('bin_to_hz',lambda bin,nfft,sr:ni(bin)*pos(sr)/pos(nfft))
op('hz_to_bin',lambda freq,nfft,sr:round(nonneg(freq)*pos(nfft)/pos(sr)))
op('window_cola',window_cola)
op('fir_symmetry',lambda taps:max(abs(a-b) for a,b in zip(taps,taps[::-1])))
op('fir_dc_gain',lambda taps:math.fsum(taps))
op('fir_group_delay',groupdelay)
op('quant_error_bound',lambda bits,peak:pos(peak)/2**min(ni(bits),64))
op('gain_db_linear',lambda db:10**(db/20))
op('amplitude_ratio_db',lambda a,b:20*stable_log_ratio(a,b))
op('power_ratio_db',lambda a,b:10*stable_log_ratio(a,b))
op('combine_uncorrelated_db',combine)
op('calibrated_snr_db',lambda signal,noise:10*stable_log_ratio(signal,noise))
op('peak_headroom_gain',lambda peak,ceiling:nonneg(ceiling)/pos(peak))
op('constant_power_pan_gain',lambda pan:[math.cos((clip(pan,-1,1)+1)*math.pi/4),math.sin((clip(pan,-1,1)+1)*math.pi/4)])
op('channel_frame_integrity',lambda channels:bool(channels and len(channels[0])>0 and len({len(x) for x in channels})==1))
op('fold_mono',lambda left,right:[(a+b)/2 for a,b in same(left,right)])
op('swap_channels',lambda left,right:[list(right),list(left)] if len(left)==len(right) else (_ for _ in ()).throw(ValueError('alignment')))
op('silence_pad',lambda x,before,after:([0]*min(ni(before),4096))+x+([0]*min(ni(after),4096)))
op('trim_interval',lambda x,start,end:x[start:end] if type(start)is int and type(end)is int and 0<=start<=end<=len(x) else (_ for _ in ()).throw(ValueError('range')))
op('remove_mean',lambda x:[v-st.mean(x) for v in x])
op('linear_fade_in',lambda x:fade(x))
op('linear_fade_out',lambda x:fade(x,True))
op('equal_power_join',lambda a,b:[x*math.cos(i*math.pi/(2*(len(a)-1)))+y*math.sin(i*math.pi/(2*(len(a)-1))) for i,(x,y) in enumerate(same(a,b))])
op('fractional_delay',fractional)
op('attack_threshold',lambda envelope,threshold:next((i for i,x in enumerate(envelope) if x>=threshold),None))
op('release_threshold',release)
op('noise_mad',mad)
op('winsor_mean',winsor)
op('quantization_step',lambda bits,peak:2*pos(peak)/2**min(ni(bits),64))
op('phase_to_delay',lambda degrees,freq:degrees/(360*pos(freq)))
op('acoustic_wavelength',lambda speed,freq:pos(speed)/pos(freq))
op('propagation_time',lambda distance,speed:nonneg(distance)/pos(speed))
op('free_field_attenuation',lambda r1,r2:20*stable_log_ratio(r1,r2))
op('sabine_prediction',lambda volume,absorption:.161*pos(volume)/pos(absorption))
op('riff_chunk_bounds',lambda chunks,size:all(type(a)is int and type(b)is int and 0<=a and 0<=b and a+b+(b%2)<=size for a,b in chunks))
op('pcm_frame_bytes',lambda channels,bits:int(pos(channels))*math.ceil(pos(bits)/8))
op('pcm_duration_contract',lambda bytes,block_align,sr:bytes/block_align/pos(sr) if ni(bytes)%int(pos(block_align))==0 else (_ for _ in ()).throw(ValueError('partial frame')))
op('pcm_endianness_probe',endian)
op('pcm_sign_extend24',extend24)
op('pcm_float_finite',lambda samples:all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) for x in samples))
op('audio_header_declared_duration',lambda frames,sr,duration:abs(ni(frames)/pos(sr)-nonneg(duration))<=1/sr)
op('cue_bounds',lambda cues,duration:all(0<=a<b<=duration for a,b in cues))
op('cue_overlap',lambda cues:overlap_count(cues))
op('cue_gaps',gaps)
op('timestamp_monotonic',lambda events:all(x>=0 for x in dif(events)))
op('clock_drift_ppm',lambda real,nominal:(pos(real)/pos(nominal)-1)*1e6)
op('latency_budget',lambda latencies,ceiling:nonneg(ceiling)-sum(nonneg(x) for x in latencies))
op('buffer_underrun_count',lambda capacity,demand:sum(b>a for a,b in same(capacity,demand)))
op('buffer_minimum',backlog)
op('block_jitter_median',lambda timestamps:mad(dif(timestamps)))
op('zero_padding_audit',lambda original,output,before,after:output==[0]*ni(before)+original+[0]*ni(after))
op('edit_boundary_discontinuity',lambda a,b:abs(a-b))
op('fade_monotonic_audit',lambda envelope,direction:all(v>=0 for v in dif(envelope)) if direction=='up' else all(v<=0 for v in dif(envelope)) if direction=='down' else False)
op('crossfade_power_audit',lambda a,b:max(abs(x*x+y*y-1) for x,y in same(a,b)))
op('fir_step_response_bounds',overshoot)
op('fir_impulse_energy',lambda taps:math.fsum(t*t for t in taps))
op('fir_convolution_cost',lambda taps,frames:ni(taps)*ni(frames))
op('fir_stopband_sampled',lambda taps,freq:max(fir_mag(taps,freq)))
op('fir_passband_ripple',lambda taps,freq:20*stable_log_ratio(max(fir_mag(taps,freq)),min(fir_mag(taps,freq))))
op('biquad_pole_stability',lambda a1,a2:all(abs(z)<1 for z in roots(1,a1,a2)))
op('biquad_zero_response',lambda b0,b1,b2:[[z.real,z.imag] for z in roots(b0,b1,b2)])
op('onepole_time_constant',lambda alpha,sr:-1/(pos(sr)*math.log(alpha)) if 0<alpha<1 else (_ for _ in ()).throw(ValueError('stable pole')))
op('envelope_plateau_duration',plateau)
op('envelope_rise_slope',lambda initial,final,seconds:(final-initial)/pos(seconds))
op('envelope_decay_ratio',lambda initial,final:nonneg(final)/pos(initial))
op('crest_history_delta',lambda levels:dif(levels))
op('level_percentile_envelope',lambda levels,p:qrank(levels,p))
op('quiet_run_duration',lambda envelope,threshold:runlong(v<threshold for v in envelope))
op('impulse_peak_width',width)
op('impulse_centroid_time',lambda x:sum(i*v*v for i,v in enumerate(x))/pos(sum(v*v for v in x)))
op('window_energy_enbw',lambda window:len(window)*sum(v*v for v in window)/pos(sum(window)**2))
op('window_coherent_gain',lambda window:st.mean(window))
op('window_scalloping_estimate',lambda window:20*stable_log_ratio(abs(sum(v*cmath.exp(-1j*math.pi*i/len(window)) for i,v in enumerate(window))),abs(sum(window))))
op('spectral_contrast_subband',lambda magnitudes,p_low,p_high:20*stable_log_ratio(qrank(magnitudes,p_high),qrank(magnitudes,p_low)))
op('spectral_notch_depth',lambda reference,notch:20*stable_log_ratio(notch,reference))
op('spectral_phase_unwrap',unwrap)
op('spectral_group_delay_grid',lambda phases,omega:[-a/pos(b) for a,b in same(dif(unwrap(phases)),dif(omega))])
op('harmonic_fold_index',lambda freq,sr:min(freq%pos(sr),sr-freq%sr))
op('spectral_band_fraction',lambda power,start,end:sum(power[start:end])/pos(sum(power)) if 0<=start<end<=len(power) and min(power)>=0 else (_ for _ in ()).throw(ValueError('band')))
op('autocov_lag_unbiased',covlag)
op('autocov_lag_confidence',lambda variance,n:nonneg(variance)/math.sqrt(pos(n)))
op('polarity_consistency',lambda a,b:st.mean(x*y>0 for x,y in same(a,b) if x and y))
op('crossfade_alignment_slack',lambda delta,tolerance:nonneg(tolerance)-abs(delta))
op('anchor_offset_consensus',lambda anchors: {'median':st.median([b-a for a,b in anchors]),'mad':mad([b-a for a,b in anchors])})
op('event_density_interval',lambda count,duration:ni(count)/pos(duration))
op('event_interval_cv',event_cv)
op('event_tolerance_count',tolerance_count)
op('provenance_chain_check',provenance)
op('audio_manifest_channels',lambda channels:sorted(channels)==list(range(len(channels))) and bool(channels))
op('sample_format_compat',lambda a,b:all(k in a and k in b and a[k]==b[k] for k in ('sr','channels','format')))
op('loop_boundary_score',lambda x:abs(x[-1]-x[0])+abs((x[-1]-x[-2])-(x[1]-x[0])) if len(x)>=2 else (_ for _ in ()).throw(ValueError('length')))
op('source_coverage_set',lambda intervals,total:coverage(intervals,total))
op('timestamp_roundtrip_error',lambda ms,sr:abs(ms-1000*round(ms*pos(sr)/1000)/sr))
op('audio_annotation_schema',lambda annotation:isinstance(annotation.get('label'),str) and isinstance(annotation.get('start'),(int,float)) and isinstance(annotation.get('end'),(int,float)) and 0<=annotation['start']<annotation['end'] and ('confidence' not in annotation or 0<=annotation['confidence']<=1))
# Generic utilities; no access to real filesystem, identities, sensitive hardware or private data.
def area(r):a,b,c,d=r;req(c>=a and d>=b);return (c-a)*(d-b)
def inter(a,b):area(a);area(b);return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
def fit(src,dst,fill=False):req(min(src)>0 and min(dst)>0);s=(max if fill else min)(dst[0]/src[0],dst[1]/src[1]);return [src[0]*s,src[1]*s]
def focus_cycle(next):
 seen=set();i=0
 while i is not None and 0<=i<len(next):
  if i in seen:return True
  seen.add(i);i=next[i]
 return False
def luminance(rgb):
 req(len(rgb)==3 and all(0<=v<=1 for v in rgb))
 return sum(k*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for k,v in zip((.2126,.7152,.0722),rgb))
def layers(n,edges,err=True):
 req(type(n)is int and 0<=n<=4096);ind=[0]*n;out=[[] for _ in range(n)]
 for a,b in edges:req(type(a)is int and type(b)is int and 0<=a<n and 0<=b<n);out[a].append(b);ind[b]+=1
 cur=[i for i in range(n) if ind[i]==0];res=[]
 while cur:
  res.append(cur);nxt=[]
  for a in cur:
   for b in out[a]:
    ind[b]-=1
    if ind[b]==0:nxt.append(b)
  cur=sorted(nxt)
 if sum(map(len,res))!=n:
  if err:raise ValueError('cycle')
  return None
 return res
def longest(n,edges):
 l=layers(n,edges);d=[0]*n;out=[[] for _ in range(n)]
 for a,b in edges:out[a].append(b)
 for layer in l:
  for a in layer:
   for b in out[a]:d[b]=max(d[b],d[a]+1)
 return max(d,default=0)
def uniq(records,key):
 seen=set();out=[]
 for r in records:
  k=json.dumps(r[key],sort_keys=True)
  if k not in seen:seen.add(k);out.append(r)
 return out
def merge(a,b):return {'merged':{**a,**{k:v for k,v in b.items() if k not in a or a[k]==v}},'conflicts':sorted(k for k in a.keys()&b.keys() if a[k]!=b[k])}
def natural(strings):return sorted(strings,key=lambda x:[(0,int(p)) if p.isdigit() else (1,p.casefold()) for p in re.split(r'(\d+)',x)])
def weighted(values,weights):
 req(len(values)==len(weights)>0 and min(weights)>=0 and sum(weights)>0);v=sorted(zip(values,weights));a=0
 for x,w in v:
  a+=w
  if a>=sum(weights)/2:return x
def wilson(success,n,z):
 req(0<=success<=n and n>0 and z>0);p=success/n;d=1+z*z/n;m=(p+z*z/(2*n))/d;h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d;return [max(0,m-h),min(1,m+h)]
def cosine(a,b):
 v=list(same(a,b));sa=max(abs(x) for x in a);sb=max(abs(x) for x in b);pos(sa);pos(sb);u=[x/sa for x in a];w=[x/sb for x in b];return math.fsum(x*y for x,y in zip(u,w))/math.sqrt(math.fsum(x*x for x in u)*math.fsum(y*y for y in w))
def remainder(weights,total):
 req(weights and min(weights)>=0 and sum(weights)>0 and type(total)is int and total>=0)
 raw=[total*w/sum(weights) for w in weights];out=[math.floor(v) for v in raw]
 for i in sorted(range(len(raw)),key=lambda i:(-(raw[i]-out[i]),i))[:total-sum(out)]:out[i]+=1
 return out
def pg_area(points):
 req(len(points)>=3);return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(points,points[1:]+points[:1])))/2
def convex(points):
 req(len(points)>=3);cross=[]
 for a,b,c in zip(points,points[1:]+points[:1],points[2:]+points[:2]):cross.append((b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]))
 return (all(v>=0 for v in cross) or all(v<=0 for v in cross)) and any(v!=0 for v in cross)
def segdist(p,a,b):
 d=[b[i]-a[i] for i in range(2)];n=sum(v*v for v in d)
 t=clip(sum((p[i]-a[i])*d[i] for i in range(2))/n,0,1) if n else 0;return math.dist(p,[a[i]+t*d[i] for i in range(2)])
def crosses(a,b,c,d):
 def orient(p,q,r):return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
 def on(p,q,r):return orient(p,q,r)==0 and all(min(p[i],q[i])<=r[i]<=max(p[i],q[i]) for i in range(2))
 x,y,z,w=orient(a,b,c),orient(a,b,d),orient(c,d,a),orient(c,d,b)
 return (x*y<0 and z*w<0) or on(a,b,c) or on(a,b,d) or on(c,d,a) or on(c,d,b)
def inv2(matrix):
 ((a,b),(c,d))=matrix;s=max(abs(a),abs(b),abs(c),abs(d));pos(s);a,b,c,d=[x/s for x in (a,b,c,d)];det=a*d-b*c;req(det!=0);return [[(d/det)/s,(-b/det)/s],[(-c/det)/s,(a/det)/s]]
def affine(matrix,pairs):
 req(len(matrix)==2 and all(len(r)==3 for r in matrix));return max(math.dist([sum(r[i]*x[i] for i in range(2))+r[2] for r in matrix],y) for x,y in pairs)
def neighbors(p):x,y=p;return [(x+1,y),(x-1,y),(x,y+1),(x,y-1)]
def components(cells):
 unseen={tuple(p) for p in cells};n=0
 while unseen:
  q=[unseen.pop()];n+=1
  while q:
   for p in neighbors(q.pop()):
    if p in unseen:unseen.remove(p);q.append(p)
 return n
def reachable(width,height,blocked,start):
 req(width*height<=100000 and width>0 and height>0);blocked={tuple(p) for p in blocked};start=tuple(start)
 valid=lambda p:0<=p[0]<width and 0<=p[1]<height and p not in blocked
 if not valid(start):return 0
 seen={start};q=[start]
 while q:
  for p in neighbors(q.pop()):
   if valid(p) and p not in seen:seen.add(p);q.append(p)
 return len(seen)
def critical(weights,edges):
 n=len(weights);l=layers(n,edges);f=list(weights);b=list(weights);out=[[] for _ in weights]
 for a,z in edges:out[a].append(z)
 for layer in l:
  for a in layer:
   for z in out[a]:f[z]=max(f[z],f[a]+weights[z])
 for layer in l[::-1]:
  for a in layer:
   for z in out[a]:b[a]=max(b[a],b[z]+weights[a])
 total=max(f,default=0);return [i for i,w in enumerate(weights) if f[i]+b[i]-w==total]
def headings(levels,titles):
 req(len(levels)==len(titles));stack=[];paths=[]
 for n,t in zip(levels,titles):
  req(type(n)is int and 1<=n<=len(stack)+1);stack=stack[:n-1]+[t];paths.append(list(stack))
 return paths
def schema(obj,schema):
 typ={'number':(int,float),'integer':int,'text':str,'list':list,'object':dict,'boolean':bool}
 return sorted(k for k,v in schema.items() if k not in obj or v not in typ or (not isinstance(obj[k],typ[v])) or (v in ('number','integer') and isinstance(obj[k],bool)))
def luhn(digits):
 req(digits.isascii() and digits.isdigit());return sum((2*int(c)-9 if int(c)>4 else 2*int(c)) if i%2 else int(c) for i,c in enumerate(digits[::-1]))%10==0
def isbn(text):
 s=text.replace('-','');return len(s)==10 and s[:9].isascii() and s[:9].isdigit() and (s[9].isdigit() or s[9]=='X') and (sum((10-i)*int(v) for i,v in enumerate(s[:9]))+(10 if s[9]=='X' else int(s[9])))%11==0
def mape(actual,pred):
 v=[abs(x-y)/abs(x) for x,y in same(actual,pred) if x!=0];req(v);return {'mape':st.mean(v),'coverage':len(v)/len(actual)}
def softmax(logits):
 req(logits);m=max(logits);v=[math.exp(x-m) for x in logits];s=sum(v);return [x/s for x in v]
def los(a,b,blocked):
 x,y=a;u,v=b;dx=abs(u-x);dy=-abs(v-y);sx=1 if x<u else -1;sy=1 if y<v else -1;err=dx+dy;blocks={tuple(p) for p in blocked}
 req(dx+abs(dy)<=100000)
 while True:
  if (x,y) in blocks:return False
  if x==u and y==v:return True
  e=2*err
  if e>=dy:err+=dy;x+=sx
  if e<=dx:err+=dx;y+=sy
def clipdiff(a,b):return max(0,min(a[1],b[1])-max(a[0],b[0]))
def contrast(a,b):x,y=sorted((luminance(a),luminance(b)));return (y+.05)/(x+.05)
def range_diff(a,b):
 if clipdiff(a,b)==0:return [a]
 out=[]
 if a[0]<b[0]:out.append([a[0],min(a[1],b[0])])
 if b[1]<a[1]:out.append([max(a[0],b[1]),a[1]])
 return out
def histogram(pixels,bins):
 req(type(bins)is int and 1<=bins<=256);out=[[0]*bins for _ in range(3)]
 for rgb in pixels:
  req(len(rgb)==3 and all(type(v)is int and 0<=v<=255 for v in rgb))
  for i,v in enumerate(rgb):out[i][v*bins//256]+=1
 return out
op('rect_intersection',inter)
op('bbox_iou',lambda a,b:inter(a,b)/pos(area(a)+area(b)-inter(a,b)))
op('safe_area_rect',lambda width,height,insets:max(0,width-insets[0]-insets[2])*max(0,height-insets[1]-insets[3]))
op('grid_column_width',lambda width,n,gap:(width-(n-1)*gap)/pos(n))
op('aspect_fit',fit)
op('aspect_fill',lambda src,dst:fit(src,dst,True))
op('tap_target_size',lambda w,h,min:w>=min and h>=min)
op('focus_cycle',focus_cycle)
op('wcag_contrast',contrast)
op('alpha_composite',lambda fg,bg,alpha:[alpha*x+(1-alpha)*y for x,y in same(fg,bg)] if 0<=alpha<=1 else (_ for _ in ()).throw(ValueError('alpha')))
op('hex_rgb_parse',lambda text:[int(text[i:i+2],16) for i in (1,3,5)] if re.fullmatch('#[0-9a-fA-F]{6}',text) else (_ for _ in ()).throw(ValueError('hex')))
op('palette_luminance_order',lambda colors:sorted(colors,key=luminance))
op('layout_overlap_count',lambda rects:sum(inter(a,b)>0 for a,b in itertools.combinations(rects,2)))
op('scale_point_2d',lambda point,scale:[a*b for a,b in same(point,scale)])
op('translate_point_2d',lambda point,delta:[a+b for a,b in same(point,delta)])
op('polygon_shoelace',pg_area)
op('polyline_length',lambda points:sum(math.dist(a,b) for a,b in zip(points,points[1:])))
op('manhattan_grid_distance',lambda a,b:sum(abs(x-y) for x,y in same(a,b)))
op('grid_path_valid',lambda points:all(sum(abs(x-y) for x,y in same(a,b))==1 for a,b in zip(points,points[1:])))
op('topological_layers',layers)
op('dependency_cycle',lambda n,edges:layers(n,edges,False) is None)
op('dag_longest_path',longest)
op('stable_unique_keys',uniq)
op('required_schema_fields',lambda obj,required:sorted(set(required)-obj.keys()))
op('merge_disjoint_conflict',merge)
op('natural_sort_strings',natural)
op('pagination_counts',lambda count,size:math.ceil(ni(count)/pos(size)))
op('utf8_byte_count',lambda text:len(text.encode('utf8')))
op('csv_quote_field',lambda text:('"'+text.replace('"','""')+'"') if any(c in text for c in ',\r\n"') else text)
op('markdown_pipe_escape',lambda text:text.replace('|','\\|').replace('\r\n','<br>').replace('\n','<br>'))
op('outline_level_valid',lambda levels:bool(levels and levels[0]==1 and all(type(v)is int and v>=1 for v in levels) and all(b<=a+1 for a,b in zip(levels,levels[1:]))))
op('range_difference',range_diff)
op('interval_union',lambda intervals:globals()['intervals'](intervals))
op('weighted_median',weighted)
op('wilson_interval',wilson)
op('mae_arrays',lambda a,b:math.fsum(abs(x-y) for x,y in same(a,b))/len(a))
op('cosine_similarity',cosine)
op('largest_remainder',remainder)
op('grid_occupancy',lambda cells,capacity:len({tuple(x) if isinstance(x,list) else x for x in cells})/pos(capacity))
op('row_pack_capacity',lambda width,item,gap:math.floor((width+gap)/pos(item+gap)))
op('responsive_width_bounds',lambda width,min,max:min<=width<=max)
op('scroll_overflow_ratio',lambda scroll,client:max(0,scroll-client)/pos(client))
op('focusable_visibility_audit',lambda elements:[i for i,x in enumerate(elements) if not x['visible'] and x['tabindex']>=0])
def modal(events):
 depth=0
 for e in events:
  req(e in ('open','close'));depth+=1 if e=='open' else -1
  if depth<0:return False
 return depth==0
op('modal_stack_depth',modal)
op('button_state_consistency',lambda enabled,aria_disabled:enabled!=aria_disabled)
op('animation_motion_budget',lambda ms,ceiling:{'excess':sum(v>ceiling for v in ms),'p95':qrank(ms,.95)})
op('layout_shift_rect_delta',lambda a,b:{'distance':math.dist(a[:2],b[:2]),'relative_area':abs(area(b)-area(a))/pos(area(a))})
op('image_crop_bounds',lambda width,height,rect:0<=rect[0]<=rect[2]<=width and 0<=rect[1]<=rect[3]<=height)
op('image_alpha_coverage',lambda alpha,threshold:sum(v>threshold for v in alpha)/pos(len(alpha)))
op('image_border_color_median',lambda pixels:[st.median(v) for v in zip(*pixels)])
op('image_color_histogram_bins',histogram)
op('image_resize_integer_ratio',lambda src,dst:src[0]*dst[1]==src[1]*dst[0])
op('polygon_convexity',convex)
op('polygon_perimeter',lambda points:sum(math.dist(a,b) for a,b in zip(points,points[1:]+points[:1])))
op('point_segment_distance',segdist)
op('segment_intersection',crosses)
op('line_bearing',lambda a,b:math.atan2(b[1]-a[1],b[0]-a[0]))
op('matrix2_inverse',inv2)
op('affine_transform_audit',affine)
op('bounding_box_union',lambda rects:[min(x[0] for x in rects),min(x[1] for x in rects),max(x[2] for x in rects),max(x[3] for x in rects)])
op('grid_connected_components',components)
op('grid_reachable_count',reachable)
op('path_budget_cost',lambda costs:sum(nonneg(x) for x in costs))
op('graph_isolated_nodes',lambda n,edges:sorted(set(range(ni(n)))-{u for e in edges for u in e}))
op('dag_critical_nodes',critical)
op('deadline_slack',lambda deadline,current,remaining:deadline-current-nonneg(remaining))
op('task_priority_stable',lambda tasks:sorted(tasks,key=lambda x:x['priority']))
op('resource_capacity_margin',lambda capacity,demand:[a-b for a,b in same(capacity,demand)])
op('budget_weighted_error',lambda alloc,weights:sum(abs(a/pos(sum(alloc))-w/pos(sum(weights))) for a,w in same(alloc,weights)))
op('inventory_duplicate_keys',lambda records,key:sorted(k for k,v in collections.Counter(r[key] for r in records).items() if v>1))
op('inventory_missing_keys',lambda expected,actual:sorted(set(expected)-set(actual)))
def semver(versions):
 req(all(re.fullmatch(r'\d+\.\d+\.\d+',v) for v in versions));return sorted(versions,key=lambda v:tuple(map(int,v.split('.'))))
op('inventory_version_order',semver)
op('schema_type_checks',schema)
op('schema_unknown_fields',lambda obj,allowed:sorted(obj.keys()-set(allowed)))
op('canonical_json_digest',lambda obj:hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest())
op('document_heading_paths',headings)
op('document_missing_refs',lambda ids,refs:sorted(set(refs)-set(ids)))
op('document_table_width',lambda rows:len({len(x) for x in rows})<=1)
op('document_page_budget',lambda lines,limit:math.ceil(ni(lines)/pos(limit)))
op('text_unicode_normalization',lambda a,b:unicodedata.normalize('NFC',a)==unicodedata.normalize('NFC',b))
op('text_token_frequency',lambda tokens:dict(collections.Counter(tokens)))
op('text_sentence_length_stats',lambda sentences:st.median(len(x.split()) for x in sentences))
op('text_prefix_conflicts',lambda strings:sorted([[a,b] for a in strings for b in strings if a!=b and b.startswith(a)]))
op('text_whitespace_audit',lambda lines:[i for i,x in enumerate(lines) if x!=x.rstrip() or '\t' in x])
op('text_safe_filename_local',lambda name:bool(name and len(name)<=120 and not re.search(r'[\\/:*?"<>|\x00-\x1f]',name) and name not in ('.','..') and name==name.rstrip(' .') and name.split('.')[0].upper() not in {'CON','PRN','AUX','NUL',*[f'COM{i}' for i in range(1,10)],*[f'LPT{i}' for i in range(1,10)]}))
op('isbn10_checksum',isbn)
op('luhn_checksum',luhn)
op('numeric_iqr_outliers',lambda values:[i for i,v in enumerate(values) if v<qrank(values,.25)-1.5*(qrank(values,.75)-qrank(values,.25)) or v>qrank(values,.75)+1.5*(qrank(values,.75)-qrank(values,.25))])
op('numeric_rmse',lambda a,b:math.sqrt(math.fsum((x-y)**2 for x,y in same(a,b))/len(a)))
op('numeric_mape_guarded',mape)
op('numeric_softmax_stable',softmax)
op('numeric_simplex_check',lambda weights,tol:bool(weights and min(weights)>=0 and abs(sum(weights)-1)<=tol))
op('housing_perimeter_trim',lambda length,width,openings:2*(pos(length)+pos(width))-sum(nonneg(v) for v in openings))
op('generic_tile_cut_allowance',lambda area,tile,margin:math.ceil(nonneg(area)*(1+nonneg(margin))/pos(tile)))
op('generic_wall_opening_area',lambda area,openings:nonneg(area)-sum(nonneg(v) for v in openings))
op('game_board_bounds',lambda coords,width,height:all(0<=x<width and 0<=y<height for x,y in coords))
op('game_turn_cycle',lambda current,n:(ni(current)+1)%int(pos(n)))
op('game_spawn_spacing',lambda points,min:all(math.dist(a,b)>=min for a,b in itertools.combinations(points,2)))
op('game_collision_circle',lambda a,b,r1,r2:math.dist(a,b)<=nonneg(r1)+nonneg(r2))
op('game_grid_line_of_sight',los)

