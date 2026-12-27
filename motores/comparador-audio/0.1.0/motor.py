from audio_core import assess
def executar(e,p):
    try:
        if type(e) is not dict or set(e)!={'referencia','candidato','texto_esperado','texto_asr','asr_independente_declarado','autorizado'} or e['autorizado'] is not True:raise ValueError('entrada/autorizacao')
        return assess(e['referencia'],e['candidato'],e['texto_esperado'],e['texto_asr'],e['asr_independente_declarado'])
    except (ValueError,TypeError,OverflowError,KeyError) as err:return {'erro':str(err),'identidade_certificada':False}

