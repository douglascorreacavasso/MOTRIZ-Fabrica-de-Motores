import hashlib,json,re
from audio_core import assess
def digest(d):return hashlib.sha256(json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode('utf8')).hexdigest()
def executar(e,p):
    try:
        if type(e) is not dict or set(e)!={'operacao','autorizado','fala_original','dados'} or e['autorizado'] is not True or e['fala_original'] is not True or type(e['dados']) is not dict:raise ValueError('entrada/autorizacao/fala')
        d=e['dados']
        if e['operacao']=='preparar':
            if set(d)!={'motor','referencias_sha256','frases','personagem'} or d['motor'] not in ('xtts','qwen3_tts','voxcpm2') or d['personagem']!='Bimo' or not isinstance(d['referencias_sha256'],list) or not 1<=len(d['referencias_sha256'])<=3 or any(type(s) is not str or not re.fullmatch('[0-9a-f]{64}',s) for s in d['referencias_sha256']) or not isinstance(d['frases'],list) or not 1<=len(d['frases'])<=60 or any(type(s) is not str or not 1<=len(s.strip())<=180 for s in d['frases']):raise ValueError('contrato de fala referenciada')
            job={'schema':'motriz.clone.fala/1','motor':d['motor'],'referencias_sha256':d['referencias_sha256'],'frases':d['frases'],'personagem':'Bimo','fala_apenas':True}
            return {'status':'preparado_nao_executado','job':job,'job_sha256':digest(job),'executado':False,'identidade_certificada':False,'fidelidade_certificada':False,'necessita_worker_local':True}
        if e['operacao']=='avaliar':
            if set(d)!={'referencia','candidato','texto_esperado','texto_asr','asr_independente_declarado'}:raise ValueError('contrato avaliacao')
            r=assess(d['referencia'],d['candidato'],d['texto_esperado'],d['texto_asr'],d['asr_independente_declarado'])
            return {'status':'candidato_para_escuta' if r['status']=='candidato_escuta' else 'nao_homologado','comparacao':r,'executado':False,'identidade_certificada':False,'fidelidade_certificada':False,'necessita_escuta_independente':True}
        raise ValueError('operacao')
    except (ValueError,TypeError,OverflowError,KeyError) as err:return {'erro':str(err),'identidade_certificada':False}

