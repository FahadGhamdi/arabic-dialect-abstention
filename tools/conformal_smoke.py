"""Small synthetic invariant checks; no study computation or model loading."""
import numpy as np
from conformal_common import probability_vector,sets_and_coverage,qhat

def main():
    p=probability_vector(np.log(np.array([[[.499996,.2,.2,.100004]],[[.1,.2,.3,.4]]])))
    answer=np.array([[0],[3]]);so=1-p
    a={'SO':so,'S':np.take_along_axis(so,answer[...,None],-1)[...,0],'answer':answer}
    cov,size=sets_and_coverage(a,.5)
    assert not cov[0,0] and np.round(p[0,0,0],5)>=.5
    assert np.array_equal(cov, (so<=.5)[np.arange(2),0,answer[:,0]][:,None])
    assert not cov.any() and (size==0).all()
    cov,size=sets_and_coverage(a,a['S']);assert cov.all() and (size>=1).all()
    cov,size=sets_and_coverage(a,1.0);assert cov.all() and (size==4).all()
    cov,size=sets_and_coverage(a,-.01);assert not cov.any() and (size==0).all()
    assert qhat(np.arange(5),.3)==4
    n=1420;k=np.array([922,923,1065,1066])
    assert ((13*n<=20*k)&(20*k<=15*n)).tolist()==[False,True,True,False]
    print('Synthetic tests passed: rounded mixed-path failure reproduced; direct membership, inclusive boundary, empty/full sets and quantile rank checked.')

if __name__=='__main__':main()
