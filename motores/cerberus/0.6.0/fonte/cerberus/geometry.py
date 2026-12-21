"""Conservative narrow-phase test for strict transverse crossings of nonadjacent triangles.
Contact, coplanarity, adjacent faces and continuous motion are deliberately not certified.
"""


def transverse_crossings(vertices, faces, max_faces=1500, max_candidates=10000):
    import numpy as np
    v=np.asarray(vertices,dtype=float); f=np.asarray(faces,dtype=int)
    n=len(f)
    data={'faces':n,'pairs_tested':0,'crossings':[],'truncated':False,'shared_vertex_pairs_skipped':0,'max_candidates':max_candidates,'scope':'nonadjacent transverse interior edge/triangle crossings, static OBJ; coplanar and contact not covered'}
    if n>max_faces:
        data['truncated']=True;data['reason']='Limite de faces';return data
    t=v[f]; lo=t.min(axis=1); hi=t.max(axis=1)
    # Strict tests deliberately ignore ambiguous near-degenerate geometry.
    def edge_hits(a,b):
        e0=b[1]-b[0]; e1=b[2]-b[0]; normal=np.cross(e0,e1)
        norm=float(np.linalg.norm(normal)); scale=max(float(np.linalg.norm(e0)),float(np.linalg.norm(e1)),1e-12)
        if norm<=1e-12*scale*scale: return False
        normal/=norm; eps=1e-9*scale
        d=(a-b[0])@normal
        dot00=float(e0@e0);dot01=float(e0@e1);dot11=float(e1@e1);den=dot00*dot11-dot01*dot01
        if den<=1e-24*scale**4:return False
        for i,j in ((0,1),(1,2),(2,0)):
            if not ((d[i]>eps and d[j]<-eps) or (d[i]<-eps and d[j]>eps)):continue
            x=a[i]+(a[j]-a[i])*(d[i]/(d[i]-d[j]))-b[0]
            u=(dot11*float(x@e0)-dot01*float(x@e1))/den
            w=(dot00*float(x@e1)-dot01*float(x@e0))/den
            if min(u,w,1-u-w)>1e-9:return True
        return False
    for i in range(n):
        # AABB only filters candidate pairs; overlap alone is never a failure.
        js=np.flatnonzero(np.all(lo[i+1:]<=hi[i],axis=1)&np.all(hi[i+1:]>=lo[i],axis=1))+i+1
        for j in js:
            if any(x in f[j] for x in f[i]):
                data['shared_vertex_pairs_skipped']+=1;continue
            if data['pairs_tested']>=max_candidates:
                data['truncated']=True;data['reason']='Limite de pares candidatos';return data
            data['pairs_tested']+=1
            if edge_hits(t[i],t[j]) or edge_hits(t[j],t[i]):
                data['crossings'].append([int(i),int(j)])
                if len(data['crossings'])>=100:
                    data['truncated']=True;data['reason']='Limite de 100 cruzamentos registrados';return data
    return data
