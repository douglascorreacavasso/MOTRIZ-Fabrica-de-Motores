import pathlib,os,sys,hashlib,json,subprocess,base64,math,time
import numpy as np,psutil
R=pathlib.Path(__file__).resolve().parent
I=pathlib.Path(os.environ['LOCALAPPDATA'])/'Programs'/'MOTRIZ'; E=I/'MOTRIZ.exe'
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
proc=psutil.Process();proc.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS);proc.cpu_affinity(proc.cpu_affinity()[:1])
assert psutil.cpu_percent(1)<65 and psutil.virtual_memory().available>=8*2**30
sr=16000;t=np.arange(sr)/sr
# Original non-musical chirps/noise stimulus; no recorded speech or music.
rng=np.random.default_rng(410273)
pulse=np.where((t>=.18)&(t<.47),.25*np.sin(2*np.pi*(165*t+25*t*t)),0.)
pulse+=np.where((t>=.62)&(t<.84),.19*np.sin(2*np.pi*(185*t+11*t*t)),0.)
alt=np.roll(pulse,2400); silence=np.zeros_like(t)
def pcm(x):
 a=np.rint(np.clip(x,-.98,.98)*32767).astype('<i2')
 return {'pcm16_b64':base64.b64encode(a.tobytes()).decode(),'sr':sr,'channels':x.shape[1] if x.ndim==2 else 1}
rows=[]
def call(slug,name,e,expect):
 d=I/'motores'/slug/'0.1.0'
 pins={f.name:sha(f) for f in d.iterdir() if f.is_file()}
 start=time.perf_counter()
 run=subprocess.run([str(E),'--motriz-executor',str(d)],input=json.dumps({'lote':[{'entrada':e,'parametros':{}}]}).encode('utf8'),capture_output=True,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW)
 assert run.returncode==0,(slug,run.returncode,run.stderr[-400:])
 o=json.loads(run.stdout.decode('utf8').strip().splitlines()[-1])['resultados'][0]
 assert o['ok'],o
 x=o['saida']; passed=expect(x)
 # Keep result digest, not encoded audio payload.
 row={'slug':slug,'case':name,'passed':bool(passed),'code_sha256':pins,'input_sha256':hashlib.sha256(json.dumps(e,sort_keys=True).encode()).hexdigest(),'output_sha256':hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest(),'status':x.get('status'),'error':x.get('erro'),'elapsed_ms':round((time.perf_counter()-start)*1000,2),'actual_native_executor':True}
 rows.append(row);print(json.dumps(row),flush=True);assert passed,row
comp={'referencia':pcm(pulse),'candidato':pcm(pulse*.8),'texto_esperado':'fixture controlado','texto_asr':'fixture controlado','asr_independente_declarado':False,'autorizado':True}
call('comparador-audio','no_asr_must_not_approve',comp,lambda x:x['status']=='reprovado_ou_insuficiente' and not x['identidade_certificada'])
call('comparador-audio','authorization_refusal',{**comp,'autorizado':False},lambda x:'erro'in x)
s={'audio':pcm(np.stack([pulse,alt],1)),'modo':'canais','corte_hz':1000,'autorizado':True}
call('separador-faixas','stereo_ground_truth',s,lambda x:x['residuo_rms']==0 and not x['separacao_semantica'] and set(x['pistas'])=={'esquerda','direita'})
call('separador-faixas','invalid_mode',{**s,'modo':'fake'},lambda x:'erro'in x)
cl={'operacao':'preparar','autorizado':True,'fala_original':True,'dados':{'motor':'qwen3_tts','referencias_sha256':['a'*64],'frases':['Uma frase de teste original.'],'personagem':'Bimo'}}
call('clone-fala','contract_not_inference',cl,lambda x:x['status']=='preparado_nao_executado' and not x['executado'] and not x['fidelidade_certificada'])
call('clone-fala','reject_unknown_engine',{**cl,'dados':{**cl['dados'],'motor':'fake'}},lambda x:'erro'in x)
pr={'audio':pcm(pulse),'autorizado':True,'max_gain_db':6}
call('preparar-referencia-vocal','trim_silence_real',pr,lambda x:x['status']=='candidato_revisao_tecnica' and x['corte_inicio_frame']>0 and x['corte_fim_frame']<sr and not x['identidade_certificada'])
call('preparar-referencia-vocal','reject_silence',{**pr,'audio':pcm(silence)},lambda x:x['status']=='reprovado_silencio')
ti={'referencia':pcm(pulse),'candidato':pcm(pulse),'autorizado':True}
call('comparar-temporizacao-fala','same_bursts',ti,lambda x:x['status']=='temporizacao_proxima' and not x['fonemas_confirmados'])
call('comparar-temporizacao-fala','offset_150ms',{**ti,'candidato':pcm(alt)},lambda x:x['status']=='temporizacao_distante' and x['erro_inicio_s']>.1)
proof={'schema':'motriz-five-motors-independent-witness/1','executor_sha':sha(E),'test_count':len(rows),'passed':sum(r['passed'] for r in rows),'cases':rows,'source':'independently generated non-musical chirps, energy bursts, and contract negatives','scope':'no speaker identity, no TTS inference, no training'}
(R/'PROOF-INDEPENDENT-FIVE-MOTORS.json').write_text(json.dumps(proof,indent=2),encoding='utf8')
print('PASS',len(rows),sha(R/'PROOF-INDEPENDENT-FIVE-MOTORS.json'),flush=True)

