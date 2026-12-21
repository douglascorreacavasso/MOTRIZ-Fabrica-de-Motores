"""Versioned, file-based scientific interchange. Integrity is not authenticity."""
import hashlib,json,re

SCHEMA='heureka.exchange/1'
SOURCES={'HEUREKA','FABRICA_DE_FORMULAS','FABRICA_METACOGNICAO','MRC','CAIN','BIM','MESA3D','BOLSA_DE_VALORES','MNEMOS'}
KINDS={'evidence','hypothesis','observations','simulation','method-review'}
MAX_BYTES=4_000_000

def canonical(payload):
    return json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')

def digest(payload):return hashlib.sha256(canonical(payload)).hexdigest()

def make(source,kind,payload):
    if source not in SOURCES or kind not in KINDS or not isinstance(payload,dict):raise ValueError('Origem, categoria ou payload inválido')
    if len(canonical(payload))>MAX_BYTES:raise ValueError('Pacote excede limite')
    body={'schema':SCHEMA,'source':source,'kind':kind,'payload_json':canonical(payload).decode('utf-8')}
    return {**body,'sha256':digest(body)}

def verify(package):
    if not isinstance(package,dict) or set(package)!={'schema','source','kind','payload_json','sha256'} or package['schema']!=SCHEMA:
        raise ValueError('Contrato de intercâmbio inválido')
    raw=package['payload_json']
    if not isinstance(raw,str) or len(raw.encode('utf-8'))>MAX_BYTES:raise ValueError('Payload textual inválido ou excede limite')
    payload=json.loads(raw)
    expected=make(package['source'],package['kind'],payload)
    if raw!=expected['payload_json']:raise ValueError('Payload JSON não canônico')
    if not isinstance(package['sha256'],str) or not re.fullmatch('[0-9a-f]{64}',package['sha256']) or package['sha256']!=expected['sha256']:
        raise ValueError('Integridade do pacote não confere')
    return {'received':True,'source_declared':package['source'],'kind':package['kind'],'sha256':package['sha256'],
            'state':'recebido_nao_validado','limitation':'Hash de integridade; não prova autoria, validade científica ou integração operacional do emissor. Nenhum código executado.'}
