import numpy as np,time,gait,network as net
D=[gait.synth_subject(i) for i in range(4)];E=[gait.encode(d[0]) for d in D]
print('ev/step',[e.sum(1).mean().round(2) for e in E],'max',max(e.sum(1).max() for e in E),'label mix',np.bincount(D[0][1])/len(D[0][1]))
t=time.time();q,h=net.train(E[:3],[d[1] for d in D[:3]],iters=120);print(time.time()-t,h[0],h[-1])
c,ns,V,_=net.run_int(q,E[3]);y=D[3][1];print('acc',(c==y).mean(),[round((c[y==k]==k).mean(),3) for k in range(3)],'spk',ns.mean(),'Vmax',abs(V).max(),q['th'][:8],q['b'])
