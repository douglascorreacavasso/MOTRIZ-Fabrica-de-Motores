from pathlib import Path
import sys,json,importlib.util
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
AUD=BASE/'L2-11-ritmo-sintetico'/'perfil'/'motores'/'ritmo-da-fala'/'0.1.0'
VIS=BASE/'L2-01-calor-bordas'/'perfil'/'motores'/'mapa-de-calor-e-bordas'/'0.1.0'
sys.path[:0]=[str(BASE/'deps-numpy-audit')];sys.path.append(r'C:\Python314\Lib\site-packages')
import numpy as np
def load(p,n):
    sys.path.insert(0,str(p))
    try:
        s=importlib.util.spec_from_file_location(n,p/'motor.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m.executar
    finally:sys.path.remove(str(p))
aud=load(AUD,'aud');vis=load(VIS,'vis')
def main():
    t=np.arange(16000)/16000;signal=np.zeros(16000);active=(t>=.2)&(t<.6);signal[active]=.4*np.sin(2*np.pi*240*t[active])
    audio=aud({'origem':'sintetica','signal':signal.tolist()})
    dark=np.zeros((32,32,3),np.uint8);bright=dark.copy();bright[8:24,8:24]=200
    v=[vis({'imagem':x.tolist()}) for x in (dark,bright,dark)]
    checks={'pulse_one':len(audio['bursts_s'])==1,'pulse_time':abs(audio['bursts_s'][0][0]-.2)<.05 and abs(audio['bursts_s'][0][1]-.6)<.05,'visual_edges':v[0]['edge_peak']==0 and v[1]['edge_peak']>0 and v[2]['edge_peak']==0,'audio_origin_reject':bool(aud({'origem':'real','signal':signal.tolist()}).get('erro'))}
    rec={'checks':checks,'pass_fixture':all(checks.values()),'audio_burst':audio['bursts_s'],'visual_edge_peaks':[x['edge_peak'] for x in v],'scope':'OTA visual artificial marker and ORFEU/HEM non-speech synthetic pulse on independent declared clock; not phoneme recognition/audio-visual synchronization inference; separation model blocked L2-09, no voice or data, no native CV2'}
    (ROOT/'receipt-l3-14.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
