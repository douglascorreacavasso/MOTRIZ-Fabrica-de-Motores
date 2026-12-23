from pathlib import Path
import sys,json,hashlib,io,wave
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
SRC=BASE/'L2-11-ritmo-sintetico'/'perfil'/'motores'/'ritmo-da-fala'/'0.1.0'
sys.path[:0]=[str(SRC),str(BASE/'deps-numpy-audit')]
import numpy as np
from sinal_entonacao import frases
from orfeu_sinal import describe
def prepare_tone(x,origin='synthetic_tone'):
    if origin!='synthetic_tone':raise ValueError('only synthetic tones')
    x=np.asarray(x,float)
    if x.ndim!=1 or not 1600<=len(x)<=64000 or not np.isfinite(x).all() or max(abs(x))>1 or max(abs(x))<1e-6:raise ValueError('invalid tone')
    normalized=x*.5/max(abs(x))
    out=io.BytesIO()
    with wave.open(out,'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(np.round(normalized*32767).astype('<i2').tobytes())
    with wave.open(io.BytesIO(out.getvalue()),'rb') as w:
        y=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)/32767
        sr=w.getframerate()
    return y,sr,describe(y),frases(y)[0]
def main():
    t=np.arange(16000)/16000;x=.2*np.sin(2*np.pi*200*t);x[:3200]=0;x[-3200:]=0
    y,sr,desc,bursts=prepare_tone(x)
    rejects=[]
    for z,origin in [(np.zeros(16000),'synthetic_tone'),(x,'voice')]:
        try:prepare_tone(z,origin)
        except ValueError:rejects.append(True)
        else:rejects.append(False)
    checks={'pcm_length_rate':len(y)==16000 and sr==16000,'peak_target':abs(max(abs(y))-.5)<2e-5,'duration':abs(desc['duracao']-1)<1e-5,'quantization':float(np.max(abs(y-x*2.5)))<=2e-5,'pulse_bounds':len(bursts)==1 and abs(bursts[0][0]*.01-.2)<.05 and abs(bursts[0][1]*.01-.8)<.05,'invalid_origin_and_silence':all(rejects)}
    rec={'checks':checks,'pass_fixture':all(checks.values()),'peak':float(max(abs(y))),'bursts_s':[[a*.01,b*.01] for a,b in bursts],'scope':'synthetic non-speech sine tone only; HEM energy timing and ORFEU real statistics exact AST pinned in L2-11; in-memory WAV; no actual voice, recognition, cloning, persuasion, TTS or model; actual Voz Pronta blocked','source_hashes':{n:hashlib.sha256((SRC/n).read_bytes()).hexdigest() for n in ('sinal_entonacao.py','orfeu_sinal.py')}}
    (ROOT/'receipt-l2-21.json').write_text(json.dumps(rec,indent=2,default=lambda v:v.item()),encoding='utf8');print(json.dumps(rec,default=lambda v:v.item()))
if __name__=='__main__':main()

