"""Deterministic small online neural network; experimental, no external weights."""
import math,hashlib
from collections import deque
def start(key):
    return (int(hashlib.sha256(key.encode()).hexdigest()[:8],16)/0xffffffff-.5)*.6
class MLPReference:
    """Twelve hidden tanh units, logistic output, supervised online backprop."""
    def __init__(self,hidden=12):
        self.n=hidden;self.W={};self.hb=[start('h:'+str(i)) for i in range(self.n)]
        self.out=[start('o:'+str(i)) for i in range(self.n)];self.b=0.
    def _scaled(self,x):
        # Numeric passports should supply dimensionless/normalized features; bounded fallback.
        return {k:max(-4.,min(4.,float(v))) for k,v in x.items()}
    def _weight(self,k,j):
        return self.W[k][j] if k in self.W else start(k+':'+str(j))
    def _forward(self,x):
        h=[math.tanh(self.hb[j]+sum(self._weight(k,j)*v for k,v in x.items()))for j in range(self.n)]
        z=max(-35,min(35,self.b+sum(v*w for v,w in zip(h,self.out))))
        return h,1/(1+math.exp(-z))
    def probability(self,x):
        return self._forward(self._scaled(x))[1]
    def learn(self,x,y):
        x=self._scaled(x);h,p=self._forward(x);err=float(y)-p
        # Gradients use old output weights before updating both layers.
        delta=[err*self.out[j]*(1-h[j]*h[j])for j in range(self.n)]
        lr=.18/max(1.,math.sqrt(sum(v*v for v in x.values())))
        for k,v in x.items():
            if k not in self.W:self.W[k]=[start(k+':'+str(j))for j in range(self.n)]
            for j in range(self.n): self.W[k][j]+=lr*delta[j]*v
        for j in range(self.n):
            self.hb[j]+=lr*delta[j];self.out[j]+=lr*err*h[j]
        self.b+=lr*err

class DynamicMLPReference(MLPReference):
    """Bounded topology growth triggered only by training residuals, not validation/test."""
    def __init__(self):
        super().__init__(hidden=8)
        self.max_hidden=32
        self.residuals=deque(maxlen=64)
        self.updates=0
        self.last_growth=0
        self.growth=[]
    def expand(self):
        """Function-preserving expansion: new outgoing weights zero, deterministic inputs."""
        old=self.n;new=min(self.max_hidden,old+4)
        if new==old:return False
        self.hb.extend(start('h:'+str(j))for j in range(old,new))
        for k,w in self.W.items():w.extend(start(k+':'+str(j))for j in range(old,new))
        self.out.extend(0. for _ in range(old,new))
        self.n=new;self.last_growth=self.updates;self.growth.append({'update':self.updates,'from':old,'to':new})
        return True
    def learn(self,x,y):
        p=self.probability(x)
        self.residuals.append((float(y)-p)**2)
        super().learn(x,y);self.updates+=1
        if len(self.residuals)==64 and self.updates-self.last_growth>=64 and self.n<self.max_hidden:
            q=list(self.residuals);old=sum(q[:32])/32;recent=sum(q[32:])/32
            if recent>.20 and recent>=old*.97:self.expand()
