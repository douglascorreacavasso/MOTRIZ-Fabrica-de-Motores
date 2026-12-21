"""V6: evaluate transfer on recipient partitions before atomic import."""
import json
from .core import identifier, digest, learner, features
from .quarantine import ReviewedEngine

class ValidatedEngine(ReviewedEngine):
    @staticmethod
    def _balanced(model, rows):
        scores = []
        for y in (0, 1):
            subset = [r for r in rows if r['y'] == y]
            scores.append(sum(int(model.probability(json.loads(r['x'])) >= .5) == y for r in subset)/len(subset))
        return sum(scores)/2

    def validate_transfer(self, source, destination, task, schema_id, backend='sgd-reference', commit=False):
        if type(commit) is not bool:
            raise ValueError('Confirmação inválida')
        src, dst, task, schema = map(identifier, (source, destination, task, schema_id))
        if src == dst:
            raise ValueError('Origem e destino iguais')
        a, b = (src, task, schema), (dst, task, schema)
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            if not c.execute('SELECT 1 FROM grants WHERE src=? AND dst=? AND task=? AND schema_id=?', (src,dst,task,schema)).fetchone():
                raise PermissionError('Transferência sem autorização explícita')
            ca, cb = self._contract(c,a), self._contract(c,b)
            if ca is None or ca != cb:
                raise ValueError('Passaportes incompatíveis')
            train, old, recent = [self._rows(c,b,s) for s in ('train','retention','recent')]
            if any(len(rows)<20 or min(sum(r['y']==y for r in rows) for y in (0,1))<5 for rows in (train,old,recent)):
                raise ValueError('Destino exige 20 exemplos e 5 por classe em cada partição')
            sets = [{r['x'] for r in rows} for rows in (train,old,recent)]
            if any(sets[i]&sets[j] for i,j in ((0,1),(0,2),(1,2))):
                raise ValueError('Vazamento nas partições do destino')
            known = {}
            for r in train:
                known.setdefault(r['x'],set()).add(r['y'])
            candidates, conflicts, duplicates, leakage = [], 0, 0, 0
            for r in self._rows(c,a,'train'):
                if not r['share']:
                    continue
                if r['x'] in sets[1] or r['x'] in sets[2]:
                    leakage += 1
                    continue
                labels = known.get(r['x'])
                if labels is not None:
                    if labels == {r['y']}:
                        duplicates += 1
                    else:
                        conflicts += 1
                    continue
                known[r['x']] = {r['y']}
                candidates.append(r)
            if len(candidates)>5000:
                raise ValueError('Limite experimental de 5000 experiências por transferência')
            baseline, candidate = learner(backend), learner(backend)
            for r in train:
                x=json.loads(r['x'])
                baseline.learn(x,r['y'])
                candidate.learn(x,r['y'])
            for r in candidates:
                candidate.learn(json.loads(r['x']),r['y'])
            before = [self._balanced(baseline,z) for z in (old,recent)]
            after = [self._balanced(candidate,z) for z in (old,recent)]
            active = self._active(c,b)
            active_scores = [self._balanced(self._model(c,active),z) for z in (old,recent)] if active else before
            accepted = bool(candidates) and not (conflicts or leakage) and after[0]>=max(.70,before[0]-.02,active_scores[0]-.02) and after[1]>=max(.70,before[1]+.02,active_scores[1]-.02)
            result = dict(accepted=accepted, imported=0, candidates=len(candidates), conflicts=conflicts, duplicates=duplicates, leakage=leakage, retention_before=before[0], recent_before=before[1], retention_after=after[0], recent_after=after[1], active_retention=active_scores[0], active_recent=active_scores[1], metric='balanced_accuracy', backend=backend, promoted=False, validation_hash=digest([[r['id'] for r in z] for z in (old,recent)]))
            if commit and accepted:
                for r in candidates:
                    i=digest([r['id'],dst])[:32]
                    _, added=self._insert(c,b,dict(id=i,x=json.loads(r['x']),y=r['y']),src+':'+r['id'])
                    result['imported']+=added
            self.log(c,'transfer_validation',{'scope':[src,dst,task,schema],'commit_requested':commit,**result})
            return result

    def predict(self, project, task, schema_id, x):
        scope=tuple(map(identifier,(project,task,schema_id)))
        x=features(x)
        with self.db() as c:
            self._check(self._contract(c,scope),x)
            v=self._active(c,scope)
            if not v:
                return {'version':None,'prediction':None,'probability':None}
            p=self._model(c,v).probability(x)
            return {'version':v['id'],'prediction':int(p>=.5),'probability':p}
