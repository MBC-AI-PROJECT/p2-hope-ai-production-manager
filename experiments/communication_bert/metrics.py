"""Metrics and validation-only selective prediction policy."""
import numpy as np
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix
from .core import LABELS


def checked(y,probabilities):
    y=np.asarray(y)
    p=np.asarray(probabilities,dtype=float)
    if (y.ndim!=1 or len(y)==0 or p.shape!=(len(y),6) or not np.isfinite(p).all()
        or not np.isin(y,range(6)).all() or (p<0).any() or (p>1).any()
        or not np.allclose(p.sum(axis=1),1,atol=1e-5)):
        raise ValueError('invalid labels/probabilities: expected nonempty Nx6 probability matrix')
    return y.astype(int),p


def summarize(y, probabilities, threshold=None):
    y,p=checked(y,probabilities)
    pred=p.argmax(axis=1)
    precision,recall,f1,support=precision_recall_fscore_support(y,pred,labels=range(6),zero_division=0)
    if threshold is not None and (not np.isfinite(threshold) or not 0<=threshold<=1):
        raise ValueError('invalid threshold')
    accepted=np.zeros(len(y),dtype=bool) if threshold is None else p.max(axis=1)>=threshold
    conditional=y==3
    dangerous=conditional & (pred==4)
    return dict(accuracy=float(accuracy_score(y,pred)),precision_macro=float(precision.mean()),
        recall_macro=float(recall.mean()),macro_f1=float(f1.mean()),
        per_class={label:dict(precision=float(precision[i]),recall=float(recall[i]),f1=float(f1[i]),support=int(support[i])) for i,label in enumerate(LABELS)},
        confusion_matrix=confusion_matrix(y,pred,labels=range(6)).tolist(),label_order=list(LABELS),
        conditional_to_explicit=dict(count=int(dangerous.sum()),denominator=int(conditional.sum()),rate=float(dangerous.sum()/max(1,conditional.sum()))),
        selective=dict(threshold=threshold,accepted=int(accepted.sum()),coverage=float(accepted.mean()),
            accuracy=float((pred[accepted]==y[accepted]).mean()) if accepted.any() else None,
            conditional_to_explicit_count=int((dangerous & accepted).sum())))

def choose_threshold(y, probabilities, split='validation'):
    if split!='validation':
        raise ValueError('threshold selection is validation-only')
    y,p=checked(y,probabilities)
    choices=[]
    for value in [i/100 for i in range(50,100,5)]+[1.0]:
        stats=summarize(y,p,value)['selective']
        if stats['accepted'] and stats['accuracy']>=.90 and stats['conditional_to_explicit_count']==0:
            choices.append(stats)
    if not choices:
        return dict(threshold=None,accepted=0,coverage=0.,accuracy=None,conditional_to_explicit_count=0,
                    policy='abstain_all',selection_split='validation')
    chosen=max(choices,key=lambda x:(x['accepted'],-x['threshold']))
    return dict(chosen,policy='confidence_threshold',selection_split='validation')
