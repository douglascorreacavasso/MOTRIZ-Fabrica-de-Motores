import random
from .core import Engine

def seed(engine,project='DEMO',task='binary',schema='numeric-v1'):
    rng=random.Random(42)
    for split,n in [('train',500),('retention',100),('recent',100)]:
        for i in range(n):
            x=rng.uniform(-1,1); z=rng.uniform(-1,1); y=int(x+0.3*z>0)
            engine.add(project,task,schema,{'x':x,'z':z},y,split,False,f'{project}-{split}-{i}')
    return engine.train(project,task,schema)
