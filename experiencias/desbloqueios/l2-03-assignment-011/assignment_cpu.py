"""Independent bounded rectangular minimum-cost assignment.
Shortest augmenting-path potential method; deterministic column scan.
Ties choose a deterministic optimum, not guaranteed SciPy's same permutation.
"""
import numpy as np
def linear_sum_assignment(cost):
    a=np.asarray(cost,dtype=float)
    if a.ndim!=2 or not np.isfinite(a).all() or max(a.shape,default=0)>200:raise ValueError('bounded finite cost matrix')
    nr,nc=a.shape
    if not nr or not nc:return np.array([],int),np.array([],int)
    transpose=nr>nc
    if transpose:a=a.T
    n,m=a.shape
    u=[0.]*(n+1);v=[0.]*(m+1);p=[0]*(m+1);way=[0]*(m+1)
    for i in range(1,n+1):
        p[0]=i;j0=0;mins=[float('inf')]*(m+1);used=[False]*(m+1)
        while True:
            used[j0]=True;i0=p[j0];delta=float('inf');j1=0
            for j in range(1,m+1):
                if not used[j]:
                    cur=float(a[i0-1,j-1])-u[i0]-v[j]
                    if cur<mins[j]:mins[j]=cur;way[j]=j0
                    if mins[j]<delta:delta=mins[j];j1=j
            if not np.isfinite(delta):raise ValueError('no finite assignment')
            for j in range(m+1):
                if used[j]:u[p[j]]+=delta;v[j]-=delta
                else:mins[j]-=delta
            j0=j1
            if p[j0]==0:break
        while True:
            j1=way[j0];p[j0]=p[j1];j0=j1
            if j0==0:break
    pairs=[(p[j]-1,j-1) for j in range(1,m+1) if p[j]]
    if transpose:pairs=[(b,a) for a,b in pairs]
    pairs.sort()
    return np.array([a for a,b in pairs],int),np.array([b for a,b in pairs],int)
