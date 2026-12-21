"""Grafo de experiência local, separado do GEP V1. Nunca escreve no Nerael."""
import json, os, secrets, math, threading
from itertools import combinations
class GrafoLocal:
    ok=True
    erro=''
    local=True
    def __init__(self,pasta,nome):
        self.arquivo=os.path.join(pasta,nome+'.grafo-local.json');self.lock=threading.RLock()
    def _ler(self):
        try:
            with open(self.arquivo,encoding='utf8') as f:return json.load(f)
        except FileNotFoundError:return {'nos':{},'arestas':{},'episodios':{}}
    def _salvar(self,g):
        tmp=self.arquivo+'.tmp'
        with open(tmp,'w',encoding='utf8') as f:json.dump(g,f,ensure_ascii=False,separators=(',',':'))
        os.replace(tmp,self.arquivo)
    def pedir(self,p):
        with self.lock:
            g=self._ler();ac=p.get('acao')
            if ac=='resumo':
                edges=sorted(g['arestas'].values(),key=lambda x:(abs(x['sucessos']-x['falhas']),x['usos']),reverse=True)
                return {'arquivo':self.arquivo,'nos':len(g['nos']),'arestas':len(edges),'episodios':len(g['episodios']),'ligacoes':edges[:15],'formato':'grafo-local-v1 (não GEP)'}
            if ac=='episodio':
                ids=[]
                for n in p.get('nos',[])[:100]:
                    k=str(n.get('nome',''))[:200]
                    if not k or k in ids:continue
                    ids.append(k);g['nos'][k]={'texto':str(n.get('texto',k))[:600],'camada':str(n.get('camada',''))[:80]}
                pares=[]
                for a,b in combinations(sorted(ids),2):
                    k=json.dumps([a,b],ensure_ascii=False);e=g['arestas'].setdefault(k,{'de':g['nos'][a]['texto'],'para':g['nos'][b]['texto'],'peso':.5,'usos':0,'sucessos':0,'falhas':0,'soma':0,'avaliados':0});e['usos']+=1;pares.append(k)
                eid=secrets.token_hex(12);g['episodios'][eid]={'pares':pares,'avaliado':False,'origem':str(p.get('origem',''))[:80]};self._salvar(g);return {'episodio':eid}
            if ac=='feedback':
                ep=g['episodios'].get(p.get('episodio'));nota=float(p.get('nota',.5))
                if not ep or ep['avaliado'] or not math.isfinite(nota) or not 0<=nota<=1:return {'ok':False}
                for k in ep['pares']:
                    e=g['arestas'][k];e['soma']+=nota;e['avaliados']+=1;e['sucessos']+=int(nota>.5);e['falhas']+=int(nota<.5);e['peso']=round((1+e['soma'])/(2+e['avaliados']),3)
                ep['avaliado']=True;self._salvar(g);return {'ok':True}
            raise ValueError('Ação de grafo local inválida')
