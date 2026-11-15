"""Numerical unit checks only; arrays are not model experimental results."""
import numpy as np
from r251_cross_model_analysis import double_center, bootstrap_interactions


def main():
    values=np.arange(24,dtype=float).reshape(2,3,4)
    values[1,1,2]+=3
    centered=double_center(values)
    assert np.allclose(centered.sum(axis=-1),0)
    assert np.allclose(centered.sum(axis=-2),0)
    shifts=np.array([2.,-4.,1.])[None,:,None]+np.array([9.,1.,3.,-2.])[None,None,:]
    assert np.allclose(double_center(values+shifts),centered)
    groups=[[0,1],[2],[3,4,5]]
    draws=np.array([[0,1,2],[0,0,1],[2,1,2],[1,1,1]])
    gains=np.arange(36,dtype=float).reshape(2,3,6)%5-2
    actual=bootstrap_interactions(gains,groups,draws)
    expected=[]
    for draw in draws:
        indices=[i for group_index in draw for i in groups[group_index]]
        expected.append(double_center(gains[...,indices].mean(axis=-1)))
    assert np.allclose(actual,np.array(expected))
    # Identical model rows cannot have a double-centered model-Skill interaction.
    identical=np.repeat(gains[:1],2,axis=0)
    assert np.allclose(bootstrap_interactions(identical,groups,draws),0)
    print('PASS: centering, additive-shift invariance, explicit unequal-family resampling, identical-model zero interaction; numerical checks only')


if __name__=='__main__':
    main()
